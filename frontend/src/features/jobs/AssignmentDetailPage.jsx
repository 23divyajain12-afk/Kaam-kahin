import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch, ApiError } from '../../lib/api';
import { t } from '../../lib/i18n';
import BottomNav from '../../components/BottomNav';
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
    try {
      await apiFetch(`/api/agreements/${proposal.id}/reject`, { method: 'POST', body: '{}' });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!assignment) {
    return <main className="min-h-screen p-5">{error || '…'}</main>;
  }

  return (
    <main className="min-h-screen pb-24" style={{ background: 'var(--chuna)' }}>
      <TopBar title={assignment.job_title || t('assignment', lang)} />
      <div className="p-5">
        {error && <p role="alert" className="mb-4" style={{ color: 'var(--laal)' }}>{error}</p>}
        <h2 className="font-bold text-2xl">{assignment.job_area}</h2>
        <div className="grid grid-cols-6 gap-1 my-5" aria-label={t('assignmentProgress', lang)}>
          {STEPS.map(([, label], index) => (
            <div key={label} className="h-2 rounded-full" style={{ background: index <= currentStep ? 'var(--neel)' : 'var(--rekha)' }} />
          ))}
        </div>
        <p className="font-bold mb-5">{t(STEPS[currentStep][1], lang)}</p>

        {isEmployer && assignment.status === 'assigned' && (
          <button type="button" onClick={() => respond('start')} className="mb-5 h-14 w-full rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>
            {t('startWork', lang)}
          </button>
        )}
        {(isEmployer || isTeamLeader) && assignment.status === 'in_progress' && (
          <button type="button" onClick={() => respond('complete')} className="mb-5 h-14 w-full rounded-xl font-bold" style={{ background: 'var(--hara)', color: 'white' }}>
            {t('markComplete', lang)}
          </button>
        )}

        {currentMember && !currentMember.accepted_at && assignment.status === 'pending_confirmation' && (
          <section className="p-5 rounded-xl border mb-5" style={{ borderColor: 'var(--rekha)', background: 'var(--kagaz)' }}>
            <h2 className="font-bold text-xl">{t('youAreSelected', lang)}</h2>
            <p>{assignment.employer_name} · {assignment.job_title} · {assignment.job_area}</p>
            <p className="my-4 font-bold">{t('consentSentence', lang)}</p>
            <div className="flex gap-3">
              <button type="button" onClick={() => respond('accept')} className="h-14 flex-1 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
                {t('shareNumber', lang)}
              </button>
              <button type="button" onClick={() => respond('decline')} className="h-14 flex-1 rounded-xl" style={{ border: '1px solid var(--rekha)' }}>
                {t('no', lang)}
              </button>
            </div>
          </section>
        )}

        {contactsUnlocked && (
          <section className="mb-6">
            <h2 className="font-bold text-xl mb-2">{t('contacts', lang)}</h2>
            {contacts.map((contact) => (
              <article key={contact.user_id} className="py-3 border-b flex items-center justify-between" style={{ borderColor: 'var(--rekha)' }}>
                <div>
                  <strong>{contact.full_name}</strong>
                  <div className="text-sm" style={{ color: 'var(--dhuan)' }}>{t('givenByUser', lang)}</div>
                </div>
                <a className="px-4 h-12 inline-flex items-center rounded-xl" style={{ background: 'var(--neel)', color: 'white' }} href={`tel:${contact.mobile}`}>
                  {t('call', lang)}
                </a>
              </article>
            ))}
          </section>
        )}

        {assignment.status !== 'cancelled' && (
          <section>
            <h2 className="font-bold text-xl">{t('parchi', lang)}</h2>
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
              <form onSubmit={submitProposal} className="mt-6 p-4 rounded-xl border space-y-3" style={{ borderColor: 'var(--rekha)', background: 'var(--kagaz)' }}>
                <h3 className="font-bold text-lg">{t('newProposal', lang)}</h3>
                <label className="block">
                  {t('amount', lang)}
                  <input required min="1" type="number" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} className="w-full p-3 rounded-xl border mt-1" style={{ borderColor: 'var(--rekha)' }} />
                </label>
                <label className="block">
                  {t('wageType', lang)}
                  <select value={wageType} onChange={(event) => setWageType(event.target.value)} className="w-full p-3 rounded-xl border mt-1" style={{ borderColor: 'var(--rekha)' }}>
                    <option value="per_day">{t('perDay', lang)}</option>
                    <option value="per_hour">{t('perHour', lang)}</option>
                    <option value="per_unit">{t('perUnit', lang)}</option>
                    <option value="fixed_project">{t('fixedProject', lang)}</option>
                  </select>
                </label>
                <fieldset>
                  <legend className="font-bold">{t('paymentBasisRequired', lang)}</legend>
                  {['per_worker', 'per_team', 'per_unit', 'fixed_project'].map((basis) => (
                    <label key={basis} className="flex items-center gap-2 py-2">
                      <input required type="radio" name="paymentBasis" value={basis} checked={paymentBasis === basis} onChange={(event) => setPaymentBasis(event.target.value)} />
                      {t(`basisChoice_${basis}`, lang)}
                    </label>
                  ))}
                </fieldset>
                {paymentBasis === 'per_unit' && (
                  <label className="block">
                    {t('unitLabel', lang)}
                    <input required value={unitLabel} onChange={(event) => setUnitLabel(event.target.value)} className="w-full p-3 rounded-xl border mt-1" style={{ borderColor: 'var(--rekha)' }} />
                  </label>
                )}
                <button disabled={submitting || !paymentBasis} type="submit" className="h-14 w-full rounded-xl font-bold disabled:opacity-50" style={{ background: 'var(--neel)', color: 'white' }}>
                  {t('sendProposal', lang)}
                </button>
              </form>
            )}
          </section>
        )}
        {assignment.status === 'completed' && rateableReviewees.length > 0 && (
          <section className="mt-6 rounded-xl border p-4" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
            <h2 className="font-bold text-xl mb-3">{t('rateNow', lang)}</h2>
            <div className="space-y-2">
              {rateableReviewees.map((reviewee) => (
                <button key={reviewee.id} type="button" onClick={() => setRatingTarget(reviewee)} className="h-14 w-full rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>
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
      <BottomNav role={user?.is_employer ? 'employer' : 'worker'} lang={lang} active="work" />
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
    </main>
  );
}
