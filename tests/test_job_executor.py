import pytest

from job_distribution.database.session import db
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.services.exceptions import NonRetryableJobError
from job_distribution.services.job_executor import execute_job
from job_distribution.services.job_service import create_job, get_job


class TestJobExecutor:

    @pytest.mark.asyncio
    async def test_execute_job_for_generate_report_job_type(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        result = await execute_job(job)

        assert result == "Monthly report for 12/2026"

    @pytest.mark.asyncio
    async def test_execute_job_for_unsupported_job_type(self):
        job = Job(
            name="Test monthly report",
            job_type="test-job-type",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        with pytest.raises(NonRetryableJobError, match="No handler registered"):
            await execute_job(job)

    # Integration test for both job creation and job execution
    @pytest.mark.asyncio
    async def test_create_retrieve_and_execute_job(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

        async with db() as session:
            result = await get_job(session, job.id)

        assert result is not None
        assert result.id == job.id

        result = await execute_job(result)

        assert result == "Monthly report for 12/2026"
