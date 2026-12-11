from collections.abc import Callable
from unittest.mock import Mock

import duckdb
import pytest

from data_quality_copilot.db.quality_rules import (
    check_age_validity,
    check_customer_id_uniqueness,
    check_email_completeness,
)
from data_quality_copilot.schemas import DataQualityRequest
from data_quality_copilot.services.quality import run_quality_check


def test_email_completeness(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    request = check_email_completeness(customer_connection)

    assert request.dataset_name == "customers"
    assert request.total_rows == 10
    assert request.failed_rows == 2
    assert request.threshold == pytest.approx(0.05)


@pytest.mark.parametrize(
    "min_age,max_age,expected_failed_rows",
    [
        (0, 120, 3),
        (18, 65, 3),
        (30, 50, 6),
        (0, 200, 2),
    ],
)
def test_age_validity(
    customer_connection: duckdb.DuckDBPyConnection,
    min_age: int,
    max_age: int,
    expected_failed_rows: int,
) -> None:
    request = check_age_validity(
        customer_connection,
        min_age=min_age,
        max_age=max_age,
    )

    assert request.total_rows == 10
    assert request.failed_rows == expected_failed_rows


def test_invalid_age_range(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    with pytest.raises(ValueError):
        check_age_validity(customer_connection, min_age=120, max_age=0)


def test_customer_id_uniqueness(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    request = check_customer_id_uniqueness(customer_connection)

    assert request.total_rows == 10
    assert request.failed_rows == 1


def test_empty_dataset(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    customer_connection.execute("DELETE FROM customers")

    requests = (
        check_email_completeness(customer_connection),
        check_age_validity(customer_connection),
        check_customer_id_uniqueness(customer_connection),
    )

    for request in requests:
        assert request.total_rows == 0
        assert request.failed_rows == 0


def test_quality_rule_service_integration(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    request = check_email_completeness(customer_connection)

    result = run_quality_check(request)

    assert result.dataset_name == "customers"
    assert result.total_rows == 10
    assert result.failed_rows == 2
    assert result.failure_rate == pytest.approx(0.2)
    assert result.passed is False


def test_custom_threshold(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    request = check_email_completeness(
        customer_connection,
        threshold=0.2,
    )

    result = run_quality_check(request)

    assert request.threshold == pytest.approx(0.2)
    assert result.failure_rate == pytest.approx(0.2)
    assert result.passed is True


def test_quality_rule_does_not_close_connection(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    check_email_completeness(customer_connection)

    assert customer_connection.execute("SELECT 1").fetchone() == (1,)


@pytest.mark.parametrize(
    "quality_rule",
    [
        check_email_completeness,
        check_age_validity,
        check_customer_id_uniqueness,
    ],
    ids=[
        "email",
        "age",
        "customer_id",
    ],
)
def test_quality_query_returns_no_result(
    quality_rule: Callable[
        [duckdb.DuckDBPyConnection],
        DataQualityRequest,
    ],
) -> None:
    connection = Mock(spec=duckdb.DuckDBPyConnection)

    connection.execute.return_value.fetchone.return_value = None

    with pytest.raises(
        RuntimeError,
        match="Quality query returned no result",
    ):
        quality_rule(connection)

    connection.execute.assert_called_once()
