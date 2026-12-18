# DataFlow Agent Instructions

## Before changing code

1. Read `PROJECT_SPEC.md`, `ARCHITECTURE.md`, `ROADMAP.md`, and `PROGRESS.md`.
2. Check the current branch, `git status`, and the relevant implementation.
3. Work on one task per branch. Create feature branches from `develop` when it exists; until the repository has a baseline, use a clearly named task branch.
4. Keep product requirements explicit. Mark unresolved product choices as open questions instead of inventing behavior.

## Engineering rules

- Use a modular monolith; keep domain logic independent from FastAPI and external systems.
- Prefer small, typed modules with clear ownership. Avoid catch-all `utils.py`, `services.py`, and `helpers.py` modules.
- Put configuration in environment variables and document safe defaults. Never commit secrets, real personal data, database dumps, or local environment files.
- Use synthetic data only.
- Add or update tests for behavior changes. Do not weaken existing checks to make a change pass.
- Keep documentation and `PROGRESS.md` current when a task changes project state.
- Use Conventional Commits in English. Do not rewrite published history or force-push.
- Do not publish, deploy, change repository visibility, or create paid resources without explicit authorization.

## Quality checks

- Ruff for lint and formatting.
- mypy for static typing.
- Pytest for automated tests.
- Run the checks relevant to the change and report exact outcomes. Never claim checks, pushes, or reviews that did not happen.

## GitHub workflow

- `main` is the stable branch and `develop` is the integration branch.
- Use `feature/*`, `fix/*`, `refactor/*`, `test/*`, `docs/*`, or `chore/*` branches.
- Do not commit directly to `main` or `develop` once normal branch development is established.
- Push only after verifying the remote and the working tree. Open a PR into `develop` when GitHub is available.
- Do not change repository settings or branch protection automatically.

## Task records and reviews

- Give each task a unique DF identifier and record its business goal, scope, dependencies, acceptance criteria, tests, status, branch, PR and limitations in `docs/tasks/`.
- Use Backlog, Ready, In Progress, In Review, Testing or Blocked for task status. Record completion and evidence in `PROGRESS.md`.
- Include motivation, implementation, architecture, database and security changes, tests, limitations and rollback in PR descriptions. Attach screenshots for UI changes.
- Self-review is not an independent human review. Do not merge with failing required checks or bypass branch protection.
- Feature and release branches start from develop. Hotfix branches start from main. Dependent unmerged tasks may be stacked as documented in `docs/git-workflow.md`.
- Update `CHANGELOG.md` for user-visible changes. Create SemVer tags only for verified releases with explicit authorization.
- Fetch before branching. If access fails, record the blocker and preserve local work. Never force-push or rewrite published history.
- Run locked Python dependencies and relevant tests. Verify database migrations against a disposable database. Do not run destructive migrations against valuable data.
- Keep security settings and repository visibility unchanged without explicit authorization.
