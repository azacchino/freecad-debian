#!/usr/bin/env python3
"""Use upstream's exact Linux dependency lock, never re-solve old releases."""
import argparse
import re
from pathlib import Path

import yaml

RUNTIME_ROOTS = """
av blinker calculix defusedxml docutils fmt freetype gmsh graphviz harfbuzz hdf5
ifcopenshell lark lxml matplotlib nine numpy occt opencamlib openssl pandas ply
pycollada pyside6 python pyyaml requests scipy six smesh sympy typing-extensions
vtk xerces-c xlutils yaml-cpp zlib zstd libspnav qt6-main qt6-wayland cpptrace
libboost libboost-python pcl
""".split()


def dependency_name(spec):
    return re.split(r"[\s<>=!~\[]", spec)[0].split("::")[-1]


def environment_locks(lock):
    selected = {
        p["conda"] for p in lock["environments"]["default"]["packages"]["linux-64"]
        if "conda" in p
    }
    records = {}
    for record in lock["packages"]:
        url = record.get("conda")
        if url in selected:
            # Conda filenames always end with -version-build, even for hyphenated names.
            name = url.rsplit("/", 1)[-1].rsplit("-", 2)[0]
            records[name] = record
    if len(records) != len(selected):
        raise ValueError("Incomplete or duplicate upstream Linux lock")
    runtime = set()

    def visit(name):
        if name.startswith("__") or name in runtime:
            return
        if name not in records:
            raise ValueError(f"Missing locked runtime dependency: {name}")
        runtime.add(name)
        for dep in records[name].get("depends", []):
            visit(dependency_name(dep))

    for root in RUNTIME_ROOTS:
        visit(root)

    def explicit(names):
        return "@EXPLICIT\n" + "".join(
            records[name]["conda"] + "#" + records[name]["md5"] + "\n"
            for name in sorted(names)
        )

    return explicit(records), explicit(runtime)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("lock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build, runtime = environment_locks(yaml.safe_load(args.lock.read_text()))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "build-explicit.txt").write_text(build)
    (args.output / "runtime-explicit.txt").write_text(runtime)


if __name__ == "__main__":
    main()
