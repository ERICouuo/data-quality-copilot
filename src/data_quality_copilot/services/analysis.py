from typing import Protocol

from data_quality_copilot.schemas import DataQualityResult


class LLMClient(Protocol):
    def generate(self, prompt: str) -> str: ...


def analyze_quality_result(
    result: DataQualityResult,
    llm_client: LLMClient,
) -> str:
    if result.passed:
        return "No data quality issues detected."

    prompt = (
        "Analyze the data quality issue.\n"
        f"Dataset: {result.dataset_name}\n"
        f"Total Rows: {result.total_rows}\n"
        f"Failed Rows: {result.failed_rows}\n"
        f"Failure Rate: {result.failure_rate:.2%}\n"
        f"Threshold: {result.threshold:.2%}\n\n"
        "Identify potential root causes and recommend actions."
    )

    try:
        return llm_client.generate(prompt)
    except TimeoutError:
        return "Analysis unavailable: LLM request timed out."
