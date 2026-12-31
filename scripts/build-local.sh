#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
tag=${1:-26.3}
revision=${2:-1}
output=$PWD/dist/$tag-$revision
mkdir -p .work "$output"
docker build -t freecad-debian12-builder .
docker run --rm --entrypoint python3 -v "$PWD:/recipe:ro" \
    freecad-debian12-builder -m unittest discover -s /recipe/tests -v
docker run --rm --name freecad-debian12-build \
    -v "$PWD/.work:/work" -v "$output:/output" \
    freecad-debian12-builder "$tag" "$revision"
timeout 15m docker run --rm \
    -e EXPECTED_TAG="$tag" \
    -v "$output:/output:ro" -v "$PWD:/recipe:ro" \
    debian:12-slim bash /recipe/scripts/test-package.sh
