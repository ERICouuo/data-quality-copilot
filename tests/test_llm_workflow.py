import os
from unittest.mock import MagicMock, Mock, patch

import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.config import get_llm_settings


@pytest.fixture
def configured_openai_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_LLM_PROVIDER",
        "openai",
    )
    monkeypatch.setenv(
        "OPENAI_API_KEY",
        "sk-test-workflow",
    )
    monkeypatch.setenv(
        "OPENAI_MODEL",
        "test-model",
    )
    monkeypatch.setenv(
        "DQ_LLM_TIMEOUT",
        "15",
    )
    monkeypatch.setenv(
        "DQ_LLM_MAX_OUTPUT_TOKENS",
        "200",
    )
    monkeypatch.setenv(
        "DQ_LLM_MAX_RETRIES",
        "0",
    )


@pytest.fixture
def workflow_sdk_client() -> MagicMock:
    sdk_client = MagicMock()
    sdk_client.__enter__.return_value = sdk_client
    sdk_client.__exit__.return_value = False

    response = Mock()
    response.status = "completed"
    response.output_text = "Investigate upstream ETL transformations."

    sdk_client.responses.create.return_value = response

    return sdk_client


def test_default_test_environment_is_isolated() -> None:
    settings = get_llm_settings()

    assert settings.provider == "simulated"
    assert settings.api_key is None
    assert settings.model is None

    assert "OPENAI_API_KEY" not in os.environ
    assert "OPENAI_MODEL" not in os.environ


@pytest.mark.parametrize(
    (
        "threshold",
        "expected_failed_rules",
        "expected_rule_names",
    ),
    [
        (
            0.05,
            3,
            [
                "email_completeness",
                "age_validity",
                "customer_id_uniqueness",
            ],
        ),
        (
            0.10,
            2,
            [
                "email_completeness",
                "age_validity",
            ],
        ),
        (
            0.20,
            1,
            [
                "age_validity",
            ],
        ),
        (
            0.30,
            0,
            [],
        ),
    ],
)
def test_openai_investigation_workflow(
    api_client: TestClient,
    persistent_customer_database,
    monkeypatch: pytest.MonkeyPatch,
    configured_openai_environment: None,
    workflow_sdk_client: MagicMock,
    threshold: float,
    expected_failed_rules: int,
    expected_rule_names: list[str],
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    with patch(
        "data_quality_copilot.dependencies.OpenAI",
        return_value=workflow_sdk_client,
    ) as mock_openai:
        response = api_client.post(
            "/quality/dataset/investigate",
            json={"threshold": threshold},
        )

        assert response.status_code == 200

        body = response.json()

        assert body["quality_result"]["dataset_name"] == ("customers")

        assert body["quality_result"]["passed"] is (expected_failed_rules == 0)

        assert body["summary"] == {
            "total_rules": 3,
            "passed_rules": 3 - expected_failed_rules,
            "failed_rules": expected_failed_rules,
        }

        results = body["quality_result"]["results"]

        assert len(results) == 3

        assert [result["quality_result"]["failed_rows"] for result in results] == [
            2,
            3,
            1,
        ]

        assert [
            result["quality_result"]["failure_rate"] for result in results
        ] == pytest.approx([0.2, 0.3, 0.1])

        assert [
            analysis["rule_name"] for analysis in body["analyses"]
        ] == expected_rule_names

        assert len(body["analyses"]) == expected_failed_rules

        for analysis in body["analyses"]:
            assert analysis["analysis"] == ("Investigate upstream ETL transformations.")

        mock_openai.assert_called_once_with(
            api_key="sk-test-workflow",
            timeout=15.0,
            max_retries=0,
        )

        assert workflow_sdk_client.responses.create.call_count == expected_failed_rules

        for call in workflow_sdk_client.responses.create.call_args_list:
            assert call.kwargs["model"] == "test-model"

            assert call.kwargs["max_output_tokens"] == 200

            assert call.kwargs["instructions"] == (
                "You are a data quality engineering assistant."
            )

            assert "Dataset: customers" in call.kwargs["input"]

        workflow_sdk_client.__enter__.assert_called_once_with()

        workflow_sdk_client.__exit__.assert_called_once_with(
            None,
            None,
            None,
        )


def test_openai_workflow_handles_invalid_response(
    api_client: TestClient,
    persistent_customer_database,
    monkeypatch: pytest.MonkeyPatch,
    configured_openai_environment: None,
    workflow_sdk_client: MagicMock,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    workflow_sdk_client.responses.create.return_value.output_text = "   "

    with patch(
        "data_quality_copilot.dependencies.OpenAI",
        return_value=workflow_sdk_client,
    ):
        response = api_client.post(
            "/quality/dataset/investigate",
            json={"threshold": 0.05},
        )

        assert response.status_code == 502

        assert response.json() == {
            "detail": ("Analysis provider returned an invalid response.")
        }

        workflow_sdk_client.responses.create.assert_called_once()

        workflow_sdk_client.__exit__.assert_called_once()
