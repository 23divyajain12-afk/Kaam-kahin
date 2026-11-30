import React, { useEffect, useState } from 'react';
import { useAuth } from '../app/AuthContext';
import { apiFetch } from '../lib/api';
import { t } from '../lib/i18n';

export default function ProfileRatings({ userId, role, lang }) {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState('');
  const [reported, setReported] = useState('');

  async function load() {
    try {
      setSummary(await apiFetch(`/api/users/${userId}/ratings?role=${role}`));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, [userId, role]);

  async function report(ratingId) {
    setError('');
    try {
      await apiFetch(`/api/ratings/${ratingId}/report`, {
        method: 'POST',
        body: JSON.stringify({ description: '' }),
      });
      setReported(t('reviewReported', lang));
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!summary) {
    return error ? <p role="alert" className="worker-error text-sm">{error}</p> : null;
  }

  return (
    <section className="kk-card p-5 space-y-3">
      <div className="flex items-center justify-between gap-3">
        <h2 className="font-extrabold text-lg" style={{ color: 'var(--navy)' }}>{t('ratings', lang)}</h2>
        <span
          className="px-3 py-1 rounded-full font-extrabold text-base"
          style={{ background: '#FFF4E0', color: '#9A5700' }}
        >
          ★ {summary.rating_avg.toFixed(1)} · {summary.rating_count} {t('ratingCountLabel', lang)}
        </span>
      </div>

      {Object.keys(summary.category_averages || {}).length > 0 && (
        <div className="flex flex-wrap gap-2">
          {Object.entries(summary.category_averages || {}).map(([category, average]) => (
            <span
              key={category}
              className="px-3 py-1.5 rounded-xl text-xs font-bold"
              style={{ background: 'var(--lavender-soft)', color: 'var(--navy)' }}
            >
              {t(`ratingCategory_${category}`, lang)} · {Math.round(average * 100)}%
            </span>
          ))}
        </div>
      )}

      {summary.ratings.slice(0, 5).map((review) => (
        <article key={review.id} className="border-t pt-3" style={{ borderColor: 'var(--rekha)' }}>
          <div className="font-extrabold text-sm" style={{ color: '#D97706' }}>★ {review.overall}/5</div>
          {review.comment && <p className="text-sm mt-1" style={{ color: 'var(--syahi)' }}>{review.comment}</p>}
          {user && user.id !== review.reviewer_id && (
            <button type="button" onClick={() => report(review.id)} className="mt-1.5 text-xs font-bold underline" style={{ color: 'var(--laal)' }}>
              {t('reportReview', lang)}
            </button>
          )}
        </article>
      ))}
      {reported && <p role="status" className="text-sm font-semibold" style={{ color: 'var(--hara)' }}>{reported}</p>}
      {error && <p role="alert" className="worker-error text-sm">{error}</p>}
    </section>
  );
}
