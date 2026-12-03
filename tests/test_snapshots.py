import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from comptext_delta.contracts import canonical
from comptext_delta.intervals import EVENTS_SCHEMA

MUSEUM = Path("examples/museum.json")
MUSEUM_PIN = "c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca"
SUBJECT = "trail:ridge"
A = dict(kind="assert", id="A", subject=SUBJECT, start=0, end=None, recorded=1, state="PRESENT")
B = dict(A, id="B", start=2, end=8, recorded=3, state="ABSENT")
C = dict(A, id="C", start=4, end=7, recorded=8, state="WITHDRAWN")
D = dict(A, id="D", start=3, end=6, recorded=5)
X = dict(A, id="X", subject="trail:valley", recorded=2, state="ABSENT")
R = dict(kind="retract", id="R", target="C", recorded=9)


def cli(old, new, *flags, subject="museum:meteorite", effective="13"):
    return subprocess.run([sys.executable, "-B", "-m", "comptext_delta.snapshots",
                           old, new, "--subject", subject, "--effective", effective,
                           *flags], capture_output=True, timeout=15)


class SnapshotTests(unittest.TestCase):
    def test_seven_hand_labelled_trail_cases(self):
        from comptext_delta.snapshots import compare_snapshots
        # The SHA-256 reference uses standard library serialization of the complete
        # synthetic input, independent of produced projections and receipts.
        from hashlib import sha256

        def pin(rows):
            return sha256(json.dumps(sorted(rows, key=lambda row: row["id"]),
                                     sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()

        before = [A, B]
        correction = [A, B, C]
        cases = [
            (before, correction, 8, True, [], [], [], ["C"], ("WITHDRAWN", "C")),
            (correction, correction, 8, False, [], [], [], ["C"], ("WITHDRAWN", "C")),
            (before, [A, B, X], 8, True, [], [], [], [], ("ABSENT", "B")),
            (before, [A, B, C, R], 9, True, [], [], [], ["C", "R"], ("ABSENT", "B")),
            (before, [dict(A, state="ABSENT"), D, C], 8, True, ["D"], ["B"], ["A"], ["C"], ("WITHDRAWN", "C")),
            (before, before, 8, False, [], [], [], [], ("ABSENT", "B")),
            (before, [B, A], 8, False, [], [], [], [], ("ABSENT", "B")),
        ]
        for index, (old, new, after, changed, added, removed, modified, events, final) in enumerate(cases):
            with self.subTest(case=index):
                answer = compare_snapshots(dict(schema=EVENTS_SCHEMA, events=old),
                                           dict(schema=EVENTS_SCHEMA, events=new),
                                           SUBJECT, 5, 6, after,
                                           old_sha256=pin(old), new_sha256=pin(new))
                self.assertEqual(answer["schema"], "comptext.delta.snapshot-comparison.v1")
                self.assertIs(answer["sources_changed"], changed)
                self.assertEqual(answer["prior_history"], dict(added=added, removed=removed, modified=modified))
                self.assertEqual([row["id"] for row in answer["window_events"]], events)
                self.assertEqual(answer["before"], dict(recorded=6, state="ABSENT", witness="B"))
                self.assertEqual((answer["after"]["state"], answer["after"]["witness"]), final)

    def test_real_cli_and_fail_closed(self):
        pins = ("--old-sha256", MUSEUM_PIN, "--new-sha256", MUSEUM_PIN)
        result = cli(MUSEUM, MUSEUM, "--before", "2", "--after", "7", *pins)
        self.assertEqual(result.returncode, 0, result.stderr)
        answer = json.loads(result.stdout)
        self.assertEqual(result.stdout, canonical(answer)+b"\n")
        self.assertEqual(answer["window_events"][-1]["target"], "gallery-service")
        self.assertEqual(answer["old_source_sha256"], MUSEUM_PIN)
        self.assertEqual(answer["new_source_sha256"], MUSEUM_PIN)
        with tempfile.TemporaryDirectory() as temp:
            short = Path(temp)/"short.json"
            data = json.loads(MUSEUM.read_bytes())
            data["events"] = [x for x in data["events"] if x["kind"] != "retract"]
            short.write_bytes(canonical(data))
            for old, new, before, after, anchors, reason in [
                (MUSEUM, short, "2", "7", pins, b"new source SHA-256 mismatch"),
                (short, MUSEUM, "2", "7", pins, b"old source SHA-256 mismatch"),
                (MUSEUM, MUSEUM, "2", "7", pins[:2], b"--new-sha256"),
                ("missing.json", "missing.json", "2", "7", (*pins[:3], "bad"), b"must be SHA-256"),
                ("missing.json", "missing.json", "7", "2", pins, b"cutoffs must be ordered"),
                ("missing.json", "missing.json", "2", "2147483648", pins, b"invalid time"),
            ]:
                with self.subTest(reason=reason):
                    denied = cli(old, new, "--before", before, "--after", after, *anchors)
                    self.assertEqual(denied.returncode, 2, denied.stderr)
                    self.assertEqual(denied.stdout, b"")
                    self.assertIn(reason, denied.stderr)
