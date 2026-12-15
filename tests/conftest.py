from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

import duckdb
import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.api import app
from data_quality_copilot.db.connection import get_connection
from data_quality_copilot.dependencies import get_llm_client
from data_quality_copilot.schemas import (
    DataQualityRequest,
    DataQualityResult,
)
from data_quality_copilot.services.analysis import LLMClient
from data_quality_copilot.services.quality import run_quality_check


@pytest.fixture
def sample_quality_request() -> DataQualityRequest:
    return DataQualityRequest(
        dataset_name="customers",
        failed_rows=120,
        total_rows=1000,
        threshold=0.05,
    )


@pytest.fixture
def sample_quality_result(
    sample_quality_request: DataQualityRequest,
) -> DataQualityResult:
    return run_quality_check(sample_quality_request)


@pytest.fixture
def api_client() -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def mock_llm_client() -> Iterator[Mock]:
    mock_client = Mock(spec=LLMClient)

    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_llm_client] = lambda: mock_client

    try:
        yield mock_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


# Day 5 - Database Testing Fixtures


@pytest.fixture
def customer_connection() -> Iterator[duckdb.DuckDBPyConnection]:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE customers (
                customer_id INTEGER,
                email VARCHAR,
                age INTEGER
            )
        """)

        conn.execute("""
            INSERT INTO customers VALUES
                (1, 'alice@example.com', 25),
                (2, NULL, 30),
                (3, 'charlie@example.com', -5),
                (4, 'david@example.com', 150),
                (5, NULL, 40),
                (5, 'eve@example.com', 28),
                (6, 'frank@example.com', 35),
                (7, 'grace@example.com', NULL),
                (8, 'henry@example.com', 45),
                (9, 'ivy@example.com', 22)
        """)

        yield conn


@pytest.fixture
def persistent_customer_database(
    tmp_path: Path,
    customer_connection: duckdb.DuckDBPyConnection,
) -> Path:
    database_path = tmp_path / "quality.duckdb"

    with get_connection(str(database_path)) as connection:
        connection.execute("""
            CREATE TABLE customers (
                customer_id INTEGER,
                email VARCHAR,
                age INTEGER
            )
        """)

        rows = customer_connection.execute("SELECT * FROM customers").fetchall()

        connection.executemany(
            "INSERT INTO customers VALUES (?, ?, ?)",
            rows,
        )

    return database_path


@pytest.fixture(autouse=True)
def isolate_llm_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_LLM_PROVIDER",
        "simulated",
    )

    for variable in (
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "DQ_LLM_TIMEOUT",
        "DQ_LLM_MAX_OUTPUT_TOKENS",
        "DQ_LLM_MAX_RETRIES",
    ):
        monkeypatch.delenv(
            variable,
            raising=False,
        )
