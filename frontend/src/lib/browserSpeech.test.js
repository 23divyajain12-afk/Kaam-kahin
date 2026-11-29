import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  getSpeechLanguage,
  getSpeechRecognitionConstructor,
  speakInBrowser,
} from './browserSpeech';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('browser speech support', () => {
  it('uses the supported locale tags and falls back to Hindi for unknown languages', () => {
    expect(getSpeechLanguage('hi')).toBe('hi-IN');
    expect(getSpeechLanguage('mr')).toBe('mr-IN');
    expect(getSpeechLanguage('en')).toBe('en-IN');
    expect(getSpeechLanguage('fr')).toBe('hi-IN');
  });

  it('detects the WebKit speech-recognition constructor', () => {
    const constructor = function Recognition() {};
    vi.stubGlobal('window', { webkitSpeechRecognition: constructor });

    expect(getSpeechRecognitionConstructor()).toBe(constructor);
  });

  it('uses a Hindi voice when Marathi synthesis is unavailable', () => {
    class FakeUtterance {
      constructor(text) {
        this.text = text;
      }
    }
    const hindiVoice = { lang: 'hi-IN' };
    const synthesis = {
      getVoices: () => [hindiVoice],
      cancel: vi.fn(),
      speak: vi.fn(),
    };
    const onStart = vi.fn();
    vi.stubGlobal('window', {
      speechSynthesis: synthesis,
      SpeechSynthesisUtterance: FakeUtterance,
    });

    expect(speakInBrowser('नमस्कार', 'mr', { onStart })).toBe(true);
    const utterance = synthesis.speak.mock.calls[0][0];
    expect(utterance.text).toBe('नमस्कार');
    expect(utterance.voice).toBe(hindiVoice);
    expect(utterance.lang).toBe('hi-IN');
    expect(utterance.onstart).toBe(onStart);
    expect(synthesis.cancel).toHaveBeenCalledOnce();
  });

  it('keeps reply text usable when no matching speech voice is available', () => {
    const synthesis = {
      getVoices: () => [],
      cancel: vi.fn(),
      speak: vi.fn(),
    };
    vi.stubGlobal('window', {
      speechSynthesis: synthesis,
      SpeechSynthesisUtterance: class {},
    });

    expect(speakInBrowser('Hello', 'en')).toBe(false);
    expect(synthesis.speak).not.toHaveBeenCalled();
  });
});
