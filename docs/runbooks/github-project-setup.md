# GitHub project setup

The Phase 1 milestone and issue drafts are stored in [the plan](../planning/github-issues.json). Review the plan before synchronization.

```bash
python3 scripts/sync_github_plan.py
gh auth status
python3 scripts/sync_github_plan.py --apply
```

The script verifies the origin URL, looks for existing issues and the milestone, and creates only missing entries. It leaves existing items unchanged. It requires GitHub CLI authentication and repository access.

After the task branches are published, open stacked pull requests in dependency order. Retarget each pull request to develop after its predecessor is merged. Configure branch protection and required checks in GitHub once the branches and checks exist.

## Backend Core

Preview the backend task plan with `python3 scripts/sync_github_plan.py --plan backend`. Once authenticated and authorized, use `python3 scripts/sync_github_plan.py --plan backend --apply` to create missing issues and the milestone. Existing issues with the same DF identifier are skipped.
