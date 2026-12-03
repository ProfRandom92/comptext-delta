from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import ContractError, digest

SOURCE = Path("examples/context-museum-source.json")
CONTRACT = Path("examples/context-museum-contract.json")
SOURCE_PIN = "3d1a8b871257af195aa310c64797338ae80b770373f99bcfebdac4a005516711"
CONTRACT_PIN = "77db6cfa0816d8e4f10583c5a7592365696711bed8788c8dce4b9c97b06e1e58"


class ContextCompilerTests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads(SOURCE.read_bytes())
        self.contract = json.loads(CONTRACT.read_bytes())

    def run_compile(self, date=4, budget=16384):
        return subprocess.run([sys.executable, "-B", "-m", "comptext_delta.context_compile",
                               SOURCE, CONTRACT, "--source-sha256", SOURCE_PIN, "--contract-sha256",
                               CONTRACT_PIN, "--effective", "10", "--recorded", str(date),
                               "--max-bytes", str(budget)], capture_output=True, timeout=15)

    def test_graph_order_and_time_gate(self):
        for date, code, blockers in [(0, 3, 3), (4, 0, 0), (5, 3, 1), (7, 0, 0)]:
            with self.subTest(date=date):
                proc = self.run_compile(date)
                self.assertEqual(proc.returncode, code, proc.stderr)
                result = json.loads(proc.stdout)
                self.assertIs(result["authorizes_action"], False)
                self.assertEqual(len(result["blockers"]), blockers)
                if code:
                    self.assertEqual(result["context"], [])
                    if date == 5:
                        self.assertEqual(result["blockers"], [
                            dict(obligation="route", state="ABSENT", witness="lift-inspection")])
                else:
                    self.assertEqual([(n["obligation"], n["witness"]) for n in result["context"]],
                                     [("map", "local-map"), ("route", "route-lift"), ("opening", "opening-note")])
                    self.assertNotIn(b"leaflet", proc.stdout)
                    self.assertIn(b"not step-free", proc.stdout)
        ok = self.run_compile()
        self.assertEqual(self.run_compile(budget=len(ok.stdout)).stdout, ok.stdout)
        tight = self.run_compile(budget=len(ok.stdout)-1)
        self.assertEqual(tight.returncode, 2)
        self.assertEqual(tight.stdout, b"")
        self.assertIn(b"exceeds output budget", tight.stderr)

    def test_pins_strict_graph_and_note_coverage(self):
        def run(source, contract, sp=SOURCE_PIN, cp=CONTRACT_PIN):
            return compile_brief(source, contract, 10, 4, source_sha256=sp, contract_sha256=cp)
        changed = deepcopy(self.source)
        changed["notes"]["route-lift"] = "Discarded negation."
        with self.assertRaisesRegex(ContractError, "source SHA-256 mismatch"):
            run(changed, self.contract)
        modified = deepcopy(self.contract)
        modified["required"] = ["route"]
        with self.assertRaisesRegex(ContractError, "contract SHA-256 mismatch"):
            run(self.source, modified)
        with self.assertRaisesRegex(ContractError, "unreachable"):
            run(self.source, modified, cp=digest(modified))
        modified["obligations"]["map"]["requires"] = ["route"]
        with self.assertRaisesRegex(ContractError, "cyclic"):
            run(self.source, modified, cp=digest(modified))
        modified["obligations"]["map"]["requires"] = ["missing"]
        with self.assertRaisesRegex(ContractError, "unknown obligation"):
            run(self.source, modified, cp=digest(modified))
        del changed["notes"]["route-lift"]
        with self.assertRaisesRegex(ContractError, "cover each assertion"):
            run(changed, self.contract, sp=digest(changed))
