
import io
import logging

from django.http import FileResponse, StreamingHttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import SynthesisSerializer, VoiceListSerializer
from .tts_engine import TTSEngine

logger = logging.getLogger(__name__)

_MIME_EXTENSIONS = {
    'audio/wav': 'wav',
    'audio/mpeg': 'mp3',
    'audio/ogg': 'ogg',
}


def _extension_for(mime_type: str) -> str:
    return _MIME_EXTENSIONS.get(mime_type, 'wav')


class SynthesizeView(APIView):
    """
    POST /api/synthesize/

    Accepts JSON with text, language, and optional speed.
    Returns an audio file (WAV when MMS-TTS or pyttsx3 is used,
    MP3 when the gTTS fallback is used).
    """

    def post(self, request):
        serializer = SynthesisSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid request', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        text = serializer.validated_data['text']
        language = serializer.validated_data['language']
        speed = serializer.validated_data.get('speed', 1.0)

        try:
            engine = TTSEngine()
            audio_bytes, mime_type, backend = engine.synthesize(
                text, language, speed
            )
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.exception("Synthesis failed")
            return Response(
                {'error': 'Speech synthesis failed', 'details': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        ext = _extension_for(mime_type)
        filename = f'synthesis_{language}.{ext}'
        audio_file = io.BytesIO(audio_bytes)
        audio_file.seek(0)

        response = FileResponse(
            audio_file,
            content_type=mime_type,
            filename=filename,
        )
        response['Content-Length'] = len(audio_bytes)
        response['Content-Disposition'] = (
            f'attachment; filename="{filename}"'
        )
        response['X-TTS-Backend'] = backend
        return response


class VoiceListView(APIView):
    """
    GET /api/voices/

    Returns the list of available voices and languages.
    """

    def get(self, request):
        engine = TTSEngine()
        voices = engine.get_available_voices()
        data = {'voices': voices, 'count': len(voices)}

        serializer = VoiceListSerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StreamSynthesizeView(APIView):
    """
    POST /api/synthesize/stream/

    Accepts JSON with text, language, and optional speed.
    Returns a streaming audio response.
    """

    CHUNK_SIZE = 4096

    def post(self, request):
        serializer = SynthesisSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid request', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        text = serializer.validated_data['text']
        language = serializer.validated_data['language']
        speed = serializer.validated_data.get('speed', 1.0)

        try:
            engine = TTSEngine()
            audio_bytes, mime_type, backend = engine.synthesize(
                text, language, speed
            )
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.exception("Streaming synthesis failed")
            return Response(
                {'error': 'Speech synthesis failed', 'details': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        def audio_chunk_generator(data, chunk_size):
            offset = 0
            while offset < len(data):
                yield data[offset:offset + chunk_size]
                offset += chunk_size

        ext = _extension_for(mime_type)
        filename = f'stream_{language}.{ext}'
        response = StreamingHttpResponse(
            audio_chunk_generator(audio_bytes, self.CHUNK_SIZE),
            content_type=mime_type,
        )
        response['Content-Length'] = len(audio_bytes)
        response['Content-Disposition'] = (
            f'attachment; filename="{filename}"'
        )
        response['Cache-Control'] = 'no-cache'
        response['X-TTS-Backend'] = backend
        return response
