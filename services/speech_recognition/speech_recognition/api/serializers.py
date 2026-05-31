"""Serializers for speech recognition API."""

from rest_framework import serializers
from django.conf import settings


class TranscriptionSerializer(serializers.Serializer):
    """Serializer for audio file transcription requests and responses."""

    # Request fields
    audio = serializers.FileField(
        required=True,
        help_text='Audio file to transcribe (WAV, MP3, or WebM format).',
    )
    language = serializers.ChoiceField(
        choices=[(code, info['name']) for code, info in settings.LANGUAGE_CODES.items()],
        default='hindi',
        required=False,
        help_text='Language code for transcription.',
    )

    # Response fields (read-only)
    transcribed_text = serializers.CharField(
        read_only=True,
        help_text='The transcribed text output.',
    )
    confidence = serializers.FloatField(
        read_only=True,
        help_text='Confidence score of the transcription (0.0 to 1.0).',
    )

    def validate_audio(self, value):
        """Validate the uploaded audio file."""
        max_size = settings.DATA_UPLOAD_MAX_MEMORY_SIZE
        if value.size > max_size:
            raise serializers.ValidationError(
                f'Audio file too large. Maximum size is {max_size // (1024 * 1024)}MB.'
            )

        allowed_types = [
            'audio/wav', 'audio/x-wav', 'audio/wave',
            'audio/mp3', 'audio/mpeg',
            'audio/webm', 'audio/ogg',
            'application/octet-stream',
        ]
        content_type = getattr(value, 'content_type', 'application/octet-stream')
        if content_type not in allowed_types:
            allowed_extensions = ['wav', 'mp3', 'webm', 'ogg']
            ext = value.name.rsplit('.', 1)[-1].lower() if '.' in value.name else ''
            if ext not in allowed_extensions:
                raise serializers.ValidationError(
                    f'Unsupported audio format: {content_type}. '
                    f'Supported formats: WAV, MP3, WebM, OGG.'
                )

        return value


class StreamTranscriptionSerializer(serializers.Serializer):
    """Serializer for streaming/chunked audio transcription."""

    # Request fields
    audio_chunk = serializers.FileField(
        required=True,
        help_text='Audio chunk for streaming transcription.',
    )
    language = serializers.ChoiceField(
        choices=[(code, info['name']) for code, info in settings.LANGUAGE_CODES.items()],
        default='hindi',
        required=False,
        help_text='Language code for transcription.',
    )
    session_id = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        help_text='Session ID for maintaining streaming context.',
    )
    is_final = serializers.BooleanField(
        default=False,
        required=False,
        help_text='Whether this is the final chunk in the stream.',
    )

    # Response fields (read-only)
    partial_text = serializers.CharField(
        read_only=True,
        help_text='Partial transcription of the audio chunk.',
    )
    transcribed_text = serializers.CharField(
        read_only=True,
        help_text='Full transcribed text (populated when is_final=True).',
    )
    confidence = serializers.FloatField(
        read_only=True,
        help_text='Confidence score of the transcription (0.0 to 1.0).',
    )

    def validate_audio_chunk(self, value):
        """Validate the audio chunk."""
        max_chunk_size = 10 * 1024 * 1024  # 10MB per chunk
        if value.size > max_chunk_size:
            raise serializers.ValidationError(
                f'Audio chunk too large. Maximum chunk size is '
                f'{max_chunk_size // (1024 * 1024)}MB.'
            )
        return value
