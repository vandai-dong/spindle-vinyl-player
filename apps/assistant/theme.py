import random

from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from apps.assistant.playlist_builder import build_queryset, parse_vibe
from apps.catalog.models import Song


def generate(theme, minutes):
    """Choose unique random matches that fit within the requested duration."""
    filters = parse_vibe(theme)
    if filters.has_constraints():
        candidates = list(build_queryset(filters).filter(duration_ms__gt=0))
    else:
        candidates = list(Song.objects.filter(
            Q(track_name__icontains=theme) | Q(artist_names__icontains=theme), duration_ms__gt=0,
        ))
    random.shuffle(candidates)
    target = minutes * 60_000
    selected, total = [], 0
    for song in candidates:
        if total + song.duration_ms <= target:
            selected.append(song)
            total += song.duration_ms
    return selected, total


@require_http_methods(['GET', 'POST'])
def home(request):
    context = {'theme': '', 'minutes': '30'}
    if request.method == 'POST':
        theme = request.POST.get('theme', '').strip()
        minutes = request.POST.get('minutes', '30')
        context.update(theme=theme, minutes=minutes)
        if not theme or len(theme) > 200 or minutes not in ('30', '60'):
            context['error'] = 'Enter a theme of up to 200 characters and choose a duration.'
        else:
            songs, total = generate(theme, int(minutes))
            for song in songs:
                song.duration_label = f'{song.duration_ms // 60000}:{song.duration_ms // 1000 % 60:02d}'
            seconds = total // 1000
            context.update(songs=songs, generated=True, total_label=f'{seconds // 60}:{seconds % 60:02d}',
                           short=total < (int(minutes) * 60_000 - 300_000))
    return render(request, 'theme/home.html', context)
