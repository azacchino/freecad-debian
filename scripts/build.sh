#!/usr/bin/env bash
set -Eeuo pipefail
tag=${1:-26.3}
revision=${2:-1}
[[ $tag =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?$ ]] || { echo 'Only stable numeric tags are supported.' >&2; exit 1; }
[[ $revision =~ ^[1-9][0-9]*$ ]] || exit 1
[[ $(dpkg --print-architecture) == amd64 ]] || { echo 'amd64 only' >&2; exit 1; }
source /etc/os-release
[[ $ID == debian && $VERSION_ID == 12 ]] || exit 1
prefix=/opt/freecad-debian12
src=/work/source-$tag
build=/work/build-$tag
envdir=/work/build-env-$tag
runtime=/work/runtime-env-$tag
out=/output
mkdir -p "$out"
exec > >(tee "$out/build.log") 2>&1
if [[ ! -d $src/.git ]]; then
    git clone --depth 1 --branch "$tag" --recurse-submodules --shallow-submodules \
        https://github.com/FreeCAD/FreeCAD.git "$src"
fi
[[ $(git -C "$src" describe --tags --exact-match) == "$tag" ]]
git -C "$src" submodule update --init --recursive --depth 1
python3 /recipe/scripts/lock-environments.py "$src/pixi.lock" "$out"
micromamba create -y -p "$envdir" --file "$out/build-explicit.txt"
micromamba create -y -p "$runtime" --file "$out/runtime-explicit.txt"
run() { micromamba run -p "$envdir" "$@"; }
export CCACHE_DIR=/work/ccache CCACHE_MAXSIZE=2G
run cmake --preset conda-linux-release -S "$src" -B "$build" \
    -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
    -DCMAKE_CXX_FLAGS_RELEASE='-O2 -DNDEBUG' -DCMAKE_C_FLAGS_RELEASE='-O2 -DNDEBUG' \
    -DFREECAD_WARN_ERROR=OFF -DFREECAD_USE_PCH=OFF \
    -DRELATIVE_RPATH=ON -DINSTALL_PREFER_SYMLINKS=OFF -DINSTALL_TO_SITEPACKAGES=OFF
# Limit memory consumption on both local machines and GitHub's public runners.
jobs=${BUILD_JOBS:-$(nproc)}
(( jobs > 4 )) && jobs=4
run cmake --build "$build" --parallel "$jobs"
version=$tag-$revision
stage=/work/package-$tag-$revision
mkdir -p "$stage$prefix"
# Rewrites conda prefixes and preserves dependency licenses and package metadata.
/pack-tools/bin/conda-pack -p "$runtime" --dest-prefix "$prefix" \
    --format tar -o /work/runtime.tar --force
tar -xf /work/runtime.tar -C "$stage$prefix"
rm /work/runtime.tar
DESTDIR="$stage" run cmake --install "$build" --strip
export PACKAGE_STAGE="$stage" PACKAGE_VERSION="$version" SOURCE_DIR="$src"
export RUNTIME_ENV="$runtime"
python3 /recipe/scripts/package.py
cp "$out/"*-explicit.txt "$stage/usr/share/doc/freecad-debian12/"
git -C "$src" rev-parse HEAD > "$stage/usr/share/doc/freecad-debian12/source-commit.txt"
git -C "$src" submodule status --recursive > "$stage/usr/share/doc/freecad-debian12/submodules.txt"
cp "$src/pixi.lock" "$stage/usr/share/doc/freecad-debian12/pixi.lock"
cp "$stage/usr/share/doc/freecad-debian12/source-commit.txt" "$out/"
cp "$stage/usr/share/doc/freecad-debian12/submodules.txt" "$out/"
# Include corresponding FreeCAD sources, with the exact vendored submodules.
tar --exclude=.git -cJf "$out/freecad-$tag-source.tar.xz" -C "$src" .
dpkg-deb --root-owner-group -Zxz -z3 --build "$stage" "$out/freecad-debian12_${version}_amd64.deb"
# Check the actual .deb in a second, clean Debian container before publishing.
dpkg-deb --info "$out/"*.deb
(cd "$out" && sha256sum ./*.deb ./*source.tar.xz ./*-explicit.txt ./source-commit.txt ./submodules.txt > SHA256SUMS)
