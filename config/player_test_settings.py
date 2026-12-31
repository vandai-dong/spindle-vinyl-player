"""Settings for the browser player tests: demo mixes, and no database or network needed."""
from .settings import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1']
AUDIUS_DEMO = True
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
# Hide the line logged for every request; errors are still shown.
LOGGING = {'version': 1, 'disable_existing_loggers': False, 'loggers': {'django.server': {'level': 'ERROR'}}}
