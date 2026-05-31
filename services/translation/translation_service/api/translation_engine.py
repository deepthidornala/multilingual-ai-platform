"""
Translation engine.

Tries backends in this order:
  1. IndicTrans2 (ai4bharat) via Hugging Face Transformers — best Indic quality.
  2. deep_translator.GoogleTranslator — uses Google Translate's free web
     endpoint (no API key) and produces real translations for every supported
     pair.
  3. A small built-in dictionary for the most common phrases (last resort
     when there is no network and no model).
"""

import logging
import re
import threading

from django.conf import settings

logger = logging.getLogger(__name__)

# ISO-639-1 codes used by deep_translator / Google Translate.
GOOGLE_LANG_CODES = {
    'english': 'en',
    'hindi': 'hi',
    'telugu': 'te',
    'kannada': 'kn',
    'tamil': 'ta',
    'marathi': 'mr',
}

# Common English stop words for keyword extraction
STOP_WORDS = frozenset({
    'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you',
    "you're", "you've", "you'll", "you'd", 'your', 'yours', 'yourself',
    'yourselves', 'he', 'him', 'his', 'himself', 'she', "she's", 'her',
    'hers', 'herself', 'it', "it's", 'its', 'itself', 'they', 'them',
    'their', 'theirs', 'themselves', 'what', 'which', 'who', 'whom',
    'this', 'that', "that'll", 'these', 'those', 'am', 'is', 'are',
    'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having',
    'do', 'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if',
    'or', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 'for',
    'with', 'about', 'against', 'between', 'through', 'during', 'before',
    'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out',
    'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once',
    'here', 'there', 'when', 'where', 'why', 'how', 'all', 'both',
    'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor',
    'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't',
    'can', 'will', 'just', 'don', "don't", 'should', "should've", 'now',
    'd', 'll', 'm', 'o', 're', 've', 'y', 'ain', 'aren', "aren't",
    'couldn', "couldn't", 'didn', "didn't", 'doesn', "doesn't", 'hadn',
    "hadn't", 'hasn', "hasn't", 'haven', "haven't", 'isn', "isn't",
    'ma', 'mightn', "mightn't", 'mustn', "mustn't", 'needn', "needn't",
    'shan', "shan't", 'shouldn', "shouldn't", 'wasn', "wasn't", 'weren',
    "weren't", 'won', "won't", 'wouldn', "wouldn't",
})

# Fallback dictionary with common phrases for demonstration purposes
MOCK_TRANSLATIONS = {
    ('english', 'hindi'): {
        'hello': '\u0928\u092e\u0938\u094d\u0924\u0947',
        'thank you': '\u0927\u0928\u094d\u092f\u0935\u093e\u0926',
        'good morning': '\u0936\u0941\u092d \u092a\u094d\u0930\u092d\u093e\u0924',
        'how are you': '\u0906\u092a \u0915\u0948\u0938\u0947 \u0939\u0948\u0902',
        'welcome': '\u0938\u094d\u0935\u093e\u0917\u0924',
        'goodbye': '\u0905\u0932\u0935\u093f\u0926\u093e',
        'yes': '\u0939\u093e\u0901',
        'no': '\u0928\u0939\u0940\u0902',
        'please': '\u0915\u0943\u092a\u092f\u093e',
        'water': '\u092a\u093e\u0928\u0940',
        'food': '\u0916\u093e\u0928\u093e',
        'help': '\u092e\u0926\u0926',
    },
    ('english', 'telugu'): {
        'hello': '\u0c28\u0c2e\u0c38\u0c4d\u0c15\u0c3e\u0c30\u0c02',
        'thank you': '\u0c27\u0c28\u0c4d\u0c2f\u0c35\u0c3e\u0c26\u0c3e\u0c32\u0c41',
        'good morning': '\u0c36\u0c41\u0c2d\u0c4b\u0c26\u0c2f\u0c02',
        'how are you': '\u0c2e\u0c40\u0c30\u0c41 \u0c0e\u0c32\u0c3e \u0c09\u0c28\u0c4d\u0c28\u0c3e\u0c30\u0c41',
        'welcome': '\u0c38\u0c4d\u0c35\u0c3e\u0c17\u0c24\u0c02',
        'goodbye': '\u0c35\u0c40\u0c21\u0c4d\u0c15\u0c4b\u0c32\u0c41',
        'yes': '\u0c05\u0c35\u0c41\u0c28\u0c41',
        'no': '\u0c15\u0c3e\u0c26\u0c41',
        'please': '\u0c26\u0c2f\u0c1a\u0c47\u0c38\u0c3f',
        'water': '\u0c28\u0c40\u0c33\u0c4d\u0c33\u0c41',
        'food': '\u0c06\u0c39\u0c3e\u0c30\u0c02',
        'help': '\u0c38\u0c39\u0c3e\u0c2f\u0c02',
    },
    ('english', 'kannada'): {
        'hello': '\u0ca8\u0cae\u0cb8\u0ccd\u0c95\u0cbe\u0cb0',
        'thank you': '\u0ca7\u0ca8\u0ccd\u0caf\u0cb5\u0cbe\u0ca6\u0c97\u0cb3\u0cc1',
        'good morning': '\u0cb6\u0cc1\u0cad\u0cca\u0ca6\u0caf',
        'welcome': '\u0cb8\u0ccd\u0cb5\u0cbe\u0c97\u0ca4',
        'yes': '\u0cb9\u0ccc\u0ca6\u0cc1',
        'no': '\u0c87\u0cb2\u0ccd\u0cb2',
        'water': '\u0ca8\u0cc0\u0cb0\u0cc1',
        'food': '\u0c86\u0cb9\u0cbe\u0cb0',
        'help': '\u0cb8\u0cb9\u0cbe\u0caf',
    },
    ('english', 'tamil'): {
        'hello': '\u0bb5\u0ba3\u0b95\u0bcd\u0b95\u0bae\u0bcd',
        'thank you': '\u0ba8\u0ba9\u0bcd\u0bb1\u0bbf',
        'good morning': '\u0b95\u0bbe\u0bb2\u0bc8 \u0bb5\u0ba3\u0b95\u0bcd\u0b95\u0bae\u0bcd',
        'welcome': '\u0bb5\u0bb0\u0bb5\u0bc7\u0bb1\u0bcd\u0baa\u0bc1',
        'yes': '\u0b86\u0bae\u0bcd',
        'no': '\u0b87\u0bb2\u0bcd\u0bb2\u0bc8',
        'water': '\u0ba4\u0ba3\u0bcd\u0ba3\u0bc0\u0bb0\u0bcd',
        'food': '\u0b89\u0ba3\u0bb5\u0bc1',
        'help': '\u0b89\u0ba4\u0bb5\u0bbf',
    },
    ('english', 'marathi'): {
        'hello': '\u0928\u092e\u0938\u094d\u0915\u093e\u0930',
        'thank you': '\u0927\u0928\u094d\u092f\u0935\u093e\u0926',
        'good morning': '\u0936\u0941\u092d \u0938\u0915\u093e\u0933',
        'welcome': '\u0938\u094d\u0935\u093e\u0917\u0924',
        'yes': '\u0939\u094b',
        'no': '\u0928\u093e\u0939\u0940',
        'water': '\u092a\u093e\u0923\u0940',
        'food': '\u0905\u0928\u094d\u0928',
        'help': '\u092e\u0926\u0924',
    },
}


class TranslationEngine:
    """
    Singleton translation engine that uses IndicTrans2 when available,
    falling back to dictionary-based mock translation otherwise.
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
        self.model = None
        self.tokenizer = None
        self.backend = 'mock'
        self.language_codes = settings.LANGUAGE_CODES
        self._google_available = self._probe_deep_translator()
        self._load_model()

    def _probe_deep_translator(self) -> bool:
        """Return True if deep_translator is importable."""
        try:
            from deep_translator import GoogleTranslator  # noqa: F401
            logger.info('deep_translator is available.')
            return True
        except ImportError:
            logger.info(
                'deep_translator not installed; install it for live translation.'
            )
            return False

    def _load_model(self):
        """Attempt to load IndicTrans2; fall back to deep_translator/mock."""
        try:
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            model_name = 'ai4bharat/indictrans2-en-indic-1B'
            logger.info('Loading IndicTrans2 model: %s', model_name)

            self.tokenizer = AutoTokenizer.from_pretrained(
                model_name, trust_remote_code=True
            )
            self.model = AutoModelForSeq2SeqLM.from_pretrained(
                model_name, trust_remote_code=True
            )
            self.backend = 'indictrans2'
            logger.info('IndicTrans2 model loaded successfully.')
        except Exception as exc:
            logger.warning(
                'Failed to load IndicTrans2 model: %s', exc,
            )
            self.backend = 'google' if self._google_available else 'mock'
            logger.info('Translation backend selected: %s', self.backend)

    def get_supported_languages(self):
        """Return a dictionary of supported language names to their codes."""
        return dict(self.language_codes)

    def translate(self, text, source_language, target_language):
        """
        Translate text from source_language to target_language.

        Args:
            text: The text to translate.
            source_language: Source language name (e.g. 'english').
            target_language: Target language name (e.g. 'hindi').

        Returns:
            The translated text string.

        Raises:
            ValueError: If a language is not supported.
        """
        if text is None:
            return ''
        text = str(text).strip()
        if not text:
            return ''

        src = source_language.lower()
        tgt = target_language.lower()

        if src not in self.language_codes:
            raise ValueError(f'Unsupported source language: {source_language}')
        if tgt not in self.language_codes:
            raise ValueError(f'Unsupported target language: {target_language}')
        if src == tgt:
            return text

        if self.backend == 'indictrans2':
            try:
                return self._model_translate(text, src, tgt)
            except Exception as exc:
                logger.warning(
                    'IndicTrans2 translate failed (%s); trying Google.', exc
                )

        if self._google_available:
            try:
                return self._google_translate(text, src, tgt)
            except Exception as exc:
                logger.warning(
                    'Google translate failed (%s); using dictionary.', exc
                )

        return self._mock_translate(text, src, tgt)

    def _google_translate(self, text, src, tgt):
        """Translate using deep_translator's GoogleTranslator backend."""
        from deep_translator import GoogleTranslator

        src_code = GOOGLE_LANG_CODES.get(src)
        tgt_code = GOOGLE_LANG_CODES.get(tgt)
        if not src_code or not tgt_code:
            raise ValueError(
                f'No Google code mapping for {src} -> {tgt}'
            )

        # Google has a ~5000 char per-call limit; chunk on sentence boundaries.
        chunks = self._split_for_translation(text, max_chars=4500)
        translator = GoogleTranslator(source=src_code, target=tgt_code)
        translated_chunks = [translator.translate(chunk) or '' for chunk in chunks]
        return ' '.join(s.strip() for s in translated_chunks if s).strip()

    @staticmethod
    def _split_for_translation(text: str, max_chars: int = 4500) -> list:
        if len(text) <= max_chars:
            return [text]
        # Split on sentence terminators while preserving them.
        sentences = re.split(r'(?<=[.!?\u0964])\s+', text)
        chunks, current = [], ''
        for sentence in sentences:
            if not sentence:
                continue
            if len(current) + len(sentence) + 1 > max_chars:
                if current:
                    chunks.append(current)
                current = sentence
            else:
                current = f'{current} {sentence}'.strip()
        if current:
            chunks.append(current)
        return chunks or [text]

    def _model_translate(self, text, src, tgt):
        """Translate using the loaded IndicTrans2 model."""
        try:
            src_code = self.language_codes[src]
            tgt_code = self.language_codes[tgt]

            input_text = f'{src_code} {tgt_code} {text}'
            inputs = self.tokenizer(input_text, return_tensors='pt', padding=True)
            output_ids = self.model.generate(
                **inputs,
                max_length=256,
                num_beams=5,
                early_stopping=True,
            )
            translated = self.tokenizer.decode(
                output_ids[0], skip_special_tokens=True
            )
            return translated
        except Exception as exc:
            logger.error('Model translation failed: %s. Falling back to mock.', exc)
            return self._mock_translate(text, src, tgt)

    def _mock_translate(self, text, src, tgt):
        """
        Fallback dictionary-based translation. Looks up the normalized input
        in the mock dictionary; returns a tagged placeholder if not found.
        """
        normalized = text.strip().lower()
        pair = (src, tgt)
        reverse_pair = (tgt, src)

        # Direct lookup
        if pair in MOCK_TRANSLATIONS:
            dictionary = MOCK_TRANSLATIONS[pair]
            if normalized in dictionary:
                return dictionary[normalized]

        # Reverse lookup
        if reverse_pair in MOCK_TRANSLATIONS:
            dictionary = MOCK_TRANSLATIONS[reverse_pair]
            for key, value in dictionary.items():
                if normalized == value.lower() or normalized == key:
                    if normalized == value.lower():
                        return key
                    return value

        # If both are non-English, try English as a pivot
        if src != 'english' and tgt != 'english':
            try:
                english_text = self._mock_translate(text, src, 'english')
                if not english_text.startswith('['):
                    return self._mock_translate(english_text, 'english', tgt)
            except Exception:
                pass

        tgt_code = self.language_codes[tgt]
        return f'[{tgt_code}] {text}'

    def extract_keywords(self, text, source_language='english'):
        """
        Extract keywords (nouns, verbs, significant words) from text using
        simple NLP: tokenize, lowercase, remove stop words and short tokens.

        Args:
            text: Input text to extract keywords from.
            source_language: Language of the input text.

        Returns:
            A list of keyword strings.
        """
        # Tokenize: split on non-alphanumeric characters
        tokens = re.findall(r'[a-zA-Z\u0900-\u097F\u0C00-\u0C7F'
                            r'\u0B80-\u0BFF\u0C80-\u0CFF]+', text)

        if source_language.lower() == 'english':
            keywords = []
            seen = set()
            for token in tokens:
                lower = token.lower()
                if lower not in STOP_WORDS and len(lower) > 2 and lower not in seen:
                    seen.add(lower)
                    keywords.append(lower)
            return keywords

        # For non-English languages, return unique tokens longer than 1 character
        keywords = []
        seen = set()
        for token in tokens:
            if len(token) > 1 and token not in seen:
                seen.add(token)
                keywords.append(token)
        return keywords
