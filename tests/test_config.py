import pytest

from data_quality_copilot.config import get_database_path


def test_database_path_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(
        "DQ_DATABASE_PATH",
        raising=False,
    )

    assert get_database_path() == "quality.duckdb"


def test_database_path_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "DQ_DATABASE_PATH",
        "custom.duckdb",
    )

    assert get_database_path() == "custom.duckdb"
