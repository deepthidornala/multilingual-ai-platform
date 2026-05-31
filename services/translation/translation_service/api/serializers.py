"""
Serializers for the translation API.
"""

from rest_framework import serializers
from django.conf import settings


class TranslationSerializer(serializers.Serializer):
    """Serializer for single text translation requests and responses."""
    text = serializers.CharField(
        max_length=5000,
        help_text='The text to translate.',
    )
    source_language = serializers.ChoiceField(
        choices=[(k, k.title()) for k in settings.LANGUAGE_CODES.keys()],
        help_text='Source language name.',
    )
    target_language = serializers.ChoiceField(
        choices=[(k, k.title()) for k in settings.LANGUAGE_CODES.keys()],
        help_text='Target language name.',
    )
    translated_text = serializers.CharField(
        read_only=True,
        help_text='The translated text (returned in response).',
    )

    def validate(self, data):
        if data['source_language'] == data['target_language']:
            raise serializers.ValidationError(
                'Source and target languages must be different.'
            )
        return data


class BatchTranslationItemSerializer(serializers.Serializer):
    """Serializer for a single item within a batch translation request."""
    text = serializers.CharField(max_length=5000)
    source_language = serializers.ChoiceField(
        choices=[(k, k.title()) for k in settings.LANGUAGE_CODES.keys()],
    )
    target_language = serializers.ChoiceField(
        choices=[(k, k.title()) for k in settings.LANGUAGE_CODES.keys()],
    )

    def validate(self, data):
        if data['source_language'] == data['target_language']:
            raise serializers.ValidationError(
                'Source and target languages must be different.'
            )
        return data


class BatchTranslationSerializer(serializers.Serializer):
    """Serializer for batch translation requests."""
    translations = BatchTranslationItemSerializer(many=True, min_length=1, max_length=50)


class KeywordExtractionSerializer(serializers.Serializer):
    """Serializer for keyword extraction requests and responses."""
    text = serializers.CharField(
        max_length=5000,
        help_text='The text to extract keywords from.',
    )
    source_language = serializers.ChoiceField(
        choices=[(k, k.title()) for k in settings.LANGUAGE_CODES.keys()],
        help_text='Language of the input text.',
    )
    keywords = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
        help_text='Extracted keywords (returned in response).',
    )
