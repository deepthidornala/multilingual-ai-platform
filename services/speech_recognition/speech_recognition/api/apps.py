"""AppConfig for the speech recognition API."""

from django.apps import AppConfig


class SpeechRecognitionApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'speech_recognition.api'
    label = 'speech_recognition_api'
    verbose_name = 'Speech Recognition API'
