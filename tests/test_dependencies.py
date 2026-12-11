from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import duckdb
import pytest

from data_quality_copilot.db.connection import get_connection
from data_quality_copilot.dependencies import get_quality_repository
from data_quality_copilot.exceptions import DatabaseUnavailableError


def test_quality_repository_dependency(
    persistent_customer_database: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    dependency = get_quality_repository()

    try:
        repository = next(dependency)

        result = repository.get_email_metrics()

        assert result.total_rows == 10
        assert result.failed_rows == 2

    finally:
        dependency.close()


def test_quality_repository_closes_connection(
    persistent_customer_database: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connections: list[duckdb.DuckDBPyConnection] = []

    @contextmanager
    def tracked_connection(
        database: str,
        *,
        read_only: bool = False,
    ) -> Iterator[duckdb.DuckDBPyConnection]:
        assert read_only is True

        with get_connection(
            database,
            read_only=read_only,
        ) as connection:
            connections.append(connection)
            yield connection

    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    monkeypatch.setattr(
        "data_quality_copilot.dependencies.get_connection",
        tracked_connection,
    )

    dependency = get_quality_repository()

    try:
        repository = next(dependency)
        assert repository.get_email_metrics().total_rows == 10
    finally:
        dependency.close()

    assert len(connections) == 1

    with pytest.raises(duckdb.ConnectionException):
        connections[0].execute("SELECT 1")


def test_quality_repository_missing_database(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(tmp_path / "missing.duckdb"),
    )

    dependency = get_quality_repository()

    try:
        with pytest.raises(DatabaseUnavailableError):
            next(dependency)
    finally:
        dependency.close()
