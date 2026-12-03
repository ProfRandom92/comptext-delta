import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from comptext_delta.contracts import ContractError
from comptext_delta.event_inbox import Inbox, signature

SECRET = b"synthetic test fixture".ljust(32, b".")


def event(**changes):
    return json.dumps({
        "publisher": "runner", "key_id": "test-key", "audience": "delta",
        "id": "run-1", "kind": "experiment.completed", "issued": 1000,
        "expires": 1200, "artifact": "test-artifact", "sha256": "a"*64,
    } | changes).encode()


class InboxTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "inbox.db"

    def open(self, audience="delta"):
        db = Inbox(self.path, audience, {("runner", "test-key"): SECRET})
        self.addCleanup(db.close)
        return db

    def test_persistence_filters_and_no_replay(self):
        db = self.open()
        db.subscribe("yes", "experiment.completed")
        db.subscribe("no", "ci.completed")
        payload = event()
        tag = signature(SECRET, payload)
        self.assertEqual(db.ingest(payload, tag, now=1000), (1, True))
        db.close()
        db = self.open()
        db.subscribe("late", "experiment.completed")
        self.assertEqual(db.ingest(payload, tag, now=1001), (1, False))
        self.assertEqual(len(db.deliveries("yes")), 1)
        self.assertEqual(db.deliveries("no"), [])
        self.assertEqual(db.deliveries("late"), [])
        db.subscribe("yes", "experiment.completed", enabled=False)
        next_event = event(id="run-2")
        db.ingest(next_event, signature(SECRET, next_event), now=1002)
        self.assertEqual(len(db.deliveries("yes")), 1)
        self.assertEqual(len(db.deliveries("late")), 1)

    def test_conflict_and_reject_without_writes(self):
        db = self.open()
        payload = event()
        tag = signature(SECRET, payload)
        db.ingest(payload, tag, now=1000)
        duplicate = payload.replace(b'"expires": 1200', b'"expires": 1200, "expires": 1200')
        cases = [
            (event(artifact="other"), None, 1000),
            (event(id="run-2"), tag, 1000),
            (event(audience="other"), None, 1000),
            (event(publisher="other"), None, 1000),
            (event(kind="run-command"), None, 1000),
            (payload, tag, 1200),
            (payload, tag, 989),
            (duplicate, None, 1000),
            (b"\xff", None, 1000),
            (b" "*4097, None, 1000),
        ]
        for body, mac, now in cases:
            with self.subTest(body=body[:64], now=now), self.assertRaises(ContractError):
                db.ingest(body, mac or signature(SECRET, body), now=now)
        self.assertEqual(db.db.execute("SELECT COUNT(*) FROM events").fetchone(), (1,))
        with self.assertRaises(ContractError):
            self.open("other")

    def test_atomic_fanout_rollback(self):
        db = self.open()
        db.subscribe("yes", "experiment.completed")
        db.db.execute("""CREATE TRIGGER reject_delivery BEFORE INSERT ON deliveries
                         BEGIN SELECT RAISE(ABORT,'test fault'); END;""")
        payload = event()
        with self.assertRaises(sqlite3.IntegrityError):
            db.ingest(payload, signature(SECRET, payload), now=1000)
        self.assertEqual(db.db.execute("SELECT COUNT(*) FROM events").fetchone(), (0,))
        self.assertEqual(db.deliveries("yes"), [])

    def test_concurrent_retries(self):
        self.open().subscribe("yes", "experiment.completed")
        payload = event()
        tag = signature(SECRET, payload)
        def submit(_):
            db = Inbox(self.path, "delta", {("runner", "test-key"): SECRET})
            try:
                return db.ingest(payload, tag, now=1000)
            finally:
                db.close()
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(submit, range(16)))
        self.assertEqual(outcomes.count((1, True)), 1)
        self.assertEqual(outcomes.count((1, False)), 15)
        self.assertEqual(len(self.open().deliveries("yes")), 1)
