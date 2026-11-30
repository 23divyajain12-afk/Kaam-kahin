import React, { useEffect, useMemo, useState } from 'react';
import { apiFetch } from '../lib/api';
import { t } from '../lib/i18n';

export default function PaymentSection({ assignment, user, lang }) {
  const [payments, setPayments] = useState([]);
  const [payeeId, setPayeeId] = useState('');
  const [amount, setAmount] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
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
    setBusy(true);
    try {
      await apiFetch(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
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

  const badgeStyle = (status) => {
    if (status === 'paid_confirmed') return { background: 'var(--hara-soft)', color: 'var(--hara)' };
    if (status === 'disputed') return { background: 'var(--laal-soft)', color: 'var(--laal)' };
    return { background: '#FFF4E0', color: '#9A5700' };
  };

  return (
    <section className="mt-6 kk-card p-5 space-y-4">
      <div className="flex items-center gap-2.5">
        <span className="w-9 h-9 rounded-xl flex items-center justify-center text-lg" style={{ background: 'var(--hara-soft)' }}>
          💳
        </span>
        <h2 className="font-extrabold text-xl" style={{ color: 'var(--navy)' }}>{t('payments', lang)}</h2>
      </div>

      {error && (
        <p role="alert" className="worker-error text-sm">
          {error}
        </p>
      )}

      {payments.map((payment) => (
        <article key={payment.id} className="border-t pt-3.5 space-y-2" style={{ borderColor: 'var(--rekha)' }}>
          <div className="flex justify-between items-start gap-2 flex-wrap">
            <strong className="text-base" style={{ color: 'var(--navy)' }}>
              ₹{payment.amount} · {payment.payer_name} → {payment.payee_name}
            </strong>
            <span className="px-2.5 py-1 rounded-full text-xs font-bold" style={badgeStyle(payment.status)}>
              {t(`paymentStatus_${payment.status}`, lang)}
            </span>
          </div>
          {payment.note && <p className="text-sm" style={{ color: 'var(--dhuan)' }}>{payment.note}</p>}
          <div className="flex gap-2 mt-2">
            {payment.payee_id === user?.id && payment.status === 'paid_claimed' && (
              <button
                type="button"
                disabled={busy}
                onClick={() => act(`/api/payments/${payment.id}/confirm`)}
                className="h-12 flex-1 rounded-xl font-extrabold kk-btn-orange disabled:opacity-50"
              >
                {t('received', lang)}
              </button>
            )}
            {[payment.payer_id, payment.payee_id].includes(user?.id) && ['paid_claimed', 'paid_confirmed'].includes(payment.status) && (
              <button
                type="button"
                disabled={busy}
                onClick={() => act(`/api/payments/${payment.id}/dispute`, 'POST', { note: t('paymentDisputeDefault', lang) })}
                className="h-12 flex-1 rounded-xl font-bold border"
                style={{ color: 'var(--laal)', borderColor: 'var(--laal)', background: 'var(--laal-soft)' }}
              >
                {t('disputePayment', lang)}
              </button>
            )}
          </div>
        </article>
      ))}

      {payees.length > 0 && ['assigned', 'in_progress', 'completed'].includes(assignment.status) && (
        <form onSubmit={submitPayment} className="border-t pt-4 space-y-3" style={{ borderColor: 'var(--rekha)' }}>
          <label className="block font-bold text-sm" style={{ color: 'var(--navy)' }}>
            {t('paymentRecipient', lang)}
            <select value={payeeId} onChange={(event) => setPayeeId(event.target.value)} className="kk-input mt-1">
              {payees.map((payee) => <option key={payee.id} value={payee.id}>{payee.name}</option>)}
            </select>
          </label>
          <label className="block font-bold text-sm" style={{ color: 'var(--navy)' }}>
            {t('amount', lang)}
            <input required min="0.01" step="0.01" type="number" value={amount} onChange={(event) => setAmount(event.target.value)} className="kk-input mt-1" />
          </label>
          <button type="submit" disabled={busy} className="h-14 w-full rounded-xl font-extrabold kk-btn-navy disabled:opacity-50">
            {t('paid', lang)}
          </button>
        </form>
      )}
    </section>
  );
}
