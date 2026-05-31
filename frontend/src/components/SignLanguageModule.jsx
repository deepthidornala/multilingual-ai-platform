import React, { useState, useEffect, useRef, useCallback } from 'react';
import LanguageSelector from './LanguageSelector';
import { getSignLanguageVideo, transcribeSpeech, translateText, synthesizeSpeech } from '../utils/api';
import { Hands, HAND_CONNECTIONS } from '@mediapipe/hands';
import { drawConnectors, drawLandmarks } from '@mediapipe/drawing_utils';

/* =============================================
   MediaPipe Hand Gesture Classifier
   ============================================= */

const WRIST = 0;
const THUMB_TIP = 4, THUMB_MCP = 2;
const INDEX_MCP = 5, INDEX_PIP = 6, INDEX_TIP = 8;
const MIDDLE_MCP = 9, MIDDLE_PIP = 10, MIDDLE_TIP = 12;
const RING_MCP = 13, RING_PIP = 14, RING_TIP = 16;
const PINKY_MCP = 17, PINKY_PIP = 18, PINKY_TIP = 20;

function isFingerExtended(landmarks, tipIdx, pipIdx) {
  return landmarks[tipIdx].y < landmarks[pipIdx].y;
}

function isThumbExtended(landmarks) {
  return Math.abs(landmarks[THUMB_TIP].x - landmarks[WRIST].x) >
         Math.abs(landmarks[THUMB_MCP].x - landmarks[WRIST].x);
}

function classifyGesture(landmarks) {
  if (!landmarks || landmarks.length < 21) return null;

  const thumb = isThumbExtended(landmarks);
  const index = isFingerExtended(landmarks, INDEX_TIP, INDEX_PIP);
  const middle = isFingerExtended(landmarks, MIDDLE_TIP, MIDDLE_PIP);
  const ring = isFingerExtended(landmarks, RING_TIP, RING_PIP);
  const pinky = isFingerExtended(landmarks, PINKY_TIP, PINKY_PIP);

  const count = [thumb, index, middle, ring, pinky].filter(Boolean).length;

  if (thumb && !index && !middle && !ring && !pinky) return 'good';
  if (count === 0) return 'yes';
  if (thumb && index && !middle && !ring && pinky) return 'love';
  if (!thumb && index && middle && !ring && !pinky) return 'peace';
  if (!thumb && index && !middle && !ring && !pinky) return 'you';
  if (count === 5) return 'hello';
  if (!thumb && index && middle && ring && !pinky) return 'wait';
  if (!thumb && index && middle && ring && pinky) return 'stop';
  if (!thumb && !index && !middle && !ring && pinky) return 'promise';

  return null;
}

/* =============================================
   Shared hook: useMediaPipeHands
   ============================================= */
function useMediaPipeHands({ videoRef, canvasRef, webcamActive, recognizing }) {
  const handsRef = useRef(null);
  const animFrameRef = useRef(null);
  const lastGestureRef = useRef(null);
  const gestureStableCountRef = useRef(0);
  const [currentGesture, setCurrentGesture] = useState(null);

  useEffect(() => {
    if (!recognizing) return;

    const hands = new Hands({
      locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`,
    });

    hands.setOptions({
      maxNumHands: 2,
      modelComplexity: 1,
      minDetectionConfidence: 0.6,
      minTrackingConfidence: 0.5,
    });

    hands.onResults((results) => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      const video = videoRef.current;
      if (!video) return;
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;

      ctx.save();
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
        for (const lm of results.multiHandLandmarks) {
          drawConnectors(ctx, lm, HAND_CONNECTIONS, { color: '#00FF00', lineWidth: 3 });
          drawLandmarks(ctx, lm, { color: '#FF0000', lineWidth: 1, radius: 4 });
        }

        const gesture = classifyGesture(results.multiHandLandmarks[0]);
        if (gesture) {
          if (gesture === lastGestureRef.current) {
            gestureStableCountRef.current += 1;
          } else {
            lastGestureRef.current = gesture;
            gestureStableCountRef.current = 1;
          }
          if (gestureStableCountRef.current >= 3) {
            setCurrentGesture(gesture);
          }
        }
      } else {
        lastGestureRef.current = null;
        gestureStableCountRef.current = 0;
      }
      ctx.restore();
    });

    handsRef.current = hands;
    return () => { if (handsRef.current) { handsRef.current.close(); handsRef.current = null; } };
  }, [recognizing, canvasRef, videoRef]);

  useEffect(() => {
    if (!recognizing || !webcamActive) {
      if (animFrameRef.current) { cancelAnimationFrame(animFrameRef.current); animFrameRef.current = null; }
      return;
    }

    let running = true;
    const processFrame = async () => {
      if (!running) return;
      const video = videoRef.current;
      const hands = handsRef.current;
      if (video && hands && video.readyState >= 2) {
        try { await hands.send({ image: video }); } catch (e) {}
      }
      if (running) animFrameRef.current = requestAnimationFrame(processFrame);
    };

    const t = setTimeout(() => { if (running) animFrameRef.current = requestAnimationFrame(processFrame); }, 500);
    return () => { running = false; clearTimeout(t); if (animFrameRef.current) { cancelAnimationFrame(animFrameRef.current); animFrameRef.current = null; } };
  }, [recognizing, webcamActive, videoRef]);

  useEffect(() => {
    if (!recognizing) { setCurrentGesture(null); lastGestureRef.current = null; gestureStableCountRef.current = 0; }
  }, [recognizing]);

  return { currentGesture };
}

/* =============================================
   sign.mt spoken language code mapping
   ============================================= */
const SPOKEN_LANG_MAP = {
  en: 'en', te: 'te', hi: 'hi', kn: 'kn', ta: 'ta', mr: 'mr',
};

const TABS = [
  { key: 'text-to-sign', label: 'Text to Sign' },
  { key: 'speech-to-sign', label: 'Speech to Sign' },
  { key: 'sign-to-text', label: 'Sign to Text' },
  { key: 'sign-to-speech', label: 'Sign to Speech' },
];

export default function SignLanguageModule() {
  const [activeTab, setActiveTab] = useState('text-to-sign');

  return (
    <div className="fade-in">
      <div className="page-header">
        <h1>Sign Language</h1>
        <p>Convert between text, speech, and sign language using sign.mt skeleton videos</p>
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

      {activeTab === 'text-to-sign' && <TextToSignTab />}
      {activeTab === 'speech-to-sign' && <SpeechToSignTab />}
      {activeTab === 'sign-to-text' && <SignToTextTab />}
      {activeTab === 'sign-to-speech' && <SignToSpeechTab />}
    </div>
  );
}

/* =============================================
   Sign Video Player - plays sign.mt skeleton video
   ============================================= */
function SignVideoPlayer({ videoUrl, loading, label }) {
  const videoRef = useRef(null);

  useEffect(() => {
    if (videoUrl && videoRef.current) {
      videoRef.current.load();
      videoRef.current.play().catch(() => {});
    }
  }, [videoUrl]);

  if (loading) {
    return (
      <div className="pose-player-container">
        <div className="pose-viewer-wrapper">
          <div className="pose-empty-state">
            <span className="spinner"></span>
            <p>Fetching sign language video from sign.mt...</p>
          </div>
        </div>
      </div>
    );
  }

  if (!videoUrl) {
    return (
      <div className="pose-player-container">
        <div className="pose-viewer-wrapper">
          <div className="pose-empty-state">
            <div className="pose-empty-icon">
              <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
                <circle cx="24" cy="8" r="4" stroke="currentColor" strokeWidth="2"/>
                <line x1="24" y1="12" x2="24" y2="28" stroke="currentColor" strokeWidth="2"/>
                <line x1="24" y1="16" x2="16" y2="24" stroke="currentColor" strokeWidth="2"/>
                <line x1="24" y1="16" x2="32" y2="24" stroke="currentColor" strokeWidth="2"/>
                <line x1="24" y1="28" x2="18" y2="38" stroke="currentColor" strokeWidth="2"/>
                <line x1="24" y1="28" x2="30" y2="38" stroke="currentColor" strokeWidth="2"/>
              </svg>
            </div>
            <p>Enter text and click convert to see sign language</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="pose-player-container">
      {label && <span className="sign-word-label">{label}</span>}
      <div className="pose-viewer-wrapper">
        <video
          ref={videoRef}
          className="sign-video-element"
          controls
          loop
          muted
          playsInline
        >
          <source src={videoUrl} type="video/mp4" />
        </video>
      </div>
    </div>
  );
}

/* =============================================
   Text-to-Sign Tab
   ============================================= */
function TextToSignTab() {
  const [language, setLanguage] = useState('en');
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);

  // Clean up blob URLs
  useEffect(() => {
    return () => { if (videoUrl) URL.revokeObjectURL(videoUrl); };
  }, [videoUrl]);

  const handleConvert = useCallback(async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    if (videoUrl) { URL.revokeObjectURL(videoUrl); setVideoUrl(null); }

    try {
      const spokenLang = SPOKEN_LANG_MAP[language] || 'en';
      const url = await getSignLanguageVideo(text.trim(), spokenLang, 'ase');
      setVideoUrl(url);
    } catch (err) {
      console.error('Sign video fetch error:', err);
      setError(
        err.response?.status === 500
          ? 'sign.mt could not process this text. Try a shorter/simpler sentence.'
          : err.message || 'Failed to fetch sign language video.'
      );
    } finally {
      setLoading(false);
    }
  }, [text, language, videoUrl]);

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon sign">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="4" r="2.5"/>
              <line x1="12" y1="6.5" x2="12" y2="15"/>
              <line x1="12" y1="9" x2="7" y2="13"/>
              <line x1="12" y1="9" x2="17" y2="13"/>
              <line x1="12" y1="15" x2="8" y2="21"/>
              <line x1="12" y1="15" x2="16" y2="21"/>
            </svg>
          </div>
          Text to Sign Language
        </div>
      </div>
      <div className="card-body">
        <LanguageSelector
          label="Spoken Language"
          selectedLanguage={language}
          onLanguageChange={setLanguage}
        />

        <div>
          <label className="label">Text Input</label>
          <textarea
            className="textarea"
            placeholder="Enter a word or sentence to see its sign language video..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={3}
          />
        </div>

        <button
          className="btn btn-primary btn-lg w-full"
          onClick={handleConvert}
          disabled={loading || !text.trim()}
        >
          {loading ? (
            <>
              <span className="spinner spinner-sm"></span>
              Generating Sign Video...
            </>
          ) : (
            'Convert to Sign Language'
          )}
        </button>

        {error && (
          <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>
            {error}
          </div>
        )}

        <SignVideoPlayer videoUrl={videoUrl} loading={loading} label={text.trim()} />
      </div>
    </div>
  );
}

/* =============================================
   Speech-to-Sign Tab
   ============================================= */
function SpeechToSignTab() {
  const [language, setLanguage] = useState('en');
  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [pipelineStep, setPipelineStep] = useState(null);
  const [transcribedText, setTranscribedText] = useState('');
  const [videoUrl, setVideoUrl] = useState(null);
  const [error, setError] = useState(null);

  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
      if (timerRef.current) clearInterval(timerRef.current);
      if (videoUrl) URL.revokeObjectURL(videoUrl);
    };
  }, [videoUrl]);

  const startRecording = useCallback(async () => {
    setError(null);
    setTranscribedText('');
    if (videoUrl) { URL.revokeObjectURL(videoUrl); setVideoUrl(null); }
    setPipelineStep('recording');
    chunksRef.current = [];

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(chunksRef.current, { type: 'audio/webm' });
        stream.getTracks().forEach((t) => t.stop());
        streamRef.current = null;

        try {
          setPipelineStep('transcribing');
          const sttResult = await transcribeSpeech(audioBlob, language);
          const text = sttResult.transcribed_text || sttResult.text || '';
          setTranscribedText(text);

          if (!text.trim()) {
            setError('No speech detected. Please try again.');
            setPipelineStep(null);
            return;
          }

          setPipelineStep('generating');
          const spokenLang = SPOKEN_LANG_MAP[language] || 'en';
          const url = await getSignLanguageVideo(text.trim(), spokenLang, 'ase');
          setVideoUrl(url);
          setPipelineStep('done');
        } catch (err) {
          setError(err.response?.data?.detail || err.message || 'Pipeline failed.');
          setPipelineStep(null);
        }
      };

      mediaRecorder.start();
      setRecording(true);
      setRecordingTime(0);
      timerRef.current = setInterval(() => setRecordingTime((prev) => prev + 1), 1000);
    } catch (err) {
      setError('Microphone access denied.');
      setPipelineStep(null);
    }
  }, [language, videoUrl]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setRecording(false);
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null; }
  }, []);

  const formatTime = (s) => `${Math.floor(s / 60).toString().padStart(2, '0')}:${(s % 60).toString().padStart(2, '0')}`;

  const STEPS = ['recording', 'transcribing', 'generating', 'done'];
  const STEP_LABELS = ['Recording', 'Transcribing', 'Generating Sign', 'Done'];
  const currentStepIndex = pipelineStep ? STEPS.indexOf(pipelineStep) : -1;

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon sign">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="4" r="2.5"/>
              <line x1="12" y1="6.5" x2="12" y2="15"/>
              <line x1="12" y1="9" x2="7" y2="13"/>
              <line x1="12" y1="9" x2="17" y2="13"/>
              <line x1="12" y1="15" x2="8" y2="21"/>
              <line x1="12" y1="15" x2="16" y2="21"/>
            </svg>
          </div>
          Speech to Sign Language
        </div>
      </div>
      <div className="card-body">
        <LanguageSelector label="Language" selectedLanguage={language} onLanguageChange={setLanguage} />

        <div className="flex flex-col items-center gap-md" style={{ padding: '1.5rem 0' }}>
          <button
            className={`btn btn-record${recording ? ' recording' : ''}`}
            onClick={recording ? stopRecording : startRecording}
            disabled={pipelineStep && !recording}
            type="button"
          >
            {recording ? '\u25A0' : '\u25CF'}
          </button>
          <span className="text-sm text-muted">
            {recording ? `Recording... ${formatTime(recordingTime)}` : 'Click to record speech'}
          </span>
        </div>

        {pipelineStep && !recording && (
          <div className="flex flex-col gap-sm">
            <label className="label">Pipeline Progress</label>
            <div className="flex items-center gap-sm" style={{ flexWrap: 'wrap' }}>
              {STEP_LABELS.map((label, idx) => (
                <React.Fragment key={label}>
                  <span className={`sign-sequence-item${idx === currentStepIndex ? ' active' : ''}${idx < currentStepIndex ? ' completed' : ''}`}>
                    {idx < currentStepIndex ? '\u2713 ' : ''}{label}
                  </span>
                  {idx < STEP_LABELS.length - 1 && <span className="text-dim">&rarr;</span>}
                </React.Fragment>
              ))}
            </div>
            <div className="sign-progress-bar">
              <div className="sign-progress-bar-fill" style={{ width: `${((currentStepIndex + 1) / STEPS.length) * 100}%` }}></div>
            </div>
          </div>
        )}

        {error && (
          <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>{error}</div>
        )}

        {transcribedText && (
          <div>
            <label className="label">Transcribed Text</label>
            <div className="result-area">{transcribedText}</div>
          </div>
        )}

        <SignVideoPlayer videoUrl={videoUrl} loading={pipelineStep === 'generating'} label={transcribedText} />
      </div>
    </div>
  );
}

/* =============================================
   Sign-to-Text Tab
   ============================================= */
function SignToTextTab() {
  const [webcamActive, setWebcamActive] = useState(false);
  const [recognizing, setRecognizing] = useState(false);
  const [recognizedWords, setRecognizedWords] = useState([]);
  const [translateLang, setTranslateLang] = useState('te');
  const [translatedText, setTranslatedText] = useState('');
  const [translateLoading, setTranslateLoading] = useState(false);
  const [error, setError] = useState(null);
  const [liveGesture, setLiveGesture] = useState(null);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const lastAddedGestureRef = useRef(null);
  const addGestureTimeoutRef = useRef(null);

  const { currentGesture } = useMediaPipeHands({ videoRef, canvasRef, webcamActive, recognizing });

  useEffect(() => {
    if (!recognizing || !currentGesture) { setLiveGesture(null); return; }
    setLiveGesture(currentGesture);
    if (currentGesture !== lastAddedGestureRef.current) {
      if (addGestureTimeoutRef.current) clearTimeout(addGestureTimeoutRef.current);
      addGestureTimeoutRef.current = setTimeout(() => {
        setRecognizedWords((prev) => [...prev, currentGesture]);
        lastAddedGestureRef.current = currentGesture;
      }, 800);
    }
    return () => { if (addGestureTimeoutRef.current) clearTimeout(addGestureTimeoutRef.current); };
  }, [currentGesture, recognizing]);

  const stopRecognition = useCallback(() => {
    setRecognizing(false);
    setLiveGesture(null);
    lastAddedGestureRef.current = null;
    if (addGestureTimeoutRef.current) { clearTimeout(addGestureTimeoutRef.current); addGestureTimeoutRef.current = null; }
  }, []);

  const stopWebcam = useCallback(() => {
    if (streamRef.current) { streamRef.current.getTracks().forEach((t) => t.stop()); streamRef.current = null; }
    if (videoRef.current) videoRef.current.srcObject = null;
    setWebcamActive(false);
    stopRecognition();
  }, [stopRecognition]);

  useEffect(() => { return () => stopWebcam(); }, [stopWebcam]);

  const startWebcam = useCallback(async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480, facingMode: 'user' } });
      streamRef.current = stream;
      setWebcamActive(true);
    } catch (err) {
      setError('Camera access denied.');
    }
  }, []);

  useEffect(() => {
    if (webcamActive && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.onloadedmetadata = () => { videoRef.current.play().catch(() => {}); };
    }
  }, [webcamActive]);

  const handleTranslate = useCallback(async () => {
    if (recognizedWords.length === 0) return;
    setTranslateLoading(true);
    setError(null);
    try {
      const result = await translateText(recognizedWords.join(' '), 'en', translateLang);
      setTranslatedText(result.translated_text || result.translation || '');
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Translation failed.');
    } finally {
      setTranslateLoading(false);
    }
  }, [recognizedWords, translateLang]);

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon sign">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="4" r="2.5"/>
              <line x1="12" y1="6.5" x2="12" y2="15"/>
              <line x1="12" y1="9" x2="7" y2="13"/>
              <line x1="12" y1="9" x2="17" y2="13"/>
              <line x1="12" y1="15" x2="8" y2="21"/>
              <line x1="12" y1="15" x2="16" y2="21"/>
            </svg>
          </div>
          Sign Language to Text
        </div>
      </div>
      <div className="card-body">
        <div className="webcam-container" style={{ position: 'relative' }}>
          {webcamActive ? (
            <>
              <video ref={videoRef} autoPlay playsInline muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
              <canvas ref={canvasRef} style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }} />
              <div className="webcam-overlay" style={{ pointerEvents: 'none' }}>
                <div className="webcam-overlay-top">
                  {recognizing && (
                    <span className="webcam-badge live">
                      <span className="status-dot online"></span> Recognizing
                    </span>
                  )}
                  {liveGesture && (
                    <span className="webcam-badge" style={{ marginLeft: '0.5rem', background: 'rgba(0,200,100,0.85)', color: '#fff', padding: '0.25rem 0.75rem', borderRadius: '0.5rem', fontWeight: 'bold', fontSize: '1rem' }}>
                      {liveGesture.toUpperCase()}
                    </span>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div className="webcam-placeholder">
              <div className="webcam-placeholder-icon">C</div>
              <p className="text-sm">Camera is off</p>
            </div>
          )}
        </div>

        <div className="flex gap-sm justify-center">
          {!webcamActive ? (
            <button className="btn btn-primary" onClick={startWebcam}>Start Camera</button>
          ) : (
            <>
              <button className="btn btn-danger" onClick={stopWebcam}>Stop Camera</button>
              {!recognizing ? (
                <button className="btn btn-accent" onClick={() => { setRecognizing(true); setRecognizedWords([]); lastAddedGestureRef.current = null; }}>Start Recognition</button>
              ) : (
                <button className="btn btn-secondary" onClick={stopRecognition}>Stop Recognition</button>
              )}
            </>
          )}
        </div>

        {error && <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>{error}</div>}

        {recognizedWords.length > 0 && (
          <>
            <div>
              <label className="label">Recognized Signs</label>
              <div className="keyword-tags">
                {recognizedWords.map((w, i) => <span key={w + i} className="keyword-tag">{w}</span>)}
              </div>
            </div>
            <div>
              <label className="label">Recognized Text</label>
              <div className="result-area">{recognizedWords.join(' ')}</div>
            </div>
            <div className="divider"></div>
            <LanguageSelector label="Translate To" selectedLanguage={translateLang} onLanguageChange={setTranslateLang} excludeLanguage="en" display="dropdown" />
            <button className="btn btn-primary w-full" onClick={handleTranslate} disabled={translateLoading}>
              {translateLoading ? (<><span className="spinner spinner-sm"></span>Translating...</>) : 'Translate'}
            </button>
            {translatedText && <div><label className="label">Translation</label><div className="result-area">{translatedText}</div></div>}
          </>
        )}
      </div>
    </div>
  );
}

/* =============================================
   Sign-to-Speech Tab
   ============================================= */
function SignToSpeechTab() {
  const [webcamActive, setWebcamActive] = useState(false);
  const [recognizing, setRecognizing] = useState(false);
  const [recognizedWords, setRecognizedWords] = useState([]);
  const [tgtLang, setTgtLang] = useState('en');
  const [audioUrl, setAudioUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [liveGesture, setLiveGesture] = useState(null);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const audioUrlRef = useRef(null);
  const lastAddedGestureRef = useRef(null);
  const addGestureTimeoutRef = useRef(null);

  const { currentGesture } = useMediaPipeHands({ videoRef, canvasRef, webcamActive, recognizing });

  useEffect(() => {
    if (!recognizing || !currentGesture) { setLiveGesture(null); return; }
    setLiveGesture(currentGesture);
    if (currentGesture !== lastAddedGestureRef.current) {
      if (addGestureTimeoutRef.current) clearTimeout(addGestureTimeoutRef.current);
      addGestureTimeoutRef.current = setTimeout(() => {
        setRecognizedWords((prev) => [...prev, currentGesture]);
        lastAddedGestureRef.current = currentGesture;
      }, 800);
    }
    return () => { if (addGestureTimeoutRef.current) clearTimeout(addGestureTimeoutRef.current); };
  }, [currentGesture, recognizing]);

  const stopRecognition = useCallback(() => {
    setRecognizing(false);
    setLiveGesture(null);
    lastAddedGestureRef.current = null;
    if (addGestureTimeoutRef.current) { clearTimeout(addGestureTimeoutRef.current); addGestureTimeoutRef.current = null; }
  }, []);

  const stopWebcam = useCallback(() => {
    if (streamRef.current) { streamRef.current.getTracks().forEach((t) => t.stop()); streamRef.current = null; }
    if (videoRef.current) videoRef.current.srcObject = null;
    setWebcamActive(false);
    stopRecognition();
  }, [stopRecognition]);

  useEffect(() => {
    return () => { stopWebcam(); if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current); };
  }, [stopWebcam]);

  const startWebcam = useCallback(async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480, facingMode: 'user' } });
      streamRef.current = stream;
      setWebcamActive(true);
    } catch (err) {
      setError('Camera access denied.');
    }
  }, []);

  useEffect(() => {
    if (webcamActive && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.onloadedmetadata = () => { videoRef.current.play().catch(() => {}); };
    }
  }, [webcamActive]);

  const handleConvertToSpeech = useCallback(async () => {
    if (recognizedWords.length === 0) return;
    setLoading(true);
    setError(null);
    if (audioUrlRef.current) { URL.revokeObjectURL(audioUrlRef.current); audioUrlRef.current = null; }
    const text = recognizedWords.join(' ');
    try {
      let finalText = text;
      if (tgtLang !== 'en') {
        const r = await translateText(text, 'en', tgtLang);
        finalText = r.translated_text || r.translation || text;
      }
      const audioBlob = await synthesizeSpeech(finalText, tgtLang);
      const url = URL.createObjectURL(audioBlob);
      audioUrlRef.current = url;
      setAudioUrl(url);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Conversion failed.');
    } finally {
      setLoading(false);
    }
  }, [recognizedWords, tgtLang]);

  return (
    <div className="card card-full-width">
      <div className="card-header">
        <div className="card-title">
          <div className="card-title-icon sign">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="4" r="2.5"/>
              <line x1="12" y1="6.5" x2="12" y2="15"/>
              <line x1="12" y1="9" x2="7" y2="13"/>
              <line x1="12" y1="9" x2="17" y2="13"/>
              <line x1="12" y1="15" x2="8" y2="21"/>
              <line x1="12" y1="15" x2="16" y2="21"/>
            </svg>
          </div>
          Sign Language to Speech
        </div>
      </div>
      <div className="card-body">
        <div className="webcam-container" style={{ position: 'relative' }}>
          {webcamActive ? (
            <>
              <video ref={videoRef} autoPlay playsInline muted style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
              <canvas ref={canvasRef} style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }} />
              <div className="webcam-overlay" style={{ pointerEvents: 'none' }}>
                <div className="webcam-overlay-top">
                  {recognizing && <span className="webcam-badge live"><span className="status-dot online"></span> Recognizing</span>}
                  {liveGesture && (
                    <span className="webcam-badge" style={{ marginLeft: '0.5rem', background: 'rgba(0,200,100,0.85)', color: '#fff', padding: '0.25rem 0.75rem', borderRadius: '0.5rem', fontWeight: 'bold', fontSize: '1rem' }}>
                      {liveGesture.toUpperCase()}
                    </span>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div className="webcam-placeholder">
              <div className="webcam-placeholder-icon">C</div>
              <p className="text-sm">Camera is off</p>
            </div>
          )}
        </div>

        <div className="flex gap-sm justify-center">
          {!webcamActive ? (
            <button className="btn btn-primary" onClick={startWebcam}>Start Camera</button>
          ) : (
            <>
              <button className="btn btn-danger" onClick={stopWebcam}>Stop Camera</button>
              {!recognizing ? (
                <button className="btn btn-accent" onClick={() => { setRecognizing(true); setRecognizedWords([]); setAudioUrl(null); lastAddedGestureRef.current = null; }}>Start Recognition</button>
              ) : (
                <button className="btn btn-secondary" onClick={stopRecognition}>Stop Recognition</button>
              )}
            </>
          )}
        </div>

        {error && <div className="result-area" style={{ borderColor: 'var(--accent-red)', color: 'var(--accent-red)' }}>{error}</div>}

        {recognizedWords.length > 0 && (
          <>
            <div>
              <label className="label">Recognized Signs</label>
              <div className="keyword-tags">
                {recognizedWords.map((w, i) => <span key={w + i} className="keyword-tag">{w}</span>)}
              </div>
            </div>
            <div>
              <label className="label">Recognized Text</label>
              <div className="result-area">{recognizedWords.join(' ')}</div>
            </div>
            <div className="divider"></div>
            <LanguageSelector label="Output Language" selectedLanguage={tgtLang} onLanguageChange={setTgtLang} display="dropdown" />
            <button className="btn btn-primary w-full" onClick={handleConvertToSpeech} disabled={loading}>
              {loading ? (<><span className="spinner spinner-sm"></span>Generating Speech...</>) : 'Convert to Speech'}
            </button>
            {audioUrl && (
              <div className="audio-player">
                <label className="label">Audio Output</label>
                <audio controls src={audioUrl} autoPlay style={{ width: '100%' }} />
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
