const SPEECH_LANGUAGES = {
  hi: 'hi-IN',
  mr: 'mr-IN',
  en: 'en-IN',
};

export function getSpeechRecognitionConstructor() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function getSpeechLanguage(language) {
  return SPEECH_LANGUAGES[language] || SPEECH_LANGUAGES.hi;
}

export function speakInBrowser(text, language, handlers = {}) {
  if (
    typeof window === 'undefined'
    || !window.speechSynthesis
    || !window.SpeechSynthesisUtterance
  ) {
    return false;
  }

  const synthesis = window.speechSynthesis;
  const requestedLanguage = getSpeechLanguage(language);
  const voices = synthesis.getVoices();
  const findVoice = (tag) => voices.find(
    (voice) => voice.lang.toLowerCase() === tag.toLowerCase(),
  ) || voices.find(
    (voice) => voice.lang.toLowerCase().startsWith(`${tag.slice(0, 2).toLowerCase()}-`),
  );
  const voice = findVoice(requestedLanguage)
    || (language === 'mr' ? findVoice(SPEECH_LANGUAGES.hi) : null);
  if (!voice) return false;

  const utterance = new window.SpeechSynthesisUtterance(text);
  utterance.lang = voice.lang;
  utterance.voice = voice;
  utterance.onstart = handlers.onStart;
  utterance.onend = handlers.onEnd;
  utterance.onerror = handlers.onEnd;
  synthesis.cancel();
  synthesis.speak(utterance);
  return true;
}
