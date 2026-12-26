from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.enums import JobExecutionStatus, JobStatus
from job_distribution.models.job import Job
from job_distribution.models.job_execution import JobExecution
from job_distribution.repositories.job_execution_repository import (
    JobExecutionRepository,
)
from job_distribution.repositories.job_repository import JobRepository
from job_distribution.services.exceptions import NonRetryableJobError
from job_distribution.services.job_executor import execute_job
from job_distribution.services.retry_policy import calculate_retry_delay

repository = JobExecutionRepository()
job_repository = JobRepository()


async def update_job_execution_status(
    session: AsyncSession,
    job_execution_id: UUID,
    status: JobExecutionStatus,
) -> JobExecution | None:
    async with session.begin():
        job_execution = await repository.update_status(
            session, job_execution_id, status 
        ) 

        if job_execution is None:
            return None 

        if status in {
            JobExecutionStatus.COMPLETED,
            JobExecutionStatus.FAILED,
        }:
            job_execution.finished_at = datetime.now(UTC)

        return job_execution


async def get_job_executions(
    session: AsyncSession,
    job_id: UUID,
) -> list[JobExecution]:
    return await repository.get_by_job_id(session, job_id)


async def start_job_execution(
    session: AsyncSession,
    job_id: UUID,
) -> tuple[Job, JobExecution] | None:
    async with session.begin():
        job = await job_repository.claim_for_execution(
            session, job_id
        )

        if job is None:
            return None 

        job_execution = JobExecution(
            job_id=job_id,
            status=JobExecutionStatus.PROCESSING,
            started_at=datetime.now(UTC),
            attempt_number=job.retry_count + 1,
        )

        execution = await repository.create(session, job_execution)

        return job, execution


async def finish_job_execution(
    session: AsyncSession,
    job_id: UUID,
    execution_id: UUID,
    status: JobStatus,
    execution_status: JobExecutionStatus,
    increment_retry: bool = False,
    next_retry_at: datetime | None = None,
) -> None:
    # To maintain only one session, services are not used.
    async with session.begin():
        job = await job_repository.update_status(
            session, job_id, status
        )

        execution = await repository.update_status(
            session, execution_id, execution_status
        )

        if job is None or execution is None:
            raise ValueError("Job or job execution not found")

        if increment_retry:
            job.retry_count += 1
        
        job.next_retry_at = next_retry_at

        if execution_status in {
                JobExecutionStatus.COMPLETED,
                JobExecutionStatus.FAILED,
            }:
                execution.finished_at = datetime.now(UTC)

        await session.flush()
        

async def run_job(
    session: AsyncSession,
    job_id: UUID,
) -> str | None:
    result = await start_job_execution(session, job_id)

    if result is None:
        return None 

    job, execution = result

    try:
        handler_result = await execute_job(job)

    except NonRetryableJobError:
        await finish_job_execution(
            session=session,
            job_id=job.id,
            execution_id=execution.id,
            status=JobStatus.FAILED,
            execution_status=JobExecutionStatus.FAILED,
        )
        raise
    
    except Exception:
        if job.retry_count < job.max_retries:
            job_status = JobStatus.QUEUED
            increment_retry = True

            retry_count = job.retry_count + 1
            delay = calculate_retry_delay(retry_count)
            next_retry_at = datetime.now(UTC) + timedelta(seconds=delay)
        else:
            job_status = JobStatus.FAILED
            increment_retry = False
            next_retry_at = None

        await finish_job_execution(
            session=session,
            job_id=job.id,
            execution_id=execution.id,
            status=job_status,
            execution_status=JobExecutionStatus.FAILED,
            increment_retry=increment_retry,
            next_retry_at=next_retry_at
        )
        raise

    await finish_job_execution(
        session=session,
        job_id=job.id,
        execution_id=execution.id,
        status=JobStatus.COMPLETED,
        execution_status=JobExecutionStatus.COMPLETED,
    )

    return handler_result
