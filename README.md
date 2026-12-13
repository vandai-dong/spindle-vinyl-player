# Spindle

Spindle builds an anonymous music mix from a theme and a target length of 30 or 60 minutes. Describe a mood, genre, artist or activity and listen to matching YouTube videos. No account is required.

Mixes are not saved. Durations are approximate because tracks are not split; when too few tracks match, the app shows the shorter length.

Search results come from YouTube and playback uses the official embedded player. Spindle is independent and is not affiliated with YouTube.

## Run locally

Requires Python 3.12+.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py import_songs
python manage.py runserver
```

Open http://127.0.0.1:8000/.

For discovery and playback, enable YouTube Data API v3 in Google Cloud and set `YOUTUBE_API_KEY` in `.env`. Optionally set `OPENAI_API_KEY` to interpret themes with the existing AI integration; otherwise the original theme is used as a search query. Enter a theme, choose a length and create a mix, then select a track. The embedded YouTube player provides playback, seeking and volume controls. Search is subject to YouTube quota and individual videos may become unavailable.

With `DJANGO_DEBUG=true` and no YouTube key, the form shows a clearly labeled, fictional demo mix for UI testing. Demo tracks cannot be played. When debug mode is disabled, missing credentials return an error instead.

## Development

Run `pytest`, `ruff check .`, and `python manage.py makemigrations --check --dry-run`. Legacy account and library code and records remain in the database but their public routes are retired. Historical tests run against a test-only URL configuration; new tests use the public configuration.

The Django admin remains available separately at `/admin/`. Set a real `DJANGO_SECRET_KEY` and suitable `DJANGO_ALLOWED_HOSTS` for deployment.
