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


def test_sample_request_dataset_name(
    sample_quality_request: DataQualityRequest,
) -> None:
    assert sample_quality_request.dataset_name == "customers"


def test_sample_result_failure_rate(
    sample_quality_result: DataQualityResult,
) -> None:
    assert sample_quality_result.failure_rate == pytest.approx(0.12)


def test_sample_result_passed_status(
    sample_quality_result: DataQualityResult,
) -> None:
    assert sample_quality_result.passed is False


def test_sample_result_model_dump(
    sample_quality_result: DataQualityResult,
) -> None:
    assert sample_quality_result.model_dump() == {
        "dataset_name": "customers",
        "failed_rows": 120,
        "total_rows": 1000,
        "threshold": 0.05,
        "failure_rate": pytest.approx(0.12),
        "passed": False,
    }


def test_request_fixture_mutation(
    sample_quality_request: DataQualityRequest,
) -> None:
    sample_quality_request.dataset_name = "orders"
    assert sample_quality_request.dataset_name == "orders"


def test_request_fixture_isolation(
    sample_quality_request: DataQualityRequest,
) -> None:
    assert sample_quality_request.dataset_name == "customers"
