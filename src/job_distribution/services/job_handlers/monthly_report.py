from job_distribution.models.job import Job


async def execute_monthly_report(job: Job) -> str:
    return f"Monthly report for {job.payload.get('month')}/{job.payload.get('year')}"