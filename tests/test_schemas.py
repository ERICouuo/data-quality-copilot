import pytest
from pydantic import ValidationError

from data_quality_copilot.schemas import DataQualityRequest


@pytest.mark.parametrize(
    ("case", "dataset_name", "failed_rows", "total_rows", "accepted", "normalized"),
    [
        ("A", "customers", 120, 1000, True, "customers"),
        ("B", "  customers  ", 120, 1000, True, "customers"),
        ("C", "   ", 120, 1000, False, None),
        ("D", "\t\n", 120, 1000, False, None),
        ("E", "customer orders", 120, 1000, True, "customer orders"),
        ("F", 123, 120, 1000, False, None),
        ("G", "customers", 1500, 1000, False, None),
        ("H", "customers", 1000, 1000, True, "customers"),
        ("I", "customers", 0, 0, True, "customers"),
        ("J", "customers", 1, 0, False, None),
        ("K", "customers", -1, 1000, False, None),
        ("L", "customers", True, 1000, False, None),
    ],
    ids=["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L"],
)
def test_data_quality_request_cases(
    case,
    dataset_name,
    failed_rows,
    total_rows,
    accepted,
    normalized,
):
    print(
        f"\n[{case}] Input: dataset_name={dataset_name!r}, "
        f"failed_rows={failed_rows!r}, total_rows={total_rows!r}"
    )

    if accepted:
        request = DataQualityRequest(
            dataset_name=dataset_name,
            failed_rows=failed_rows,
            total_rows=total_rows,
        )
        assert request.dataset_name == normalized
        print(f"[{case}] Accepted: {request}")
    else:
        with pytest.raises(ValidationError) as exc_info:
            DataQualityRequest(
                dataset_name=dataset_name,
                failed_rows=failed_rows,
                total_rows=total_rows,
            )
        print(f"[{case}] Rejected:")
        print(exc_info.value)
