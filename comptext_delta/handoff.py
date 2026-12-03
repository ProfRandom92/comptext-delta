"""Make a local scoped V2 journal handoff; the origin digest is a reference, not a proof."""
import argparse
import sys

from .__main__ import read
from .contracts import canonical, day, digest, key
from .intervals import EVENTS_SCHEMA, decode

SCHEMA = "comptext.delta.scoped-handoff.v1"


def prepare(envelope, subject, effective, through):
    """Preserve this subject/time query at every knowledge cutoff <= through."""
    subject, effective, through = key(subject), day(effective), day(through)
    states, retractions = decode(envelope)
    selected = []
    for assertion in states.values():
        end = assertion["end"]
        if (assertion["subject"] != subject or assertion["recorded"] > through
                or assertion["start"] > effective or (end is not None and end <= effective)):
            continue
        selected.append(dict(assertion))
        withdrawal = retractions.get(assertion["id"])
        if withdrawal is not None and withdrawal["recorded"] <= through:
            selected.append(dict(withdrawal))
    return dict(schema=SCHEMA, subject=subject, effective=effective, through=through,
                origin_sha256=digest(sorted(envelope["events"], key=lambda row: row["id"])),
                data=dict(schema=EVENTS_SCHEMA, events=sorted(selected, key=lambda row: row["id"])))


def main():
    parser = argparse.ArgumentParser(prog="python -m comptext_delta.handoff")
    parser.add_argument("input")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--effective", required=True, type=int)
    parser.add_argument("--through", required=True, type=int)
    args = parser.parse_args()
    try:
        out = prepare(read(args.input), args.subject, args.effective, args.through)
        sys.stdout.buffer.write(canonical(out) + b"\n")
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as error:
        print(f"comptext-delta handoff: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
