"""Compare V2 knowledge cutoffs over one immutable source snapshot."""
import argparse
import sys

from .__main__ import read
from .contracts import canonical, day, fail, key
from .intervals import decode, replay

SCHEMA = "comptext.delta.continuity.v1"


def compare(envelope, subject, effective, before, after):
    """Compare snapshots from the same subject and effective instant."""
    subject, effective = key(subject), day(effective)
    before, after = day(before), day(after)
    if after < before:
        fail("knowledge cutoffs must be ordered")
    assertions, retractions = decode(envelope)
    early = replay(envelope, subject, effective, before)
    late = replay(envelope, subject, effective, after)
    first, last = early["result"], late["result"]
    first_ids, last_ids = set(first["evidence_ids"]), set(last["evidence_ids"])
    old_pairs = {(r["target"], r["by"]) for r in first["retractions"]}
    new_pairs = [r for r in last["retractions"] if (r["target"], r["by"]) not in old_pairs]

    # Fixed effective time means relevance can be determined from the target.
    # The window is a factual event list, not a counterfactual attribution.
    window = []
    for ident, assertion in assertions.items():
        end = assertion["end"]
        if assertion["subject"] != subject or assertion["start"] > effective or (
                end is not None and effective >= end):
            continue
        if before < assertion["recorded"] <= after:
            window.append({"kind": "assert", "id": ident, "recorded": assertion["recorded"]})
        if ident in retractions:
            row = retractions[ident]
            if before < row["recorded"] <= after:
                window.append({"kind": "retract", "id": row["id"], "target": ident,
                               "recorded": row["recorded"]})
    window.sort(key=lambda row: (row["recorded"], row["id"]))

    state_changed = first["state"] != last["state"]
    witness_changed = first["witness"] != last["witness"]
    added = [i for i in last["evidence_ids"] if i not in first_ids]
    removed = [i for i in first["evidence_ids"] if i not in last_ids]
    if state_changed:
        change = "state"
    elif witness_changed:
        change = "witness"
    elif added or removed or new_pairs:
        change = "evidence"
    else:
        change = "none"

    def endpoint(receipt):
        result = receipt["result"]
        return {"recorded": result["recorded"], "state": result["state"],
                "witness": result["witness"], "head": receipt["head"]}

    return {
        "schema": SCHEMA, "subject": subject, "effective": effective,
        "source_sha256": early["trace"][0]["data"]["source_sha256"],
        "before": endpoint(early), "after": endpoint(late),
        "change": change, "state_changed": state_changed, "witness_changed": witness_changed,
        "evidence_added": added, "evidence_removed": removed,
        "new_retractions": new_pairs, "window_events": window,
    }


def main():
    parser = argparse.ArgumentParser(prog="python -m comptext_delta.continuity")
    parser.add_argument("input")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--effective", type=int, required=True)
    parser.add_argument("--before", type=int, required=True)
    parser.add_argument("--after", type=int, required=True)
    args = parser.parse_args()
    try:
        # Reject reversed horizons before even opening the CLI input.
        if day(args.after) < day(args.before):
            fail("knowledge cutoffs must be ordered")
        result = compare(read(args.input), args.subject, args.effective, args.before, args.after)
        sys.stdout.buffer.write(canonical(result) + b"\n")
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as error:
        print(f"comptext-delta diff: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
