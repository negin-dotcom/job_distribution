class RetryableJobError(Exception):
    pass 


class NonRetryableJobError(Exception):
    pass
