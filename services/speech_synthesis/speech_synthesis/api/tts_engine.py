
import io
import struct
import logging
import threading
import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)


class TTSEngine:
    """
    Singleton text-to-speech engine.

    Loads facebook/mms-tts models via HuggingFace transformers and caches them.
    Falls back to pyttsx3 or gTTS when model loading fails.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._models = {}
        self._tokenizers = {}
        self._model_lock = threading.Lock()
        self._fallback_mode = False
        self._sample_rate = 16000
        self._device = 'cpu'

        # Try to import transformers at init time to detect availability
        try:
            import torch
            from transformers import VitsModel, AutoTokenizer  # noqa: F401
            self._device = 'cuda' if torch.cuda.is_available() else 'cpu'
            logger.info(
                "Transformers/torch available for MMS-TTS models on %s.",
                self._device,
            )
        except ImportError:
            logger.warning(
                "transformers or torch not installed. "
                "Will use fallback TTS engine."
            )
            self._fallback_mode = True

    def _load_model(self, language: str):
        """Load and cache an MMS-TTS model for the given language."""
        if language in self._models:
            return self._models[language], self._tokenizers[language]

        model_id = settings.MMS_TTS_MODELS.get(language)
        if not model_id:
            raise ValueError(f"Unsupported language: {language}")

        with self._model_lock:
            # Double-check after acquiring lock
            if language in self._models:
                return self._models[language], self._tokenizers[language]

            try:
                from transformers import VitsModel, AutoTokenizer

                logger.info("Loading MMS-TTS model: %s", model_id)
                tokenizer = AutoTokenizer.from_pretrained(model_id)
                model = VitsModel.from_pretrained(model_id).to(self._device)
                model.eval()

                self._models[language] = model
                self._tokenizers[language] = tokenizer
                logger.info("Successfully loaded model for %s", language)
                return model, tokenizer
            except Exception as e:
                logger.error(
                    "Failed to load model %s for %s: %s", model_id, language, e
                )
                raise

    def synthesize(self, text: str, language: str,
                   speed: float = 1.0) -> tuple:
        """
        Synthesize speech from text.

        Args:
            text: The input text to synthesize.
            language: The target language key.
            speed: Playback speed multiplier.

        Returns:
            Tuple of (audio_bytes, mime_type, backend_name).
        """
        text = (text or '').strip()
        if not text:
            raise ValueError("Input text must not be empty.")

        if self._fallback_mode:
            return self._fallback_synthesize(text, language, speed)

        try:
            audio = self._mms_synthesize(text, language, speed)
            return audio, 'audio/wav', 'mms-tts'
        except Exception as e:
            logger.warning(
                "MMS synthesis failed for '%s' (%s), using fallback: %s",
                language, text[:50], e,
            )
            return self._fallback_synthesize(text, language, speed)

    def _mms_synthesize(self, text: str, language: str, speed: float) -> bytes:
        """Synthesize using facebook/mms-tts models."""
        import torch

        model, tokenizer = self._load_model(language)
        inputs = tokenizer(text, return_tensors="pt")
        inputs = {k: v.to(self._device) for k, v in inputs.items()}

        with torch.no_grad():
            output = model(**inputs)

        waveform = output.waveform.squeeze().detach().cpu().numpy()
        if waveform.ndim > 1:
            waveform = waveform.mean(axis=0)
        waveform = waveform.astype(np.float32)

        sample_rate = int(model.config.sampling_rate)
        self._sample_rate = sample_rate

        # Apply speed adjustment by resampling (simple, no pitch preservation).
        if speed and speed != 1.0 and speed > 0:
            original_len = len(waveform)
            new_len = max(1, int(original_len / speed))
            indices = np.linspace(0, original_len - 1, new_len)
            waveform = np.interp(
                indices, np.arange(original_len), waveform
            ).astype(np.float32)

        return self._to_wav_bytes(waveform, sample_rate)

    def _fallback_synthesize(
        self, text: str, language: str, speed: float
    ) -> tuple:
        """Fallback synthesis using pyttsx3 or gTTS."""
        # Try pyttsx3 first (offline)
        try:
            return self._pyttsx3_synthesize(text, speed), 'audio/wav', 'pyttsx3'
        except Exception as e:
            logger.warning("pyttsx3 fallback failed: %s", e)

        # Try gTTS (online, returns MP3)
        try:
            return self._gtts_synthesize(text, language), 'audio/mpeg', 'gtts'
        except Exception as e:
            logger.warning("gTTS fallback failed: %s", e)

        # Last resort: generate a short silent WAV so the caller still
        # gets a valid audio response rather than an error.
        logger.error("All TTS backends failed. Returning silent audio.")
        return self._generate_silent_wav(), 'audio/wav', 'silence'

    def _pyttsx3_synthesize(self, text: str, speed: float) -> bytes:
        """Synthesize using pyttsx3."""
        import pyttsx3
        import tempfile
        import os

        engine = pyttsx3.init()
        try:
            base_rate = int(engine.getProperty('rate'))
            engine.setProperty('rate', max(50, int(base_rate * speed)))
        except Exception:
            pass

        tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        tmp.close()
        tmp_path = tmp.name

        try:
            engine.save_to_file(text, tmp_path)
            engine.runAndWait()
            with open(tmp_path, 'rb') as f:
                return f.read()
        finally:
            try:
                engine.stop()
            except Exception:
                pass
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def _gtts_synthesize(self, text: str, language: str) -> bytes:
        """Synthesize using gTTS (returns MP3 bytes)."""
        from gtts import gTTS

        lang_map = {
            'english': 'en',
            'telugu': 'te',
            'hindi': 'hi',
            'kannada': 'kn',
            'tamil': 'ta',
            'marathi': 'mr',
        }
        gtts_lang = lang_map.get(language, 'en')
        tts = gTTS(text=text, lang=gtts_lang)

        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()

    def _to_wav_bytes(self, waveform: np.ndarray, sample_rate: int) -> bytes:
        """Convert a numpy float32 waveform to WAV file bytes."""
        # Normalize to int16 range
        waveform = np.clip(waveform, -1.0, 1.0)
        int_data = (waveform * 32767).astype(np.int16)
        raw_bytes = int_data.tobytes()

        num_channels = 1
        sample_width = 2  # 16-bit
        byte_rate = sample_rate * num_channels * sample_width
        block_align = num_channels * sample_width
        data_size = len(raw_bytes)

        buf = io.BytesIO()
        # RIFF header
        buf.write(b'RIFF')
        buf.write(struct.pack('<I', 36 + data_size))
        buf.write(b'WAVE')
        # fmt chunk
        buf.write(b'fmt ')
        buf.write(struct.pack('<I', 16))  # chunk size
        buf.write(struct.pack('<H', 1))   # PCM format
        buf.write(struct.pack('<H', num_channels))
        buf.write(struct.pack('<I', sample_rate))
        buf.write(struct.pack('<I', byte_rate))
        buf.write(struct.pack('<H', block_align))
        buf.write(struct.pack('<H', sample_width * 8))
        # data chunk
        buf.write(b'data')
        buf.write(struct.pack('<I', data_size))
        buf.write(raw_bytes)

        return buf.getvalue()

    def _generate_silent_wav(self, duration: float = 0.5) -> bytes:
        """Generate a short silent WAV file."""
        sample_rate = self._sample_rate
        num_samples = int(sample_rate * duration)
        silence = np.zeros(num_samples, dtype=np.float32)
        return self._to_wav_bytes(silence, sample_rate)

    def get_available_voices(self) -> list:
        """Return a list of available voice/language entries."""
        voices = []
        for language, model_id in settings.MMS_TTS_MODELS.items():
            voices.append({
                'language': language,
                'model_id': model_id,
                'display_name': language.title(),
            })
        return voices
