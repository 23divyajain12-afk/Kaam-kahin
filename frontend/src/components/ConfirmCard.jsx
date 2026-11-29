import React from 'react';
import { t } from '../lib/i18n';

export default function ConfirmCard({ action, lang, onConfirm, onCancel, busy }) {
  if (!action) return null;

  return (
    <section
      className="rounded-2xl border p-4 mt-4"
      style={{ borderColor: 'var(--haldi)', background: 'var(--kagaz)' }}
      aria-label={t('confirmAction', lang)}
      aria-live="assertive"
    >
      <p className="font-bold mb-4" style={{ fontSize: 20, lineHeight: 1.5 }}>
        {action.readback}
      </p>
      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          className="min-h-16 rounded-xl font-bold"
          style={{ background: 'var(--neel)', color: 'white' }}
          disabled={busy}
          onClick={onConfirm}
        >
          {t('confirmAction', lang)}
        </button>
        <button
          type="button"
          className="min-h-16 rounded-xl font-bold"
          style={{ border: '2px solid var(--rekha)' }}
          disabled={busy}
          onClick={onCancel}
        >
          {t('cancelAction', lang)}
        </button>
      </div>
    </section>
  );
}
