from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.enums import JobStatus
from job_distribution.redis.publisher import RedisPublisher
from job_distribution.services.job_service import (
    clear_retry_schedule,
    get_unpublished_jobs,
    mark_as_published,
)


async def publish_unpublished_jobs(
    session: AsyncSession,
    publisher: RedisPublisher,
) -> None:
    unpublished_jobs = await get_unpublished_jobs(session)
    jobs_to_publish = [
        (job.id, job.status, job.next_retry_at)
        for job in unpublished_jobs
    ]
    await session.rollback()   # To end the transaction.

    for job_id, job_status, retry_at in jobs_to_publish:
        await publisher.publish(str(job_id))

        if job_status == JobStatus.PENDING:
            await mark_as_published(session, job_id)

        elif job_status == JobStatus.QUEUED and retry_at is not None:
            await clear_retry_schedule(
                session,
                job_id,
                retry_at,
            )
