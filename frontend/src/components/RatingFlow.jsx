import React, { useMemo, useState } from 'react';
import { apiFetch } from '../lib/api';
import { t } from '../lib/i18n';

const WORKER_CATEGORIES = ['payment', 'fair_wage', 'behaviour', 'accurate_description', 'safety'];
const EMPLOYER_CATEGORIES = ['quality', 'punctuality', 'skill', 'behaviour', 'reliability'];

export default function RatingFlow({ assignmentId, reviewee, reviewerIsEmployer, lang, onComplete, onCancel }) {
  const [step, setStep] = useState('overall');
  const [overall, setOverall] = useState(0);
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [answers, setAnswers] = useState({});
  const [categoryIndex, setCategoryIndex] = useState(0);
  const [comment, setComment] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const categories = useMemo(
    () => (reviewerIsEmployer ? EMPLOYER_CATEGORIES : WORKER_CATEGORIES),
    [reviewerIsEmployer],
  );
  const currentCategory = selectedCategories[categoryIndex];

  function toggleCategory(category) {
    setSelectedCategories((current) => {
      if (current.includes(category)) return current.filter((value) => value !== category);
      if (current.length >= 3) return current;
      return [...current, category];
    });
  }

  function answerCategory(answer) {
    setAnswers((current) => ({ ...current, [currentCategory]: answer }));
    if (categoryIndex + 1 < selectedCategories.length) {
      setCategoryIndex((current) => current + 1);
    } else {
      setStep('comment');
    }
  }

  async function submit() {
    setSubmitting(true);
    setError('');
    try {
      await apiFetch('/api/ratings', {
        method: 'POST',
        body: JSON.stringify({
          assignment_id: assignmentId,
          reviewee_id: reviewee.id,
          overall,
          categories: answers,
          comment: comment.trim() || null,
        }),
      });
      await onComplete();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto p-4" style={{ background: 'rgba(24,30,58,.65)' }}>
      <section className="mx-auto mt-8 w-full max-w-md rounded-2xl p-5 shadow-xl" style={{ background: 'var(--kagaz)', color: 'var(--syahi)' }}>
        <div className="flex items-center justify-between mb-5">
          <p className="font-bold">{t('rating', lang)}</p>
          <button type="button" onClick={onCancel} aria-label={t('close', lang)} className="w-12 h-12 rounded-full border" style={{ borderColor: 'var(--rekha)' }}>×</button>
        </div>
        {error && <p role="alert" className="mb-4" style={{ color: 'var(--laal)' }}>{error}</p>}

        {step === 'overall' && (
          <div className="text-center">
            <h2 className="font-bold text-2xl mb-5">{t('howWasWork', lang)}</h2>
            <div className="flex justify-center gap-1">
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  type="button"
                  key={value}
                  aria-label={`${value} ${t('stars', lang)}`}
                  onClick={() => setOverall(value)}
                  className="min-w-[56px] min-h-[72px] text-5xl"
                  style={{ color: value <= overall ? 'var(--haldi)' : 'var(--rekha)' }}
                >
                  ★
                </button>
              ))}
            </div>
            <p className="min-h-8 font-bold text-xl mt-3">{overall ? t(`ratingWord${overall}`, lang) : ''}</p>
            <button type="button" disabled={!overall} onClick={() => setStep('categories')} className="mt-6 h-14 w-full rounded-xl font-bold disabled:opacity-50" style={{ background: 'var(--neel)', color: 'white' }}>
              {t('next', lang)}
            </button>
          </div>
        )}

        {step === 'categories' && (
          <div>
            <h2 className="font-bold text-2xl mb-2">{t('chooseRatingTopics', lang)}</h2>
            <p className="mb-4">{t('chooseUpToThree', lang)}</p>
            <div className="flex flex-wrap gap-2">
              {categories.map((category) => {
                const selected = selectedCategories.includes(category);
                return (
                  <button
                    type="button"
                    key={category}
                    aria-pressed={selected}
                    onClick={() => toggleCategory(category)}
                    className="rounded-full border-2 px-4 py-3 font-bold"
                    style={{
                      borderColor: selected ? 'var(--neel)' : 'var(--rekha)',
                      background: selected ? 'var(--neel)' : 'var(--kagaz)',
                      color: selected ? 'white' : 'var(--syahi)',
                    }}
                  >
                    {t(`ratingCategory_${category}`, lang)}
                  </button>
                );
              })}
            </div>
            <button type="button" onClick={() => { setCategoryIndex(0); setStep(selectedCategories.length ? 'categoryAnswer' : 'comment'); }} className="mt-6 h-14 w-full rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>
              {t('next', lang)}
            </button>
          </div>
        )}

        {step === 'categoryAnswer' && currentCategory && (
          <div className="text-center">
            <p className="text-sm mb-3">{categoryIndex + 1}/{selectedCategories.length}</p>
            <h2 className="font-bold text-2xl mb-8">{t(`ratingCategory_${currentCategory}`, lang)}</h2>
            <div className="flex gap-3">
              <button type="button" onClick={() => answerCategory(true)} className="h-16 flex-1 rounded-xl text-xl font-bold" style={{ background: 'var(--hara)', color: 'white' }}>{t('yes', lang)}</button>
              <button type="button" onClick={() => answerCategory(false)} className="h-16 flex-1 rounded-xl text-xl font-bold" style={{ background: 'var(--laal)', color: 'white' }}>{t('no', lang)}</button>
            </div>
          </div>
        )}

        {step === 'comment' && (
          <div>
            <h2 className="font-bold text-2xl mb-4">{t('optionalComment', lang)}</h2>
            <textarea value={comment} onChange={(event) => setComment(event.target.value)} maxLength={1000} rows={4} className="w-full rounded-xl border p-3" style={{ borderColor: 'var(--rekha)' }} />
            <button type="button" onClick={() => setStep('review')} className="mt-5 h-14 w-full rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>{t('readBack', lang)}</button>
          </div>
        )}

        {step === 'review' && (
          <div>
            <h2 className="font-bold text-2xl mb-4">{t('ratingReadback', lang)}</h2>
            <p className="text-xl">{reviewee.full_name} · {overall} {t('stars', lang)} · {t(`ratingWord${overall}`, lang)}</p>
            <div className="mt-3 space-y-2">
              {selectedCategories.map((category) => (
                <p key={category}>{t(`ratingCategory_${category}`, lang)} · {answers[category] ? t('yes', lang) : t('no', lang)}</p>
              ))}
            </div>
            {comment.trim() && <p className="mt-3">{comment.trim()}</p>}
            <button type="button" disabled={submitting} onClick={submit} className="mt-6 h-14 w-full rounded-xl font-bold disabled:opacity-50" style={{ background: 'var(--neel)', color: 'white' }}>
              {t('sendRating', lang)}
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
