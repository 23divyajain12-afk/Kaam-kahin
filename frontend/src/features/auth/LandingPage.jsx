import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { t } from '../../lib/i18n';
import { fetchHealth } from '../../lib/health';
import { useAuth } from '../../app/AuthContext';
import LangSwitch from '../../components/LangSwitch';
import ServiceNotice from '../../components/ServiceNotice';

const HERO_BADGE = {
  hi: 'आवाज़ से काम खोजें',
  mr: 'आवाजातून काम शोधा',
  en: 'Voice-First Job Marketplace',
};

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
    <div className="kk-dark-backdrop font-mukta">
      <div className="kk-auth-shell justify-center px-5 py-10">
        {/* Brand Hero Card */}
        <div className="flex flex-col items-center text-center">
          <div
            className="w-20 h-20 rounded-3xl flex items-center justify-center text-4xl mb-5 shadow-2xl"
            style={{
              background: 'linear-gradient(135deg, #FFBD50 0%, #FF9F35 60%, #FF8B32 100%)',
              color: '#1A1333',
              boxShadow: '0 14px 32px rgba(255, 159, 53, 0.32)',
            }}
            aria-hidden="true"
          >
            🎙️
          </div>

          <span
            className="px-3.5 py-1 rounded-full text-xs font-extrabold tracking-wide mb-3 border"
            style={{
              background: 'rgba(174, 184, 255, 0.12)',
              borderColor: 'rgba(174, 184, 255, 0.32)',
              color: '#AEB8FF',
            }}
          >
            {HERO_BADGE[lang] || HERO_BADGE.hi}
          </span>

          <h1
            className="font-extrabold leading-tight mb-3 text-center"
            style={{ fontSize: 38, color: '#FFFFFF' }}
          >
            {t('appName', lang)}
          </h1>

          <p
            className="font-bold text-center mb-1"
            style={{ fontSize: 22, lineHeight: 1.35, color: '#FFBD50' }}
          >
            {t('tagline', lang)}
          </p>

          {lang !== 'en' && t('taglineEn', lang) && (
            <p
              className="text-center mb-1 font-medium"
              style={{ fontSize: 16, lineHeight: 1.5, color: '#D3D8FF' }}
            >
              {t('taglineEn', lang)}
            </p>
          )}

          <p
            className="text-center font-medium"
            style={{ fontSize: 16, lineHeight: 1.5, color: '#AEB8FF' }}
          >
            {t('taglineEmployer', lang)}
          </p>
        </div>

        {/* Language Picker Panel */}
        <div
          className="mt-7 p-4 rounded-3xl border"
          style={{
            background: 'rgba(255, 255, 255, 0.06)',
            borderColor: 'rgba(174, 184, 255, 0.18)',
          }}
        >
          <p
            className="text-center mb-3 font-bold text-base"
            style={{ color: '#FFFFFF' }}
          >
            {t('chooseLang', lang)}
          </p>
          <LangSwitch current={lang} onChange={setLang} variant="dark" />
        </div>

        {/* Primary Actions */}
        <div className="w-full mt-7 space-y-3">
          <button
            type="button"
            onClick={() => navigate('/signup')}
            className="w-full kk-btn-orange text-xl flex items-center justify-center gap-2"
            style={{ minHeight: 62 }}
          >
            <span>{t('createAccount', lang)}</span>
            <span aria-hidden="true">→</span>
          </button>

          <button
            type="button"
            onClick={() => navigate('/login')}
            className="w-full rounded-2xl font-mukta font-bold text-xl transition-all duration-200 hover:bg-white/15 active:scale-98"
            style={{
              minHeight: 60,
              background: 'rgba(255, 255, 255, 0.08)',
              color: '#FFFFFF',
              border: '1.5px solid rgba(174, 184, 255, 0.35)',
            }}
          >
            {t('login', lang)}
          </button>
        </div>

        <div className="w-full mt-6">
          <ServiceNotice health={health} lang={lang} variant="dark" />
        </div>
      </div>
    </div>
  );
}
