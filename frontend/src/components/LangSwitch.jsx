import React from 'react';
import { LANGUAGES } from '../lib/i18n';

/**
 * Language picker — each button shows the language name in its own script.
 */
export default function LangSwitch({ current, onChange, variant = 'light' }) {
  const isDark = variant === 'dark';

  return (
    <div className="flex gap-2.5 justify-center flex-wrap">
      {LANGUAGES.map((lang) => {
        const active = lang.code === current;
        return (
          <button
            key={lang.code}
            type="button"
            onClick={() => onChange(lang.code)}
            className="px-5 rounded-2xl font-mukta font-extrabold text-lg transition-all duration-200 active:scale-95"
            style={{
              minHeight: 56,
              minWidth: 102,
              background: active
                ? 'linear-gradient(135deg, #FFBD50 0%, #FF9F35 60%, #FF8B32 100%)'
                : isDark
                  ? 'rgba(255, 255, 255, 0.08)'
                  : 'var(--kagaz)',
              color: active
                ? '#1A1333'
                : isDark
                  ? '#FFFFFF'
                  : 'var(--navy)',
              border: active
                ? '2px solid #FFBD50'
                : isDark
                  ? '1.5px solid rgba(174, 184, 255, 0.32)'
                  : '2px solid var(--rekha)',
              boxShadow: active ? '0 6px 18px rgba(255, 159, 53, 0.28)' : 'none',
            }}
          >
            {lang.label}
          </button>
        );
      })}
    </div>
  );
}
