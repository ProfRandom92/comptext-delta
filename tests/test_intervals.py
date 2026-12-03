import copy
import itertools
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from comptext_delta.contracts import ContractError, load
from comptext_delta.intervals import EVENTS_SCHEMA, replay, verify
from comptext_delta.replay import replay as replay_v1

EXAMPLE = Path("examples/intervals.json")


def assertion(ident, subject, start, end, recorded, state):
    return dict(kind="assert", id=ident, subject=subject, start=start,
                end=end, recorded=recorded, state=state)


def retract(ident, target, recorded):
    return dict(kind="retract", id=ident, target=target, recorded=recorded)


class IntervalTest(unittest.TestCase):
    def setUp(self):
        self.fixture = load(EXAMPLE.read_bytes())

    def test_exact_boundaries_and_true_retraction(self):
        queries = [
            ("x", 5, 5, "PRESENT", "original", []),
            ("x", 5, 6, "ABSENT", "corrected", []),
            ("x", 9, 8, "ABSENT", "corrected", []),
            ("x", 10, 8, "PRESENT", "original", []),
            ("x", 5, 9, "PRESENT", "original",
             [{"target": "corrected", "by": "withdraw-correction"}]),
            ("x", 11, 9, "WITHDRAWN", "status-withdrawn", []),
            ("x", 13, 9, "PRESENT", "original", []),
            ("y", 5, 8, "PRESENT", "only-y", []),
            ("y", 5, 9, "UNKNOWN", None, [{"target": "only-y", "by": "withdraw-y"}]),
        ]
        for s, e, k, state, wit, removed in queries:
            with self.subTest(s=s, e=e, k=k):
                result = replay(self.fixture, s, e, k)["result"]
                self.assertEqual((result["state"], result["witness"], result["retractions"]),
                                 (state, wit, removed))

    def test_invalid_inputs(self):
        rows = self.fixture["events"]
        for invalid in (
            rows + [retract("r", "missing", 10)],
            rows + [retract("r", "withdraw-y", 10)],
            rows + [retract("r", "original", 1)],
            rows + [retract("r", "corrected", 10)],
            rows + [assertion("r", "x", 9, 9, 1, "ABSENT")],
            rows + [assertion("r", "x", 0, 3, 1, "ABSENT")],
            rows + [assertion("r", "x", 9, None, False, "ABSENT")],
            rows + [assertion("original", "x", 9, None, 2, "ABSENT")],
        ):
            with self.assertRaises(ContractError):
                replay({"schema": EVENTS_SCHEMA, "events": invalid}, "x", 5, 8)
        with self.assertRaises(ContractError):
            replay_v1(self.fixture, "x", 5, 8)
        with self.assertRaises(ContractError):
            replay(load(Path("examples/synthetic.json").read_bytes()), "x", 5, 8)

    def test_receipt_reconstruction_and_tamper(self):
        receipt = replay(self.fixture, "x", 5, 9)
        expected = receipt["head"]
        reverse = dict(self.fixture, events=list(reversed(self.fixture["events"])))
        self.assertEqual(replay(reverse, "x", 5, 9), receipt)
        self.assertTrue(verify(receipt, expected, reverse)["source_replayed"])
        tampered = copy.deepcopy(receipt)
        tampered["result"]["retractions"] = []
        with self.assertRaises(ContractError):
            verify(tampered, expected, self.fixture)
        with self.assertRaises(ContractError):
            verify(receipt, "0"*64, self.fixture)
        different = dict(self.fixture, events=self.fixture["events"][:-1])
        with self.assertRaises(ContractError):
            verify(receipt, expected, different)

    def test_sqlite_comparison_1568_queries(self):
        # Distinct bounded horizons, overlapping assertions, all 3 assertion states.
        rows = []
        for s, i in itertools.product("xy", range(6)):
            target = f"{s}-a{i}"
            rows.append(assertion(target, s, 2*i, None if i%2 else 2*i+3,
                                  i+2, ("PRESENT", "ABSENT", "WITHDRAWN")[i%3]))
            if i%3 != 1:
                rows.append(retract(f"{s}-r{i}", target, i+6))
        from contextlib import closing
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE a(id, subject, start, end, recorded, state);
                CREATE TABLE r(id, target, recorded);
            """)
            for row in rows:
                if row["kind"] == "assert":
                    db.execute("INSERT INTO a VALUES (:id,:subject,:start,:end,:recorded,:state)", row)
                else:
                    db.execute("INSERT INTO r VALUES (:id,:target,:recorded)", row)
            source = dict(schema=EVENTS_SCHEMA, events=list(reversed(rows)))
            for s, e, k in itertools.product("xyzq", range(-1, 13), range(28)):
                expected = db.execute("""
                    SELECT a.id, a.state, r.id FROM a LEFT JOIN r
                    ON a.id=r.target AND r.recorded<=?
                    WHERE a.subject=? AND a.recorded<=? AND a.start<=?
                      AND (a.end IS NULL OR a.end>?)
                    ORDER BY a.start, a.recorded
                """, (k, s, k, e, e)).fetchall()
                active = [(ident, state) for ident, state, by in expected if by is None]
                removed = [dict(target=ident, by=by) for ident, _, by in expected if by is not None]
                witness, state = active[-1] if active else (None, "UNKNOWN")
                actual = replay(source, s, e, k)["result"]
                self.assertEqual((actual["witness"], actual["state"]), (witness, state), (s,e,k))
                self.assertEqual(actual["evidence_ids"], [ident for ident, _ in active])
                self.assertEqual(actual["retractions"], removed)

    def test_cli_source_and_existing_v1_head(self):
        def run(module, *args):
            return subprocess.run([sys.executable, "-B", "-m", module, *args],
                                  capture_output=True, check=True)
        with tempfile.TemporaryDirectory() as work:
            out = str(Path(work)/"v2.json")
            trial = run("comptext_delta.intervals", "replay", str(EXAMPLE),
                        "--subject", "x", "--effective", "5", "--recorded", "9", "--receipt", out)
            record = json.loads(trial.stdout)
            self.assertEqual(record["result"]["witness"], "original")
            verified = run("comptext_delta.intervals", "verify", out, "--head",
                           record["head"], "--input", str(EXAMPLE))
            self.assertTrue(json.loads(verified.stdout)["valid"])
        old = run("comptext_delta", "replay", "examples/synthetic.json", "--subject", "x",
                  "--effective", "5", "--recorded", "9")
        self.assertEqual(old.stdout, Path("examples/synthetic.receipt.json").read_bytes())
