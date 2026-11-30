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
    <article
      className={`parchi-slip relative p-5 my-4 ${historic ? 'opacity-65' : ''}`}
      style={{
        background: 'var(--kagaz)',
        color: 'var(--syahi)',
        borderTop: finalized ? '5px solid var(--hara)' : '5px solid var(--orange)',
      }}
    >
      <header className="flex items-center justify-between gap-2 pb-3 border-b" style={{ borderColor: 'var(--rekha)' }}>
        <strong className="text-base font-extrabold" style={{ color: 'var(--navy)' }}>
          {parties.map((party) => party.full_name).join(' ↔ ')}
        </strong>
        <span
          className="px-2.5 py-0.5 rounded-full text-xs font-extrabold"
          style={{ background: 'var(--lavender-soft)', color: 'var(--navy)' }}
        >
          v{proposal.version}
        </span>
      </header>

      <p className="mt-3 text-sm font-bold uppercase tracking-wide" style={{ color: 'var(--dhuan)' }}>
        {t('proposal', lang)} · {proposal.wage_type}
      </p>

      <div className="my-3 py-3 rounded-2xl text-center" style={{ background: 'var(--chuna)' }}>
        <div className="font-extrabold tabular-nums" style={{ fontSize: 48, lineHeight: 1.1, color: 'var(--navy)' }}>
          ₹{proposal.amount}
        </div>
        <p className="font-bold mt-1" style={{ fontSize: 18, color: 'var(--purple)' }}>
          {basisSentence(proposal.payment_basis, lang, proposal.unit_label)}
        </p>
      </div>

      <div className="space-y-2 mt-3">
        {parties.map((party) => {
          const confirmation = confirmations.get(party.id);
          const confirmed = confirmation?.decision === 'confirmed';
          const rejected = confirmation?.decision === 'rejected';
          return (
            <div
              key={party.id}
              className="flex justify-between items-center border-t pt-2.5 text-sm"
              style={{ borderColor: 'var(--rekha)' }}
            >
              <span className="font-bold flex items-center gap-1.5" style={{ color: 'var(--navy)' }}>
                <span>{confirmed ? '✅' : rejected ? '❌' : '⏳'}</span>
                <span>{party.full_name}</span>
              </span>
              <span style={{ color: 'var(--dhuan)' }}>{formatTime(confirmation?.decided_at, lang)}</span>
            </div>
          );
        })}
      </div>

      {finalized && proposal.status === 'accepted' && (
        <div className="text-center mt-4">
          <span
            className="parchi-stamp inline-block px-5 py-2 border-4 rounded-xl font-extrabold text-lg"
            style={{ color: 'var(--hara)', borderColor: 'var(--hara)', background: 'var(--hara-soft)' }}
          >
            ✓ {t('confirmed', lang)}
          </span>
        </div>
      )}

      {historic && (
        <p className="line-through mt-3 text-sm font-semibold" style={{ color: 'var(--dhuan)' }}>
          {t('proposalNotAccepted', lang)}
        </p>
      )}

      {!historic && proposal.status === 'pending' && canRespond && (
        <div className="flex gap-3 mt-5">
          <button
            type="button"
            onClick={() => onConfirm(proposal)}
            className="h-14 flex-1 rounded-xl font-extrabold kk-btn-orange"
          >
            {t('confirmProposal', lang)}
          </button>
          <button
            type="button"
            onClick={() => onReject(proposal)}
            className="h-14 flex-1 rounded-xl font-bold border-2"
            style={{ borderColor: 'var(--rekha)', color: 'var(--laal)', background: 'var(--kagaz)' }}
          >
            {t('rejectProposal', lang)}
          </button>
        </div>
      )}
    </article>
  );
}
