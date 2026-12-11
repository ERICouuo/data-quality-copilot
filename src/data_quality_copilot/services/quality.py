from data_quality_copilot.schemas import (
    DataQualityRequest,
    DataQualityResult,
)


def calculate_failure_rate(
    failed_rows: int,
    total_rows: int,
) -> float:
    if total_rows < 0:
        raise ValueError("total_rows cannot be negative")

    if failed_rows < 0 or failed_rows > total_rows:
        raise ValueError("Invalid failed_rows")

    if total_rows == 0:
        return 0.0

    return failed_rows / total_rows


def evaluate_quality(
    failed_rows: int,
    total_rows: int,
    threshold: float,
) -> bool:
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")

    failure_rate = calculate_failure_rate(
        failed_rows,
        total_rows,
    )

    return failure_rate <= threshold


def run_quality_check(
    request: DataQualityRequest,
) -> DataQualityResult:
    failure_rate = calculate_failure_rate(
        request.failed_rows,
        request.total_rows,
    )

    passed = evaluate_quality(
        request.failed_rows,
        request.total_rows,
        request.threshold,
    )

    return DataQualityResult(
        dataset_name=request.dataset_name,
        failed_rows=request.failed_rows,
        total_rows=request.total_rows,
        threshold=request.threshold,
        failure_rate=failure_rate,
        passed=passed,
    )
