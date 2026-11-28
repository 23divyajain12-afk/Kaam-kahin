import hi from '../locales/hi.json';
import mr from '../locales/mr.json';
import en from '../locales/en.json';

const bundles = { hi, mr, en };

export function t(key, lang = 'hi') {
  return bundles[lang]?.[key] ?? bundles.hi[key] ?? key;
}

export const LANGUAGES = [
  { code: 'hi', label: 'हिन्दी' },
  { code: 'mr', label: 'मराठी' },
  { code: 'en', label: 'English' },
];
