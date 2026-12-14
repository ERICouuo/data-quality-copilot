from collections.abc import Iterator
from unittest.mock import Mock

import duckdb
import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.api import app
from data_quality_copilot.dependencies import (
    get_quality_repository,
)
from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
)
from data_quality_copilot.schemas import InvestigationReport


@pytest.fixture
def override_quality_repository(
    customer_connection: duckdb.DuckDBPyConnection,
) -> Iterator[DuckDBQualityRepository]:
    repository = DuckDBQualityRepository(customer_connection)
    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_quality_repository] = lambda: repository
    try:
        yield repository
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


def test_investigation_endpoint_with_custom_age_range(
    api_client: TestClient,
    override_quality_repository: DuckDBQualityRepository,
    mock_llm_client: Mock,
) -> None:
    # Arrange
    mock_llm_client.generate.return_value = "Investigate invalid ages."

    # Act
    response = api_client.post(
        "/quality/dataset/investigate",
        json={
            "threshold": 0.2,
            "min_age": 30,
            "max_age": 50,
        },
    )

    # Assert: HTTP response
    assert response.status_code == 200

    # Assert: Response contract
    report = InvestigationReport.model_validate_json(response.text)

    # Assert: Dataset quality results
    assert report.quality_result.dataset_name == "customers"
    assert report.quality_result.passed is False
    assert len(report.quality_result.results) == 3

    results = {
        result.rule_name: result.quality_result
        for result in report.quality_result.results
    }

    # Assert: Custom age range
    age_result = results["age_validity"]

    assert age_result.total_rows == 10
    assert age_result.failed_rows == 6
    assert age_result.failure_rate == pytest.approx(0.6)
    assert age_result.threshold == pytest.approx(0.2)
    assert age_result.passed is False

    # Assert: Other rules remain unaffected
    assert results["email_completeness"].failed_rows == 2
    assert results["email_completeness"].passed is True

    assert results["customer_id_uniqueness"].failed_rows == 1
    assert results["customer_id_uniqueness"].passed is True

    # Assert: Summary
    assert report.summary.total_rules == 3
    assert report.summary.passed_rules == 2
    assert report.summary.failed_rules == 1

    # Assert: AI analysis
    assert len(report.analyses) == 1
    assert report.analyses[0].rule_name == "age_validity"
    assert report.analyses[0].analysis == "Investigate invalid ages."

    # Assert: LLM invocation
    mock_llm_client.generate.assert_called_once()


def test_investigation_endpoint_with_default_request(
    api_client: TestClient,
    override_quality_repository: DuckDBQualityRepository,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.return_value = "Investigate failing quality rules."

    response = api_client.post("/quality/dataset/investigate", json={})

    assert response.status_code == 200
    report = InvestigationReport.model_validate_json(response.text)

    assert [
        result.quality_result.threshold for result in report.quality_result.results
    ] == [
        pytest.approx(0.05),
        pytest.approx(0.05),
        pytest.approx(0.05),
    ]
    assert [
        result.quality_result.passed for result in report.quality_result.results
    ] == [
        False,
        False,
        False,
    ]
    assert len(report.analyses) == 3
    assert mock_llm_client.generate.call_count == 3


def test_investigation_endpoint_handles_llm_timeout(
    api_client: TestClient,
    override_quality_repository: DuckDBQualityRepository,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.side_effect = [
        TimeoutError("Request timed out"),
        "Investigate invalid ages.",
        "Investigate duplicate customer IDs.",
    ]

    response = api_client.post("/quality/dataset/investigate", json={"threshold": 0.05})

    assert response.status_code == 200
    report = InvestigationReport.model_validate_json(response.text)

    assert report.quality_result.passed is False
    assert report.summary.total_rules == 3
    assert report.summary.failed_rules == 3
    assert report.summary.passed_rules == 0
    assert len(report.analyses) == 3
    assert mock_llm_client.generate.call_count == 3

    results = report.quality_result.results
    assert [result.quality_result.failed_rows for result in results] == [2, 3, 1]
    assert [result.quality_result.failure_rate for result in results] == pytest.approx(
        [0.2, 0.3, 0.1]
    )
    assert [analysis.analysis for analysis in report.analyses] == [
        "Analysis unavailable: LLM request timed out.",
        "Investigate invalid ages.",
        "Investigate duplicate customer IDs.",
    ]


def test_investigation_endpoint_handles_llm_connection_error(
    api_client: TestClient,
    override_quality_repository: DuckDBQualityRepository,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.side_effect = ConnectionError("Connection failed")

    response = api_client.post("/quality/dataset/investigate", json={"threshold": 0.05})

    assert response.status_code == 503
    assert response.json() == {"detail": "Analysis provider temporarily unavailable."}
    mock_llm_client.generate.assert_called_once()


from pathlib import Path


def test_investigation_endpoint_handles_database_unavailable(
    api_client: TestClient,
    mock_llm_client: Mock,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    missing_database = tmp_path / "missing.duckdb"

    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(missing_database),
    )

    # TODO: Send request.
    # TODO: Verify HTTP 503.
    # TODO: Verify response body.
    # TODO: Verify LLM was not called.
    response = api_client.post("/quality/dataset/investigate", json={"threshold": 0.05})

    assert response.status_code == 503
    assert response.json() == {"detail": "Quality database temporarily unavailable."}
    mock_llm_client.generate.assert_not_called()


def test_investigation_endpoint_with_real_database(
    api_client: TestClient,
    persistent_customer_database: Path,
    mock_llm_client: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    # TODO: Configure Mock LLM response.
    # TODO: Send request with threshold=0.2.
    # TODO: Validate InvestigationReport.
    # TODO: Verify metrics, summary and LLM call count.
    mock_llm_client.generate.return_value = "Investigate failing quality rules."

    response = api_client.post("/quality/dataset/investigate", json={"threshold": 0.2})

    assert response.status_code == 200
    report = InvestigationReport.model_validate_json(response.text)

    assert report.quality_result.dataset_name == "customers"
    assert len(report.quality_result.results) == 3

    results = report.quality_result.results
    assert [result.rule_name for result in results] == [
        "email_completeness",
        "age_validity",
        "customer_id_uniqueness",
    ]
    assert [result.quality_result.dataset_name for result in results] == [
        "customers",
        "customers",
        "customers",
    ]
    assert [result.quality_result.failed_rows for result in results] == [2, 3, 1]
    assert [result.quality_result.failure_rate for result in results] == pytest.approx(
        [0.2, 0.3, 0.1]
    )
    assert [result.quality_result.threshold for result in results] == pytest.approx(
        [0.2, 0.2, 0.2]
    )
    assert [result.quality_result.total_rows for result in results] == [10, 10, 10]

    assert [result.quality_result.passed for result in results] == [True, False, True]

    assert report.quality_result.passed is False

    assert report.summary.total_rules == 3
    assert report.summary.passed_rules == 2
    assert report.summary.failed_rules == 1

    assert len(report.analyses) == 1
    assert report.analyses[0].rule_name == "age_validity"
    assert report.analyses[0].analysis == ("Investigate failing quality rules.")

    mock_llm_client.generate.assert_called_once()


@pytest.mark.parametrize(
    (
        "threshold",
        "expected_rule_passed",
        "expected_failed_rules",
        "expected_llm_calls",
    ),
    [
        (0.05, [False, False, False], 3, 3),
        (0.10, [False, False, True], 2, 2),
        (0.20, [True, False, True], 1, 1),
        (0.30, [True, True, True], 0, 0),
    ],
)
def test_investigation_endpoint_by_threshold(
    api_client: TestClient,
    override_quality_repository: DuckDBQualityRepository,
    mock_llm_client: Mock,
    threshold: float,
    expected_rule_passed: list[bool],
    expected_failed_rules: int,
    expected_llm_calls: int,
) -> None:
    mock_llm_client.generate.return_value = "Investigate failing quality rules."

    response = api_client.post(
        "/quality/dataset/investigate",
        json={"threshold": threshold},
    )

    assert response.status_code == 200
    report = InvestigationReport.model_validate_json(response.text)

    assert report.quality_result.dataset_name == "customers"
    assert len(report.quality_result.results) == 3

    results = report.quality_result.results
    assert [result.rule_name for result in results] == [
        "email_completeness",
        "age_validity",
        "customer_id_uniqueness",
    ]
    assert [result.quality_result.dataset_name for result in results] == [
        "customers",
        "customers",
        "customers",
    ]
    assert [result.quality_result.failed_rows for result in results] == [2, 3, 1]
    assert [result.quality_result.failure_rate for result in results] == pytest.approx(
        [0.2, 0.3, 0.1]
    )
    assert [result.quality_result.threshold for result in results] == pytest.approx(
        [threshold, threshold, threshold]
    )
    assert [result.quality_result.passed for result in results] == expected_rule_passed

    expected_passed_rules = 3 - expected_failed_rules
    assert report.summary.total_rules == 3
    assert report.summary.passed_rules == expected_passed_rules
    assert report.summary.failed_rules == expected_failed_rules
    assert report.quality_result.passed is (expected_failed_rules == 0)

    failed_rule_names = [
        result.rule_name for result in results if not result.quality_result.passed
    ]
    assert [analysis.rule_name for analysis in report.analyses] == failed_rule_names
    assert [analysis.analysis for analysis in report.analyses] == [
        mock_llm_client.generate.return_value
    ] * expected_llm_calls
    assert mock_llm_client.generate.call_count == expected_llm_calls


@pytest.mark.parametrize(
    ("payload", "expected_error_type", "expected_error_location"),
    [
        ({"threshold": 1.5}, "less_than_equal", ["body", "threshold"]),
        ({"min_age": 65, "max_age": 18}, "value_error", ["body"]),
    ],
)
def test_investigation_endpoint_rejects_invalid_request(
    api_client: TestClient,
    override_quality_repository: DuckDBQualityRepository,
    mock_llm_client: Mock,
    payload: dict[str, int | float],
    expected_error_type: str,
    expected_error_location: list[str],
) -> None:
    response = api_client.post("/quality/dataset/investigate", json=payload)

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(
        error["type"] == expected_error_type and error["loc"] == expected_error_location
        for error in errors
    )
    mock_llm_client.generate.assert_not_called()
