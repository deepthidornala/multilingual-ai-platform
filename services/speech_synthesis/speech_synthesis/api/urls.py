"""
API URL routes for speech synthesis service.
"""
from django.urls import path
from .views import SynthesizeView, VoiceListView, StreamSynthesizeView

urlpatterns = [
    path('api/synthesize/', SynthesizeView.as_view(), name='synthesize'),
    path('api/voices/', VoiceListView.as_view(), name='voice-list'),
    path('api/synthesize/stream/', StreamSynthesizeView.as_view(), name='synthesize-stream'),
]
