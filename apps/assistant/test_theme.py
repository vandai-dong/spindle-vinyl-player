import pytest

from apps.assistant.theme import generate
from conftest import make_song

pytestmark = pytest.mark.django_db


def test_home_needs_no_login(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'Create my mix' in response.content
    assert b'Log in' not in response.content


def test_generate_random_matching_tracks_without_duplicates():
    for i in range(15):
        make_song(i, artist_names='Example', duration_ms=180000)
    songs, duration = generate('Example', 30)
    assert len(songs) == 10
    assert len({song.pk for song in songs}) == 10
    assert duration == 1800000


def test_home_presents_theme_and_length(client):
    response = client.get('/')
    assert b'What are you in the mood for?' in response.content
    assert b'Choose a length' in response.content
    assert b'Start simulation' not in response.content


def test_sixty_minute_selection_uses_target_and_no_duplicates():
    for i in range(25):
        make_song(i, artist_names='Example', duration_ms=180000)
    songs, duration = generate('Example', 60)
    assert len(songs) == 20
    assert duration == 3600000
    assert len({song.pk for song in songs}) == len(songs)


def test_discovery_rejects_invalid_length(client):
    response = client.post('/api/discover', data='{"theme":"chill","minutes":5}', content_type='application/json')
    assert response.status_code == 400
