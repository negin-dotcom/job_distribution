from job_distribution.models.job import Job
from job_distribution.services.job_handlers.registry import get_handler


async def execute_job(job: Job) -> str:
    handler = get_handler(job.job_type)
    return await handler(job)