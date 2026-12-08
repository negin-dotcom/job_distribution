from job_distribution.models.job import Job
from job_distribution.services.job_handlers.monthly_report import execute_monthly_report


async def execute_job(job: Job) -> str:
    match job.job_type:
        case "generate_report":
            return await execute_monthly_report(job)

        case _:
            raise ValueError(
                f"Unsupported job type: {job.job_type}"
            )