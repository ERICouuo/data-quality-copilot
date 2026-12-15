from collections.abc import Iterator
from contextlib import ExitStack

import duckdb
from openai import OpenAI
from pydantic import ValidationError

from data_quality_copilot.clients.openai import OpenAILLMClient
from data_quality_copilot.clients.simulated import (
    SimulatedLLMClient,
)
from data_quality_copilot.config import get_database_path, get_llm_settings
from data_quality_copilot.db.connection import get_connection
from data_quality_copilot.exceptions import (
    DatabaseUnavailableError,
    LLMConfigurationError,
)
from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
    QualityRepository,
)
from data_quality_copilot.services.analysis import LLMClient


def get_llm_client() -> Iterator[LLMClient]:
    try:
        settings = get_llm_settings()
    except ValidationError as exc:
        raise LLMConfigurationError("LLM configuration is invalid.") from exc

    if settings.provider == "simulated":
        yield SimulatedLLMClient()
        return

    if settings.api_key is None or settings.model is None:
        raise LLMConfigurationError("OpenAI requires an API key and a model.")

    api_key = settings.api_key.get_secret_value()

    with OpenAI(
        api_key=api_key,
        timeout=settings.timeout,
        max_retries=settings.max_retries,
    ) as sdk_client:
        yield OpenAILLMClient(
            client=sdk_client,
            model=settings.model,
            max_output_tokens=settings.max_output_tokens,
        )


def get_quality_repository() -> Iterator[QualityRepository]:
    with ExitStack() as stack:
        try:
            connection = stack.enter_context(
                get_connection(
                    get_database_path(),
                    read_only=True,
                )
            )
        except duckdb.IOException as exc:
            raise DatabaseUnavailableError("Quality database is unavailable.") from exc

        yield DuckDBQualityRepository(connection)
