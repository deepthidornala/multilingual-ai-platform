import axios from 'axios';

const TRANSLATION_API = 'http://localhost:8010/api';
const TTS_API = 'http://localhost:8011/api';
const STT_API = 'http://localhost:8012/api';

// Map frontend short codes to backend full language names
const LANG_CODE_TO_NAME = {
  en: 'english',
  te: 'telugu',
  hi: 'hindi',
  kn: 'kannada',
  ta: 'tamil',
  mr: 'marathi',
};

function toLangName(code) {
  return LANG_CODE_TO_NAME[code] || code;
}

/**
 * Translate text from one language to another.
 */
export async function translateText(text, srcLang, tgtLang) {
  const response = await axios.post(`${TRANSLATION_API}/translate/`, {
    text,
    source_language: toLangName(srcLang),
    target_language: toLangName(tgtLang),
  });
  return response.data;
}

/**
 * Synthesize speech from text (Text-to-Speech).
 */
export async function synthesizeSpeech(text, language) {
  const response = await axios.post(
    `${TTS_API}/synthesize/`,
    { text, language: toLangName(language) },
    { responseType: 'blob' }
  );
  return response.data;
}

/**
 * Transcribe speech audio to text (Speech-to-Text).
 */
export async function transcribeSpeech(audioBlob, language) {
  const formData = new FormData();
  formData.append('audio', audioBlob, 'recording.webm');
  formData.append('language', toLangName(language));

  const response = await axios.post(`${STT_API}/transcribe/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

/**
 * Extract keywords from text in a given language.
 */
export async function extractKeywords(text, language) {
  const response = await axios.post(`${TRANSLATION_API}/sign/keywords/`, {
    text,
    source_language: toLangName(language),
  });
  return response.data;
}

/**
 * Get the list of supported languages.
 */
export async function getLanguages() {
  const response = await axios.get(`${TRANSLATION_API}/languages/`);
  return response.data;
}

/**
 * sign.mt API - generates sign language skeleton videos on-the-fly.
 * Returns a video blob URL for the given text.
 */
/**
 * sign.mt API - proxied through /signmt-api to avoid CORS.
 * Generates sign language skeleton videos on-the-fly.
 */
const SIGN_MT_PROXY = '/signmt-api';

export async function getSignLanguageVideo(text, spokenLang = 'en', signedLang = 'ase') {
  const url = `${SIGN_MT_PROXY}/spoken_text_to_signed_video?text=${encodeURIComponent(text)}&spoken=${spokenLang}&signed=${signedLang}`;
  const response = await axios.get(url, { responseType: 'blob', timeout: 60000 });
  return URL.createObjectURL(response.data);
}

export { TRANSLATION_API, TTS_API, STT_API };
