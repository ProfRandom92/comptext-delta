"""MCP v2 opt-in and immutable fixture behavior, over real stdio subprocesses."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from comptext_delta.mcp_stdio import PROTOCOL

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT / "examples" / "synthetic.json"
V2 = ROOT / "examples" / "intervals.json"
GOLD = ROOT / "examples" / "intervals.receipt.json"


def request(method, msg_id=None, **params):
    payload = {"jsonrpc": "2.0", "method": method}
    if msg_id is not None:
        payload["id"] = msg_id
    if params:
        payload["params"] = params
    return json.dumps(payload).encode("ascii") + b"\n"


def call(msg_id, day, *, tool="replay_intervals", **extra):
    return request("tools/call", msg_id, name=tool, arguments={
        "subject": "x", "effective": 5, "recorded": day, **extra})


def run_server(frames, fixture=V2, version="v2"):
    hello = request("initialize", 1, protocolVersion=PROTOCOL, capabilities={},
                    clientInfo={"name": "interval-test", "version": "1"})
    hello += request("notifications/initialized")
    command = [sys.executable, "-B", "-m", "comptext_delta.mcp_stdio",
               "--fixture", str(fixture)]
    if version is not None:
        command += ["--event-version", version]
    return subprocess.run(command, input=hello + frames, cwd=ROOT, capture_output=True, timeout=15)


class TestIntervalsMcp(unittest.TestCase):
    def assert_replies(self, process):
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stderr, b"")
        return [json.loads(line) for line in process.stdout.splitlines()][1:]

    def test_receipt_byte_identical_and_retraction_boundary(self):
        before = V2.read_bytes()
        p = run_server(request("tools/list", 2) + call(3, 8) + call(4, 9))
        tools, old, new = self.assert_replies(p)
        definitions = tools["result"]["tools"]
        self.assertEqual([tool["name"] for tool in definitions], ["replay_intervals"])
        self.assertFalse(definitions[0]["inputSchema"]["additionalProperties"])
        old = old["result"]["structuredContent"]["result"]
        self.assertEqual((old["state"], old["witness"], old["retractions"]), ("ABSENT", "corrected", []))
        gold = GOLD.read_bytes().rstrip(b"\r\n")
        self.assertEqual(new["result"]["content"][0]["text"].encode("ascii"), gold)
        self.assertEqual(new["result"]["structuredContent"], json.loads(gold))
        latest = new["result"]["structuredContent"]["result"]
        self.assertEqual((latest["state"], latest["witness"]), ("PRESENT", "original"))
        self.assertEqual(latest["retractions"], [{"by": "withdraw-correction", "target": "corrected"}])
        self.assertEqual(V2.read_bytes(), before)

    def test_mismatched_fixtures_fail_before_protocol_output(self):
        for version, fixture in ((None, V2), ("v1", V2), ("v2", V1)):
            with self.subTest(version=version, fixture=fixture.name):
                p = run_server(b"", fixture=fixture, version=version)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, b"")
                self.assertIn(b"unable to open or validate fixture", p.stderr)

    def test_tool_surface_isolation_and_no_paths(self):
        p = run_server(call(2, 9, tool="replay") + call(3, 9, path="foreign.json") + call(4, True))
        wrong_tool, path, bad_time = self.assert_replies(p)
        self.assertEqual(wrong_tool["error"]["code"], -32602)
        self.assertTrue(path["result"]["isError"])
        self.assertTrue(bad_time["result"]["isError"])
        p = run_server(request("tools/list", 2) + call(3, 9), fixture=V1, version=None)
        tools, v2 = self.assert_replies(p)
        self.assertEqual([tool["name"] for tool in tools["result"]["tools"]], ["replay"])
        self.assertEqual(v2["error"]["code"], -32602)
