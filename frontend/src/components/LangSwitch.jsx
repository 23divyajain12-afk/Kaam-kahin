import React from 'react';
import { LANGUAGES } from '../lib/i18n';

/**
 * Language picker — each button shows the language name in its own script.
 * 64 px touch target as per UI_UX_DESIGN.md §6.1.
 */
export default function LangSwitch({ current, onChange }) {
  return (
    <div className="flex gap-3 justify-center flex-wrap">
      {LANGUAGES.map((lang) => (
        <button
          key={lang.code}
          onClick={() => onChange(lang.code)}
          className="px-5 rounded-[14px] font-mukta font-bold text-xl transition-colors"
          style={{
            minHeight: 64,
            minWidth: 100,
            background: lang.code === current ? 'var(--neel)' : 'var(--kagaz)',
            color: lang.code === current ? 'var(--kagaz)' : 'var(--neel)',
            border: `2px solid var(--${lang.code === current ? 'neel' : 'rekha'})`,
          }}
        >
          {lang.label}
        </button>
      ))}
    </div>
  );
}
