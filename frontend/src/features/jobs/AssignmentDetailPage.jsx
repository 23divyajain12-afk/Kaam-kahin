import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch, ApiError } from '../../lib/api';
import { t } from '../../lib/i18n';
import Parchi from '../../components/Parchi';
import PaymentSection from '../../components/PaymentSection';
import RatingFlow from '../../components/RatingFlow';
import TopBar from '../../components/TopBar';

const STEPS = [
  ['pending_confirmation', 'stepSelected'],
  ['contacts_unlocked', 'stepContacts'],
  ['negotiating', 'stepNegotiating'],
  ['assigned', 'stepConfirmed'],
  ['in_progress', 'stepWorking'],
  ['completed', 'stepComplete'],
];

export default function AssignmentDetailPage() {
  const { assignmentId } = useParams();
  const { user, lang } = useAuth();
  const [assignment, setAssignment] = useState(null);
  const [history, setHistory] = useState({ agreement: null, proposals: [] });
  const [contacts, setContacts] = useState([]);
  const [contactsUnlocked, setContactsUnlocked] = useState(false);
  const [error, setError] = useState('');
  const [amount, setAmount] = useState('');
  const [wageType, setWageType] = useState('per_day');
  const [paymentBasis, setPaymentBasis] = useState('');
  const [unitLabel, setUnitLabel] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [ratingTarget, setRatingTarget] = useState(null);

  const refresh = useCallback(async () => {
    const [details, agreement] = await Promise.all([
      apiFetch(`/api/assignments/${assignmentId}`),
      apiFetch(`/api/assignments/${assignmentId}/agreement`),
    ]);
    setAssignment(details);
    setHistory(agreement);
    try {
      const contactData = await apiFetch(`/api/assignments/${assignmentId}/contacts`);
      setContacts(contactData.contacts || []);
      setContactsUnlocked(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setContacts([]);
        setContactsUnlocked(false);
      } else {
        throw err;
      }
    }
  }, [assignmentId]);

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
  }, [refresh]);

  const isEmployer = assignment?.employer_id === user?.id;
  const currentMember = assignment?.members?.find((member) => member.worker_id === user?.id);
  const parties = useMemo(() => {
    if (!assignment) return [];
    return [
      { id: assignment.employer_id, full_name: assignment.employer_name },
      ...assignment.members.map((member) => ({ id: member.worker_id, full_name: member.full_name })),
    ];
  }, [assignment]);
  const ratedIds = assignment?.my_rating_reviewee_ids || [];
  const rateableReviewees = assignment?.status !== 'completed'
    ? []
    : isEmployer
      ? assignment.members
        .filter((member) => member.accepted_at && !ratedIds.includes(member.worker_id))
        .map((member) => ({ id: member.worker_id, full_name: member.full_name }))
      : currentMember?.accepted_at && !ratedIds.includes(assignment.employer_id)
        ? [{ id: assignment.employer_id, full_name: assignment.employer_name }]
        : [];
  const isTeamLeader = assignment?.team_leader_id === user?.id;
  const currentStep = assignment?.status === 'agreement_confirmed'
    ? 3
    : Math.max(0, STEPS.findIndex(([status]) => status === assignment?.status));

  async function respond(path) {
    setError('');
    try {
      await apiFetch(`/api/assignments/${assignmentId}/${path}`, { method: 'POST' });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitProposal(event) {
    event.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      await apiFetch('/api/agreements/propose', {
        method: 'POST',
        body: JSON.stringify({
          assignment_id: assignmentId,
          amount: Number(amount),
          wage_type: wageType,
          payment_basis: paymentBasis,
          unit_label: paymentBasis === 'per_unit' ? unitLabel : null,
        }),
      });
      setAmount('');
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function confirmProposal(proposal) {
    setError('');
    try {
      await apiFetch(`/api/agreements/${proposal.id}/confirm`, {
        method: 'POST',
        body: JSON.stringify({ amount: proposal.amount, payment_basis: proposal.payment_basis }),
      });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function rejectProposal(proposal) {
    setError('');
    try {
      await apiFetch(`/api/agreements/${proposal.id}/reject`, { method: 'POST', body: '{}' });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!assignment) {
    return (
      <main className="kk-light-backdrop min-h-screen font-mukta">
        <div className="kk-shell">
          <TopBar title={t('assignment', lang)} />
          <div className="p-5">
            {error ? (
              <p role="alert" className="worker-error">{error}</p>
            ) : (
              <div className="worker-empty-state">
                <span>⏳</span>
                <p className="mt-2 font-semibold">…</p>
              </div>
            )}
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="kk-light-backdrop min-h-screen pb-32 font-mukta">
      <div className="kk-shell">
        <TopBar title={assignment.job_title || t('assignment', lang)} />

        <div className="p-5 space-y-5">
          {error && <p role="alert" className="worker-error text-sm">{error}</p>}

          {/* Progress Hero Card */}
          <section className="kk-hero-card p-5 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-extrabold uppercase tracking-wider" style={{ color: '#AEB8FF' }}>
                  {t('assignmentProgress', lang)}
                </p>
                <h2 className="font-extrabold text-2xl text-white mt-0.5">📍 {assignment.job_area}</h2>
              </div>
              <span
                className="px-3 py-1 rounded-full text-xs font-extrabold shrink-0"
                style={{ background: 'rgba(255, 159, 53, 0.22)', color: '#FFBD50' }}
              >
                {currentStep + 1} / {STEPS.length}
              </span>
            </div>

            <div className="grid grid-cols-6 gap-1.5 pt-1" aria-label={t('assignmentProgress', lang)}>
              {STEPS.map(([, label], index) => (
                <div
                  key={label}
                  className="h-2.5 rounded-full transition-all"
                  style={{
                    background: index < currentStep
                      ? '#AEB8FF'
                      : index === currentStep
                        ? '#FF9F35'
                        : 'rgba(255, 255, 255, 0.16)',
                  }}
                />
              ))}
            </div>

            <p className="font-extrabold text-base" style={{ color: '#FFBD50' }}>
              {t(STEPS[currentStep][1], lang)}
            </p>
          </section>

          {isEmployer && assignment.status === 'assigned' && (
            <button
              type="button"
              onClick={() => respond('start')}
              className="h-14 w-full rounded-2xl font-extrabold text-lg kk-btn-orange"
            >
              ▶ {t('startWork', lang)}
            </button>
          )}
          {(isEmployer || isTeamLeader) && assignment.status === 'in_progress' && (
            <button
              type="button"
              onClick={() => respond('complete')}
              className="h-14 w-full rounded-2xl font-extrabold text-lg shadow-lg"
              style={{ background: 'var(--hara)', color: 'white' }}
            >
              ✓ {t('markComplete', lang)}
            </button>
          )}

          {currentMember && !currentMember.accepted_at && assignment.status === 'pending_confirmation' && (
            <section className="kk-card p-5 border-2" style={{ borderColor: '#FF9F35', background: '#FFFDF8' }}>
              <h2 className="font-extrabold text-xl" style={{ color: 'var(--navy)' }}>🎉 {t('youAreSelected', lang)}</h2>
              <p className="text-sm mt-1 font-medium" style={{ color: 'var(--dhuan)' }}>
                {assignment.employer_name} · {assignment.job_title} · {assignment.job_area}
              </p>
              <p className="my-4 font-bold text-base" style={{ color: 'var(--navy)' }}>{t('consentSentence', lang)}</p>
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => respond('accept')}
                  className="h-14 flex-1 rounded-xl font-extrabold kk-btn-orange"
                >
                  {t('shareNumber', lang)}
                </button>
                <button
                  type="button"
                  onClick={() => respond('decline')}
                  className="h-14 flex-1 rounded-xl font-bold border"
                  style={{ borderColor: 'var(--rekha)', color: 'var(--dhuan)', background: 'var(--kagaz)' }}
                >
                  {t('no', lang)}
                </button>
              </div>
            </section>
          )}

          {contactsUnlocked && (
            <section className="kk-card p-5 space-y-2">
              <div className="flex items-center gap-2 mb-1">
                <span className="w-9 h-9 rounded-xl flex items-center justify-center text-lg" style={{ background: 'var(--lavender-soft)' }}>
                  📞
                </span>
                <h2 className="font-extrabold text-xl" style={{ color: 'var(--navy)' }}>{t('contacts', lang)}</h2>
              </div>
              {contacts.map((contact) => (
                <article
                  key={contact.user_id}
                  className="py-3 border-t flex items-center justify-between gap-3"
                  style={{ borderColor: 'var(--rekha)' }}
                >
                  <div className="min-w-0">
                    <strong className="block font-extrabold text-base truncate" style={{ color: 'var(--navy)' }}>
                      {contact.full_name}
                    </strong>
                    <div className="text-xs font-medium" style={{ color: 'var(--dhuan)' }}>
                      {t('givenByUser', lang)}
                    </div>
                  </div>
                  <a
                    className="px-4 h-11 inline-flex items-center justify-center rounded-xl font-extrabold text-sm shrink-0 kk-btn-orange"
                    href={`tel:${contact.mobile}`}
                  >
                    📞 {t('call', lang)}
                  </a>
                </article>
              ))}
            </section>
          )}

          {assignment.status !== 'cancelled' && (
            <section className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="w-9 h-9 rounded-xl flex items-center justify-center text-lg" style={{ background: '#FFF1D6' }}>
                  🧾
                </span>
                <h2 className="font-extrabold text-xl" style={{ color: 'var(--navy)' }}>{t('parchi', lang)}</h2>
              </div>

              {history.proposals.map((proposal) => (
                <Parchi
                  key={proposal.id}
                  proposal={proposal}
                  parties={parties}
                  lang={lang}
                  canRespond={
                    proposal.submitted_by !== user?.id
                    && !(proposal.confirmations || []).some((confirmation) => confirmation.user_id === user?.id)
                  }
                  onConfirm={confirmProposal}
                  onReject={rejectProposal}
                  finalized={assignment.status === 'assigned' && history.agreement?.proposal_id === proposal.id}
                />
              ))}

              {contactsUnlocked && (
                <form onSubmit={submitProposal} className="mt-4 kk-card p-5 space-y-4">
                  <h3 className="font-extrabold text-lg" style={{ color: 'var(--navy)' }}>💬 {t('newProposal', lang)}</h3>
                  <label className="block font-bold text-sm" style={{ color: 'var(--navy)' }}>
                    {t('amount', lang)}
                    <input
                      required
                      min="1"
                      type="number"
                      step="0.01"
                      value={amount}
                      onChange={(event) => setAmount(event.target.value)}
                      className="kk-input mt-1"
                    />
                  </label>
                  <label className="block font-bold text-sm" style={{ color: 'var(--navy)' }}>
                    {t('wageType', lang)}
                    <select
                      value={wageType}
                      onChange={(event) => setWageType(event.target.value)}
                      className="kk-input mt-1"
                    >
                      <option value="per_day">{t('perDay', lang)}</option>
                      <option value="per_hour">{t('perHour', lang)}</option>
                      <option value="per_unit">{t('perUnit', lang)}</option>
                      <option value="fixed_project">{t('fixedProject', lang)}</option>
                    </select>
                  </label>
                  <fieldset className="space-y-1.5">
                    <legend className="font-bold text-sm mb-1" style={{ color: 'var(--navy)' }}>
                      {t('paymentBasisRequired', lang)}
                    </legend>
                    {['per_worker', 'per_team', 'per_unit', 'fixed_project'].map((basis) => (
                      <label
                        key={basis}
                        className="flex items-center gap-3 p-3 rounded-xl border cursor-pointer font-medium text-sm"
                        style={{
                          borderColor: paymentBasis === basis ? '#FF9F35' : 'var(--rekha)',
                          background: paymentBasis === basis ? '#FFF9EE' : 'var(--chuna)',
                        }}
                      >
                        <input
                          required
                          type="radio"
                          name="paymentBasis"
                          value={basis}
                          checked={paymentBasis === basis}
                          onChange={(event) => setPaymentBasis(event.target.value)}
                          className="w-5 h-5 accent-[#FF9F35]"
                        />
                        <span>{t(`basisChoice_${basis}`, lang)}</span>
                      </label>
                    ))}
                  </fieldset>
                  {paymentBasis === 'per_unit' && (
                    <label className="block font-bold text-sm" style={{ color: 'var(--navy)' }}>
                      {t('unitLabel', lang)}
                      <input
                        required
                        value={unitLabel}
                        onChange={(event) => setUnitLabel(event.target.value)}
                        className="kk-input mt-1"
                      />
                    </label>
                  )}
                  <button
                    disabled={submitting || !paymentBasis}
                    type="submit"
                    className="h-14 w-full rounded-xl font-extrabold kk-btn-orange disabled:opacity-50"
                  >
                    {submitting ? '…' : t('sendProposal', lang)}
                  </button>
                </form>
              )}
            </section>
          )}

          {assignment.status === 'completed' && rateableReviewees.length > 0 && (
            <section className="kk-card p-5 space-y-3 border-2" style={{ borderColor: '#FF9F35' }}>
              <h2 className="font-extrabold text-xl" style={{ color: 'var(--navy)' }}>⭐ {t('rateNow', lang)}</h2>
              <div className="space-y-2">
                {rateableReviewees.map((reviewee) => (
                  <button
                    key={reviewee.id}
                    type="button"
                    onClick={() => setRatingTarget(reviewee)}
                    className="h-14 w-full rounded-xl font-extrabold kk-btn-orange"
                  >
                    {t('rateNow', lang)} · {reviewee.full_name}
                  </button>
                ))}
              </div>
            </section>
          )}

          {['assigned', 'in_progress', 'completed'].includes(assignment.status) && (
            <PaymentSection assignment={assignment} user={user} lang={lang} />
          )}
        </div>

        {ratingTarget && (
          <RatingFlow
            assignmentId={assignment.id}
            reviewee={ratingTarget}
            reviewerIsEmployer={isEmployer}
            lang={lang}
            onCancel={() => setRatingTarget(null)}
            onComplete={async () => {
              setRatingTarget(null);
              await refresh();
            }}
          />
        )}
      </div>
    </main>
  );
}
