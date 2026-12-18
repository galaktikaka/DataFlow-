# DF-034 MinIO image build

## Goal
Restore the engineering stack when the previous Docker Hub tag cannot be pulled.

## Scope and dependencies
Build MinIO from its pinned upstream Go release in a multi-stage image. Mask generated CI secrets before exporting them. Depends on DF-032.

## Acceptance and tests
Validate Compose configuration, build the image on a Docker host, then run the integration workflow.

## Tracking
- Status: Testing
- Branch: `fix/DF-034-minio-image-build`
- Pull request: not created
- Limitations: image build and live CI require network and Docker access.
