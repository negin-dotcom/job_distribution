from datetime import datetime, timezone
from uuid import uuid4

import pytest

from job_distribution.models.enums import JobPriority, JobStatus
from job_distribution.models.job import Job
from job_distribution.schemas.job import JobRead 


class TestJobRead:

    @pytest.mark.asyncio 
    async def test_job_read_from_attributes(self):
        now = datetime.now(timezone.utc)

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

        assert job_read.id == job.id
        assert job_read.name == job.name
        assert job_read.job_type == job.job_type
        assert job_read.creator == job.creator
        assert job_read.payload == job.payload
        assert job_read.priority == job.priority
        assert job_read.retry_count == job.retry_count
        assert job_read.max_retries == job.max_retries
        assert job_read.created_at == job.created_at
        assert job_read.updated_at == job.updated_at
        assert job_read.published_at == job.published_at

    @pytest.mark.asyncio
    async def test_job_read_json_serialization(self):
        now = datetime.now(timezone.utc)
        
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
        serialized = job_read.model_dump_json()

        assert isinstance(serialized, str)
        assert str(job.id) in serialized
