from django.urls import path

from apps.discovery.views import discover_music, home

urlpatterns = [
    path('', home, name='home'),
    path('api/discover', discover_music, name='discover_music'),
]
