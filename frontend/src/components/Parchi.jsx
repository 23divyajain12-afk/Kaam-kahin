import React from 'react';
import { t } from '../lib/i18n';

function basisSentence(basis, lang, unitLabel) {
  const key = {
    per_worker: 'basisPerWorker',
    per_team: 'basisPerTeam',
    per_unit: 'basisPerUnit',
    fixed_project: 'basisFixed',
  }[basis];
  return t(key, lang).replace('{unit}', unitLabel || t('unit', lang));
}

function formatTime(value, lang) {
  if (!value) return t('waitingConfirmation', lang);
  return new Intl.DateTimeFormat(lang, { hour: 'numeric', minute: '2-digit' }).format(new Date(value));
}

export default function Parchi({ proposal, parties, lang, canRespond, onConfirm, onReject, finalized }) {
  const confirmations = new Map((proposal.confirmations || []).map((item) => [item.user_id, item]));
  const historic = ['rejected', 'countered', 'superseded'].includes(proposal.status);

  return (
    <article className={`parchi-slip relative p-5 my-5 ${historic ? 'opacity-60' : ''}`} style={{ background: 'var(--kagaz)', color: 'var(--syahi)' }}>
      <header className="flex justify-between">
        <strong>{parties.map((party) => party.full_name).join(' ↔ ')}</strong>
        <span>v{proposal.version}</span>
      </header>
      <p className="mt-2">{t('proposal', lang)} · {proposal.wage_type}</p>
      <div className="text-center font-extrabold tabular-nums my-3" style={{ fontSize: 56, lineHeight: 1.1 }}>₹{proposal.amount}</div>
      <p className="text-center font-bold mb-4" style={{ fontSize: 22 }}>{basisSentence(proposal.payment_basis, lang, proposal.unit_label)}</p>
      <div className="space-y-2">
        {parties.map((party) => {
          const confirmation = confirmations.get(party.id);
          const confirmed = confirmation?.decision === 'confirmed';
          const rejected = confirmation?.decision === 'rejected';
          return (
            <div key={party.id} className="flex justify-between border-t pt-2" style={{ borderColor: 'var(--rekha)' }}>
              <span>{party.full_name} {confirmed ? '✓' : rejected ? '×' : '⏳'}</span>
              <span>{formatTime(confirmation?.decided_at, lang)}</span>
            </div>
          );
        })}
      </div>
      {finalized && proposal.status === 'accepted' && (
        <div className="text-center mt-4">
          <span className="parchi-stamp inline-block px-4 py-2 border-4 rounded-lg font-extrabold" style={{ color: 'var(--hara)', borderColor: 'var(--hara)' }}>
            {t('confirmed', lang)}
          </span>
        </div>
      )}
      {historic && <p className="line-through mt-3">{t('proposalNotAccepted', lang)}</p>}
      {!historic && proposal.status === 'pending' && canRespond && (
        <div className="flex gap-3 mt-5">
          <button type="button" onClick={() => onConfirm(proposal)} className="h-14 flex-1 rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }}>
            {t('confirmProposal', lang)}
          </button>
          <button type="button" onClick={() => onReject(proposal)} className="h-14 flex-1 rounded-xl" style={{ border: '1px solid var(--rekha)' }}>
            {t('rejectProposal', lang)}
          </button>
        </div>
      )}
    </article>
  );
}
