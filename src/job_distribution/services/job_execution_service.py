from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.enums import JobExecutionStatus
from job_distribution.models.job_execution import JobExecution
from job_distribution.repositories.job_execution_repository import (
    JobExecutionRepository,
)
from job_distribution.repositories.job_repository import JobRepository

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
) -> JobExecution | None:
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

        return await repository.create(session, job_execution)
