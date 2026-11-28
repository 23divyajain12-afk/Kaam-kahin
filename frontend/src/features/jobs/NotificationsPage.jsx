import React, { useEffect, useState } from 'react';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';

export default function NotificationsPage() {
  const { lang } = useAuth();
  const [items, setItems] = useState([]);
  useEffect(() => {
    apiFetch('/api/notifications').then((data) => setItems(data.notifications || [])).catch(() => setItems([]));
  }, []);

  return (
    <main className="min-h-screen" style={{ background: 'var(--chuna)' }}>
      <TopBar title={t('notifications', lang)} />
      <div className="p-5">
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
