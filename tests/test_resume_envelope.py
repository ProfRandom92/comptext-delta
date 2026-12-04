"""Exercise the actual local resume subprocess in both output modes."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "f3928ad5660a437dd741a27dab5a6dc2e8ad68f4"


def cli(*args):
    return subprocess.run([sys.executable, "-B", "scripts/resume_delta.py", *args],
                          cwd=ROOT, timeout=20, capture_output=True)


class ResumeEnvelopeTests(unittest.TestCase):
    def test_exact_legacy_brief_and_exit_retained(self):
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
        for profile in ("build", "context", "mcp"):
            for cutoff, exit_code in (("1", 3), ("2", 0)):
                with self.subTest(profile=profile, cutoff=cutoff):
                    args = (profile, "--recorded", cutoff)
                    old = cli(*args)
                    got = cli(*args, "--with-provenance")
                    self.assertEqual((old.returncode, got.returncode), (exit_code, exit_code))
                    self.assertEqual((old.stderr, got.stderr), (b"", b""))
                    parsed = json.loads(got.stdout)
                    self.assertEqual(parsed, {
                        "schema": "comptext.delta.resume-envelope.v1",
                        "represented_project_revision": SNAPSHOT,
                        "checkout_head_before_and_after": head,
                        "scope": "fixed_archive", "live_project_status": False,
                        "authorizes_action": False, "brief": json.loads(old.stdout),
                    })
                    self.assertNotEqual(parsed["represented_project_revision"], parsed["checkout_head_before_and_after"])

    def test_wrong_profile_or_cutoff_never_emits_archive(self):
        for args in (("other",), ("build", "--recorded", "3")):
            got = cli(*args, "--with-provenance")
            self.assertEqual((got.returncode, got.stdout), (2, b""))
