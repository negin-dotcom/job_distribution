from job_distribution.services.job_handlers.generate_report import (
    generate_report_handler,
)
from job_distribution.services.job_handlers.registry import register_handler

register_handler("generate_report", generate_report_handler)