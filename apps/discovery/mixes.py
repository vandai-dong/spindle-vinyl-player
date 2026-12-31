"""Build a mix: interpret the theme, search Audius, then choose tracks that fit the requested length."""
import uuid

from .audius import parse_track, search
from .interpret import interpret

DEMO_TITLES = ['Soft Horizons', 'Evening Colours', 'Slow Motion', 'Golden Hour', 'Night Lights',
               'Quiet Streets', 'Open Windows', 'Cloud Nine', 'Afterglow', 'Drifting',
               'Blue Skies', 'Moonlit Roads', 'Daydream', 'Still Waters', 'Last Light']


def build_mix(theme, minutes):
    details = interpret(theme)
    tracks = select_tracks(find_tracks(details['search_queries']), minutes * 60)
    return {**details, 'id': str(uuid.uuid4()), 'theme': theme, 'tracks': [track.as_json() for track in tracks],
            'total_seconds': sum(track.duration_seconds for track in tracks), 'provider': 'audius'}


def find_tracks(queries):
    """Return the playable tracks for all queries, in search order and without duplicates."""
    found = {}
    for query in queries:
        for track in map(parse_track, search(query)):
            if track:
                found.setdefault(track.id, track)
    return list(found.values())


def select_tracks(tracks, max_seconds):
    """Take tracks in order, skipping any that would exceed `max_seconds`."""
    selected, total = [], 0
    for track in tracks:
        if total + track.duration_seconds <= max_seconds:
            selected.append(track)
            total += track.duration_seconds
    return selected


def demo_mix(theme, minutes):
    """Return fictional, non-playable tracks for local interface work."""
    tracks = [{'title': title, 'channel': 'Sample artist', 'duration_seconds': 240}
              for title in DEMO_TITLES[:minutes // 4]]
    return {'id': str(uuid.uuid4()), 'title': theme, 'theme': theme,
            'description': 'Sample tracks for previewing the interface.', 'tracks': tracks,
            'total_seconds': len(tracks) * 240, 'demo': True}
