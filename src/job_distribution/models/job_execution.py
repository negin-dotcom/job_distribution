import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import UUID, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from job_distribution.database.base import Base
from job_distribution.models.enums import JobExecutionStatus

if TYPE_CHECKING:
    from job_distribution.models.job import Job


class JobExecution(Base):
    __tablename__ = "job_executions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4   
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id"),
        nullable=False
    ) 

    job: Mapped["Job"] = relationship(back_populates="executions")

    status: Mapped[JobExecutionStatus] = mapped_column(
        String(20),
        nullable=False,
        default=JobExecutionStatus.PENDING
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    attempt_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1
    )