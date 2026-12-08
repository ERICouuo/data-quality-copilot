import pytest

from data_quality_copilot.schemas import DataQualityRequest, DataQualityResult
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
