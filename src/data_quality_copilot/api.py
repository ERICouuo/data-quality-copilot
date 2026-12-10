from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from data_quality_copilot.dependencies import get_llm_client
from data_quality_copilot.schemas import (
    DataQualityRequest,
    DataQualityResult,
    HealthResponse,
    QualityAnalysisResponse,
)
from data_quality_copilot.services.analysis import (
    LLMClient,
    analyze_quality_result,
)
from data_quality_copilot.services.quality import (
    run_quality_check,
)

app = FastAPI(
    title="Data Quality Copilot",
    description="An AI-ready data quality service.",
    version="0.1.0",
)


@app.get(
    "/health",
    response_model=HealthResponse,
)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post(
    "/quality/check",
    response_model=DataQualityResult,
)
def check_quality(
    request: DataQualityRequest,
) -> DataQualityResult:
    return run_quality_check(request)


@app.post(
    "/quality/analyze",
    response_model=QualityAnalysisResponse,
)
def analyze_quality(
    request: DataQualityRequest,
    llm_client: Annotated[
        LLMClient,
        Depends(get_llm_client),
    ],
) -> QualityAnalysisResponse:
    quality_result = run_quality_check(request)
    try:
        analysis = analyze_quality_result(
            quality_result,
            llm_client,
        )
    except ConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Analysis provider temporarily unavailable.",
        ) from exc
    return QualityAnalysisResponse(
        quality_result=quality_result,
        analysis=analysis,
    )
