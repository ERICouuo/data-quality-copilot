# Data Quality Copilot

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Tests](https://img.shields.io/badge/tests-235%20passing-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![DuckDB](https://img.shields.io/badge/database-DuckDB-yellow)

An AI-powered data quality investigation service that combines deterministic SQL validation with LLM-generated analysis and actionable recommendations.

Built as a portfolio project demonstrating the transition from Data Engineering to AI Engineering, with an emphasis on modular architecture, reliable LLM integration, automated testing, and production-oriented engineering practices.

## Key Features

- SQL-based data quality checks using DuckDB.
- Deterministic quality metrics and configurable failure thresholds.
- Structured request and response validation using Pydantic.
- Real OpenAI integration through the Responses API.
- Configuration-driven switching between real and simulated LLM providers.
- Conditional LLM generation for failed quality rules only.
- Structured investigation reports containing metrics, analyses, and summaries.
- Provider exception translation and sanitized HTTP error responses.
- Mock-based automated testing and separate live provider verification.

## Architecture

```mermaid
flowchart TD
    A[Client] --> B[FastAPI and Pydantic]
    B --> C[Investigation Service]
    C --> D[Quality Repository]
    D --> E[DuckDB]
    C --> F[Analysis Service]
    F --> G[LLMClient Protocol]
    G --> H[OpenAI Adapter]
    G --> I[Simulated Adapter]
    J[Validated Configuration] --> K[Dependency Injection]
    K --> H
    K --> I
    C --> L[Structured Investigation Report]
```

The application separates deterministic data quality calculations from probabilistic AI-generated interpretation.

LLM providers do not calculate quality metrics or determine whether a rule passes. They generate explanatory analysis based on the metrics produced by the application.

### Engineering Design

| Pattern | Purpose |
|---|---|
| Repository Pattern | Isolate database access from business logic |
| Dependency Injection | Manage dependencies and enable testing |
| Protocol-based Abstraction | Keep application services independent of LLM providers |
| Adapter Pattern | Encapsulate provider-specific SDK behavior |
| Configuration-driven Architecture | Switch providers without changing business logic |
| Exception Translation | Convert vendor exceptions into application-level errors |
| Context Managers | Manage database and SDK resource lifecycles |

## Technology Stack

- Python 3.12
- uv
- FastAPI and Uvicorn
- Pydantic v2
- DuckDB
- OpenAI Python SDK
- pytest and pytest-cov
- Ruff

## Getting Started

### 1. Install dependencies

```bash
git clone https://github.com/ERICouuo/data-quality-copilot.git
cd data-quality-copilot
uv sync --locked
```

### 2. Create the demonstration database

```bash
uv run python seed_database.py
```

The seed script creates a sample customers dataset with intentional data quality issues.

Run it against the demonstration database only, as it recreates the sample customers table.

### 3. Start the application

The default LLM provider is simulated. No API key or paid LLM request is required for local development.

```bash
uv run uvicorn data_quality_copilot.api:app --host 127.0.0.1 --port 8000
```

Interactive API documentation:

http://127.0.0.1:8000/docs

## LLM Provider Configuration

The application supports two provider modes:

| Provider | Purpose |
|---|---|
| simulated | Local development and demonstrations |
| openai | Real LLM-generated analysis |

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| DQ_LLM_PROVIDER | simulated | Select the LLM provider |
| OPENAI_API_KEY | None | Required for OpenAI mode |
| OPENAI_MODEL | None | Required for OpenAI mode |
| DQ_LLM_TIMEOUT | 30 | SDK request timeout in seconds |
| DQ_LLM_MAX_OUTPUT_TOKENS | 300 | Maximum output token budget |
| DQ_LLM_MAX_RETRIES | 0 | SDK retry limit |
| DQ_DATABASE_PATH | quality.duckdb | Database file path |

### Enable Real OpenAI Integration

PowerShell example:

```powershell
$env:DQ_LLM_PROVIDER = "openai"

$secureKey = Read-Host "OpenAI API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password
Remove-Variable secureKey

$env:OPENAI_MODEL = Read-Host "Supported OpenAI model"
$env:DQ_LLM_TIMEOUT = "30"
$env:DQ_LLM_MAX_OUTPUT_TOKENS = "1000"
$env:DQ_LLM_MAX_RETRIES = "0"

uv run uvicorn data_quality_copilot.api:app --host 127.0.0.1 --port 8000
```

Choose a Responses API-compatible model available to your OpenAI project.

Real provider requests may incur API charges. The configured output token budget is an upper bound, not a fixed token charge.

During live testing, a 300-token budget produced an incomplete response. Increasing the budget to 1000 allowed a subsequent investigation request to complete successfully. Appropriate budgets depend on the model, prompt, and workload.

Never commit API keys or local environment files.

To return to simulated mode, stop the server, change the provider, and restart:

```powershell
$env:DQ_LLM_PROVIDER = "simulated"
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Application health check |
| POST | /quality/check | Evaluate supplied quality metrics |
| POST | /quality/analyze | Analyze a single quality result |
| POST | /quality/dataset/check | Execute database quality rules |
| POST | /quality/dataset/investigate | Execute the full AI investigation workflow |

## Example Investigation

```bash
curl -X POST http://127.0.0.1:8000/quality/dataset/investigate \
  -H "Content-Type: application/json" \
  -d '{"threshold": 0.20}'
```

The sample dataset contains ten customer records.

| Quality Rule | Failed Rows | Failure Rate | Result |
|---|---:|---:|---|
| Email completeness | 2 | 20% | Passed |
| Age validity | 3 | 30% | Failed |
| Customer ID uniqueness | 1 | 10% | Passed |

At a 20% threshold, only the age validity rule fails.

The application returns:

- Three deterministic quality results.
- One analysis associated with the failed age validity rule.
- A summary containing three total rules, two passed rules, and one failed rule.

The real and simulated providers produce the same deterministic quality metrics. Only the analysis content differs.

## Conditional LLM Generation

The application invokes the LLM only for failed quality rules.

| Threshold | Failed Rules | Generation Calls |
|---|---:|---:|
| 5% | 3 | 3 |
| 10% | 2 | 2 |
| 20% | 1 | 1 |
| 30% | 0 | 0 |

Expected generation counts are verified using mocked SDK calls.

This design reduces unnecessary LLM requests, latency, and token consumption while preserving deterministic business decisions.

## Reliability and Error Handling

| Scenario | Application Behavior |
|---|---|
| Invalid request | HTTP 422 |
| Invalid provider configuration | HTTP 500 |
| Incomplete or empty LLM response | HTTP 502 |
| Provider connection failure | HTTP 503 |
| Provider rate limit or internal server failure | HTTP 503 |
| Database unavailable | HTTP 503 |
| LLM timeout during analysis | HTTP 200 with fallback analysis |
| All quality rules passed | HTTP 200 with no generated analyses |

Provider-specific exceptions are translated into application exceptions before being exposed through sanitized HTTP responses.

Incomplete model responses are rejected even when partial output text is available.

Timeout handling preserves deterministic quality metrics and provides fallback analysis.

## Testing and Quality Gates

```bash
uv run pytest --cov
uv run ruff check .
uv run ruff format --check .
uv sync --locked
```

### Current Quality Baseline

- 235 passing automated tests.
- 100% statement coverage.
- 100% branch coverage.
- Minimum coverage gate of 90%.
- Ruff linting and formatting checks passed.

The automated test suite covers:

- Deterministic quality calculations.
- Pydantic validation and report consistency.
- DuckDB queries and resource management.
- Repository and application service integration.
- FastAPI endpoints and HTTP error contracts.
- LLM adapter behavior and response validation.
- SDK exception translation.
- Provider configuration and dependency lifecycle.
- Conditional generation and mocked SDK workflow integration.
- Test environment isolation.

Automated tests use mocked LLM dependencies and SDK calls rather than paid generation requests.

### Live Integration Verification

Separate manual verification confirmed:

- Successful investigation using the real OpenAI provider.
- Successful investigation when all quality rules pass.
- Switching back to the simulated provider without changing business logic.
- Identification of an incomplete response caused by output token budget exhaustion.
- Successful subsequent generation after adjusting the runtime token budget.

Software test coverage does not establish the semantic correctness of generated AI analysis. Formal LLM evaluation remains a separate future improvement.

## Project Structure

```text
data-quality-copilot/
├── src/
│   └── data_quality_copilot/
│       ├── api.py
│       ├── config.py
│       ├── dependencies.py
│       ├── exceptions.py
│       ├── schemas.py
│       ├── clients/
│       │   ├── openai.py
│       │   └── simulated.py
│       ├── db/
│       │   ├── connection.py
│       │   └── quality_rules.py
│       ├── repositories/
│       │   └── quality.py
│       └── services/
│           ├── analysis.py
│           ├── dataset_quality.py
│           ├── investigation.py
│           └── quality.py
├── tests/
├── seed_database.py
├── pyproject.toml
├── uv.lock
└── README.md
```

## Current Limitations

- The investigation workflow is deterministic, not an autonomous agent.
- Quality rules currently target a demonstration customers dataset.
- Email completeness checks NULL values rather than full email validity.
- Uniqueness measures excess duplicate rows and assumes non-null customer IDs.
- Empty datasets pass under the current demonstration business convention.
- LLM analysis uses aggregate metrics without detailed rule-specific evidence.
- Generated analysis is plain text rather than schema-constrained LLM output.
- LLM requests are sequential.
- Formal semantic evaluation, structured observability, authentication, and advanced recovery policies are not yet implemented.

## Roadmap

- Rule-specific context engineering and evidence enrichment.
- Structured LLM outputs and semantic evaluation.
- Retrieval-augmented generation using data quality documentation.
- Tool calling and agent-based investigation.
- Structured logging, tracing, and token usage monitoring.
- Bounded retries and production reliability improvements.
- CI/CD and containerized deployment.
- Enterprise data platform integration.

## Author

Eric

Data Engineering → AI Engineering

This project demonstrates how established data engineering practices can be combined with modern LLM application architecture to build reliable, testable, and extensible AI systems.