from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.redis.publisher import RedisPublisher
from job_distribution.services.job_service import (
    get_unpublished_jobs,
    mark_as_published,
)


async def publish_unpublished_jobs(
    session: AsyncSession,
    publisher: RedisPublisher,
) -> None:
    unpublished_jobs = await get_unpublished_jobs(session)
    unpublished_job_ids = [job.id for job in unpublished_jobs]
    await session.rollback()   # To end the transaction.

    for job_id in unpublished_job_ids:
        await publisher.publish(str(job_id))
        await mark_as_published(session, job_id)
