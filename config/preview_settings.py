"""Isolated, disposable Render demo settings; never point this at production data."""
import os

from .settings import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
hostname = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '')
ALLOWED_HOSTS = [hostname] if hostname else ['localhost', '127.0.0.1']
CSRF_TRUSTED_ORIGINS = [f'https://{hostname}'] if hostname else []
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
