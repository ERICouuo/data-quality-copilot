from openai import (
    APIConnectionError,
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

from data_quality_copilot.exceptions import (
    LLMConfigurationError,
    LLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)


def extract_response_text(response: Response) -> str:
    if response.status != "completed":
        raise LLMResponseError(
            f"Response did not complete successfully: {response.status}"
        )

    text = response.output_text.strip()
    if not text:
        raise LLMResponseError("Response output text is empty")

    return text


class OpenAILLMClient:
    def __init__(
        self,
        client: OpenAI,
        model: str,
        max_output_tokens: int = 300,
    ) -> None:
        self._client = client
        self._model = model
        self._max_output_tokens = max_output_tokens
        self._instructions = "You are a data quality engineering assistant."

    def generate(self, prompt: str) -> str:
        try:
            response = self._client.responses.create(
                model=self._model,
                instructions=self._instructions,
                input=prompt,
                max_output_tokens=self._max_output_tokens,
            )
        except APITimeoutError as exc:
            raise LLMTimeoutError("LLM request timed out.") from exc
        except APIConnectionError as exc:
            raise LLMUnavailableError(
                "LLM provider is temporarily unavailable."
            ) from exc
        except AuthenticationError as exc:
            raise LLMConfigurationError("LLM provider authentication failed.") from exc
        except BadRequestError as exc:
            raise LLMResponseError("LLM provider returned a bad request.") from exc
        except InternalServerError as exc:
            raise LLMUnavailableError(
                "LLM provider encountered an internal server error."
            ) from exc
        except NotFoundError as exc:
            raise LLMConfigurationError("LLM provider resource not found.") from exc
        except PermissionDeniedError as exc:
            raise LLMConfigurationError("LLM provider permission denied.") from exc
        except RateLimitError as exc:
            raise LLMUnavailableError("LLM provider rate limit exceeded.") from exc

        return extract_response_text(response)
