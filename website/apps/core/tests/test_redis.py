import redis.asyncio as aioredis

from apps.core.redis import get_async_redis_client


def test_returns_async_redis_client():
    client = get_async_redis_client()
    assert isinstance(client, aioredis.Redis)


def test_new_instance_each_call():
    client1 = get_async_redis_client()
    client2 = get_async_redis_client()
    assert client1 is not client2
