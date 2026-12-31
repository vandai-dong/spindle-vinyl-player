"""Untrusted Audius data, request limits and upstream timeouts."""
import json
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.test import Client

from apps.assistant import audius, ratelimit, services

TRACK = {'id': 'abc12', 'title': 'Song', 'duration': 200, 'is_streamable': True, 'user': {'name': 'Artist'}}


@pytest.fixture(autouse=True)
def _settings(settings):
    settings.OPENAI_API_KEY = ''
    settings.AUDIUS_DEMO = False


def post(client=None, **headers):
    return (client or Client()).post('/api/discover', data=json.dumps({'theme': 'rain', 'minutes': 30}),
                                     content_type='application/json', **headers)


@pytest.fixture
def discover():
    with patch('apps.assistant.discovery_views.discover', return_value={'tracks': []}) as mock:
        yield mock


# --- Audius data ---

@pytest.mark.parametrize('bad', [
    None, 'text', [], {}, {**TRACK, 'id': 5}, {**TRACK, 'id': '../x'}, {**TRACK, 'duration': '200'},
    {**TRACK, 'duration': True}, {**TRACK, 'duration': 0}, {**TRACK, 'is_streamable': 'yes'},
    {**TRACK, 'is_available': False}, {**TRACK, 'is_stream_gated': True}, {**TRACK, 'access_authorities': ['x']},
    {**TRACK, 'access': 'text'}, {**TRACK, 'access': ['x']}, {**TRACK, 'access': {'stream': False}},
])
def test_unusable_items_are_skipped_without_losing_the_mix(bad):
    with patch('apps.assistant.audius.search', return_value=[bad, TRACK]):
        tracks = audius.discover('rain')['tracks']
    assert [t['title'] for t in tracks] == ['Song']


@pytest.mark.parametrize('user', [None, 'text', ['x'], {}, {'name': None}, {'name': 7}, {'name': ' '}])
def test_a_malformed_artist_gets_a_placeholder(user):
    with patch('apps.assistant.audius.search', return_value=[{**TRACK, 'user': user}]):
        assert audius.discover('rain')['tracks'][0]['artist'] == 'Unknown artist'


@pytest.mark.parametrize('title', [None, 7, {'a': 1}, ' '])
def test_a_malformed_title_gets_a_placeholder(title):
    with patch('apps.assistant.audius.search', return_value=[{**TRACK, 'title': title}]):
        assert audius.discover('rain')['tracks'][0]['title'] == 'Untitled'


# --- Request limits ---

@pytest.mark.django_db
def test_dropping_cookies_does_not_reset_the_limit(discover):
    codes = [post().status_code for _ in range(ratelimit.PER_CLIENT + 1)]
    assert codes == [200] * ratelimit.PER_CLIENT + [429]


@pytest.mark.django_db
def test_the_configured_proxy_header_separates_visitors(discover, settings):
    settings.CLIENT_IP_HEADER = 'HTTP_CF_CONNECTING_IP'
    for _ in range(ratelimit.PER_CLIENT):
        post(HTTP_CF_CONNECTING_IP='203.0.113.1')
    assert post(HTTP_CF_CONNECTING_IP='203.0.113.1').status_code == 429
    assert post(HTTP_CF_CONNECTING_IP='203.0.113.2').status_code == 200


@pytest.mark.django_db
def test_forwarding_headers_are_ignored_unless_configured(discover):
    codes = [post(HTTP_X_FORWARDED_FOR=f'203.0.113.{n}', HTTP_CF_CONNECTING_IP=f'203.0.113.{n}').status_code
             for n in range(ratelimit.PER_CLIENT + 1)]
    assert codes[-1] == 429


def test_ipv6_visitors_are_limited_by_network(rf, settings):
    settings.CLIENT_IP_HEADER = 'HTTP_CF_CONNECTING_IP'
    first, second, other = (ratelimit.client_id(rf.get('/', HTTP_CF_CONNECTING_IP=ip))
                            for ip in ('2001:db8:0:1::1', '2001:db8:0:1::2', '2001:db8:0:2::1'))
    assert first == second != other


def test_an_invalid_proxy_header_falls_back_to_the_connection(rf, settings):
    settings.CLIENT_IP_HEADER = 'HTTP_CF_CONNECTING_IP'
    assert ratelimit.client_id(rf.get('/', HTTP_CF_CONNECTING_IP='nonsense')) == '127.0.0.1'


@pytest.mark.django_db
def test_total_requests_are_capped_across_visitors(discover, settings):
    settings.CLIENT_IP_HEADER = 'HTTP_CF_CONNECTING_IP'
    with patch.object(ratelimit, 'TOTAL', 3):
        codes = [post(HTTP_CF_CONNECTING_IP=f'203.0.113.{n}').status_code for n in range(4)]
    assert codes == [200, 200, 200, 503]
    assert discover.call_count == 3


@pytest.mark.django_db
def test_a_counter_that_expires_mid_request_does_not_crash(discover):
    with patch.object(cache, 'add', return_value=False):
        assert post().status_code == 200


# --- OpenAI ---

def test_openai_calls_fail_fast(settings, monkeypatch):
    settings.OPENAI_API_KEY = 'test'
    monkeypatch.setattr(services, '_client', None)
    client = services.get_client()
    assert client.timeout == services.TIMEOUT_SECONDS <= 10
    assert client.max_retries == 0
