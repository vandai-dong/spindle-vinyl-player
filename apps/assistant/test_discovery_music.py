import json
from unittest.mock import patch

import pytest

from .audius import discover
from .discovery import DiscoveryError, interpret


@pytest.fixture(autouse=True)
def _settings(settings):
    settings.OPENAI_API_KEY = settings.AUDIUS_API_KEY = ''
    settings.AUDIUS_DEMO = False


def post(client, theme='rain', minutes=30):
    return client.post('/api/discover', data=json.dumps({'theme': theme, 'minutes': minutes}), content_type='application/json')


def test_interpretation_falls_back_to_the_theme():
    assert interpret('rainy night')['search_queries'] == ['rainy night music']


@pytest.mark.parametrize('theme, minutes', [(' ', 30), ('x' * 201, 30), (5, 30), ('chill', 5), ('chill', '30'), ('chill', None)])
def test_invalid_requests_are_rejected(client, theme, minutes):
    assert post(client, theme, minutes).status_code == 400


def test_provider_errors_are_handled(client):
    with patch('apps.assistant.discovery_views.discover', side_effect=DiscoveryError('Unavailable')):
        response = post(client)
    assert response.status_code == 503
    assert response.json() == {'error': 'Unavailable'}


@pytest.mark.parametrize('minutes', [30, 60])
def test_demo_mode_returns_a_non_playable_mix(client, settings, minutes):
    settings.AUDIUS_DEMO = True
    mix = post(client, minutes=minutes).json()
    assert mix['demo'] is True
    assert mix['title'] == 'rain'
    assert mix['total_seconds'] <= minutes * 60
    assert 'stream_url' not in mix['tracks'][0]


def test_requests_use_real_discovery_by_default(client):
    with patch('apps.assistant.discovery_views.discover', return_value={'tracks': []}) as real:
        post(client)
    real.assert_called_once_with('rain', 30)


def test_selects_only_available_tracks_within_length():
    results = [
        {'id': 'abc12', 'title': 'First', 'duration': 900, 'is_streamable': True, 'user': {'name': 'Artist'}},
        {'id': 'abc12', 'title': 'Duplicate', 'duration': 900, 'is_streamable': True},
        {'id': 'def34', 'title': 'Gated', 'duration': 30, 'is_streamable': True, 'is_stream_gated': True},
        {'id': 'ghi56', 'title': 'Too long', 'duration': 1000, 'is_streamable': True},
    ]
    with patch('apps.assistant.audius.search', return_value=results):
        mix = discover('chill', 30)
    assert [t['title'] for t in mix['tracks']] == ['First']
    assert mix['total_seconds'] == 900
    assert mix['tracks'][0]['stream_url'] == 'https://api.audius.co/v1/tracks/abc12/stream?app_name=spindle'


@pytest.mark.parametrize('reply, queries', [
    ('{"title": "Rain", "search_queries": ["rain", "lofi", "extra"]}', ['rain', 'lofi']),
    ('not json', ['rain music']),
    ('["a list"]', ['rain music']),
    ('{"search_queries": [5, " "]}', ['rain music']),
])
def test_ai_replies_are_validated(settings, reply, queries):
    settings.OPENAI_API_KEY = 'test'
    with patch('apps.assistant.services.complete', return_value=reply):
        assert interpret('rain')['search_queries'] == queries


def test_ai_failure_falls_back_to_the_theme(settings):
    settings.OPENAI_API_KEY = 'test'
    with patch('apps.assistant.services.complete', side_effect=TimeoutError):
        assert interpret('rain')['search_queries'] == ['rain music']
