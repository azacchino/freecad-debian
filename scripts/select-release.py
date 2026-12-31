#!/usr/bin/env python3
"""Select a stable upstream release, failing closed on API or permission errors."""
import json
import os
import re
import urllib.error
import urllib.request


def api(path, allow_missing=False):
    request = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                 "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if allow_missing and error.code == 404:
            return None
        raise


tag = os.environ.get("REQUESTED_TAG", "").strip()
revision = os.environ.get("PACKAGING_REVISION", "1") or "1"
if not re.fullmatch(r"[1-9][0-9]*", revision):
    raise ValueError("Invalid packaging revision")
release = api(f"repos/FreeCAD/FreeCAD/releases/tags/{tag}" if tag else "repos/FreeCAD/FreeCAD/releases/latest")
tag = release["tag_name"]
if release["prerelease"] or release["draft"] or not re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", tag):
    raise ValueError(f"Not a stable numeric release: {tag}")
release_tag = f"freecad-{tag}-debian12-r{revision}"
existing = api(f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/tags/{release_tag}", allow_missing=True)
expected = f"freecad-debian12_{tag}-{revision}_amd64.deb"
complete = existing and not existing["draft"] and {expected, "SHA256SUMS"}.issubset(
    {asset["name"] for asset in existing["assets"]}
)
with open(os.environ["GITHUB_OUTPUT"], "a") as output:
    output.write(f"tag={tag}\nrevision={revision}\nrelease_tag={release_tag}\nbuild={'false' if complete else 'true'}\n")
print(f"FreeCAD {tag}, revision {revision}: {'already published' if complete else 'build required'}")

