import json
from pathlib import Path
import subprocess
import sys
import unittest

from comptext_delta.contracts import ContractError, load
from comptext_delta.continuity import compare
from comptext_delta.intervals import EVENTS_SCHEMA, replay

# Prepared from spec and hand-labelled by a separate reviewer before testing.
SOURCE = {"schema": EVENTS_SCHEMA, "events": [
    {"kind": "assert", "id": "current", "subject": "bin-A", "start": 10, "end": None,
     "recorded": 2, "state": "PRESENT"},
    {"kind": "assert", "id": "backfill", "subject": "bin-A", "start": 0, "end": None,
     "recorded": 4, "state": "ABSENT"},
    {"kind": "retract", "id": "void-backfill", "target": "backfill", "recorded": 6},
]}
REMOVAL = {"target": "backfill", "by": "void-backfill"}


class ContinuityTests(unittest.TestCase):
    def run_diff(self, first, last, snapshot=SOURCE):
        return compare(snapshot, "bin-A", 12, first, last)

    def test_independent_expected_cases(self):
        for first, last, mode, added, removed, retractions, window in [
            (2, 3, "none", [], [], [], []),
            (3, 4, "evidence", ["backfill"], [], [], ["backfill"]),
            (4, 6, "evidence", [], ["backfill"], [REMOVAL], ["void-backfill"]),
            (3, 6, "evidence", [], [], [REMOVAL], ["backfill", "void-backfill"]),
            (6, 7, "none", [], [], [], []),
        ]:
            with self.subTest(first=first,last=last):
                doc = self.run_diff(first, last)
                for side in ("before", "after"):
                    self.assertEqual((doc[side]["state"], doc[side]["witness"]), ("PRESENT", "current"))
                self.assertEqual(doc["change"], mode)
                self.assertFalse(doc["state_changed"])
                self.assertFalse(doc["witness_changed"])
                self.assertEqual((doc["evidence_added"], doc["evidence_removed"],
                                  doc["new_retractions"]), (added, removed, retractions))
                self.assertEqual([x["id"] for x in doc["window_events"]], window)
        with self.assertRaisesRegex(ContractError, "ordered"):
            self.run_diff(6, 4)

    def test_state_change_and_existing_receipt_heads(self):
        fixture = load(Path("examples/intervals.json").read_bytes())
        out = compare(fixture, "x", 5, 8, 9)
        self.assertEqual(out["change"], "state")
        self.assertTrue(out["state_changed"])
        self.assertTrue(out["witness_changed"])
        self.assertEqual((out["before"]["state"], out["after"]["state"]), ("ABSENT", "PRESENT"))
        self.assertEqual(out["after"]["head"], "9c41a8bb8f58b7f5fd5d04a013b28cd4ce53a7ca8375bb779da6c1df6a49f20a")
        self.assertEqual(out["before"]["head"], replay(fixture, "x", 5, 8)["head"])
        self.assertEqual(out["evidence_removed"], ["corrected"])
        self.assertEqual(out["window_events"], [
            {"kind": "retract", "id": "withdraw-correction", "recorded": 9, "target": "corrected"},
        ])

    def test_witness_change_without_state_change_and_scope_filter(self):
        events = SOURCE["events"] + [
            {"kind": "assert", "id": "replacement", "subject": "bin-A", "start": 12,
             "end": 13, "recorded": 8, "state": "PRESENT"},
            {"kind": "assert", "id": "off-window", "subject": "bin-A", "start": 12,
             "end": 13, "recorded": 9, "state": "PRESENT"},
            {"kind": "assert", "id": "foreign", "subject": "bin-B", "start": 12,
             "end": None, "recorded": 8, "state": "ABSENT"},
            {"kind": "assert", "id": "not-effective", "subject": "bin-A", "start": 0,
             "end": 12, "recorded": 8, "state": "ABSENT"},
        ]
        snapshot = dict(schema=EVENTS_SCHEMA, events=list(reversed(events)))
        out = self.run_diff(7, 8, snapshot)
        self.assertEqual(out["change"], "witness")
        self.assertFalse(out["state_changed"])
        self.assertTrue(out["witness_changed"])
        self.assertEqual(out["evidence_added"], ["replacement"])
        self.assertEqual([row["id"] for row in out["window_events"]], ["replacement"])

    def test_event_window_composes_and_equal_cutoffs(self):
        whole = self.run_diff(2, 7)
        left = self.run_diff(2, 4)
        right = self.run_diff(4, 7)
        self.assertEqual(whole["window_events"], left["window_events"] + right["window_events"])
        self.assertEqual(left["after"], right["before"])
        same = self.run_diff(4, 4)
        self.assertEqual(same["before"], same["after"])
        self.assertEqual(same["change"], "none")
        self.assertEqual(same["window_events"], [])
        self.assertEqual(whole, self.run_diff(2, 7, dict(SOURCE, events=list(reversed(SOURCE["events"])))))

    def test_cli_boundary(self):
        def run(first,last,path):
            return subprocess.run([sys.executable,"-B","-m","comptext_delta.continuity",
                                   path,"--subject","x","--effective","5",
                                   "--before",str(first),"--after",str(last)],
                                  capture_output=True,timeout=10)
        ok = run(8,9,"examples/intervals.json")
        self.assertEqual(ok.returncode,0,ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["change"], "state")
        failed = run(9,8,"does-not-exist.json")
        self.assertEqual(failed.returncode,2)
        self.assertEqual(failed.stdout,b"")
        self.assertIn(b"ordered",failed.stderr)
