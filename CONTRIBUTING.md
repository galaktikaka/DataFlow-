# Contributing

## Setup

Install Python 3.12+ and `uv`, then run:

```bash
uv sync --extra dev
```

## Branches and commits

Use a task branch such as `feature/DF-012-run-history`. Feature branches should start from `develop` once that branch exists. Write commit messages using Conventional Commits in English, for example `feat(api): expose pipeline run status`.

## Before opening a pull request

Run the relevant checks:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

Describe the motivation, implementation, architecture or database changes, security considerations, tests, limitations, and rollback plan. Do not claim human review based on automated self-review.
