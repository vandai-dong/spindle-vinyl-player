from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from .discovery import discover, interpret


@override_settings(OPENAI_API_KEY='', YOUTUBE_API_KEY='test')
class MusicDiscoveryTests(TestCase):
    def test_fallback_interpretation(self):
        self.assertEqual(interpret('rainy night')['search_queries'], ['rainy night music'])

    @patch('apps.assistant.discovery.youtube_request')
    def test_deduplicates_and_filters_unembeddable(self, request):
        request.side_effect = [
            {'items': [{'id': {'videoId': 'abcdefghijk'}, 'snippet': {'title': 'Song'}},
                       {'id': {'videoId': 'abcdefghijk'}, 'snippet': {'title': 'Duplicate'}},
                       {'id': {'videoId': 'lmnopqrstuv'}, 'snippet': {'title': 'Blocked'}}]},
            {'items': [{'id': 'abcdefghijk', 'status': {'embeddable': True, 'privacyStatus': 'public'},
                        'contentDetails': {'duration': 'PT3M'}},
                       {'id': 'lmnopqrstuv', 'status': {'embeddable': False, 'privacyStatus': 'public'}}]},
        ]
        tracks = discover('rain')['tracks']
        self.assertEqual([track['title'] for track in tracks], ['Song'])

    def test_endpoint_rejects_empty_theme(self):
        response = self.client.post(reverse('discover_music'), data='{"theme":" "}', content_type='application/json')
        self.assertEqual(response.status_code, 400)

    @patch('apps.assistant.discovery_views.discover')
    def test_provider_error_is_handled(self, discover_music):
        from .discovery import DiscoveryError

        discover_music.side_effect = DiscoveryError('Unavailable')
        response = self.client.post(reverse('discover_music'), data='{"theme":"rain", "minutes":30}',
                                    content_type='application/json')
        self.assertEqual(response.status_code, 503)

    @override_settings(AUDIUS_DEMO=True, DEBUG=True)
    def test_debug_without_key_returns_non_playable_demo(self):
        for minutes in (30, 60):
            response = self.client.post(reverse('discover_music'),
                                        data=f'{{"theme":"rain", "minutes":{minutes}}}',
                                        content_type='application/json')
            mix = response.json()
            self.assertTrue(mix['demo'])
            self.assertEqual(mix['title'], 'rain')
            self.assertLessEqual(mix['total_seconds'], minutes * 60)
            self.assertNotIn('video_id', mix['tracks'][0])

    @patch('apps.assistant.discovery_views.discover')
    @override_settings(AUDIUS_DEMO=False, DEBUG=True)
    def test_configured_key_uses_real_discovery(self, discover_music):
        discover_music.return_value = {'tracks': []}
        self.client.post(reverse('discover_music'), data='{"theme":"rain", "minutes":30}',
                         content_type='application/json')
        discover_music.assert_called_once_with('rain', 30)


@override_settings(OPENAI_API_KEY='', AUDIUS_API_KEY='')
class AudiusTests(TestCase):
    @patch('apps.assistant.audius.search')
    def test_selects_only_available_tracks_within_length(self, search):
        from .audius import discover

        search.return_value = [
            {'id': 'abc12', 'title': 'First', 'duration': 900, 'is_streamable': True, 'user': {'name': 'Artist'}},
            {'id': 'abc12', 'title': 'Duplicate', 'duration': 900, 'is_streamable': True},
            {'id': 'def34', 'title': 'Gated', 'duration': 30, 'is_streamable': True, 'is_stream_gated': True},
            {'id': 'ghi56', 'title': 'Too long', 'duration': 1000, 'is_streamable': True},
        ]
        mix = discover('chill', 30)
        self.assertEqual([t['title'] for t in mix['tracks']], ['First'])
        self.assertEqual(mix['total_seconds'], 900)
        self.assertEqual(mix['tracks'][0]['stream_url'], 'https://api.audius.co/v1/tracks/abc12/stream?app_name=spindle')

    @patch('apps.assistant.discovery.youtube_request')
    @override_settings(YOUTUBE_API_KEY='test')
    def test_tracks_fit_requested_length(self, request):
        request.side_effect = [
            {'items': [{'id': {'videoId': 'abcdefghijk'}, 'snippet': {'title': 'Long'}},
                       {'id': {'videoId': 'lmnopqrstuv'}, 'snippet': {'title': 'Short'}}]},
            {'items': [{'id': 'abcdefghijk', 'status': {'embeddable': True, 'privacyStatus': 'public'},
                        'contentDetails': {'duration': 'PT40M'}},
                       {'id': 'lmnopqrstuv', 'status': {'embeddable': True, 'privacyStatus': 'public'},
                        'contentDetails': {'duration': 'PT10M'}}]},
        ]
        mix = discover('rain', 30)
        self.assertEqual([track['title'] for track in mix['tracks']], ['Short'])
        self.assertEqual(mix['total_seconds'], 600)
