def calculate_retry_delay(
    retry_count: int,
    base_delay: int = 1,
    max_delay: int = 60,
) -> int:
    if retry_count < 1:
        raise ValueError("retry_count must be at least 1")
    
    return min(
        base_delay * 2 ** (retry_count - 1), 
        max_delay,
    )
