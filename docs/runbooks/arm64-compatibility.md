# Apple Silicon compatibility

The foundation targets native ARM64 and x86-64 containers. The official image families publish ARM64 variants.

| Component | Selected version | Evidence |
| --- | --- | --- |
| Python | 3.12 slim | [Official ARM64 image](https://hub.docker.com/layers/arm64v8/python/3.12-slim/images/sha256-b10eb357bc0eb275df605545223eaa64ccce67175229a5c153b600acc279d899) |
| PostgreSQL | 17 Alpine | [Official ARM64 image tags](https://hub.docker.com/r/arm64v8/postgres/tags) |
| Node.js | 24 Alpine | [Official image tags](https://hub.docker.com/_/node/tags?name=24-alpine) |

The host inspected for this work reported macOS on arm64, Docker Compose, Node.js 24 and Python 3.14. Python 3.14 is outside the backend's supported range. Use Python 3.12 or 3.13 for native development, or use the container image.

The local Docker daemon was unavailable and registry DNS failed. Native image pulls and container startup therefore require verification on a connected machine. The CI Compose job exercises both profiles on Linux.
