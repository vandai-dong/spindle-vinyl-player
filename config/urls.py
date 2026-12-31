from django.urls import path

from apps.assistant.discovery_views import discover_music
from apps.assistant.theme import home

urlpatterns = [
    path('', home, name='home'),
    path('api/discover', discover_music, name='discover_music'),
]
