from redis.asyncio import Redis
from redis.exceptions import ResponseError


class RedisConsumer:
    def __init__(
        self, 
        redis_client: Redis,
        consumer_name: str,
    ):
        self.redis = redis_client
        self.consumer_name = consumer_name

    async def create_group(self):
        try:
            await self.redis.xgroup_create(
                name="jobs",
                groupname="job_workers",
                id="$",
                mkstream=True,
            ) 
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def consume(self):
        result = await self.redis.xreadgroup(
            groupname="job_workers",
            consumername=self.consumer_name,
            streams={"jobs": ">"},   # New messages that haven't been delivered to a consumer in this group.
            count=1,   # Receive at most one message
            block=5000,   # Waits until 5 secs if the stream is empty
        )

        return result

    async def acknowledge(self, message_id: str) -> int:
        return await self.redis.xack(
            "jobs",
            "job_workers",
            message_id,
        )
