import uuid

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
