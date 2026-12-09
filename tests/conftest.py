import pytest_asyncio
from redis.asyncio import Redis
from sqlalchemy import delete

from job_distribution.core.config import settings
from job_distribution.database.session import db
from job_distribution.models.job import Job
from job_distribution.models.job_execution import JobExecution
from job_distribution.redis.consumer import RedisConsumer
from job_distribution.redis.publisher import RedisPublisher


@pytest_asyncio.fixture(autouse=True)
async def clean_jobs():
    """First remove all job executions from the database,
       then let the user does its tests,
       finally, remove all job executions from the database.
       Do the same for jobs.
    """
    async with db() as session, session.begin():
        await session.execute(delete(JobExecution))
        await session.execute(delete(Job))

    yield 

    async with db() as session, session.begin():
        await session.execute(delete(JobExecution))
        await session.execute(delete(Job))


@pytest_asyncio.fixture 
async def redis_client():
    client = Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=1,
        decode_responses=True
    )

    yield client 

    await client.aclose()   # Closes the client and its connection pool.


@pytest_asyncio.fixture
async def redis_publisher(redis_client):
    return RedisPublisher(redis_client=redis_client)


@pytest_asyncio.fixture 
async def redis_consumer(redis_client):
    consumer = RedisConsumer(
        redis_client=redis_client,
        consumer_name="test-worker",
    )

    yield consumer

    await redis_client.delete("jobs")
