"""Public Audius search for the audio-only player."""
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

from django.conf import settings

from .discovery import DiscoveryError, interpret

logger = logging.getLogger(__name__)
TRACK_ID = re.compile(r'^[A-Za-z0-9]{1,40}$')


def search(query):
    params = urllib.parse.urlencode({'query': query, 'limit': 50, 'app_name': 'spindle'})
    request = urllib.request.Request('https://api.audius.co/v1/tracks/search?' + params,
                                     headers={'User-Agent': 'Spindle/1.0'})
    if settings.AUDIUS_API_KEY:
        request.add_header('x-api-key', settings.AUDIUS_API_KEY)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.load(response)
        if not isinstance(data, dict) or not isinstance(data.get('data'), list):
            raise ValueError('Invalid search response')
        return data['data']
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        logger.warning('Audius search failed')
        raise DiscoveryError('Music discovery is temporarily unavailable. Please try again.') from exc


def discover(theme, minutes=30):
    metadata = interpret(theme)
    # The literal theme works better for Audius search than appending "music".
    queries = metadata['search_queries'] if settings.OPENAI_API_KEY else [theme]
    found = {}
    for query in queries:
        for item in search(query):
            if not isinstance(item, dict):
                continue
            track_id = item.get('id')
            duration = item.get('duration')
            if (not isinstance(track_id, str) or not TRACK_ID.fullmatch(track_id)
                    or type(duration) is not int or duration <= 0 or item.get('is_stream_gated')
                    or item.get('access_authorities') or item.get('is_streamable') is not True
                    or item.get('is_available') is False or (item.get('access') or {}).get('stream') is False):
                continue
            found.setdefault(track_id, item)
    tracks, total = [], 0
    for track_id, item in found.items():
        duration = item['duration']
        if total + duration > minutes * 60:
            continue
        user = item.get('user') or {}
        tracks.append({'id': track_id, 'title': item.get('title') or 'Untitled',
                       'artist': user.get('name') or 'Unknown artist', 'duration_seconds': duration,
                       'stream_url': f'https://api.audius.co/v1/tracks/{track_id}/stream?app_name=spindle'})
        total += duration
    return {**metadata, 'id': str(uuid.uuid4()), 'theme': theme, 'tracks': tracks,
            'total_seconds': total, 'provider': 'audius'}
