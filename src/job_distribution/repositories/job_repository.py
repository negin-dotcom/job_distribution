from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from job_distribution.models.enums import JobStatus
from job_distribution.models.job import Job


class JobRepository:
    """This class is responsible for database job actions."""
    
    async def create(
        self,
        session: AsyncSession,
        job: Job,
    ) -> Job:
        session.add(job)
        await session.flush()

        return job

    async def get_by_id(
        self,
        session: AsyncSession,
        job_id: UUID,
    ) -> Job | None:
        result = await session.get(Job, job_id)

        return result

    async def get_pending_jobs(
        self,
        session: AsyncSession,
        limit: int = 100,
    ) -> list[Job]:
        query = (
            select(Job)
            .where(Job.status == JobStatus.PENDING)
            .order_by(Job.created_at.asc())
            .limit(limit)
        )
        result = await session.execute(query)

        return list(result.scalars().all())

    async def update_status(
        self,
        session: AsyncSession,
        job_id: UUID,
        status: JobStatus,
    ) -> Job | None:
        job = await session.get(Job, job_id)

        if job is None:
            return None

        job.status = status
        await session.flush()

        return job

    async def increment_retry(
        self,
        session: AsyncSession,
        job_id: UUID,
    ) -> Job | None:
        # NOTE: Redis is not the source of the truth.
        job = await session.get(Job, job_id)

        if job is None:
            return None 

        job.retry_count += 1
        await session.flush()

        return job

    async def delete(
        self, 
        session: AsyncSession,
        job_id: UUID,
    ) -> bool:
        job = await session.get(Job, job_id)

        if job is None:
            return False

        await session.delete(job)
        await session.flush()

        return True

    async def get_unpublished_jobs(
        self,
        session: AsyncSession,
        limit: int = 100,
    ) -> list[Job]:
        query = (
            select(Job)
            .where(
                or_(
                    and_(
                        Job.status == JobStatus.PENDING,
                        Job.published_at.is_(None),
                    ),
                    and_(
                        Job.status == JobStatus.QUEUED,
                        Job.next_retry_at.is_not(None),
                        Job.next_retry_at <= func.now(),
                    ),
                )
            )
            .order_by(Job.created_at.asc())
            .limit(limit)
        )

        result = await session.execute(query)

        return list(result.scalars().all())

    async def mark_as_published(
        self,
        session: AsyncSession,
        job_id: UUID,
        publishing_token: UUID,
        expected_retry_at: datetime | None = None,
    ) -> bool:
        values = {
            "published_at": func.now(),
            "publishing_at": None,
            "publishing_token": None
        }

        conditions = [
            Job.id == job_id,
            Job.publishing_token == publishing_token,
        ]

        if expected_retry_at is not None:
            conditions.append(Job.next_retry_at == expected_retry_at)
            values["next_retry_at"] = None 

        query = (
            update(Job)
            .where(*conditions)
            .values(**values)
            .returning(Job.id)
        )

        result = await session.execute(query)

        return result.scalar_one_or_none() is not None

    async def release_publication_claim(
        self,
        session: AsyncSession,
        job_id: UUID,
        publishing_token: UUID,
    ) -> bool:
        query = (
            update(Job)
            .where(
                Job.id == job_id,
                Job.publishing_token == publishing_token,
            )
            .values(
                publishing_at=None,
                publishing_token=None
            )
            .returning(Job.id)
        )

        result = await session.execute(query)

        return result.scalar_one_or_none() is not None

    async def claim_for_execution(
        self,
        session: AsyncSession,
        job_id: UUID,
    ) -> Job | None:
        query = (
            update(Job)
            .where(
                Job.id == job_id,
                Job.status == JobStatus.QUEUED,
            )
            .values(status=JobStatus.RUNNING)
            .returning(Job)
        )
        
        result = await session.execute(query)

        return result.scalar_one_or_none()

    async def clear_retry_schedule(
        self,
        session: AsyncSession,
        job_id: UUID,
        expected_retry_at: datetime,
    ) -> None:
        query = (
            update(Job)
            .where(
                Job.id == job_id,
                Job.status == JobStatus.QUEUED,
                Job.next_retry_at == expected_retry_at,
            )
            .values(next_retry_at=None)
        )

        await session.execute(query)

    async def claim_unpublished_jobs(
        self,
        session: AsyncSession,
        publishing_token: UUID,
        limit: int = 100,
        claim_timeout: timedelta = timedelta(minutes=5),
    ) -> list[Job]:
        expired_claim_time = datetime.now(UTC) - claim_timeout

        query = (
            select(Job)
            .where(
                or_(
                    and_(
                        Job.status == JobStatus.PENDING,
                        Job.published_at.is_(None),
                    ),
                    and_(
                        Job.status == JobStatus.QUEUED,
                        Job.next_retry_at.is_not(None),
                        Job.next_retry_at <= func.now(),
                    ),
                ),
                or_(
                    Job.publishing_at.is_(None),
                    Job.publishing_at <= expired_claim_time,
                ),
            )
            .order_by(Job.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )

        result = await session.execute(query)
        jobs = list(result.scalars().all())

        for job in jobs:
            job.publishing_at = datetime.now(UTC)
            job.publishing_token = publishing_token

        await session.flush()

        return jobs
