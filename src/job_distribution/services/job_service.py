from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.enums import JobStatus
from job_distribution.models.job import Job
from job_distribution.repositories.job_repository import JobRepository

repository = JobRepository()

async def create_job(
    session: AsyncSession,
    job: Job,
) -> Job:
    async with session.begin():
        return await repository.create(session, job)


async def get_job(
    session: AsyncSession,
    job_id: UUID,
) -> Job | None:
    return await repository.get_by_id(session, job_id)


async def get_pending_jobs(
    session: AsyncSession,
) -> list[Job]:
    return await repository.get_pending_jobs(session)


async def get_unpublished_jobs(
    session: AsyncSession,
) -> list[Job]:
    return await repository.get_unpublished_jobs(session)


async def update_job_status(
    session: AsyncSession,
    job_id: UUID,
    status: JobStatus,
) -> Job | None:
    async with session.begin():
        return await repository.update_status(session, job_id, status)


async def delete_job(
    session: AsyncSession,
    job_id: UUID,
) -> bool:
    async with session.begin():
        return await repository.delete(session, job_id)


async def mark_as_published(
    session: AsyncSession,
    job_id: UUID,
    publishing_token: UUID,
    expected_retry_at: datetime | None = None,
) -> bool:
    async with session.begin():
        return await repository.mark_as_published(
            session, 
            job_id,
            publishing_token,
            expected_retry_at,
        )


async def release_publication_claim(
    session: AsyncSession,
    job_id: UUID,
    publishing_token: UUID,
) -> bool:
    async with session.begin():
        return await repository.release_publication_claim(
            session,
            job_id,
            publishing_token,
        )


async def clear_retry_schedule(
    session: AsyncSession,
    job_id: UUID,
    expected_retry_at: datetime,
):
    async with session.begin():
        await repository.clear_retry_schedule(
            session,
            job_id,
            expected_retry_at,
        )


async def claim_unpublished_jobs(
    session: AsyncSession,
    publishing_token: UUID,
) -> list[Job]:
    async with session.begin():
        return await repository.claim_unpublished_jobs(
            session,
            publishing_token,
        )
