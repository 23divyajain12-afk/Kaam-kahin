import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useAuth } from '../app/AuthContext';
import { useLocation } from 'react-router-dom';
import { apiFetch } from '../lib/api';
import { fetchHealth } from '../lib/health';
import { getSpeechLanguage, getSpeechRecognitionConstructor, speakInBrowser } from '../lib/browserSpeech';
import { t } from '../lib/i18n';
import ConfirmCard from './ConfirmCard';
import Sheet from './Sheet';

const DRAFT_FIELDS = [
  ['title', 'draftTitle', 'text'],
  ['skill_id', 'draftSkill', 'skill'],
  ['workers_required', 'draftWorkers', 'number'],
  ['work_date', 'draftDate', 'date'],
  ['start_time', 'draftTime', 'time'],
  ['offered_wage', 'draftWage', 'number'],
  ['wage_type', 'draftWageType', 'wageType'],
  ['payment_basis', 'draftPaymentBasis', 'paymentBasis'],
  ['area', 'draftArea', 'text'],
];

export default function VoiceAgentSheet({ open, onClose }) {
  const { lang, user } = useAuth();
  const { pathname } = useLocation();
  const assignmentId = pathname.match(/\/assignments\/([0-9a-f-]+)/i)?.[1] || null;
  const [health, setHealth] = useState(null);
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');
  const [text, setText] = useState('');
  const [interimTranscript, setInterimTranscript] = useState('');
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [pendingAction, setPendingAction] = useState(null);
  const [draft, setDraft] = useState(null);
  const [skills, setSkills] = useState([]);
  const [editingField, setEditingField] = useState(null);
  const [editingValue, setEditingValue] = useState('');
  const [busy, setBusy] = useState(false);
  const [cancelArmed, setCancelArmed] = useState(false);
  const recognitionRef = useRef(null);
  const finalTranscriptRef = useRef('');
  const interimTranscriptRef = useRef('');
  const submitOnEndRef = useRef(false);
  const SpeechRecognition = getSpeechRecognitionConstructor();
  const llmReady = health?.services?.llm === 'ok';
  const voiceReady = llmReady && Boolean(SpeechRecognition);
  const unavailable = health !== null && !voiceReady;

  useEffect(() => {
    if (!open) return undefined;
    let active = true;
    fetchHealth().then((result) => {
      if (active) setHealth(result);
    });
    if (user?.is_employer) {
      apiFetch('/api/skills')
        .then((result) => {
          if (active) setSkills(result.skills || []);
        })
        .catch((err) => {
          if (active) setError(err.message);
        });
    }
    return () => {
      active = false;
    };
  }, [open, user?.is_employer]);

  const sendTypedMessage = useCallback(async (value) => {
    const message = value.trim();
    if (!message || busy) return;
    setError('');
    setBusy(true);
    setStatus('thinking');
    try {
      const result = await apiFetch('/api/agent/message', {
        method: 'POST',
        body: JSON.stringify({
          message,
          conversation_id: conversationId,
          ...(assignmentId ? { assignment_id: assignmentId } : {}),
        }),
      });
      setConversationId(result.conversation_id);
      setMessages((items) => [
        ...items,
        { role: 'user', text: message },
        { role: 'assistant', text: result.reply_text },
      ]);
      setPendingAction(result.pending_action || null);
      if (result.ui_hints?.job_draft) setDraft(result.ui_hints.job_draft);
      const spokenText = result.pending_action?.readback || result.reply_text;
      const spoken = speakInBrowser(spokenText, lang, {
        onStart: () => setStatus('speaking'),
        onEnd: () => setStatus('idle'),
      });
      setStatus(spoken ? 'speaking' : 'idle');
      setText('');
    } catch (err) {
      setStatus('idle');
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }, [assignmentId, busy, conversationId, lang]);

  const startRecognition = useCallback(() => {
    if (!voiceReady || busy || pendingAction || recognitionRef.current) return;
    if (!SpeechRecognition) {
      setError(t('voiceBrowserUnsupported', lang));
      setStatus('unavailable');
      return;
    }

    setError('');
    setCancelArmed(false);
    setInterimTranscript('');
    finalTranscriptRef.current = '';
    interimTranscriptRef.current = '';
    submitOnEndRef.current = true;
    window.speechSynthesis?.cancel();
    const recognition = new SpeechRecognition();
    recognition.lang = getSpeechLanguage(lang);
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => {
      let finalText = '';
      let interimText = '';
      for (let index = 0; index < event.results.length; index += 1) {
        const result = event.results[index];
        const transcript = result[0]?.transcript || '';
        if (result.isFinal) finalText += transcript;
        else interimText += transcript;
      }
      finalTranscriptRef.current = finalText;
      interimTranscriptRef.current = interimText;
      setInterimTranscript(`${finalText}${interimText}`.trim());
    };
    recognition.onerror = (event) => {
      submitOnEndRef.current = false;
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setError(t('micDenied', lang));
      } else if (event.error === 'no-speech') {
        setError(t('voiceNoSpeech', lang));
      } else if (event.error !== 'aborted') {
        setError(t('voiceNotSetUp', lang));
      }
    };
    recognition.onend = () => {
      recognitionRef.current = null;
      setStatus('idle');
      setCancelArmed(false);
      const shouldSubmit = submitOnEndRef.current;
      submitOnEndRef.current = false;
      const transcript = `${finalTranscriptRef.current} ${interimTranscriptRef.current}`.trim();
      setInterimTranscript('');
      finalTranscriptRef.current = '';
      interimTranscriptRef.current = '';
      if (shouldSubmit && transcript) {
        void sendTypedMessage(transcript);
      } else if (shouldSubmit) {
        setError(t('voiceNoSpeech', lang));
      }
    };
    recognitionRef.current = recognition;
    try {
      recognition.start();
      setStatus('listening');
      navigator.vibrate?.(12);
    } catch {
      recognitionRef.current = null;
      submitOnEndRef.current = false;
      setStatus('idle');
      setError(t('voiceNotSetUp', lang));
    }
  }, [SpeechRecognition, busy, lang, pendingAction, sendTypedMessage, voiceReady]);

  const stopRecognition = useCallback(() => {
    if (!recognitionRef.current) return;
    navigator.vibrate?.(12);
    recognitionRef.current.stop();
  }, []);

  const cancelRecognition = useCallback(() => {
    submitOnEndRef.current = false;
    setCancelArmed(false);
    setInterimTranscript('');
    finalTranscriptRef.current = '';
    interimTranscriptRef.current = '';
    if (recognitionRef.current) recognitionRef.current.abort();
    else setStatus('idle');
  }, []);

  const toggleRecognition = useCallback(() => {
    if (status === 'listening') stopRecognition();
    else startRecognition();
  }, [startRecognition, status, stopRecognition]);

  useEffect(() => () => {
    submitOnEndRef.current = false;
    recognitionRef.current?.abort();
    window.speechSynthesis?.cancel();
  }, []);

  useEffect(() => {
    if (open) return;
    submitOnEndRef.current = false;
    recognitionRef.current?.abort();
    window.speechSynthesis?.cancel();
    setStatus('idle');
    setInterimTranscript('');
  }, [open]);

  async function resolveAction(confirm) {
    if (!pendingAction || busy) return;
    setBusy(true);
    setError('');
    try {
      const actionPath = `/api/actions/${pendingAction.token}/${confirm ? 'confirm' : 'cancel'}`;
      const result = await apiFetch(actionPath, { method: 'POST' });
      setMessages((items) => [
        ...items,
        {
          role: 'assistant',
          text: confirm ? t('actionConfirmed', lang) : t('actionCancelled', lang),
        },
      ]);
      if (confirm && result.result?.status === 'published' && draft) {
        setDraft((current) => ({ ...current, status: 'published' }));
      }
      setPendingAction(null);
      window.speechSynthesis?.cancel();
      setStatus('idle');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function beginEdit(key) {
    setEditingField(key);
    setEditingValue(draft?.[key] ?? '');
  }

  async function saveDraftField(key) {
    if (!draft?.id) return;
    setError('');
    setBusy(true);
    try {
      let value = editingValue;
      const patch = {};
      if (key === 'skill_id' || key === 'workers_required') value = Number(value);
      if (key === 'offered_wage') value = value === '' ? null : Number(value);
      if (key === 'area') {
        const response = await apiFetch(`/api/location/search?q=${encodeURIComponent(value)}`);
        const location = (response.results || []).find(
          (item) => item.area.toLowerCase() === value.trim().toLowerCase(),
        );
        if (!location) {
          setError(t('areaNotFound', lang));
          return;
        }
        Object.assign(patch, {
          area: location.area,
          city: location.city,
          lat: location.lat,
          lng: location.lng,
        });
      } else {
        patch[key] = value;
      }
      const updated = await apiFetch(`/api/jobs/${draft.id}`, {
        method: 'PATCH',
        body: JSON.stringify(patch),
      });
      setDraft(updated);
      setEditingField(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function formatDraftValue(key) {
    const value = draft?.[key];
    if (value === null || value === undefined || value === '') return t('notSet', lang);
    if (key === 'skill_id') {
      const skill = skills.find((item) => item.id === value);
      return skill?.[`name_${lang}`] || draft[`skill_name_${lang}`] || value;
    }
    const labels = {
      wage_type: {
        per_day: 'perDay',
        per_hour: 'perHour',
        per_unit: 'perUnit',
        fixed_project: 'fixedProject',
      },
      payment_basis: {
        per_worker: 'basisChoice_per_worker',
        per_team: 'basisChoice_per_team',
        per_unit: 'basisChoice_per_unit',
        fixed_project: 'basisChoice_fixed_project',
      },
    };
    return labels[key]?.[value] ? t(labels[key][value], lang) : String(value);
  }

  function draftInputType(type) {
    if (type === 'skill') return 'select';
    if (type === 'wageType' || type === 'paymentBasis') return 'select';
    return type;
  }

  const currentStatus = unavailable ? 'unavailable' : status;
  const statusText = {
    idle: t('speak', lang),
    listening: t('voiceListening', lang),
    thinking: t('voiceThinking', lang),
    speaking: t('voiceSpeaking', lang),
    unavailable: t('voiceUnavailable', lang),
  }[currentStatus];

  return (
    <Sheet open={open} onClose={onClose} title={t('voiceAgentTitle', lang)}>
      {unavailable && (
        <div
          className="mb-4 rounded-2xl p-3.5 text-sm font-medium border"
          style={{ background: 'var(--lavender-soft)', borderColor: 'var(--lavender)', color: 'var(--navy)' }}
          role="status"
        >
          {!SpeechRecognition && <p>{t('voiceBrowserUnsupported', lang)}</p>}
          {!llmReady && <p>{t('voiceAgentNotConfigured', lang)}</p>}
        </div>
      )}

      <div className="voice-agent-transcript" aria-live="polite">
        {messages.map((message, index) => (
          <p
            key={`${index}-${message.role}`}
            className={`voice-message voice-message-${message.role}`}
          >
            {message.text}
          </p>
        ))}
      </div>

      <div className="voice-agent-control">
        <button
          type="button"
          className={`bol-button bol-state-${currentStatus}${cancelArmed ? ' bol-cancel-armed' : ''}`}
          aria-label={t('speak', lang)}
          aria-pressed={status === 'listening'}
          onPointerDown={(event) => {
            if (voiceReady && !busy) {
              event.currentTarget.setPointerCapture?.(event.pointerId);
              startRecognition();
            }
          }}
          onPointerUp={(event) => {
            if (event.currentTarget.hasPointerCapture?.(event.pointerId)) {
              event.currentTarget.releasePointerCapture(event.pointerId);
            }
            if (cancelArmed) cancelRecognition();
            else stopRecognition();
          }}
          onPointerMove={(event) => {
            if (status !== 'listening') return;
            const rect = event.currentTarget.getBoundingClientRect();
            setCancelArmed(event.clientY < rect.top - 45);
          }}
          onPointerCancel={cancelRecognition}
          onKeyDown={(event) => {
            if ((event.key === 'Enter' || event.key === ' ') && !event.repeat) {
              event.preventDefault();
              startRecognition();
            }
          }}
          onKeyUp={(event) => {
            if (event.key === 'Enter' || event.key === ' ') stopRecognition();
          }}
          disabled={!voiceReady || busy || Boolean(pendingAction)}
        >
          <span aria-hidden="true">{currentStatus === 'speaking' ? '◖))' : '🎤'}</span>
        </button>
        <div className="voice-wave" aria-hidden="true">
          {Array.from({ length: 7 }, (_, index) => <span key={index} />)}
        </div>
        <p className="font-bold mt-2" role="status">{statusText}</p>
        {status === 'listening' && (
          <button type="button" className="text-sm underline mt-2" onClick={cancelRecognition}>
            {cancelArmed ? t('releaseToCancel', lang) : t('cancelSpeech', lang)}
          </button>
        )}
        {voiceReady && (
          <button
            type="button"
            className="text-sm underline mt-1"
            onClick={toggleRecognition}
            disabled={busy || Boolean(pendingAction)}
          >
            {t('tapToToggle', lang)}
          </button>
        )}
      </div>

      {interimTranscript && (
        <p className="voice-message voice-message-interim" aria-live="polite">
          {interimTranscript}
        </p>
      )}
      {error && (
        <p
          className="my-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold border"
          role="alert"
          style={{ color: 'var(--laal)', background: 'var(--laal-soft)', borderColor: 'rgba(201,59,59,0.3)' }}
        >
          {error}
        </p>
      )}

      <ConfirmCard
        action={pendingAction}
        lang={lang}
        onConfirm={() => resolveAction(true)}
        onCancel={() => resolveAction(false)}
        busy={busy}
      />

      {draft?.id && user?.is_employer && (
        <section className="mt-5 border-t pt-4" style={{ borderColor: 'var(--rekha)' }}>
          <h3 className="font-bold mb-2">{t('draftDetails', lang)}</h3>
          <p className="text-sm mb-3">{t('tapToEdit', lang)}</p>
          {DRAFT_FIELDS.map(([key, labelKey, type]) => (
            <div key={key} className="border-b py-2" style={{ borderColor: 'var(--rekha)' }}>
              <button
                type="button"
                className="flex w-full justify-between text-left py-2"
                onClick={() => beginEdit(key)}
              >
                <span>{t(labelKey, lang)}</span>
                <span className="font-bold">{formatDraftValue(key)}　✎</span>
              </button>
              {editingField === key && (
                <div className="flex gap-2 pb-2">
                  {draftInputType(type) === 'select' ? (
                    <select
                      className="min-h-12 flex-1 rounded-xl border p-2"
                      value={editingValue}
                      onChange={(event) => setEditingValue(event.target.value)}
                    >
                      {type === 'skill' && skills.map((skill) => (
                        <option key={skill.id} value={skill.id}>{skill[`name_${lang}`]}</option>
                      ))}
                      {type === 'wageType' && ['per_day', 'per_hour', 'per_unit', 'fixed_project'].map((value) => (
                        <option key={value} value={value}>{t(value === 'per_day' ? 'perDay' : value === 'per_hour' ? 'perHour' : value === 'per_unit' ? 'perUnit' : 'fixedProject', lang)}</option>
                      ))}
                      {type === 'paymentBasis' && ['per_worker', 'per_team', 'per_unit', 'fixed_project'].map((value) => (
                        <option key={value} value={value}>{t(`basisChoice_${value}`, lang)}</option>
                      ))}
                    </select>
                  ) : (
                    <input
                      aria-label={t(labelKey, lang)}
                      type={type}
                      className="min-h-12 min-w-0 flex-1 rounded-xl border p-2"
                      value={editingValue}
                      onChange={(event) => setEditingValue(event.target.value)}
                    />
                  )}
                  <button
                    type="button"
                    className="min-h-12 rounded-xl px-3 font-bold"
                    style={{ background: 'var(--neel)', color: 'white' }}
                    disabled={busy}
                    onClick={() => saveDraftField(key)}
                  >
                    {t('save', lang)}
                  </button>
                </div>
              )}
            </div>
          ))}
        </section>
      )}

      <form
        className="mt-5 pt-4 border-t"
        style={{ borderColor: 'var(--rekha)' }}
        onSubmit={(event) => {
          event.preventDefault();
          void sendTypedMessage(text);
        }}
      >
        <label htmlFor="agent-message" className="block font-bold mb-2 text-base" style={{ color: 'var(--navy)' }}>
          {t('typeMessage', lang)}
        </label>
        <textarea
          id="agent-message"
          className="kk-input min-h-20"
          value={text}
          maxLength={5000}
          onChange={(event) => setText(event.target.value)}
          disabled={!llmReady || busy || Boolean(pendingAction)}
        />
        <button
          type="submit"
          className="w-full min-h-14 rounded-2xl font-extrabold mt-3 kk-btn-orange disabled:opacity-50"
          disabled={!llmReady || busy || Boolean(pendingAction) || !text.trim()}
        >
          {t('sendMessage', lang)}
        </button>
      </form>
    </Sheet>
  );
}
