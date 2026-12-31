#!/usr/bin/env bash
# Run inside a fresh debian:12-slim container with /output and /recipe mounted read-only.
set -Eeuo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends /output/*.deb xvfb xauth desktop-file-utils
desktop-file-validate /usr/share/applications/freecad-debian12.desktop
mkdir -p /tmp/freecad-test
export HOME=/tmp/freecad-test QTWEBENGINE_DISABLE_SANDBOX=1 LIBGL_ALWAYS_SOFTWARE=1
timeout 5m freecadcmd-debian12 /recipe/scripts/smoke-test.py
test -f /tmp/freecad-test/cmd.ok
timeout 5m xvfb-run -a freecad-debian12 /recipe/scripts/smoke-test.FCMacro
test -f /tmp/freecad-test/gui.ok
# Check upgrades are owned by dpkg and can be removed cleanly.
dpkg-query -W freecad-debian12
apt-get remove -y freecad-debian12
test ! -e /usr/bin/freecad-debian12
test ! -e /opt/freecad-debian12/bin/FreeCAD
