# Spindle

[![CI](https://github.com/vandai-dong/spindle-vinyl-player/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/vandai-dong/spindle-vinyl-player/actions/workflows/ci.yml)

Describe a mood, choose 30 or 60 minutes, and Spindle builds a playable mix on a virtual turntable. No account is required.

**[Try the live demo](https://spindle-preview-base.onrender.com/)**. It runs on a free instance that sleeps when idle, so the first load can take up to a minute.

![Spindle playing a mix for the theme "rainy night"](docs/images/spindle-mix.png)

## What it does

- Finds streamable [Audius](https://audius.co) tracks for a theme and fits them within the chosen length
- Optionally uses OpenAI to turn a theme into better searches, and falls back to the original theme if that fails
- Plays the mix in the browser with previous, next and shuffle, skipping tracks that fail to load

## How it works

```mermaid
flowchart LR
    Browser[Browser player] -->|POST /api/discover| Django
    Django -.->|optional: interpret theme| OpenAI
    Django -->|search tracks| Audius[Audius API]
    Django -->|mix as JSON| Browser
    Browser -->|stream audio| Audius
```

| Path | Purpose |
|---|---|
| `apps/assistant` | Theme interpretation, Audius search and the discovery endpoint |
| `apps/catalog` | Song and artist catalog, imports and recommendations |
| `apps/accounts`, `apps/library` | Accounts, playlists and favorites (retired from public routes) |
| `static/js/discovery.js` | Browser player |
| `tests/player` | Browser tests for the player |
| `config` | Settings and URLs |

**Stack:** Python 3.14, Django 5.2, JavaScript, SQLite, pytest, Playwright, GitHub Actions, Render

## Design decisions

- **Audio streams directly from Audius to the browser.** The server handles only search and selection, so it carries no audio traffic.
- **AI is optional.** Without an OpenAI key, or if a request fails, the original theme is used as the search.
- **Audius responses are treated as untrusted.** Track IDs and durations are validated, and gated or unavailable tracks are removed before they reach the player.
- **Accounts were retired from the public site** so that a visitor can start listening straight away. The code and its tests remain, using a test-only URL configuration.

## Known limitations

- Mixes are not saved, and the deployed SQLite database is rebuilt on every restart.
- Requests are limited per IP address, so visitors on one shared network share a limit.
- Very specific themes can return few or no tracks. The app shows the shorter length when a mix falls short.

## Run locally

Requires Python 3.14.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py import_songs
python manage.py runserver
```

Open http://127.0.0.1:8000/. No API keys are needed. To change the defaults, copy `.env.example` to `.env`:

| Variable | Effect |
|---|---|
| `OPENAI_API_KEY` | Interprets themes with OpenAI |
| `AUDIUS_API_KEY` | Sends a key with Audius searches |
| `AUDIUS_DEMO=true` | Shows a fictional, non-playable mix for UI work (debug mode only) |

## Checks

```sh
pytest
ruff check .
python manage.py makemigrations --check --dry-run
```

The player has browser tests, which need Node.js 20+ and Google Chrome:

```sh
npm ci
npm test
```

They click through the real page and play real audio elements. Only the audio files and most discovery responses are simulated, so they need no network access or API keys.

CI runs these on every push and pull request, and also runs Django's deployment checks against the production settings.

## Deployment

Render deploys each commit on `master` once its CI checks pass, as defined in [`render.yaml`](render.yaml). Pull requests can get their own preview; see [preview deployments](docs/preview-deployments.md).

To deploy elsewhere, set `DJANGO_DEBUG=false`, a real `DJANGO_SECRET_KEY` and suitable `DJANGO_ALLOWED_HOSTS`. The Django admin is at `/admin/`.

---

Spindle is independent and is not affiliated with Audius.
