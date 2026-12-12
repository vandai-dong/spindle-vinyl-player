# Spindle

Spindle builds an anonymous music mix from a theme and a target length of 30 or 60 minutes. Describe a mood, genre, artist, track or BPM; matching tracks are randomly selected from the bundled 2023–2024 catalog. No account or personalisation is required.

Playback is a visual simulation. Spindle does not stream or play audio. Mixes are not saved, and a new submission produces a new selection. Durations are approximate because tracks are not split; when too few tracks match, the app shows the shorter length.

The matcher recognises a limited set of mood keywords, known catalog genres, BPM and direct artist or track names. Rephrase a theme if there are no results. Data and cover images are from Spotify; Spindle is independent and is not affiliated with or endorsed by Spotify.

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

Open http://127.0.0.1:8000/. No API keys are needed. An empty catalog produces no matches; import the bundled songs first.

## Development

Run `pytest`, `ruff check .`, and `python manage.py makemigrations --check --dry-run`. Legacy account and library code and records remain in the database but their public routes are retired. Historical tests run against a test-only URL configuration; new tests use the public configuration.

The Django admin remains available separately at `/admin/`. Set a real `DJANGO_SECRET_KEY` and suitable `DJANGO_ALLOWED_HOSTS` for deployment.
