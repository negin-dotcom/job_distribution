from job_distribution.models.job import Job


async def generate_report_handler(job: Job) -> str:
    return f"Monthly report for {job.payload.get('month')}/{job.payload.get('year')}"