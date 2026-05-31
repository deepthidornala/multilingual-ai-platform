# Multilingual AI Platform

A full-stack microservices platform for real-time translation, speech processing, and sign language conversion powered by AI models and sign.mt integration.

## Architecture

```
                         +--------------------+
                         |   React Frontend   |
                         |    (port 3001)     |
                         +---------+----------+
                                   |
          +------------+-----------+-----------+------------+
          |            |                       |            |
 +--------v-------+  +v-----------+  +--------v-------+   |
 |  Translation   |  |  Speech    |  |    Speech      |   |
 |   Service      |  | Synthesis  |  |  Recognition   |   |
 |  (port 8010)   |  | (port 8011)|  |  (port 8012)   |   |
 +--------+-------+  +-----+------+  +--------+-------+   |
          |                 |                  |            |
 +--------v-------+  +-----v------+  +--------v-------+   |
 | Helsinki NLP   |  |  pyttsx3   |  |    Whisper /   |   |
 |   MarianMT     |  |            |  | SpeechRecog.   |   |
 +----------------+  +------------+  +----------------+   |
                                                           |
                                              +------------v-----------+
                                              |     sign.mt API        |
                                              | (Cloud Functions proxy)|
                                              |  Skeleton sign videos  |
                                              +------------------------+
```

## Features

- **Translation** -- Real-time text translation between 6 Indian languages (English, Telugu, Hindi, Kannada, Tamil, Marathi)
- **Text-to-Speech** -- Convert text to speech audio with speed control
- **Speech-to-Text** -- Transcribe audio from microphone recording
- **Speech-to-Speech** -- Full pipeline: record -> transcribe -> translate -> synthesize
- **Text to Sign Language** -- Convert any word or sentence to sign.mt skeleton animation videos (ASL)
- **Speech to Sign Language** -- Record speech -> transcribe -> generate sign language video
- **Sign to Text** -- Real-time hand gesture recognition via webcam using MediaPipe
- **Sign to Speech** -- Recognize hand gestures and convert to speech audio
- **Service Health Dashboard** -- Live status monitoring for all backend services

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, React Router 6, Axios, MediaPipe Hands |
| **Backend** | Django 4.2+, Django REST Framework |
| **Translation Model** | Helsinki-NLP MarianMT (Hugging Face Transformers) |
| **Speech Synthesis** | pyttsx3 |
| **Speech Recognition** | SpeechRecognition, librosa, soundfile |
| **Sign Language** | sign.mt Cloud Functions API (real-time skeleton video generation) |
| **Hand Tracking** | MediaPipe Hands (in-browser, 21 landmarks per hand) |
| **Containerization** | Docker, Docker Compose |
| **Languages** | Python 3.10+, JavaScript (ES6+) |

## Prerequisites

Before running the platform, make sure you have the following installed:

- **Python 3.10+** -- [Download](https://www.python.org/downloads/)
- **Node.js 18+** and **npm** -- [Download](https://nodejs.org/)
- **pip** (comes with Python)
- **Git** (optional, for cloning)

### Hardware Requirements

- **RAM**: 8 GB minimum (AI models are loaded into memory)
- **Disk**: ~3 GB (for PyTorch, Transformers models, and node_modules)
- **Internet**: Required for first run (downloads AI models) and sign language video generation (calls sign.mt API)

## Quick Start

### 1. Clone or download the project

```bash
cd C:\Users\ADMIN\Desktop\SHIVA\multilingual-ai-platform
```

### 2. Install Python dependencies

Install all backend dependencies in one command:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

pip install django>=4.2 djangorestframework>=3.14 django-cors-headers>=4.3 transformers>=4.36 sentencepiece protobuf nltk scipy numpy pyttsx3 soundfile librosa SpeechRecognition pydub
```

> **Note**: The first command installs PyTorch CPU-only (~1.5 GB). If you have an NVIDIA GPU, use `pip install torch torchvision torchaudio` instead for GPU acceleration.

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Start all services

**Windows (recommended):**

```cmd
run_services.bat
```

**Or start each service manually in separate terminals:**

```bash
# Terminal 1 - Translation Service
cd services/translation
python manage.py runserver 8010

# Terminal 2 - Speech Synthesis Service
cd services/speech_synthesis
python manage.py runserver 8011

# Terminal 3 - Speech Recognition Service
cd services/speech_recognition
python manage.py runserver 8012

# Terminal 4 - React Frontend
cd frontend
set PORT=3001
npm start
```

**Linux/macOS:**

```bash
chmod +x run_services.sh
./run_services.sh
```

### 5. Open the platform

Open your browser and go to:

```
http://localhost:3001
```

## Service Ports

| Service | Port | URL |
|---------|------|-----|
| React Frontend | 3001 | http://localhost:3001 |
| Translation API | 8010 | http://localhost:8010/api |
| Speech Synthesis API | 8011 | http://localhost:8011/api |
| Speech Recognition API | 8012 | http://localhost:8012/api |
| sign.mt Proxy | 3001 | http://localhost:3001/signmt-api (proxied) |

## API Endpoints

### Translation Service (port 8010)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/translate/` | Translate text between languages |
| POST | `/api/sign/keywords/` | Extract keywords for sign language |
| GET | `/api/languages/` | List supported language pairs |

**Example:**
```bash
curl -X POST http://localhost:8010/api/translate/ \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello, how are you?", "source_language": "english", "target_language": "telugu"}'
```

### Speech Synthesis Service (port 8011)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/synthesize/` | Convert text to speech audio (returns WAV blob) |

**Example:**
```bash
curl -X POST http://localhost:8011/api/synthesize/ \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world", "language": "english"}' \
  --output speech.wav
```

### Speech Recognition Service (port 8012)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/transcribe/` | Transcribe audio file to text (multipart form-data) |

**Example:**
```bash
curl -X POST http://localhost:8012/api/transcribe/ \
  -F "audio=@recording.webm" \
  -F "language=english"
```

### Sign Language (via sign.mt proxy)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/signmt-api/spoken_text_to_signed_video?text=...&spoken=en&signed=ase` | Get skeleton animation video for any text |

**Example:**
```bash
curl "http://localhost:3001/signmt-api/spoken_text_to_signed_video?text=hello&spoken=en&signed=ase" --output hello_sign.mp4
```

## Supported Languages

| Language | Code | Translation | TTS | STT |
|----------|------|:-----------:|:---:|:---:|
| English | en | Yes | Yes | Yes |
| Telugu | te | Yes | Yes | Yes |
| Hindi | hi | Yes | Yes | Yes |
| Kannada | kn | Yes | Yes | Yes |
| Tamil | ta | Yes | Yes | Yes |
| Marathi | mr | Yes | Yes | Yes |

Sign language output is in **American Sign Language (ASL)** via sign.mt.

## Project Structure

```
multilingual-ai-platform/
|
|-- frontend/                     # React frontend application
|   |-- public/
|   |   |-- index.html
|   |   |-- signs/                # Generated sign language videos (MP4)
|   |-- src/
|   |   |-- components/
|   |   |   |-- Dashboard.jsx          # Main layout & routing
|   |   |   |-- TranslationModule.jsx  # Text translation
|   |   |   |-- SpeechModule.jsx       # TTS, STT, Speech-to-Speech
|   |   |   |-- SignLanguageModule.jsx  # Sign language (4 tabs)
|   |   |   |-- LanguageSelector.jsx   # Reusable language picker
|   |   |   |-- PoseViewer.jsx         # Canvas skeleton renderer
|   |   |-- utils/
|   |   |   |-- api.js                 # Backend + sign.mt API calls
|   |   |   |-- signLanguageMap.js     # Word-to-video mapping
|   |   |   |-- signPoseData.js        # Skeleton keyframe data
|   |   |-- styles/
|   |   |   |-- App.css                # Global styles (dark theme)
|   |   |-- setupProxy.js              # sign.mt CORS proxy
|   |   |-- App.js                     # Root component
|   |   |-- index.js                   # Entry point
|   |-- package.json
|
|-- services/
|   |-- translation/              # Django translation microservice
|   |   |-- manage.py
|   |   |-- requirements.txt
|   |   |-- translation_service/  # Django project settings
|   |
|   |-- speech_synthesis/         # Django TTS microservice
|   |   |-- manage.py
|   |   |-- requirements.txt
|   |   |-- speech_synthesis/     # Django project settings
|   |
|   |-- speech_recognition/       # Django STT microservice
|       |-- manage.py
|       |-- requirements.txt
|       |-- speech_recognition/   # Django project settings
|
|-- generate_sign_videos.py       # Script to generate skeleton MP4 videos
|-- docker-compose.yml            # Docker multi-service config
|-- run_services.bat              # Windows startup script
|-- run_services.sh               # Linux/macOS startup script
|-- README.md                     # This file
```

## Docker Setup (Alternative)

If you prefer Docker over manual setup:

```bash
docker-compose up --build
```

This starts all 4 services (translation, TTS, STT, frontend) in containers.

Ports in Docker mode:
- Frontend: http://localhost:3001
- Translation: http://localhost:8010
- Speech Synthesis: http://localhost:8011
- Speech Recognition: http://localhost:8012

## How Sign Language Works

The platform uses **sign.mt** (https://github.com/sign/translate) for sign language:

1. **Text to Sign**: User enters text -> sent to sign.mt's Google Cloud Function API -> returns a skeleton animation MP4 video -> played in the browser
2. **Speech to Sign**: User records speech -> transcribed by STT service -> text sent to sign.mt -> video displayed
3. **Sign to Text**: Webcam captures hand gestures -> MediaPipe Hands detects 21 landmarks per hand -> gesture classifier recognizes signs (hello, yes, no, love, peace, etc.)
4. **Sign to Speech**: Same as Sign to Text, then recognized text is synthesized to audio

The skeleton videos show a stylized figure with:
- Dark maroon face with features
- Red body outline (trapezoid torso)
- Multi-colored hand fingers (each finger a different color)
- Pink legs

## Troubleshooting

### "Module not found" errors when starting backend

Install the missing Python package:
```bash
pip install <package_name>
```

Or reinstall all requirements:
```bash
pip install -r services/translation/requirements.txt
pip install -r services/speech_synthesis/requirements.txt
pip install -r services/speech_recognition/requirements.txt
```

### Frontend won't start / port already in use

Kill the process using port 3001:
```bash
# Windows
netstat -ano | findstr :3001
taskkill /PID <pid> /F

# Linux/macOS
lsof -ti:3001 | xargs kill -9
```

Then restart:
```bash
cd frontend
set PORT=3001
npm start
```

### Sign language video not loading

- Make sure you have an **internet connection** (sign.mt API is cloud-based)
- The first request may take 5-10 seconds (cold start on Google Cloud Functions)
- Try a simple word like "hello" first

### AI models downloading slowly

On first run, Hugging Face Transformers downloads translation models (~500 MB each). This is a one-time download. Models are cached in `~/.cache/huggingface/`.

### Camera/Microphone not working

- Allow browser permissions when prompted
- Use **Chrome** or **Edge** for best MediaPipe compatibility
- Make sure no other app is using the camera

## All Python Requirements (Combined)

```
django>=4.2
djangorestframework>=3.14
django-cors-headers>=4.3
transformers>=4.36
torch>=2.1
sentencepiece
protobuf
nltk
scipy
numpy
pyttsx3
soundfile
librosa
SpeechRecognition
pydub
```

## All Node.js Dependencies

```
react@^18.2.0
react-dom@^18.2.0
react-scripts@5.0.1
react-router-dom@^6.20.0
axios@^1.6.0
react-icons@^4.12.0
react-webcam@^7.2.0
@mediapipe/hands@^0.4.x
@mediapipe/camera_utils@^0.3.x
@mediapipe/drawing_utils@^0.3.x
http-proxy-middleware@^3.0.5
```

Install with: `cd frontend && npm install`

## Credits

- **sign.mt** (https://sign.mt) -- Sign language translation API for skeleton video generation
- **MediaPipe** by Google -- Hand landmark detection for gesture recognition
- **Helsinki-NLP** -- MarianMT translation models via Hugging Face
- **Hugging Face Transformers** -- ML model inference framework
