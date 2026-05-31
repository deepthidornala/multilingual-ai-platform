# Multilingual AI Platform

A microservices platform for real-time translation, speech processing, and
sign-language conversion across six Indian languages (English, Hindi, Telugu,
Kannada, Tamil, Marathi). Three Django/DRF services back a React frontend.

## Architecture

```
                              +--------------------+
                              |   React Frontend   |
                              |     (port 3001)    |
                              +---------+----------+
                                        |
           +------------+---------------+---------------+
           |            |                               |
  +--------v-------+  +-v----------+  +-----------------v--+
  |  Translation   |  |  Speech    |  |      Speech        |
  |    Service     |  |  Synthesis |  |    Recognition     |
  |  (port 8010)   |  | (port 8011)|  |    (port 8012)     |
  +--------+-------+  +-----+------+  +----------+---------+
           |                |                    |
  +--------v-------+  +-----v------+  +----------v---------+
  | deep_translator|  | facebook/  |  |   openai/whisper   |
  | GoogleTranslate|  | mms-tts-*  |  |  (Transformers)    |
  | IndicTrans2*   |  | VITS       |  |   IndicConformer*  |
  | (optional)     |  | pyttsx3,   |  |   (optional)       |
  |                |  | gTTS       |  |   ffmpeg decoder   |
  +----------------+  +------------+  +--------------------+

  * Optional: gated HuggingFace models. Loaded only if access is granted.
```

## Features

- **Translation** — between English, Hindi, Telugu, Kannada, Tamil, Marathi
- **Text-to-Speech** — facebook/mms-tts-* models per language, speed control,
  automatic fallback to pyttsx3 (offline) or gTTS
- **Speech-to-Text** — OpenAI Whisper (multilingual, non-gated); decodes WAV,
  WebM/Opus, MP3, M4A, OGG, FLAC via an embedded ffmpeg binary
- **Speech-to-Speech** — record → transcribe → translate → synthesize
- **Sign language** — text or speech → sign.mt skeleton video; webcam
  gesture recognition via MediaPipe Hands
- **Service health dashboard** — live status for all three backends

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, React Router 6, Axios, MediaPipe Hands |
| Backend | Django 4.2+, Django REST Framework |
| Translation backend | `deep-translator` (Google Translate web endpoint, no API key) with optional `ai4bharat/indictrans2-en-indic-1B` |
| STT backend | `openai/whisper-small` via HuggingFace Transformers, `imageio-ffmpeg` for decoding |
| TTS backend | `facebook/mms-tts-*` (VITS) via Transformers, `pyttsx3` / `gTTS` fallbacks |
| Sign language | sign.mt Cloud Functions API + MediaPipe Hands in-browser |
| Runtime | Python 3.10+, Node.js 18+ |

## Prerequisites

- **Python 3.10+** — [python.org](https://www.python.org/downloads/)
- **Node.js 18+** and **npm** — [nodejs.org](https://nodejs.org/)
- **pip**

Optional for GPU acceleration: an NVIDIA GPU with CUDA and a CUDA-enabled PyTorch build.

System `ffmpeg` is **not** required — `imageio-ffmpeg` ships a portable
binary that the STT service uses automatically.

### Hardware

- **RAM**: 8 GB minimum (Whisper-small ≈ 250 MB, MMS-TTS models ≈ 150 MB each)
- **Disk**: ~3 GB (PyTorch, model caches, `node_modules`)
- **Internet**: required on first run to download models and for
  `deep_translator` / sign.mt API calls

## Quick Start

### 1. Clone / enter the project

```bash
cd multilingual-ai-platform
```

### 2. Install Python dependencies

One combined install for all three services:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

Or, per-service (each `services/*/requirements.txt` is standalone):

```bash
pip install -r services/translation/requirements.txt
pip install -r services/speech_synthesis/requirements.txt
pip install -r services/speech_recognition/requirements.txt
```

> Replace the first command with a CUDA wheel if you have an NVIDIA GPU.

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Start all services

**Windows:**

```cmd
run_services.bat
```

**Linux / macOS:**

```bash
chmod +x run_services.sh
./run_services.sh
```

**Or manually, one service per terminal:**

```bash
# Terminal 1 — Translation
cd services/translation && python manage.py runserver 8010

# Terminal 2 — Speech Synthesis
cd services/speech_synthesis && python manage.py runserver 8011

# Terminal 3 — Speech Recognition
cd services/speech_recognition && python manage.py runserver 8012

# Terminal 4 — Frontend
cd frontend && PORT=3001 npm start      # Linux/macOS
cd frontend && set PORT=3001 && npm start   # Windows
```

### 5. Open the platform

<http://localhost:3001>

## Service Ports

| Service | Port | URL |
|---------|------|-----|
| React Frontend | 3001 | http://localhost:3001 |
| Translation API | 8010 | http://localhost:8010/api |
| Speech Synthesis API | 8011 | http://localhost:8011/api |
| Speech Recognition API | 8012 | http://localhost:8012/api |
| sign.mt proxy | 3001 | http://localhost:3001/signmt-api (CRA dev proxy) |

## Environment Variables

All services honor the following (all optional):

| Variable | Default | Service | Purpose |
|----------|---------|---------|---------|
| `DJANGO_SECRET_KEY` | dev default | all | Production secret |
| `DJANGO_DEBUG` | `True` | all | Disable for production |
| `STT_MODEL` | `ai4bharat/indicconformer_stt_hi_hybrid_rnnt_large` | STT | Preferred gated model (falls back silently if unavailable) |
| `WHISPER_MODEL` | `openai/whisper-small` | STT | Non-gated Whisper model size (tiny / base / small / medium / large-v3) |
| `HF_TOKEN` | unset | STT, TTS, translation | HuggingFace token if you want to load gated IndicConformer / IndicTrans2 |

## API Endpoints

### Translation Service (`:8010`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/languages/` | List supported languages |
| `POST` | `/api/translate/` | Translate text |
| `POST` | `/api/sign/keywords/` | Extract keywords for sign language |

**Example:**
```bash
curl -X POST http://localhost:8010/api/translate/ \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello, how are you?","source_language":"english","target_language":"hindi"}'
```

### Speech Synthesis Service (`:8011`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/voices/` | List available voices / languages |
| `POST` | `/api/synthesize/` | Text → audio file (WAV or MP3 depending on backend) |
| `POST` | `/api/synthesize/stream/` | Same, streaming response |

The response `Content-Type` is either `audio/wav` (MMS-TTS or pyttsx3) or
`audio/mpeg` (gTTS fallback). The `X-TTS-Backend` header identifies which
backend served the request.

**Example:**
```bash
curl -X POST http://localhost:8011/api/synthesize/ \
  -H "Content-Type: application/json; charset=utf-8" \
  --data '{"text":"Hello world","language":"english","speed":1.0}' \
  --output speech.wav
```

### Speech Recognition Service (`:8012`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/models/` | List loaded models and active backend |
| `POST` | `/api/transcribe/` | Transcribe an uploaded audio file (multipart) |
| `POST` | `/api/transcribe/stream/` | Chunked streaming transcription |

Accepts WAV, WebM/Opus (browser MediaRecorder default), MP3, M4A, OGG, FLAC.

**Example:**
```bash
curl -X POST http://localhost:8012/api/transcribe/ \
  -F "audio=@recording.webm" \
  -F "language=english"
```

### Sign Language (via sign.mt proxy)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/signmt-api/spoken_text_to_signed_video?text=...&spoken=en&signed=ase` | Skeleton animation video |

## Supported Languages

| Language | Code | Translate | TTS | STT |
|----------|:----:|:---------:|:---:|:---:|
| English  | en   | ✓ | ✓ | ✓ |
| Hindi    | hi   | ✓ | ✓ | ✓ |
| Telugu   | te   | ✓ | ✓ | ✓ |
| Kannada  | kn   | ✓ | ✓ | ✓ |
| Tamil    | ta   | ✓ | ✓ | ✓ |
| Marathi  | mr   | ✓ | ✓ | ✓ |

Sign language output is in **American Sign Language (ASL)** via sign.mt.

## Project Structure

```
multilingual-ai-platform/
├── frontend/                        # React frontend (CRA)
│   ├── public/
│   ├── src/
│   │   ├── components/              # Dashboard, Translation, Speech, Sign modules
│   │   ├── utils/                   # api.js, sign helpers
│   │   ├── styles/
│   │   ├── setupProxy.js            # sign.mt CORS proxy
│   │   └── index.js
│   └── package.json
│
├── services/
│   ├── translation/                 # Django translation service
│   │   ├── manage.py
│   │   ├── requirements.txt
│   │   └── translation_service/
│   │       ├── api/
│   │       │   ├── translation_engine.py    # deep_translator + IndicTrans2
│   │       │   ├── serializers.py
│   │       │   ├── urls.py
│   │       │   └── views.py
│   │       ├── settings.py
│   │       └── urls.py
│   │
│   ├── speech_synthesis/            # Django TTS service
│   │   ├── manage.py
│   │   ├── requirements.txt
│   │   └── speech_synthesis/
│   │       ├── api/
│   │       │   ├── tts_engine.py            # MMS-TTS + pyttsx3 + gTTS
│   │       │   ├── serializers.py
│   │       │   ├── urls.py
│   │       │   └── views.py
│   │       ├── settings.py
│   │       └── urls.py
│   │
│   └── speech_recognition/          # Django STT service
│       ├── manage.py
│       ├── requirements.txt
│       └── speech_recognition/
│           ├── api/
│           │   ├── stt_engine.py            # Whisper + ffmpeg decoder
│           │   ├── serializers.py
│           │   ├── urls.py
│           │   └── views.py
│           ├── settings.py
│           └── urls.py
│
├── requirements.txt                 # Combined Python requirements
├── docker-compose.yml               # Docker multi-service config
├── run_services.bat                 # Windows startup script
├── run_services.sh                  # Linux/macOS startup script
└── README.md                        # This file
```

## Docker Setup (alternative)

```bash
docker-compose up --build
```

Containers expose the same ports as the manual setup.

## Troubleshooting

### `ModuleNotFoundError` after install

```bash
pip install -r requirements.txt
```

### STT returns HTTP 500

Look at the service log. The most common causes are:
- Empty / zero-length audio upload (now returns HTTP 400 with a clear error).
- ffmpeg failed to decode a malformed container — verify the upload opens in
  any media player.
- Whisper model still downloading on first request (cold start ~2–3 min for
  `whisper-small` on CPU).

### Translation returns gibberish or English-only output

The engine first tries IndicTrans2 (gated, normally unavailable), then
`deep_translator.GoogleTranslator`. If both fail it falls back to a tiny
dictionary. Confirm outbound HTTPS is reachable — `deep_translator` needs to
reach `translate.google.com`.

### TTS returns MP3 instead of WAV

When MMS-TTS fails for a language, the service falls back through `pyttsx3`
(WAV) and then `gTTS` (MP3). The real `Content-Type` header and
`X-TTS-Backend` tell you which backend served the request. Check the TTS
service log to see why MMS-TTS fell back.

### "Port already in use"

```bash
# Windows
netstat -ano | findstr :3001
taskkill /PID <pid> /F

# Linux / macOS
lsof -ti:3001 | xargs kill -9
```

### Models downloading slowly

On first run HuggingFace Transformers downloads the model weights
(Whisper-small ≈ 250 MB, each MMS-TTS voice ≈ 150 MB). These are cached
under `~/.cache/huggingface/` and reused on subsequent runs. Set `HF_TOKEN`
for higher rate limits.

### Camera / microphone not working in the browser

- Grant browser permissions when prompted.
- Use Chrome or Edge for best MediaPipe compatibility.
- Only one process can hold the camera at a time.

## Credits

- **OpenAI Whisper** — multilingual speech recognition (via HuggingFace).
- **facebook/mms-tts** — Meta's Massively Multilingual TTS (VITS).
- **deep-translator** — Google Translate web-endpoint wrapper, no API key.
- **ai4bharat** — IndicConformer and IndicTrans2 (optional gated backends).
- **sign.mt** — sign-language skeleton video generation.
- **MediaPipe Hands** — Google's hand-landmark detector.
- **HuggingFace Transformers** — model serving framework.
