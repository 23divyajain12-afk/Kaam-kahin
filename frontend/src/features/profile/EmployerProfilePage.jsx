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
  const profileIncomplete = profile && !isEmployerProfileComplete(profile);
  const [businessName, setBusinessName] = useState('');
  const [empType, setEmpType] = useState('contractor');
  const [toast, setToast] = useState('');

  useEffect(() => {
    apiFetch('/api/employers/profile')
      .then((data) => {
        setProfile(data);
        setBusinessName(data.business_name || '');
        setEmpType(data.employer_type || 'contractor');
      })
      .catch(() => {});
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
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
      setToast(err.message);
    }
  };

  const handleAddWorker = async () => {
    const res = await apiFetch('/api/auth/role', {
      method: 'POST',
      body: JSON.stringify({ role: 'worker' }),
    });
    setUser(res.user);
    navigate('/worker/skills');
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
            <p>{t('finishEmployerProfile', lang)}</p>
            <Link to="/location?role=employer" className="mt-2 inline-block underline">{t('locationTitle', lang)}</Link>
          </section>
        )}
        <div>
          <h2 className="font-bold text-2xl" style={{ color: 'var(--syahi)' }}>{user?.full_name}</h2>
          <p className="text-base" style={{ color: 'var(--dhuan)' }}>{user?.mobile}</p>
        </div>
        {user?.id && <ProfileRatings userId={user.id} role="employer" lang={lang} />}

        <div className="rounded-[14px] border" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
          <Link to="/location?role=employer" className="flex items-center justify-between p-4 min-h-[56px]">
            <span className="font-bold text-lg" style={{ color: 'var(--syahi)' }}>{t('locationTitle', lang)}</span>
            <span className="text-base font-medium truncate max-w-[180px]" style={{ color: 'var(--neel)' }}>
              {profile?.area ? `${profile.area}, ${profile.city || ''}` : '›'}
            </span>
          </Link>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('businessName', lang)}
            </label>
            <input
              type="text"
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
              className="w-full rounded-[12px] border-2 px-3 py-3 text-lg"
              style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', color: 'var(--syahi)' }}
            />
          </div>

          <div>
            <label className="block font-bold mb-1 text-lg" style={{ color: 'var(--syahi)' }}>
              {t('employerType', lang)}
            </label>
            <div className="flex gap-2">
              {['individual', 'contractor', 'company'].map((et) => (
                <button
                  key={et}
                  type="button"
                  onClick={() => setEmpType(et)}
                  className="flex-1 py-3 rounded-[12px] font-bold text-base border-2"
                  style={{
                    background: empType === et ? 'var(--neel)' : 'var(--kagaz)',
                    color: empType === et ? 'var(--kagaz)' : 'var(--neel)',
                    borderColor: empType === et ? 'var(--neel)' : 'var(--rekha)',
                  }}
                >
                  {t(et, lang)}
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
          {user?.is_worker ? (
            <Link
              to="/worker/profile"
              className="block w-full text-center py-4 rounded-[14px] border-2 font-bold text-lg"
              style={{ borderColor: 'var(--rekha)', color: 'var(--neel)', background: 'var(--kagaz)' }}
            >
              {t('switchToWorker', lang)}
            </Link>
          ) : (
            <button
              onClick={handleAddWorker}
              className="w-full py-4 rounded-[14px] border-2 font-bold text-lg"
              style={{ borderColor: 'var(--rekha)', color: 'var(--neel)', background: 'var(--kagaz)' }}
            >
              {t('addSecondRoleWorker', lang)}
            </button>
          )}
        </div>
      </div>

      <Toast message={toast} />
    </div>
  );
}
