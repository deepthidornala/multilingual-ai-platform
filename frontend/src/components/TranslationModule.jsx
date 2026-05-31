import React, { useState, useCallback, useRef } from 'react';
import LanguageSelector from './LanguageSelector';
import { translateText, synthesizeSpeech } from '../utils/api';

const MAX_CHARS = 5000;

export default function TranslationModule() {
  const [srcLang, setSrcLang] = useState('en');
  const [tgtLang, setTgtLang] = useState('te');
  const [sourceText, setSourceText] = useState('');
  const [translatedText, setTranslatedText] = useState('');
  const [loading, setLoading] = useState(false);
  const [speakLoading, setSpeakLoading] = useState(false);
  const [error, setError] = useState(null);
  const [copied, setCopied] = useState(false);
  const [showSignView, setShowSignView] = useState(false);
  const audioRef = useRef(null);
  const audioBlobUrlRef = useRef(null);

  const handleSwapLanguages = useCallback(() => {
    setSrcLang(tgtLang);
    setTgtLang(srcLang);
    setSourceText(translatedText);
    setTranslatedText(sourceText);
  }, [srcLang, tgtLang, sourceText, translatedText]);

  const handleTranslate = useCallback(async () => {
    if (!sourceText.trim()) return;
    setLoading(true);
    setError(null);
    setTranslatedText('');
    try {
      const result = await translateText(sourceText, srcLang, tgtLang);
      setTranslatedText(result.translated_text || result.translation || '');
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Translation failed.');
    } finally {
      setLoading(false);
    }
  }, [sourceText, srcLang, tgtLang]);

  const handleSpeak = useCallback(async () => {
    if (!translatedText.trim()) return;
    setSpeakLoading(true);
    setError(null);
    try {
      // Clean up previous blob URL
      if (audioBlobUrlRef.current) {
        URL.revokeObjectURL(audioBlobUrlRef.current);
      }
      const audioBlob = await synthesizeSpeech(translatedText, tgtLang);
      const url = URL.createObjectURL(audioBlob);
      audioBlobUrlRef.current = url;
      if (audioRef.current) {
        audioRef.current.src = url;
        await audioRef.current.play();
      }
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Speech synthesis failed.');
    } finally {
      setSpeakLoading(false);
    }
  }, [translatedText, tgtLang]);

  const handleCopy = useCallback(async () => {
    if (!translatedText) return;
    try {
      await navigator.clipboard.writeText(translatedText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback copy
      const textarea = document.createElement('textarea');
      textarea.value = translatedText;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand('copy');
      document.body.removeChild(textarea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }, [translatedText]);

  return (
    <div className="fade-in">
      <div className="page-header">
        <h1>Translation</h1>
        <p>Translate text between supported Indian languages</p>
      </div>

      <div className="card card-full-width">
        <div className="card-header">
          <div className="card-title">
            <div className="card-title-icon translate">T</div>
            Text Translation
          </div>
          <span className="badge badge-primary">AI</span>
        </div>

        <div className="card-body">
          {/* Language selectors with swap */}
          <div className="flex items-center gap-md">
            <div style={{ flex: 1 }}>
              <LanguageSelector
                label="Source Language"
                selectedLanguage={srcLang}
                onLanguageChange={setSrcLang}
                excludeLanguage={tgtLang}
              />
            </div>

            <button
              className="language-swap-btn"
              onClick={handleSwapLanguages}
              type="button"
              title="Swap languages"
            >
              &#8646;
            </button>

            <div style={{ flex: 1 }}>
              <LanguageSelector
                label="Target Language"
                selectedLanguage={tgtLang}
                onLanguageChange={setTgtLang}
                excludeLanguage={srcLang}
              />
            </div>
          </div>

          {/* Source text */}
          <div>
            <label className="label">Source Text</label>
            <textarea
              className="textarea"
              placeholder="Enter text to translate..."
              value={sourceText}
              onChange={(e) => {
                if (e.target.value.length <= MAX_CHARS) {
                  setSourceText(e.target.value);
                }
              }}
              rows={5}
            />
            <div className="flex justify-between mt-sm">
              <span className="text-xs text-dim">
                {sourceText.length} / {MAX_CHARS} characters
              </span>
            </div>
          </div>

          {/* Translate button */}
          <button
            className="btn btn-primary btn-lg w-full"
            onClick={handleTranslate}
            disabled={loading || !sourceText.trim()}
          >
            {loading ? (
              <>
                <span className="spinner spinner-sm"></span>
                Translating...
              </>
            ) : (
              'Translate'
            )}
          </button>

          {/* Error */}
          {error && (
            <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>
              {error}
            </div>
          )}

          {/* Result */}
          <div>
            <label className="label">Translation Result</label>
            <textarea
              className="textarea"
              readOnly
              value={translatedText}
              placeholder="Translation will appear here..."
              rows={5}
              style={{ cursor: 'default' }}
            />
          </div>

          {/* Action buttons */}
          {translatedText && (
            <div className="flex gap-sm" style={{ flexWrap: 'wrap' }}>
              <button
                className="btn btn-secondary"
                onClick={handleSpeak}
                disabled={speakLoading}
              >
                {speakLoading ? (
                  <>
                    <span className="spinner spinner-sm"></span>
                    Generating...
                  </>
                ) : (
                  'Speak Translation'
                )}
              </button>

              <button
                className="btn btn-secondary"
                onClick={() => setShowSignView(!showSignView)}
              >
                {showSignView ? 'Hide Sign Language' : 'Show in Sign Language'}
              </button>

              <button className="btn btn-ghost" onClick={handleCopy}>
                {copied ? 'Copied!' : 'Copy to Clipboard'}
              </button>
            </div>
          )}

          {/* Hidden audio element for playback */}
          <audio ref={audioRef} style={{ display: 'none' }} />

          {/* Sign language view placeholder */}
          {showSignView && translatedText && (
            <div className="card card-compact" style={{ marginTop: '1rem' }}>
              <div className="card-header">
                <div className="card-title">
                  <div className="card-title-icon sign">H</div>
                  Sign Language Preview
                </div>
              </div>
              <div className="card-body">
                <p className="text-sm text-muted">
                  Open the Sign Language module for the full sign language experience.
                  The translated text has been prepared for sign conversion.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
