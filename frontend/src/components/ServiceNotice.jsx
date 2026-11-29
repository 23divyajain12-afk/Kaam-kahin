import React, { useState } from 'react';
import { getSpeechRecognitionConstructor } from '../lib/browserSpeech';

/**
 * Quiet one-line notice for unconfigured services.
 * Shows detail on tap, as per UI_UX_DESIGN.md §6.1.
 */
export default function ServiceNotice({ health, lang }) {
  const [expanded, setExpanded] = useState(false);

  const speechUnsupported = !getSpeechRecognitionConstructor();
  if (!health || (health.status === 'ok' && !speechUnsupported)) return null;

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
      voiceNotSetUp: 'इस ब्राउज़र में बोलकर उपयोग उपलब्ध नहीं है। आप टाइप कर सकते हैं।',
      serverStarting: 'सर्वर शुरू हो रहा है…',
      degraded: 'कुछ सेवाएँ सेट नहीं हैं।',
    },
    mr: {
      voiceNotSetUp: 'या ब्राउझरमध्ये बोलून वापरता येत नाही. तुम्ही टाइप करू शकता.',
      serverStarting: 'सर्व्हर सुरू होत आहे…',
      degraded: 'काही सेवा सेट नाहीत.',
    },
    en: {
      voiceNotSetUp: 'Browser speech is unavailable here. You can still type.',
      serverStarting: 'Server is starting…',
      degraded: 'Some services are not configured.',
    },
  };
  const l = labels[lang] || labels.hi;

  let message = l.degraded;
  if (health.status === 'unreachable') {
    message = l.serverStarting;
  } else if (
    (speechUnsupported || health.services?.llm !== 'ok') &&
    unconfigured.every(([key]) => key === 'llm') &&
    hasErrors.length === 0
  ) {
    message = l.voiceNotSetUp;
  }

  const serviceNameMap = {
    database: 'Database',
    llm: 'AI Agent (Gemini)',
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
