from data_quality_copilot.repositories.quality import (
    QualityRepository,
)
from data_quality_copilot.schemas import (
    DatasetQualityRequest,
    DatasetQualityResponse,
    QualityRuleResult,
)
from data_quality_copilot.services.quality import run_quality_check


def run_dataset_quality_checks(
    request: DatasetQualityRequest,
    repository: QualityRepository,
) -> DatasetQualityResponse:
    email_metrics = repository.get_email_metrics(
        threshold=request.threshold,
    )

    email_result = QualityRuleResult(
        rule_name="email_completeness",
        quality_result=run_quality_check(email_metrics),
    )

    age_metrics = repository.get_age_metrics(
        min_age=request.min_age,
        max_age=request.max_age,
        threshold=request.threshold,
    )
    age_result = QualityRuleResult(
        rule_name="age_validity",
        quality_result=run_quality_check(age_metrics),
    )

    customer_id_metrics = repository.get_customer_id_metrics(
        threshold=request.threshold,
    )
    customer_id_result = QualityRuleResult(
        rule_name="customer_id_uniqueness",
        quality_result=run_quality_check(customer_id_metrics),
    )

    results = [
        email_result,
        age_result,
        customer_id_result,
    ]

    return DatasetQualityResponse(
        dataset_name="customers",
        results=results,
        passed=all(result.quality_result.passed for result in results),
    )
