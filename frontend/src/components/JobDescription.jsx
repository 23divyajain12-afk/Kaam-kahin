import React, { useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';
import { t } from '../lib/i18n';

export default function JobDescription({ description, lang }) {
  const [translatedText, setTranslatedText] = useState('');
  const [showTranslation, setShowTranslation] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setTranslatedText('');
    setShowTranslation(false);
  }, [description, lang]);

  if (!description) return null;

  async function toggleTranslation() {
    if (translatedText) {
      setShowTranslation((current) => !current);
      return;
    }

    setBusy(true);
    setError('');
    try {
      const result = await apiFetch('/api/translate', {
        method: 'POST',
        body: JSON.stringify({ text: description, target_language: lang }),
      });
      setTranslatedText(result.translated_text);
      setShowTranslation(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-2">
      <p aria-live="polite">{showTranslation ? translatedText : description}</p>
      <button
        type="button"
        className="text-sm underline mt-1"
        disabled={busy}
        onClick={toggleTranslation}
      >
        {busy
          ? t('translationLoading', lang)
          : translatedText
            ? t(showTranslation ? 'showOriginalDescription' : 'showTranslation', lang)
            : t('translateDescription', lang)}
      </button>
      {error && <p role="alert" className="text-sm mt-1" style={{ color: 'var(--laal)' }}>{error}</p>}
    </div>
  );
}
