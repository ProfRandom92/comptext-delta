"""Subprocess tests for the read-only, stdio MCP transport."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from comptext_delta.mcp_stdio import MAX_LINE, PROTOCOL

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "synthetic.json"
QUERY = {"subject": "x", "effective": 5, "recorded": 9}


def request(method, msg_id=None, **params):
    r = {"jsonrpc": "2.0", "method": method}
    if msg_id is not None:
        r["id"] = msg_id
    if params:
        r["params"] = params
    return json.dumps(r).encode("ascii") + b"\n"


def handshake():
    return request("initialize", 1, protocolVersion=PROTOCOL, capabilities={},
                   clientInfo={"name": "subprocess-test", "version": "1"}) + request("notifications/initialized")


def run_server(frames, fixture=FIXTURE):
    return subprocess.run(
        [sys.executable, "-B", "-m", "comptext_delta.mcp_stdio", "--fixture", str(fixture)],
        input=frames, capture_output=True, timeout=10, cwd=ROOT,
    )


class TestMcpStdio(unittest.TestCase):
    def test_roundtrip_matches_cli_and_fixture_is_unchanged(self):
        before = FIXTURE.read_bytes()
        p = run_server(handshake() + request("tools/list", 2) +
                       request("tools/call", "replay", name="replay", arguments=QUERY))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, b"")
        init, tools, call = map(json.loads, p.stdout.splitlines())
        self.assertEqual(init["result"]["protocolVersion"], PROTOCOL)
        self.assertEqual(tools["result"]["tools"][0]["name"], "replay")
        self.assertFalse(tools["result"]["tools"][0]["inputSchema"]["additionalProperties"])
        cli = subprocess.run(
            [sys.executable, "-B", "-m", "comptext_delta", "replay", str(FIXTURE),
             "--subject", "x", "--effective", "5", "--recorded", "9"],
            check=True, capture_output=True, timeout=10, cwd=ROOT,
        ).stdout.rstrip(b"\n")
        self.assertEqual(call["id"], "replay")
        self.assertEqual(call["result"]["content"][0]["text"].encode("ascii"), cli)
        self.assertEqual(call["result"]["structuredContent"], json.loads(cli))
        self.assertEqual(FIXTURE.read_bytes(), before)

    def test_rejects_file_paths_and_invalid_time_without_losing_session(self):
        p = run_server(
            request("tools/list", 0) + handshake() +
            request("tools/call", 2, name="replay", arguments={**QUERY, "path": "outside.json"}) +
            request("tools/call", 3, name="replay", arguments={**QUERY, "effective": True}) +
            request("tools/call", 4, name="not_replay", arguments=QUERY) +
            request("ping", 5))
        self.assertEqual(p.returncode, 0, p.stderr)
        *_, denied_path, denied_time, denied_tool, ping = replies = list(map(json.loads, p.stdout.splitlines()))
        self.assertEqual(replies[0]["error"]["code"], -32002)
        self.assertTrue(denied_path["result"]["isError"])
        self.assertTrue(denied_time["result"]["isError"])
        self.assertEqual(denied_tool["error"]["code"], -32602)
        self.assertEqual(ping["result"], {})

    def test_rejects_duplicate_fields(self):
        p = run_server(b'{"jsonrpc":"2.0","id":9,"id":2,"method":"ping"}\n')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["error"]["code"], -32700)

    def test_rejects_oversized_and_unterminated_input(self):
        for frame in (b" " * MAX_LINE + b"\n", b'{"jsonrpc":"2.0"'):
            with self.subTest(length=len(frame)):
                p = run_server(frame)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(json.loads(p.stdout)["error"]["code"], -32700)

    def test_rejects_invalid_fixture_before_protocol_output(self):
        for fixture in (ROOT / "README.md", FIXTURE.with_name("missing.json"), ROOT):
            with self.subTest(fixture=fixture.name):
                p = run_server(handshake(), fixture=fixture)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, b"")
                self.assertIn(b"unable to open or validate fixture", p.stderr)


if __name__ == "__main__":
    unittest.main()
