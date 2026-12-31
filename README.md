# Spindle

[![CI](https://github.com/vandai-dong/spindle-vinyl-player/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/vandai-dong/spindle-vinyl-player/actions/workflows/ci.yml)

Describe a mood, choose 30 or 60 minutes, and Spindle builds a playable mix on a virtual turntable. No account is required.

**[Try the live demo](https://spindle-preview-base.onrender.com/)**. It runs on a free instance that sleeps when idle, so the first load can take a minute or two. It has no OpenAI key, so it searches for your theme as written.

![Spindle playing a mix for the theme "rainy night"](docs/images/spindle-mix.png)

## What it does

- Finds streamable [Audius](https://audius.co) tracks for a theme and fits them within the chosen length
- Optionally uses OpenAI to turn a theme into better searches, and falls back to a simple search if that fails
- Plays the mix in the browser with previous, next and shuffle, skipping tracks that fail to load

## How it works

```mermaid
flowchart TD
    Browser[Browser player] -->|POST /api/discover| Limit

    subgraph Django
        Limit[Check request limits] --> Interpret[Interpret theme]
        Interpret --> Search[Search]
        Search --> Select[Validate and select tracks]
    end

    Interpret -.->|optional, 6s timeout| OpenAI
    Search -->|search tracks| Audius[Audius API]
    Select -->|mix as JSON| Browser
    Browser -->|stream audio| Audius
```

| Path | Purpose |
|---|---|
| `apps/discovery/views.py` | Home page and the discovery endpoint |
| `apps/discovery/ratelimit.py` | Request limits |
| `apps/discovery/interpret.py` | Turns a theme into searches, using `openai_client.py` when a key is set |
| `apps/discovery/audius.py` | Audius search and validation |
| `apps/discovery/mixes.py` | Builds the mix and selects tracks |
| `static/js/discovery.js` | Browser player |
| `tests/player` | Browser tests for the player |
| `config` | Settings and URLs |

**Stack:** Python 3.14, Django 5.2, JavaScript, pytest, Playwright, GitHub Actions, Render

## Design decisions

- **Audio streams directly from Audius to the browser.** The server handles only search and selection, so it carries no audio traffic.
- **AI is optional.** Without an OpenAI key, the theme itself is the search. If a request fails or takes longer than 6 seconds, Spindle searches for the theme plus "music" instead of showing an error.
- **Audius responses are treated as untrusted.** Track IDs and durations are validated, and gated or unavailable tracks are removed before they reach the player.
- **The public endpoint is rate limited.** Each IP address gets 10 requests a minute, and all visitors together get 60, to protect the services behind it.
- **Accounts were retired from the public site** so that a visitor can start listening straight away. The earlier version, with accounts, playlists and a song catalog, is kept at the [`v1-catalog-app`](https://github.com/vandai-dong/spindle-vinyl-player/tree/v1-catalog-app) tag.

## Known limitations

- Mixes are not saved. The site has no database.
- Visitors on one shared network share a request limit. Counts are kept in memory, so running more than one server process would need a shared cache.
- Very specific themes can return few or no tracks. The app shows the shorter length when a mix falls short.

## Run locally

Requires Python 3.14.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py runserver
```

Open http://127.0.0.1:8000/. No API keys are needed. To change the defaults, copy `.env.example` to `.env`:

| Variable | Effect |
|---|---|
| `OPENAI_API_KEY` | Interprets themes with OpenAI |
| `OPENAI_MODEL` | Chooses the OpenAI model (default `gpt-4o-mini`) |
| `AUDIUS_API_KEY` | Sends a key with Audius searches |
| `AUDIUS_DEMO=true` | Shows a fictional, non-playable mix for UI work (debug mode only) |

## Checks

```sh
pytest
ruff check .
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

To deploy elsewhere, set `DJANGO_DEBUG=false`, a real `DJANGO_SECRET_KEY` and suitable `DJANGO_ALLOWED_HOSTS`. Behind a proxy, also set `CLIENT_IP_HEADER` in the settings to a header that the proxy controls. Otherwise all visitors can appear as one address and share one limit. [`config/preview_settings.py`](config/preview_settings.py) shows the settings used on Render.

---

Spindle is independent and is not affiliated with Audius.
