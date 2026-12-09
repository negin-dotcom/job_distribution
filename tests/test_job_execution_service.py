import pytest

from job_distribution.database.session import db
from job_distribution.models.enums import JobExecutionStatus, JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.models.job_execution import JobExecution
from job_distribution.services.job_execution_service import (
    start_job_execution,
    update_job_execution_status,
)
from job_distribution.services.job_service import create_job


class TestJobExecutionService:

    @pytest.mark.asyncio
    async def test_start_job_execution_successfully(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
            retry_count=2
        )

        async with db() as session:
            await create_job(session, job)
            job_execution = await start_job_execution(session, job)
            persisted_execution = await session.get(JobExecution, job_execution.id)

        assert job_execution.job_id == job.id 
        assert job_execution.status == JobExecutionStatus.PROCESSING
        assert job_execution.attempt_number == 3
        assert job_execution.started_at is not None
        assert job_execution.started_at.tzinfo is not None
        assert job_execution.id is not None
        assert persisted_execution is not None

    @pytest.mark.asyncio
    async def test_update_job_execution_status(self):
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
            job_execution = await start_job_execution(session, job)
            started_at = job_execution.started_at
            updated_execution = await update_job_execution_status(
                session, job_execution.id, JobExecutionStatus.COMPLETED
            )

        assert updated_execution is not None
        assert updated_execution.job_id == job.id 
        assert updated_execution.attempt_number == 1
        assert updated_execution.status == JobExecutionStatus.COMPLETED
        assert updated_execution.finished_at is not None
        assert updated_execution.finished_at.tzinfo is not None
        assert updated_execution.started_at == started_at

    @pytest.mark.asyncio
    async def test_update_job_execution_status_failed(self):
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
            job_execution = await start_job_execution(session, job)
            started_at = job_execution.started_at
            updated_execution = await update_job_execution_status(
                session, job_execution.id, JobExecutionStatus.FAILED
            )

        assert updated_execution is not None
        assert updated_execution.job_id == job.id 
        assert updated_execution.attempt_number == 1
        assert updated_execution.status == JobExecutionStatus.FAILED
        assert updated_execution.finished_at is not None
        assert updated_execution.finished_at.tzinfo is not None
        assert updated_execution.started_at == started_at
        