from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from job_distribution.models.enums import JobPriority, JobStatus


class JobRead(BaseModel):
    # To read attributes directly from your SQLAlchemy object.
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str 
    job_type: str 
    creator: str 
    payload: dict[str, Any]
    status: JobStatus
    priority: JobPriority
    retry_count: int 
    max_retries: int 
    created_at: datetime
    updated_at: datetime 
    published_at: datetime | None
