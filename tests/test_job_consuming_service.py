import pytest

from job_distribution.services.job_consuming_service import consume_jobs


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

    @pytest.mark.asyncio
    async def test_consume_job_successfully(self, redis_consumer):
        await redis_consumer.create_group()

        job_id = "test-job-123"
        message_id = await redis_consumer.redis.xadd(
            "jobs",
            {"job_id": job_id},
        )

        consumed_jobs = await consume_jobs(redis_consumer)

        assert len(consumed_jobs) == 1
        assert consumed_jobs[0] == (message_id, job_id)
