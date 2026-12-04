"""Regression tests for the repository-only Python validation entry point."""
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PythonSuiteLocationTests(unittest.TestCase):
    def test_validate_rejects_missing_and_empty_suite(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp)
            scripts = fake / "scripts"
            scripts.mkdir()
            for script in ("validate.py", "run_python_tests.py"):
                copyfile(ROOT / "scripts" / script, scripts / script)
            for problem, expected in (
                ("missing", "test directory is missing or redirected"),
                ("empty", "test suite is empty"),
            ):
                with self.subTest(problem=problem):
                    if problem == "empty":
                        (fake / "tests").mkdir()
                    result = self._run(scripts / "validate.py")
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(expected, result.stderr)
            marker = fake / "tests" / "test_marker.py"
            marker.write_text(
                "import unittest\n"
                "class Marker(unittest.TestCase):\n"
                "    def test_local_marker(self): self.assertTrue(True)\n",
                encoding="utf-8",
            )
            result = self._run(scripts / "validate.py")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("test_local_marker", result.stderr)
            self.assertIn("Ran 1 test", result.stderr)

    @staticmethod
    def _run(script):
        return subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(script), "python"],
            cwd=ROOT, timeout=15, capture_output=True, text=True,
        )
