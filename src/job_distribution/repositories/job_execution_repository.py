from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.enums import JobExecutionStatus
from job_distribution.models.job_execution import JobExecution


class JobExecutionRepository:
    """This class is responsible for database job execution actions."""

    async def create(
        self,
        session: AsyncSession,
        job_execution: JobExecution,
    ) -> JobExecution:
        session.add(job_execution)

        await session.flush()

        return job_execution

    async def update_status(
        self,
        session: AsyncSession,
        job_execution_id: UUID,
        status: JobExecutionStatus,
    ) -> JobExecution | None:
        job_execution = await session.get(JobExecution, job_execution_id)

        if job_execution is None:
            return None 

        job_execution.status = status 
        await session.flush()

        return job_execution 

    async def get_by_job_id(
        self, 
        session: AsyncSession,
        job_id: UUID,
    ) -> list[JobExecution]:
        query = (
            select(JobExecution)
            .where(JobExecution.job_id == job_id)
            .order_by(JobExecution.attempt_number)
        )

        result = await session.execute(query)

        return list(result.scalars().all())
