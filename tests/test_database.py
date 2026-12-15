import asyncio

import pytest
from sqlalchemy import text

from job_distribution.database.session import db


@pytest.mark.asyncio
async def test_database():
    async with db() as session:
        result = await session.execute(
            text("SELECT current_database()")
        )

    assert result.scalar_one() == "job_distribution_test"


if __name__ == "__main__":
    asyncio.run(test_database())