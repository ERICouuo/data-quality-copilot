from collections.abc import Iterator
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from data_quality_copilot.api import app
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
