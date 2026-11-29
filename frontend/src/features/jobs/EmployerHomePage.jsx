import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import BottomNav from '../../components/BottomNav';
import JobDescription from '../../components/JobDescription';
import TopBar from '../../components/TopBar';

export default function EmployerHomePage() {
  const { lang } = useAuth();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState({});
  const [teams, setTeams] = useState({});
  const [matches, setMatches] = useState({});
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
      const teamMap = {};
      const matchMap = {};
      await Promise.all(rows.map(async (job) => {
        try {
          const result = await apiFetch(`/api/jobs/${job.id}/teams`);
          teamMap[job.id] = result.teams || [];
        } catch {
          teamMap[job.id] = [];
        }
        try {
          const result = await apiFetch(`/api/jobs/${job.id}/matches`);
          matchMap[job.id] = result.matches || [];
        } catch {
          matchMap[job.id] = [];
        }
      }));
      setTeams(teamMap);
      setMatches(matchMap);
    }).catch((err) => setError(err.message));
  }, []);

  async function approveTeam(teamId) {
    try {
      await apiFetch(`/api/teams/${teamId}/approve`, { method: 'POST' });
      setTeams((current) => {
        const next = {};
        Object.entries(current).forEach(([jobId, rows]) => {
          next[jobId] = rows.map((team) => team.id === teamId ? { ...team, status: 'approved' } : team);
        });
        return next;
      });
    } catch (err) {
      setError(err.message);
    }
  }

  async function rejectTeam(teamId) {
    try {
      await apiFetch(`/api/teams/${teamId}/reject`, { method: 'POST' });
      setTeams((current) => {
        const next = {};
        Object.entries(current).forEach(([jobId, rows]) => {
          next[jobId] = rows.map((team) => team.id === teamId ? { ...team, status: 'rejected' } : team);
        });
        return next;
      });
    } catch (err) {
      setError(err.message);
    }
  }

  async function selectIndividuals(jobId, applicationIds) {
    try {
      await apiFetch('/api/assignments', {
        method: 'POST',
        body: JSON.stringify({ job_id: jobId, application_ids: applicationIds }),
      });
    } catch (err) {
      setError(err.message);
    }
  }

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
            <JobDescription description={job.description} lang={lang} />
            <div>{(applications[job.id] || []).length} {t('applicants', lang)}</div>
            <div className="mt-3">
              <strong>{t('rankedIndividuals', lang)}</strong>
              {(matches[job.id] || []).slice(0, 5).map((worker) => (
                <div key={worker.worker_id} className="flex justify-between py-2">
                  <span>{worker.full_name} · {worker.match_score}%</span>
                </div>
              ))}
            </div>
            {(applications[job.id] || []).length > 0 && (
              <button type="button" onClick={() => selectIndividuals(job.id, (applications[job.id] || []).map((item) => item.id))} className="h-12 px-4 rounded-xl mt-2" style={{ background: 'var(--neel)', color: 'white' }}>
                {t('selectIndividuals', lang)}
              </button>
            )}
            {(teams[job.id] || []).filter((team) => team.status === 'submitted').map((team) => (
              <section key={team.id} className="mt-4 p-4 rounded-xl border" style={{ borderColor: 'var(--rekha)', background: 'var(--kagaz)' }}>
                <strong>{t('teamReview', lang)} · {team.members.length}/{team.target_size}</strong>
                {team.members.map((member) => (
                  <div key={member.worker_id} className="py-1">
                    {member.full_name} · {member.experience_years} {t('yearsExp', lang)} · ★ {member.rating_avg}
                  </div>
                ))}
                <div className="flex gap-3 mt-3">
                  <button type="button" onClick={() => approveTeam(team.id)} className="h-12 flex-1 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>{t('approveTeam', lang)}</button>
                  <button type="button" onClick={() => rejectTeam(team.id)} className="h-12 flex-1 rounded-xl" style={{ color: 'var(--laal)', border: '1px solid var(--laal)' }}>{t('rejectTeam', lang)}</button>
                </div>
              </section>
            ))}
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
