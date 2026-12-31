import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "locks", Path(__file__).resolve().parents[1] / "scripts/lock-environments.py"
)
locks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(locks)


class RuntimeClosureTests(unittest.TestCase):
    def fixture(self):
        records = [
            {"conda": f"https://example.test/linux-64/{name}-1.0-build.conda",
             "md5": "0" * 32, "depends": []}
            for name in locks.RUNTIME_ROOTS + ["transitive", "build-only"]
        ]
        records[0]["depends"] = ["transitive >=1", "__glibc >=2.28"]
        return {
            "environments": {"default": {"packages": {"linux-64": [
                {"conda": r["conda"]} for r in records
            ]}}},
            "packages": records,
        }

    def test_keeps_transitive_dependencies_and_omits_build_only_packages(self):
        build, runtime = locks.environment_locks(self.fixture())
        self.assertIn("build-only-1.0-build", build)
        self.assertNotIn("build-only-1.0-build", runtime)
        self.assertIn("transitive-1.0-build", runtime)
        self.assertTrue(runtime.startswith("@EXPLICIT\n"))

    def test_rejects_missing_transitive_dependency(self):
        lock = self.fixture()
        lock["packages"][0]["depends"].append("missing-library >=2")
        with self.assertRaisesRegex(ValueError, "missing-library"):
            locks.environment_locks(lock)

    def test_rejects_incomplete_upstream_lock(self):
        lock = self.fixture()
        lock["packages"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            locks.environment_locks(lock)


if __name__ == "__main__":
    unittest.main()
