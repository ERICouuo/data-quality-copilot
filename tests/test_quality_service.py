import pytest

from data_quality_copilot.schemas import (
    DataQualityRequest,
    DataQualityResult,
)
from data_quality_copilot.services.quality import run_quality_check


@pytest.mark.parametrize(
    (
        "dataset_name",
        "failed_rows",
        "total_rows",
        "threshold",
        "expected_failure_rate",
        "expected_passed",
    ),
    [
        ("customers", 120, 1000, 0.05, 0.12, False),
        ("customers", 5, 100, 0.10, 0.05, True),
        ("customers", 5, 100, 0.05, 0.05, True),
        ("customers", 0, 0, 0.05, 0.0, True),
        ("orders", 100, 100, 1.0, 1.0, True),
        ("orders", 1, 100, 0.0, 0.01, False),
    ],
)
def test_run_quality_check(
    dataset_name: str,
    failed_rows: int,
    total_rows: int,
    threshold: float,
    expected_failure_rate: float,
    expected_passed: bool,
) -> None:
    request = DataQualityRequest(
        dataset_name=dataset_name,
        failed_rows=failed_rows,
        total_rows=total_rows,
        threshold=threshold,
    )

    result = run_quality_check(request)

    assert isinstance(result, DataQualityResult)
    assert result.dataset_name == dataset_name
    assert result.failed_rows == failed_rows
    assert result.total_rows == total_rows
    assert result.threshold == threshold
    assert result.failure_rate == pytest.approx(expected_failure_rate)
    assert result.passed is expected_passed
