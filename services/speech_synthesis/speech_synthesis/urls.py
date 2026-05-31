"""
URL configuration for speech_synthesis service.
"""
from django.urls import path, include

urlpatterns = [
    path('', include('speech_synthesis.api.urls')),
]
