import pytest

from job_distribution.database.session import db
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.services.job_publishing_service import publish_unpublished_jobs
from job_distribution.services.job_service import (
    create_job,
    get_job,
    get_unpublished_jobs,
)


class TestJobPublishingService:

    @pytest.mark.asyncio
    async def test_publish_unpublished_jobs_service(self, redis_publisher):
        job_1 = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        job_2 = Job(
            name="Test monthly report 2",
            job_type="generate_report_2",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        jobs = [job_1, job_2]

        async with db() as session:
            for job in jobs:
                await create_job(session, job)

        async with db() as session:
            result = await get_unpublished_jobs(session)

        assert result is not None 
        assert len(result) == 2

        published_at_values = [job.published_at for job in result]

        assert published_at_values == [None, None]

        async with db() as session:
            await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
            result = await get_unpublished_jobs(session)

        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_publish_unpublished_jobs_service_with_no_job(self, redis_publisher):
        async with db() as session:
            result = await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
            result = await get_unpublished_jobs(session)

        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_publish_unpublished_jobs_service_with_a_single_job(self, redis_publisher):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None
        assert result.id == job.id 
        assert result.status == JobStatus.PENDING
        assert result.published_at is None

        async with db() as session:
            await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
             result = await get_unpublished_jobs(session)

        assert len(result) == 0

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None 
        assert result.id == job.id 
        assert result.status == JobStatus.PENDING
        assert result.published_at is not None
