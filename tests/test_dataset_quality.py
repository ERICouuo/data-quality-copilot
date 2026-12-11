import duckdb
import pytest

from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
)
from data_quality_copilot.schemas import DatasetQualityRequest
from data_quality_copilot.services.dataset_quality import (
    run_dataset_quality_checks,
)


def test_dataset_quality_default(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    repository = DuckDBQualityRepository(customer_connection)

    result = run_dataset_quality_checks(
        DatasetQualityRequest(),
        repository,
    )

    assert result.dataset_name == "customers"
    assert len(result.results) == 3
    assert result.passed is False

    results = {item.rule_name: item.quality_result for item in result.results}

    assert results["email_completeness"].failure_rate == (pytest.approx(0.2))
    assert results["age_validity"].failure_rate == (pytest.approx(0.3))
    assert results["customer_id_uniqueness"].failure_rate == (pytest.approx(0.1))


def test_dataset_quality_all_pass(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    repository = DuckDBQualityRepository(customer_connection)

    result = run_dataset_quality_checks(
        DatasetQualityRequest(threshold=0.3),
        repository,
    )

    assert result.passed is True


def test_dataset_quality_partial_pass(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    repository = DuckDBQualityRepository(customer_connection)

    result = run_dataset_quality_checks(
        DatasetQualityRequest(threshold=0.2),
        repository,
    )

    assert result.passed is False
    assert sum(item.quality_result.passed for item in result.results) == 2


def test_dataset_quality_custom_age_range(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    repository = DuckDBQualityRepository(customer_connection)

    result = run_dataset_quality_checks(
        DatasetQualityRequest(min_age=30, max_age=50),
        repository,
    )

    age_result = next(
        item.quality_result
        for item in result.results
        if item.rule_name == "age_validity"
    )
    assert age_result.failure_rate == pytest.approx(0.6)


def test_dataset_quality_empty_dataset(
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    customer_connection.execute("DELETE FROM customers")
    repository = DuckDBQualityRepository(customer_connection)

    result = run_dataset_quality_checks(
        DatasetQualityRequest(),
        repository,
    )

    assert result.passed is True
    assert len(result.results) == 3
    assert all(
        item.quality_result.failure_rate == pytest.approx(0.0)
        for item in result.results
    )
