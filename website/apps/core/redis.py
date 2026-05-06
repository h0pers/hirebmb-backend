"""
Redis connection utilities.

Sync connections → use django-redis: get_redis_connection("default")
Async connections → use this module:  get_async_redis_client()

Both read from the same REDIS_URL so they point at the same server.
Sync and async redis-py pools are incompatible types and cannot be shared.
"""

import redis.asyncio as aioredis
from django.conf import settings


def get_async_redis_client() -> aioredis.Redis:
    """Create an async Redis client configured from Django settings.

    Creates a new client (and underlying connection pool) on each call.
    Connections are only opened when actually used, so the creation cost
    is negligible. This avoids event-loop coupling issues that arise with
    a shared module-level pool (e.g. in tests with multiple event loops).
    """
    return aioredis.from_url(settings.CACHES["default"]["LOCATION"])
