"""Low-latency in-process DRF throttles so read requests never block on remote Redis."""
from django.core.cache import caches
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class LocalAnonRateThrottle(AnonRateThrottle):
    cache = caches["throttle"]


class LocalUserRateThrottle(UserRateThrottle):
    cache = caches["throttle"]
