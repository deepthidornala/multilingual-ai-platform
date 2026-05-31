import React, { useState, useEffect, useRef, useCallback } from 'react';
import LanguageSelector from './LanguageSelector';
import { synthesizeSpeech, transcribeSpeech, translateText } from '../utils/api';

const TABS = [
  { key: 'tts', label: 'Text to Speech' },
  { key: 'stt', label: 'Speech to Text' },
  { key: 'sts', label: 'Speech to Speech' },
];

export default function SpeechModule() {
  const [activeTab, setActiveTab] = useState('tts');

  return (
    <div className="fade-in">
      <div className="page-header">
        <h1>Speech Processing</h1>
        <p>Convert between text and speech across languages</p>
      </div>

      <div className="tab-nav">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            className={`tab-btn${activeTab === tab.key ? ' active' : ''}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'tts' && <TextToSpeechTab />}
      {activeTab === 'stt' && <SpeechToTextTab />}
      {activeTab === 'sts' && <SpeechToSpeechTab />}
    </div>
  );
}

/* =============================================
   Text-to-Speech Tab
   ============================================= */
function TextToSpeechTab() {
  const [language, setLanguage] = useState('en');
  const [text, setText] = useState('');
  const [speed, setSpeed] = useState(1.0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [audioUrl, setAudioUrl] = useState(null);
  const audioUrlRef = useRef(null);

  // Cleanup blob URL on unmount
  useEffect(() => {
    return () => {
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
    };
  }, []);

  const handleGenerate = useCallback(async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
      const audioBlob = await synthesizeSpeech(text, language);
      const url = URL.createObjectURL(audioBlob);
      audioUrlRef.current = url;
      setAudioUrl(url);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Speech generation failed.');
    } finally {
      setLoading(false);
    }
  }, [text, language]);

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon speech">S</div>
          Text to Speech
        </div>
      </div>
      <div className="card-body">
        <LanguageSelector
          label="Language"
          selectedLanguage={language}
          onLanguageChange={setLanguage}
        />

        <div>
          <label className="label">Text Input</label>
          <textarea
            className="textarea"
            placeholder="Enter text to convert to speech..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={4}
          />
        </div>

        <div>
          <label className="label">Speed: {speed.toFixed(1)}x</label>
          <input
            type="range"
            min="0.5"
            max="2.0"
            step="0.1"
            value={speed}
            onChange={(e) => setSpeed(parseFloat(e.target.value))}
            className="w-full"
            style={{ accentColor: 'var(--primary)' }}
          />
          <div className="flex justify-between text-xs text-dim">
            <span>0.5x</span>
            <span>1.0x</span>
            <span>2.0x</span>
          </div>
        </div>

        <button
          className="btn btn-primary btn-lg w-full"
          onClick={handleGenerate}
          disabled={loading || !text.trim()}
        >
          {loading ? (
            <>
              <span className="spinner spinner-sm"></span>
              Generating Speech...
            </>
          ) : (
            'Generate Speech'
          )}
        </button>

        {error && (
          <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>
            {error}
          </div>
        )}

        {audioUrl && (
          <div className="audio-player">
            <audio controls src={audioUrl} style={{ width: '100%' }} />
          </div>
        )}
      </div>
    </div>
  );
}

/* =============================================
   Speech-to-Text Tab
   ============================================= */
function SpeechToTextTab() {
  const [language, setLanguage] = useState('en');
  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [transcribedText, setTranscribedText] = useState('');
  const [loading, setLoading] = useState(false);
  const [translateLoading, setTranslateLoading] = useState(false);
  const [translationResult, setTranslationResult] = useState('');
  const [translateLang, setTranslateLang] = useState('te');
  const [error, setError] = useState(null);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    };
  }, []);

  const startRecording = useCallback(async () => {
    setError(null);
    setTranscribedText('');
    setTranslationResult('');
    chunksRef.current = [];

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(chunksRef.current, { type: 'audio/webm' });

        // Stop all tracks
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        // Transcribe
        setLoading(true);
        try {
          const result = await transcribeSpeech(audioBlob, language);
          setTranscribedText(result.transcribed_text || result.text || '');
        } catch (err) {
          setError(err.response?.data?.detail || err.message || 'Transcription failed.');
        } finally {
          setLoading(false);
        }
      };

      mediaRecorder.start();
      setRecording(true);
      setRecordingTime(0);

      timerRef.current = setInterval(() => {
        setRecordingTime((prev) => prev + 1);
      }, 1000);
    } catch (err) {
      setError('Microphone access denied. Please allow microphone permissions.');
    }
  }, [language]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setRecording(false);
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const handleTranslate = useCallback(async () => {
    if (!transcribedText.trim()) return;
    setTranslateLoading(true);
    setError(null);
    try {
      const result = await translateText(transcribedText, language, translateLang);
      setTranslationResult(result.translated_text || result.translation || '');
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Translation failed.');
    } finally {
      setTranslateLoading(false);
    }
  }, [transcribedText, language, translateLang]);

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon speech">S</div>
          Speech to Text
        </div>
      </div>
      <div className="card-body">
        <LanguageSelector
          label="Recognition Language"
          selectedLanguage={language}
          onLanguageChange={setLanguage}
        />

        {/* Recording controls */}
        <div className="flex flex-col items-center gap-md" style={{ padding: '1.5rem 0' }}>
          <button
            className={`btn btn-record${recording ? ' recording' : ''}`}
            onClick={recording ? stopRecording : startRecording}
            disabled={loading}
            type="button"
          >
            {recording ? '&#9632;' : '&#9679;'}
          </button>
          <span className="text-sm text-muted">
            {recording
              ? `Recording... ${formatTime(recordingTime)}`
              : loading
              ? 'Transcribing...'
              : 'Click to start recording'}
          </span>
          {recording && (
            <div className="audio-waveform" style={{ width: '200px' }}>
              <div className="audio-waveform-bar" style={{ height: '12px' }}></div>
              <div className="audio-waveform-bar" style={{ height: '24px' }}></div>
              <div className="audio-waveform-bar" style={{ height: '16px' }}></div>
              <div className="audio-waveform-bar" style={{ height: '28px' }}></div>
              <div className="audio-waveform-bar" style={{ height: '20px' }}></div>
            </div>
          )}
        </div>

        {loading && (
          <div className="spinner-container">
            <div className="loading-text">
              <span className="spinner spinner-sm"></span>
              <span>Transcribing audio<span className="loading-dots"></span></span>
            </div>
          </div>
        )}

        {error && (
          <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>
            {error}
          </div>
        )}

        {/* Transcribed text */}
        {transcribedText && (
          <>
            <div>
              <label className="label">Transcribed Text</label>
              <div className="result-area">{transcribedText}</div>
            </div>

            <div className="divider"></div>

            <LanguageSelector
              label="Translate To"
              selectedLanguage={translateLang}
              onLanguageChange={setTranslateLang}
              excludeLanguage={language}
              display="dropdown"
            />

            <button
              className="btn btn-primary w-full"
              onClick={handleTranslate}
              disabled={translateLoading}
            >
              {translateLoading ? (
                <>
                  <span className="spinner spinner-sm"></span>
                  Translating...
                </>
              ) : (
                'Translate Transcription'
              )}
            </button>

            {translationResult && (
              <div>
                <label className="label">Translation</label>
                <div className="result-area">{translationResult}</div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

/* =============================================
   Speech-to-Speech Tab
   ============================================= */
function SpeechToSpeechTab() {
  const [srcLang, setSrcLang] = useState('en');
  const [tgtLang, setTgtLang] = useState('te');
  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [pipelineStep, setPipelineStep] = useState(null); // null | 'recording' | 'transcribing' | 'translating' | 'synthesizing' | 'done'
  const [transcribedText, setTranscribedText] = useState('');
  const [translatedText, setTranslatedText] = useState('');
  const [audioUrl, setAudioUrl] = useState(null);
  const [error, setError] = useState(null);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);
  const audioUrlRef = useRef(null);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
    };
  }, []);

  const startRecording = useCallback(async () => {
    setError(null);
    setTranscribedText('');
    setTranslatedText('');
    setAudioUrl(null);
    setPipelineStep('recording');
    chunksRef.current = [];

    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(chunksRef.current, { type: 'audio/webm' });
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        try {
          // Step 1: Transcribe
          setPipelineStep('transcribing');
          const sttResult = await transcribeSpeech(audioBlob, srcLang);
          const text = sttResult.transcribed_text || sttResult.text || '';
          setTranscribedText(text);

          if (!text.trim()) {
            setError('No speech detected. Please try again.');
            setPipelineStep(null);
            return;
          }

          // Step 2: Translate
          setPipelineStep('translating');
          const translateResult = await translateText(text, srcLang, tgtLang);
          const translated = translateResult.translated_text || translateResult.translation || '';
          setTranslatedText(translated);

          // Step 3: Synthesize
          setPipelineStep('synthesizing');
          const ttsBlob = await synthesizeSpeech(translated, tgtLang);
          const url = URL.createObjectURL(ttsBlob);
          audioUrlRef.current = url;
          setAudioUrl(url);
          setPipelineStep('done');
        } catch (err) {
          setError(err.response?.data?.detail || err.message || 'Pipeline failed.');
          setPipelineStep(null);
        }
      };

      mediaRecorder.start();
      setRecording(true);
      setRecordingTime(0);

      timerRef.current = setInterval(() => {
        setRecordingTime((prev) => prev + 1);
      }, 1000);
    } catch (err) {
      setError('Microphone access denied. Please allow microphone permissions.');
      setPipelineStep(null);
    }
  }, [srcLang, tgtLang]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setRecording(false);
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  const PIPELINE_STEPS = ['recording', 'transcribing', 'translating', 'synthesizing', 'done'];
  const currentStepIndex = pipelineStep ? PIPELINE_STEPS.indexOf(pipelineStep) : -1;

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon speech">S</div>
          Speech to Speech
        </div>
      </div>
      <div className="card-body">
        <div className="flex items-center gap-md">
          <div style={{ flex: 1 }}>
            <LanguageSelector
              label="Source Language"
              selectedLanguage={srcLang}
              onLanguageChange={setSrcLang}
              display="dropdown"
            />
          </div>
          <span className="text-muted" style={{ marginTop: '1.5rem' }}>&#8594;</span>
          <div style={{ flex: 1 }}>
            <LanguageSelector
              label="Target Language"
              selectedLanguage={tgtLang}
              onLanguageChange={setTgtLang}
              excludeLanguage={srcLang}
              display="dropdown"
            />
          </div>
        </div>

        {/* Record button */}
        <div className="flex flex-col items-center gap-md" style={{ padding: '1.5rem 0' }}>
          <button
            className={`btn btn-record${recording ? ' recording' : ''}`}
            onClick={recording ? stopRecording : startRecording}
            disabled={pipelineStep && !recording}
            type="button"
          >
            {recording ? '&#9632;' : '&#9679;'}
          </button>
          <span className="text-sm text-muted">
            {recording ? `Recording... ${formatTime(recordingTime)}` : 'Click to start recording'}
          </span>
        </div>

        {/* Pipeline progress */}
        {pipelineStep && !recording && (
          <div className="flex flex-col gap-md" style={{ padding: '0 1rem' }}>
            <label className="label">Pipeline Progress</label>
            <div className="flex items-center gap-sm" style={{ flexWrap: 'wrap' }}>
              {['Recording', 'Transcribing', 'Translating', 'Synthesizing', 'Done'].map(
                (step, idx) => {
                  const stepKey = PIPELINE_STEPS[idx];
                  const isActive = pipelineStep === stepKey;
                  const isComplete = currentStepIndex > idx;
                  return (
                    <React.Fragment key={step}>
                      <span
                        className={`sign-sequence-item${isActive ? ' active' : ''}${isComplete ? ' completed' : ''}`}
                      >
                        {isComplete ? '\u2713 ' : ''}
                        {step}
                      </span>
                      {idx < 4 && (
                        <span className="text-dim">&#8594;</span>
                      )}
                    </React.Fragment>
                  );
                }
              )}
            </div>
            <div className="sign-progress-bar">
              <div
                className="sign-progress-bar-fill"
                style={{ width: `${((currentStepIndex + 1) / PIPELINE_STEPS.length) * 100}%` }}
              ></div>
            </div>
          </div>
        )}

        {error && (
          <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>
            {error}
          </div>
        )}

        {transcribedText && (
          <div>
            <label className="label">Transcribed Text</label>
            <div className="result-area">{transcribedText}</div>
          </div>
        )}

        {translatedText && (
          <div>
            <label className="label">Translated Text</label>
            <div className="result-area">{translatedText}</div>
          </div>
        )}

        {audioUrl && (
          <div className="audio-player">
            <label className="label">Output Audio</label>
            <audio controls src={audioUrl} autoPlay style={{ width: '100%' }} />
          </div>
        )}
      </div>
    </div>
  );
}
