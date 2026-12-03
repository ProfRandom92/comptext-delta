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
from .receive import receive, require_scope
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


TOOL_VERIFIED_HANDOFF = {
    "name": "verified_handoff",
    "description": ("Read a verified V2 handoff bound to the operator's source, "
                    "subject and effective date. Set only the knowledge cutoff."),
    "inputSchema": {
        "type": "object",
        "properties": {"recorded": TOOL["inputSchema"]["properties"]["recorded"]},
        "required": ["recorded"],
        "additionalProperties": False,
    },
    "outputSchema": {
        "type": "object",
        "properties": {
            "schema": {"const": "comptext.delta.scoped-result.v1"},
            "origin_verified": {"const": True},
            "receipt_scope": {"const": "scoped_projection"},
            "receipt": {"type": "object"},
        },
        "required": ["schema", "origin_verified", "receipt_scope", "receipt"],
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


def result(msg_id, value):
    return {"jsonrpc": "2.0", "id": msg_id, "result": value}


def error(msg_id, code, message):
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


class Session:
    def __init__(self, envelope, event_version="v1", *, verified_handoff=None):
        if verified_handoff is None:
            self.tool, _, replay_fixture = MODES[event_version]
            self.call = lambda **arguments: replay_fixture(envelope, **arguments)
            self.tool_error = "Invalid replay arguments"
        else:
            self.tool = TOOL_VERIFIED_HANDOFF
            self.call = verified_handoff
            self.tool_error = "Invalid or out-of-scope knowledge cutoff"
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
                fields(arguments, self.tool["inputSchema"]["required"])
                receipt = self.call(**arguments)
            except ValueError:
                return result(msg_id, {
                    "isError": True,
                    "content": [{"type": "text", "text": self.tool_error}],
                })
            return result(msg_id, {
                "content": [{"type": "text", "text": canonical(receipt).decode("ascii")}],
                "structuredContent": receipt,
            })
        return error(msg_id, -32601, "Method not found")


def serve(envelope, stdin, stdout, event_version="v1", *, verified_handoff=None):
    session = Session(envelope, event_version, verified_handoff=verified_handoff)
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


def read_fixture(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("fixture must be a regular file")
    with path.open("rb") as stream:
        return load(stream.read(MAX_BYTES + 1))


def bind_handoff(packet, origin, head, subject, effective, through):
    require_scope(packet, subject, effective, through)
    if packet["through"] != through:
        raise ValueError("packet horizon does not match the operator's scope")

    def query(recorded):
        return receive(packet, subject, effective, recorded, origin=origin, expected_origin=head)

    # Refuse to start a protocol session until the entire configured projection has been verified.
    query(through)
    return query


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m comptext_delta.mcp_stdio")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fixture", type=Path)
    source.add_argument("--scoped-packet", type=Path)
    parser.add_argument("--event-version", choices=MODES,
                        help="fixture event schema; defaults to v1 in fixture mode")
    parser.add_argument("--origin-source", type=Path)
    parser.add_argument("--origin-head")
    parser.add_argument("--subject")
    parser.add_argument("--effective", type=int)
    parser.add_argument("--through", type=int)
    args = parser.parse_args(argv)
    scope = (args.origin_source, args.origin_head, args.subject, args.effective, args.through)
    if args.scoped_packet is not None:
        if args.event_version is not None or any(x is None for x in scope):
            parser.error("scoped mode requires origin-source, origin-head, subject, effective and through")
        try:
            packet = read_fixture(args.scoped_packet)
            origin = read_fixture(args.origin_source)
            query = bind_handoff(packet, origin, args.origin_head,
                                 args.subject, args.effective, args.through)
        except (OSError, ValueError):
            print("comptext-delta MCP: unable to verify configured handoff", file=sys.stderr)
            return 2
        return serve(None, sys.stdin.buffer, sys.stdout.buffer, verified_handoff=query)
    if any(x is not None for x in scope):
        parser.error("origin and scope flags are only valid with a scoped packet")
    event_version = args.event_version or "v1"
    try:
        envelope = read_fixture(args.fixture)
        MODES[event_version][1](envelope)
    except (OSError, ValueError):
        print("comptext-delta MCP: unable to open or validate fixture", file=sys.stderr)
        return 2
    return serve(envelope, sys.stdin.buffer, sys.stdout.buffer, event_version)


if __name__ == "__main__":
    raise SystemExit(main())
