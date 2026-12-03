"""Compare two independently pinned V2 journals in a fixed local query scope."""
import argparse
import hmac
import sys

from .__main__ import read
from .continuity import compare
from .contracts import canonical, day, fail, key
from .handoff import prepare
from .intervals import replay
from .receive import valid_sha

SCHEMA = "comptext.delta.snapshot-comparison.v1"


def _parameters(subject, effective, before, after, old_sha256, new_sha256):
    key(subject)
    day(effective)
    if day(after) < day(before):
        fail("knowledge cutoffs must be ordered")
    if not valid_sha(old_sha256) or not valid_sha(new_sha256):
        fail("both independent source pins must be SHA-256")


def compare_snapshots(old, new, subject, effective, before, after, *, old_sha256, new_sha256):
    """Report source identity, scoped prior row changes and newly visible events separately."""
    _parameters(subject, effective, before, after, old_sha256, new_sha256)
    old_prefix = prepare(old, subject, effective, before)
    if not hmac.compare_digest(old_prefix["origin_sha256"], old_sha256):
        fail("old source SHA-256 mismatch")
    new_prefix = prepare(new, subject, effective, before)
    if not hmac.compare_digest(new_prefix["origin_sha256"], new_sha256):
        fail("new source SHA-256 mismatch")

    old_rows = {row["id"]: row for row in old_prefix["data"]["events"]}
    new_rows = {row["id"]: row for row in new_prefix["data"]["events"]}
    earlier = replay(old_prefix["data"], subject, effective, before)["result"]
    later = compare(new, subject, effective, before, after)

    def endpoint(row):
        return {key: row[key] for key in ("recorded", "state", "witness")}

    return {
        "schema": SCHEMA, "subject": subject, "effective": effective,
        "old_source_sha256": old_sha256, "new_source_sha256": new_sha256,
        "sources_changed": old_sha256 != new_sha256,
        "before": endpoint(earlier), "after": endpoint(later["after"]),
        "prior_history": {
            "added": sorted(new_rows.keys() - old_rows.keys()),
            "removed": sorted(old_rows.keys() - new_rows.keys()),
            "modified": sorted(i for i in old_rows.keys() & new_rows.keys()
                               if old_rows[i] != new_rows[i]),
        },
        "window_events": later["window_events"],
    }


def main():
    parser = argparse.ArgumentParser(prog="comptext-delta-compare",
                                    description="Compare two independently pinned V2 sources offline.")
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--effective", required=True, type=int)
    parser.add_argument("--before", required=True, type=int)
    parser.add_argument("--after", required=True, type=int)
    parser.add_argument("--old-sha256", required=True)
    parser.add_argument("--new-sha256", required=True)
    args = parser.parse_args()
    scope = (args.subject, args.effective, args.before, args.after)
    try:
        _parameters(*scope, args.old_sha256, args.new_sha256)
        report = compare_snapshots(read(args.old), read(args.new), *scope,
                                   old_sha256=args.old_sha256, new_sha256=args.new_sha256)
        sys.stdout.buffer.write(canonical(report) + b"\n")
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as error:
        print(f"comptext-delta-compare: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
