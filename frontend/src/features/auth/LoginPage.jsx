import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { apiFetch } from '../../lib/api';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Sheet from '../../components/Sheet';
import Toast from '../../components/Toast';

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

  return (
    <div className="min-h-screen flex flex-col font-mukta" style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}>
      <TopBar title={t('login', lang)} backTo="/" />

      <form onSubmit={handleSubmit} className="p-5 space-y-5 flex-1">
        <div>
          <label className="block font-bold mb-2 text-lg" style={{ color: 'var(--syahi)' }}>
            {t('mobileNumber', lang)}
          </label>
          <div className="flex items-center rounded-[12px] border-2 px-3 gap-2" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
            <span className="font-bold text-lg pr-2 border-r" style={{ color: 'var(--dhuan)', borderColor: 'var(--rekha)' }}>
              +91
            </span>
            <input
              type="tel"
              inputMode="numeric"
              maxLength={10}
              value={mobile}
              onChange={(e) => setMobile(e.target.value.replace(/\D/g, ''))}
              placeholder="9876543210"
              className="w-full py-3 bg-transparent outline-none text-lg font-medium"
              style={{ color: 'var(--syahi)' }}
            />
            <button
              type="button"
              onClick={handleMicNotice}
              aria-label={t('speak', lang)}
              className="w-11 h-11 flex items-center justify-center rounded-full shrink-0 text-xl"
              style={{ background: 'var(--haldi)', color: 'var(--syahi)' }}
            >
              🎤
            </button>
          </div>
        </div>

        {/* Password — NO microphone on password field */}
        <div>
          <label className="block font-bold mb-2 text-lg" style={{ color: 'var(--syahi)' }}>
            {t('password', lang)}
          </label>
          <div className="flex items-center rounded-[12px] border-2 px-3" style={{ background: 'var(--kagaz)', borderColor: 'var(--rekha)' }}>
            <input
              type={showPw ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••"
              className="w-full py-3 bg-transparent outline-none text-lg font-medium"
              style={{ color: 'var(--syahi)' }}
            />
            <button
              type="button"
              onClick={() => setShowPw(!showPw)}
              className="px-3 py-2 font-bold text-base shrink-0"
              style={{ color: 'var(--neel)' }}
            >
              {showPw ? t('hide', lang) : t('show', lang)}
            </button>
          </div>
        </div>

        {error && (
          <p className="text-base font-medium p-3 rounded-[12px]" style={{ color: 'var(--laal)', background: 'var(--kagaz)', border: '1px solid var(--laal)' }}>
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-[14px] font-bold text-xl"
          style={{ minHeight: 64, background: 'var(--neel)', color: 'var(--kagaz)', opacity: submitting ? 0.7 : 1 }}
        >
          {t('login', lang)}
        </button>

        <div className="flex flex-col items-center gap-3 pt-2">
          <button
            type="button"
            onClick={() => setForgotOpen(true)}
            className="text-base font-bold underline"
            style={{ color: 'var(--dhuan)' }}
          >
            {t('forgotPassword', lang)}
          </button>
          <Link to="/signup" className="text-base font-bold underline" style={{ color: 'var(--neel)' }}>
            {t('noAccountYet', lang)}
          </Link>
        </div>
      </form>

      <Sheet open={forgotOpen} onClose={() => setForgotOpen(false)} title={t('forgotPassword', lang)}>
        <p className="text-lg mb-5" style={{ color: 'var(--syahi)', lineHeight: 1.6 }}>
          {t('forgotPasswordInfo', lang)}
        </p>
        <button
          onClick={() => setForgotOpen(false)}
          className="w-full rounded-[14px] font-bold text-lg"
          style={{ minHeight: 56, background: 'var(--neel)', color: 'var(--kagaz)' }}
        >
          {t('close', lang)}
        </button>
      </Sheet>

      <Toast message={toast} />
    </div>
  );
}
