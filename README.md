# Data Quality Copilot

An AI-ready data quality application designed to evolve into a Data Reliability Agent.

## Overview

Data Quality Copilot provides reusable, deterministic data quality functions that can be integrated with REST APIs, AI agents, and automated data workflows.

## Current Features

- Data quality failure rate calculation
- Threshold-based quality evaluation
- Input validation and error handling
- Modular service architecture
- Command-line interface

## Tech Stack

- Python 3.12
- uv — Python and dependency management
- Pydantic — data validation
- FastAPI — planned REST API
- DuckDB — planned data processing
- pytest — automated testing
- Ruff — linting and formatting

## Getting Started

### Prerequisites

- Git
- uv

### Setup

```bash
uv sync --locked
```

### Run the Application

```bash
uv run data-quality-copilot
```

### Example Output

```text
Total Rows: 1000
Failed Rows: 120
Failure Rate: 12.00%
Threshold: 5.00%
Passed: False
```

### Code Quality

```bash
uv run ruff check .
uv run ruff format --check .
```

## Roadmap

- [x] Project initialization
- [x] Dependency management
- [x] Core data quality functions
- [x] CLI integration
- [ ] Pydantic data models
- [ ] Automated unit tests
- [ ] REST API
- [ ] DuckDB integration
- [ ] LLM-powered anomaly investigation
- [ ] Data Reliability Agent

## Design Principles

- Separation of concerns
- Reusable business logic
- Reproducible environments
- Deterministic execution
- Testability and reliability

## Project Status

Version 0.1.0 — Early development prototype.