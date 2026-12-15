# Spindle

Spindle builds an anonymous music mix from a theme and a target length of 30 or 60 minutes. Describe a mood, genre, artist or activity and listen to matching Audius tracks. No account is required.

Mixes are not saved. Durations are approximate because tracks are not split; when too few tracks match, the app shows the shorter length.

Search results and audio streams come from Audius. Spindle is independent and is not affiliated with Audius.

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

Audius public search and streaming work without a key at the time of testing; optionally set `AUDIUS_API_KEY` in `.env` for search requests. Set `OPENAI_API_KEY` to interpret themes with the existing AI integration; otherwise the original theme is used as a search query. Enter a theme, choose a length and select a track. Playback uses the browser audio player. Some tracks may be unavailable or restricted by their creators.

Set `AUDIUS_DEMO=true` and `DJANGO_DEBUG=true` to show a clearly labeled, fictional demo mix for UI testing. Demo tracks cannot be played. Demo mode is disabled when debug mode is off.

## Development

Run `pytest`, `ruff check .`, and `python manage.py makemigrations --check --dry-run`. Legacy account and library code and records remain in the database but their public routes are retired. Historical tests run against a test-only URL configuration; new tests use the public configuration.

The Django admin remains available separately at `/admin/`. Set a real `DJANGO_SECRET_KEY` and suitable `DJANGO_ALLOWED_HOSTS` for deployment.


## Deployment

The production service is available at [spindle-preview-base.onrender.com](https://spindle-preview-base.onrender.com/) after the Render Blueprint is first provisioned. Render deploys every commit pushed to `master` automatically.
