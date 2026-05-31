"""
API views for the translation service.
"""

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    TranslationSerializer,
    BatchTranslationSerializer,
    KeywordExtractionSerializer,
)
from .translation_engine import TranslationEngine

logger = logging.getLogger(__name__)


class TranslateView(APIView):
    """POST /api/translate/ - Translate a single text."""

    def post(self, request):
        serializer = TranslationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            engine = TranslationEngine()
            translated_text = engine.translate(
                text=data['text'],
                source_language=data['source_language'],
                target_language=data['target_language'],
            )
            return Response({
                'text': data['text'],
                'source_language': data['source_language'],
                'target_language': data['target_language'],
                'translated_text': translated_text,
            }, status=status.HTTP_200_OK)
        except ValueError as exc:
            return Response(
                {'error': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            logger.exception('Translation failed: %s', exc)
            return Response(
                {'error': 'An internal error occurred during translation.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class BatchTranslateView(APIView):
    """POST /api/translate/batch/ - Translate multiple texts."""

    def post(self, request):
        serializer = BatchTranslationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        engine = TranslationEngine()
        results = []
        errors = []

        for idx, item in enumerate(serializer.validated_data['translations']):
            try:
                translated_text = engine.translate(
                    text=item['text'],
                    source_language=item['source_language'],
                    target_language=item['target_language'],
                )
                results.append({
                    'index': idx,
                    'text': item['text'],
                    'source_language': item['source_language'],
                    'target_language': item['target_language'],
                    'translated_text': translated_text,
                })
            except Exception as exc:
                logger.error('Batch translation error at index %d: %s', idx, exc)
                errors.append({
                    'index': idx,
                    'text': item['text'],
                    'error': str(exc),
                })

        response_data = {'results': results}
        if errors:
            response_data['errors'] = errors

        return Response(response_data, status=status.HTTP_200_OK)


class LanguageListView(APIView):
    """GET /api/languages/ - List all supported languages."""

    def get(self, request):
        engine = TranslationEngine()
        languages = engine.get_supported_languages()
        language_list = [
            {'name': name, 'code': code}
            for name, code in languages.items()
        ]
        return Response({
            'languages': language_list,
            'count': len(language_list),
        }, status=status.HTTP_200_OK)


class SignKeywordView(APIView):
    """POST /api/sign/keywords/ - Extract keywords for sign language mapping."""

    def post(self, request):
        serializer = KeywordExtractionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            engine = TranslationEngine()

            # If the source language is not English, translate to English first
            # so keyword extraction works on English text.
            text_for_extraction = data['text']
            source_lang = data['source_language'].lower()

            if source_lang != 'english':
                text_for_extraction = engine.translate(
                    text=data['text'],
                    source_language=data['source_language'],
                    target_language='english',
                )

            keywords = engine.extract_keywords(
                text=text_for_extraction,
                source_language='english',
            )

            # Build sign language keyword mappings
            sign_mappings = []
            for keyword in keywords:
                sign_mappings.append({
                    'word': keyword,
                    'sign_id': keyword.upper().replace(' ', '_'),
                    'category': _categorize_keyword(keyword),
                })

            return Response({
                'text': data['text'],
                'source_language': data['source_language'],
                'keywords': keywords,
                'sign_mappings': sign_mappings,
            }, status=status.HTTP_200_OK)
        except Exception as exc:
            logger.exception('Keyword extraction failed: %s', exc)
            return Response(
                {'error': 'An internal error occurred during keyword extraction.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


def _categorize_keyword(word):
    """Assign a basic category to a keyword for sign language mapping."""
    action_words = {
        'go', 'come', 'eat', 'drink', 'sleep', 'walk', 'run', 'read',
        'write', 'speak', 'listen', 'see', 'look', 'give', 'take',
        'make', 'help', 'work', 'play', 'learn', 'teach', 'want',
        'need', 'like', 'love', 'know', 'think', 'feel', 'say', 'tell',
    }
    object_words = {
        'water', 'food', 'book', 'house', 'school', 'car', 'phone',
        'computer', 'table', 'chair', 'door', 'window', 'bed', 'clothes',
        'money', 'paper', 'pen', 'bag', 'key', 'clock', 'light',
    }
    greeting_words = {
        'hello', 'goodbye', 'welcome', 'thanks', 'thank', 'please',
        'sorry', 'morning', 'evening', 'night',
    }

    lower = word.lower()
    if lower in action_words:
        return 'action'
    if lower in object_words:
        return 'object'
    if lower in greeting_words:
        return 'greeting'
    return 'general'
