from datetime import UTC, datetime
from uuid import uuid4

import pytest

from job_distribution.cache.job_cache import (
    cache_job,
    get_cached_job,
    get_job_cache_key,
)
from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.schemas.job import JobRead


class TestJobCache:

    def test_get_job_cache_key(self):
        job_id = uuid4()

        result = get_job_cache_key(job_id)

        assert result is not None
        assert result == f"job:{job_id}"

    @pytest.mark.asyncio
    async def test_cache_job_stores_serialized_job(self, redis_client):
        now = datetime.now(UTC)
                
        job = Job(
            id = uuid4(),
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
            retry_count=0,
            max_retries=10,
            created_at=now,
            updated_at=now,
            published_at=None,
        )

        job_read = JobRead.model_validate(job)

        await cache_job(job_read, redis_client)

        result = await redis_client.get(get_job_cache_key(job.id))

        assert result is not None 
        assert result == job_read.model_dump_json()

        retrieved_ttl = await redis_client.ttl(get_job_cache_key(job.id))

        assert 0 < retrieved_ttl <= 300

    @pytest.mark.asyncio
    async def test_get_cached_job_returns_job_on_cache_hit(self, redis_client):
        now = datetime.now(UTC)
                        
        job = Job(
            id = uuid4(),
            name="Test monthly report",
            job_type="generate_report",
            creator="admin",
            payload={"month": 12, "year": 2026},
            status=JobStatus.PENDING,
            priority=JobPriority.LOW,
            retry_count=0,
            max_retries=10,
            created_at=now,
            updated_at=now,
            published_at=None,
        )

        job_read = JobRead.model_validate(job) 

        await cache_job(job_read, redis_client)

        result = await get_cached_job(job_read.id, redis_client)

        assert isinstance(result, JobRead)
        assert result.id == job_read.id
        assert result.name == job_read.name
        assert result.job_type == job_read.job_type
        assert result.creator == job_read.creator
        assert result.payload == job_read.payload
        assert result.status == job_read.status
        assert result.priority == job_read.priority
        assert result.retry_count == job_read.retry_count
        assert result.max_retries == job_read.max_retries
        assert result.created_at == job_read.created_at
        assert result.updated_at == job_read.updated_at
        assert result.published_at == job_read.published_at

    @pytest.mark.asyncio
    async def test_get_cached_job_returns_none_on_cache_miss(self, redis_client):
        job_id = uuid4()

        result = await get_cached_job(job_id, redis_client)

        assert result is None 
