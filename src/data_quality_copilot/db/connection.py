from collections.abc import Iterator
from contextlib import contextmanager

import duckdb


@contextmanager
def get_connection(
    database: str = ":memory:",
    *,
    read_only: bool = False,
) -> Iterator[duckdb.DuckDBPyConnection]:
    connection = duckdb.connect(
        database=database,
        read_only=read_only,
    )

    try:
        yield connection
    finally:
        connection.close()
