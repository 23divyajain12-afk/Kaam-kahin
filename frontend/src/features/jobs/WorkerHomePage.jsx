import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import JobDescription from '../../components/JobDescription';
import TopBar from '../../components/TopBar';

const copy = {
  hi: {
    greeting: 'नमस्ते', subtitle: 'आज आप कौन-सा काम करना चाहते हैं?', skills: 'मेरे हुनर', editSkills: 'हुनर जोड़ें', nearby: 'आपके लिए काम', nearbySub: 'आपके हुनर से मिलते-जुलते काम', emptyTitle: 'अभी कोई काम नहीं मिला', emptySub: 'थोड़ी देर बाद फिर देखें। नए काम यहाँ दिखाई देंगे।', voiceTitle: 'बोलकर बताइए', voiceSub: 'काम खोजने या मदद माँगने के लिए माइक दबाएँ।', posted: 'काम की जगह', wage: 'मजदूरी', apply: 'काम के लिए आवेदन करें', applied: 'आवेदन भेजा गया', perDay: 'प्रति दिन', perHour: 'प्रति घंटा', perJob: 'पूरे काम के',
  },
  mr: {
    greeting: 'नमस्कार', subtitle: 'आज तुम्हाला कोणते काम करायचे आहे?', skills: 'माझी कौशल्ये', editSkills: 'कौशल्ये जोडा', nearby: 'तुमच्यासाठी काम', nearbySub: 'तुमच्या कौशल्यांशी जुळणारी कामे', emptyTitle: 'सध्या काम उपलब्ध नाही', emptySub: 'थोड्या वेळाने पुन्हा पाहा. नवीन कामे येथे दिसतील.', voiceTitle: 'बोलून सांगा', voiceSub: 'काम शोधण्यासाठी किंवा मदत मागण्यासाठी माइक दाबा.', posted: 'कामाचे ठिकाण', wage: 'मजुरी', apply: 'कामासाठी अर्ज करा', applied: 'अर्ज पाठवला', perDay: 'प्रतिदिन', perHour: 'प्रतितास', perJob: 'पूर्ण कामासाठी',
  },
  en: {
    greeting: 'Hello', subtitle: 'What kind of work are you looking for today?', skills: 'My skills', editSkills: 'Add skills', nearby: 'Work for you', nearbySub: 'Opportunities that may match your skills', emptyTitle: 'No jobs found right now', emptySub: 'Please check again soon. New opportunities will appear here.', voiceTitle: 'Talk to Kaam Kahin', voiceSub: 'Tap here or use the microphone below to find work.', posted: 'Work location', wage: 'Wages', apply: 'Apply for this job', applied: 'Application sent', perDay: 'per day', perHour: 'per hour', perJob: 'per job',
  },
};

function wageLabel(type, lang) {
  const labels = copy[lang] || copy.en;
  const value = String(type || '').toLowerCase();
  if (value.includes('hour')) return labels.perHour;
  if (value.includes('job') || value.includes('fixed')) return labels.perJob;
  return labels.perDay;
}

export default function WorkerHomePage() {
  const { user, lang } = useAuth();
  const navigate = useNavigate();
  const words = copy[lang] || copy.en;
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState([]);
  const [teams, setTeams] = useState([]);
  const [suggestions, setSuggestions] = useState({});
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busyJobId, setBusyJobId] = useState(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch('/api/jobs/search'),
      apiFetch('/api/applications/mine'),
      apiFetch('/api/teams/mine'),
    ]).then(([jobData, appData, teamData]) => {
      if (!active) return;
      setJobs(jobData.jobs || []);
      setApplications(appData.applications || []);
      const mine = teamData.teams || [];
      setTeams(mine);
      Promise.all(mine.map(async (team) => {
        const result = await apiFetch(`/api/teams/${team.id}/suggestions`);
        return [team.id, result.suggestions || []];
      })).then((rows) => { if (active) setSuggestions(Object.fromEntries(rows)); }).catch(() => {});
    }).catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function apply(jobId) {
    setBusyJobId(jobId);
    setError('');
    try {
      await apiFetch(`/api/jobs/${jobId}/applications`, { method: 'POST', body: '{}' });
      const data = await apiFetch('/api/applications/mine');
      setApplications(data.applications || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyJobId(null);
    }
  }

  async function formTeam(jobId) {
    setBusyJobId(jobId);
    setError('');
    try {
      const team = await apiFetch('/api/teams', { method: 'POST', body: JSON.stringify({ job_id: jobId, target_size: 3 }) });
      setTeams((current) => [team, ...current]);
      const result = await apiFetch(`/api/teams/${team.id}/suggestions`);
      setSuggestions((current) => ({ ...current, [team.id]: result.suggestions || [] }));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyJobId(null);
    }
  }

  async function invite(teamId, workerId) {
    setError('');
    try {
      await apiFetch(`/api/teams/${teamId}/invite`, { method: 'POST', body: JSON.stringify({ worker_id: workerId }) });
      const team = await apiFetch(`/api/teams/${teamId}`);
      setTeams((current) => current.map((item) => item.id === team.id ? team : item));
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitTeam(teamId) {
    setError('');
    try {
      const team = await apiFetch(`/api/teams/${teamId}/submit`, { method: 'POST' });
      setTeams((current) => current.map((item) => item.id === team.id ? team : item));
    } catch (err) {
      setError(err.message);
    }
  }

  const appliedIds = new Set(applications.map((item) => item.job_id));
  const displayName = user?.full_name || user?.name || '';

  return (
    <main className="worker-home kk-light-backdrop min-h-screen pb-32 font-mukta">
      <TopBar
        title="Kaam Kahin"
        backTo={false}
        right={
          <button
            type="button"
            onClick={() => navigate('/notifications')}
            className="worker-icon-button"
            aria-label={t('notifications', lang)}
          >
            🔔
          </button>
        }
      />

      <div className="worker-home-content">
        <section className="worker-welcome">
          <div>
            <p className="worker-eyebrow">{words.greeting}{displayName ? `, ${displayName}` : ''} 👋</p>
            <h2>{words.subtitle}</h2>
          </div>
          <div className="worker-welcome-art" aria-hidden="true">🧰</div>
        </section>

        <button type="button" className="worker-skills-card" onClick={() => navigate('/worker/skills')}>
          <span className="worker-skills-icon" aria-hidden="true">🛠️</span>
          <span className="worker-skills-copy"><strong>{words.skills}</strong><small>{words.editSkills}</small></span>
          <span className="worker-card-arrow" aria-hidden="true">›</span>
        </button>

        <button
          type="button"
          className="worker-voice-hint"
          aria-label={words.voiceTitle}
          onClick={() => window.dispatchEvent(new CustomEvent('kk:open-voice'))}
        >
          <div className="worker-voice-symbol" aria-hidden="true">🎙️</div>
          <div className="flex-1">
            <h3>{words.voiceTitle}</h3>
            <p>{words.voiceSub}</p>
          </div>
          <span className="text-2xl font-extrabold" style={{ color: '#D97706' }} aria-hidden="true">›</span>
        </button>

        <section className="worker-jobs-section">
          <div className="worker-section-heading">
            <div><h2>{words.nearby}</h2><p>{words.nearbySub}</p></div>
            <span className="worker-job-count">{jobs.length}</span>
          </div>

          {error && <p role="alert" className="worker-error">{error}</p>}
          {loading && (
            <div className="worker-empty-state">
              <span>⏳</span>
              <p className="mt-2 font-semibold">{lang === 'hi' ? 'काम ढूँढ रहे हैं…' : lang === 'mr' ? 'काम शोधत आहोत…' : 'Finding work for you…'}</p>
            </div>
          )}
          {!loading && jobs.length === 0 && (
            <div className="worker-empty-state"><span>🔎</span><h3>{words.emptyTitle}</h3><p>{words.emptySub}</p></div>
          )}

          <div className="worker-job-list">
            {jobs.map((job) => {
              const team = teams.find((item) => item.job_id === job.id);
              const rows = team ? suggestions[team.id] || [] : [];
              const title = job.title || job.skill_name_hi || job.skill_name_en || 'Work opportunity';
              return (
                <article key={job.id} className="worker-job-card">
                  <div className="worker-job-topline">
                    <span className="worker-job-tag">💼 {lang === 'hi' ? 'काम का अवसर' : lang === 'mr' ? 'कामाची संधी' : 'JOB OPPORTUNITY'}</span>
                    {job.work_date && <span className="worker-job-date">📅 {job.work_date}</span>}
                  </div>
                  <h3>{title}</h3>
                  <p className="worker-job-location">📍 {job.area || 'Location not specified'}</p>
                  {job.description && <div className="worker-job-description"><JobDescription description={job.description} lang={lang} /></div>}
                  {job.offered_wage != null && (
                    <div className="worker-wage">
                      <span>{words.wage}</span>
                      <strong>₹{job.offered_wage}</strong>
                      <small>{wageLabel(job.wage_type, lang)}</small>
                    </div>
                  )}

                  {appliedIds.has(job.id) ? (
                    <div className="worker-applied-state">✓ {words.applied}</div>
                  ) : (
                    <button
                      type="button"
                      disabled={busyJobId === job.id}
                      onClick={() => apply(job.id)}
                      className="worker-primary-action"
                    >
                      {busyJobId === job.id ? '…' : words.apply} <span aria-hidden="true">→</span>
                    </button>
                  )}

                  {appliedIds.has(job.id) && !team && (
                    <button
                      type="button"
                      disabled={busyJobId === job.id}
                      onClick={() => formTeam(job.id)}
                      className="worker-secondary-action"
                    >
                      👥 {t('formTeam', lang)}
                    </button>
                  )}
                  {team && (
                    <div className="worker-team-panel">
                      <strong className="text-base" style={{ color: 'var(--navy)' }}>
                        👥 {t('teamSlots', lang)}: {team.members.length}/{team.target_size}
                      </strong>
                      <div className="flex flex-wrap gap-2.5 my-3">
                        {Array.from({ length: team.target_size }).map((_, index) => {
                          const member = team.members[index];
                          return (
                            <div
                              key={index}
                              className="w-14 h-14 rounded-2xl flex flex-col items-center justify-center border-2 text-xs font-bold"
                              style={{
                                borderColor: member ? '#FF9F35' : 'var(--lavender)',
                                background: member ? 'var(--navy)' : 'var(--chuna)',
                                color: member ? '#FFFFFF' : 'var(--dhuan)',
                              }}
                            >
                              <span className="text-sm font-extrabold">{member ? member.full_name?.slice(0, 2) : '+'}</span>
                              <span style={{ color: member ? '#FFBD50' : 'var(--dhuan)' }}>{member ? '✓' : t('waiting', lang)}</span>
                            </div>
                          );
                        })}
                      </div>
                      {team.status === 'forming' && rows.map((worker) => (
                        <div key={worker.worker_id} className="flex justify-between items-center gap-3 py-3 border-t" style={{ borderColor: 'var(--rekha)' }}>
                          <div>
                            <div className="font-bold text-base" style={{ color: 'var(--navy)' }}>{worker.full_name}</div>
                            <span className="inline-block px-2 py-0.5 rounded-full text-xs font-bold" style={{ background: 'var(--lavender-soft)', color: 'var(--purple)' }}>
                              {worker.match_score}% match
                            </span>
                          </div>
                          <button
                            type="button"
                            onClick={() => invite(team.id, worker.worker_id)}
                            className="px-4 py-2 rounded-xl font-bold text-sm kk-btn-orange"
                          >
                            {t('invite', lang)}
                          </button>
                        </div>
                      ))}
                      {team.status === 'ready' && (
                        <button type="button" onClick={() => submitTeam(team.id)} className="worker-primary-action">
                          {t('submitTeam', lang)} →
                        </button>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        </section>
      </div>
    </main>
  );
}
