import json

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .discovery import DiscoveryError, demo_mix, discover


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
    # Session-based throttling avoids trusting client-supplied forwarding headers.
    if not request.session.session_key:
        request.session.save()
    key = 'discovery-rate:' + request.session.session_key
    cache.add(key, 0, 60)
    if cache.incr(key) > 10:
        return JsonResponse({'error': 'Too many requests. Please wait a minute.'}, status=429)
    if settings.DEBUG and not settings.YOUTUBE_API_KEY:
        return JsonResponse(demo_mix(theme.strip(), minutes))
    try:
        return JsonResponse(discover(theme.strip(), minutes))
    except DiscoveryError as exc:
        return JsonResponse({'error': str(exc)}, status=503)
