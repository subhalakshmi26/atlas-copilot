# Atlas Copilot

Atlas Copilot is an enterprise support-and-knowledge copilot. The repository is
currently an early Python package scaffold; the application architecture and
runtime integrations are still to be documented.

## Requirements

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/) for environment
  and dependency management

## Setup

From the repository root, install Python 3.13 if it is not already available,
then create the project environment and install its dependencies:

```powershell
uv python install 3.13
uv sync
```

`uv sync` creates `.venv` and installs the project plus its development tools.
You do not need to activate the virtual environment when using `uv run`.

## Common commands

Run the CLI version check:

```powershell
uv run atlas-copilot --version
```

Run the test suite:

```powershell
uv run pytest
```

Check code style:

```powershell
uv run ruff check .
```

The current scaffold has existing Ruff findings in `cli.py` and its unit test;
resolve them as part of implementation before expecting this check to pass.

## Project layout

```text
src/atlas_copilot/
├── cli.py                 # Command-line entry point
├── agents/                # Agent behavior and orchestration
├── api/                   # External API or service interface
├── core/                  # Shared application logic
├── ingestion/             # Knowledge and document ingestion
└── models/                # Domain and data models
tests/
├── integration/           # Tests spanning components or external boundaries
└── unit/                  # Focused tests for individual units
```

The package folders and test directories are scaffolding. Treat the descriptions
above as intended areas of responsibility, not as a description of completed
implementation.

## Architecture

> **Architecture placeholder:** complete this section as components and data
> flows are implemented. Do not treat the suggested boundaries below as a
> finalized design.

When documenting the architecture, include:

1. A component/data-flow diagram showing the entry points, ingestion path,
   agent or application logic, and any persistence or external services.
2. The responsibility and public interfaces of each package under
   `src/atlas_copilot/`.
3. Where configuration and secrets come from, and how errors and logs are
   handled.
4. Important dependency boundaries and the decisions reviewers should preserve.

Update this section alongside architectural changes so that diagrams and
descriptions match the code.

## Contributing

- Keep application code under `src/atlas_copilot/` and tests under `tests/`.
- Add or update tests when changing behavior.
- Before opening a pull request, run `uv run pytest` and `uv run ruff check .`.
- Update the architecture section when a change introduces or alters a
  component, integration, or data flow.