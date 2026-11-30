import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import JobDescription from '../../components/JobDescription';
import TopBar from '../../components/TopBar';
import Toast from '../../components/Toast';

const EMP_COPY = {
  hi: {
    eyebrow: 'मालिक डैशबोर्ड',
    headline: 'भरोसेमंद कामगार चुनें और टीम संभालें',
    voiceTitle: 'बोलकर नया काम पोस्ट करें',
    voiceSub: 'नीचे माइक दबाकर काम की जानकारी बोलें',
    loading: 'आपके काम लोड हो रहे हैं…',
    selectedMsg: 'कामगार चुने गए। नियुक्ति देखें।',
    approvedMsg: 'टीम मंजूर हो गई।',
    rejectedMsg: 'टीम अस्वीकार की गई।',
  },
  mr: {
    eyebrow: 'मालक डॅशबोर्ड',
    headline: 'विश्वासू कामगार निवडा आणि टीम व्यवस्थापित करा',
    voiceTitle: 'बोलून नवीन काम पोस्ट करा',
    voiceSub: 'खालील माइक दाबून कामाची माहिती सांगा',
    loading: 'तुमची कामे लोड होत आहेत…',
    selectedMsg: 'कामगार निवडले गेले.',
    approvedMsg: 'टीम मंजूर झाली.',
    rejectedMsg: 'टीम नाकारली.',
  },
  en: {
    eyebrow: 'Employer Dashboard',
    headline: 'Manage job posts, matches & teams',
    voiceTitle: 'Post work with your voice',
    voiceSub: 'Tap here or use the mic below to create a job draft',
    loading: 'Loading your job posts…',
    selectedMsg: 'Workers selected for assignment.',
    approvedMsg: 'Team approved.',
    rejectedMsg: 'Team rejected.',
  },
};

export default function EmployerHomePage() {
  const { lang } = useAuth();
  const navigate = useNavigate();
  const words = EMP_COPY[lang] || EMP_COPY.en;
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState({});
  const [teams, setTeams] = useState({});
  const [matches, setMatches] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState('');

  const flashToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(''), 3500);
  };

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiFetch('/api/jobs').then(async (data) => {
      if (!active) return;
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
      if (!active) return;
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
      if (!active) return;
      setTeams(teamMap);
      setMatches(matchMap);
    })
      .catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function approveTeam(teamId) {
    setError('');
    try {
      await apiFetch(`/api/teams/${teamId}/approve`, { method: 'POST' });
      setTeams((current) => {
        const next = {};
        Object.entries(current).forEach(([jobId, rows]) => {
          next[jobId] = rows.map((team) => team.id === teamId ? { ...team, status: 'approved' } : team);
        });
        return next;
      });
      flashToast(words.approvedMsg);
    } catch (err) {
      setError(err.message);
    }
  }

  async function rejectTeam(teamId) {
    setError('');
    try {
      await apiFetch(`/api/teams/${teamId}/reject`, { method: 'POST' });
      setTeams((current) => {
        const next = {};
        Object.entries(current).forEach(([jobId, rows]) => {
          next[jobId] = rows.map((team) => team.id === teamId ? { ...team, status: 'rejected' } : team);
        });
        return next;
      });
      flashToast(words.rejectedMsg);
    } catch (err) {
      setError(err.message);
    }
  }

  async function selectIndividuals(jobId, applicationIds) {
    setError('');
    try {
      await apiFetch('/api/assignments', {
        method: 'POST',
        body: JSON.stringify({ job_id: jobId, application_ids: applicationIds }),
      });
      flashToast(words.selectedMsg);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="kk-light-backdrop min-h-screen pb-32 font-mukta">
      <div className="kk-shell">
        <TopBar
          title={t('employerWork', lang)}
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

        <div className="p-5 space-y-5 flex-1">
          {/* Employer Hero */}
          <section className="kk-hero-card p-5 flex items-center justify-between gap-4">
            <div>
              <p className="font-bold text-sm mb-1" style={{ color: '#FFBD50' }}>{words.eyebrow} 🏢</p>
              <h2 className="font-extrabold text-xl sm:text-2xl leading-snug text-white">{words.headline}</h2>
            </div>
            <div
              className="w-14 h-14 rounded-2xl flex items-center justify-center text-3xl shrink-0 border"
              style={{ background: 'rgba(174, 184, 255, 0.16)', borderColor: 'rgba(174, 184, 255, 0.28)' }}
              aria-hidden="true"
            >
              📋
            </div>
          </section>

          {/* Voice Post Hint */}
          <button
            type="button"
            className="worker-voice-hint mt-0"
            onClick={() => window.dispatchEvent(new CustomEvent('kk:open-voice'))}
          >
            <div className="worker-voice-symbol" aria-hidden="true">🎙️</div>
            <div className="flex-1">
              <h3>{words.voiceTitle}</h3>
              <p>{words.voiceSub}</p>
            </div>
            <span className="text-2xl font-extrabold" style={{ color: '#D97706' }} aria-hidden="true">›</span>
          </button>

          {error && <p role="alert" className="worker-error">{error}</p>}

          {loading && (
            <div className="worker-empty-state">
              <span>⏳</span>
              <p className="mt-2 font-semibold">{words.loading}</p>
            </div>
          )}

          {!loading && jobs.length === 0 && (
            <div className="worker-empty-state">
              <span>📭</span>
              <h3>{t('noPostedJobs', lang)}</h3>
              <p className="mt-1">{words.voiceSub}</p>
            </div>
          )}

          <div className="space-y-4">
            {jobs.map((job) => {
              const jobApps = applications[job.id] || [];
              const jobMatches = matches[job.id] || [];
              const submittedTeams = (teams[job.id] || []).filter((team) => team.status === 'submitted');

              return (
                <article key={job.id} className="kk-card p-5 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-extrabold text-xl" style={{ color: 'var(--navy)' }}>
                        {job.title || job.skill_name_en}
                      </h3>
                      <p className="text-sm mt-0.5 font-medium" style={{ color: 'var(--dhuan)' }}>
                        📍 {job.area}{job.work_date ? ` · 📅 ${job.work_date}` : ''}
                      </p>
                    </div>
                    <span
                      className="px-3 py-1 rounded-full text-xs font-extrabold shrink-0"
                      style={{ background: 'var(--lavender-soft)', color: 'var(--navy)' }}
                    >
                      {jobApps.length} {t('applicants', lang)}
                    </span>
                  </div>

                  <JobDescription description={job.description} lang={lang} />

                  {jobMatches.length > 0 && (
                    <div className="pt-2 border-t" style={{ borderColor: 'var(--rekha)' }}>
                      <strong className="text-sm font-extrabold block mb-2" style={{ color: 'var(--purple)' }}>
                        ⭐ {t('rankedIndividuals', lang)}
                      </strong>
                      <div className="space-y-1.5">
                        {jobMatches.slice(0, 5).map((worker) => (
                          <div
                            key={worker.worker_id}
                            className="flex items-center justify-between px-3 py-2 rounded-xl text-sm"
                            style={{ background: 'var(--chuna)' }}
                          >
                            <span className="font-bold" style={{ color: 'var(--navy)' }}>{worker.full_name}</span>
                            <span
                              className="px-2.5 py-0.5 rounded-full text-xs font-extrabold"
                              style={{ background: '#FFF1D6', color: '#9A5700' }}
                            >
                              {worker.match_score}%
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {jobApps.length > 0 && (
                    <button
                      type="button"
                      onClick={() => selectIndividuals(job.id, jobApps.map((item) => item.id))}
                      className="w-full h-12 px-4 rounded-xl font-extrabold kk-btn-orange"
                    >
                      ✓ {t('selectIndividuals', lang)}
                    </button>
                  )}

                  {submittedTeams.map((team) => (
                    <section
                      key={team.id}
                      className="mt-3 p-4 rounded-2xl border-2 space-y-2"
                      style={{ borderColor: 'var(--lavender)', background: 'var(--chuna)' }}
                    >
                      <strong className="text-base font-extrabold block" style={{ color: 'var(--navy)' }}>
                        👥 {t('teamReview', lang)} · {team.members.length}/{team.target_size}
                      </strong>
                      {team.members.map((member) => (
                        <div key={member.worker_id} className="text-sm py-1 flex items-center justify-between" style={{ color: 'var(--syahi)' }}>
                          <span className="font-bold">{member.full_name}</span>
                          <span style={{ color: 'var(--dhuan)' }}>
                            {member.experience_years} {t('yearsExp', lang)} · ★ {member.rating_avg}
                          </span>
                        </div>
                      ))}
                      <div className="flex gap-3 pt-2">
                        <button
                          type="button"
                          onClick={() => approveTeam(team.id)}
                          className="h-12 flex-1 rounded-xl font-extrabold kk-btn-orange"
                        >
                          {t('approveTeam', lang)}
                        </button>
                        <button
                          type="button"
                          onClick={() => rejectTeam(team.id)}
                          className="h-12 flex-1 rounded-xl font-bold border"
                          style={{ color: 'var(--laal)', borderColor: 'var(--laal)', background: 'var(--laal-soft)' }}
                        >
                          {t('rejectTeam', lang)}
                        </button>
                      </div>
                    </section>
                  ))}
                </article>
              );
            })}
          </div>

          <button
            type="button"
            className="w-full kk-btn-navy text-lg"
            style={{ minHeight: 58 }}
            onClick={() => navigate('/employer/profile')}
          >
            {t('postWork', lang)} →
          </button>
        </div>

        <Toast message={toast} />
      </div>
    </main>
  );
}
