from data_quality_copilot.repositories.quality import QualityRepository
from data_quality_copilot.schemas import (
    DatasetQualityRequest,
    InvestigationReport,
    InvestigationSummary,
    RuleAnalysis,
)
from data_quality_copilot.services.analysis import (
    LLMClient,
    analyze_quality_result,
)
from data_quality_copilot.services.dataset_quality import (
    run_dataset_quality_checks,
)


def investigate_dataset(
    request: DatasetQualityRequest,
    repository: QualityRepository,
    llm_client: LLMClient,
) -> InvestigationReport:
    quality_result = run_dataset_quality_checks(
        request=request,
        repository=repository,
    )

    analyses = []
    for rule_result in quality_result.results:
        if not rule_result.quality_result.passed:
            analysis = analyze_quality_result(
                result=rule_result.quality_result,
                llm_client=llm_client,
            )
            analyses.append(
                RuleAnalysis(
                    rule_name=rule_result.rule_name,
                    analysis=analysis,
                )
            )

    total_rules = len(quality_result.results)
    failed_rules = sum(
        not rule_result.quality_result.passed for rule_result in quality_result.results
    )
    summary = InvestigationSummary(
        total_rules=total_rules,
        passed_rules=total_rules - failed_rules,
        failed_rules=failed_rules,
    )

    return InvestigationReport(
        quality_result=quality_result,
        analyses=analyses,
        summary=summary,
    )
