from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.redis.client import redis_client
from job_distribution.redis.publisher import RedisPublisher
from job_distribution.services.job_service import (
    get_unpublished_jobs,
    mark_as_published,
)

redis_publisher = RedisPublisher(redis_client=redis_client)

async def publish_unpublished_jobs(
    session: AsyncSession
) -> None:
    unpublished_jobs = await get_unpublished_jobs(session)
    unpublished_job_ids = [job.id for job in unpublished_jobs]
    await session.rollback()   # To end the transaction.

    for job_id in unpublished_job_ids:
        await redis_publisher.publish(str(job_id))
        await mark_as_published(session, job_id)
