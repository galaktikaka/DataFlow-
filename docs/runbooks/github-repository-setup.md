# GitHub repository setup

Apply these settings manually after the repository's `main` and `develop` branches have been created. This checklist documents the intended setup; it does not change repository settings.

## Branch protection

For both `main` and `develop`:

1. Require pull requests before merging.
2. Require the `backend`, `frontend` and `compose` CI jobs and the `codeql` security job when available for the target branch. Verify the actual check names in GitHub before configuring protection.
3. Require conversation resolution and prevent force pushes and branch deletion.
4. Do not require a fixed number of human approvals unless the project has additional reviewers.

## Repository features

- Enable Issues and Projects.
- Enable Dependabot version updates from `.github/dependabot.yml`.
- Enable secret scanning and push protection if available for the repository plan.
- Publish releases only for a verified SemVer tag after the release workflow succeeds.
- Configure GitHub Container Registry only when the project has a container image to publish; do not add credentials or paid services for the initial foundation.

## Pull requests

Use the repository PR template. Merge feature branches into `develop`; merge a reviewed release branch into `main` when a release is ready. Do not make these settings or publish a release automatically as part of local development.
