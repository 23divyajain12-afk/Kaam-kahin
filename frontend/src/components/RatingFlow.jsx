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
    <div className="fixed inset-0 z-50 overflow-y-auto p-4 backdrop-blur-sm flex items-center justify-center" style={{ background: 'rgba(16, 19, 45, 0.72)' }}>
      <section className="mx-auto w-full max-w-md rounded-3xl p-6 shadow-2xl border" style={{ background: 'var(--kagaz)', color: 'var(--syahi)', borderColor: 'var(--lavender)' }}>
        <div className="flex items-center justify-between mb-5">
          <p className="font-extrabold text-lg" style={{ color: 'var(--navy)' }}>⭐ {t('rating', lang)}</p>
          <button
            type="button"
            onClick={onCancel}
            aria-label={t('close', lang)}
            className="w-10 h-10 rounded-full flex items-center justify-center font-bold"
            style={{ background: 'var(--chuna)', color: 'var(--dhuan)' }}
          >
            ✕
          </button>
        </div>

        {error && <p role="alert" className="worker-error mb-4 text-sm">{error}</p>}

        {step === 'overall' && (
          <div className="text-center">
            <h2 className="font-extrabold text-2xl mb-5" style={{ color: 'var(--navy)' }}>{t('howWasWork', lang)}</h2>
            <div className="flex justify-center gap-1">
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  type="button"
                  key={value}
                  aria-label={`${value} ${t('stars', lang)}`}
                  onClick={() => setOverall(value)}
                  className="min-w-[54px] min-h-[68px] text-5xl transition-transform active:scale-90"
                  style={{ color: value <= overall ? '#FF9F35' : 'var(--rekha)' }}
                >
                  ★
                </button>
              ))}
            </div>
            <p className="min-h-8 font-extrabold text-xl mt-3" style={{ color: 'var(--purple)' }}>
              {overall ? t(`ratingWord${overall}`, lang) : ''}
            </p>
            <button
              type="button"
              disabled={!overall}
              onClick={() => setStep('categories')}
              className="mt-6 h-14 w-full rounded-2xl font-extrabold kk-btn-orange disabled:opacity-50"
            >
              {t('next', lang)} →
            </button>
          </div>
        )}

        {step === 'categories' && (
          <div>
            <h2 className="font-extrabold text-2xl mb-2" style={{ color: 'var(--navy)' }}>{t('chooseRatingTopics', lang)}</h2>
            <p className="mb-4 text-sm" style={{ color: 'var(--dhuan)' }}>{t('chooseUpToThree', lang)}</p>
            <div className="flex flex-wrap gap-2">
              {categories.map((category) => {
                const selected = selectedCategories.includes(category);
                return (
                  <button
                    type="button"
                    key={category}
                    aria-pressed={selected}
                    onClick={() => toggleCategory(category)}
                    className="rounded-full border-2 px-4 py-2.5 font-bold text-sm transition-colors"
                    style={{
                      borderColor: selected ? 'var(--navy)' : 'var(--rekha)',
                      background: selected ? 'var(--navy)' : 'var(--kagaz)',
                      color: selected ? '#FFFFFF' : 'var(--syahi)',
                    }}
                  >
                    {t(`ratingCategory_${category}`, lang)}
                  </button>
                );
              })}
            </div>
            <button
              type="button"
              onClick={() => { setCategoryIndex(0); setStep(selectedCategories.length ? 'categoryAnswer' : 'comment'); }}
              className="mt-6 h-14 w-full rounded-2xl font-extrabold kk-btn-orange"
            >
              {t('next', lang)} →
            </button>
          </div>
        )}

        {step === 'categoryAnswer' && currentCategory && (
          <div className="text-center">
            <span className="inline-block px-3 py-1 rounded-full text-xs font-extrabold mb-3" style={{ background: 'var(--lavender-soft)', color: 'var(--navy)' }}>
              {categoryIndex + 1} / {selectedCategories.length}
            </span>
            <h2 className="font-extrabold text-2xl mb-8" style={{ color: 'var(--navy)' }}>{t(`ratingCategory_${currentCategory}`, lang)}</h2>
            <div className="flex gap-3">
              <button type="button" onClick={() => answerCategory(true)} className="h-16 flex-1 rounded-2xl text-xl font-extrabold" style={{ background: 'var(--hara)', color: 'white' }}>
                ✓ {t('yes', lang)}
              </button>
              <button type="button" onClick={() => answerCategory(false)} className="h-16 flex-1 rounded-2xl text-xl font-extrabold" style={{ background: 'var(--laal)', color: 'white' }}>
                ✕ {t('no', lang)}
              </button>
            </div>
          </div>
        )}

        {step === 'comment' && (
          <div>
            <h2 className="font-extrabold text-2xl mb-4" style={{ color: 'var(--navy)' }}>{t('optionalComment', lang)}</h2>
            <textarea
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              maxLength={1000}
              rows={4}
              className="kk-input"
            />
            <button type="button" onClick={() => setStep('review')} className="mt-5 h-14 w-full rounded-2xl font-extrabold kk-btn-orange">
              {t('readBack', lang)} →
            </button>
          </div>
        )}

        {step === 'review' && (
          <div>
            <h2 className="font-extrabold text-2xl mb-4" style={{ color: 'var(--navy)' }}>{t('ratingReadback', lang)}</h2>
            <div className="p-4 rounded-2xl space-y-2" style={{ background: 'var(--chuna)' }}>
              <p className="text-lg font-extrabold" style={{ color: 'var(--navy)' }}>
                {reviewee.full_name} · ★ {overall} · {t(`ratingWord${overall}`, lang)}
              </p>
              {selectedCategories.map((category) => (
                <p key={category} className="text-sm" style={{ color: 'var(--syahi)' }}>
                  {t(`ratingCategory_${category}`, lang)} · <strong>{answers[category] ? t('yes', lang) : t('no', lang)}</strong>
                </p>
              ))}
              {comment.trim() && <p className="text-sm italic pt-2 border-t" style={{ borderColor: 'var(--rekha)' }}>“{comment.trim()}”</p>}
            </div>
            <button
              type="button"
              disabled={submitting}
              onClick={submit}
              className="mt-6 h-14 w-full rounded-2xl font-extrabold kk-btn-orange disabled:opacity-50"
            >
              {t('sendRating', lang)}
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
