from job_distribution.redis.consumer import RedisConsumer


async def consume_jobs(
    consumer: RedisConsumer,
) -> list[tuple[str, str]]:
    messages = await consumer.consume()

    consumed_jobs = []

    for _, entries in messages:
        for message_id, data in entries:
            job_id = data.get("job_id")

            if job_id is None:
                raise ValueError("Message does not contain a job_id")

            consumed_jobs.append((message_id, job_id))

    return consumed_jobs
