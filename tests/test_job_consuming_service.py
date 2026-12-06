import pytest


class TestJobConsumingService:

    @pytest.mark.asyncio
    async def test_create_consumer_successfully(self, redis_consumer):
        await redis_consumer.create_group()

        groups = await redis_consumer.redis.xinfo_groups("jobs")

        assert len(groups) == 1
        assert groups[0]["name"] == "job_workers"

    @pytest.mark.asyncio
    async def test_create_existing_consumer_group(self, redis_consumer):
        await redis_consumer.create_group()

        # Should not raise BUSYGROUP
        await redis_consumer.create_group()
        groups = await redis_consumer.redis.xinfo_groups("jobs")

        assert len(groups) == 1
