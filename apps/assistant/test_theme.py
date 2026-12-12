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


def test_invalid_duration_and_unknown_theme(client):
    assert b'choose a duration' in client.post('/', {'theme': 'chill', 'minutes': '5'}).content
    response = client.post('/', {'theme': 'not-found-anywhere', 'minutes': '60'})
    assert b'No tracks matched' in response.content


def test_short_mix_and_simulation_are_explained(client, song):
    response = client.post('/', {'theme': 'Artist 1', 'minutes': '60'})
    assert b"aren't enough matches" in response.content
    assert b'does not play audio' in response.content
    assert b'Start simulation' in response.content


def test_sixty_minute_selection_uses_target_and_no_duplicates():
    for i in range(25):
        make_song(i, artist_names='Example', duration_ms=180000)
    songs, duration = generate('Example', 60)
    assert len(songs) == 20
    assert duration == 3600000
    assert len({song.pk for song in songs}) == len(songs)


def test_empty_catalog_and_invalid_theme(client):
    response = client.post('/', {'theme': 'chill', 'minutes': '30'})
    assert b'No tracks matched' in response.content
    response = client.post('/', {'theme': 'x' * 201, 'minutes': '30'})
    assert b'up to 200 characters' in response.content
