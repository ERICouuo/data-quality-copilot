from pathlib import Path

import duckdb
import pytest

from data_quality_copilot.db.connection import get_connection


def test_connection_executes_query() -> None:
    with get_connection() as conn:
        result = conn.execute("SELECT 42").fetchone()

        assert result == (42,)


def test_connection_closes_after_context() -> None:
    with get_connection() as conn:
        conn.execute("SELECT 1")

    with pytest.raises(duckdb.ConnectionException):
        conn.execute("SELECT 1")


def test_connection_closes_after_exception() -> None:
    with pytest.raises(RuntimeError, match="test exception"), get_connection() as conn:
        conn.execute("SELECT 1")
        raise RuntimeError("test exception")

    with pytest.raises(duckdb.ConnectionException):
        conn.execute("SELECT 1")


def test_in_memory_connections_are_isolated() -> None:
    with get_connection() as conn1:
        conn1.execute("CREATE TABLE demo (id INTEGER)")
        conn1.execute("INSERT INTO demo VALUES (1)")

        with get_connection() as conn2:
            assert conn2.execute("SHOW TABLES").fetchall() == []

        assert conn1.execute("SELECT * FROM demo").fetchall() == [(1,)]


def test_persistent_database_retains_data(
    tmp_path: Path,
) -> None:
    database = str(tmp_path / "quality.duckdb")

    with get_connection(database) as conn:
        conn.execute("CREATE TABLE demo (id INTEGER)")
        conn.execute("INSERT INTO demo VALUES (1)")

    with get_connection(database) as conn:
        result = conn.execute("SELECT * FROM demo").fetchall()

        assert result == [(1,)]


def test_read_only_connection_rejects_writes(
    tmp_path: Path,
) -> None:
    database = str(tmp_path / "read_only.duckdb")

    with get_connection(database) as conn:
        conn.execute("CREATE TABLE demo (id INTEGER)")
        conn.execute("INSERT INTO demo VALUES (1)")

    with get_connection(database, read_only=True) as conn:
        result = conn.execute("SELECT * FROM demo").fetchall()
        assert result == [(1,)]

        with pytest.raises(
            duckdb.InvalidInputException,
            match="read-only mode",
        ):
            conn.execute("INSERT INTO demo VALUES (2)")

        result = conn.execute("SELECT * FROM demo").fetchall()
        assert result == [(1,)]
