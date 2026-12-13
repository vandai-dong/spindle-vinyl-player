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

    @override_settings(YOUTUBE_API_KEY='')
    def test_missing_key_is_handled(self):
        response = self.client.post(reverse('discover_music'), data='{"theme":"rain", "minutes":30}',
                                    content_type='application/json')
        self.assertEqual(response.status_code, 503)

    @patch('apps.assistant.discovery.youtube_request')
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
