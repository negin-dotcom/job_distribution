from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.job import Job
from job_distribution.redis.consumer import RedisConsumer
from job_distribution.services.job_executor import execute_job
from job_distribution.services.job_service import get_job


async def consume_jobs(
    consumer: RedisConsumer,
) -> list[tuple[str, str]]:
    messages = await consumer.consume()

    consumed_jobs = []

    for _, entries in messages:
        for message_id, data in entries:
            job_id = data.get("job_id")

            if not job_id:   # Handles missing and empty values.
                raise ValueError("Message does not contain a valid job_id")

            try:
                job_id = str(UUID(job_id))    # Handles invalid uuids.
            except ValueError:
                raise ValueError("Invalid job_id format")

            consumed_jobs.append((message_id, job_id))

    return consumed_jobs


async def consume_job(
    session: AsyncSession,
    job_id: UUID
) -> Job | None:
    job = await get_job(session, job_id)

    if job is None:
        return None 

    return job


async def process_consumed_jobs(
    redis_consumer: RedisConsumer,
    session: AsyncSession,
) -> list[str]:
    # Fetch Redis
    messages = await consume_jobs(redis_consumer)

    execution_results = []

    for message_id, job_id in messages:
        job = await consume_job(session, UUID(job_id))   # Fetch PostgreSQL

        if job is None:
            continue 

        result = await execute_job(job)   # Execute job

        # Acknowledge executed job
        await redis_consumer.acknowledge(message_id)
        
        execution_results.append(result)

    return execution_results
