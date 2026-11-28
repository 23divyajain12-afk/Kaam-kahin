import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../app/AuthContext';
import { t } from '../../lib/i18n';
import TopBar from '../../components/TopBar';
import Toast from '../../components/Toast';

export default function SignupPage() {
  const { lang } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [mobile, setMobile] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [consent, setConsent] = useState(false);
  const [errors, setErrors] = useState({});
  const [toast, setToast] = useState('');

  const handleMicNotice = () => {
    setToast(t('voiceNotSetUp', lang));
    setTimeout(() => setToast(''), 4000);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const nextErr = {};
    if (!fullName.trim()) nextErr.fullName = t('errNameRequired', lang);
    const cleanedMobile = mobile.replace(/\D/g, '');
    if (!/^[6-9]\d{9}$/.test(cleanedMobile)) {
      nextErr.mobile = t('errMobileInvalid', lang);
    }
    if (password.length < 6) {
      nextErr.password = t('errPasswordShort', lang);
    }
    if (!consent) {
      nextErr.consent = t('errConsentRequired', lang);
    }
    setErrors(nextErr);
    if (Object.keys(nextErr).length > 0) return;

    localStorage.setItem('kk_last_mobile', cleanedMobile);
    navigate('/choose-role', {
      state: {
        fullName: fullName.trim(),
        mobile: cleanedMobile,
        password,
        consent,
        language: lang,
      },
    });
  };

  return (
    <div className="min-h-screen flex flex-col font-mukta" style={{ background: 'var(--chuna)', maxWidth: 440, margin: '0 auto' }}>
      <TopBar title={t('createAccount', lang)} backTo="/" />

      <form onSubmit={handleSubmit} className="p-5 space-y-5 flex-1">
        {/* Name */}
        <div>
          <label className="block font-bold mb-2 text-lg" style={{ color: 'var(--syahi)' }}>
            {t('yourName', lang)}
          </label>
          <div className="flex items-center rounded-[12px] border-2 px-3" style={{ background: 'var(--kagaz)', borderColor: errors.fullName ? 'var(--laal)' : 'var(--rekha)' }}>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder={t('namePlaceholder', lang)}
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
          {errors.fullName && <p className="mt-1 text-base font-medium" style={{ color: 'var(--laal)' }}>{errors.fullName}</p>}
        </div>

        {/* Mobile */}
        <div>
          <label className="block font-bold mb-2 text-lg" style={{ color: 'var(--syahi)' }}>
            {t('mobileNumber', lang)}
          </label>
          <div className="flex items-center rounded-[12px] border-2 px-3 gap-2" style={{ background: 'var(--kagaz)', borderColor: errors.mobile ? 'var(--laal)' : 'var(--rekha)' }}>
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
          {errors.mobile && <p className="mt-1 text-base font-medium" style={{ color: 'var(--laal)' }}>{errors.mobile}</p>}
        </div>

        {/* Password — NO microphone on password field */}
        <div>
          <label className="block font-bold mb-2 text-lg" style={{ color: 'var(--syahi)' }}>
            {t('password', lang)}
          </label>
          <div className="flex items-center rounded-[12px] border-2 px-3" style={{ background: 'var(--kagaz)', borderColor: errors.password ? 'var(--laal)' : 'var(--rekha)' }}>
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
          <p className="mt-1 text-base" style={{ color: 'var(--dhuan)' }}>{t('passwordHint', lang)}</p>
          {errors.password && <p className="mt-1 text-base font-medium" style={{ color: 'var(--laal)' }}>{errors.password}</p>}
        </div>

        {/* Consent */}
        <div>
          <label className="flex items-center gap-3 cursor-pointer py-2">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="w-6 h-6 accent-[#232F73]"
            />
            <span className="text-lg font-medium" style={{ color: 'var(--syahi)' }}>
              {t('acceptTerms', lang)}
            </span>
          </label>
          {errors.consent && <p className="text-base font-medium" style={{ color: 'var(--laal)' }}>{errors.consent}</p>}
        </div>

        <button
          type="submit"
          className="w-full rounded-[14px] font-bold text-xl"
          style={{ minHeight: 64, background: 'var(--neel)', color: 'var(--kagaz)' }}
        >
          {t('continue', lang)}
        </button>

        <p className="text-center text-base pt-2" style={{ color: 'var(--dhuan)' }}>
          <Link to="/login" className="font-bold underline" style={{ color: 'var(--neel)' }}>
            {t('alreadyHaveAccount', lang)}
          </Link>
        </p>
      </form>

      <Toast message={toast} />
    </div>
  );
}
