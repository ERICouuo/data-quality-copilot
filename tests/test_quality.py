import pytest

from data_quality_copilot.services.quality import evaluate_quality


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
