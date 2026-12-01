import pytest_asyncio
from sqlalchemy import delete

from job_distribution.database.session import db
from job_distribution.models.job import Job


@pytest_asyncio.fixture(autouse=True)
async def clean_jobs():
    """First remove all jobs from the database,
       then let the user does its tests,
       finally, remove all jobs from the database.
    """
    async with db() as session, session.begin():
        await session.execute(delete(Job))

    yield 

    async with db() as session, session.begin():
        await session.execute(delete(Job))
