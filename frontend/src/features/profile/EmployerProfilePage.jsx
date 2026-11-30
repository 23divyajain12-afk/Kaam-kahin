import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Toast from '../../components/Toast';
import ProfileRatings from '../../components/ProfileRatings';
import { isEmployerProfileComplete } from '../../app/profileCompletion';

export default function EmployerProfilePage() {
  const { user, setUser, lang, logout } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const profileIncomplete = profile && !isEmployerProfileComplete(profile);
  const [businessName, setBusinessName] = useState('');
  const [empType, setEmpType] = useState('contractor');
  const [toast, setToast] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiFetch('/api/employers/profile')
      .then((data) => {
        if (!active) return;
        setProfile(data);
        setBusinessName(data.business_name || '');
        setEmpType(data.employer_type || 'contractor');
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
      const updated = await apiFetch('/api/employers/profile', {
        method: 'PUT',
        body: JSON.stringify({
          business_name: businessName.trim() || null,
          employer_type: empType,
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

  const handleAddWorker = async () => {
    setError('');
    try {
      const res = await apiFetch('/api/auth/role', {
        method: 'POST',
        body: JSON.stringify({ role: 'worker' }),
      });
      setUser(res.user);
      navigate('/worker/skills');
    } catch (err) {
      setError(err.message);
      setToast(err.message);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/', { replace: true });
  };

  const initials = (user?.full_name || 'E').trim().slice(0, 2).toUpperCase();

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
          {/* Employer Hero */}
          <section className="kk-hero-card p-5 flex items-center gap-4">
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center font-extrabold text-2xl shrink-0 shadow-lg"
              style={{
                background: 'linear-gradient(135deg, #B9B2FF, #8275E8)',
                color: '#10132D',
              }}
            >
              {initials}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="font-extrabold text-2xl truncate text-white">{user?.full_name}</h2>
                <span
                  className="px-2.5 py-0.5 rounded-full text-xs font-extrabold border"
                  style={{
                    background: 'rgba(174, 184, 255, 0.18)',
                    color: '#AEB8FF',
                    borderColor: 'rgba(174, 184, 255, 0.35)',
                  }}
                >
                  {t(empType, lang)}
                </span>
              </div>
              <p className="text-sm mt-0.5 font-medium" style={{ color: '#AEB8FF' }}>
                📱 {user?.mobile} · {t('employerRoleSub', lang)}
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
                  <p className="text-sm mt-0.5" style={{ color: 'var(--dhuan)' }}>{t('finishEmployerProfile', lang)}</p>
                  <Link
                    to="/location?role=employer"
                    className="mt-3 inline-flex items-center gap-1.5 px-4 py-2 rounded-xl font-bold text-sm kk-btn-orange"
                  >
                    📍 {t('locationTitle', lang)}
                  </Link>
                </div>
              </div>
            </section>
          )}

          {user?.id && <ProfileRatings userId={user.id} role="employer" lang={lang} />}

          {/* Location Card */}
          <div className="kk-card overflow-hidden">
            <Link to="/location?role=employer" className="flex items-center justify-between p-4 min-h-[64px] hover:bg-[#F8F9FE] transition-colors">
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

          {/* Business Details Form */}
          <form onSubmit={handleSave} className="kk-card p-5 space-y-4">
            {loading && (
              <p className="text-sm font-medium" style={{ color: 'var(--dhuan)' }}>⏳ …</p>
            )}

            <div>
              <label className="block font-bold mb-1.5 text-base" style={{ color: 'var(--navy)' }}>
                {t('businessName', lang)}
              </label>
              <input
                type="text"
                value={businessName}
                onChange={(e) => setBusinessName(e.target.value)}
                className="kk-input"
              />
            </div>

            <div>
              <label className="block font-bold mb-2 text-base" style={{ color: 'var(--navy)' }}>
                {t('employerType', lang)}
              </label>
              <div className="grid grid-cols-3 gap-2">
                {['individual', 'contractor', 'company'].map((et) => {
                  const active = empType === et;
                  return (
                    <button
                      key={et}
                      type="button"
                      onClick={() => setEmpType(et)}
                      className="py-3 rounded-xl font-bold text-sm sm:text-base border-2 transition-all"
                      style={{
                        background: active ? 'var(--navy)' : 'var(--chuna)',
                        color: active ? '#FFFFFF' : 'var(--navy)',
                        borderColor: active ? 'var(--navy)' : 'var(--rekha)',
                      }}
                    >
                      {t(et, lang)}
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

          {/* Switch / Add Worker Role */}
          <div>
            {user?.is_worker ? (
              <Link
                to="/worker/profile"
                className="flex items-center justify-center gap-2 w-full text-center py-4 rounded-2xl border-2 font-extrabold text-lg transition-colors hover:bg-white"
                style={{ borderColor: 'var(--lavender)', color: 'var(--navy)', background: 'var(--lavender-soft)' }}
              >
                <span>👷</span>
                <span>{t('switchToWorker', lang)}</span>
              </Link>
            ) : (
              <button
                type="button"
                onClick={handleAddWorker}
                className="flex items-center justify-center gap-2 w-full py-4 rounded-2xl border-2 font-extrabold text-lg transition-colors hover:bg-white"
                style={{ borderColor: 'var(--lavender)', color: 'var(--navy)', background: 'var(--lavender-soft)' }}
              >
                <span>👷</span>
                <span>{t('addSecondRoleWorker', lang)}</span>
              </button>
            )}
          </div>
        </div>

        <Toast message={toast} />
      </div>
    </div>
  );
}
