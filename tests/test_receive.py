import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from comptext_delta.contracts import ContractError, load, canonical
from comptext_delta.handoff import prepare
from comptext_delta.intervals import replay
from comptext_delta.receive import receive
from unittest.mock import patch

SOURCE = Path("examples/museum.json")
ANSWERS = Path("tests/fixtures/v2-museum-answers.json")
SUBJECT = "museum:meteorite"


class ReceiverTest(unittest.TestCase):
    def setUp(self):
        self.source = load(SOURCE.read_bytes())
        self.packet = prepare(self.source, SUBJECT, 13, 7)

    def test_independent_museum_cases(self):
        for case in load(ANSWERS.read_bytes()):
            with self.subTest(case=case):
                args = [case[k] for k in ("subject","effective","recorded")]
                self.assertEqual(replay(self.source, *args)["result"], case)
                packet = prepare(self.source, *args)
                self.assertEqual(receive(packet, *args)["receipt"]["result"], case)

    def test_strict_scope_stops_before_replay(self):
        with patch("comptext_delta.receive.replay", side_effect=AssertionError("ran replay")):
            for packet, args, reason in [
                (self.packet, ("museum:ceramics",13,7), "subject"),
                (self.packet, (SUBJECT,16,7), "effective"),
                (self.packet, (SUBJECT,13,8), "newer"),
                (prepare(self.source,SUBJECT,13,3), (SUBJECT,13,7), "newer"),
            ]:
                with self.subTest(reason=reason), self.assertRaisesRegex(ContractError, reason):
                    receive(packet, *args)

    def test_integrity_is_not_equivalent_to_scope(self):
        packet = copy.deepcopy(self.packet)
        # Internally valid, but an omitted comparison-changing row.
        packet["data"]["events"] = [r for r in packet["data"]["events"]
                                    if r["id"] not in ("gallery-service","cancel-service")]
        out = receive(packet, SUBJECT,13,4)
        self.assertFalse(out["origin_verified"])
        self.assertEqual(out["receipt"]["result"]["state"],"PRESENT")
        self.assertEqual(out["receipt_scope"],"scoped_projection")
        head = replay(self.source,SUBJECT,13,7)["trace"][0]["data"]["source_sha256"]
        with self.assertRaisesRegex(ContractError, "differs"):
            receive(packet,SUBJECT,13,4,origin=self.source,expected_origin=head)
        verified = receive(self.packet,SUBJECT,13,4,origin=self.source,expected_origin=head)
        self.assertTrue(verified["origin_verified"])
        self.assertEqual(verified["receipt"]["result"]["state"],"ABSENT")
        with self.assertRaisesRegex(ContractError, "hash mismatch"):
            receive(self.packet,SUBJECT,13,4,origin=self.source,expected_origin="a"*64)

    def test_rejects_rows_outside_declared_scope(self):
        packet = copy.deepcopy(self.packet)
        packet["data"]["events"].append(self.source["events"][-1])
        with self.assertRaisesRegex(ContractError, "outside"):
            receive(packet,SUBJECT,13,7)

    def test_real_cli_rejects_early_without_reading_origin(self):
        with tempfile.TemporaryDirectory() as work:
            packet = Path(work)/"packet.json"
            packet.write_bytes(canonical(self.packet))
            args = [sys.executable,"-B","-m","comptext_delta.receive",str(packet),
                    "--subject",SUBJECT,"--effective","13"]
            accepted = subprocess.run(args + ["--recorded","7"],capture_output=True,timeout=10)
            self.assertEqual(accepted.returncode,0,accepted.stderr)
            self.assertFalse(json.loads(accepted.stdout)["origin_verified"])
            rejected = subprocess.run(args + ["--recorded","8","--origin-source",
                                      str(Path(work)/"missing.json"),"--origin-head","a"*64],
                                      capture_output=True,timeout=10)
            self.assertEqual(rejected.returncode,2)
            self.assertEqual(rejected.stdout,b"")
            self.assertIn(b"newer",rejected.stderr)

    def test_require_origin_fails_closed_for_automation(self):
        with tempfile.TemporaryDirectory() as work:
            packet = Path(work)/"packet.json"
            packet.write_bytes(canonical(self.packet))
            head = replay(self.source,SUBJECT,13,7)["trace"][0]["data"]["source_sha256"]
            args = [sys.executable,"-B","-m","comptext_delta.receive",str(packet),
                    "--subject",SUBJECT,"--effective","13","--recorded","7","--require-origin"]
            no_origin = subprocess.run(args,capture_output=True,timeout=10)
            self.assertEqual(no_origin.returncode,2)
            self.assertEqual(no_origin.stdout,b"")
            self.assertIn(b"origin verification is required",no_origin.stderr)
            missing = subprocess.run(args + ["--origin-source",str(Path(work)/"missing.json"),
                                              "--origin-head",head],capture_output=True,timeout=10)
            self.assertEqual(missing.returncode,2)
            self.assertEqual(missing.stdout,b"")
            verified = subprocess.run(args + ["--origin-source",str(SOURCE),
                                               "--origin-head",head],capture_output=True,timeout=10)
            self.assertEqual(verified.returncode,0,verified.stderr)
            self.assertTrue(json.loads(verified.stdout)["origin_verified"])

    def test_opt_in_status_keeps_success_stdout_and_failure_contract(self):
        with tempfile.TemporaryDirectory() as work:
            packet = Path(work) / "packet.json"
            packet.write_bytes(canonical(self.packet))
            head = replay(self.source, SUBJECT, 13, 7)["trace"][0]["data"]["source_sha256"]
            args = [sys.executable, "-B", "-m", "comptext_delta.receive", str(packet),
                    "--subject", SUBJECT, "--effective", "13", "--recorded", "7"]
            origin = ["--origin-source", str(SOURCE), "--origin-head", head]
            for flags, status in (([], b"projection_only"), (origin, b"origin_verified")):
                plain = subprocess.run(args + flags, capture_output=True, timeout=10)
                shown = subprocess.run(args + flags + ["--show-status"], capture_output=True, timeout=10)
                self.assertEqual(plain.returncode, 0)
                self.assertEqual(plain.stderr, b"")
                self.assertEqual(shown.returncode, 0, shown.stderr)
                self.assertEqual(shown.stdout, plain.stdout)
                self.assertIn(b"status: " + status, shown.stderr)
            denied = subprocess.run(args + ["--require-origin", "--show-status"],
                                    capture_output=True, timeout=10)
            self.assertEqual(denied.returncode, 2)
            self.assertEqual(denied.stdout, b"")
            self.assertIn(b"status: rejected", denied.stderr)
            self.assertIn(b"origin verification is required", denied.stderr)
