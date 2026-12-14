# Data Quality Copilot

**An AI-ready data quality investigation backend built with Python, FastAPI, Pydantic, and DuckDB.**

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-yellow)
![Tests](https://img.shields.io/badge/tests-163%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen)
![Status](https://img.shields.io/badge/status-active%20development-blue)

## Overview

Data Quality Copilot combines deterministic data quality checks with LLM-assisted investigation to help data engineers identify quality issues, explore potential root causes, and generate structured investigation reports.

The project bridges Data Engineering, Software Engineering, and AI Engineering through a modular, testable backend architecture.

**Core principle: Deterministic computation first, AI interpretation second.**

SQL and Python calculate quality metrics and evaluate business rules. The LLM is responsible only for generating explanations and recommendations.

The current application uses a simulated LLM provider behind a replaceable client interface.

## Key Features

- **Data Quality Engine:** SQL-based completeness, validity, and uniqueness checks with configurable thresholds.
- **AI Investigation Workflow:** Conditional LLM invocation for failed quality rules.
- **Structured Reports:** Pydantic-validated investigation reports with cross-field consistency checks.
- **Modular Architecture:** Repository pattern, dependency injection, and protocol-based interfaces.
- **Reliability:** Read-only database access, resource lifecycle management, timeout fallback, and infrastructure error handling.
- **Automated Testing:** 163 passing tests with 100% measured statement and branch coverage.

## Architecture

```mermaid
flowchart TD
    A[Client / Future AI Agent] --> B[FastAPI]
    B --> C[Investigation Service]

    C --> D[Dataset Quality Service]
    D --> E[Quality Repository]
    E --> F[DuckDB SQL Rules]
    F --> G[Deterministic Quality Results]

    G --> H{Failed Rules?}
    H -->|Yes| I[Analysis Service]
    I --> J[LLM Client Interface]
    J --> K[Analysis Records]

    H -->|No| L[Empty Analyses]

    G --> M[Investigation Report]
    K --> M
    L --> M

    M --> N[Pydantic Validation]
    N --> O[JSON Response]
```

### Engineering Design

| Component | Responsibility |
|---|---|
| FastAPI | HTTP routing, dependency injection, exception mapping |
| Application Services | Workflow orchestration |
| Quality Engine | Deterministic business logic |
| Repository | Database access abstraction |
| DuckDB | SQL-based quality metrics |
| LLM Client | Replaceable text generation interface |
| Pydantic | Data contracts and report consistency validation |

The investigation service depends on repository and LLM interfaces rather than concrete infrastructure implementations, allowing providers to be replaced without rewriting the core workflow.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI, Uvicorn |
| Data Validation | Pydantic v2 |
| Database | DuckDB, SQL |
| Testing | pytest, pytest-cov, unittest.mock, HTTPX |
| Code Quality | Ruff |
| Dependency Management | uv |
| Version Control | Git, GitHub |

## Getting Started

### 1. Clone and Install

Prerequisites: Python 3.12, Git, and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/ERICouuo/data-quality-copilot.git
cd data-quality-copilot

uv sync --locked
```

Repository access is required if the repository is private.

### 2. Initialize the Sample Database

```bash
uv run python seed_database.py
```

This initializes a demonstration customer dataset containing ten records.

**Warning:** The seed script recreates the sample customers table. Use it only with demonstration data.

### 3. Start the API

```bash
uv run uvicorn data_quality_copilot.api:app