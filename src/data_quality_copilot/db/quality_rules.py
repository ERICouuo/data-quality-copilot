import duckdb

from data_quality_copilot.schemas import DataQualityRequest


def check_email_completeness(
    connection: duckdb.DuckDBPyConnection,
    threshold: float = 0.05,
) -> DataQualityRequest:
    row = connection.execute("""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(*) FILTER (
                WHERE email IS NULL
            ) AS failed_rows
        FROM customers
    """).fetchone()

    if row is None:
        raise RuntimeError("Quality query returned no result")

    total_rows, failed_rows = row

    return DataQualityRequest(
        dataset_name="customers",
        failed_rows=failed_rows,
        total_rows=total_rows,
        threshold=threshold,
    )


def check_age_validity(
    connection: duckdb.DuckDBPyConnection,
    min_age: int = 0,
    max_age: int = 120,
    threshold: float = 0.05,
) -> DataQualityRequest:
    if min_age > max_age:
        raise ValueError("min_age must be less than or equal to max_age")

    row = connection.execute(
        """
        SELECT
            COUNT(*) AS total_rows,
            COUNT(*) FILTER (
                WHERE age IS NULL
                   OR age NOT BETWEEN ? AND ?
            ) AS failed_rows
        FROM customers
    """,
        [min_age, max_age],
    ).fetchone()

    if row is None:
        raise RuntimeError("Quality query returned no result")

    total_rows, failed_rows = row

    return DataQualityRequest(
        dataset_name="customers",
        failed_rows=failed_rows,
        total_rows=total_rows,
        threshold=threshold,
    )


def check_customer_id_uniqueness(
    connection: duckdb.DuckDBPyConnection,
    threshold: float = 0.05,
) -> DataQualityRequest:
    row = connection.execute("""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(*) - COUNT(DISTINCT customer_id)
                AS failed_rows
        FROM customers;
    """).fetchone()

    if row is None:
        raise RuntimeError("Quality query returned no result")

    total_rows, failed_rows = row

    return DataQualityRequest(
        dataset_name="customers",
        failed_rows=failed_rows,
        total_rows=total_rows,
        threshold=threshold,
    )
