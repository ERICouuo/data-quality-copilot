from collections.abc import Iterator
from contextlib import ExitStack

import duckdb

from data_quality_copilot.clients.simulated import (
    SimulatedLLMClient,
)
from data_quality_copilot.config import get_database_path
from data_quality_copilot.db.connection import get_connection
from data_quality_copilot.exceptions import (
    DatabaseUnavailableError,
)
from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
    QualityRepository,
)
from data_quality_copilot.services.analysis import LLMClient


def get_llm_client() -> LLMClient:
    return SimulatedLLMClient()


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
