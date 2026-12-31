import base64
import datetime
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def response(data):
    return io.BytesIO(json.dumps(data).encode())


class ReleaseSelectionTests(unittest.TestCase):
    def execute(self, release, existing):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            env = {"GH_TOKEN": "test", "GITHUB_REPOSITORY": "example/packages",
                   "GITHUB_OUTPUT": str(output), "REQUESTED_TAG": "", "PACKAGING_REVISION": "1"}
            with patch.dict(os.environ, env), patch("urllib.request.urlopen", side_effect=[
                response(release), response(existing)
            ]):
                runpy.run_path(str(SCRIPTS / "select-release.py"), run_name="__main__")
            return output.read_text()

    def stable(self):
        return {"tag_name": "26.3", "prerelease": False, "draft": False}

    def test_skips_only_complete_public_release(self):
        existing = {"draft": False, "assets": [
            {"name": "freecad-debian12_26.3-1_amd64.deb"}, {"name": "SHA256SUMS"}
        ]}
        self.assertIn("build=false", self.execute(self.stable(), existing))
        existing["draft"] = True
        self.assertIn("build=true", self.execute(self.stable(), existing))

    def test_retries_incomplete_upload(self):
        self.assertIn("build=true", self.execute(self.stable(), {"draft": False, "assets": []}))

    def test_rejects_prerelease(self):
        release = self.stable()
        release.update(tag_name="27.1rc1", prerelease=True)
        with self.assertRaisesRegex(ValueError, "Not a stable"):
            self.execute(release, None)

    def test_permission_error_does_not_masquerade_as_missing_release(self):
        error = urllib.error.HTTPError("https://api.github.com", 403, "Forbidden", {}, None)
        with patch.dict(os.environ, {"GH_TOKEN": "test", "REQUESTED_TAG": ""}), \
                patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(urllib.error.HTTPError):
                runpy.run_path(str(SCRIPTS / "select-release.py"), run_name="__main__")


class MonthlyActivityTests(unittest.TestCase):
    def test_no_duplicate_commit_within_month(self):
        month = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m")
        existing = {"content": base64.b64encode(json.dumps({"month": month}).encode()).decode()}
        with patch.dict(os.environ, {"GH_TOKEN": "test", "GITHUB_REPOSITORY": "example/packages"}), \
                patch("urllib.request.urlopen", return_value=response(existing)) as api:
            with self.assertRaises(SystemExit) as exit:
                runpy.run_path(str(SCRIPTS / "keep-active.py"), run_name="__main__")
            self.assertEqual(exit.exception.code, 0)
            self.assertEqual(api.call_count, 1)

    def test_updates_existing_file_with_sha_and_current_tag(self):
        existing = {"sha": "existing-sha", "content": base64.b64encode(b'{"month":"2000-01"}').decode()}
        with patch.dict(os.environ, {"GH_TOKEN": "test", "GITHUB_REPOSITORY": "example/packages", "FREECAD_TAG": "26.3"}), \
                patch("urllib.request.urlopen", side_effect=[response(existing), response({})]) as api:
            runpy.run_path(str(SCRIPTS / "keep-active.py"), run_name="__main__")
        request = api.call_args.args[0]
        self.assertEqual(request.method, "PUT")
        update = json.loads(request.data)
        self.assertEqual(update["sha"], "existing-sha")
        self.assertEqual(json.loads(base64.b64decode(update["content"]))["latest_stable_tag"], "26.3")
