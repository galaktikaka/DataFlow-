# Build the pinned upstream release locally. The previous Docker Hub tag
# is no longer available to anonymous CI runners.
FROM golang:1.24.8 AS build
ENV CGO_ENABLED=0 GOFLAGS=-p=2
RUN go install github.com/minio/minio@RELEASE.2025-10-15T17-29-55Z

FROM alpine:3.21
RUN apk add --no-cache ca-certificates
COPY --from=build /go/bin/minio /usr/local/bin/minio
EXPOSE 9000 9001
ENTRYPOINT ["/usr/local/bin/minio"]
