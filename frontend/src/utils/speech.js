/**
 * Browser Web Speech API helper for multi-language pronunciation.
 * Safely no-ops if speechSynthesis is unavailable.
 */
export function speakText(text, lang = 'en-US') {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) {
    return false;
  }
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = 0.9;

    const voices = window.speechSynthesis.getVoices?.() || [];
    const baseLang = lang.split('-')[0].toLowerCase();
    const exactMatch = voices.find((v) => v.lang.toLowerCase() === lang.toLowerCase());
    const prefixMatch = voices.find((v) => v.lang.toLowerCase().startsWith(baseLang));
    if (exactMatch) {
      utterance.voice = exactMatch;
    } else if (prefixMatch) {
      utterance.voice = prefixMatch;
    }

    window.speechSynthesis.speak(utterance);
    return true;
  } catch {
    return false;
  }
}
