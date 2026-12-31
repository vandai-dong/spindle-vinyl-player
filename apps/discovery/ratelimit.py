"""Request limits for the public discovery endpoint."""
import ipaddress
import time

from django.conf import settings
from django.core.cache import cache

WINDOW_SECONDS = 60
PER_CLIENT = 10  # requests per window from one visitor
TOTAL = 60  # requests per window from everyone, to protect the upstream APIs


def client_id(request):
    """The visitor's IP address, or their /64 network for IPv6, where one visitor controls many addresses."""
    # Only trust a forwarding header that the deployment's proxy sets and visitors cannot.
    header = settings.CLIENT_IP_HEADER
    for value in (request.META.get(header) if header else None, request.META.get('REMOTE_ADDR')):
        try:
            address = ipaddress.ip_address((value or '').strip())
        except ValueError:
            continue
        if address.version == 6:
            return str(ipaddress.ip_network((int(address), 64), strict=False))
        return str(address)
    return 'unknown'


def exceeded(scope, limit):
    """Count one request against `scope` and report whether it is over the limit for this window."""
    key = f'discovery-rate:{scope}:{int(time.time() // WINDOW_SECONDS)}'
    cache.add(key, 0, WINDOW_SECONDS)
    try:
        return cache.incr(key) > limit
    except ValueError:  # The counter expired or was evicted after add().
        cache.set(key, 1, WINDOW_SECONDS)
        return 1 > limit
