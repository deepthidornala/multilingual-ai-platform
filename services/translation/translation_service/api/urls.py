"""
URL routes for the translation API.
"""

from django.urls import path
from .views import TranslateView, BatchTranslateView, LanguageListView, SignKeywordView

urlpatterns = [
    path('api/translate/', TranslateView.as_view(), name='translate'),
    path('api/translate/batch/', BatchTranslateView.as_view(), name='batch-translate'),
    path('api/languages/', LanguageListView.as_view(), name='language-list'),
    path('api/sign/keywords/', SignKeywordView.as_view(), name='sign-keywords'),
]
