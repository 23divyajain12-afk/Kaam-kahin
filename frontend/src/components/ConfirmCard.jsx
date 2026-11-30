import React from 'react';
import { t } from '../lib/i18n';

export default function ConfirmCard({ action, lang, onConfirm, onCancel, busy }) {
  if (!action) return null;

  return (
    <section
      className="rounded-2xl border-2 p-4 mt-4 shadow-sm"
      style={{ borderColor: 'var(--orange)', background: '#FFF9EE', color: 'var(--navy)' }}
      aria-label={t('confirmAction', lang)}
      aria-live="assertive"
    >
      <p className="font-bold mb-4" style={{ fontSize: 19, lineHeight: 1.5 }}>
        {action.readback}
      </p>
      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          className="min-h-14 rounded-xl font-extrabold kk-btn-orange"
          disabled={busy}
          onClick={onConfirm}
        >
          {t('confirmAction', lang)}
        </button>
        <button
          type="button"
          className="min-h-14 rounded-xl font-bold border-2"
          style={{ borderColor: 'var(--rekha)', background: 'var(--kagaz)', color: 'var(--navy)' }}
          disabled={busy}
          onClick={onCancel}
        >
          {t('cancelAction', lang)}
        </button>
      </div>
    </section>
  );
}
