from typing import Any, Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator


class DataQualityRequest(BaseModel):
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
    status: Literal["ok"] = Field(description="Current application health status")


class QualityAnalysisResponse(BaseModel):
    quality_result: DataQualityResult
    analysis: str = Field(description="Analysis of the data quality result")
