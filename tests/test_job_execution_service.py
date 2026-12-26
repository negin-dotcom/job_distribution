from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from job_distribution.database.session import db
from job_distribution.models.enums import JobExecutionStatus, JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.models.job_execution import JobExecution
from job_distribution.services.exceptions import NonRetryableJobError, RetryableJobError
from job_distribution.services.job_execution_service import (
    finish_job_execution,
    get_job_executions,
    run_job,
    start_job_execution,
    update_job_execution_status,
)
from job_distribution.services.job_service import create_job


async def failing_handler(job: Job) -> str:
    raise RuntimeError("Handler failed")


async def non_retryable_handler(job: Job) -> str:
    raise NonRetryableJobError("Cannot retry this job")


async def retryable_handler(job: Job) -> str:
    raise RetryableJobError("Temporary failure")


class TestJobExecutionService:

    @pytest.mark.asyncio
    async def test_start_job_execution_successfully(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
            retry_count=2
        )

        async with db() as session:
            await create_job(session, job)

            _, job_execution = await start_job_execution(session, job.id)

            assert job_execution is not None

            persisted_execution = await session.get(JobExecution, job_execution.id)

            updated_job = await session.get(Job, job.id)

        assert job_execution.job_id == job.id 
        assert job_execution.status == JobExecutionStatus.PROCESSING
        assert job_execution.attempt_number == 3
        assert job_execution.started_at is not None
        assert job_execution.started_at.tzinfo is not None
        assert job_execution.id is not None
        assert persisted_execution is not None

        assert updated_job is not None
        assert updated_job.status == JobStatus.RUNNING

    @pytest.mark.asyncio
    async def test_cannot_start_execution_for_pending_job(self):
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

            result = await start_job_execution(session, job.id)
            persisted_job = await session.get(Job, job.id)
            executions = await get_job_executions(session, job.id)

        assert result is None
        assert persisted_job is not None 
        assert persisted_job.status == JobStatus.PENDING
        assert len(executions) == 0

    @pytest.mark.asyncio
    async def test_cannot_claim_same_job_twice(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)
            first_result = await start_job_execution(session, job.id)
            second_result = await start_job_execution(session, job.id)
            executions = await get_job_executions(session, job.id)

        assert first_result is not None 
        assert second_result is None

        _, first_execution = first_result

        assert first_execution is not None
        assert len(executions) == 1

    @pytest.mark.asyncio
    async def test_update_job_execution_status(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

            _, job_execution = await start_job_execution(session, job.id)
            assert job_execution is not None

            started_at = job_execution.started_at
            updated_execution = await update_job_execution_status(
                session, 
                job_execution.id, 
                JobExecutionStatus.COMPLETED,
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
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

            _, job_execution = await start_job_execution(session, job.id)
            assert job_execution is not None

            started_at = job_execution.started_at
            updated_execution = await update_job_execution_status(
                session, 
                job_execution.id, 
                JobExecutionStatus.FAILED
            )

        assert updated_execution is not None
        assert updated_execution.job_id == job.id 
        assert updated_execution.attempt_number == 1
        assert updated_execution.status == JobExecutionStatus.FAILED
        assert updated_execution.finished_at is not None
        assert updated_execution.finished_at.tzinfo is not None
        assert updated_execution.started_at == started_at

    @pytest.mark.asyncio
    async def test_cannot_create_two_processing_executions_for_same_job(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

            first_execution = JobExecution(
                job_id=job.id,
                status=JobExecutionStatus.PROCESSING,
                attempt_number=1,
            )

            second_execution = JobExecution(
                job_id=job.id,
                status=JobExecutionStatus.PROCESSING,
                attempt_number=2,
            )

            session.add(first_execution)
            await session.flush()

            session.add(second_execution)

            with pytest.raises(IntegrityError):
                await session.flush()

            await session.rollback()

    @pytest.mark.asyncio
    async def test_finish_job_execution_success(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

            result = await start_job_execution(session, job.id)
            assert result is not None

            job, execution = result 

            await finish_job_execution(
                session, 
                job.id,
                execution.id,
                JobStatus.COMPLETED,
                JobExecutionStatus.COMPLETED,
            )

            await session.refresh(job)
            await session.refresh(execution)

            assert job.status == JobStatus.COMPLETED
            assert execution.status == JobExecutionStatus.COMPLETED
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_finish_job_execution_failed(self):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW
        )

        async with db() as session:
            await create_job(session, job)

            result = await start_job_execution(session, job.id)
            assert result is not None

            job, execution = result 

            await finish_job_execution(
                session, 
                job.id,
                execution.id,
                JobStatus.FAILED,
                JobExecutionStatus.FAILED,
            )

            await session.refresh(job)
            await session.refresh(execution)

            assert job.status == JobStatus.FAILED
            assert execution.status == JobExecutionStatus.FAILED
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_finish_job_execution_missing_job(self):
        job = Job(
            name="Test report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

            result = await start_job_execution(session, job.id)
            assert result is not None

            _, execution = result

            with pytest.raises(ValueError):
                await finish_job_execution(
                    session, 
                    uuid4(),
                    execution.id,
                    JobStatus.FAILED,
                    JobExecutionStatus.FAILED,
                )

            await session.refresh(execution)

            assert execution.status == JobExecutionStatus.PROCESSING
            assert execution.finished_at is None 

    @pytest.mark.asyncio
    async def test_finish_job_execution_missing_execution(self):
        job = Job(
            name="Test report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

            result = await start_job_execution(session, job.id)
            assert result is not None

            job, _ = result

            with pytest.raises(ValueError):
                await finish_job_execution(
                    session, 
                    job.id,
                    uuid4(),
                    JobStatus.FAILED,
                    JobExecutionStatus.FAILED,
                )

            await session.refresh(job)

            assert job.status == JobStatus.RUNNING

    @pytest.mark.asyncio
    async def test_run_job_success(self):
        job = Job(
            name="Test report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED,
            priority=JobPriority.LOW,
        )

        async with db() as session:
            await create_job(session, job)

            result = await run_job(session, job.id)

            await session.refresh(job)

            executions = await get_job_executions(session, job.id)
            execution = executions[0]

            assert result == "Monthly report for 11/2026"
            assert job.status == JobStatus.COMPLETED
            assert job.next_retry_at is None
            assert execution.status == JobExecutionStatus.COMPLETED
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_run_job_handler_failure(self, monkeypatch: pytest.MonkeyPatch):
        async with db() as session:
            job = Job(
                name="Test Failure",
                job_type="generate_report",
                creator="test admin",
                payload={},
                status=JobStatus.QUEUED,
            )

            await create_job(session, job)
            await session.commit()   # To end the session.

            monkeypatch.setattr(
                "job_distribution.services.job_executor.get_handler",
                lambda job_type: failing_handler,
            )

            with pytest.raises(RuntimeError, match="Handler failed"):
                await run_job(session, job.id)

            await session.refresh(job)

            assert job.status == JobStatus.QUEUED

            executions = await get_job_executions(session, job.id)

            assert len(executions) == 1

            execution = executions[0]

            assert execution.status == JobExecutionStatus.FAILED
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_run_job_unknown_handler(self):
        job_type = "unknown_job_type"
        async with db() as session:
            job = Job(
                name="Unknown Handler Test",
                job_type=job_type,
                creator="test admin",
                payload={},
                status=JobStatus.QUEUED,
            )

            await create_job(session, job)
            await session.commit()

            with pytest.raises(
                NonRetryableJobError,
                match=f"No handler registered for: {job_type}"
            ):
                await run_job(session, job.id)

            await session.refresh(job)
            assert job.status == JobStatus.FAILED

            executions = await get_job_executions(session, job.id)
            assert len(executions) == 1

            execution = executions[0]

            assert execution.status == JobExecutionStatus.FAILED
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_run_job_not_claimable(self):
        async with db() as session:
            job = Job(
                name="Not Claimable Test",
                job_type="generate_report",
                creator="test admin",
                payload={},
                status=JobStatus.RUNNING,
            )

            await create_job(session, job)
            await session.commit()

            result = await run_job(session, job.id)
            assert result is None 

            await session.refresh(job)

            assert job.status == JobStatus.RUNNING 

            executions = await get_job_executions(session, job.id)
            assert len(executions) == 0

    @pytest.mark.asyncio
    async def test_run_job_requeues_failed_job_when_retries_remaining(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED ,
            priority=JobPriority.LOW,
            retry_count=0,
            max_retries=3,
        )

        async with db() as session:
            await create_job(session, job)

            await session.commit()   # To end the session.
            
            monkeypatch.setattr(
                "job_distribution.services.job_executor.get_handler",
                lambda job_type: failing_handler,
            )

            with pytest.raises(RuntimeError, match="Handler failed"):
                await run_job(session, job.id)

            await session.refresh(job)
            
            assert job.status == JobStatus.QUEUED
            assert job.retry_count == 1
            assert job.next_retry_at is not None
            assert job.next_retry_at > datetime.now(UTC)

            executions = await get_job_executions(session, job.id)
             
            assert len(executions) == 1

            execution = executions[0]

            assert execution.status == JobExecutionStatus.FAILED
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_run_job_fails_when_retries_exhausted(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED ,
            priority=JobPriority.LOW,
            retry_count=3,
            max_retries=3,
        )

        async with db() as session:
            await create_job(session, job)

            await session.commit()   # To end the session.
            
            monkeypatch.setattr(
                "job_distribution.services.job_executor.get_handler",
                lambda job_type: failing_handler,
            )

            with pytest.raises(RuntimeError, match="Handler failed"):
                await run_job(session, job.id)

            await session.refresh(job)
            
            assert job.status == JobStatus.FAILED
            assert job.retry_count == 3
            assert job.next_retry_at is None

            executions = await get_job_executions(session, job.id)
                         
            assert len(executions) == 1

            execution = executions[0]

            assert execution.status == JobExecutionStatus.FAILED
            # initialization, first retry, second retry, third retry
            assert execution.attempt_number == 4   
            assert execution.finished_at is not None 

    @pytest.mark.asyncio
    async def test_run_job_does_not_retry_non_retryable_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED ,
            priority=JobPriority.LOW,
            retry_count=0,
            max_retries=3,
        )

        async with db() as session:
            await create_job(session, job)

            await session.commit()

            monkeypatch.setattr(
                "job_distribution.services.job_executor.get_handler",
                lambda job_type: non_retryable_handler,
            )

            with pytest.raises(NonRetryableJobError, match="Cannot retry this job"):
                await run_job(session, job.id)
            
            await session.refresh(job)

            assert job.status == JobStatus.FAILED
            assert job.retry_count == 0
            assert job.next_retry_at is None

            executions = await get_job_executions(session, job.id)
            
            assert len(executions) == 1

            execution = executions[0]
            assert execution.status == JobExecutionStatus.FAILED 
            assert execution.attempt_number == 1
            assert execution.finished_at is not None

    @pytest.mark.asyncio
    async def test_run_job_retries_when_retryable_error_occurs(
        self, 
        monkeypatch: pytest.MonkeyPatch,
    ):
        job = Job(
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 11, "year": 2026},
            status=JobStatus.QUEUED ,
            priority=JobPriority.LOW,
            retry_count=0,
            max_retries=3,
        )

        async with db() as session:
            await create_job(session, job)

            await session.commit()

            monkeypatch.setattr(
                "job_distribution.services.job_executor.get_handler",
                lambda job_type: retryable_handler,
            )

            with pytest.raises(RetryableJobError, match="Temporary failure"):
                await run_job(session, job.id)

            await session.refresh(job)
            
            assert job.status == JobStatus.QUEUED   
            assert job.retry_count == 1
            assert job.next_retry_at is not None
            assert job.next_retry_at > datetime.now(UTC)

            executions = await get_job_executions(session, job.id)
                        
            assert len(executions) == 1

            execution = executions[0]
            assert execution.status == JobExecutionStatus.FAILED 
            assert execution.attempt_number == 1
            assert execution.finished_at is not None
