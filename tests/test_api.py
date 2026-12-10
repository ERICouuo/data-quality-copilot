from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.api import app
from data_quality_copilot.dependencies import get_llm_client

# ============================================================
# 1. Health Endpoint
# ============================================================


def test_health_check(api_client: TestClient) -> None:
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ============================================================
# 2. Quality Check - Valid Requests
# ============================================================


@pytest.mark.parametrize(
    "failed_rows,total_rows,threshold,expected_rate,expected_passed",
    [
        (120, 1000, 0.05, 0.12, False),
        (20, 1000, 0.05, 0.02, True),
        (50, 1000, 0.05, 0.05, True),
        (0, 0, 0.05, 0.0, True),
    ],
    ids=[
        "A-quality-fails",
        "B-quality-passes",
        "C-equal-threshold",
        "D-empty-dataset",
    ],
)
def test_quality_check_valid_requests(
    api_client: TestClient,
    failed_rows: int,
    total_rows: int,
    threshold: float,
    expected_rate: float,
    expected_passed: bool,
) -> None:
    payload = {
        "dataset_name": "customers",
        "failed_rows": failed_rows,
        "total_rows": total_rows,
        "threshold": threshold,
    }

    response = api_client.post(
        "/quality/check",
        json=payload,
    )

    assert response.status_code == 200

    body = response.json()

    assert body["dataset_name"] == "customers"
    assert body["failed_rows"] == failed_rows
    assert body["total_rows"] == total_rows
    assert body["threshold"] == pytest.approx(threshold)
    assert body["failure_rate"] == pytest.approx(expected_rate)
    assert body["passed"] is expected_passed


# ============================================================
# 3. Quality Check - Invalid Requests
# ============================================================


@pytest.mark.parametrize(
    "payload,expected_error_type,expected_location",
    [
        (
            {
                "dataset_name": "customers",
                "failed_rows": 1200,
                "total_rows": 1000,
                "threshold": 0.05,
            },
            "value_error",
            ["body"],
        ),
        (
            {
                "dataset_name": "customers",
                "failed_rows": 120,
                "total_rows": 1000,
                "threshold": 1.5,
            },
            "less_than_equal",
            ["body", "threshold"],
        ),
        (
            {
                "dataset_name": "customers",
                "failed_rows": "120",
                "total_rows": 1000,
                "threshold": 0.05,
            },
            "int_type",
            ["body", "failed_rows"],
        ),
        (
            {
                "dataset_name": "   ",
                "failed_rows": 120,
                "total_rows": 1000,
                "threshold": 0.05,
            },
            "string_too_short",
            ["body", "dataset_name"],
        ),
        (
            {
                "failed_rows": 120,
                "total_rows": 1000,
                "threshold": 0.05,
            },
            "missing",
            ["body", "dataset_name"],
        ),
    ],
    ids=[
        "E-invalid-row-count",
        "F-invalid-threshold",
        "G-invalid-type",
        "H-blank-dataset-name",
        "I-missing-dataset-name",
    ],
)
def test_quality_check_invalid_requests(
    api_client: TestClient,
    payload: dict[str, object],
    expected_error_type: str,
    expected_location: list[str],
) -> None:
    response = api_client.post(
        "/quality/check",
        json=payload,
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["type"] == expected_error_type and error["loc"] == expected_location
        for error in errors
    )


# ============================================================
# 4. Default Provider Integration
# ============================================================


def test_quality_analysis_with_default_provider(
    api_client: TestClient,
) -> None:
    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 120,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["quality_result"]["dataset_name"] == "customers"
    assert body["quality_result"]["passed"] is False
    assert body["quality_result"]["failure_rate"] == pytest.approx(0.12)

    assert body["analysis"] == (
        "Simulated analysis: investigate upstream ETL transformations."
    )


# ============================================================
# 5. AI Analysis - Quality Fails
# ============================================================


def test_analysis_calls_llm_when_quality_fails(
    api_client: TestClient,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.return_value = "Potential upstream ETL issue."

    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 120,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["quality_result"]["passed"] is False
    assert body["quality_result"]["failure_rate"] == pytest.approx(0.12)

    assert body["analysis"] == "Potential upstream ETL issue."

    mock_llm_client.generate.assert_called_once()


# ============================================================
# 6. AI Analysis - Quality Passes
# ============================================================


def test_analysis_skips_llm_when_quality_passes(
    api_client: TestClient,
    mock_llm_client: Mock,
) -> None:
    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 20,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["quality_result"]["passed"] is True
    assert body["quality_result"]["failure_rate"] == pytest.approx(0.02)

    assert body["analysis"] == ("No data quality issues detected.")

    mock_llm_client.generate.assert_not_called()


# ============================================================
# 7. AI Analysis - Timeout / Graceful Degradation
# ============================================================


def test_analysis_handles_llm_timeout(
    api_client: TestClient,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.side_effect = TimeoutError("Simulated timeout")

    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 120,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["quality_result"]["passed"] is False
    assert body["quality_result"]["failure_rate"] == pytest.approx(0.12)

    assert body["analysis"] == ("Analysis unavailable: LLM request timed out.")

    mock_llm_client.generate.assert_called_once()


# ============================================================
# 8. AI Analysis - Provider Unavailable
# ============================================================


def test_analysis_handles_connection_error(
    api_client: TestClient,
    mock_llm_client: Mock,
) -> None:
    mock_llm_client.generate.side_effect = ConnectionError(
        "Simulated provider unavailable"
    )

    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 120,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 503

    assert response.json() == {"detail": "Analysis provider temporarily unavailable."}

    mock_llm_client.generate.assert_called_once()


# ============================================================
# 9. AI Analysis - Invalid Request
# ============================================================


def test_analysis_rejects_invalid_request(
    api_client: TestClient,
    mock_llm_client: Mock,
) -> None:
    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 1200,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["type"] == "value_error" and error["loc"] == ["body"] for error in errors
    )

    mock_llm_client.generate.assert_not_called()


# ============================================================
# 10. Dependency Isolation
# ============================================================


def test_dependency_override_isolation(
    api_client: TestClient,
) -> None:
    assert get_llm_client not in app.dependency_overrides

    response = api_client.post(
        "/quality/analyze",
        json={
            "dataset_name": "customers",
            "failed_rows": 120,
            "total_rows": 1000,
            "threshold": 0.05,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["quality_result"]["passed"] is False

    assert body["analysis"] == (
        "Simulated analysis: investigate upstream ETL transformations."
    )


# ============================================================
# 11. OpenAPI Contract
# ============================================================


def test_openapi_contract(
    api_client: TestClient,
) -> None:
    response = api_client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()
    paths = schema["paths"]
    models = schema["components"]["schemas"]

    # Verify endpoint definitions
    assert "/health" in paths
    assert "/quality/check" in paths
    assert "/quality/analyze" in paths

    assert "get" in paths["/health"]
    assert "post" in paths["/quality/check"]
    assert "post" in paths["/quality/analyze"]

    # Verify model definitions
    assert "HealthResponse" in models
    assert "DataQualityRequest" in models
    assert "DataQualityResult" in models
    assert "QualityAnalysisResponse" in models

    # Verify nested model reference
    quality_result_schema = models["QualityAnalysisResponse"]["properties"][
        "quality_result"
    ]

    assert quality_result_schema["$ref"] == ("#/components/schemas/DataQualityResult")

    # Verify analysis request contract
    analysis_request_schema = paths["/quality/analyze"]["post"]["requestBody"][
        "content"
    ]["application/json"]["schema"]

    assert analysis_request_schema["$ref"] == (
        "#/components/schemas/DataQualityRequest"
    )

    # Verify analysis response contract
    analysis_response_schema = paths["/quality/analyze"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]

    assert analysis_response_schema["$ref"] == (
        "#/components/schemas/QualityAnalysisResponse"
    )
