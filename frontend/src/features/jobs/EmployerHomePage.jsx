import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import BottomNav from '../../components/BottomNav';
import TopBar from '../../components/TopBar';

export default function EmployerHomePage() {
  const { lang } = useAuth();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState({});
  const [error, setError] = useState('');

  useEffect(() => {
    apiFetch('/api/jobs').then(async (data) => {
      const rows = data.jobs || [];
      setJobs(rows);
      const map = {};
      await Promise.all(rows.map(async (job) => {
        try {
          const result = await apiFetch(`/api/jobs/${job.id}/applications`);
          map[job.id] = result.applications || [];
        } catch {
          map[job.id] = [];
        }
      }));
      setApplications(map);
    }).catch((err) => setError(err.message));
  }, []);

  return (
    <main className="min-h-screen pb-24" style={{ background: 'var(--chuna)' }}>
      <TopBar title={t('employerWork', lang)} backTo={false} right={<button type="button" onClick={() => navigate('/notifications')} className="w-12 h-12 text-xl" aria-label={t('notifications', lang)}>🔔</button>} />
      <div className="p-5">
        {error && <p role="alert" style={{ color: 'var(--laal)' }}>{error}</p>}
        {jobs.length === 0 && <p>{t('noPostedJobs', lang)}</p>}
        {jobs.map((job) => (
          <article key={job.id} className="border-b py-4" style={{ borderColor: 'var(--rekha)' }}>
            <strong>{job.title || job.skill_name_en}</strong>
            <div>{job.area} · {job.work_date}</div>
            <div>{(applications[job.id] || []).length} {t('applicants', lang)}</div>
          </article>
        ))}
        <button type="button" className="mt-5 h-16 w-full rounded-xl font-bold" style={{ background: 'var(--neel)', color: 'white' }} onClick={() => navigate('/employer/profile')}>
          {t('postWork', lang)}
        </button>
      </div>
      <BottomNav role="employer" lang={lang} active="work" />
    </main>
  );
}
