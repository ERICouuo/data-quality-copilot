from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.api import app
from data_quality_copilot.dependencies import (
    get_quality_repository,
)
from data_quality_copilot.repositories.quality import (
    DuckDBQualityRepository,
    QualityRepository,
)


@pytest.fixture
def override_quality_repository(
    customer_connection: duckdb.DuckDBPyConnection,
) -> Iterator[QualityRepository]:
    repository = DuckDBQualityRepository(customer_connection)

    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_quality_repository] = lambda: repository

    try:
        yield repository
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


def test_dataset_check_default(
    api_client: TestClient,
    override_quality_repository: QualityRepository,
) -> None:
    response = api_client.post(
        "/quality/dataset/check",
        json={},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["dataset_name"] == "customers"
    assert body["passed"] is False
    assert len(body["results"]) == 3

    results = {item["rule_name"]: item["quality_result"] for item in body["results"]}

    assert results["email_completeness"]["failed_rows"] == 2
    assert results["age_validity"]["failed_rows"] == 3
    assert results["customer_id_uniqueness"]["failed_rows"] == 1


def test_dataset_check_all_pass(
    api_client: TestClient,
    override_quality_repository: QualityRepository,
) -> None:
    response = api_client.post(
        "/quality/dataset/check",
        json={"threshold": 0.3},
    )

    assert response.status_code == 200
    assert response.json()["passed"] is True


def test_dataset_check_custom_age_range(
    api_client: TestClient,
    override_quality_repository: QualityRepository,
) -> None:
    response = api_client.post(
        "/quality/dataset/check",
        json={"min_age": 30, "max_age": 50},
    )

    assert response.status_code == 200
    results = {
        item["rule_name"]: item["quality_result"] for item in response.json()["results"]
    }
    assert results["age_validity"]["failed_rows"] == 6


def test_dataset_check_invalid_age_range(
    api_client: TestClient,
    override_quality_repository: QualityRepository,
) -> None:
    response = api_client.post(
        "/quality/dataset/check",
        json={"min_age": 120, "max_age": 0},
    )

    assert response.status_code == 422


def test_dataset_check_invalid_threshold(
    api_client: TestClient,
    override_quality_repository: QualityRepository,
) -> None:
    response = api_client.post(
        "/quality/dataset/check",
        json={"threshold": 1.5},
    )

    assert response.status_code == 422


def test_dataset_repository_override_isolation() -> None:
    assert get_quality_repository not in app.dependency_overrides


def test_dataset_check_real_database(
    api_client: TestClient,
    persistent_customer_database: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    assert get_quality_repository not in app.dependency_overrides

    response = api_client.post(
        "/quality/dataset/check",
        json={},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["dataset_name"] == "customers"
    assert body["passed"] is False
    assert len(body["results"]) == 3

    results = {item["rule_name"]: item["quality_result"] for item in body["results"]}

    assert results["email_completeness"]["failed_rows"] == 2
    assert results["age_validity"]["failed_rows"] == 3
    assert results["customer_id_uniqueness"]["failed_rows"] == 1


def test_dataset_check_database_unavailable(
    api_client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(tmp_path / "missing.duckdb"),
    )

    response = api_client.post(
        "/quality/dataset/check",
        json={},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Quality database temporarily unavailable."}


def test_dataset_check_repeated_requests(
    api_client: TestClient,
    persistent_customer_database: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        str(persistent_customer_database),
    )

    response1 = api_client.post(
        "/quality/dataset/check",
        json={},
    )

    response2 = api_client.post(
        "/quality/dataset/check",
        json={},
    )
    response3 = api_client.post(
        "/quality/dataset/check",
        json={},
    )

    assert response1.status_code == 200
    assert response2.status_code == 200
    assert response3.status_code == 200

    body1 = response1.json()
    body2 = response2.json()
    body3 = response3.json()

    assert body1 == body2
    assert body1 == body3
    assert body2 == body3
