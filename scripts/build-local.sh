#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
tag=${1:-26.3}
revision=${2:-1}
mkdir -p .work dist
docker build -t freecad-debian12-builder .
docker run --rm --name freecad-debian12-build \
    -v "$PWD/.work:/work" -v "$PWD/dist:/output" \
    freecad-debian12-builder "$tag" "$revision"
timeout 15m docker run --rm \
    -v "$PWD/dist:/output:ro" -v "$PWD:/recipe:ro" \
    debian:12-slim bash /recipe/scripts/test-package.sh

