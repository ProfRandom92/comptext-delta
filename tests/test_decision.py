"""Strict automation entry point: two independently specified synthetic domains."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from comptext_delta.contracts import canonical, digest
from comptext_delta.handoff import prepare
from comptext_delta.intervals import EVENTS_SCHEMA


def assertion(ident, subject, start, end, recorded, state):
    return dict(kind="assert", id=ident, subject=subject, start=start, end=end,
                recorded=recorded, state=state)


# Hand-written expectations, not derived from the replay implementation.
CASES = (
    ("orbit:relay", 7, 9, "PRESENT", "normal", "repaired", [
        assertion("normal", "orbit:relay", 0, None, 1, "PRESENT"),
        assertion("offline", "orbit:relay", 3, 10, 4, "ABSENT"),
        dict(kind="retract", id="repaired", target="offline", recorded=8),
        assertion("elsewhere", "orbit:spare", 0, None, 2, "ABSENT"),
    ]),
    ("catalog:plate", 12, 6, "ABSENT", "on-loan", "on-loan", [
        assertion("in-store", "catalog:plate", 1, None, 1, "PRESENT"),
        assertion("on-loan", "catalog:plate", 12, 16, 5, "ABSENT"),
        assertion("past-loan", "catalog:plate", 4, 12, 3, "ABSENT"),
        assertion("next-loan", "catalog:plate", 16, 21, 4, "ABSENT"),
    ]),
)
STRICT = (sys.executable, "-B", "-c",
          "from comptext_delta.receive import decision_main; raise SystemExit(decision_main())")
NORMAL = (sys.executable, "-B", "-m", "comptext_delta.receive")


class DecisionTest(unittest.TestCase):
    def test_decision_entry_point_requires_origin_in_both_families(self):
        for subject, effective, cutoff, state, witness, removed, rows in CASES:
            with self.subTest(subject=subject), tempfile.TemporaryDirectory() as work:
                source = dict(schema=EVENTS_SCHEMA, events=rows)
                origin = Path(work) / "origin.json"
                origin.write_bytes(canonical(source))
                anchor = digest(sorted(rows, key=lambda row: row["id"]))
                packet = prepare(source, subject, effective, cutoff)
                abbreviated = copy.deepcopy(packet)
                # Either omission flips the diagnosed state on this date.
                abbreviated["data"]["events"] = [row for row in abbreviated["data"]["events"]
                                                    if row["id"] != removed]
                casefile = Path(work) / "packet.json"
                shortfile = Path(work) / "abbreviated.json"
                stalefile = Path(work) / "stale.json"
                casefile.write_bytes(canonical(packet))
                shortfile.write_bytes(canonical(abbreviated))
                stalefile.write_bytes(canonical(prepare(source, subject, effective, cutoff - 1)))
                trusted = ["--origin-source", str(origin), "--origin-head", anchor]

                def run(cmd, f, extra=()):
                    return subprocess.run([*cmd, str(f), "--subject", subject,
                        "--effective", str(effective), "--recorded", str(cutoff),
                        "--show-status", *extra], capture_output=True, timeout=10)

                permitted = run(STRICT, casefile, trusted)
                self.assertEqual(permitted.returncode, 0, permitted.stderr)
                verified = json.loads(permitted.stdout)
                self.assertIs(verified["origin_verified"], True)
                expected = verified["receipt"]["result"]
                self.assertEqual((expected["state"], expected["witness"]), (state, witness))
                self.assertEqual(run(NORMAL, casefile, [*trusted, "--require-origin"]).stdout,
                                 permitted.stdout)
                diagnostic = run(NORMAL, shortfile)
                self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
                tentative = json.loads(diagnostic.stdout)
                self.assertIs(tentative["origin_verified"], False)
                self.assertNotEqual(tentative["receipt"]["result"]["state"], state)

                for f, flags, reason in [
                    (casefile, [], b"origin verification is required"),
                    (casefile, trusted[:2], b"origin verification is required"),
                    (shortfile, trusted, b"differs from verified origin"),
                    (stalefile, trusted, b"newer than packet horizon"),
                    (casefile, trusted[:3] + ["0" * 64], b"hash mismatch"),
                ]:
                    with self.subTest(file=f.name, reason=reason):
                        blocked = run(STRICT, f, flags)
                        self.assertEqual(blocked.returncode, 2, blocked.stderr)
                        self.assertEqual(blocked.stdout, b"")
                        self.assertIn(b"status: rejected", blocked.stderr)
                        self.assertIn(reason, blocked.stderr)

    def test_strict_series_matches_ordered_single_receipts_and_rejects_atomically(self):
        source=Path("examples/museum.json")
        anchor="c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca"
        with tempfile.TemporaryDirectory() as work:
            packet=Path(work)/"packet.json"
            packet.write_bytes(canonical(prepare(json.loads(source.read_bytes()),
                                                 "museum:meteorite",13,7)))
            command=[*STRICT,str(packet),"--subject","museum:meteorite","--effective","13"]
            origin=["--origin-source",str(source),"--origin-head",anchor]
            def run(args):
                return subprocess.run([*command,*args],capture_output=True,timeout=10)
            series=run(["--recorded-series","7","4","7",*origin])
            self.assertEqual(series.returncode,0,series.stderr)
            expected=b"".join(run(["--recorded",day,*origin]).stdout for day in ("7","4","7"))
            self.assertEqual(series.stdout,expected)
            self.assertEqual([json.loads(r)["receipt"]["result"]["witness"]
                              for r in series.stdout.splitlines()],
                             ["standard-hours","gallery-service","standard-hours"])
            for arguments,reason in (
                (["--recorded-series","4","8",*origin],b"newer than packet horizon"),
                (["--recorded-series","4","7"],b"origin verification is required"),
                (["--recorded-series",*(["4"]*65),*origin],b"at most 64"),
                (["--recorded","7","--recorded-series","4",*origin],b"not allowed"),
            ):
                with self.subTest(reason=reason):
                    rejected=run(arguments)
                    self.assertEqual(rejected.returncode,2,rejected.stderr)
                    self.assertEqual(rejected.stdout,b"")
                    self.assertIn(reason,rejected.stderr)
            bounded=[*command]
            bounded[3] = ("import comptext_delta.receive as r; r.MAX_SERIES_BYTES=2000; "
                          "raise SystemExit(r.decision_main())")
            limited=subprocess.run([*bounded,"--recorded-series","4","7",*origin],
                                   capture_output=True,timeout=10)
            self.assertEqual(limited.returncode,2,limited.stderr)
            self.assertEqual(limited.stdout,b"")
            self.assertIn(b"output exceeds 8 MiB",limited.stderr)

    def test_strict_window_explains_transient_evidence_and_checks_scope(self):
        source = Path("examples/museum.json")
        anchor = "c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca"
        with tempfile.TemporaryDirectory() as work:
            packet = Path(work) / "packet.json"
            projection = prepare(json.loads(source.read_bytes()), "museum:meteorite", 13, 7)
            packet.write_bytes(canonical(projection))
            command = [*STRICT, str(packet), "--subject", "museum:meteorite", "--effective", "13"]
            trusted = ["--origin-source", str(source), "--origin-head", anchor]

            def run(args):
                return subprocess.run([*command, *args], capture_output=True, timeout=10)

            checked = run(["--recorded-window", "2", "7", *trusted])
            self.assertEqual(checked.returncode, 0, checked.stderr)
            wrapper = json.loads(checked.stdout)
            self.assertEqual(wrapper["schema"], "comptext.delta.scoped-window.v1")
            self.assertIs(wrapper["origin_verified"], True)
            self.assertEqual(wrapper["origin_sha256"], anchor)
            self.assertEqual(wrapper["receipt_scope"], "scoped_projection")
            report = wrapper["continuity"]
            self.assertEqual(report["before"]["witness"], "standard-hours")
            self.assertEqual(report["after"]["witness"], "standard-hours")
            self.assertEqual(report["change"], "evidence")
            self.assertFalse(report["state_changed"])
            self.assertFalse(report["witness_changed"])
            self.assertEqual([row["kind"] for row in report["window_events"]], ["assert", "retract"])
            self.assertEqual(report["window_events"][0]["id"], "gallery-service")
            self.assertEqual(report["window_events"][1]["target"], "gallery-service")

            same = run(["--recorded-window", "7", "7", *trusted])
            self.assertEqual(same.returncode, 0, same.stderr)
            self.assertEqual(json.loads(same.stdout)["continuity"]["window_events"], [])
            self.assertEqual(json.loads(same.stdout)["continuity"]["change"], "none")

            for flags, reason in (
                (["--recorded-window", "7", "2", *trusted], b"cutoffs must be ordered"),
                (["--recorded-window", "2", "8", *trusted], b"newer than packet horizon"),
                (["--recorded-window", "2", "7"], b"origin verification is required"),
                (["--recorded-window", "2", "7", *trusted[:-1], "0" * 64], b"hash mismatch"),
                (["--recorded-window", "2", "7", "--recorded", "7", *trusted], b"not allowed"),
            ):
                with self.subTest(reason=reason):
                    rejected = run(flags)
                    self.assertEqual(rejected.returncode, 2, rejected.stderr)
                    self.assertEqual(rejected.stdout, b"")
                    self.assertIn(reason, rejected.stderr)

            projection["data"]["events"] = [row for row in projection["data"]["events"]
                                            if row["kind"] != "retract"]
            packet.write_bytes(canonical(projection))
            truncated = run(["--recorded-window", "2", "7", *trusted])
            self.assertEqual(truncated.returncode, 2, truncated.stderr)
            self.assertEqual(truncated.stdout, b"")
            self.assertIn(b"differs from verified origin", truncated.stderr)
