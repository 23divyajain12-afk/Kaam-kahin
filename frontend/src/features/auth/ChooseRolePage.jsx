import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';

export default function ChooseRolePage() {
  const { lang, setUser, user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const signupData = location.state;

  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const selectRole = async (role) => {
    setError('');
    setSubmitting(true);
    try {
      if (signupData && !user) {
        const res = await apiFetch('/api/auth/signup', {
          method: 'POST',
          body: JSON.stringify({
            full_name: signupData.fullName,
            mobile: signupData.mobile,
            password: signupData.password,
            role,
            consent: signupData.consent,
            language: signupData.language || lang,
          }),
        });
        setUser(res.user);
      } else if (user) {
        const res = await apiFetch('/api/auth/role', {
          method: 'POST',
          body: JSON.stringify({ role }),
        });
        setUser(res.user);
      } else {
        navigate('/signup');
        return;
      }

      if (role === 'worker') {
        navigate('/worker/skills', { replace: true });
      } else {
        navigate('/employer/profile', { replace: true });
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col font-mukta" style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}>
      <TopBar title={t('whoAreYou', lang)} />

      <div className="p-5 space-y-4 flex-1 flex flex-col justify-center">
        <button
          disabled={submitting}
          onClick={() => selectRole('worker')}
          className="w-full p-6 rounded-[14px] border-2 text-left transition-colors"
          style={{ background: 'var(--kagaz)', borderColor: 'var(--neel)', minHeight: 96 }}
        >
          <div className="font-bold text-2xl" style={{ color: 'var(--neel)' }}>
            {t('iLookForWork', lang)}
          </div>
          <div className="text-base mt-1 font-medium" style={{ color: 'var(--dhuan)' }}>
            {t('workerRoleSub', lang)}
          </div>
        </button>

        <button
          disabled={submitting}
          onClick={() => selectRole('employer')}
          className="w-full p-6 rounded-[14px] border-2 text-left transition-colors"
          style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)', minHeight: 96 }}
        >
          <div className="font-bold text-2xl" style={{ color: 'var(--syahi)' }}>
            {t('iNeedWorkers', lang)}
          </div>
          <div className="text-base mt-1 font-medium" style={{ color: 'var(--dhuan)' }}>
            {t('employerRoleSub', lang)}
          </div>
        </button>

        {error && (
          <p className="text-base font-medium p-3 rounded-[12px]" style={{ color: 'var(--laal)', background: 'var(--kagaz)' }}>
            {error}
          </p>
        )}
      </div>
    </div>
  );
}
