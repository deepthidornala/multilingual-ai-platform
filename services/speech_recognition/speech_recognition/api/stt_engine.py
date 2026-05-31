

import io
import os
import logging
import shutil
import subprocess
import tempfile
import threading
import wave

import numpy as np

logger = logging.getLogger(__name__)

TARGET_SAMPLE_RATE = 16000


def _resolve_ffmpeg() -> str | None:
    """Locate an ffmpeg binary on PATH or via the imageio_ffmpeg wheel."""
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


_FFMPEG_EXE = _resolve_ffmpeg()
if _FFMPEG_EXE:
    # Make ffmpeg discoverable to any subprocess (pydub, speech_recognition).
    os.environ['PATH'] = (
        os.path.dirname(_FFMPEG_EXE) + os.pathsep + os.environ.get('PATH', '')
    )
    try:
        from pydub import AudioSegment as _AudioSegment
        _AudioSegment.converter = _FFMPEG_EXE
        _AudioSegment.ffmpeg = _FFMPEG_EXE
    except Exception:
        pass


def _ffmpeg_decode_to_pcm16(audio_data: bytes,
                            sample_rate: int = TARGET_SAMPLE_RATE) -> np.ndarray:
    """
    Decode arbitrary container/codec audio to a mono float32 numpy array
    at the requested sample rate using ffmpeg via stdin/stdout pipes.
    """
    if not _FFMPEG_EXE:
        raise RuntimeError(
            'ffmpeg is not available. Install ffmpeg or the '
            'imageio-ffmpeg Python package.'
        )

    cmd = [
        _FFMPEG_EXE, '-hide_banner', '-loglevel', 'error',
        '-i', 'pipe:0',
        '-f', 's16le', '-acodec', 'pcm_s16le',
        '-ac', '1', '-ar', str(sample_rate),
        'pipe:1',
    ]
    proc = subprocess.run(
        cmd, input=audio_data, capture_output=True, check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        err = proc.stderr.decode('utf-8', errors='ignore').strip()
        raise ValueError(f'ffmpeg decoding failed: {err or "no output"}')

    audio = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32)
    audio /= 32768.0
    return audio


class STTEngine:
    """
    Singleton Speech-to-Text engine.

    Tries loading ai4bharat IndicConformer via NeMo, then via Transformers.
    Falls back to the SpeechRecognition library (Google Web Speech API).
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._initialized = False
                    cls._instance = instance
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._model = None
        self._backend = None
        self._processor = None
        self._load_model()

    def _load_model(self):
        """Try loading the STT model with available backends."""
        from django.conf import settings
        model_name = getattr(settings, 'STT_MODEL', '')
        whisper_name = getattr(
            settings, 'WHISPER_MODEL', 'openai/whisper-small'
        )

        # Attempt 1: NeMo toolkit (best Indic accuracy when access available)
        if self._try_load_nemo(model_name):
            return

        # Attempt 2: ai4bharat IndicConformer via Transformers
        if model_name and self._try_load_transformers(model_name):
            return

        # Attempt 3: OpenAI Whisper via Transformers (multilingual, non-gated)
        if self._try_load_whisper(whisper_name):
            return

        logger.error(
            'No STT backend available. Install nemo_toolkit or transformers '
            'to enable transcription.'
        )

    def _try_load_nemo(self, model_name: str) -> bool:
        """Attempt to load the model using NVIDIA NeMo."""
        try:
            import nemo.collections.asr as nemo_asr

            logger.info('Loading IndicConformer model via NeMo: %s', model_name)
            self._model = nemo_asr.models.ASRModel.from_pretrained(model_name)
            self._backend = 'nemo'
            logger.info('NeMo model loaded successfully.')
            return True
        except ImportError:
            logger.info('NeMo toolkit not installed, trying next backend.')
        except Exception as exc:
            logger.warning('Failed to load NeMo model: %s', exc)
        return False

    def _try_load_transformers(self, model_name: str) -> bool:
        """Attempt to load the model using Hugging Face Transformers."""
        try:
            from transformers import AutoProcessor, AutoModelForSpeechSeq2Seq
            import torch

            logger.info(
                'Loading IndicConformer model via Transformers: %s', model_name
            )
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
            dtype = torch.float16 if torch.cuda.is_available() else torch.float32

            self._processor = AutoProcessor.from_pretrained(model_name)
            self._model = AutoModelForSpeechSeq2Seq.from_pretrained(
                model_name,
                torch_dtype=dtype,
            ).to(device)
            self._backend = 'transformers'
            self._device = device
            logger.info('Transformers model loaded successfully on %s.', device)
            return True
        except ImportError:
            logger.info('Transformers not installed, trying next backend.')
        except Exception as exc:
            logger.warning('Failed to load Transformers model: %s', exc)
        return False

    def _try_load_whisper(self, model_name: str) -> bool:
        """
        Load OpenAI Whisper via Hugging Face Transformers. Whisper is
        multilingual (Hindi, Telugu, Tamil, Kannada, Marathi, English, ...)
        and the small/tiny variants are not gated, so it always works.
        """
        try:
            from transformers import (
                AutoProcessor,
                AutoModelForSpeechSeq2Seq,
            )
            import torch

            logger.info('Loading Whisper model via Transformers: %s', model_name)
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
            dtype = (
                torch.float16 if torch.cuda.is_available() else torch.float32
            )

            self._processor = AutoProcessor.from_pretrained(model_name)
            self._model = AutoModelForSpeechSeq2Seq.from_pretrained(
                model_name, torch_dtype=dtype,
            ).to(device)
            self._model.eval()
            self._backend = 'whisper'
            self._whisper_model_id = model_name
            self._device = device
            logger.info('Whisper model loaded successfully on %s.', device)
            return True
        except ImportError:
            logger.info('Transformers not installed; cannot load Whisper.')
        except Exception as exc:
            logger.error('Failed to load Whisper model: %s', exc)
        return False

    # ------------------------------------------------------------------
    # Audio helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _read_audio_bytes(audio_data: bytes, file_extension: str) -> np.ndarray:
        """
        Read raw audio bytes into a numpy float32 array at TARGET_SAMPLE_RATE
        (mono). Tries the native WAV reader first, then ffmpeg for any
        compressed container, and finally soundfile / pydub as a backup.
        """
        if not audio_data:
            raise ValueError('Empty audio payload.')

        # Native WAV path: cheapest and dependency-free.
        if file_extension in ('.wav', '.wave'):
            try:
                return STTEngine._read_wav(audio_data)
            except (wave.Error, EOFError) as exc:
                logger.info(
                    'WAV header parse failed (%s); falling back to ffmpeg.', exc
                )

        # ffmpeg pipe path: handles webm/opus, mp3, ogg, m4a, flac, etc.
        if _FFMPEG_EXE:
            try:
                return _ffmpeg_decode_to_pcm16(audio_data, TARGET_SAMPLE_RATE)
            except Exception as exc:
                logger.warning(
                    'ffmpeg decode failed for %s: %s', file_extension, exc
                )

        # soundfile fallback (libsndfile): supports WAV, FLAC, OGG, OPUS.
        try:
            import soundfile as sf
            from scipy.signal import resample

            data, sr = sf.read(io.BytesIO(audio_data), dtype='float32')
            if data.ndim > 1:
                data = data.mean(axis=1)
            if sr != TARGET_SAMPLE_RATE:
                num_samples = max(1, int(len(data) * TARGET_SAMPLE_RATE / sr))
                data = resample(data, num_samples).astype(np.float32)
            return data
        except Exception as sf_exc:
            logger.info('soundfile fallback failed: %s', sf_exc)

        # pydub fallback (still needs ffmpeg under the hood, but try anyway).
        try:
            from pydub import AudioSegment

            fmt = {
                '.mp3': 'mp3',
                '.webm': 'webm',
                '.ogg': 'ogg',
                '.m4a': 'm4a',
                '.flac': 'flac',
            }.get(file_extension)

            kwargs = {'format': fmt} if fmt else {}
            segment = AudioSegment.from_file(io.BytesIO(audio_data), **kwargs)
            segment = segment.set_frame_rate(TARGET_SAMPLE_RATE).set_channels(1)
            raw = np.array(segment.get_array_of_samples(), dtype=np.float32)
            raw /= float(np.iinfo(segment.array_type).max)
            return raw
        except Exception as pd_exc:
            raise ValueError(
                f'Cannot decode audio with extension {file_extension}: '
                f'{pd_exc}'
            ) from pd_exc

    @staticmethod
    def _read_wav(audio_data: bytes) -> np.ndarray:
        """Read WAV bytes and return float32 numpy array at 16 kHz mono."""
        from scipy.signal import resample as scipy_resample

        with wave.open(io.BytesIO(audio_data), 'rb') as wf:
            n_channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            n_frames = wf.getnframes()
            raw_bytes = wf.readframes(n_frames)

        if not raw_bytes or n_frames == 0:
            return np.zeros(0, dtype=np.float32)

        # WAV uses unsigned 8-bit but signed 16/32-bit PCM samples.
        if sampwidth == 1:
            audio = np.frombuffer(raw_bytes, dtype=np.uint8).astype(np.float32)
            audio = (audio - 128.0) / 128.0
        else:
            dtype_map = {2: np.int16, 4: np.int32}
            dtype = dtype_map.get(sampwidth, np.int16)
            audio = np.frombuffer(raw_bytes, dtype=dtype).astype(np.float32)
            audio /= float(np.iinfo(dtype).max)

        if n_channels > 1:
            audio = audio.reshape(-1, n_channels).mean(axis=1)

        if framerate != TARGET_SAMPLE_RATE and audio.size > 0:
            num_samples = max(1, int(len(audio) * TARGET_SAMPLE_RATE / framerate))
            audio = scipy_resample(audio, num_samples).astype(np.float32)

        return audio

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def transcribe(self, audio_data: bytes, language: str = 'hi',
                   file_extension: str = '.wav') -> tuple:
        """
        Transcribe audio data.

        Args:
            audio_data: Raw bytes of the audio file.
            language: Language code (e.g. 'hi', 'en', 'te').
            file_extension: File extension including dot (e.g. '.wav').

        Returns:
            Tuple of (transcribed_text: str, confidence: float).
        """
        if self._backend is None:
            raise RuntimeError(
                'No STT backend is available. Please install one of: '
                'nemo_toolkit or transformers.'
            )

        dispatch = {
            'nemo': self._transcribe_nemo,
            'transformers': self._transcribe_transformers,
            'whisper': self._transcribe_whisper,
        }

        handler = dispatch.get(self._backend)
        if handler is None:
            raise RuntimeError(f'Unknown backend: {self._backend}')

        return handler(audio_data, language, file_extension)

    def _transcribe_nemo(self, audio_data: bytes, language: str,
                         file_extension: str) -> tuple:
        """Transcribe using the NeMo IndicConformer model."""
        from django.conf import settings

        audio_array = self._read_audio_bytes(audio_data, file_extension)
        lang_info = settings.LANGUAGE_CODES.get(language, {})
        nemo_lang = lang_info.get('nemo_code', 'hi')

        # NeMo expects a file path; write to a temporary 16 kHz mono WAV file.
        import soundfile as sf
        tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        tmp.close()
        tmp_path = tmp.name
        sf.write(tmp_path, audio_array, TARGET_SAMPLE_RATE, subtype='PCM_16')

        try:
            try:
                self._model.cur_decoder = 'rnnt'
            except Exception:
                pass

            try:
                transcriptions = self._model.transcribe(
                    [tmp_path], batch_size=1, language_id=nemo_lang
                )
            except TypeError:
                transcriptions = self._model.transcribe(
                    [tmp_path], batch_size=1
                )

            if isinstance(transcriptions, (list, tuple)):
                first = transcriptions[0] if transcriptions else ''
                if isinstance(first, (list, tuple)):
                    first = first[0] if first else ''
                text = first if isinstance(first, str) else str(first)
            else:
                text = str(transcriptions)

            confidence = 0.85  # NeMo does not always expose a confidence score
            return text.strip(), confidence
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def _transcribe_transformers(self, audio_data: bytes, language: str,
                                 file_extension: str) -> tuple:
        """Transcribe using Hugging Face Transformers."""
        import torch
        from django.conf import settings

        audio_array = self._read_audio_bytes(audio_data, file_extension)
        inputs = self._processor(
            audio_array,
            sampling_rate=TARGET_SAMPLE_RATE,
            return_tensors='pt',
        )
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        generate_kwargs = {}
        lang_info = settings.LANGUAGE_CODES.get(language, {})
        nemo_lang = lang_info.get('nemo_code')
        if nemo_lang and hasattr(self._processor, 'get_decoder_prompt_ids'):
            try:
                forced = self._processor.get_decoder_prompt_ids(
                    language=nemo_lang, task='transcribe'
                )
                generate_kwargs['forced_decoder_ids'] = forced
            except Exception:
                pass

        with torch.no_grad():
            generated_ids = self._model.generate(**inputs, **generate_kwargs)

        text = self._processor.batch_decode(
            generated_ids, skip_special_tokens=True
        )[0]

        confidence = 0.80
        return text.strip(), confidence

    def _transcribe_whisper(self, audio_data: bytes, language: str,
                             file_extension: str) -> tuple:
        """Transcribe using OpenAI Whisper via Hugging Face Transformers."""
        import torch
        from django.conf import settings

        audio_array = self._read_audio_bytes(audio_data, file_extension)
        if audio_array.size == 0:
            return '', 0.0

        # Whisper requires 16 kHz mono float32 input.
        inputs = self._processor(
            audio_array,
            sampling_rate=TARGET_SAMPLE_RATE,
            return_tensors='pt',
        )
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        lang_info = settings.LANGUAGE_CODES.get(language, {})
        whisper_lang = lang_info.get('whisper_code') or lang_info.get(
            'nemo_code'
        )

        generate_kwargs = {'task': 'transcribe', 'max_new_tokens': 256}
        if whisper_lang:
            generate_kwargs['language'] = whisper_lang

        try:
            with torch.no_grad():
                generated_ids = self._model.generate(
                    **inputs, **generate_kwargs
                )
        except Exception as exc:
            # Older transformers versions reject `language` / `task` kwargs.
            logger.info(
                'Whisper generate retry without lang kwargs (%s).', exc
            )
            generate_kwargs.pop('language', None)
            generate_kwargs.pop('task', None)
            with torch.no_grad():
                generated_ids = self._model.generate(
                    **inputs, **generate_kwargs
                )

        text = self._processor.batch_decode(
            generated_ids, skip_special_tokens=True
        )[0]

        confidence = 0.85
        return text.strip(), confidence

    @property
    def backend_name(self) -> str:
        """Return the name of the active backend."""
        return self._backend or 'none'

    @property
    def is_available(self) -> bool:
        """Return whether any STT backend is loaded."""
        return self._backend is not None
