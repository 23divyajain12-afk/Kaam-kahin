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
  const profileIncomplete = profile && !isWorkerProfileComplete(profile);
  const [exp, setExp] = useState('0');
  const [wage, setWage] = useState('');
  const [maxDist, setMaxDist] = useState('10');
  const [avail, setAvail] = useState('available');
  const [toast, setToast] = useState('');

  useEffect(() => {
    apiFetch('/api/workers/profile')
      .then((data) => {
        setProfile(data);
        setExp(String(data.experience_years ?? 0));
        setWage(data.preferred_wage != null ? String(data.preferred_wage) : '');
        setMaxDist(String(data.max_distance_km ?? 10));
        setAvail(data.availability_status || 'available');
      })
      .catch(() => {});
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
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
      setToast(err.message);
    }
  };

  const handleAddEmployer = async () => {
    const res = await apiFetch('/api/auth/role', {
      method: 'POST',
      body: JSON.stringify({ role: 'employer' }),
    });
    setUser(res.user);
    navigate('/employer/profile');
  };

  const handleLogout = async () => {
    await logout();
    navigate('/', { replace: true });
  };

  return (
    <div className="min-h-screen flex flex-col font-mukta pb-24" style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}>
      <TopBar
        title={t('myProfile', lang)}
        backTo={false}
        right={
          <button onClick={handleLogout} className="text-base font-bold px-3 py-2" style={{ color: 'var(--laal)' }}>
            {t('logout', lang)}
          </button>
        }
      />

      <div className="p-5 space-y-6">
        {profileIncomplete && (
          <section className="rounded-xl border p-4" style={{ background: 'var(--kagaz)', borderColor: 'var(--haldi)' }} role="status">
            <h2 className="font-bold text-lg">{t('finishProfileTitle', lang)}</h2>
            <p>{t('finishWorkerProfile', lang)}</p>
            <div className="mt-2 flex gap-4">
              <Link to="/location?role=worker" className="underline">{t('locationTitle', lang)}</Link>
              <Link to="/worker/skills" className="underline">{t('mySkills', lang)}</Link>
            </div>
          </section>
        )}
        <div>
          <h2 className="font-bold text-2xl" style={{ color: 'var(--syahi)' }}>{user?.full_name}</h2>
          <p className="text-base" style={{ color: 'var(--dhuan)' }}>{user?.mobile}</p>
        </div>
        {user?.id && <ProfileRatings userId={user.id} role="worker" lang={lang} />}

        {/* Navigation rows */}
        <div className="divide-y rounded-[14px] border" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
          <Link to="/worker/skills" className="flex items-center justify-between p-4 min-h-[56px]">
            <span className="font-bold text-lg" style={{ color: 'var(--syahi)' }}>{t('mySkills', lang)}</span>
            <span className="text-base font-bold" style={{ color: 'var(--neel)' }}>
              {profile?.skills?.length || 0} ›
            </span>
          </Link>
          <Link to="/location?role=worker" className="flex items-center justify-between p-4 min-h-[56px]">
            <span className="font-bold text-lg" style={{ color: 'var(--syahi)' }}>{t('locationTitle', lang)}</span>
            <span className="text-base font-medium truncate max-w-[180px]" style={{ color: 'var(--neel)' }}>
              {profile?.area ? `${profile.area}, ${profile.city || ''}` : '›'}
            </span>
          </Link>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('experienceYears', lang)}
            </label>
            <input
              type="number"
              min="0"
              step="0.5"
              value={exp}
              onChange={(e) => setExp(e.target.value)}
              className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
              style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
            />
          </div>

          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('preferredWage', lang)}
            </label>
            <input
              type="number"
              min="0"
              value={wage}
              onChange={(e) => setWage(e.target.value)}
              placeholder="700"
              className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
              style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
            />
          </div>

          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('maxDistance', lang)}
            </label>
            <input
              type="number"
              min="1"
              max="100"
              value={maxDist}
              onChange={(e) => setMaxDist(e.target.value)}
              className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
              style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
            />
          </div>

          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('availabilityStatus', lang)}
            </label>
            <div className="flex gap-2">
              {['available', 'busy', 'offline'].map((st) => (
                <button
                  key={st}
                  type="button"
                  onClick={() => setAvail(st)}
                  className="flex-1 py-3 rounded-[12px] font-bold text-base border-2"
                  style={{
                    background: avail === st ? 'var(--neel)' : 'var(--kagaz)',
                    color: avail === st ? 'var(--kagaz)' : 'var(--neel)',
                    borderColor: avail === st ? 'var(--neel)' : 'var(--rekha)',
                  }}
                >
                  {t(st, lang)}
                </button>
              ))}
            </div>
          </div>

          <button
            type="submit"
            className="w-full rounded-[14px] font-bold text-xl"
            style={{ minHeight: 64, background: 'var(--neel)', color: 'var(--kagaz)' }}
          >
            {t('save', lang)}
          </button>
        </form>

        <div className="pt-2">
          {user?.is_employer ? (
            <Link
              to="/employer/profile"
              className="block w-full text-center py-4 rounded-[14px] border-2 font-bold text-lg"
              style={{ borderColor: 'var(--rekha)', color: 'var(--neel)', background: 'var(--kagaz)' }}
            >
              {t('switchToEmployer', lang)}
            </Link>
          ) : (
            <button
              onClick={handleAddEmployer}
              className="w-full py-4 rounded-[14px] border-2 font-bold text-lg"
              style={{ borderColor: 'var(--rekha)', color: 'var(--neel)', background: 'var(--kagaz)' }}
            >
              {t('addSecondRoleEmployer', lang)}
            </button>
          )}
        </div>
      </div>

      <Toast message={toast} />
    </div>
  );
}
