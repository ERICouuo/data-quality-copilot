from collections.abc import Iterator
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.api import app
from data_quality_copilot.dependencies import get_quality_repository
from data_quality_copilot.exceptions import (
    LLMConfigurationError,
    LLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
)


@pytest.fixture
def isolated_quality_repository(
    customer_connection,
) -> Iterator[None]:
    original_overrides = app.dependency_overrides.copy()

    repository = DuckDBQualityRepository(customer_connection)

    app.dependency_overrides[get_quality_repository] = lambda: repository

    try:
        yield
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


@pytest.mark.parametrize(
    ("error", "expected_status", "expected_detail"),
    [
        (
            LLMConfigurationError("Internal credential details: sensitive-test-value"),
            500,
            "Analysis provider configuration error.",
        ),
        (
            LLMResponseError("Internal response details: sensitive-test-value"),
            502,
            "Analysis provider returned an invalid response.",
        ),
        (
            LLMUnavailableError("Internal connection details: sensitive-test-value"),
            503,
            "Analysis provider temporarily unavailable.",
        ),
    ],
)
def test_single_quality_analysis_maps_llm_errors(
    api_client: TestClient,
    mock_llm_client: Mock,
    error: Exception,
    expected_status: int,
    expected_detail: str,
) -> None:
    mock_llm_client.generate.side_effect = error

    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "total_rows": 1000,
            "failed_rows": 120,
            "threshold": 0.05,
        },
    )

    assert response.status_code == expected_status
    assert response.json() == {"detail": expected_detail}

    assert "sensitive-test-value" not in response.text

    mock_llm_client.generate.assert_called_once()


@pytest.mark.parametrize(
    ("error", "expected_status", "expected_detail"),
    [
        (
            LLMConfigurationError("Internal credential details: sensitive-test-value"),
            500,
            "Analysis provider configuration error.",
        ),
        (
            LLMResponseError("Internal response details: sensitive-test-value"),
            502,
            "Analysis provider returned an invalid response.",
        ),
    ],
)
def test_dataset_investigation_maps_llm_errors(
    api_client: TestClient,
    isolated_quality_repository: None,
    mock_llm_client: Mock,
    error: Exception,
    expected_status: int,
    expected_detail: str,
) -> None:
    mock_llm_client.generate.side_effect = error

    response = api_client.post(
        "/quality/dataset/investigate",
        json={"threshold": 0.05},
    )

    assert response.status_code == expected_status
    assert response.json() == {"detail": expected_detail}

    assert "sensitive-test-value" not in response.text

    mock_llm_client.generate.assert_called_once()


def test_invalid_configuration_during_dependency_resolution(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DQ_LLM_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    with patch("data_quality_copilot.dependencies.OpenAI") as mock_openai:
        response = api_client.post(
            "/quality/analyze",
            json={
                "dataset_name": "customers",
                "total_rows": 1000,
                "failed_rows": 120,
                "threshold": 0.05,
            },
        )

        assert response.status_code == 500
        assert response.json() == {"detail": "Analysis provider configuration error."}

        mock_openai.assert_not_called()


def test_single_quality_analysis_preserves_timeout_fallback(
    api_client: TestClient,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.side_effect = LLMTimeoutError("LLM request timed out.")

    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "total_rows": 1000,
            "failed_rows": 120,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["quality_result"]["passed"] is False
    assert body["quality_result"]["failed_rows"] == 120

    assert body["quality_result"]["failure_rate"] == (pytest.approx(0.12))

    assert body["analysis"] == ("Analysis unavailable: LLM request timed out.")

    mock_llm_client.generate.assert_called_once()


def test_dataset_investigation_preserves_timeout_fallback(
    api_client: TestClient,
    isolated_quality_repository: None,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.side_effect = [
        LLMTimeoutError("LLM request timed out."),
        "Investigate age validation rules.",
        "Investigate duplicate customer IDs.",
    ]

    response = api_client.post(
        "/quality/dataset/investigate",
        json={"threshold": 0.05},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["summary"] == {
        "total_rules": 3,
        "passed_rules": 0,
        "failed_rules": 3,
    }

    assert body["analyses"] == [
        {
            "rule_name": "email_completeness",
            "analysis": ("Analysis unavailable: LLM request timed out."),
        },
        {
            "rule_name": "age_validity",
            "analysis": "Investigate age validation rules.",
        },
        {
            "rule_name": "customer_id_uniqueness",
            "analysis": "Investigate duplicate customer IDs.",
        },
    ]

    assert mock_llm_client.generate.call_count == 3
