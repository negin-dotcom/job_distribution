import uuid

import pytest
from redis.asyncio import Redis


class TestRedis:

    @pytest.mark.asyncio
    async def test_redis_connection(self, redis_client: Redis):
        result = await redis_client.ping()

        assert result is True

    @pytest.mark.asyncio 
    async def test_redis_set_and_get(self, redis_client: Redis):
        key = f"test:{uuid.uuid4()}"
        value = "hello redis"

        await redis_client.set(key, value)
        result = await redis_client.get(key)

        assert result == value 
        await redis_client.delete(key)
