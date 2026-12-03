import json
from pathlib import Path
import subprocess
import sys
import unittest

from comptext_delta.contracts import load
from comptext_delta.handoff import prepare
from comptext_delta.intervals import EVENTS_SCHEMA, replay
from experiments.continuity_handoff import CASES, run


class ScopedHandoffTest(unittest.TestCase):
    def test_scoped_replays_but_produces_a_different_source_commitment(self):
        fixture = load(Path("tests/fixtures/v2-inventory-oracle.json").read_bytes())
        full = dict(schema=EVENTS_SCHEMA,events=fixture["events"])
        comparisons = 0
        for effective, before, after, _ in CASES:
            out = prepare(full, "stock:bin-a", effective, after)
            self.assertEqual(out, prepare(dict(full,events=list(reversed(full["events"]))),
                                          "stock:bin-a", effective, after))
            for cutoff in range(before, after+1):
                original = replay(full,"stock:bin-a",effective,cutoff)
                projected = replay(out["data"],"stock:bin-a",effective,cutoff)
                self.assertEqual(original["result"], projected["result"])
                self.assertEqual(original["trace"][0]["data"]["source_sha256"], out["origin_sha256"])
                self.assertNotEqual(original["head"], projected["head"])
                comparisons += 1
        self.assertEqual(comparisons, 27)

    def test_cli_emit_real_scoped_json(self):
        process = subprocess.run([sys.executable,"-B","-m","comptext_delta.handoff",
                                  "examples/intervals.json","--subject","x",
                                  "--effective","5","--through","9"],
                                  capture_output=True,timeout=10)
        self.assertEqual(process.returncode,0,process.stderr)
        value = json.loads(process.stdout)
        self.assertEqual(value["schema"], "comptext.delta.scoped-handoff.v1")
        self.assertEqual([r["id"] for r in value["data"]["events"]],
                         ["corrected","original","withdraw-correction"])

    def test_measured_tradeoff_does_not_conflate_missing_with_wrong(self):
        for row in run()["rows"]:
            result = row["results"]
            for name,expected in (("whole_journal",36),("scoped_journal",36),
                                  ("scoped_transfer",36),("endpoint_pair",24),("continuity_diff",30)):
                self.assertEqual(result[name]["correct"], expected)
                self.assertEqual(result[name]["unanswered"], 36-expected)
                self.assertEqual(result[name]["wrong"], 0)
            self.assertLess(result["scoped_journal"]["median_bytes"],
                            result["continuity_diff"]["median_bytes"])
