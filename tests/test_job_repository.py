import uuid
from datetime import UTC, datetime, timedelta

import pytest

from job_distribution.database.session import db
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.repositories.job_repository import JobRepository


class TestJobRepository:
    def setup_method(self):
        self.repository = JobRepository()

    @pytest.mark.asyncio
    async def test_create_and_get_job(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            result = await self.repository.get_by_id(session, job.id)

        assert result is not None
        assert result.id == job.id 
        assert result.name == "Test monthly report"
        assert result.payload == {"month": 11, "year": 2026}

    @pytest.mark.asyncio
    async def test_get_nonexistent_job(self):
        async with db() as session:
            result = await self.repository.get_by_id(
                session,
                uuid.uuid4()
            )

        assert result is None

    @pytest.mark.asyncio
    async def test_get_pending_jobs(self):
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

        async with db() as session, session.begin():
            for job in jobs:
                await self.repository.create(session, job)

        async with db() as session:
            result = await self.repository.get_pending_jobs(session)

        assert result is not None
        assert len(result) == 2

        result_names = {job.name for job in result}
        assert result_names == job_names

        assert all(job.status == JobStatus.PENDING for job in result)

    @pytest.mark.asyncio
    async def test_update_job_status(self):
        # Create a job with a pending status.
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            result = await self.repository.get_by_id(session, job.id) 

        assert result is not None
        assert result.id == job.id
        assert result.status == JobStatus.PENDING

        # Update the returned job's status.
        async with db() as session, session.begin():
            await self.repository.update_status(
                session, 
                job.id,
                JobStatus.COMPLETED
            )

        async with db() as session:
            result = await self.repository.get_by_id(session, job.id) 

        assert result is not None
        assert result.id == job.id
        assert result.status == JobStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_update_nonexistent_job_status(self):
        async with db() as session, session.begin():
            result = await self.repository.update_status(
                session,
                uuid.uuid4(),
                JobStatus.COMPLETED
            )

        assert result is None

    @pytest.mark.asyncio 
    async def test_delete_job(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            result = await self.repository.get_by_id(session, job.id)

        assert result is not None 
        assert result.id == job.id

        async with db() as session, session.begin():
            result = await self.repository.delete(session, job.id)

        assert result == True

    @pytest.mark.asyncio
    async def test_delete_nonexistent_job(self):
        async with db() as session, session.begin():
            result = await self.repository.delete(session, uuid.uuid4())

        assert result == False 

    @pytest.mark.asyncio
    async def test_mark_as_published_job(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        publishing_token = uuid.uuid4()

        async with db() as session, session.begin():
            claimed_jobs = await self.repository.claim_unpublished_jobs(
                session, 
                publishing_token,
            )

            assert any(
                claimed_job.id == job.id 
                for claimed_job in claimed_jobs
            )

        async with db() as session, session.begin():
            result = await self.repository.mark_as_published(
                session, 
                job.id,
                publishing_token,
            )

            assert result is True

        async with db() as session:
            result_job = await self.repository.get_by_id(session, job.id)

        assert result_job is not None
        assert result_job.id == job.id
        assert result_job.published_at is not None 
        assert result_job.publishing_at is None 
        assert result_job.publishing_token is None


    @pytest.mark.asyncio
    async def test_get_unpublished_jobs_returns_pending_unpublished_jobs(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            unpublished_jobs = await self.repository.get_unpublished_jobs(
                session
            )

        assert any(
            unpublished_job.id == job.id
            for unpublished_job in unpublished_jobs
        )

    @pytest.mark.asyncio
    async def test_get_unpublished_jobs_returns_due_retry_jobs(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            next_retry_at=datetime.now(UTC) - timedelta(seconds=10),
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            unpublished_jobs = await self.repository.get_unpublished_jobs(
                session
            )

        assert any(
            unpublished_job.id == job.id
            for unpublished_job in unpublished_jobs
        )

    @pytest.mark.asyncio
    async def test_get_unpublished_jobs_excludes_future_retry_jobs(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            next_retry_at=datetime.now(UTC) + timedelta(seconds=10),
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            unpublished_jobs = await self.repository.get_unpublished_jobs(
                session
            )

        assert all(
            unpublished_job.id != job.id
            for unpublished_job in unpublished_jobs
        )

    @pytest.mark.asyncio
    async def test_get_unpublished_jobs_excludes_queued_jobs_without_retry_timestamp(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            next_retry_at=None,
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        async with db() as session:
            unpublished_jobs = await self.repository.get_unpublished_jobs(
                session
            )

        assert all(
            unpublished_job.id != job.id
            for unpublished_job in unpublished_jobs
        )

    @pytest.mark.asyncio
    async def test_claim_unpublished_jobs(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        publishing_token = uuid.uuid4()

        async with db() as session, session.begin():
            claimed_jobs = await self.repository.claim_unpublished_jobs(
                session, 
                publishing_token
            )

            assert any(
                claimed_job.id == job.id
                for claimed_job in claimed_jobs
            )

            claimed_job = claimed_jobs[0]

            assert claimed_job.id == job.id 
            assert claimed_job.publishing_at is not None 
            assert claimed_job.publishing_token == publishing_token

        async with db() as session:
            result = await self.repository.get_by_id(session, job.id)

        assert result is not None 
        assert result.publishing_at is not None 
        assert result.published_at is None 
        assert result.publishing_token == publishing_token

    @pytest.mark.asyncio
    async def test_claim_unpublished_jobs_excludes_active_claims(self):
        existing_token = uuid.uuid4()

        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
            publishing_at=datetime.now(UTC),
            publishing_token=existing_token,
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        new_token = uuid.uuid4()

        async with db() as session, session.begin():
            claimed_jobs = await self.repository.claim_unpublished_jobs(
                session,
                new_token,
            )

        assert all(claimed_job.id != job.id for claimed_job in claimed_jobs)

        async with db() as session:
            result = await self.repository.get_by_id(session, job.id)

        assert result is not None 
        assert result.publishing_token == existing_token

    @pytest.mark.asyncio
    async def test_mark_as_published_with_wrong_token(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        correct_token = uuid.uuid4()
        wrong_token = uuid.uuid4()

        async with db() as session, session.begin():
            await self.repository.claim_unpublished_jobs(
                session, 
                correct_token,
            )

        async with db() as session, session.begin():
            result = await self.repository.mark_as_published(
                session,
                job.id,
                wrong_token,
            )

        async with db() as session:
            result_job = await self.repository.get_by_id(session, job.id)

        assert result is False 
        assert result_job is not None 
        assert result_job.published_at is None 
        assert result_job.publishing_token == correct_token 
        assert result_job.publishing_at is not None

    @pytest.mark.asyncio
    async def test_mark_as_published_nonexistent_job(self):
        job_id = uuid.uuid4()
        publishing_token = uuid.uuid4()

        async with db() as session, session.begin():
            result = await self.repository.mark_as_published(
                session, 
                job_id,
                publishing_token,
            )

        assert result is False

    @pytest.mark.asyncio
    async def test_release_publication_claim(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
        )

        async with db() as session, session.begin():
            await self.repository.create(session, job)

        token = uuid.uuid4()

        async with db() as session, session.begin():
            await self.repository.claim_unpublished_jobs(session, token)

        async with db() as session, session.begin():
            result = await self.repository.release_publication_claim(
                session,
                job.id,
                token,
            )

            assert result is True

        async with db() as session:
            result_job = await self.repository.get_by_id(session, job.id)
        
        assert result_job is not None
        assert result_job.publishing_at is None
        assert result_job.publishing_token is None
        assert result_job.published_at is None
