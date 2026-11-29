import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { t } from '../lib/i18n';
import { fetchHealth } from '../lib/health';
import { getSpeechRecognitionConstructor } from '../lib/browserSpeech';
import VoiceAgentSheet from './VoiceAgentSheet';

export default function BottomNav({ role = 'worker', lang = 'hi', active }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [agentOpen, setAgentOpen] = React.useState(false);
  const [health, setHealth] = React.useState(null);
  const SpeechRecognition = getSpeechRecognitionConstructor();
  const voiceAvailable = Boolean(SpeechRecognition) && health?.services?.llm === 'ok';
  const browserSpeechUnsupported = health !== null && !SpeechRecognition;
  const agentNotConfigured = health !== null && health.services?.llm !== 'ok';
  const workLabel = role === 'employer' ? t('employerWork', lang) : t('findWork', lang);
  const workPath = role === 'employer' ? '/employer/home' : '/worker/home';
  const activeTab = active || (
    pathname === '/my-work'
      ? 'myWork'
      : pathname.includes('/profile') || pathname.includes('/skills') || pathname === '/location'
        ? 'profile'
        : 'work'
  );

  React.useEffect(() => {
    let active = true;
    fetchHealth().then((health) => {
      if (active) setHealth(health);
    });
    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <nav
        className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-[440px] h-20 flex items-center justify-around border-t z-40"
        style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}
        aria-label="Main navigation"
      >
        <button type="button" onClick={() => navigate(workPath)} className="flex-1 h-16 px-1" style={{ color: activeTab === 'work' ? 'var(--neel)' : 'var(--dhuan)' }}>
          <strong className="block">{workLabel}</strong>
        </button>
        <button type="button" onClick={() => navigate('/my-work')} className="flex-1 h-16 px-1" style={{ color: pathname === '/my-work' ? 'var(--neel)' : 'var(--dhuan)' }}>
          <strong className="block">{t('myWork', lang)}</strong>
        </button>
        <div className="flex-none flex flex-col items-center">
          <button
            type="button"
            onClick={() => setAgentOpen(true)}
            className={`bol-nav-button w-14 h-14 rounded-full text-xl shrink-0 disabled:opacity-50${voiceAvailable ? '' : ' bol-state-unavailable'}`}
            style={voiceAvailable ? { background: 'var(--haldi)', color: 'var(--syahi)' } : undefined}
            aria-label={t('speak', lang)}
            aria-expanded={agentOpen}
            disabled={!voiceAvailable}
            title={
              voiceAvailable
                ? t('speak', lang)
                : !SpeechRecognition
                  ? t('voiceBrowserUnsupported', lang)
                  : t('voiceAgentNotConfigured', lang)
            }
          >
            🎤
          </button>
          <span className="text-xs">{voiceAvailable ? t('speak', lang) : t('voiceUnavailable', lang)}</span>
        </div>
        <button type="button" onClick={() => navigate(role === 'employer' ? '/employer/profile' : '/worker/profile')} className="flex-1 h-16 px-1" style={{ color: activeTab === 'profile' ? 'var(--neel)' : 'var(--dhuan)' }}>
          <strong className="block">{t('myProfile', lang)}</strong>
        </button>
      </nav>
      {health !== null && (browserSpeechUnsupported || agentNotConfigured) && (
        <div
          className="fixed bottom-20 left-1/2 z-40 w-full max-w-[440px] -translate-x-1/2 px-3 py-2 text-center text-xs"
          style={{ background: 'var(--kagaz)', color: 'var(--dhuan)' }}
          role="status"
        >
          {browserSpeechUnsupported && <p>{t('voiceBrowserUnsupported', lang)}</p>}
          {agentNotConfigured && <p>{t('voiceAgentNotConfigured', lang)}</p>}
        </div>
      )}
      <VoiceAgentSheet open={agentOpen} onClose={() => setAgentOpen(false)} />
    </>
  );
}
