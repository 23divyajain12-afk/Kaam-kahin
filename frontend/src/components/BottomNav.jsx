import React from 'react';
import { useNavigate } from 'react-router-dom';
import { t } from '../lib/i18n';

export default function BottomNav({ role = 'worker', lang = 'hi', active = 'work' }) {
  const navigate = useNavigate();
  const workLabel = role === 'employer' ? t('employerWork', lang) : t('findWork', lang);
  const workPath = role === 'employer' ? '/employer/home' : '/worker/home';

  return (
    <nav
      className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-[440px] h-20 flex items-center justify-around border-t z-40"
      style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}
      aria-label="Main navigation"
    >
      <button type="button" onClick={() => navigate(workPath)} className="min-w-24 h-16" style={{ color: active === 'work' ? 'var(--neel)' : 'var(--dhuan)' }}>
        <strong className="block">काम</strong>
        <span>{workLabel}</span>
      </button>
      <button type="button" onClick={() => navigate('/my-work')} className="w-16 h-16 rounded-full text-2xl" style={{ background: 'var(--haldi)', color: 'var(--syahi)' }} aria-label={t('myWork', lang)}>
        बोल
      </button>
      <button type="button" onClick={() => navigate(role === 'employer' ? '/employer/profile' : '/worker/profile')} className="min-w-24 h-16" style={{ color: active === 'profile' ? 'var(--neel)' : 'var(--dhuan)' }}>
        <strong className="block">मैं</strong>
        <span>{t('myProfile', lang)}</span>
      </button>
    </nav>
  );
}
