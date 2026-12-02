from redis.asyncio import Redis


class RedisPublisher:
    def __init__(self, redis_client: Redis):
        self.redis = redis_client

    async def publish(self, job_id: str) -> str:
        message_id = await self.redis.xadd(
            "jobs",
            {"job_id": job_id},
        )

        return message_id.decode() if isinstance(message_id, bytes) else message_id
