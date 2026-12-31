"""Thin wrapper around the OpenAI client so everything above it stays testable."""
from django.conf import settings

# Fail fast without retries: callers have a fallback, and Gunicorn stops a request after 30 seconds.
TIMEOUT_SECONDS = 6

_client = None


def get_client():
    global _client
    if _client is None:
        from openai import OpenAI  # Slow to import, and not needed without a key.

        _client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=TIMEOUT_SECONDS, max_retries=0)
    return _client


def complete_json(messages):
    """Send chat `messages` to the model and return its reply, which should be a JSON object, as text."""
    response = get_client().chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=messages,
        max_tokens=1024,
        response_format={'type': 'json_object'},
    )
    return response.choices[0].message.content or ''
