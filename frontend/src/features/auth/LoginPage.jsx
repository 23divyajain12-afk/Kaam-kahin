import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Sheet from '../../components/Sheet';
import Toast from '../../components/Toast';

const WELCOME_BACK = {
  hi: 'वापसी पर स्वागत है! अपने मोबाइल नंबर से लॉग इन करें।',
  mr: 'पुन्हा स्वागत आहे! तुमच्या मोबाईल नंबरने लॉग इन करा.',
  en: 'Welcome back! Log in with your mobile number.',
};

export default function LoginPage() {
  const { lang, setUser } = useAuth();
  const navigate = useNavigate();

  const [mobile, setMobile] = useState(() => localStorage.getItem('kk_last_mobile') || '');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [forgotOpen, setForgotOpen] = useState(false);
  const [toast, setToast] = useState('');

  const handleMicNotice = () => {
    setToast(t('voiceNotSetUp', lang));
    setTimeout(() => setToast(''), 4000);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    const cleanedMobile = mobile.replace(/\D/g, '');
    if (!/^[6-9]\d{9}$/.test(cleanedMobile)) {
      setError(t('errMobileInvalid', lang));
      return;
    }
    if (password.length < 6) {
      setError(t('errPasswordShort', lang));
      return;
    }

    setSubmitting(true);
    try {
      const data = await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ mobile: cleanedMobile, password }),
      });
      localStorage.setItem('kk_last_mobile', cleanedMobile);
      setUser(data.user);
      if (data.user.is_worker) navigate('/worker/profile', { replace: true });
      else if (data.user.is_employer) navigate('/employer/profile', { replace: true });
      else navigate('/choose-role', { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const micStyle = {
    width: '46px',
    height: '46px',
    minWidth: '46px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: '15px',
    background: 'linear-gradient(135deg, #FFBD50, #FF8B32)',
    color: '#24163D',
    fontSize: '21px',
    boxShadow: '0 4px 12px rgba(255,160,50,0.25)',
  };

  return (
    <div className="kk-dark-backdrop font-mukta">
      <div className="kk-auth-shell">
        <TopBar title={t('login', lang)} backTo="/" />

        <form onSubmit={handleSubmit} className="px-5 py-6 flex-1 flex flex-col justify-center space-y-5">
          <div className="text-center mb-1">
            <div className="text-4xl mb-2" aria-hidden="true">👋</div>
            <p className="text-sm font-medium" style={{ color: '#AEB8FF' }}>
              {WELCOME_BACK[lang] || WELCOME_BACK.hi}
            </p>
          </div>

          <div>
            <label className="block font-bold mb-2 text-lg" style={{ color: '#FFFFFF' }}>
              {t('mobileNumber', lang)}
            </label>
            <div
              className="flex items-center gap-2 rounded-2xl px-3 py-1"
              style={{
                background: 'var(--kagaz)',
                border: '2px solid var(--rekha)',
                boxShadow: '0 4px 14px rgba(0,0,0,0.16)',
              }}
            >
              <span
                className="font-bold text-lg pr-3 border-r"
                style={{ color: 'var(--dhuan)', borderColor: 'var(--rekha)' }}
              >
                +91
              </span>
              <input
                type="tel"
                inputMode="numeric"
                maxLength={10}
                value={mobile}
                onChange={(e) => setMobile(e.target.value.replace(/\D/g, ''))}
                placeholder="9876543210"
                className="w-full py-3 bg-transparent outline-none text-lg font-medium min-w-0"
                style={{ color: 'var(--syahi)' }}
              />
              <button
                type="button"
                onClick={handleMicNotice}
                aria-label={t('speak', lang)}
                style={micStyle}
              >
                🎤
              </button>
            </div>
          </div>

          {/* Password — NO microphone on password field */}
          <div>
            <label className="block font-bold mb-2 text-lg" style={{ color: '#FFFFFF' }}>
              {t('password', lang)}
            </label>
            <div
              className="flex items-center rounded-2xl px-3 py-1"
              style={{
                background: 'var(--kagaz)',
                border: '2px solid var(--rekha)',
                boxShadow: '0 4px 14px rgba(0,0,0,0.16)',
              }}
            >
              <input
                type={showPw ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••"
                className="w-full py-3 bg-transparent outline-none text-lg font-medium min-w-0"
                style={{ color: 'var(--syahi)' }}
              />
              <button
                type="button"
                onClick={() => setShowPw(!showPw)}
                className="px-3 py-2 font-bold text-sm shrink-0 rounded-xl"
                style={{ color: 'var(--navy)', background: 'var(--lavender-soft)' }}
              >
                {showPw ? t('hide', lang) : t('show', lang)}
              </button>
            </div>
          </div>

          {error && (
            <p
              role="alert"
              className="text-sm font-semibold p-3.5 rounded-2xl"
              style={{
                color: '#FFD4D4',
                background: 'rgba(201, 59, 59, 0.25)',
                border: '1px solid rgba(255, 133, 133, 0.6)',
              }}
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full kk-btn-orange text-xl disabled:opacity-60"
            style={{ minHeight: 62 }}
          >
            {submitting ? '…' : `${t('login', lang)} →`}
          </button>

          <div className="flex flex-col items-center gap-3 pt-2">
            <button
              type="button"
              onClick={() => setForgotOpen(true)}
              className="text-base font-bold underline"
              style={{ color: '#AEB8FF' }}
            >
              {t('forgotPassword', lang)}
            </button>
            <Link to="/signup" className="text-base font-bold underline" style={{ color: '#FFBD50' }}>
              {t('noAccountYet', lang)}
            </Link>
          </div>
        </form>

        <Sheet open={forgotOpen} onClose={() => setForgotOpen(false)} title={t('forgotPassword', lang)}>
          <p className="text-lg mb-5" style={{ color: 'var(--syahi)', lineHeight: 1.6 }}>
            {t('forgotPasswordInfo', lang)}
          </p>
          <button
            type="button"
            onClick={() => setForgotOpen(false)}
            className="w-full kk-btn-navy text-lg"
            style={{ minHeight: 56 }}
          >
            {t('close', lang)}
          </button>
        </Sheet>

        <Toast message={toast} />
      </div>
    </div>
  );
}
