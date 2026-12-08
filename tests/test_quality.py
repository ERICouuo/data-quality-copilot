import pytest

from data_quality_copilot.services.quality import (
    calculate_failure_rate,
    evaluate_quality,
)


@pytest.mark.parametrize(
    ("failed_rows", "total_rows", "expected"),
    [
        (120, 1000, 0.12),
        (0, 1000, 0.0),
        (100, 100, 1.0),
        (0, 0, 0.0),
        (1, 3, 1 / 3),
    ],
    ids=["A", "B", "C", "D", "E"],
)
def test_calculate_failure_rate(
    failed_rows: int,
    total_rows: int,
    expected: float,
) -> None:
    assert calculate_failure_rate(failed_rows, total_rows) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("failed_rows", "total_rows"),
    [
        (-1, 100),
        (101, 100),
        (0, -100),
        (1, 0),
    ],
    ids=["F", "G", "H", "I"],
)
def test_calculate_failure_rate_rejects_invalid_values(
    failed_rows: int,
    total_rows: int,
) -> None:
    with pytest.raises(ValueError):
        calculate_failure_rate(failed_rows, total_rows)


@pytest.mark.parametrize(
    ("failed_rows", "total_rows", "threshold", "expected"),
    [
        (5, 100, 0.10, True),
        (12, 100, 0.05, False),
        (5, 100, 0.05, True),
        (0, 100, 0.05, True),
        (0, 0, 0.05, True),
    ],
)
def test_evaluate_quality(
    failed_rows: int,
    total_rows: int,
    threshold: float,
    expected: bool,
) -> None:
    assert evaluate_quality(failed_rows, total_rows, threshold) is expected


@pytest.mark.parametrize(
    ("failed_rows", "total_rows", "threshold"),
    [
        (110, 100, 0.05),
        (5, 100, -0.10),
        (5, 100, 1.01),
    ],
)
def test_evaluate_quality_rejects_invalid_values(
    failed_rows: int,
    total_rows: int,
    threshold: float,
) -> None:
    with pytest.raises(ValueError):
        evaluate_quality(failed_rows, total_rows, threshold)
