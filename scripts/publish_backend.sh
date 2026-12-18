#!/usr/bin/env bash
set -euo pipefail

# Run from the repository root after verification and GitHub login.
if [[ "${1:-}" != "--publish" ]]; then
  echo "Usage: bash scripts/publish_backend.sh --publish"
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
base="chore/DF-006-ci-pipeline"
if ! git ls-remote --exit-code origin "refs/heads/$base" >/dev/null; then
  echo "Publish the Phase 1 base first: git push -u origin $base" >&2
  exit 1
fi
branches=(
  feature/DF-010-api-persistence
  feature/DF-011-authentication
  feature/DF-012-authorization
  feature/DF-013-users
  feature/DF-014-workspaces
  feature/DF-015-connectors
  feature/DF-016-data-sources
  feature/DF-017-pipelines
  feature/DF-018-pipeline-runs
  feature/DF-019-audit-logs
)
git push -u origin "${branches[@]}"
for branch in "${branches[@]}"; do
  # Extract the fixed DF-NNN prefix from the branch name.
  task="$(printf '%s\n' "$branch" | cut -d/ -f2 | cut -c1-6)"
  body="docs/pull-requests/$task.md"
  if gh pr view "$branch" --json url -q .url >/dev/null 2>&1; then
    echo "PR already exists for $branch"
  else
    gh pr create --draft --base "$base" --head "$branch" \
      --title "$task Backend Core" --body-file "$body"
  fi
  base="$branch"
done
