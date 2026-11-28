import React, { useState } from 'react';

/**
 * Quiet one-line notice for unconfigured services.
 * Shows detail on tap, as per UI_UX_DESIGN.md §6.1.
 */
export default function ServiceNotice({ health, lang }) {
  const [expanded, setExpanded] = useState(false);

  if (!health || health.status === 'ok') return null;

  const unconfigured = health.services
    ? Object.entries(health.services).filter(([, v]) => v === 'not_configured')
    : [];

  const hasErrors = health.services
    ? Object.entries(health.services).filter(([, v]) => v === 'error')
    : [];

  if (unconfigured.length === 0 && hasErrors.length === 0 && health.status !== 'unreachable') {
    return null;
  }

  const labels = {
    hi: {
      voiceNotSetUp: 'आवाज़ अभी सेट नहीं है।',
      serverStarting: 'सर्वर शुरू हो रहा है…',
      degraded: 'कुछ सेवाएँ सेट नहीं हैं।',
    },
    mr: {
      voiceNotSetUp: 'आवाज सध्या सुरू नाही.',
      serverStarting: 'सर्व्हर सुरू होत आहे…',
      degraded: 'काही सेवा सेट नाहीत.',
    },
    en: {
      voiceNotSetUp: 'Voice is not set up yet.',
      serverStarting: 'Server is starting…',
      degraded: 'Some services are not configured.',
    },
  };
  const l = labels[lang] || labels.hi;

  let message = l.degraded;
  if (health.status === 'unreachable') {
    message = l.serverStarting;
  } else if (
    unconfigured.length > 0 &&
    unconfigured.every(([k]) => k === 'stt' || k === 'tts')
  ) {
    message = l.voiceNotSetUp;
  }

  const serviceNameMap = {
    database: 'Database',
    stt: 'Voice (STT)',
    tts: 'Voice (TTS)',
    llm: 'AI Agent (LLM)',
    geocoding: 'Geocoding',
  };

  return (
    <button
      onClick={() => setExpanded(!expanded)}
      className="w-full text-left"
      style={{ color: 'var(--dhuan)' }}
    >
      <div className="flex items-center gap-2 text-base font-mukta font-medium">
        <span className="text-lg">ⓘ</span>
        <span>{message}</span>
      </div>
      {expanded && (
        <ul className="mt-2 ml-7 text-sm space-y-1" style={{ color: 'var(--dhuan)' }}>
          {unconfigured.map(([k]) => (
            <li key={k}>{serviceNameMap[k] || k}: not configured</li>
          ))}
          {hasErrors.map(([k]) => (
            <li key={k}>{serviceNameMap[k] || k}: error</li>
          ))}
        </ul>
      )}
    </button>
  );
}
