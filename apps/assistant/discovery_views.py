import json

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from . import ratelimit
from .audius import discover
from .discovery import DiscoveryError, demo_mix


@require_POST
def discover_music(request):
    try:
        data = json.loads(request.body)
        theme = data.get('theme', '')
        minutes = data.get('minutes')
        if (not isinstance(theme, str) or not theme.strip() or len(theme) > 200
                or type(minutes) is not int or minutes not in (30, 60)):
            raise ValueError
    except (ValueError, AttributeError, UnicodeDecodeError):
        return JsonResponse({'error': 'Enter a theme of up to 200 characters and choose 30 or 60 minutes.'}, status=400)
    if ratelimit.exceeded(ratelimit.client_id(request), ratelimit.PER_CLIENT):
        return JsonResponse({'error': 'Too many requests. Please wait a minute.'}, status=429)
    if ratelimit.exceeded('all', ratelimit.TOTAL):
        return JsonResponse({'error': 'Spindle is busy right now. Please try again in a minute.'}, status=503)
    if settings.AUDIUS_DEMO:
        return JsonResponse(demo_mix(theme.strip(), minutes))
    try:
        return JsonResponse(discover(theme.strip(), minutes))
    except DiscoveryError as exc:
        return JsonResponse({'error': str(exc)}, status=503)
