import pytest

from job_distribution.services.retry_policy import calculate_retry_delay


class TestRetryPolicy:
    def test_calculate_retry_delay_first_retry(self):
        assert calculate_retry_delay(retry_count=1) == 1

    def test_calculate_retry_delay_second_retry(self):
        assert calculate_retry_delay(retry_count=2) == 2

    def test_calculate_retry_delay_third_retry(self):
        assert calculate_retry_delay(retry_count=3) == 4

    def test_calculate_retry_delay_respects_max_delay(self):
        assert calculate_retry_delay(retry_count=10) == 60

    def test_calculate_retry_delay_custom_max_delay(self):
        assert calculate_retry_delay(
            retry_count=5,
            base_delay=2,
            max_delay=10,
        ) == 10

    @pytest.mark.parametrize("retry_count", [0, -1, -5])
    def test_calculate_retry_delay_rejects_invalid_retry_count(
        self, retry_count: int,
    ):
        with pytest.raises(ValueError, match="at least 1"):
            calculate_retry_delay(retry_count)
