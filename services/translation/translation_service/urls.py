"""
URL configuration for translation_service project.
"""

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('translation_service.api.urls')),
]
