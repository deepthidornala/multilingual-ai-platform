

import logging
import os
import uuid

from django.conf import settings
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import StreamTranscriptionSerializer, TranscriptionSerializer
from .stt_engine import STTEngine

logger = logging.getLogger(__name__)


class TranscribeView(APIView):
    """
    POST /api/transcribe/

    Accepts an audio file upload and returns the transcribed text with a
    confidence score.
    """

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = TranscriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid request', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        audio_file = serializer.validated_data['audio']
        language = serializer.validated_data.get('language', 'hindi')

        # Determine file extension
        original_name = getattr(audio_file, 'name', 'audio.wav')
        _, ext = os.path.splitext(original_name)
        ext = ext.lower() if ext else '.wav'

        try:
            audio_bytes = audio_file.read()
        except Exception as exc:
            logger.error('Failed to read uploaded audio file: %s', exc)
            return Response(
                {'error': 'Failed to read audio file.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not audio_bytes:
            return Response(
                {'error': 'Empty audio payload received.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            engine = STTEngine()
            if not engine.is_available:
                return Response(
                    {'error': 'No STT backend is currently available.'},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            text, confidence = engine.transcribe(audio_bytes, language, ext)
        except RuntimeError as exc:
            logger.error('Transcription runtime error: %s', exc)
            return Response(
                {'error': str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except ValueError as exc:
            logger.error('Audio processing error: %s', exc)
            return Response(
                {'error': f'Audio processing error: {exc}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            logger.exception('Unexpected error during transcription.')
            return Response(
                {
                    'error': 'An unexpected error occurred during transcription.',
                    'details': str(exc),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        lang_info = settings.LANGUAGE_CODES.get(language, {})
        return Response(
            {
                'transcribed_text': text,
                'confidence': round(confidence, 4),
                'language': language,
                'language_name': lang_info.get('name', language),
                'backend': engine.backend_name,
            },
            status=status.HTTP_200_OK,
        )


class StreamTranscribeView(APIView):
    """
    POST /api/transcribe/stream/

    Handles chunked audio uploads for streaming transcription.
    WebSocket-ready endpoint: clients send audio chunks with a session ID.
    """

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = StreamTranscriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid request', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        audio_chunk = serializer.validated_data['audio_chunk']
        language = serializer.validated_data.get('language', 'hindi')
        session_id = serializer.validated_data.get('session_id', '')
        is_final = serializer.validated_data.get('is_final', False)

        if not session_id:
            session_id = str(uuid.uuid4())

        original_name = getattr(audio_chunk, 'name', 'chunk.wav')
        _, ext = os.path.splitext(original_name)
        ext = ext.lower() if ext else '.wav'

        try:
            audio_bytes = audio_chunk.read()
        except Exception as exc:
            logger.error('Failed to read audio chunk: %s', exc)
            return Response(
                {'error': 'Failed to read audio chunk.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            engine = STTEngine()
            if not engine.is_available:
                return Response(
                    {'error': 'No STT backend is currently available.'},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            text, confidence = engine.transcribe(audio_bytes, language, ext)
        except RuntimeError as exc:
            logger.error('Stream transcription runtime error: %s', exc)
            return Response(
                {'error': str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except ValueError as exc:
            logger.error('Audio processing error: %s', exc)
            return Response(
                {'error': f'Audio processing error: {exc}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            logger.exception('Unexpected error during stream transcription.')
            return Response(
                {'error': 'An unexpected error occurred during transcription.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        response_data = {
            'session_id': session_id,
            'partial_text': text,
            'confidence': round(confidence, 4),
            'is_final': is_final,
            'language': language,
            'backend': engine.backend_name,
        }

        if is_final:
            response_data['transcribed_text'] = text

        return Response(response_data, status=status.HTTP_200_OK)


class ModelListView(APIView):
    """
    GET /api/models/

    Returns a list of available STT models and supported languages.
    """

    def get(self, request):
        engine = STTEngine()
        languages = [
            {'code': code, **info}
            for code, info in settings.LANGUAGE_CODES.items()
        ]

        models = [
            {
                'id': settings.STT_MODEL,
                'name': 'IndicConformer Multilingual',
                'description': (
                    'ai4bharat IndicConformer model for Indian language '
                    'speech recognition (gated — requires HF access token).'
                ),
                'supported_languages': languages,
                'is_loaded': engine.backend_name in ('nemo', 'transformers'),
            },
            {
                'id': settings.WHISPER_MODEL,
                'name': 'OpenAI Whisper (Transformers)',
                'description': (
                    'OpenAI Whisper multilingual ASR served via Hugging '
                    'Face Transformers. Always available fallback.'
                ),
                'supported_languages': languages,
                'is_loaded': engine.backend_name == 'whisper',
            },
        ]

        return Response(
            {
                'active_backend': engine.backend_name,
                'models': models,
            },
            status=status.HTTP_200_OK,
        )
