import pytest

from data_quality_copilot import main


def test_main_output(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main()

    captured = capsys.readouterr()

    assert "Total Rows: 1000" in captured.out
    assert "Failed Rows: 120" in captured.out
    assert "Failure Rate: 12.00%" in captured.out
    assert "Threshold: 5.00%" in captured.out
    assert "Passed: False" in captured.out
    assert captured.err == ""
