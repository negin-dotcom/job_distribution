from collections.abc import Awaitable, Callable

from job_distribution.models.job import Job
from job_distribution.services.exceptions import NonRetryableJobError

JobHandler = Callable[[Job], Awaitable[str]]
_handlers: dict[str, JobHandler] = {}

def register_handler(job_type: str, handler: JobHandler) -> None:
    if job_type in _handlers:
        raise ValueError(f"Handler already registered: {job_type}")

    _handlers[job_type] = handler


def get_handler(job_type: str) -> JobHandler:
    try:
        return _handlers[job_type]
    except KeyError:
        raise NonRetryableJobError(
            f"No handler registered for: {job_type}"
        ) from None
