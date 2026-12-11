import duckdb
import pytest

from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
    FakeQualityRepository,
    QualityRepository,
)
from data_quality_copilot.schemas import DataQualityRequest
from data_quality_copilot.services.quality import run_quality_check


@pytest.fixture
def repository(
    customer_connection: duckdb.DuckDBPyConnection,
) -> QualityRepository:
    return DuckDBQualityRepository(customer_connection)


def test_repository_get_email_metrics(
    repository: QualityRepository,
) -> None:
    request = repository.get_email_metrics()

    assert isinstance(request, DataQualityRequest)
    assert request.dataset_name == "customers"
    assert request.total_rows == 10
    assert request.failed_rows == 2
    assert request.threshold == pytest.approx(0.05)


def test_repository_get_age_metrics(
    repository: QualityRepository,
) -> None:
    request = repository.get_age_metrics(
        min_age=30,
        max_age=50,
        threshold=0.6,
    )

    assert request.total_rows == 10
    assert request.failed_rows == 6
    assert request.threshold == pytest.approx(0.6)


def test_repository_get_customer_id_metrics(
    repository: QualityRepository,
) -> None:
    request = repository.get_customer_id_metrics()

    assert request.total_rows == 10
    assert request.failed_rows == 1
    assert request.threshold == pytest.approx(0.05)


def test_repository_custom_threshold(
    repository: QualityRepository,
) -> None:
    request = repository.get_email_metrics(threshold=0.2)

    assert request.threshold == pytest.approx(0.2)


def test_repository_invalid_age_range(
    repository: QualityRepository,
) -> None:
    with pytest.raises(ValueError):
        repository.get_age_metrics(min_age=120, max_age=0)


def test_repository_empty_dataset(
    repository: QualityRepository,
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    customer_connection.execute("DELETE FROM customers")

    requests = (
        repository.get_email_metrics(),
        repository.get_age_metrics(min_age=30, max_age=50),
        repository.get_customer_id_metrics(),
    )

    assert all(request.total_rows == 0 for request in requests)
    assert all(request.failed_rows == 0 for request in requests)


def test_repository_does_not_close_connection(
    repository: QualityRepository,
    customer_connection: duckdb.DuckDBPyConnection,
) -> None:
    repository.get_email_metrics()
    repository.get_age_metrics(min_age=30, max_age=50)
    repository.get_customer_id_metrics()

    assert customer_connection.execute("SELECT 1").fetchone() == (1,)


def test_repository_service_integration(
    repository: QualityRepository,
) -> None:
    result = run_quality_check(repository.get_email_metrics())

    assert result.failure_rate == pytest.approx(0.2)
    assert result.passed is False


def test_fake_repository_service_integration() -> None:
    repository: QualityRepository = FakeQualityRepository()

    requests = (
        repository.get_email_metrics(),
        repository.get_age_metrics(min_age=30, max_age=50),
        repository.get_customer_id_metrics(),
    )
    results = [run_quality_check(request) for request in requests]

    assert [result.failure_rate for result in results] == pytest.approx([0.2, 0.3, 0.1])
    assert [result.passed for result in results] == [False, False, False]
