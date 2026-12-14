from unittest.mock import Mock

import duckdb
import pytest

from data_quality_copilot.repositories.quality import DuckDBQualityRepository
from data_quality_copilot.schemas import DatasetQualityRequest
from data_quality_copilot.services.analysis import LLMClient
from data_quality_copilot.services.investigation import investigate_dataset


@pytest.fixture
def repository(
    customer_connection: duckdb.DuckDBPyConnection,
) -> DuckDBQualityRepository:
    return DuckDBQualityRepository(customer_connection)


@pytest.fixture
def llm_client() -> Mock:
    client = Mock(spec=LLMClient)
    client.generate.return_value = "Investigate upstream ETL."
    return client


@pytest.mark.parametrize(
    (
        "threshold",
        "expected_failed",
        "expected_passed",
        "expected_rule_names",
    ),
    [
        (
            0.05,
            3,
            0,
            [
                "email_completeness",
                "age_validity",
                "customer_id_uniqueness",
            ],
        ),
        (
            0.10,
            2,
            1,
            ["email_completeness", "age_validity"],
        ),
        (
            0.20,
            1,
            2,
            ["age_validity"],
        ),
        (
            0.30,
            0,
            3,
            [],
        ),
    ],
)
def test_investigate_dataset(
    repository: DuckDBQualityRepository,
    llm_client: Mock,
    threshold: float,
    expected_failed: int,
    expected_passed: int,
    expected_rule_names: list[str],
) -> None:
    # Arrange
    request = DatasetQualityRequest(threshold=threshold)

    # Act
    report = investigate_dataset(
        request=request,
        repository=repository,
        llm_client=llm_client,
    )

    # Assert summary
    assert report.summary.total_rules == 3
    assert report.summary.failed_rules == expected_failed
    assert report.summary.passed_rules == expected_passed

    # Assert overall quality status
    assert report.quality_result.passed is (expected_failed == 0)
    assert report.quality_result.dataset_name == "customers"

    # Assert original quality results
    assert len(report.quality_result.results) == 3

    assert [result.rule_name for result in report.quality_result.results] == [
        "email_completeness",
        "age_validity",
        "customer_id_uniqueness",
    ]

    assert [
        result.quality_result.failed_rows for result in report.quality_result.results
    ] == [2, 3, 1]

    assert [
        result.quality_result.failure_rate for result in report.quality_result.results
    ] == pytest.approx([0.2, 0.3, 0.1])

    # Assert AI analysis
    assert len(report.analyses) == expected_failed

    assert [analysis.rule_name for analysis in report.analyses] == expected_rule_names

    for analysis in report.analyses:
        assert analysis.analysis == "Investigate upstream ETL."

    # Assert conditional LLM invocation
    assert llm_client.generate.call_count == expected_failed


def test_investigate_dataset_timeout_degradation(
    repository: DuckDBQualityRepository,
    llm_client: Mock,
) -> None:
    llm_client.generate.side_effect = [
        TimeoutError("Request timed out."),
        "Age analysis",
        "Customer ID analysis",
    ]
    request = DatasetQualityRequest(threshold=0.05)

    report = investigate_dataset(
        request=request,
        repository=repository,
        llm_client=llm_client,
    )

    assert report.summary.total_rules == 3
    assert report.summary.failed_rules == 3
    assert report.summary.passed_rules == 0
    assert len(report.quality_result.results) == 3
    assert report.quality_result.passed is False
    assert [analysis.rule_name for analysis in report.analyses] == [
        "email_completeness",
        "age_validity",
        "customer_id_uniqueness",
    ]
    assert [analysis.analysis for analysis in report.analyses] == [
        "Analysis unavailable: LLM request timed out.",
        "Age analysis",
        "Customer ID analysis",
    ]
    assert llm_client.generate.call_count == 3


def test_investigate_dataset_connection_error_propagates(
    repository: DuckDBQualityRepository,
    llm_client: Mock,
) -> None:
    llm_client.generate.side_effect = ConnectionError("Connection failed.")
    # At this threshold, all three rules fail; the first LLM call propagates.
    request = DatasetQualityRequest(threshold=0.05)

    with pytest.raises(ConnectionError, match=r"Connection failed\."):
        investigate_dataset(
            request=request,
            repository=repository,
            llm_client=llm_client,
        )

    assert llm_client.generate.call_count == 1


def test_investigate_dataset_empty(
    customer_connection: duckdb.DuckDBPyConnection,
    repository: DuckDBQualityRepository,
    llm_client: Mock,
) -> None:
    customer_connection.execute("DELETE FROM customers")
    request = DatasetQualityRequest(threshold=0.05)

    report = investigate_dataset(
        request=request,
        repository=repository,
        llm_client=llm_client,
    )

    assert report.summary.total_rules == 3
    assert report.summary.failed_rules == 0
    assert report.summary.passed_rules == 3
    assert report.quality_result.passed is True
    assert report.analyses == []
    assert llm_client.generate.call_count == 0
