import React, { useEffect, useState } from 'react';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import BottomNav from '../../components/BottomNav';
import TopBar from '../../components/TopBar';

export default function MyWorkPage() {
  const { user, lang } = useAuth();
  const [applications, setApplications] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    apiFetch('/api/applications/mine')
      .then((data) => setApplications(data.applications || []))
      .catch((err) => setError(err.message));
  }, []);

  return (
    <main className="min-h-screen pb-24" style={{ background: 'var(--chuna)' }}>
      <TopBar title={t('myWork', lang)} backTo={false} />
      <div className="p-5">
        {error && <p role="alert" style={{ color: 'var(--laal)' }}>{error}</p>}
        {applications.length === 0 && <p>{t('noJobs', lang)}</p>}
        {applications.map((item) => (
          <article key={item.id} className="border-b py-4" style={{ borderColor: 'var(--rekha)' }}>
            <strong>{item.job_title || item.skill_name_hi || item.skill_name_en}</strong>
            <div>{item.job_area} · {item.work_date}</div>
            <div>{item.status}</div>
          </article>
        ))}
      </div>
      <BottomNav role={user?.is_employer ? 'employer' : 'worker'} lang={lang} active="work" />
    </main>
  );
}
