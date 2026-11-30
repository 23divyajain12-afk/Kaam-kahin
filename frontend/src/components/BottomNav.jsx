import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { t } from '../lib/i18n';
import { fetchHealth } from '../lib/health';
import { getSpeechRecognitionConstructor } from '../lib/browserSpeech';
import VoiceAgentSheet from './VoiceAgentSheet';

function BriefcaseIcon({ active }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={active ? 2.4 : 2} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="2" y="7" width="20" height="14" rx="3" />
      <path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2" />
      <path d="M2 12h20" />
    </svg>
  );
}

function ClipboardIcon({ active }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={active ? 2.4 : 2} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2" />
      <rect x="9" y="3" width="6" height="4" rx="1" />
      <path d="M9 12h6" />
      <path d="M9 16h4" />
    </svg>
  );
}

function UserIcon({ active }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={active ? 2.4 : 2} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
    </svg>
  );
}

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
    pathname === '/my-work' || pathname.startsWith('/assignments/')
      ? 'myWork'
      : pathname.includes('/profile') || pathname.includes('/skills') || pathname === '/location'
        ? 'profile'
        : 'work'
  );

  React.useEffect(() => {
    let mounted = true;
    fetchHealth().then((result) => {
      if (mounted) setHealth(result);
    });
    return () => {
      mounted = false;
    };
  }, []);

  React.useEffect(() => {
    const onOpenVoice = () => setAgentOpen(true);
    window.addEventListener('kk:open-voice', onOpenVoice);
    return () => window.removeEventListener('kk:open-voice', onOpenVoice);
  }, []);

  const navBtnClass = (isActive) =>
    `flex-1 h-16 px-1 flex flex-col items-center justify-center gap-0.5 rounded-2xl transition-colors ${
      isActive ? 'font-extrabold' : 'font-medium opacity-75 hover:opacity-100'
    }`;

  return (
    <>
      <nav
        className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-[600px] h-20 flex items-center justify-around px-2 border-t z-40 sm:rounded-t-2xl"
        style={{
          background: '#10132D',
          borderColor: 'rgba(174, 184, 255, 0.18)',
          boxShadow: '0 -8px 28px rgba(16, 19, 45, 0.25)',
        }}
        aria-label="Main navigation"
      >
        <button
          type="button"
          onClick={() => navigate(workPath)}
          className={navBtnClass(activeTab === 'work')}
          style={{
            color: activeTab === 'work' ? '#FF9F35' : '#AEB8FF',
            background: activeTab === 'work' ? 'rgba(255, 159, 53, 0.12)' : 'transparent',
          }}
        >
          <BriefcaseIcon active={activeTab === 'work'} />
          <strong className="block text-xs leading-tight truncate max-w-full">{workLabel}</strong>
        </button>

        <button
          type="button"
          onClick={() => navigate('/my-work')}
          className={navBtnClass(activeTab === 'myWork')}
          style={{
            color: activeTab === 'myWork' ? '#FF9F35' : '#AEB8FF',
            background: activeTab === 'myWork' ? 'rgba(255, 159, 53, 0.12)' : 'transparent',
          }}
        >
          <ClipboardIcon active={activeTab === 'myWork'} />
          <strong className="block text-xs leading-tight truncate max-w-full">{t('myWork', lang)}</strong>
        </button>

        <div className="flex-none flex flex-col items-center -mt-4 px-2">
          <button
            type="button"
            onClick={() => setAgentOpen(true)}
            className={`bol-nav-button w-14 h-14 rounded-full text-2xl shrink-0 flex items-center justify-center border-4 disabled:opacity-60${voiceAvailable ? '' : ' bol-state-unavailable'}`}
            style={{
              borderColor: '#10132D',
              ...(voiceAvailable
                ? {
                    background: 'linear-gradient(135deg, #FFBD50 0%, #FF9F35 60%, #FF8B32 100%)',
                    color: '#1A1333',
                    boxShadow: '0 6px 20px rgba(255, 159, 53, 0.45)',
                  }
                : {}),
            }}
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
          <span
            className="text-[11px] font-bold mt-0.5 leading-none"
            style={{ color: voiceAvailable ? '#FFBD50' : '#9AA3BA' }}
          >
            {voiceAvailable ? t('speak', lang) : t('voiceUnavailable', lang)}
          </span>
        </div>

        <button
          type="button"
          onClick={() => navigate(role === 'employer' ? '/employer/profile' : '/worker/profile')}
          className={navBtnClass(activeTab === 'profile')}
          style={{
            color: activeTab === 'profile' ? '#FF9F35' : '#AEB8FF',
            background: activeTab === 'profile' ? 'rgba(255, 159, 53, 0.12)' : 'transparent',
          }}
        >
          <UserIcon active={activeTab === 'profile'} />
          <strong className="block text-xs leading-tight truncate max-w-full">{t('myProfile', lang)}</strong>
        </button>
      </nav>

      {health !== null && (browserSpeechUnsupported || agentNotConfigured) && (
        <div
          className="fixed bottom-20 left-1/2 z-30 w-full max-w-[600px] -translate-x-1/2 px-3 py-1 text-center text-xs border-t"
          style={{
            background: '#191B3D',
            color: '#AEB8FF',
            borderColor: 'rgba(174, 184, 255, 0.14)',
          }}
          role="status"
        >
          {browserSpeechUnsupported && <p className="truncate">{t('voiceBrowserUnsupported', lang)}</p>}
          {agentNotConfigured && <p className="truncate">{t('voiceAgentNotConfigured', lang)}</p>}
        </div>
      )}

      <VoiceAgentSheet open={agentOpen} onClose={() => setAgentOpen(false)} />
    </>
  );
}
