import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { t } from '../../lib/i18n';
import { fetchHealth } from '../../lib/health';
import { useAuth } from '../../app/AuthContext';
import LangSwitch from '../../components/LangSwitch';
import ServiceNotice from '../../components/ServiceNotice';

export default function LandingPage() {
  const { user, lang, setLang } = useAuth();
  const [health, setHealth] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    fetchHealth().then(setHealth);
  }, []);

  useEffect(() => {
    if (user) {
      if (user.is_worker) navigate('/worker/profile', { replace: true });
      else if (user.is_employer) navigate('/employer/profile', { replace: true });
    }
  }, [user, navigate]);

  return (
    <div
      className="min-h-screen flex flex-col items-center justify-center px-5 font-mukta"
      style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}
    >
      <h1
        className="font-extrabold leading-tight mb-4 text-center"
        style={{ fontSize: 32, color: 'var(--syahi)' }}
      >
        {t('appName', lang)}
      </h1>

      <p
        className="font-bold text-center mb-1"
        style={{ fontSize: 22, lineHeight: 1.4, color: 'var(--syahi)' }}
      >
        {t('tagline', lang)}
      </p>
      {lang !== 'en' && t('taglineEn', lang) && (
        <p
          className="text-center mb-1 font-medium"
          style={{ fontSize: 18, lineHeight: 1.65, color: 'var(--dhuan)' }}
        >
          {t('taglineEn', lang)}
        </p>
      )}
      <p
        className="text-center mb-8 font-medium"
        style={{ fontSize: 18, lineHeight: 1.65, color: 'var(--dhuan)' }}
      >
        {t('taglineEmployer', lang)}
      </p>

      <div
        className="w-full h-1 rounded-full mb-8 brush-stroke"
        style={{ background: 'var(--neel)', opacity: 0.2 }}
      />

      <p
        className="text-center mb-3 font-bold"
        style={{ fontSize: 18, color: 'var(--syahi)' }}
      >
        {t('chooseLang', lang)}
      </p>
      <LangSwitch current={lang} onChange={setLang} />

      <div className="w-full mt-8 space-y-3">
        <button
          onClick={() => navigate('/signup')}
          className="w-full rounded-[14px] font-mukta font-bold text-xl transition-colors"
          style={{
            minHeight: 64,
            background: 'var(--neel)',
            color: 'var(--kagaz)',
          }}
        >
          {t('createAccount', lang)}
        </button>
        <button
          onClick={() => navigate('/login')}
          className="w-full rounded-[14px] font-mukta font-bold text-xl transition-colors"
          style={{
            minHeight: 64,
            background: 'var(--kagaz)',
            color: 'var(--neel)',
            border: '2px solid var(--rekha)',
          }}
        >
          {t('login', lang)}
        </button>
      </div>

      <div className="w-full mt-6">
        <ServiceNotice health={health} lang={lang} />
      </div>
    </div>
  );
}
