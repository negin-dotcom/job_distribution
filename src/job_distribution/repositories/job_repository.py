
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.job import Job


class JobRepository:
    """This class is responsible for database actions."""
    
    async def create(
        self,
        session: AsyncSession,
        job: Job
    ) -> Job:
        session.add(job)
        await session.flush()

        return job

    async def get_by_id(
        self,
        session: AsyncSession,
        job_id: UUID,
    ) -> Job | None:
        result = await session.get(Job, job_id)

        return result
