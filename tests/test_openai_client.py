from unittest.mock import Mock

import httpx
import pytest
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    NotFoundError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)
from openai.types.responses import Response

from data_quality_copilot.clients.openai import (
    OpenAILLMClient,
    extract_response_text,
)
from data_quality_copilot.exceptions import (
    LLMConfigurationError,
    LLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def mock_response() -> Mock:
    response = Mock(spec=Response)
    response.status = "completed"
    response.output_text = "  Investigate upstream ETL mappings.  "

    return response


@pytest.fixture
def mock_openai_client(
    mock_response: Mock,
) -> Mock:
    client = Mock(spec=OpenAI)
    client.responses = Mock()
    client.responses.create.return_value = mock_response

    return client


@pytest.fixture
def llm_client(
    mock_openai_client: Mock,
) -> OpenAILLMClient:
    return OpenAILLMClient(
        client=mock_openai_client,
        model="test-model",
    )


# ============================================================
# SDK exception construction helpers
# ============================================================


def make_request() -> httpx.Request:
    return httpx.Request(
        "POST",
        "https://example.com/v1/responses",
    )


def make_status_error(
    error_class: type[APIStatusError],
    status_code: int,
) -> APIStatusError:
    response = httpx.Response(
        status_code=status_code,
        request=make_request(),
    )

    return error_class(
        "Simulated provider failure",
        response=response,
        body=None,
    )


# ============================================================
# Response extraction tests
# ============================================================


@pytest.mark.parametrize(
    ("status", "output_text", "expected", "error"),
    [
        (
            "completed",
            "Useful findings",
            "Useful findings",
            None,
        ),
        (
            "completed",
            "  Useful findings  ",
            "Useful findings",
            None,
        ),
        (
            "completed",
            "",
            None,
            LLMResponseError,
        ),
        (
            "completed",
            "   \n\t",
            None,
            LLMResponseError,
        ),
        (
            "incomplete",
            "Partial findings",
            None,
            LLMResponseError,
        ),
        (
            "failed",
            "",
            None,
            LLMResponseError,
        ),
    ],
)
def test_extract_response_text(
    status: str,
    output_text: str,
    expected: str | None,
    error: type[Exception] | None,
) -> None:
    response = Mock(spec=Response)
    response.status = status
    response.output_text = output_text

    if error is not None:
        with pytest.raises(error):
            extract_response_text(response)
    else:
        assert extract_response_text(response) == expected


# ============================================================
# Adapter happy path tests
# ============================================================


def test_generate_returns_validated_text(
    llm_client: OpenAILLMClient,
) -> None:
    result = llm_client.generate("User input")

    assert result == "Investigate upstream ETL mappings."


def test_generate_uses_correct_api_parameters(
    llm_client: OpenAILLMClient,
    mock_openai_client: Mock,
) -> None:
    llm_client.generate("User input")

    mock_openai_client.responses.create.assert_called_once_with(
        model="test-model",
        instructions="You are a data quality engineering assistant.",
        input="User input",
        max_output_tokens=300,
    )


def test_generate_passes_custom_model_and_token_limit(
    mock_openai_client: Mock,
) -> None:
    client = OpenAILLMClient(
        client=mock_openai_client,
        model="custom-model",
        max_output_tokens=321,
    )

    client.generate("User input")

    mock_openai_client.responses.create.assert_called_once_with(
        model="custom-model",
        instructions="You are a data quality engineering assistant.",
        input="User input",
        max_output_tokens=321,
    )


# ============================================================
# Invalid response tests
# ============================================================


@pytest.mark.parametrize(
    ("status", "output_text", "message"),
    [
        (
            "incomplete",
            "Partial findings",
            "Response did not complete successfully: incomplete",
        ),
        (
            "completed",
            "  \n",
            "Response output text is empty",
        ),
    ],
)
def test_generate_propagates_response_validation_errors(
    mock_openai_client: Mock,
    status: str,
    output_text: str,
    message: str,
) -> None:
    response = Mock(spec=Response)
    response.status = status
    response.output_text = output_text

    mock_openai_client.responses.create.return_value = response

    client = OpenAILLMClient(
        client=mock_openai_client,
        model="test-model",
    )

    with pytest.raises(LLMResponseError, match=message):
        client.generate("User input")

    mock_openai_client.responses.create.assert_called_once()


# ============================================================
# SDK exception translation tests
# ============================================================


@pytest.mark.parametrize(
    ("sdk_error", "expected_error", "message"),
    [
        pytest.param(
            APITimeoutError(request=make_request()),
            LLMTimeoutError,
            "LLM request timed out.",
            id="timeout",
        ),
        pytest.param(
            APIConnectionError(request=make_request()),
            LLMUnavailableError,
            "LLM provider is temporarily unavailable.",
            id="connection-error",
        ),
        pytest.param(
            make_status_error(AuthenticationError, 401),
            LLMConfigurationError,
            "LLM provider authentication failed.",
            id="authentication-error",
        ),
        pytest.param(
            make_status_error(PermissionDeniedError, 403),
            LLMConfigurationError,
            "LLM provider permission denied.",
            id="permission-denied",
        ),
        pytest.param(
            make_status_error(NotFoundError, 404),
            LLMConfigurationError,
            "LLM provider resource not found.",
            id="resource-not-found",
        ),
        pytest.param(
            make_status_error(BadRequestError, 400),
            LLMResponseError,
            "LLM provider returned a bad request.",
            id="bad-request",
        ),
        pytest.param(
            make_status_error(RateLimitError, 429),
            LLMUnavailableError,
            "LLM provider rate limit exceeded.",
            id="rate-limit",
        ),
        pytest.param(
            make_status_error(InternalServerError, 500),
            LLMUnavailableError,
            "LLM provider encountered an internal server error.",
            id="internal-server-error",
        ),
    ],
)
def test_generate_translates_sdk_errors(
    llm_client: OpenAILLMClient,
    mock_openai_client: Mock,
    sdk_error: Exception,
    expected_error: type[Exception],
    message: str,
) -> None:
    mock_openai_client.responses.create.side_effect = sdk_error

    with pytest.raises(expected_error) as exc_info:
        llm_client.generate("Analyze customer data quality.")

    assert type(exc_info.value) is expected_error
    assert str(exc_info.value) == message
    assert exc_info.value.__cause__ is sdk_error

    mock_openai_client.responses.create.assert_called_once()


# ============================================================
# Application exception compatibility tests
# ============================================================


def test_llm_timeout_error_is_compatible_with_timeout_error() -> None:
    assert issubclass(LLMTimeoutError, TimeoutError)


def test_llm_unavailable_error_is_compatible_with_connection_error() -> None:
    assert issubclass(LLMUnavailableError, ConnectionError)
