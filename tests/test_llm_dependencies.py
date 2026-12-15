from unittest.mock import MagicMock, Mock, patch

import pytest
from pydantic import ValidationError

from data_quality_copilot.clients.openai import OpenAILLMClient
from data_quality_copilot.clients.simulated import SimulatedLLMClient
from data_quality_copilot.config import LLMSettings
from data_quality_copilot.dependencies import get_llm_client
from data_quality_copilot.exceptions import LLMConfigurationError


@pytest.fixture
def openai_settings() -> LLMSettings:
    return LLMSettings(
        provider="openai",
        api_key="sk-test-example",
        model="test-model",
        timeout=45.0,
        max_output_tokens=500,
        max_retries=2,
    )


@pytest.fixture
def mock_sdk_client() -> MagicMock:
    client = MagicMock()
    client.__enter__.return_value = client

    response = Mock()
    response.status = "completed"
    response.output_text = "Investigate upstream ETL mappings."

    client.responses.create.return_value = response

    return client


def test_get_llm_client_selects_simulated_provider() -> None:
    settings = LLMSettings(provider="simulated")

    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
        ) as mock_openai,
    ):
        dependency = get_llm_client()

        try:
            client = next(dependency)

            assert isinstance(client, SimulatedLLMClient)

            mock_openai.assert_not_called()

            with pytest.raises(StopIteration):
                next(dependency)
        finally:
            dependency.close()


def test_get_llm_client_selects_openai_provider(
    openai_settings: LLMSettings,
    mock_sdk_client: MagicMock,
) -> None:
    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=openai_settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
            return_value=mock_sdk_client,
        ),
    ):
        dependency = get_llm_client()

        try:
            client = next(dependency)

            assert isinstance(client, OpenAILLMClient)
        finally:
            dependency.close()


def test_get_llm_client_passes_sdk_configuration(
    openai_settings: LLMSettings,
    mock_sdk_client: MagicMock,
) -> None:
    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=openai_settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
            return_value=mock_sdk_client,
        ) as mock_openai,
    ):
        dependency = get_llm_client()

        try:
            next(dependency)

            mock_openai.assert_called_once_with(
                api_key="sk-test-example",
                timeout=45.0,
                max_retries=2,
            )
        finally:
            dependency.close()


def test_get_llm_client_passes_adapter_configuration(
    openai_settings: LLMSettings,
    mock_sdk_client: MagicMock,
) -> None:
    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=openai_settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
            return_value=mock_sdk_client,
        ),
    ):
        dependency = get_llm_client()

        try:
            client = next(dependency)

            result = client.generate("Analyze customer data quality.")

            assert result == "Investigate upstream ETL mappings."

            mock_sdk_client.responses.create.assert_called_once_with(
                model="test-model",
                instructions="You are a data quality engineering assistant.",
                input="Analyze customer data quality.",
                max_output_tokens=500,
            )
        finally:
            dependency.close()


def test_get_llm_client_releases_sdk_after_normal_completion(
    openai_settings: LLMSettings,
    mock_sdk_client: MagicMock,
) -> None:
    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=openai_settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
            return_value=mock_sdk_client,
        ),
    ):
        dependency = get_llm_client()

        try:
            client = next(dependency)

            assert isinstance(client, OpenAILLMClient)

            mock_sdk_client.__enter__.assert_called_once_with()
            mock_sdk_client.__exit__.assert_not_called()

            with pytest.raises(StopIteration):
                next(dependency)

            mock_sdk_client.__exit__.assert_called_once_with(
                None,
                None,
                None,
            )
        finally:
            dependency.close()


def test_get_llm_client_releases_sdk_when_generator_is_closed(
    openai_settings: LLMSettings,
    mock_sdk_client: MagicMock,
) -> None:
    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=openai_settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
            return_value=mock_sdk_client,
        ),
    ):
        dependency = get_llm_client()

        try:
            next(dependency)

            mock_sdk_client.__enter__.assert_called_once_with()
            mock_sdk_client.__exit__.assert_not_called()

            dependency.close()

            mock_sdk_client.__exit__.assert_called_once()

            exception_type, exception, traceback = (
                mock_sdk_client.__exit__.call_args.args
            )

            assert exception_type is GeneratorExit
            assert isinstance(exception, GeneratorExit)
            assert traceback is not None

            dependency.close()

            mock_sdk_client.__exit__.assert_called_once()
        finally:
            dependency.close()


def test_get_llm_client_releases_sdk_when_exception_is_raised(
    openai_settings: LLMSettings,
    mock_sdk_client: MagicMock,
) -> None:
    error = RuntimeError("Investigation failed")

    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=openai_settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
            return_value=mock_sdk_client,
        ),
    ):
        dependency = get_llm_client()

        try:
            next(dependency)

            mock_sdk_client.__enter__.assert_called_once_with()
            mock_sdk_client.__exit__.assert_not_called()

            with pytest.raises(
                RuntimeError,
                match="Investigation failed",
            ) as exc_info:
                dependency.throw(error)

            assert exc_info.value is error

            mock_sdk_client.__exit__.assert_called_once()

            exception_type, exception, traceback = (
                mock_sdk_client.__exit__.call_args.args
            )

            assert exception_type is RuntimeError
            assert exception is error
            assert traceback is not None
        finally:
            dependency.close()


def test_get_llm_client_rejects_missing_api_key() -> None:
    settings = LLMSettings.model_construct(
        provider="openai",
        api_key=None,
        model="test-model",
    )

    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
        ) as mock_openai,
    ):
        dependency = get_llm_client()

        try:
            with pytest.raises(
                LLMConfigurationError,
                match="OpenAI requires an API key and a model",
            ):
                next(dependency)

            mock_openai.assert_not_called()
        finally:
            dependency.close()


def test_get_llm_client_rejects_missing_model(
    openai_settings: LLMSettings,
) -> None:
    settings = openai_settings.model_copy(
        update={"model": None},
    )

    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            return_value=settings,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
        ) as mock_openai,
    ):
        dependency = get_llm_client()

        try:
            with pytest.raises(
                LLMConfigurationError,
                match="OpenAI requires an API key and a model",
            ):
                next(dependency)

            mock_openai.assert_not_called()
        finally:
            dependency.close()


def test_get_llm_client_translates_invalid_configuration() -> None:
    with pytest.raises(ValidationError) as validation_error:
        LLMSettings(provider="openai")

    original_error = validation_error.value

    with (
        patch(
            "data_quality_copilot.dependencies.get_llm_settings",
            side_effect=original_error,
        ),
        patch(
            "data_quality_copilot.dependencies.OpenAI",
        ) as mock_openai,
    ):
        dependency = get_llm_client()

        try:
            with pytest.raises(
                LLMConfigurationError,
                match="LLM configuration is invalid",
            ) as exc_info:
                next(dependency)

            assert exc_info.value.__cause__ is original_error

            mock_openai.assert_not_called()
        finally:
            dependency.close()
