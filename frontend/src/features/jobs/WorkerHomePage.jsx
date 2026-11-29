import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import BottomNav from '../../components/BottomNav';
import JobDescription from '../../components/JobDescription';
import TopBar from '../../components/TopBar';

export default function WorkerHomePage() {
  const { user, lang } = useAuth();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState([]);
  const [teams, setTeams] = useState([]);
  const [suggestions, setSuggestions] = useState({});
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([
      apiFetch('/api/jobs/search'),
      apiFetch('/api/applications/mine'),
      apiFetch('/api/teams/mine'),
    ]).then(([jobData, appData, teamData]) => {
      setJobs(jobData.jobs || []);
      setApplications(appData.applications || []);
      const mine = teamData.teams || [];
      setTeams(mine);
      Promise.all(mine.map(async (team) => {
        const result = await apiFetch(`/api/teams/${team.id}/suggestions`);
        return [team.id, result.suggestions || []];
      })).then((rows) => setSuggestions(Object.fromEntries(rows))).catch(() => {});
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

  async function formTeam(jobId) {
    try {
      const team = await apiFetch('/api/teams', {
        method: 'POST',
        body: JSON.stringify({ job_id: jobId, target_size: 3 }),
      });
      setTeams((current) => [team, ...current]);
      const result = await apiFetch(`/api/teams/${team.id}/suggestions`);
      setSuggestions((current) => ({ ...current, [team.id]: result.suggestions || [] }));
    } catch (err) {
      setError(err.message);
    }
  }

  async function invite(teamId, workerId) {
    try {
      await apiFetch(`/api/teams/${teamId}/invite`, {
        method: 'POST',
        body: JSON.stringify({ worker_id: workerId }),
      });
      const team = await apiFetch(`/api/teams/${teamId}`);
      setTeams((current) => current.map((item) => item.id === team.id ? team : item));
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitTeam(teamId) {
    try {
      const team = await apiFetch(`/api/teams/${teamId}/submit`, { method: 'POST' });
      setTeams((current) => current.map((item) => item.id === team.id ? team : item));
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
        {jobs.map((job) => {
          const team = teams.find((item) => item.job_id === job.id);
          const rows = team ? suggestions[team.id] || [] : [];
          return (
            <article key={job.id} className="border-b py-4" style={{ borderColor: 'var(--rekha)' }}>
              <div className="flex items-center justify-between">
                <div>
                  <strong>{job.title || job.skill_name_hi || job.skill_name_en}</strong>
                  <div>{job.area} · {job.work_date}</div>
                  <JobDescription description={job.description} lang={lang} />
                  {job.offered_wage != null && <div>₹{job.offered_wage} / {job.wage_type}</div>}
                </div>
                {appliedIds.has(job.id) ? (
                  team ? (
                    <span className="font-bold" style={{ color: 'var(--neel)' }}>{team.status}</span>
                  ) : (
                    <button type="button" onClick={() => formTeam(job.id)} className="h-12 px-4 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
                      {t('formTeam', lang)}
                    </button>
                  )
                ) : (
                  <button type="button" onClick={() => apply(job.id)} className="h-12 px-4 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
                    {t('apply', lang)}
                  </button>
                )}
              </div>
              {team && (
                <div className="mt-4">
                  <strong>{t('teamSlots', lang)}: {team.members.length}/{team.target_size}</strong>
                  <div className="flex gap-2 my-3">
                    {Array.from({ length: team.target_size }).map((_, index) => {
                      const member = team.members[index];
                      return (
                        <div key={index} className="w-14 h-14 rounded-full flex flex-col items-center justify-center border" style={{ borderColor: 'var(--rekha)' }}>
                          <span>{member ? member.full_name?.slice(0, 2) : '+'}</span>
                          <span>{member ? '✓' : t('waiting', lang)}</span>
                        </div>
                      );
                    })}
                  </div>
                  {team.status === 'forming' && rows.map((worker) => (
                    <div key={worker.worker_id} className="flex justify-between items-center py-3 border-t" style={{ borderColor: 'var(--rekha)' }}>
                      <span>{worker.full_name} · {worker.match_score}%</span>
                      <button type="button" onClick={() => invite(team.id, worker.worker_id)} className="h-12 px-4 rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
                        {t('invite', lang)}
                      </button>
                    </div>
                  ))}
                  {team.status === 'ready' && (
                    <button type="button" onClick={() => submitTeam(team.id)} className="h-14 w-full rounded-xl" style={{ background: 'var(--neel)', color: 'white' }}>
                      {t('submitTeam', lang)}
                    </button>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </div>
      <BottomNav role="worker" lang={lang} active="work" />
    </main>
  );
}
