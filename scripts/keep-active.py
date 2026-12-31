#!/usr/bin/env python3
"""Record the monthly upstream check so GitHub's 60-day inactivity rule does not stop the schedule."""
import base64
import datetime
import json
import os
import urllib.error
import urllib.request


def api(path, data=None, missing=False):
    request = urllib.request.Request(
        f"https://api.github.com/{path}",
        data=json.dumps(data).encode() if data is not None else None,
        method="PUT" if data is not None else "GET",
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                 "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if missing and error.code == 404:
            return None
        raise


month = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m")
path = f"repos/{os.environ['GITHUB_REPOSITORY']}/contents/upstream-check.json"
existing = api(path, missing=True)
if existing:
    previous = json.loads(base64.b64decode(existing["content"]))
    if previous.get("month") == month:
        print("This month's upstream check is already recorded.")
        raise SystemExit(0)
record = {"month": month, "latest_stable_tag": os.environ["FREECAD_TAG"],
          "upstream": "https://github.com/FreeCAD/FreeCAD"}
update = {"message": f"Record upstream check for {month}",
          "content": base64.b64encode((json.dumps(record, indent=2) + "\n").encode()).decode()}
if existing:
    update["sha"] = existing["sha"]
api(path, update)
print(f"Recorded upstream check for {month}.")
