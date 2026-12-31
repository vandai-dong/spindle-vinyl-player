"""Settings for the public Render deployment and its pull request previews."""
import os

# config.settings derives cookie flags and demo mode from DEBUG at import time,
# so debug must be off before the import; overriding DEBUG afterwards is too late.
os.environ['DJANGO_DEBUG'] = 'false'

from .settings import *  # noqa: E402, F403

SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
hostname = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '')
ALLOWED_HOSTS = [hostname] if hostname else ['localhost', '127.0.0.1']
CSRF_TRUSTED_ORIGINS = [f'https://{hostname}'] if hostname else []
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
# Render sits behind Cloudflare, which sets this header and rejects requests that try to supply it.
CLIENT_IP_HEADER = 'HTTP_CF_CONNECTING_IP'
SECURE_HSTS_SECONDS = 60 * 60 * 24

SILENCED_SYSTEM_CHECKS = [
    'security.W005',  # HSTS for subdomains: the onrender.com hostname has none.
    'security.W008',  # HTTPS redirect: Render's proxy already does this.
    'security.W021',  # HSTS preload: only applies to a domain we own.
]
