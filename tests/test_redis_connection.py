import pytest
from redis.asyncio import Redis


class TestRedisConnection:

    @pytest.mark.asyncio
    async def test_redis_connection(self, redis_client: Redis):
        result = await redis_client.ping()

        assert result is True
