import React, { useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../lib/api';
import { t } from '../lib/i18n';

export default function PaymentSection({ assignment, user, lang }) {
  const [payments, setPayments] = useState([]);
  const [payeeId, setPayeeId] = useState('');
  const [amount, setAmount] = useState('');
  const [error, setError] = useState('');
  const isEmployer = assignment.employer_id === user?.id;
  const payees = useMemo(
    () => (isEmployer
      ? assignment.members.filter((member) => member.accepted_at).map((member) => ({ id: member.worker_id, name: member.full_name }))
      : [{ id: assignment.employer_id, name: assignment.employer_name }]),
    [assignment, isEmployer],
  );

  async function load() {
    try {
      const data = await apiFetch(`/api/assignments/${assignment.id}/payments`);
      setPayments(data.payments || []);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    setPayeeId(payees[0]?.id || '');
    load();
  }, [assignment.id, payees]);

  async function act(path, method = 'POST', body = undefined) {
    setError('');
    try {
      await apiFetch(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitPayment(event) {
    event.preventDefault();
    await act(`/api/assignments/${assignment.id}/payments`, 'POST', {
      payee_id: payeeId,
      amount: Number(amount),
    });
    setAmount('');
  }

  return (
    <section className="mt-6 rounded-xl border p-4 space-y-3" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
      <h2 className="font-bold text-xl">{t('payments', lang)}</h2>
      {error && <p role="alert" style={{ color: 'var(--laal)' }}>{error}</p>}
      {payments.map((payment) => (
        <article key={payment.id} className="border-t py-3" style={{ borderColor: 'var(--rekha)' }}>
          <div className="flex justify-between gap-2">
            <strong>₹{payment.amount} · {payment.payer_name} → {payment.payee_name}</strong>
            <span>{t(`paymentStatus_${payment.status}`, lang)}</span>
          </div>
          {payment.note && <p className="text-sm mt-1">{payment.note}</p>}
          <div className="flex gap-2 mt-2">
            {payment.payee_id === user?.id && payment.status === 'paid_claimed' && (
              <button type="button" onClick={() => act(`/api/payments/${payment.id}/confirm`)} className="h-12 flex-1 rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>
                {t('received', lang)}
              </button>
            )}
            {[payment.payer_id, payment.payee_id].includes(user?.id) && ['paid_claimed', 'paid_confirmed'].includes(payment.status) && (
              <button type="button" onClick={() => act(`/api/payments/${payment.id}/dispute`, 'POST', { note: t('paymentDisputeDefault', lang) })} className="h-12 flex-1 rounded-xl" style={{ color: 'var(--laal)', border: '1px solid var(--laal)' }}>
                {t('disputePayment', lang)}
              </button>
            )}
          </div>
        </article>
      ))}
      {payees.length > 0 && ['assigned', 'in_progress', 'completed'].includes(assignment.status) && (
        <form onSubmit={submitPayment} className="border-t pt-3 space-y-3" style={{ borderColor: 'var(--rekha)' }}>
          <label className="block">
            {t('paymentRecipient', lang)}
            <select value={payeeId} onChange={(event) => setPayeeId(event.target.value)} className="w-full rounded-xl border p-3 mt-1" style={{ borderColor: 'var(--rekha)' }}>
              {payees.map((payee) => <option key={payee.id} value={payee.id}>{payee.name}</option>)}
            </select>
          </label>
          <label className="block">
            {t('amount', lang)}
            <input required min="0.01" step="0.01" type="number" value={amount} onChange={(event) => setAmount(event.target.value)} className="w-full rounded-xl border p-3 mt-1" style={{ borderColor: 'var(--rekha)' }} />
          </label>
          <button type="submit" className="h-14 w-full rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>
            {t('paid', lang)}
          </button>
        </form>
      )}
    </section>
  );
}
