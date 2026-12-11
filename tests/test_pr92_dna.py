# PR92::INFINITY::DELTA
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from branding.pr92_dna import verify, manifest

class TestPR92(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "asset.txt").write_bytes(b"PR92")
        self.raw = manifest(self.root, ["asset.txt"])
        self.pin = hashlib.sha256(self.raw).hexdigest()

    def test_valid(self):
        self.assertTrue(verify(self.root, self.raw, self.pin))

    def test_changed_asset(self):
        (self.root / "asset.txt").write_bytes(b"changed")
        self.assertFalse(verify(self.root, self.raw, self.pin))

    def test_wrong_anchor(self):
        self.assertFalse(verify(self.root, self.raw, "0"*64))

    def test_missing_asset(self):
        (self.root / "asset.txt").unlink()
        self.assertFalse(verify(self.root, self.raw, self.pin))

    def test_traversal(self):
        with self.assertRaises(ValueError):
            manifest(self.root, ["../asset.txt"])

    def test_duplicate_paths(self):
        with self.assertRaises(ValueError):
            manifest(self.root, ["asset.txt", "asset.txt"])

    def test_duplicate_json(self):
        raw = b'{"schema":"PR92-DNA/1.0","schema":"PR92-DNA/1.0","files":{}}'
        self.assertFalse(verify(self.root, raw, hashlib.sha256(raw).hexdigest()))

    def test_empty_manifest(self):
        with self.assertRaises(ValueError):
            manifest(self.root, [])

    def test_tampered_manifest(self):
        self.assertFalse(verify(self.root, self.raw+b" ", self.pin))
