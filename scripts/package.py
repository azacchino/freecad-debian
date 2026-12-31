#!/usr/bin/env python3
"""Debian integration. No maintainer scripts, system library replacements or downloads."""
import os
import json
import shutil
from pathlib import Path

stage = Path(os.environ["PACKAGE_STAGE"])
version = os.environ["PACKAGE_VERSION"]
source = Path(os.environ["SOURCE_DIR"])


def write(path, content, mode=0o644):
    target = stage / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    target.chmod(mode)


write("/DEBIAN/control", f"""Package: freecad-debian12
Version: {version}
Section: graphics
Priority: optional
Architecture: amd64
Maintainer: azacchino <azacchino@users.noreply.github.com>
Homepage: https://github.com/azacchino/freecad-debian
Depends: libc6 (>= 2.36), libgl1, libegl1, libglu1-mesa, libopengl0, libgl1-mesa-dri, libx11-6, libxext6, libxrender1, libxi6, libxrandr2, libxcursor1, libxinerama1, libxkbcommon-x11-0, libxcb-cursor0, libdbus-1-3, libfontconfig1, libnss3, libasound2, ca-certificates
Description: FreeCAD for Debian 12 with an isolated runtime
 FreeCAD compiled from the official stable source tag. Qt, Python and CAD
 libraries from the upstream conda-forge lock are bundled under /opt.
 This is an unofficial community package for Debian 12 amd64.
""")
launcher = """#!/bin/sh
prefix=/opt/freecad-debian12
export PYTHONHOME="$prefix"
export PYTHONNOUSERSITE=1
unset PYTHONPATH
export PATH="$prefix/bin:$PATH"
export LD_LIBRARY_PATH="$prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QT_PLUGIN_PATH="$prefix/plugins"
export QT_QPA_PLATFORM_PLUGIN_PATH="$prefix/plugins/platforms"
export QTWEBENGINEPROCESS_PATH="$prefix/libexec/QtWebEngineProcess"
export SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt
export XCURSOR_PATH="${XCURSOR_PATH:-$HOME/.local/share/icons:$HOME/.icons:/usr/share/icons:/usr/share/pixmaps}:$prefix/share/icons"
exec "$prefix/bin/EXECUTABLE" "$@"
"""
write("/usr/bin/freecad-debian12", launcher.replace("EXECUTABLE", "FreeCAD"), 0o755)
write("/usr/bin/freecadcmd-debian12", launcher.replace("EXECUTABLE", "FreeCADCmd"), 0o755)
write("/usr/share/applications/freecad-debian12.desktop", """[Desktop Entry]
Type=Application
Name=FreeCAD (Debian 12)
Comment=Parametric 3D CAD modeler
Exec=/usr/bin/freecad-debian12 %F
Icon=freecad-debian12
Terminal=false
Categories=Graphics;Science;Engineering;
MimeType=application/x-extension-fcstd;
StartupWMClass=FreeCAD
""")
icon = stage / "usr/share/icons/hicolor/scalable/apps/freecad-debian12.svg"
icon.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source / "src/Gui/Icons/freecad.svg", icon)
doc = stage / "usr/share/doc/freecad-debian12"
doc.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source / "LICENSE", doc / "LICENSE")
shutil.copyfile(source / "src/Doc/LICENSE.html", doc / "LICENSE.html")
for metadata in Path(os.environ["RUNTIME_ENV"]).glob("conda-meta/*.json"):
    record = json.loads(metadata.read_text())
    package_info = Path(record["link"]["source"]) / "info"
    destination = doc / "dependencies" / metadata.stem
    destination.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(metadata, destination / "conda-meta.json")
    for name in ("licenses", "recipe"):
        if (package_info / name).is_dir():
            shutil.copytree(package_info / name, destination / name, dirs_exist_ok=True)
write("/usr/share/doc/freecad-debian12/copyright", """FreeCAD: https://github.com/FreeCAD/FreeCAD
Copyright: FreeCAD contributors. License: LGPL-2.1-or-later and others.
See LICENSE, LICENSE.html and dependencies/ for bundled licenses and recipes.
Dependency versions and source locations: runtime-explicit.txt and pixi.lock.
Packaging: https://github.com/azacchino/freecad-debian (MIT).
""")
