import uuid

import pytest

from job_distribution.database.session import db
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.services.job_consuming_service import (
    consume_jobs,
    process_consumed_jobs,
)
from job_distribution.services.job_publishing_service import publish_unpublished_jobs
from job_distribution.services.job_service import (
    create_job,
    get_job,
    get_unpublished_jobs,
)


class TestJobConsumingService:

    # Redis consumer tests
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

    # Message consumption tests
    @pytest.mark.asyncio
    async def test_consume_job_successfully(self, redis_consumer):
        await redis_consumer.create_group()

        job_id = str(uuid.uuid4())
        message_id = await redis_consumer.redis.xadd(
            "jobs",
            {"job_id": job_id},
        )

        consumed_jobs = await consume_jobs(redis_consumer)

        assert len(consumed_jobs) == 1
        assert consumed_jobs[0] == (message_id, job_id)

    @pytest.mark.asyncio
    async def test_consume_jobs_with_empty_job_id(self, redis_consumer):
        await redis_consumer.create_group()

        await redis_consumer.redis.xadd("jobs", {"job_id": ""})

        with pytest.raises(ValueError, match="valid job_id"):
            await consume_jobs(redis_consumer)

    @pytest.mark.asyncio
    async def test_consume_jobs_with_invalid_uuid_as_job_id(self, redis_consumer):
        await redis_consumer.create_group()

        await redis_consumer.redis.xadd("jobs", {"job_id": "hello"})

        with pytest.raises(ValueError, match="Invalid job_id"):
            await consume_jobs(redis_consumer)

    # Complete workflow integration test
    @pytest.mark.asyncio
    async def test_process_consumed_jobs_successfully(
        self, 
        redis_publisher, 
        redis_consumer
    ):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        # First of all, create a Redis consumer group 
        await redis_consumer.create_group()
        
        # Create a job in the database
        async with db() as session:
            await create_job(session, job)

        async with db() as session:
            retrieved_job = await get_job(session, job.id)

        assert retrieved_job is not None
        assert retrieved_job.id == job.id

        # Publish all unpublished jobs to Redis
        async with db() as session:
            await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
            unpublished_jobs = await get_unpublished_jobs(session)

        assert len(unpublished_jobs) == 0

        async with db() as session:
            execution_results = await process_consumed_jobs(redis_consumer, session)

        assert execution_results == ["Monthly report for 12/2026"]

        pending = await redis_consumer.redis.xpending(
            "jobs",
            "job_workers",
        )

        assert pending["pending"] == 0
