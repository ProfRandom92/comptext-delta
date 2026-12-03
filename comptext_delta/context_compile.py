"""Compile a bounded, read-only work brief from an operator-pinned obligation graph."""
import argparse
import hmac
import sys

from .__main__ import read
from .contracts import canonical, day, digest, fail, fields, key
from .intervals import decode, replay
from .receive import valid_sha

SOURCE = "comptext.delta.context-source.v1"
CONTRACT = "comptext.delta.context-contract.v1"
BRIEF = "comptext.delta.context-brief.v1"
MAX_FIELDS = 64
MAX_NOTE_BYTES = 4000
MAX_OUTPUT_BYTES = 65536


def _check_pins(source_sha256, contract_sha256):
    if not valid_sha(source_sha256) or not valid_sha(contract_sha256):
        fail("both independent input pins must be SHA-256")


def _ids(values):
    if type(values) is not list or len(values) > MAX_FIELDS:
        fail("invalid obligation list")
    result = [key(i) for i in values]
    if len(set(result)) != len(result):
        fail("duplicate obligation")
    return result


def _order(contract):
    fields(contract, ("schema", "task", "required", "obligations"))
    if contract["schema"] != CONTRACT:
        fail("invalid context contract version")
    key(contract["task"])
    roots, definitions = _ids(contract["required"]), contract["obligations"]
    if not roots or type(definitions) is not dict or not 1 <= len(definitions) <= MAX_FIELDS:
        fail("invalid obligation graph")
    graph = {}
    for name, spec in definitions.items():
        fields(spec, ("subject", "requires"))
        graph[key(name)] = (key(spec["subject"]), _ids(spec["requires"]))
    ordered, active, finished = [], set(), set()

    def visit(name):
        if name in active:
            fail("cyclic obligation graph")
        if name not in graph:
            fail("unknown obligation")
        if name in finished:
            return
        active.add(name)
        for requirement in graph[name][1]:
            visit(requirement)
        active.remove(name)
        finished.add(name)
        ordered.append(name)

    for name in roots:
        visit(name)
    if len(finished) != len(graph):
        fail("contract includes unreachable obligations")
    return [(name, graph[name][0]) for name in ordered]


def compile_brief(source, contract, effective, recorded, *, source_sha256, contract_sha256,
                  max_bytes=16384):
    """Emit only complete required context; evidence never confers authority."""
    _check_pins(source_sha256, contract_sha256)
    effective, recorded = day(effective), day(recorded)
    if type(max_bytes) is not int or not 1 <= max_bytes <= MAX_OUTPUT_BYTES:
        fail("invalid output budget")
    fields(source, ("schema", "journal", "notes"))
    if source["schema"] != SOURCE or type(source["notes"]) is not dict:
        fail("invalid context source")
    if not hmac.compare_digest(digest(source), source_sha256):
        fail("context source SHA-256 mismatch")
    if not hmac.compare_digest(digest(contract), contract_sha256):
        fail("context contract SHA-256 mismatch")
    order = _order(contract)
    assertions, _ = decode(source["journal"])
    notes = source["notes"]
    if notes.keys() != assertions.keys():
        fail("context notes must cover each assertion exactly once")
    for value in notes.values():
        if type(value) is not str or not value.strip() or len(value.encode("utf-8")) > MAX_NOTE_BYTES:
            fail("invalid context note text or length")

    selected, blocked, cache = [], [], {}
    for name, subject in order:
        if subject not in cache:
            cache[subject] = replay(source["journal"], subject, effective, recorded)["result"]
        result = cache[subject]
        if result["state"] != "PRESENT":
            blocked.append({"obligation": name, "state": result["state"],
                            "witness": result["witness"]})
        else:
            ident = result["witness"]
            selected.append({"obligation": name, "witness": ident, "text": notes[ident]})

    brief = {"schema": BRIEF, "task": contract["task"], "effective": effective,
             "recorded": recorded, "source_sha256": source_sha256,
             "contract_sha256": contract_sha256, "status": "blocked" if blocked else "ready",
             "authorizes_action": False, "blockers": blocked, "context": [] if blocked else selected}
    if len(canonical(brief)) + 1 > max_bytes:
        fail("compiled brief exceeds output budget")
    return brief


def main():
    parser = argparse.ArgumentParser(prog="comptext-delta-compile-context")
    parser.add_argument("source")
    parser.add_argument("contract")
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--contract-sha256", required=True)
    parser.add_argument("--effective", required=True, type=int)
    parser.add_argument("--recorded", required=True, type=int)
    parser.add_argument("--max-bytes", type=int, default=16384)
    args = parser.parse_args()
    try:
        _check_pins(args.source_sha256, args.contract_sha256)
        brief = compile_brief(read(args.source), read(args.contract), args.effective, args.recorded,
                              source_sha256=args.source_sha256, contract_sha256=args.contract_sha256,
                              max_bytes=args.max_bytes)
        sys.stdout.buffer.write(canonical(brief) + b"\n")
        return 3 if brief["blockers"] else 0
    except (ValueError, TypeError, OSError, RecursionError) as error:
        print(f"comptext-delta-compile-context: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
