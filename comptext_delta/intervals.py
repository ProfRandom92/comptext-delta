"""CompText Delta v2: half-open assertions and append-only retractions."""
import argparse
import hmac
import re
import sys

from .__main__ import read, write_new
from .contracts import MAX_EVENTS, STATES, canonical, day, digest, fail, fields, key

EVENTS_SCHEMA = "comptext.delta.events.v2"
RECEIPT_SCHEMA = "comptext.delta.receipt.v2"


def decode(envelope):
    fields(envelope, ("schema", "events"))
    events = envelope["events"]
    if envelope["schema"] != EVENTS_SCHEMA or type(events) is not list or len(events) > MAX_EVENTS:
        fail("invalid v2 envelope")
    assertions, retractions, ids, ranks = {}, {}, set(), set()
    for event in events:
        if type(event) is not dict:
            fail("invalid v2 event")
        if event.get("kind") == "assert":
            fields(event, ("kind", "id", "subject", "start", "end", "recorded", "state"))
            ident, subject = key(event["id"]), key(event["subject"])
            start, recorded = day(event["start"]), day(event["recorded"])
            end, state = event["end"], event["state"]
            if end is not None and day(end) <= start:
                fail("empty or inverted validity interval")
            if type(state) is not str or state not in STATES:
                fail("invalid assertion state")
            rank = (subject, start, recorded)
            if rank in ranks:
                fail("ambiguous assertion rank")
            ranks.add(rank)
            assertions[ident] = event
        elif event.get("kind") == "retract":
            fields(event, ("kind", "id", "target", "recorded"))
            ident, target = key(event["id"]), key(event["target"])
            day(event["recorded"])
            if target in retractions:
                fail("more than one retraction for an assertion")
            retractions[target] = event
        else:
            fail("unknown v2 event kind")
        if ident in ids:
            fail("duplicate event id")
        ids.add(ident)
    for target, retraction in retractions.items():
        assertion = assertions.get(target)
        if assertion is None or retraction["recorded"] <= assertion["recorded"]:
            fail("retraction must target an earlier assertion")
    return assertions, retractions


def replay(envelope, subject, effective, recorded):
    query = {"subject": key(subject), "effective": day(effective), "recorded": day(recorded)}
    assertions, retractions = decode(envelope)
    candidates = sorted(
        (a for a in assertions.values() if a["subject"] == subject
         and a["recorded"] <= recorded and a["start"] <= effective
         and (a["end"] is None or effective < a["end"])),
        key=lambda a: (a["start"], a["recorded"]),
    )
    remaining, removed = [], []
    for assertion in candidates:
        target = assertion["id"]
        retraction = retractions.get(target)
        if retraction is not None and retraction["recorded"] <= recorded:
            removed.append({"target": target, "by": retraction["id"]})
        else:
            remaining.append(assertion)

    winner = remaining[-1] if remaining else None
    ids = [row["id"] for row in remaining]
    result = dict(query, state=winner["state"] if winner else "UNKNOWN",
                  witness=winner["id"] if winner else None,
                  evidence_ids=ids, retractions=removed)
    rows = sorted(envelope["events"], key=lambda row: row["id"])
    payloads = (
        ("intervals.validated", {"source_sha256": digest(rows), "events": len(rows)}),
        ("intervals.filtered", {"query": query, "evidence_ids": ids, "retractions": removed}),
        ("intervals.resolved", result),
    )
    head, trace = "0"*64, []
    for stage, data in payloads:
        frame = {"stage": stage, "data": data, "prev": head}
        head = digest(frame)
        trace.append(dict(frame, hash=head))
    return {"schema": RECEIPT_SCHEMA, "head": head, "trace": trace, "result": result}


def verify(receipt, expected_head, envelope):
    """v2 verification always requires independent head plus original source."""
    if type(expected_head) is not str or re.fullmatch(r"[a-f0-9]{64}", expected_head) is None:
        fail("trusted head must be SHA-256")
    fields(receipt, ("schema", "head", "trace", "result"))
    if receipt["schema"] != RECEIPT_SCHEMA:
        fail("wrong receipt schema")
    result = receipt["result"]
    fields(result, ("subject", "effective", "recorded", "state", "witness",
                    "evidence_ids", "retractions"))
    expected = replay(envelope, result["subject"], result["effective"], result["recorded"])
    if not hmac.compare_digest(expected["head"], expected_head):
        fail("trusted head mismatch")
    if canonical(expected) != canonical(receipt):
        fail("receipt differs from source replay")
    return {"valid": True, "head": expected_head, "source_replayed": True}


def main():
    parser = argparse.ArgumentParser(prog="python -m comptext_delta.intervals")
    choices = parser.add_subparsers(dest="command", required=True)
    reconstruct = choices.add_parser("replay")
    reconstruct.add_argument("input")
    reconstruct.add_argument("--subject", required=True)
    reconstruct.add_argument("--effective", type=int, required=True)
    reconstruct.add_argument("--recorded", type=int, required=True)
    reconstruct.add_argument("--receipt")
    check = choices.add_parser("verify")
    check.add_argument("receipt")
    check.add_argument("--head", required=True)
    check.add_argument("--input", required=True)
    args = parser.parse_args()
    try:
        envelope = read(args.input)
        if args.command == "replay":
            data = canonical(replay(envelope, args.subject, args.effective, args.recorded)) + b"\n"
            if args.receipt:
                write_new(args.receipt, data)
        else:
            data = canonical(verify(read(args.receipt), args.head, envelope)) + b"\n"
        sys.stdout.buffer.write(data)
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as error:
        print(f"comptext-delta v2: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
