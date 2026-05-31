"""URL configuration for speech_recognition service."""

from django.urls import path, include

urlpatterns = [
    path('', include('speech_recognition.api.urls')),
]
