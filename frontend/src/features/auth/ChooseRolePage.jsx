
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

  const cardStyle = {
    width: '100%',
    minHeight: '130px',
    padding: '24px',
    borderRadius: '22px',
    textAlign: 'left',
    background: 'var(--kagaz)',
    boxShadow: '0 10px 28px rgba(0,0,0,0.20)',
    transition: 'all 0.25s ease',
    cursor: submitting ? 'not-allowed' : 'pointer',
  };

  const roleSub = {
    hi: 'आप काम कहीं का उपयोग कैसे करना चाहते हैं?',
    mr: 'तुम्हाला काम कुठेही कसे वापरायचे आहे ते निवडा',
    en: 'Select how you want to use Kaam Kahin',
  }[lang] || 'Select how you want to use Kaam Kahin';

  return (
    <div className="kk-dark-backdrop font-mukta">
      <div className="kk-auth-shell">
        <TopBar title={t('whoAreYou', lang)} />

        <div className="px-5 py-8 flex-1 flex flex-col justify-center gap-5">

          <div className="text-center mb-5">
            <div
              style={{
                fontSize: '42px',
                marginBottom: '12px',
              }}
            >
              ✨
            </div>

            <h2
              className="text-2xl font-bold"
              style={{ color: '#FFFFFF' }}
            >
              {t('whoAreYou', lang)}
            </h2>

            <p
              className="mt-2 text-sm"
              style={{ color: '#B8BCE0' }}
            >
              {roleSub}
            </p>
          </div>

        {/* Worker Card */}
        <button
          type="button"
          disabled={submitting}
          onClick={() => selectRole('worker')}
          className="w-full transition-all duration-300 hover:-translate-y-1 hover:shadow-2xl"
          style={{
            ...cardStyle,
            border: '2px solid #A9B5FF',
            opacity: submitting ? 0.6 : 1,
          }}
        >
          <div className="flex items-center gap-4">
            <div
              style={{
                width: '62px',
                height: '62px',
                minWidth: '62px',
                borderRadius: '18px',
                background: 'linear-gradient(135deg, #FFB547, #FF8A35)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '30px',
              }}
            >
              👷
            </div>

            <div className="flex-1">
              <h3
                className="text-xl font-bold"
                style={{ color: 'var(--neel)' }}
              >
                {t('iLookForWork', lang)}
              </h3>

              <p
                className="text-sm mt-1"
                style={{ color: 'var(--dhuan)' }}
              >
                {t('workerRoleSub', lang)}
              </p>
            </div>

            <span style={{ fontSize: '24px', color: '#FFAA42' }}>
              →
            </span>
          </div>
        </button>

        {/* Employer Card */}
        <button
          type="button"
          disabled={submitting}
          onClick={() => selectRole('employer')}
          className="w-full transition-all duration-300 hover:-translate-y-1 hover:shadow-2xl"
          style={{
            ...cardStyle,
            border: '2px solid #8176C9',
            opacity: submitting ? 0.6 : 1,
          }}
        >
          <div className="flex items-center gap-4">
            <div
              style={{
                width: '62px',
                height: '62px',
                minWidth: '62px',
                borderRadius: '18px',
                background: 'linear-gradient(135deg, #B9B2FF, #8275E8)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '30px',
              }}
            >
              🏢
            </div>

            <div className="flex-1">
              <h3
                className="text-xl font-bold"
                style={{ color: 'var(--syahi)' }}
              >
                {t('iNeedWorkers', lang)}
              </h3>

              <p
                className="text-sm mt-1"
                style={{ color: 'var(--dhuan)' }}
              >
                {t('employerRoleSub', lang)}
              </p>
            </div>

            <span style={{ fontSize: '24px', color: '#A99AFF' }}>
              →
            </span>
          </div>
        </button>

        {error && (
          <p
            role="alert"
            className="text-sm font-medium p-4 rounded-xl"
            style={{
              color: 'var(--laal)',
              background: 'var(--kagaz)',
              border: '1px solid var(--laal)',
            }}
          >
            {error}
          </p>
        )}

        <p
          className="text-center text-xs mt-5"
          style={{ color: '#9298BD' }}
        >
          Kaam Kahin • Opportunities for everyone
        </p>

        </div>
      </div>
    </div>
  );
}
