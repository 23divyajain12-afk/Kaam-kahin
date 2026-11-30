import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';

const STATUS_KEY = {
  pending_confirmation: 'stepSelected',
  contacts_unlocked: 'stepContacts',
  negotiating: 'stepNegotiating',
  agreement_confirmed: 'stepConfirmed',
  assigned: 'stepConfirmed',
  in_progress: 'stepWorking',
  completed: 'stepComplete',
};

function statusBadgeStyle(status) {
  if (status === 'completed') return { background: 'var(--hara-soft)', color: 'var(--hara)' };
  if (status === 'in_progress' || status === 'assigned' || status === 'agreement_confirmed') {
    return { background: '#FFF1D6', color: '#9A5700' };
  }
  if (status === 'cancelled') return { background: 'var(--laal-soft)', color: 'var(--laal)' };
  return { background: 'var(--lavender-soft)', color: 'var(--navy)' };
}

export default function MyWorkPage() {
  const { user, lang } = useAuth();
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiFetch('/api/assignments/mine')
      .then((data) => {
        if (active) setApplications(data.assignments || []);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  const homePath = user?.is_employer ? '/employer/home' : '/worker/home';
  const homeLabel = user?.is_employer ? t('employerWork', lang) : t('findWork', lang);

  return (
    <main className="kk-light-backdrop min-h-screen pb-32 font-mukta">
      <div className="kk-shell">
        <TopBar title={t('myWork', lang)} backTo={false} />

        <div className="p-5 space-y-4 flex-1">
          {error && <p role="alert" className="worker-error text-sm">{error}</p>}

          {loading && (
            <div className="worker-empty-state">
              <span>⏳</span>
              <p className="mt-2 font-semibold">{lang === 'hi' ? 'काम लोड हो रहे हैं…' : lang === 'mr' ? 'कामे लोड होत आहेत…' : 'Loading your work…'}</p>
            </div>
          )}

          {!loading && applications.length === 0 && (
            <div className="worker-empty-state space-y-3">
              <span>🧰</span>
              <h3>{t('noJobs', lang)}</h3>
              <Link
                to={homePath}
                className="inline-flex items-center justify-center px-6 h-12 rounded-xl font-extrabold kk-btn-orange"
              >
                {homeLabel} →
              </Link>
            </div>
          )}

          <div className="space-y-3.5">
            {applications.map((item) => {
              const statusLabel = STATUS_KEY[item.status] ? t(STATUS_KEY[item.status], lang) : item.status;
              const needsRating = item.status === 'completed' && (
                user?.is_employer
                  ? item.members.some((member) => member.accepted_at && !(item.my_rating_reviewee_ids || []).includes(member.worker_id))
                  : item.members.some((member) => member.worker_id === user?.id && member.accepted_at)
                    && !(item.my_rating_reviewee_ids || []).includes(item.employer_id)
              );

              return (
                <article key={item.id} className="kk-card p-5 transition-shadow hover:shadow-lg">
                  <Link to={`/assignments/${item.id}`} className="flex items-start justify-between gap-3">
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <span
                        className="inline-block px-3 py-1 rounded-full text-xs font-extrabold"
                        style={statusBadgeStyle(item.status)}
                      >
                        {statusLabel}
                      </span>
                      <h3 className="font-extrabold text-xl truncate" style={{ color: 'var(--navy)' }}>
                        {item.job_title || `${t('assignment', lang)} · ${item.id.slice(0, 8)}`}
                      </h3>
                      {item.job_area && (
                        <p className="text-sm font-medium" style={{ color: 'var(--dhuan)' }}>
                          📍 {item.job_area}
                        </p>
                      )}
                    </div>
                    <span className="text-2xl font-extrabold shrink-0 mt-1" style={{ color: 'var(--orange)' }} aria-hidden="true">
                      ›
                    </span>
                  </Link>

                  {needsRating && (
                    <Link
                      to={`/assignments/${item.id}`}
                      className="inline-flex mt-4 h-12 w-full items-center justify-center rounded-xl px-4 font-extrabold kk-btn-orange"
                    >
                      ⭐ {t('rateNow', lang)}
                    </Link>
                  )}
                </article>
              );
            })}
          </div>
        </div>
      </div>
    </main>
  );
}
