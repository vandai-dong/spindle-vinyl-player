import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST, require_safe

from . import ratelimit
from .audius import DiscoveryError
from .mixes import build_mix, demo_mix

MAX_THEME_LENGTH = 200
MINUTES = (30, 60)


@require_safe
def home(request):
    return render(request, 'theme/home.html')


@require_POST
def discover_music(request):
    try:
        theme, minutes = _parse_request(request.body)
    except ValueError:
        return _error('Enter a theme of up to 200 characters and choose 30 or 60 minutes.', 400)
    if ratelimit.exceeded(ratelimit.client_id(request), ratelimit.PER_CLIENT):
        return _error('Too many requests. Please wait a minute.', 429)
    if ratelimit.exceeded('all', ratelimit.TOTAL):
        return _error('Spindle is busy right now. Please try again in a minute.', 503)
    if settings.AUDIUS_DEMO:
        return JsonResponse(demo_mix(theme, minutes))
    try:
        return JsonResponse(build_mix(theme, minutes))
    except DiscoveryError as exc:
        return _error(str(exc), 503)


def _parse_request(body):
    """Return (theme, minutes) from the JSON body, or raise ValueError."""
    data = json.loads(body)
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    theme, minutes = data.get('theme'), data.get('minutes')
    if not isinstance(theme, str) or not theme.strip() or len(theme) > MAX_THEME_LENGTH:
        raise ValueError('Invalid theme')
    if type(minutes) is not int or minutes not in MINUTES:
        raise ValueError('Invalid length')
    return theme.strip(), minutes


def _error(message, status):
    return JsonResponse({'error': message}, status=status)
