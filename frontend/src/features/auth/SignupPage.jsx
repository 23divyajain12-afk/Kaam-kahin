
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

    if (!fullName.trim()) {
      nextErr.fullName = t('errNameRequired', lang);
    }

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

  const inputBox = (hasError) => ({
    background: 'var(--kagaz)',
    border: `2px solid ${hasError ? 'var(--laal)' : 'var(--rekha)'}`,
    borderRadius: '16px',
    padding: '5px 12px',
    boxShadow: '0 4px 12px rgba(0,0,0,0.12)',
    transition: 'border-color 0.2s ease',
  });

  const inputStyle = {
    color: 'var(--syahi)',
    minWidth: 0,
  };

  const labelStyle = {
    color: '#FFFFFF',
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

  const welcomeText = {
    hi: 'काम कहीं में आपका स्वागत है!',
    mr: 'Kaam Kahin मध्ये आपले स्वागत आहे!',
    en: 'Welcome to Kaam Kahin!',
  }[lang] || 'Kaam Kahin मध्ये आपले स्वागत आहे!';

  return (
    <div className="kk-dark-backdrop font-mukta">
      <div className="kk-auth-shell">
        <TopBar title={t('createAccount', lang)} backTo="/" />

        <form
          onSubmit={handleSubmit}
          className="px-5 py-4 flex-1 space-y-4"
        >
          {/* Intro */}
          <div className="text-center mb-3">
            <p
              className="text-sm font-medium"
              style={{ color: '#AEB8FF' }}
            >
              {welcomeText}
            </p>
          </div>

        {/* Name */}
        <div>
          <label
            className="block font-bold mb-2 text-lg"
            style={labelStyle}
          >
            {t('yourName', lang)}
          </label>

          <div
            className="flex items-center gap-2"
            style={inputBox(errors.fullName)}
          >
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder={t('namePlaceholder', lang)}
              className="w-full py-3 bg-transparent outline-none text-lg font-medium"
              style={inputStyle}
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

          {errors.fullName && (
            <p
              className="mt-2 text-sm font-medium"
              style={{ color: '#FF8585' }}
            >
              {errors.fullName}
            </p>
          )}
        </div>

        {/* Mobile */}
        <div>
          <label
            className="block font-bold mb-2 text-lg"
            style={labelStyle}
          >
            {t('mobileNumber', lang)}
          </label>

          <div
            className="flex items-center gap-2"
            style={inputBox(errors.mobile)}
          >
            <span
              className="font-bold text-lg pr-3 border-r"
              style={{
                color: 'var(--dhuan)',
                borderColor: 'var(--rekha)',
              }}
            >
              +91
            </span>

            <input
              type="tel"
              inputMode="numeric"
              maxLength={10}
              value={mobile}
              onChange={(e) =>
                setMobile(e.target.value.replace(/\D/g, ''))
              }
              placeholder="9876543210"
              className="w-full py-3 bg-transparent outline-none text-lg font-medium"
              style={inputStyle}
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

          {errors.mobile && (
            <p
              className="mt-2 text-sm font-medium"
              style={{ color: '#FF8585' }}
            >
              {errors.mobile}
            </p>
          )}
        </div>

        {/* Password */}
        <div>
          <label
            className="block font-bold mb-2 text-lg"
            style={labelStyle}
          >
            {t('password', lang)}
          </label>

          <div
            className="flex items-center"
            style={inputBox(errors.password)}
          >
            <input
              type={showPw ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••"
              className="w-full py-3 bg-transparent outline-none text-lg font-medium"
              style={inputStyle}
            />

            <button
              type="button"
              onClick={() => setShowPw(!showPw)}
              className="px-3 py-2 font-bold text-sm shrink-0"
              style={{ color: 'var(--neel)' }}
            >
              {showPw ? t('hide', lang) : t('show', lang)}
            </button>
          </div>

          <p
            className="mt-2 text-sm"
            style={{ color: '#B8BCE0' }}
          >
            {t('passwordHint', lang)}
          </p>

          {errors.password && (
            <p
              className="mt-2 text-sm font-medium"
              style={{ color: '#FF8585' }}
            >
              {errors.password}
            </p>
          )}
        </div>

        {/* Consent */}
        <div
          className="rounded-2xl p-3"
          style={{
            background: 'rgba(255,255,255,0.07)',
            border: '1px solid rgba(255,255,255,0.12)',
          }}
        >
          <label className="flex items-center gap-3 cursor-pointer py-2">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="w-6 h-6 accent-[#FFAA42]"
            />

            <span
              className="text-base font-medium"
              style={{ color: '#FFFFFF' }}
            >
              {t('acceptTerms', lang)}
            </span>
          </label>

          {errors.consent && (
            <p
              className="text-sm font-medium"
              style={{ color: '#FF8585' }}
            >
              {errors.consent}
            </p>
          )}
        </div>

        {/* Continue */}
        <button
          type="submit"
          className="w-full rounded-2xl font-bold text-xl transition-all duration-200 hover:-translate-y-1 hover:shadow-xl active:scale-95"
          style={{
            minHeight: '62px',
            background: 'linear-gradient(135deg, #FFBD50, #FF8B32)',
            color: '#24163D',
            boxShadow: '0 8px 20px rgba(255,145,50,0.22)',
          }}
        >
          {t('continue', lang)} →
        </button>

        {/* Login */}
        <p
          className="text-center text-base pt-2"
          style={{ color: '#C5C5E0' }}
        >
          <Link
            to="/login"
            className="font-bold underline"
            style={{ color: '#B9B2FF' }}
          >
            {t('alreadyHaveAccount', lang)}
          </Link>
        </p>
      </form>

        <Toast message={toast} />
      </div>
    </div>
  );
}
