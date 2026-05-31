"""URL routes for the speech recognition API."""

from django.urls import path
from .views import TranscribeView, StreamTranscribeView, ModelListView

urlpatterns = [
    path('api/transcribe/', TranscribeView.as_view(), name='transcribe'),
    path('api/transcribe/stream/', StreamTranscribeView.as_view(), name='stream-transcribe'),
    path('api/models/', ModelListView.as_view(), name='model-list'),
]
