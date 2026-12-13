from uuid import UUID

from redis.asyncio import Redis

from job_distribution.schemas.job import JobRead


def get_job_cache_key(job_id: UUID) -> str:
    return f"job:{job_id}"


async def cache_job(job: JobRead, redis: Redis) -> None:
    cache_key = get_job_cache_key(job.id)
    serialized = job.model_dump_json()   # Serialize

    await redis.set(cache_key, serialized, ex=300)   # seconds


async def get_cached_job(
    job_id: UUID,
    redis: Redis,
) -> JobRead | None:
    cache_key = get_job_cache_key(job_id)
    cached_data = await redis.get(cache_key)

    if cached_data is None:
        return None 

    # Deserialize
    job_read = JobRead.model_validate_json(cached_data)

    return job_read