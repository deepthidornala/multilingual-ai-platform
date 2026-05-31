"""AppConfig for the speech synthesis API."""

from django.apps import AppConfig


class SpeechSynthesisApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'speech_synthesis.api'
    label = 'speech_synthesis_api'
    verbose_name = 'Speech Synthesis API'
