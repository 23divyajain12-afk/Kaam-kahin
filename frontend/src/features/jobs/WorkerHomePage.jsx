import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import BottomNav from '../../components/BottomNav';
import TopBar from '../../components/TopBar';

export default function WorkerHomePage() {
  const { user, lang } = useAuth();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([
      apiFetch('/api/jobs/search'),
      apiFetch('/api/applications/mine'),
    ]).then(([jobData, appData]) => {
      setJobs(jobData.jobs || []);
      setApplications(appData.applications || []);
    }).catch((err) => setError(err.message));
  }, []);

  async function apply(jobId) {
    try {
      await apiFetch(`/api/jobs/${jobId}/applications`, { method: 'POST', body: '{}' });
      const data = await apiFetch('/api/applications/mine');
      setApplications(data.applications || []);
    } catch (err) {
      setError(err.message);
    }
  }

  const appliedIds = new Set(applications.map((item) => item.job_id));

  return (
    <main className="min-h-screen pb-24" style={{ background: 'var(--chuna)' }}>
      <TopBar title={t('findWork', lang)} backTo={false} right={<button type="button" onClick={() => navigate('/notifications')} className="w-12 h-12 text-xl" aria-label={t('notifications', lang)}>🔔</button>} />
      <div className="p-5">
        {error && <p role="alert" style={{ color: 'var(--laal)' }}>{error}</p>}
        {jobs.length === 0 && <p>{t('noJobs', lang)}</p>}
        {jobs.map((job) => (
          <article key={job.id} className="border-b py-4 flex items-center justify-between" style={{ borderColor: 'var(--rekha)' }}>
            <div>
              <strong>{job.title || job.skill_name_hi || job.skill_name_en}</strong>
              <div>{job.area} · {job.work_date}</div>
              {job.offered_wage != null && <div>₹{job.offered_wage} / {job.wage_type}</div>}
            </div>
            <button type="button" onClick={() => apply(job.id)} disabled={appliedIds.has(job.id)} className="h-12 px-4 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
              {appliedIds.has(job.id) ? t('applied', lang) : t('apply', lang)}
            </button>
          </article>
        ))}
      </div>
      <BottomNav role="worker" lang={lang} active="work" />
    </main>
  );
}
