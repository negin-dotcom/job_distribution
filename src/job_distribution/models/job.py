import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from job_distribution.database.base import Base
from job_distribution.models.enums import JobPriority, JobStatus


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    job_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    creator: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False
    )

    status: Mapped[JobStatus] = mapped_column(
        String(20),
        nullable=False,
        default=JobStatus.PENDING
    )

    priority: Mapped[JobPriority] = mapped_column(
        String(10),
        nullable=False,
        default=JobPriority.LOW
    )

    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    max_retries: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
