# Data Quality Copilot

An AI-ready data quality application designed to evolve into a Data Reliability Agent.

## Overview

Data Quality Copilot is a modular, database-backed application that combines deterministic data quality checks, structured validation, REST APIs, and extensible AI analysis capabilities.

The project is designed to bridge traditional Data Engineering and AI Engineering by transforming reliable data quality functions into structured, reusable tools that can be integrated with AI agents, automated workflows, and data platforms.

Rather than relying on LLMs to calculate data quality metrics, the application uses deterministic Python and SQL logic for computation and reserves AI capabilities for investigation, interpretation, and recommendations.

## Current Features

### Core Data Quality Engine

- Data quality failure rate calculation
- Threshold-based quality evaluation
- Configurable quality thresholds
- Dataset-level quality assessment
- Structured quality check results
- Input validation and business rule enforcement

### Database Integration

- DuckDB-backed data access
- SQL-based data quality checks
- Parameterized SQL queries
- Repository pattern and data access abstraction
- Read-only database connections
- Context-managed database connection lifecycle
- Configurable database path through environment variables

### REST API

- FastAPI-based REST endpoints
- Pydantic request and response models
- Automatic OpenAPI documentation
- Dependency injection
- Structured API responses
- Request validation and exception handling
- Database-backed quality check endpoints

### AI-ready Analysis

- Provider-independent LLM client interface
- Simulated LLM provider
- Structured quality analysis workflow
- Conditional AI invocation based on quality results
- Timeout handling and graceful degradation
- Mockable AI dependencies

### Software Engineering

- Modular application architecture
- Separation of concerns
- Unit and integration testing
- Dependency overrides and mocking
- Isolated in-memory database testing
- Automated coverage measurement
- Enforced code quality gates
- Reproducible dependency management

## Supported Data Quality Rules

| Rule | Description |
|---|---|
| Email Completeness | Detects missing email values |
| Age Validity | Detects missing ages and ages outside a configurable range |
| Customer ID Uniqueness | Detects excess duplicate customer IDs in the demo dataset |

Each quality rule produces structured metrics, including:

- Dataset name
- Total row count
- Failed row count
- Failure rate
- Quality threshold
- Pass or fail status

The overall dataset quality check passes only when all individual quality rules pass.

## Architecture

The application follows a layered architecture that separates API interfaces, application orchestration, business logic, data access, and external dependencies.

```text
                 Client / Future AI Agent
                            |
                            v
                   FastAPI REST API
                            |
                            v
                 Application Service
                     /           \
                    v             v
             Quality Engine   Repository Interface
                                    |
                                    v
                            DuckDB Repository
                                    |
                                    v
                              SQL Quality Rules
                                    |
                                    v
                              DuckDB Database
```

The AI analysis workflow follows a separate provider-independent design:

```text
Data Quality Result
        |
        v
AI Analysis Service
        |
        v
LLM Client Interface
        |
        v
Simulated LLM Provider
        |
        v
Analysis Response
```

### Architecture Responsibilities

| Layer | Responsibility |
|---|---|
| API Layer | HTTP communication, request handling, and response serialization |
| Application Service | Business use case orchestration and aggregation of quality results |
| Core Quality Service | Deterministic quality calculations and threshold evaluation |
| Schema Layer | Input validation and structured data contracts |
| Repository Layer | Database access abstraction |
| Database Layer | SQL execution and connection management |
| Dependency Layer | Component assembly and resource lifecycle management |
| AI Client Layer | Abstraction of external AI providers |

## Project Structure

```text
data-quality-copilot/
├── src/
│   └── data_quality_copilot/
│       ├── __init__.py
│       ├── api.py
│       ├── config.py
│       ├── dependencies.py
│       ├── exceptions.py
│       ├── schemas.py
│       ├── clients/
│       │   ├── __init__.py
│       │   └── simulated.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── connection.py
│       │   └── quality_rules.py
│       ├── repositories/
│       │   ├── __init__.py
│       │   └── quality.py
│       └── services/
│           ├── __init__.py
│           ├── quality.py
│           ├── analysis.py
│           └── dataset_quality.py
├── tests/
│   ├── conftest.py
│   ├── test_analysis.py
│   ├── test_api.py
│   ├── test_cli.py
│   ├── test_config.py
│   ├── test_connection.py
│   ├── test_dependencies.py
│   ├── test_dataset_api.py
│   ├── test_dataset_quality.py
│   ├── test_quality.py
│   ├── test_quality_rules.py
│   ├── test_quality_service.py
│   ├── test_repository.py
│   └── test_schemas.py
├── seed_database.py
├── pyproject.toml
├── uv.lock
├── .python-version
├── .gitignore
└── README.md
```

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| uv | Python environment and dependency management |
| Pydantic | Data validation and structured data contracts |
| FastAPI | REST API development |
| Uvicorn | ASGI application server |
| DuckDB | Analytical database and SQL execution |
| pytest | Automated testing |
| pytest-cov | Test coverage measurement |
| HTTPX | HTTP testing support |
| Ruff | Linting and code formatting |
| Git | Version control |
| GitHub | Source code management |

## Getting Started

### Prerequisites

- Git
- uv

Python and project dependencies are managed through uv.

### Clone the Repository

```bash
git clone https://github.com/ERICouuo/data-quality-copilot.git
cd data-quality-copilot
```

### Install Dependencies

```bash
uv sync --locked
```

The project uses `uv.lock` and `.python-version` to support reproducible development environments.

## Command-Line Interface

Run the standalone data quality evaluation:

```bash
uv run data-quality-copilot
```

Example output:

```text
Total Rows: 1000
Failed Rows: 120
Failure Rate: 12.00%
Threshold: 5.00%
Passed: False
```

The CLI demonstrates the core quality evaluation logic independently of the REST API and database layers.

## Initialize the Demo Database

Create the local DuckDB database:

```bash
uv run python seed_database.py
```

The seed script initializes a `customers` table containing synthetic customer records.

The demo dataset intentionally includes:

- Missing email values
- Invalid ages
- Missing ages
- Duplicate customer IDs

These records allow different data quality rules to be evaluated against predictable results.

**Warning:** The seed script creates or replaces the demo customers table. Do not run it against production data.

The generated database file is excluded from version control.

## Start the REST API

Run the application from the project root:

```bash
uv run uvicorn data_quality_copilot.api:app --reload
```

The API is available at:

http://127.0.0.1:8000

### Interactive API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI specification: http://127.0.0.1:8000/openapi.json

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health check |
| POST | `/quality/check` | Evaluate supplied data quality metrics |
| POST | `/quality/analyze` | Evaluate metrics and generate simulated AI analysis |
| POST | `/quality/dataset/check` | Execute database-backed quality checks |

### 1. Health Check

Endpoint:

```http
GET /health
```

Example response:

```json
{
  "status": "ok"
}
```

The health endpoint indicates application availability. It does not currently verify database or external AI provider readiness.

### 2. Evaluate Data Quality Metrics

Endpoint:

```http
POST /quality/check
```

Example request:

```json
{
  "dataset_name": "customers",
  "failed_rows": 120,
  "total_rows": 1000,
  "threshold": 0.05
}
```

Example response:

```json
{
  "dataset_name": "customers",
  "failed_rows": 120,
  "total_rows": 1000,
  "threshold": 0.05,
  "failure_rate": 0.12,
  "passed": false
}
```

The quality evaluation follows the rule:

```text
Failure Rate = Failed Rows / Total Rows

Passed = Failure Rate <= Threshold
```

An empty dataset currently returns a failure rate of zero under the demonstration policy.

### 3. AI-assisted Quality Analysis

Endpoint:

```http
POST /quality/analyze
```

Example request:

```json
{
  "dataset_name": "customers",
  "failed_rows": 120,
  "total_rows": 1000,
  "threshold": 0.05
}
```

Example response:

```json
{
  "quality_result": {
    "dataset_name": "customers",
    "failed_rows": 120,
    "total_rows": 1000,
    "threshold": 0.05,
    "failure_rate": 0.12,
    "passed": false
  },
  "analysis": "Simulated analysis: investigate upstream ETL transformations."
}
```

The analysis service invokes the configured AI provider only when the quality check fails.

When the quality check passes, unnecessary AI calls are skipped.

The current implementation uses a simulated LLM provider. No external LLM API or API key is required.

### 4. Database-backed Dataset Quality Checks

Endpoint:

```http
POST /quality/dataset/check
```

Example request:

```json
{
  "threshold": 0.05,
  "min_age": 0,
  "max_age": 120
}
```

Example response:

```json
{
  "dataset_name": "customers",
  "results": [
    {
      "rule_name": "email_completeness",
      "quality_result": {
        "dataset_name": "customers",
        "failed_rows": 2,
        "total_rows": 10,
        "threshold": 0.05,
        "failure_rate": 0.2,
        "passed": false
      }
    },
    {
      "rule_name": "age_validity",
      "quality_result": {
        "dataset_name": "customers",
        "failed_rows": 3,
        "total_rows": 10,
        "threshold": 0.05,
        "failure_rate": 0.3,
        "passed": false
      }
    },
    {
      "rule_name": "customer_id_uniqueness",
      "quality_result": {
        "dataset_name": "customers",
        "failed_rows": 1,
        "total_rows": 10,
        "threshold": 0.05,
        "failure_rate": 0.1,
        "passed": false
      }
    }
  ],
  "passed": false
}
```

Unlike the metric-based endpoint, this endpoint retrieves actual quality metrics from the database before performing quality evaluation.

### Default Configuration

An empty request body object is also supported:

```json
{}
```

Default values:

| Parameter | Default |
|---|---:|
| threshold | 0.05 |
| min_age | 0 |
| max_age | 120 |

### Example Quality Check Results

Using the default demo dataset:

| Quality Rule | Total Rows | Failed Rows | Failure Rate |
|---|---:|---:|---:|
| Email Completeness | 10 | 2 | 20% |
| Age Validity | 10 | 3 | 30% |
| Customer ID Uniqueness | 10 | 1 | 10% |

Changing the threshold changes the evaluation outcome without changing the underlying quality metrics.

| Threshold | Rules Passed | Overall Status |
|---|---:|---|
| 5% | 0/3 | Failed |
| 20% | 2/3 | Failed |
| 30% | 3/3 | Passed |

## Configuration

Application configuration is separated from business logic.

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DQ_DATABASE_PATH` | `quality.duckdb` | Path to the DuckDB database used by the API |

### Windows PowerShell

```powershell
$env:DQ_DATABASE_PATH = "custom.duckdb"
uv run uvicorn data_quality_copilot.api:app --reload
```

Restore the default configuration:

```powershell
Remove-Item Env:DQ_DATABASE_PATH
```

### Linux and macOS

```bash
export DQ_DATABASE_PATH="custom.duckdb"
uv run uvicorn data_quality_copilot.api:app --reload
```

Restore the default configuration:

```bash
unset DQ_DATABASE_PATH
```

The configured database must already exist and contain the expected customers table.

The API opens database connections in read-only mode.

## Error Handling and Reliability

The application distinguishes business outcomes from infrastructure and validation failures.

| HTTP Status | Meaning |
|---|---|
| 200 OK | Request successfully processed, regardless of quality pass or fail status |
| 422 Unprocessable Entity | Invalid request parameters |
| 503 Service Unavailable | Supported database connection or AI provider availability failures |
| 500 Internal Server Error | Unexpected application failure |

For example, an invalid age range is rejected:

```json
{
  "min_age": 120,
  "max_age": 0
}
```

When the configured database cannot be opened due to a handled database I/O error, the API returns:

```json
{
  "detail": "Quality database temporarily unavailable."
}
```

AI analysis timeouts are handled through a graceful degradation response.

Database connections are managed through context managers and yield-based dependencies to ensure resources are released after use.

## Testing Strategy

The project uses multiple levels of automated testing to verify deterministic behavior, component integration, and infrastructure reliability.

### Unit Tests

- Core quality calculations
- Threshold evaluation
- Pydantic schema validation
- Configuration management
- Mocked AI analysis
- Defensive error handling

### Database Integration Tests

- DuckDB connection lifecycle
- SQL-based quality rules
- Parameterized SQL queries
- Repository behavior
- In-memory database isolation
- Persistent database integration
- Read-only connection behavior

### API Integration Tests

- Request validation
- Response serialization
- Dependency injection
- Dependency overrides
- Database-backed API behavior
- Infrastructure failure handling
- Repeated request consistency

### AI Component Testing

The AI analysis service is tested using mock providers to verify:

- Conditional AI invocation
- Prompt construction
- Provider interaction
- Timeout handling
- Graceful degradation

Real LLM behavioral evaluation will be introduced when external model providers are integrated.

### Run All Tests

```bash
uv run pytest
```

### Run Tests with Detailed Output

```bash
uv run pytest -v
```

### Run Tests with Coverage

```bash
uv run pytest --cov
```

### Generate an HTML Coverage Report

```bash
uv run pytest --cov --cov-report=html
```

Open:

```text
htmlcov/index.html
```

### Quality Gate

The project enforces a minimum test coverage threshold of 90%, including branch coverage.

The latest verified development checkpoint contains 103 passing automated tests with 96.26% total coverage.

Coverage is treated as a useful engineering signal rather than a guarantee of correctness.

## Code Quality

### Linting

```bash
uv run ruff check .
```

### Format Code

```bash
uv run ruff format .
```

### Verify Formatting

```bash
uv run ruff format --check .
```

### Complete Local Quality Gate

```bash
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run pytest --cov
```

All quality checks should pass before changes are committed.

## Design Principles

### Separation of Concerns

HTTP handling, business orchestration, quality calculations, database access, and AI provider integration are maintained as separate components.

### Deterministic Computation First

Data quality metrics are calculated using deterministic Python and SQL logic rather than generated by an LLM.

AI capabilities are reserved for interpretation, investigation, and recommendations.

### Dependency Inversion

Application services depend on repository and AI client interfaces rather than concrete infrastructure implementations.

This enables alternative implementations without requiring changes to core business logic.

### Structured Data Contracts

Pydantic models define predictable input and output contracts.

These contracts provide a foundation for future AI tool calling and structured agent workflows.

### Resource Lifecycle Management

Database connections are managed explicitly using context managers and dependency injection.

Application services do not own database connection lifecycles.

### Testability

Dependencies can be replaced with mocks, fake repositories, and isolated databases.

Tests should be repeatable and independent of local development data.

### Reproducibility

Python versions and dependency versions are controlled through project configuration and lock files.

### Security by Design

The application uses parameterized SQL values, fixed quality rules, validated inputs, and read-only database access.

Read-only access is one security control and does not replace authentication, authorization, data access policies, or infrastructure isolation.

## AI Engineering Direction

Data Quality Copilot is designed to evolve from a deterministic data quality application into an AI-assisted data reliability system.

The intended future workflow is:

```text
Data Quality Monitoring
          |
          v
Anomaly Detection
          |
          v
Structured Quality Results
          |
          v
AI Investigation Agent
          |
          v
Metadata and Context Retrieval
          |
          v
Root Cause Analysis
          |
          v
Recommended Remediation
          |
          v
Human Review and Approval
```

Future AI agents will interact with validated tools and structured data contracts rather than directly generating unrestricted database queries.

## Roadmap

### Phase 1 — Software Engineering Foundation

- [x] Project initialization
- [x] Python environment management
- [x] Reproducible dependency management
- [x] Core data quality functions
- [x] CLI integration
- [x] Pydantic data models
- [x] Runtime validation
- [x] Automated unit testing
- [x] Mocking and dependency isolation
- [x] Test coverage and quality gates

### Phase 2 — API and Data Integration

- [x] FastAPI REST API
- [x] OpenAPI documentation
- [x] API integration testing
- [x] Dependency injection
- [x] DuckDB integration
- [x] SQL-based data quality rules
- [x] Repository pattern
- [x] Application service orchestration
- [x] Database-backed API endpoints
- [ ] Final database reliability and recovery validation
- [ ] End-to-end application integration

### Phase 3 — LLM Integration

- [x] LLM client abstraction
- [x] Simulated LLM provider
- [x] Conditional AI analysis workflow
- [ ] Real LLM provider integration
- [ ] Structured LLM outputs
- [ ] Prompt engineering
- [ ] Token usage and cost tracking
- [ ] Retry and rate limit management
- [ ] LLM evaluation

### Phase 4 — Context and Retrieval

- [ ] Data catalog integration
- [ ] Metadata retrieval
- [ ] Data lineage integration
- [ ] Embeddings and vector search
- [ ] Retrieval-Augmented Generation (RAG)
- [ ] Context-aware anomaly investigation

### Phase 5 — Data Reliability Agent

- [ ] AI tool calling
- [ ] Agent orchestration
- [ ] Multi-step anomaly investigation
- [ ] Root cause analysis
- [ ] Evidence-based recommendations
- [ ] Human-in-the-loop workflows
- [ ] Agent evaluation and guardrails

### Phase 6 — Production Engineering

- [ ] Structured logging
- [ ] Metrics and observability
- [ ] Distributed tracing
- [ ] Docker containerization
- [ ] CI/CD pipelines
- [ ] Authentication and authorization
- [ ] Deployment automation
- [ ] Production monitoring
- [ ] AgentOps

## Current Limitations

- Quality checks currently target a fixed customers table.
- Email completeness checks detect NULL values, not email format validity.
- Customer ID uniqueness uses an excess-duplicate metric under the demo dataset's non-null ID assumption.
- Empty datasets pass under the current demonstration policy.
- The demo database contains synthetic data only.
- The AI analysis provider is currently simulated.
- AI-generated recommendations have not yet been evaluated against real LLM outputs.
- Arbitrary SQL generation is not supported.
- Autonomous agent execution is not yet supported.
- Authentication, authorization, and production deployment are not yet implemented.
- The application is not intended for production use at its current stage.

## Project Status

**Version 0.1.0 — Active Development**

The project currently focuses on establishing reliable software engineering foundations, deterministic data quality capabilities, and AI-ready application architecture.

The long-term goal is to develop a configurable, observable, and extensible Data Reliability Agent that combines traditional data engineering capabilities with modern AI systems.

## Author

Developed as a hands-on AI Engineering portfolio project focused on the intersection of:

- Data Engineering
- Software Engineering
- Applied AI Engineering
- Data Reliability
- AI Agent Systems