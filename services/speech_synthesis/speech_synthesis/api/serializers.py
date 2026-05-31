"""
Serializers for the speech synthesis API.
"""
from rest_framework import serializers
from django.conf import settings


class SynthesisSerializer(serializers.Serializer):
    """Serializer for text-to-speech synthesis requests."""
    text = serializers.CharField(
        max_length=5000,
        help_text='The text to convert to speech.',
    )
    language = serializers.ChoiceField(
        choices=[(lang, lang.title()) for lang in settings.MMS_TTS_MODELS.keys()],
        help_text='Target language for speech synthesis.',
    )
    speed = serializers.FloatField(
        default=1.0,
        min_value=0.25,
        max_value=4.0,
        required=False,
        help_text='Playback speed multiplier (0.25 - 4.0). Default is 1.0.',
    )


class VoiceSerializer(serializers.Serializer):
    """Serializer for a single voice entry."""
    language = serializers.CharField()
    model_id = serializers.CharField()
    display_name = serializers.CharField()


class VoiceListSerializer(serializers.Serializer):
    """Serializer for the list of available voices."""
    voices = VoiceSerializer(many=True)
    count = serializers.IntegerField()
