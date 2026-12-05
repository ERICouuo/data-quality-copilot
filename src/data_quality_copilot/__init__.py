from data_quality_copilot.services.quality import (
    calculate_failure_rate,
    evaluate_quality,
)


def main() -> None:
    total_rows = 1000
    failed_rows = 120
    threshold = 0.05

    failure_rate = calculate_failure_rate(failed_rows, total_rows)

    passed = evaluate_quality(failed_rows, total_rows, threshold)

    print(f"Total Rows: {total_rows}")
    print(f"Failed Rows: {failed_rows}")
    print(f"Failure Rate: {failure_rate:.2%}")
    print(f"Threshold: {threshold:.2%}")
    print(f"Passed: {passed}")
