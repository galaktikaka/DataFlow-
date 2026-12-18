#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" != "--publish" ]]; then
  echo "Usage: bash scripts/publish_engineering.sh --publish"
  exit 2
fi
expected="https://github.com/galaktikaka/DataFlow-.git"
remote="$(git remote get-url origin)"
if [[ "$remote" != "$expected" && "$remote" != "git@github.com:galaktikaka/DataFlow-.git" ]]; then
  echo "Unexpected origin: $remote" >&2
  exit 1
fi
if [[ -n "$(git status --porcelain)" ]]; then
  echo "Commit or save local changes before publishing." >&2
  exit 1
fi
gh auth status
if ! git ls-remote --exit-code origin refs/heads/develop >/dev/null; then
  echo "Publish and verify the integration branch develop first." >&2
  exit 1
fi
branches=(
  feature/DF-022-data-contracts
  feature/DF-023-ingestion-engine
  feature/DF-024-airflow-platform
  feature/DF-025-engineering-api
  test/DF-026-lineage-and-integration-tests
  feature/DF-028-demo-source-seeding
  test/DF-029-end-to-end-api
  fix/DF-030-worker-source-security
  fix/DF-031-local-platform-startup
  ci/DF-032-engineering-integration
  fix/DF-033-postgres-projection
  docs/DF-027-data-engineering-handbook
)
for branch in "${branches[@]}"; do
  git rev-parse --verify "refs/heads/$branch" >/dev/null
done
git push -u origin "${branches[@]}"
for branch in "${branches[@]}"; do
  task="$(printf '%s\n' "$branch" | cut -d/ -f2 | cut -c1-6)"
  if gh pr view "$branch" --json url -q .url >/dev/null 2>&1; then
    echo "PR already exists for $branch"
  else
    gh pr create --draft --base develop --head "$branch" \
      --title "$task Data Engineering" --body-file "docs/pull-requests/$task.md"
  fi
done
