"""Search Audius and turn its untrusted results into playable tracks."""
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass

from django.conf import settings

logger = logging.getLogger(__name__)
TRACK_ID = re.compile(r'^[A-Za-z0-9]{1,40}$')


class DiscoveryError(Exception):
    """A failure whose message can be shown to the visitor."""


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


@dataclass(frozen=True)
class Track:
    id: str
    title: str
    artist: str
    duration_seconds: int

    def as_json(self):
        return {**asdict(self), 'stream_url': f'https://api.audius.co/v1/tracks/{self.id}/stream?app_name=spindle'}


def _text(value, default):
    return value.strip() if isinstance(value, str) and value.strip() else default


def parse_track(item):
    """Turn one untrusted search result into a Track, or None if it is malformed or cannot be streamed."""
    if not isinstance(item, dict):
        return None
    track_id, duration = item.get('id'), item.get('duration')
    if not isinstance(track_id, str) or not TRACK_ID.fullmatch(track_id):
        return None
    if type(duration) is not int or duration <= 0:
        return None
    access = item.get('access')
    if access is not None and (not isinstance(access, dict) or access.get('stream') is False):
        return None
    if (item.get('is_streamable') is not True or item.get('is_available') is False
            or item.get('is_stream_gated') or item.get('access_authorities')):
        return None
    user = item.get('user')
    artist = user.get('name') if isinstance(user, dict) else None
    return Track(track_id, _text(item.get('title'), 'Untitled'), _text(artist, 'Unknown artist'), duration)
