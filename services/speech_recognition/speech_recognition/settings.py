

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-speech-recognition-dev-key-change-in-production'
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'django.contrib.auth',
    'corsheaders',
    'rest_framework',
    'speech_recognition.api',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'speech_recognition.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
            ],
        },
    },
]

WSGI_APPLICATION = 'speech_recognition.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS settings
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# File upload settings
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024  # 50MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024  # 50MB

# REST Framework configuration
REST_FRAMEWORK = {
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.MultiPartParser',
        'rest_framework.parsers.FormParser',
        'rest_framework.parsers.JSONParser',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'EXCEPTION_HANDLER': 'rest_framework.views.exception_handler',
}

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[%(asctime)s] %(levelname)s %(name)s: %(message)s',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'speech_recognition': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# STT Model configuration. STT_MODEL is the (gated) IndicConformer; the
# WHISPER_MODEL is the always-available fallback used when the first model
# is unreachable.
STT_MODEL = os.environ.get(
    'STT_MODEL', 'ai4bharat/indicconformer_stt_hi_hybrid_rnnt_large'
)
WHISPER_MODEL = os.environ.get('WHISPER_MODEL', 'openai/whisper-small')

# Language codes mapping for ASR (keyed by full name to match other services).
# whisper_code values are the Whisper-recognized language names/ids.
LANGUAGE_CODES = {
    'english': {
        'name': 'English', 'nemo_code': 'en', 'whisper_code': 'english',
        'bcp47': 'en-IN',
    },
    'telugu': {
        'name': 'Telugu', 'nemo_code': 'te', 'whisper_code': 'telugu',
        'bcp47': 'te-IN',
    },
    'hindi': {
        'name': 'Hindi', 'nemo_code': 'hi', 'whisper_code': 'hindi',
        'bcp47': 'hi-IN',
    },
    'kannada': {
        'name': 'Kannada', 'nemo_code': 'kn', 'whisper_code': 'kannada',
        'bcp47': 'kn-IN',
    },
    'tamil': {
        'name': 'Tamil', 'nemo_code': 'ta', 'whisper_code': 'tamil',
        'bcp47': 'ta-IN',
    },
    'marathi': {
        'name': 'Marathi', 'nemo_code': 'mr', 'whisper_code': 'marathi',
        'bcp47': 'mr-IN',
    },
}
