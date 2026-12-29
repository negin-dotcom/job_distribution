import uuid

import pytest

from job_distribution.database.session import db
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.services.job_service import (
    claim_unpublished_jobs,
    create_job,
    delete_job,
    get_job,
    get_pending_jobs,
    mark_as_published,
    release_publication_claim,
    update_job_status,
)


class TestJobService:

    @pytest.mark.asyncio
    async def test_create_and_get_job_services(self):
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

        async with db() as session:
            result = await get_job(session, result.id)

        assert result is not None
        assert result.id == job.id
        assert result.name == "Test monthly report"
        assert result.job_type == "generate_report"
        assert result.creator == "admin"
        assert result.payload == {"month": 11, "year": 2026}
        assert result.status == JobStatus.PENDING
        assert result.priority == JobPriority.LOW

    @pytest.mark.asyncio
    async def test_get_nonexistent_job_service(self):
        async with db() as session:
            result = await get_job(session, uuid.uuid4())

        assert result is None 

    @pytest.mark.asyncio
    async def test_get_pending_jobs_service(self):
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
        job_names = {job.name for job in jobs}

        async with db() as session:
            for job in jobs:
                await create_job(session, job)

        async with db() as session:
            result = await get_pending_jobs(session)

        assert result is not None
        assert len(result) == 2

        result_names = {job.name for job in result}
        assert result_names == job_names

        assert all(job.status == JobStatus.PENDING for job in result)

    @pytest.mark.asyncio
    async def test_update_job_status_service(self):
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

        async with db() as session:
            result = await update_job_status(session, job.id, JobStatus.FAILED)

        assert result is not None 
        assert result.id == job.id 
        assert result.status == JobStatus.FAILED

    @pytest.mark.asyncio
    async def test_update_nonexistent_job_status_service(self):
        async with db() as session:
            result = await update_job_status(session, uuid.uuid4(), JobStatus.FAILED)
        
        assert result is None 

    @pytest.mark.asyncio
    async def test_delete_job_service(self):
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

        async with db() as session:
            result = await delete_job(session, job.id)

        assert result == True 

    @pytest.mark.asyncio
    async def test_delete_nonexistent_job_service(self):
        async with db() as session:
            result = await delete_job(session, uuid.uuid4())

        assert result == False

    @pytest.mark.asyncio
    async def test_mark_job_as_published_service(self):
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

        publishing_token = uuid.uuid4()

        async with db() as session:
            claimed_jobs = await claim_unpublished_jobs(
                session,
                publishing_token,
            )

            assert any(
                claimed_job.id == job.id 
                for claimed_job in claimed_jobs
            )

        async with db() as session:
            result = await mark_as_published(
                session,
                job.id,
                publishing_token,
            )

            assert result is True

        async with db() as session:
            result_job = await get_job(session, job.id)

        assert result_job is not None
        assert result_job.id == job.id
        assert result_job.published_at is not None 
        assert result_job.publishing_at is None
        assert result_job.publishing_token is None 

    @pytest.mark.asyncio
    async def test_claim_unpublished_jobs_service(self):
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

        publishing_token = uuid.uuid4()

        async with db() as session:
            result = await claim_unpublished_jobs(
                session,
                publishing_token,
            )

        assert len(result) == 1
        assert result[0].id == job.id 
        assert result[0].publishing_at is not None 
        assert result[0].publishing_token == publishing_token
        assert result[0].published_at is None 

    @pytest.mark.asyncio
    async def test_claim_unpublished_jobs_service_with_no_jobs(self):
        publishing_token = uuid.uuid4()

        async with db() as session:
            result = await claim_unpublished_jobs(
                session,
                publishing_token,
            )

        assert result == []

    @pytest.mark.asyncio
    async def test_claim_unpublished_jobs_service_persists_claim(self):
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

        publishing_token = uuid.uuid4()

        async with db() as session:
            await claim_unpublished_jobs(
                session,
                publishing_token,
            )

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None 
        assert result.publishing_at is not None 
        assert result.publishing_token == publishing_token
        assert result.published_at is None

    @pytest.mark.asyncio
    async def test_mark_job_as_published_service_with_wrong_token(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

        correct_token = uuid.uuid4()
        wrong_token = uuid.uuid4()

        async with db() as session:
            await claim_unpublished_jobs(session, correct_token)

        async with db() as session:
            result = await mark_as_published(
                session,
                job.id,
                wrong_token,
            )

        async with db() as session:
            result_job = await get_job(session, job.id)

        assert result is False
        assert result_job is not None
        assert result_job.published_at is None
        assert result_job.publishing_token == correct_token

    @pytest.mark.asyncio
    async def test_release_publication_claim_service(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

        publishing_token = uuid.uuid4()

        async with db() as session:
            await claim_unpublished_jobs(session, publishing_token)

        async with db() as session:
            result = await release_publication_claim(
                session,
                job.id,
                publishing_token,
            )

            assert result is True

        async with db() as session:
            result_job = await get_job(session, job.id)

        assert result_job is not None
        assert result_job.publishing_at is None
        assert result_job.publishing_token is None
        assert result_job.published_at is None
