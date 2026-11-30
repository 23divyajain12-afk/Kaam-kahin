import React, { useEffect, useState } from 'react';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';

const LOADING_COPY = {
  hi: 'सूचनाएँ लोड हो रही हैं…',
  mr: 'सूचना लोड होत आहेत…',
  en: 'Loading notifications…',
};

export default function NotificationsPage() {
  const { lang } = useAuth();
  const [items, setItems] = useState([]);
  const [invitations, setInvitations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      apiFetch('/api/notifications'),
      apiFetch('/api/team-invitations/mine'),
    ])
      .then(([notifications, invites]) => {
        if (!active) return;
        setItems(notifications.notifications || []);
        setInvitations(invites.invitations || []);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  async function respond(invitationId, decision) {
    setBusyId(invitationId);
    setError('');
    try {
      await apiFetch(`/api/team-invitations/${invitationId}/respond`, {
        method: 'POST',
        body: JSON.stringify({ decision }),
      });
      setInvitations((current) => current.filter((item) => item.id !== invitationId));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <main className="kk-light-backdrop min-h-screen pb-32 font-mukta">
      <div className="kk-shell">
        <TopBar title={t('notifications', lang)} />

        <div className="p-5 space-y-4 flex-1">
          {error && <p role="alert" className="worker-error text-sm">{error}</p>}

          {loading && (
            <div className="worker-empty-state">
              <span>⏳</span>
              <p className="mt-2 font-semibold">{LOADING_COPY[lang] || LOADING_COPY.en}</p>
            </div>
          )}

          {/* Team Invitations */}
          {!loading && invitations.map((invite) => (
            <article
              key={invite.id}
              className="kk-card p-5 border-l-4"
              style={{ borderLeftColor: '#FF9F35' }}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span
                    className="inline-block px-2.5 py-0.5 rounded-full text-xs font-extrabold mb-1.5"
                    style={{ background: '#FFF1D6', color: '#9A5700' }}
                  >
                    👥 {t('formTeam', lang)}
                  </span>
                  <h3 className="font-extrabold text-lg" style={{ color: 'var(--navy)' }}>
                    {invite.inviter_name}
                  </h3>
                  <p className="text-sm mt-0.5" style={{ color: 'var(--dhuan)' }}>
                    {invite.job_title || invite.job_area}
                  </p>
                </div>
                {invite.offered_wage != null && (
                  <span
                    className="px-3 py-1 rounded-xl font-extrabold text-base shrink-0"
                    style={{ background: 'var(--hara-soft)', color: 'var(--hara)' }}
                  >
                    ₹{invite.offered_wage}
                  </span>
                )}
              </div>

              <div className="flex gap-3 mt-4">
                <button
                  type="button"
                  disabled={busyId === invite.id}
                  onClick={() => respond(invite.id, 'accept')}
                  className="h-12 flex-1 rounded-xl font-extrabold kk-btn-orange disabled:opacity-50"
                >
                  {t('joinTeam', lang)}
                </button>
                <button
                  type="button"
                  disabled={busyId === invite.id}
                  onClick={() => respond(invite.id, 'reject')}
                  className="h-12 flex-1 rounded-xl font-bold border"
                  style={{ borderColor: 'var(--rekha)', color: 'var(--dhuan)', background: 'var(--chuna)' }}
                >
                  {t('no', lang)}
                </button>
              </div>
            </article>
          ))}

          {/* Empty state */}
          {!loading && items.length === 0 && invitations.length === 0 && (
            <div className="worker-empty-state">
              <span>🔔</span>
              <h3>{t('noNotifications', lang)}</h3>
            </div>
          )}

          {/* Notification Cards */}
          {!loading && items.length > 0 && (
            <div className="space-y-3">
              {items.map((item) => (
                <article
                  key={item.id}
                  className="kk-card p-4 flex items-start gap-3"
                >
                  <span
                    className="w-10 h-10 rounded-xl flex items-center justify-center text-lg shrink-0"
                    style={{ background: 'var(--lavender-soft)', color: 'var(--navy)' }}
                    aria-hidden="true"
                  >
                    💬
                  </span>
                  <div className="min-w-0 flex-1">
                    <strong className="block font-extrabold text-base" style={{ color: 'var(--navy)' }}>
                      {item.title}
                    </strong>
                    {item.body && (
                      <p className="text-sm mt-1 leading-relaxed" style={{ color: 'var(--dhuan)' }}>
                        {item.body}
                      </p>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
