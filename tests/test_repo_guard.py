import unittest

from scripts.repo_guard import content_problem, path_problem


class RepoGuardTests(unittest.TestCase):
    def test_synthetic_and_blocked_file_names(self):
        self.assertIsNone(path_problem("examples/intervals.receipt.json"))
        for path in ("a/.env", "raw_data/source.txt", "a/note.receipt.json", "demo.sqlite",
                     "old/scope.log", "venv/lib/source.py", "sample.safetensors"):
            with self.subTest(path=path):
                self.assertIsNotNone(path_problem(path))

    def test_redacted_detection_categories(self):
        fake = (b"gh" + b"p_" + b"A"*39)
        self.assertEqual(content_problem("x.md", fake), "GitHub token pattern")
        self.assertEqual(content_problem("x.bin", b"\x00"), "unexpected binary file")
        self.assertIsNone(content_problem("x.txt", b"fixture only"))
