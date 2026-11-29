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
    return error ? <p role="alert" style={{ color: 'var(--laal)' }}>{error}</p> : null;
  }

  return (
    <section className="rounded-xl border p-4 space-y-3" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
      <h2 className="font-bold text-lg">{t('ratings', lang)}</h2>
      <p className="font-bold text-2xl">★ {summary.rating_avg.toFixed(1)} · {summary.rating_count} {t('ratingCountLabel', lang)}</p>
      {Object.entries(summary.category_averages || {}).map(([category, average]) => (
        <p key={category} className="text-sm">{t(`ratingCategory_${category}`, lang)} · {Math.round(average * 100)}%</p>
      ))}
      {summary.ratings.slice(0, 5).map((review) => (
        <article key={review.id} className="border-t pt-3" style={{ borderColor: 'var(--rekha)' }}>
          <div className="font-bold">★ {review.overall}/5</div>
          {review.comment && <p>{review.comment}</p>}
          {user && user.id !== review.reviewer_id && (
            <button type="button" onClick={() => report(review.id)} className="mt-2 text-sm underline" style={{ color: 'var(--laal)' }}>
              {t('reportReview', lang)}
            </button>
          )}
        </article>
      ))}
      {reported && <p role="status">{reported}</p>}
      {error && <p role="alert" style={{ color: 'var(--laal)' }}>{error}</p>}
    </section>
  );
}
