from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest

import job_distribution.services.job_publishing_service as publishing_service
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

    @pytest.mark.asyncio
    async def test_publish_due_retry_job(self, redis_publisher):
        retry_at = datetime.now(UTC) - timedelta(seconds=10)
        
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            published_at=datetime.now(UTC) - timedelta(minutes=5),
            next_retry_at=retry_at,
        )

        async with db() as session:
            await create_job(session, job)

        async with db() as session:
            await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None 
        assert result.status == JobStatus.QUEUED
        assert result.next_retry_at is None
        assert result.published_at is not None

    @pytest.mark.asyncio
    async def test_publish_future_retry_job_is_not_published(self, redis_publisher):
        retry_at = datetime.now(UTC) + timedelta(minutes=5)
                
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            published_at=datetime.now(UTC) - timedelta(minutes=5),
            next_retry_at=retry_at,
        )

        async with db() as session:
            await create_job(session, job)

        async with db() as session:
            await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None 
        assert result.status == JobStatus.QUEUED
        assert result.next_retry_at == retry_at

    @pytest.mark.asyncio
    async def test_publish_retry_does_not_clear_new_schedule(self, redis_publisher):
        original_retry_at = datetime.now(UTC) - timedelta(seconds=10)
        new_retry_at = datetime.now(UTC) + timedelta(minutes=2)
                        
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            published_at=datetime.now(UTC) - timedelta(minutes=5),
            next_retry_at=original_retry_at,
        )

        async with db() as session:
            await create_job(session, job)

        expected_retry_at = original_retry_at

        # Simulate a worker scheduling a newer retry.
        async with db() as session:
            result = await get_job(session, job.id)
            assert result is not None 
            result.next_retry_at = new_retry_at
            await session.commit()

        async with db() as session:
            from job_distribution.services.job_service import clear_retry_schedule

            await clear_retry_schedule(
                session,
                job.id,
                expected_retry_at,
            )

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None 
        assert result.next_retry_at == new_retry_at

    @pytest.mark.asyncio
    async def test_publish_failure_releases_claim(
        self,
        redis_publisher,
        monkeypatch: pytest.MonkeyPatch,
    ):
        job = Job(
            name="Test publication failure",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

        monkeypatch.setattr(
            redis_publisher,
            "publish",
            AsyncMock(side_effect=RuntimeError("Redis unavailable"))
        )

        async with db() as session:
            with pytest.raises(
                RuntimeError, match="Redis unavailable"
            ):
                await publish_unpublished_jobs(session, redis_publisher)

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None
        assert result.published_at is None
        assert result.publishing_at is None
        assert result.publishing_token is None

    @pytest.mark.asyncio
    async def test_publish_finalization_failure(
        self,
        redis_publisher,
        monkeypatch: pytest.MonkeyPatch,
    ):
        job = Job(
            name="Test finalization failure",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

        publish_mock = AsyncMock()
        monkeypatch.setattr(
            redis_publisher,
            "publish",
            publish_mock,
        )

        monkeypatch.setattr(
            publishing_service,
            "mark_as_published",
            AsyncMock(return_value=False),
        )

        async with db() as session:
            with pytest.raises(RuntimeError, match="Could not finalize"):
                await publish_unpublished_jobs(session, redis_publisher)

        publish_mock.assert_awaited_once_with(str(job.id))
