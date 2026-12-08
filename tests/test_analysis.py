from unittest.mock import Mock

from data_quality_copilot.schemas import (
    DataQualityRequest,
    DataQualityResult,
)
from data_quality_copilot.services.analysis import (
    LLMClient,
    analyze_quality_result,
)
from data_quality_copilot.services.quality import run_quality_check


def test_analysis_skips_llm_when_quality_passes() -> None:
    request = DataQualityRequest(
        dataset_name="customers",
        failed_rows=5,
        total_rows=1000,
        threshold=0.05,
    )
    result = run_quality_check(request)
    mock_client = Mock(spec=LLMClient)

    analysis = analyze_quality_result(result, mock_client)

    assert analysis == "No data quality issues detected."
    mock_client.generate.assert_not_called()


def test_analysis_calls_llm_when_quality_fails(
    sample_quality_result: DataQualityResult,
) -> None:
    mock_client = Mock(spec=LLMClient)
    mock_client.generate.return_value = "Potential upstream ETL issue."

    analysis = analyze_quality_result(
        sample_quality_result,
        mock_client,
    )

    assert analysis == "Potential upstream ETL issue."
    mock_client.generate.assert_called_once()


def test_analysis_prompt_contains_quality_metrics(
    sample_quality_result: DataQualityResult,
) -> None:
    mock_client = Mock(spec=LLMClient)
    mock_client.generate.return_value = "Analysis completed."

    analyze_quality_result(
        sample_quality_result,
        mock_client,
    )

    mock_client.generate.assert_called_once()
    actual_prompt = mock_client.generate.call_args.args[0]

    assert "Dataset: customers" in actual_prompt
    assert "Total Rows: 1000" in actual_prompt
    assert "Failed Rows: 120" in actual_prompt
    assert "Failure Rate: 12.00%" in actual_prompt
    assert "Threshold: 5.00%" in actual_prompt
    assert "root causes" in actual_prompt.lower()
    assert "recommend actions" in actual_prompt.lower()


def test_analysis_handles_llm_timeout(
    sample_quality_result: DataQualityResult,
) -> None:
    mock_client = Mock(spec=LLMClient)
    mock_client.generate.side_effect = TimeoutError("LLM request timed out")

    analysis = analyze_quality_result(
        sample_quality_result,
        mock_client,
    )

    assert analysis == ("Analysis unavailable: LLM request timed out.")
    mock_client.generate.assert_called_once()
