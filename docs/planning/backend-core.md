# Backend Core task plan

Each task is implemented on a stacked branch. Phase 1 has not been merged into the local develop branch. Review and merge Phase 1 first, then retarget these pull requests to develop in dependency order.

| Task | Branch | Scope |
| --- | --- | --- |
| DF-010 | feature/DF-010-api-persistence | Database schema, migrations, API foundation |
| DF-011 | feature/DF-011-authentication | Passwords, JWT and refresh rotation |
| DF-012 | feature/DF-012-authorization | Workspace role policy and access checks |
| DF-013 | feature/DF-013-users | Current user and profile |
| DF-014 | feature/DF-014-workspaces | Workspace creation and membership |
| DF-015 | feature/DF-015-connectors | PostgreSQL, HTTPS and CSV adapters |
| DF-016 | feature/DF-016-data-sources | Scoped sources and encrypted credentials |
| DF-017 | feature/DF-017-pipelines | Pipeline definitions |
| DF-018 | feature/DF-018-pipeline-runs | Idempotent queued run requests and cancellation |
| DF-019 | feature/DF-019-audit-logs | Audit history, integration checks and documentation |

Run the full test suite against a disposable PostgreSQL database before accepting the stack. Each branch depends on the preceding branch. Publish and open PRs in that order.

## Publishing

After the verification checks pass, authenticate with `gh auth login`. If the Phase 1 base is not on GitHub, publish it with `git push -u origin chore/DF-006-ci-pipeline`. Then run `bash scripts/publish_backend.sh --publish` from the repository root. The script pushes the task branches and opens draft PRs against their preceding branches. Retarget each PR to develop after its predecessor merges.

## Governance follow-up

DF-020 tracks the task metadata and review preparation on `chore/DF-020-engineering-governance`. Its base is the unmerged Backend Core stack. Review it after DF-019 and retarget it to develop when the preceding work merges.
