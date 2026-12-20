# Atlas Copilot

Atlas Copilot is an enterprise support-and-knowledge copilot designed to ingest, validate, normalize, and organize knowledge documents and support ticket data for downstream AI-powered workflows.

## Requirements

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/) for environment and dependency management

## Setup

From the repository root:

```powershell
uv python install 3.13
uv sync
```

`uv sync` creates `.venv` and installs the project and its development dependencies. You do not need to activate the virtual environment when using `uv run`.

## Common commands

Run the CLI version check:

```powershell
uv run atlas-copilot --version
```

Run all tests:

```powershell
uv run pytest
```

Run tests without coverage:

```powershell
uv run pytest --no-cov
```

Check code style:

```powershell
uv run ruff check .
```

Format code:

```powershell
uv run ruff format .
```

Check formatting:

```powershell
uv run ruff format --check .
```

Run strict type checking:

```powershell
uv run mypy src
```

## Architecture

### Overview

Atlas Copilot uses a modular architecture that separates domain models, ingestion, application logic, and external interfaces.

The ingestion layer collects information from heterogeneous sources, validates incoming data, and converts it into a common record format.

### Ingestion data flow

```text
              Knowledge Sources
                     |
        +------------+------------+
        |            |            |
     Markdown       CSV       REST API
        |            |            |
        v            v            v
  Markdown Loader  CSV Loader  REST Loader
        |            |            |
        +------------+------------+
                     |
              Pydantic Validation
                     |
                     v
             Ingestion Pipeline
                     |
                     v
             Normalized Corpus
                     |
                     v
             Quality Assessment
                     |
                     v
           Downstream AI Workflows
```

### Component responsibilities

**Models (`models/`)**

Contains strongly typed domain objects such as tickets, documents, answers, and agent execution records. These models define the core application data structures.

**Ingestion (`ingestion/`)**

Responsible for collecting and normalizing external knowledge and support ticket data.

- `markdown_loader.py` recursively loads Markdown knowledge documents.
- `csv_loader.py` reads CSV support ticket exports and handles malformed rows.
- `rest_loader.py` retrieves paginated ticket records from REST APIs and handles retries and request failures.
- `schemas.py` defines Pydantic input schemas and validates incoming records.
- `config.py` manages ingestion settings and environment-based configuration.
- `pipeline.py` coordinates the available loaders and produces a unified corpus.
- `quality.py` assesses record counts, duplicate identifiers, empty content, and ingestion errors.

**Agents (`agents/`)**

Provides the intended boundary for AI agent behavior and orchestration.

**API (`api/`)**

Provides the FastAPI HTTP service for asynchronous ingestion and document retrieval.

- `app.py` exposes health, ingestion, and document listing endpoints.
- `contracts.py` defines validated Pydantic request and response models.
- `service.py` coordinates asynchronous ingestion, bounded concurrency, retry handling, and in-memory document storage.

**Core (`core/`)**

Holds shared application functionality.

**CLI (`cli.py`)**

Provides the command-line entry point.

### Normalized record format

The ingestion pipeline converts documents and tickets into a common `IngestionRecord` schema.

Each record contains:

- `record_id`: Unique source record identifier.
- `record_type`: Document or ticket.
- `title`: Record title.
- `content`: Document content or ticket description.
- `source`: Origin of the record.
- `metadata`: Additional source-specific information.

This common structure allows downstream application and AI components to work with different source types consistently.

### Configuration and secrets

REST ingestion settings are loaded from environment variables.

Supported variables:

| Variable | Purpose |
|---|---|
| `ATLAS_REST_API_URL` | REST API endpoint |
| `ATLAS_REST_API_KEY` | Optional API key |
| `ATLAS_REST_TIMEOUT` | Request timeout |
| `ATLAS_REST_MAX_RETRIES` | Maximum retry attempts |
| `ATLAS_REST_BACKOFF_FACTOR` | Retry backoff factor |
| `ATLAS_REST_MAX_PAGES` | Maximum pages to retrieve |

Use `.env.example` as a configuration reference. Do not commit actual secrets or private environment files.

### Error handling and reliability

- Incoming records are validated before normalization.
- Invalid CSV rows and malformed API records are reported without discarding valid records.
- REST requests support timeouts, retries, and backoff for transient failures.
- REST failures do not prevent successful local Markdown and CSV ingestion.
- Logging provides diagnostic information for ingestion failures.

### Corpus quality assessment

The quality assessment reports:

- Total normalized records.
- Document and ticket counts.
- Counts grouped by source.
- Duplicate record identifiers.
- Empty content identifiers.
- Number of ingestion errors.
- Overall corpus validity.

An ingestion error is reported separately from corpus validity, allowing a partially ingested corpus to remain usable when its records pass quality checks.

## Practical ingestion example

The following example runs the pipeline with Markdown, CSV, and REST sources:

```python
from pathlib import Path

from atlas_copilot.ingestion.pipeline import run_ingestion
from atlas_copilot.ingestion.quality import assess_corpus

result = run_ingestion(
    markdown_directory=Path("data/knowledge"),
    csv_file=Path("data/support_tickets.csv"),
)

report = assess_corpus(result.records, result.errors)

print("Records:", report.total_records)
print("Documents:", report.document_count)
print("Tickets:", report.ticket_count)
print("Source counts:", report.source_counts)
print("Valid corpus:", report.is_valid)
print("Errors:", result.errors)
```

REST ingestion is enabled when `ATLAS_REST_API_URL` is configured in the environment.

## Project layout

```text
src/
  atlas_copilot/
    agents/
    api/
    core/
    ingestion/
      config.py
      csv_loader.py
      markdown_loader.py
      pipeline.py
      quality.py
      rest_loader.py
      schemas.py
    models/
    cli.py

tests/
  fixtures/
  integration/
    test_ingestion_pipeline.py
  unit/
```

## Testing and quality gates

Run the complete verification suite before submitting changes:

```powershell
uv run pytest
uv run mypy src
uv run ruff check .
```

Integration tests use temporary files and mocked HTTP responses to verify the complete ingestion flow without requiring a live external REST service.

## Day 2 — Domain Models and Quality Gate

### Domain Models

Implemented strongly typed domain models:

- **Ticket:** Support ticket with status, priority, and tags.
- **Document:** Knowledge document with immutable metadata.
- **Answer:** Generated response with source document references and confidence score.
- **AgentRun:** Agent execution tracking with lifecycle status and timestamps.

### Validation and Error Handling

- Added validation for required fields and data types.
- Implemented immutable domain models.
- Added timestamp and lifecycle consistency validation.
- Created a custom exception hierarchy:
  - AtlasError
  - RecoverableError
  - FatalError
  - ModelValidationError
  - ResourceNotFoundError
  - AgentExecutionError

### Testing and Quality Gates

- Added unit tests for domain models and exception handling.
- Added CLI tests.
- Configured pytest coverage threshold at 80%.
- Configured strict MyPy type checking.
- Configured Ruff linting.

### Validation Results

- Unit tests: 51 passed.
- Code coverage: 98.40%.
- MyPy: Passed.
- Ruff: Passed.

## Day 3 — Data and API Plumbing

### Multi-source ingestion

Implemented ingestion from three heterogeneous sources:

- Markdown knowledge documents.
- CSV support ticket exports.
- Paginated REST API ticket records.

### Normalization and validation

- Added Pydantic schemas for incoming records.
- Normalized documents and tickets into a common ingestion record.
- Added source-level counts and error reporting.
- Added corpus quality assessment for duplicate identifiers and empty content.

### Reliability and configuration

- Added environment-based REST configuration.
- Added REST timeout and retry handling.
- Added support for partial ingestion when an external source fails.
- Kept credentials out of source control.

### Integration testing

- Verified successful ingestion from all three sources.
- Verified local ingestion continues when REST requests fail.
- Used mocked HTTP responses to keep integration tests deterministic.

## Day 4 — Async Python and Service Layer

### FastAPI Service

Implemented an asynchronous FastAPI application exposing the Atlas Copilot ingestion pipeline through HTTP endpoints.

Available endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health check |
| POST | `/ingest` | Ingest Markdown or CSV sources |
| GET | `/documents` | Retrieve normalized documents with filtering and pagination |
| GET | `/docs` | Interactive Swagger API documentation |
| GET | `/openapi.json` | OpenAPI schema |

### Request and Response Contracts

- Added Pydantic request and response models.
- Rejected unexpected request fields.
- Added pagination validation and record-type filtering.
- Published the OpenAPI specification.

### Asynchronous Service Layer

- Used `asyncio.to_thread` to execute blocking ingestion outside the event loop.
- Added semaphore-based bounded concurrency.
- Added asynchronous retry handling with exponential backoff for transient network failures.
- Added asynchronous locking for document storage and retrieval.

### Testing

- Added API endpoint and contract tests.
- Added retry behavior and service configuration tests.
- Tested Markdown ingestion through the HTTP API.
- Verified document filtering and pagination.

### Docker Deployment

- Added a Python 3.13 slim-based Docker image.
- Configured a non-root application user.
- Added a Docker health check.
- Exposed the API on port 8000.

Build and run:

```powershell
docker build -t atlas-copilot:day4 .
docker run --rm -d --name atlas-copilot-day4 -p 8000:8000 atlas-copilot:day4
```

Verify the service:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

Stop the container:

```powershell
docker stop atlas-copilot-day4
```

### Day 4 Verification Results

- Automated tests: 143 passed.
- Code coverage: 98.68%.
- Ruff: Passed.
- MyPy: Passed across 22 source files.
- Docker image: Built successfully.
- Container health check: Healthy.
- HTTP health endpoint: Verified successfully.

## Contributing

- Keep application code under `src/atlas_copilot/`.
- Keep tests under `tests/`.
- Add or update tests when changing behavior.
- Update architecture documentation when introducing components or changing data flows.
- Run the complete test and quality checks before opening a pull request.

### Git workflow

Check the current branch and working tree:

```powershell
git status
```

Stage and commit changes:

```powershell
git add .
git commit -m "feat: complete day 3 ingestion pipeline"
git push
```

For the first push of a new branch:

```powershell
git push -u origin <branch-name>
```