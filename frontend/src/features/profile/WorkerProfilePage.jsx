import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Toast from '../../components/Toast';
import ProfileRatings from '../../components/ProfileRatings';
import { isWorkerProfileComplete } from '../../app/profileCompletion';

export default function WorkerProfilePage() {
  const { user, setUser, lang, logout } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const profileIncomplete = profile && !isWorkerProfileComplete(profile);
  const [exp, setExp] = useState('0');
  const [wage, setWage] = useState('');
  const [maxDist, setMaxDist] = useState('10');
  const [avail, setAvail] = useState('available');
  const [toast, setToast] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiFetch('/api/workers/profile')
      .then((data) => {
        if (!active) return;
        setProfile(data);
        setExp(String(data.experience_years ?? 0));
        setWage(data.preferred_wage != null ? String(data.preferred_wage) : '');
        setMaxDist(String(data.max_distance_km ?? 10));
        setAvail(data.availability_status || 'available');
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const updated = await apiFetch('/api/workers/profile', {
        method: 'PUT',
        body: JSON.stringify({
          experience_years: Number(exp) || 0,
          preferred_wage: wage ? Number(wage) : null,
          max_distance_km: Number(maxDist) || 10,
          availability_status: avail,
        }),
      });
      setProfile(updated);
      setToast(t('saved', lang));
      setTimeout(() => setToast(''), 3000);
    } catch (err) {
      setError(err.message);
      setToast(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleAddEmployer = async () => {
    setError('');
    try {
      const res = await apiFetch('/api/auth/role', {
        method: 'POST',
        body: JSON.stringify({ role: 'employer' }),
      });
      setUser(res.user);
      navigate('/employer/profile');
    } catch (err) {
      setError(err.message);
      setToast(err.message);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/', { replace: true });
  };

  const initials = (user?.full_name || 'W').trim().slice(0, 2).toUpperCase();
  const availColors = {
    available: { bg: 'rgba(22, 128, 77, 0.25)', text: '#6EE7B7', border: 'rgba(110, 231, 183, 0.45)' },
    busy: { bg: 'rgba(255, 159, 53, 0.25)', text: '#FFBD50', border: 'rgba(255, 189, 80, 0.45)' },
    offline: { bg: 'rgba(174, 184, 255, 0.18)', text: '#AEB8FF', border: 'rgba(174, 184, 255, 0.35)' },
  }[avail] || { bg: 'rgba(174, 184, 255, 0.18)', text: '#AEB8FF', border: 'rgba(174, 184, 255, 0.35)' };

  return (
    <div className="kk-light-backdrop font-mukta">
      <div className="kk-shell pb-32">
        <TopBar
          title={t('myProfile', lang)}
          backTo={false}
          right={
            <button
              type="button"
              onClick={handleLogout}
              className="text-sm font-extrabold px-3 py-1.5 rounded-xl border transition-colors hover:bg-white/10"
              style={{ color: '#FFB4B4', borderColor: 'rgba(255, 180, 180, 0.35)' }}
            >
              {t('logout', lang)}
            </button>
          }
        />

        <div className="p-5 space-y-5 flex-1">
          {/* Worker Identity Hero */}
          <section className="kk-hero-card p-5 flex items-center gap-4">
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center font-extrabold text-2xl shrink-0 shadow-lg"
              style={{
                background: 'linear-gradient(135deg, #FFBD50, #FF8B32)',
                color: '#1A1333',
              }}
            >
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="font-extrabold text-2xl truncate text-white">{user?.full_name}</h2>
                <span
                  className="px-2.5 py-0.5 rounded-full text-xs font-extrabold border"
                  style={{ background: availColors.bg, color: availColors.text, borderColor: availColors.border }}
                >
                  {t(avail, lang)}
                </span>
              </div>
              <p className="text-sm mt-0.5 font-medium" style={{ color: '#AEB8FF' }}>
                📱 {user?.mobile} · {t('workerRoleSub', lang)}
              </p>
            </div>
          </section>

          {error && (
            <p role="alert" className="worker-error text-sm">
              {error}
            </p>
          )}

          {profileIncomplete && (
            <section
              className="rounded-2xl border-2 p-4 shadow-sm"
              style={{ background: '#FFF9EE', borderColor: '#FF9F35', color: 'var(--navy)' }}
              role="status"
            >
              <div className="flex items-start gap-3">
                <span className="text-2xl" aria-hidden="true">⚡</span>
                <div className="flex-1">
                  <h2 className="font-extrabold text-lg">{t('finishProfileTitle', lang)}</h2>
                  <p className="text-sm mt-0.5" style={{ color: 'var(--dhuan)' }}>{t('finishWorkerProfile', lang)}</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Link
                      to="/location?role=worker"
                      className="px-3.5 py-2 rounded-xl font-bold text-sm kk-btn-orange"
                    >
                      📍 {t('locationTitle', lang)}
                    </Link>
                    <Link
                      to="/worker/skills"
                      className="px-3.5 py-2 rounded-xl font-bold text-sm kk-btn-navy"
                    >
                      🛠️ {t('mySkills', lang)}
                    </Link>
                  </div>
                </div>
              </div>
            </section>
          )}

          {user?.id && <ProfileRatings userId={user.id} role="worker" lang={lang} />}

          {/* Quick setup navigation cards */}
          <div className="kk-card divide-y overflow-hidden" style={{ borderColor: 'var(--rekha)' }}>
            <Link to="/worker/skills" className="flex items-center justify-between p-4 min-h-[64px] hover:bg-[#F8F9FE] transition-colors">
              <div className="flex items-center gap-3">
                <span className="w-11 h-11 rounded-xl flex items-center justify-center text-xl shrink-0" style={{ background: '#FFF1D6' }}>
                  🛠️
                </span>
                <span className="font-extrabold text-lg" style={{ color: 'var(--navy)' }}>{t('mySkills', lang)}</span>
              </div>
              <span className="px-3 py-1 rounded-full text-sm font-extrabold" style={{ background: 'var(--lavender-soft)', color: 'var(--navy)' }}>
                {profile?.skills?.length || 0} ›
              </span>
            </Link>

            <Link to="/location?role=worker" className="flex items-center justify-between p-4 min-h-[64px] hover:bg-[#F8F9FE] transition-colors">
              <div className="flex items-center gap-3 min-w-0">
                <span className="w-11 h-11 rounded-xl flex items-center justify-center text-xl shrink-0" style={{ background: 'var(--lavender-soft)' }}>
                  📍
                </span>
                <span className="font-extrabold text-lg" style={{ color: 'var(--navy)' }}>{t('locationTitle', lang)}</span>
              </div>
              <span className="text-sm font-bold truncate max-w-[180px]" style={{ color: 'var(--purple)' }}>
                {profile?.area ? `${profile.area}${profile.city ? `, ${profile.city}` : ''} ›` : '›'}
              </span>
            </Link>
          </div>

          {/* Preferences Form */}
          <form onSubmit={handleSave} className="kk-card p-5 space-y-4">
            {loading && (
              <p className="text-sm font-medium" style={{ color: 'var(--dhuan)' }}>⏳ …</p>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold mb-1.5 text-base" style={{ color: 'var(--navy)' }}>
                  {t('experienceYears', lang)}
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.5"
                  value={exp}
                  onChange={(e) => setExp(e.target.value)}
                  className="kk-input"
                />
              </div>

              <div>
                <label className="block font-bold mb-1.5 text-base" style={{ color: 'var(--navy)' }}>
                  {t('preferredWage', lang)}
                </label>
                <input
                  type="number"
                  min="0"
                  value={wage}
                  onChange={(e) => setWage(e.target.value)}
                  placeholder="700"
                  className="kk-input"
                />
              </div>
            </div>

            <div>
              <label className="block font-bold mb-1.5 text-base" style={{ color: 'var(--navy)' }}>
                {t('maxDistance', lang)}
              </label>
              <input
                type="number"
                min="1"
                max="100"
                value={maxDist}
                onChange={(e) => setMaxDist(e.target.value)}
                className="kk-input"
              />
            </div>

            <div>
              <label className="block font-bold mb-2 text-base" style={{ color: 'var(--navy)' }}>
                {t('availabilityStatus', lang)}
              </label>
              <div className="grid grid-cols-3 gap-2">
                {['available', 'busy', 'offline'].map((st) => {
                  const active = avail === st;
                  return (
                    <button
                      key={st}
                      type="button"
                      onClick={() => setAvail(st)}
                      className="py-3 rounded-xl font-bold text-sm sm:text-base border-2 transition-all"
                      style={{
                        background: active ? 'var(--navy)' : 'var(--chuna)',
                        color: active ? '#FFFFFF' : 'var(--navy)',
                        borderColor: active ? 'var(--navy)' : 'var(--rekha)',
                      }}
                    >
                      {t(st, lang)}
                    </button>
                  );
                })}
              </div>
            </div>

            <button
              type="submit"
              disabled={saving}
              className="w-full kk-btn-orange text-xl disabled:opacity-60"
              style={{ minHeight: 60 }}
            >
              {saving ? '…' : t('save', lang)}
            </button>
          </form>

          {/* Switch / Add Employer Role */}
          <div>
            {user?.is_employer ? (
              <Link
                to="/employer/profile"
                className="flex items-center justify-center gap-2 w-full text-center py-4 rounded-2xl border-2 font-extrabold text-lg transition-colors hover:bg-white"
                style={{ borderColor: 'var(--lavender)', color: 'var(--navy)', background: 'var(--lavender-soft)' }}
              >
                <span>🏢</span>
                <span>{t('switchToEmployer', lang)}</span>
              </Link>
            ) : (
              <button
                type="button"
                onClick={handleAddEmployer}
                className="flex items-center justify-center gap-2 w-full py-4 rounded-2xl border-2 font-extrabold text-lg transition-colors hover:bg-white"
                style={{ borderColor: 'var(--lavender)', color: 'var(--navy)', background: 'var(--lavender-soft)' }}
              >
                <span>🏢</span>
                <span>{t('addSecondRoleEmployer', lang)}</span>
              </button>
            )}
          </div>
        </div>

        <Toast message={toast} />
      </div>
    </div>
  );
}
