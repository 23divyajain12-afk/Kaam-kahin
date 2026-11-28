/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        chuna: 'var(--chuna)',
        kagaz: 'var(--kagaz)',
        neel: 'var(--neel)',
        syahi: 'var(--syahi)',
        dhuan: 'var(--dhuan)',
        rekha: 'var(--rekha)',
        haldi: 'var(--haldi)',
        hara: 'var(--hara)',
        laal: 'var(--laal)',
      },
      fontFamily: {
        mukta: ['Mukta', 'Noto Sans Devanagari', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
