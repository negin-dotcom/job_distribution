import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.redis.publisher import RedisPublisher
from job_distribution.services.job_service import (
    claim_unpublished_jobs,
    mark_as_published,
    release_publication_claim,
)


async def publish_unpublished_jobs(
    session: AsyncSession,
    publisher: RedisPublisher,
) -> None:
    publishing_token = uuid.uuid4()

    claimed_jobs = await claim_unpublished_jobs(
        session,
        publishing_token,
    )

    jobs_to_publish = [
        (job.id, job.next_retry_at)
        for job in claimed_jobs
    ]

    for job_id, retry_at in jobs_to_publish:
        try:
            await publisher.publish(str(job_id))

        except Exception:
            await release_publication_claim(
                session,
                job_id,
                publishing_token,
            )
            raise 

        finalized = await mark_as_published(
            session,
            job_id,
            publishing_token,
            expected_retry_at=retry_at,
        )

        if not finalized:
            raise RuntimeError(
                f"Could nt finalized publication for job {job_id}"
            )
    
    # unpublished_jobs = await get_unpublished_jobs(session)
    # jobs_to_publish = [
    #     (job.id, job.status, job.next_retry_at)
    #     for job in unpublished_jobs
    # ]
    # await session.rollback()   # To end the transaction.

    # for job_id, job_status, retry_at in jobs_to_publish:
    #     await publisher.publish(str(job_id))

    #     if job_status == JobStatus.PENDING:
    #         await mark_as_published(session, job_id)

    #     elif job_status == JobStatus.QUEUED and retry_at is not None:
    #         await clear_retry_schedule(
    #             session,
    #             job_id,
    #             retry_at,
    #         )
