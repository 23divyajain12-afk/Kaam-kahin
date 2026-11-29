import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { t } from '../lib/i18n';
import { fetchHealth } from '../lib/health';
import { getSpeechRecognitionConstructor } from '../lib/browserSpeech';
import VoiceAgentSheet from './VoiceAgentSheet';

export default function BottomNav({ role = 'worker', lang = 'hi', active = 'work' }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [agentOpen, setAgentOpen] = React.useState(false);
  const [voiceAvailable, setVoiceAvailable] = React.useState(false);
  const workLabel = role === 'employer' ? t('employerWork', lang) : t('findWork', lang);
  const workPath = role === 'employer' ? '/employer/home' : '/worker/home';

  React.useEffect(() => {
    let active = true;
    fetchHealth().then((health) => {
      if (active) {
        setVoiceAvailable(
          Boolean(getSpeechRecognitionConstructor()) && health.services?.llm === 'ok',
        );
      }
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
        <button type="button" onClick={() => navigate(workPath)} className="flex-1 h-16 px-1" style={{ color: active === 'work' ? 'var(--neel)' : 'var(--dhuan)' }}>
          <strong className="block">{workLabel}</strong>
        </button>
        <button type="button" onClick={() => navigate('/my-work')} className="flex-1 h-16 px-1" style={{ color: pathname === '/my-work' ? 'var(--neel)' : 'var(--dhuan)' }}>
          <strong className="block">{t('myWork', lang)}</strong>
        </button>
        <div className="flex-none flex flex-col items-center">
          <button
            type="button"
            onClick={() => setAgentOpen(true)}
            className={`bol-nav-button w-14 h-14 rounded-full text-xl shrink-0${voiceAvailable ? '' : ' bol-state-unavailable'}`}
            style={voiceAvailable ? { background: 'var(--haldi)', color: 'var(--syahi)' } : undefined}
            aria-label={t('speak', lang)}
            aria-expanded={agentOpen}
          >
            🎤
          </button>
          <span className="text-xs">{t('speak', lang)}</span>
        </div>
        <button type="button" onClick={() => navigate(role === 'employer' ? '/employer/profile' : '/worker/profile')} className="flex-1 h-16 px-1" style={{ color: active === 'profile' ? 'var(--neel)' : 'var(--dhuan)' }}>
          <strong className="block">{t('myProfile', lang)}</strong>
        </button>
      </nav>
      <VoiceAgentSheet open={agentOpen} onClose={() => setAgentOpen(false)} />
    </>
  );
}
