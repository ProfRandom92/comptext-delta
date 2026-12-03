"""Read-only, version-pinned, single-fixture MCP server over standard input/output.

Run with: python -B -m comptext_delta.mcp_stdio --fixture examples/synthetic.json
For v2: python -B -m comptext_delta.mcp_stdio --event-version v2 --fixture examples/intervals.json
"""
import argparse
import stat
import sys
from pathlib import Path

from .contracts import MAX_BYTES, canonical, decode_envelope, fields, load
from .replay import replay
from . import intervals

PROTOCOL = "2025-06-18"
MAX_LINE = 16_384
TOOL = {
    "name": "replay",
    "description": "Reconstruct a bitemporal state and return its trace receipt from the preloaded fixture.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "subject": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$"},
            "effective": {"type": "integer", "minimum": -2_147_483_647, "maximum": 2_147_483_647},
            "recorded": {"type": "integer", "minimum": -2_147_483_647, "maximum": 2_147_483_647},
        },
        "required": ["subject", "effective", "recorded"],
        "additionalProperties": False,
    },
    "outputSchema": {
        "type": "object",
        "required": ["schema", "trace", "result", "head"],
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


TOOL_V2 = {
    **TOOL,
    "name": "replay_intervals",
    "description": "Reconstruct interval assertions and retractions from the preloaded v2 fixture.",
    "outputSchema": {
        **TOOL["outputSchema"],
        "properties": {"schema": {"const": intervals.RECEIPT_SCHEMA}},
    },
}
MODES = {
    "v1": (TOOL, decode_envelope, replay),
    "v2": (TOOL_V2, intervals.decode, intervals.replay),
}


def result(msg_id, value):
    return {"jsonrpc": "2.0", "id": msg_id, "result": value}


def error(msg_id, code, message):
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


class Session:
    def __init__(self, envelope, event_version='v1'):
        self.tool, _, self.replay = MODES[event_version]
        self.envelope = envelope
        self.state = "new"

    def handle(self, request):
        if type(request) is not dict:
            return error(None, -32600, "Invalid Request")
        msg_id = request.get("id")
        has_id = "id" in request
        method = request.get("method")
        if (request.get("jsonrpc") != "2.0" or type(method) is not str
                or (has_id and type(msg_id) not in (int, str))):
            return error(None, -32600, "Invalid Request")
        if not has_id:
            if method == "notifications/initialized" and self.state == "negotiated":
                self.state = "ready"
            return None
        params = request.get("params", {})
        if type(params) is not dict:
            return error(msg_id, -32602, "Invalid params")
        if method == "initialize":
            if self.state != "new":
                return error(msg_id, -32600, "Already initialized")
            if (type(params.get("protocolVersion")) is not str
                    or type(params.get("clientInfo")) is not dict
                    or type(params.get("capabilities")) is not dict):
                return error(msg_id, -32602, "Invalid initialize params")
            self.state = "negotiated"
            return result(msg_id, {
                "protocolVersion": PROTOCOL,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "comptext-delta", "version": "0.1.0"},
            })
        if method == "ping":
            return result(msg_id, {})
        if self.state != "ready":
            return error(msg_id, -32002, "Server not initialized")
        if method == "tools/list":
            if set(params) - {"_meta"}:
                return error(msg_id, -32602, "Invalid list params")
            return result(msg_id, {"tools": [self.tool]})
        if method == "tools/call":
            if set(params) - {"name", "arguments", "_meta"} or params.get("name") != self.tool["name"]:
                return error(msg_id, -32602, "Unknown tool or invalid call params")
            try:
                arguments = params.get("arguments")
                fields(arguments, ("subject", "effective", "recorded"))
                receipt = self.replay(self.envelope, **arguments)
            except ValueError:
                return result(msg_id, {
                    "isError": True,
                    "content": [{"type": "text", "text": "Invalid replay arguments"}],
                })
            return result(msg_id, {
                "content": [{"type": "text", "text": canonical(receipt).decode("ascii")}],
                "structuredContent": receipt,
            })
        return error(msg_id, -32601, "Method not found")


def serve(envelope, stdin, stdout, event_version="v1"):
    session = Session(envelope, event_version)
    while True:
        line = stdin.readline(MAX_LINE + 1)
        if not line:
            return 0
        if len(line) > MAX_LINE or not line.endswith(b"\n"):
            stdout.write(canonical(error(None, -32700, "Invalid or oversized message frame")) + b"\n")
            stdout.flush()
            return 2
        try:
            request = load(line)
        except ValueError:
            response = error(None, -32700, "Parse error")
        else:
            response = session.handle(request)
        if response is not None:
            stdout.write(canonical(response) + b"\n")
            stdout.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m comptext_delta.mcp_stdio")
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--event-version", choices=MODES, default="v1",
                        help="fixture event schema; v2 must be selected explicitly")
    args = parser.parse_args(argv)
    try:
        if not stat.S_ISREG(args.fixture.stat().st_mode):
            raise ValueError("fixture must be a regular file")
        with args.fixture.open("rb") as stream:
            envelope = load(stream.read(MAX_BYTES + 1))
        MODES[args.event_version][1](envelope)
    except (OSError, ValueError):
        print("comptext-delta MCP: unable to open or validate fixture", file=sys.stderr)
        return 2
    return serve(envelope, sys.stdin.buffer, sys.stdout.buffer, args.event_version)


if __name__ == "__main__":
    raise SystemExit(main())
