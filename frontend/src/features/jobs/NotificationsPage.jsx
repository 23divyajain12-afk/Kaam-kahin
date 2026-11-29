import React, { useEffect, useState } from 'react';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';

export default function NotificationsPage() {
  const { lang } = useAuth();
  const [items, setItems] = useState([]);
  const [invitations, setInvitations] = useState([]);
  useEffect(() => {
    Promise.all([
      apiFetch('/api/notifications'),
      apiFetch('/api/team-invitations/mine'),
    ]).then(([notifications, invites]) => {
      setItems(notifications.notifications || []);
      setInvitations(invites.invitations || []);
    }).catch(() => {});
  }, []);

  async function respond(invitationId, decision) {
    await apiFetch(`/api/team-invitations/${invitationId}/respond`, {
      method: 'POST',
      body: JSON.stringify({ decision }),
    });
    setInvitations((current) => current.filter((item) => item.id !== invitationId));
  }

  return (
    <main className="min-h-screen pb-24" style={{ background: 'var(--chuna)' }}>
      <TopBar title={t('notifications', lang)} />
      <div className="p-5">
        {invitations.map((invite) => (
          <article key={invite.id} className="mb-4 p-4 rounded-xl border" style={{ borderColor: 'var(--rekha)', background: 'var(--kagaz)' }}>
            <strong>{invite.inviter_name}</strong>
            <div>{invite.job_title || invite.job_area}</div>
            {invite.offered_wage != null && <div>₹{invite.offered_wage}</div>}
            <div className="flex gap-3 mt-4">
              <button type="button" onClick={() => respond(invite.id, 'accept')} className="h-14 flex-1 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
                {t('joinTeam', lang)}
              </button>
              <button type="button" onClick={() => respond(invite.id, 'reject')} className="h-14 flex-1 rounded-xl" style={{ border: '1px solid var(--rekha)' }}>
                {t('no', lang)}
              </button>
            </div>
          </article>
        ))}
        {items.length === 0 && <p>{t('noNotifications', lang)}</p>}
        {items.map((item) => (
          <article key={item.id} className="border-b py-4" style={{ borderColor: 'var(--rekha)' }}>
            <strong>{item.title}</strong>
            {item.body && <div>{item.body}</div>}
          </article>
        ))}
      </div>
    </main>
  );
}
