from uuid import UUID

from job_distribution.redis.consumer import RedisConsumer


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
