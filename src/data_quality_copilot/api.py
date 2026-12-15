from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from data_quality_copilot.dependencies import (
    get_llm_client,
    get_quality_repository,
)
from data_quality_copilot.exceptions import (
    DatabaseUnavailableError,
    LLMConfigurationError,
    LLMResponseError,
)
from data_quality_copilot.repositories.quality import (
    QualityRepository,
)
from data_quality_copilot.schemas import (
    DataQualityRequest,
    DataQualityResult,
    DatasetQualityRequest,
    DatasetQualityResponse,
    HealthResponse,
    InvestigationReport,
    QualityAnalysisResponse,
)
from data_quality_copilot.services.analysis import (
    LLMClient,
    analyze_quality_result,
)
from data_quality_copilot.services.dataset_quality import (
    run_dataset_quality_checks,
)
from data_quality_copilot.services.investigation import (
    investigate_dataset,
)
from data_quality_copilot.services.quality import (
    run_quality_check,
)

app = FastAPI(
    title="Data Quality Copilot",
    description="An AI-ready data quality service.",
    version="0.1.0",
)


@app.exception_handler(DatabaseUnavailableError)
async def handle_database_unavailable(
    request: Request,
    exc: DatabaseUnavailableError,
) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"detail": "Quality database temporarily unavailable."},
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


@app.post(
    "/quality/dataset/check",
    response_model=DatasetQualityResponse,
)
def check_dataset_quality(
    request: DatasetQualityRequest,
    repository: Annotated[
        QualityRepository,
        Depends(get_quality_repository),
    ],
) -> DatasetQualityResponse:
    return run_dataset_quality_checks(
        request,
        repository,
    )


@app.post(
    "/quality/dataset/investigate",
    response_model=InvestigationReport,
)
def investigate_quality_dataset(
    request: DatasetQualityRequest,
    repository: Annotated[
        QualityRepository,
        Depends(get_quality_repository),
    ],
    llm_client: Annotated[
        LLMClient,
        Depends(get_llm_client),
    ],
) -> InvestigationReport:
    try:
        return investigate_dataset(
            request=request,
            repository=repository,
            llm_client=llm_client,
        )
    except ConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Analysis provider temporarily unavailable.",
        ) from exc


@app.exception_handler(LLMConfigurationError)
async def handle_llm_configuration_error(
    request: Request,
    exc: LLMConfigurationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Analysis provider configuration error."},
    )


@app.exception_handler(LLMResponseError)
async def handle_llm_response_error(
    request: Request,
    exc: LLMResponseError,
) -> JSONResponse:
    return JSONResponse(
        status_code=502,
        content={"detail": "Analysis provider returned an invalid response."},
    )
