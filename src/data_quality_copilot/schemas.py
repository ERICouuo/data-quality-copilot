from typing import Any, Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator


class DataQualityRequest(BaseModel):
    """Input contract for a data quality check."""

    dataset_name: str = Field(
        min_length=1,
        max_length=100,
        strict=True,
        description="Name of the dataset to be checked",
    )

    failed_rows: int = Field(
        ge=0,
        strict=True,
        description="Number of rows that failed the quality check",
    )

    total_rows: int = Field(
        ge=0,
        strict=True,
        description="Total number of rows in the dataset",
    )

    threshold: float = Field(
        default=0.05,
        ge=0,
        le=1,
        strict=True,
        description="Maximum acceptable failure rate",
    )

    @field_validator("dataset_name", mode="before")
    @classmethod
    def normalize_dataset_name(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def validate_row_counts(self) -> Self:
        if self.failed_rows > self.total_rows:
            raise ValueError("failed_rows cannot exceed total_rows")

        return self


class DataQualityResult(BaseModel):
    """Output contract for a data quality check."""

    dataset_name: str = Field(
        min_length=1,
        max_length=100,
        description="Name of the dataset to be checked",
    )

    failed_rows: int = Field(
        ge=0,
        strict=True,
        description="Number of rows that failed the quality check",
    )

    total_rows: int = Field(
        ge=0,
        strict=True,
        description="Total number of rows in the dataset",
    )

    threshold: float = Field(
        ge=0,
        le=1,
        strict=True,
        description="Maximum acceptable failure rate",
    )

    failure_rate: float = Field(
        ge=0,
        le=1,
        strict=True,
        description="Actual failure rate",
    )

    passed: bool = Field(
        strict=True,
        description="Whether the dataset passed the quality check",
    )


class HealthResponse(BaseModel):
    """Response contract for the health check endpoint."""

    status: Literal["ok"] = Field(
        description="Current application health status",
    )


class QualityAnalysisResponse(BaseModel):
    """Response contract for AI-powered quality analysis."""

    quality_result: DataQualityResult

    analysis: str = Field(
        description="Analysis of the data quality result",
    )


class DatasetQualityRequest(BaseModel):
    """Configuration for dataset-level quality checks."""

    threshold: float = Field(
        default=0.05,
        ge=0,
        le=1,
        strict=True,
    )

    min_age: int = Field(
        default=0,
        strict=True,
    )

    max_age: int = Field(
        default=120,
        strict=True,
    )

    @model_validator(mode="after")
    def validate_age_range(self) -> Self:
        if self.min_age > self.max_age:
            raise ValueError("min_age must be less than or equal to max_age")

        return self


QualityRuleName = Literal[
    "email_completeness",
    "age_validity",
    "customer_id_uniqueness",
]


class QualityRuleResult(BaseModel):
    rule_name: QualityRuleName
    quality_result: DataQualityResult


class DatasetQualityResponse(BaseModel):
    """Combined results of dataset-level quality checks."""

    dataset_name: str

    results: list[QualityRuleResult]

    passed: bool


class RuleAnalysis(BaseModel):
    rule_name: QualityRuleName
    analysis: str = Field(min_length=1)

    @field_validator("analysis", mode="before")
    @classmethod
    def normalize_analysis(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()

        return value


class InvestigationSummary(BaseModel):
    """Summary counts for a quality investigation."""

    total_rules: int = Field(ge=0, strict=True)
    passed_rules: int = Field(ge=0, strict=True)
    failed_rules: int = Field(ge=0, strict=True)

    @model_validator(mode="after")
    def validate_counts(self) -> Self:
        if self.passed_rules + self.failed_rules != self.total_rules:
            raise ValueError("total_rules must equal passed_rules + failed_rules")

        return self


class InvestigationReport(BaseModel):
    """Combined quality results and rule analyses for an investigation."""

    quality_result: DatasetQualityResponse

    analyses: list[RuleAnalysis]

    summary: InvestigationSummary

    @model_validator(mode="after")
    def validate_report_consistency(self) -> Self:
        results = self.quality_result.results

        # Extract actual rule names and failed rule names.
        rule_names = [result.rule_name for result in results]
        failed_rule_names = {
            result.rule_name for result in results if not result.quality_result.passed
        }

        # Calculate actual total, passed and failed counts.
        actual_total = len(results)

        actual_failed = sum(not result.quality_result.passed for result in results)

        actual_passed = actual_total - actual_failed

        # Validate summary counts.
        expected_summary = InvestigationSummary(
            total_rules=actual_total,
            passed_rules=actual_passed,
            failed_rules=actual_failed,
        )

        if self.summary != expected_summary:
            raise ValueError("summary does not match the quality results")
        # Validate the overall passed status.
        actual_passed_status = actual_failed == 0
        if self.quality_result.passed != actual_passed_status:
            raise ValueError("quality_result.passed does not match the quality results")

        # Detect duplicate quality rule names.
        if len(rule_names) != len(set(rule_names)):
            raise ValueError("duplicate quality rule names are not allowed")

        # Detect duplicate analysis rule names.
        analysis_rule_names = [analysis.rule_name for analysis in self.analyses]
        if len(analysis_rule_names) != len(set(analysis_rule_names)):
            raise ValueError("duplicate analysis rule names are not allowed")

        # Analysis entries must correspond exactly to the failed rules.
        if set(analysis_rule_names) != failed_rule_names:
            raise ValueError("analyses must match the failed quality rules")

        return self
