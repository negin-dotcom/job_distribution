import uuid

import pytest
from redis.asyncio import Redis

from job_distribution.database.session import db
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.redis.publisher import RedisPublisher
from job_distribution.services.job_service import create_job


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

    @pytest.mark.asyncio
    async def test_redis_publisher(self, redis_client: Redis):
        redis_publisher = RedisPublisher(redis_client=redis_client)

        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session:
            result = await create_job(session, job)

        assert result is not None
        assert result.id == job.id

        message_id = await redis_publisher.publish(str(job.id))

        try:
            messages = await redis_client.xrange("jobs", message_id, message_id)

            assert messages is not None 
            assert len(messages) == 1

            message = messages[0]

            assert message[1] is not None
            assert message[1]["job_id"] == str(job.id)

        finally:
            await redis_client.xdel("jobs", message_id)
