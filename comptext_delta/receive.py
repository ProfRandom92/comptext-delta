"""Query a V2 handoff within its declared scope, with optional origin replay."""
import argparse
import hmac
import re
import sys

from .__main__ import read
from .contracts import canonical, day, fail, fields, key
from .handoff import SCHEMA, prepare
from .intervals import replay
from .continuity import compare

SHA = re.compile(r"[0-9a-f]{64}")
MAX_SERIES_DAYS = 64
MAX_SERIES_BYTES = 8 * 1024 * 1024


def valid_sha(value):
    return type(value) is str and SHA.fullmatch(value) is not None


def require_scope(packet, subject, effective, recorded):
    fields(packet, ("schema", "subject", "effective", "through", "origin_sha256", "data"))
    if packet["schema"] != SCHEMA or not valid_sha(packet["origin_sha256"]):
        fail("invalid scoped packet")
    if key(subject) != key(packet["subject"]):
        fail("subject outside packet scope")
    if day(effective) != day(packet["effective"]):
        fail("effective time outside packet scope")
    if day(recorded) > day(packet["through"]):
        fail("requested knowledge newer than packet horizon")


def _verify_projection(packet, subject, effective, origin, expected_origin):
    if (origin is None) != (expected_origin is None):
        fail("original source and independent hash are required together")
    projection = prepare(packet["data"], subject, effective, packet["through"])
    if canonical(projection["data"]) != canonical(packet["data"]):
        fail("packet includes records outside its scope or not canonically ordered")
    if origin is not None:
        if not valid_sha(expected_origin):
            fail("independent origin hash must be SHA-256")
        expected = prepare(origin, subject, effective, packet["through"])
        if not hmac.compare_digest(expected["origin_sha256"], expected_origin):
            fail("independent origin hash mismatch")
        if canonical(expected) != canonical(packet):
            fail("packet differs from verified origin projection")


def receive(packet, subject, effective, recorded, *, origin=None, expected_origin=None):
    """Produce a scoped receipt; only the full origin can prove projection completeness."""
    require_scope(packet, subject, effective, recorded)
    _verify_projection(packet, subject, effective, origin, expected_origin)
    return {"schema": "comptext.delta.scoped-result.v1",
            "origin_verified": origin is not None,
            "receipt_scope": "scoped_projection",
            "receipt": replay(packet["data"], subject, effective, recorded)}


def _run_cli(*, strict):
    prog = "comptext-delta-decide" if strict else "python -m comptext_delta.receive"
    parser = argparse.ArgumentParser(prog=prog, description=(
        "Verify a scoped projection against independently trusted origin evidence."
        if strict else None))
    parser.add_argument("packet")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--effective", required=True, type=int)
    if strict:
        cutoffs = parser.add_mutually_exclusive_group(required=True)
        cutoffs.add_argument("--recorded", type=int)
        cutoffs.add_argument("--recorded-series", nargs="+", type=int, metavar="DAY",
                             help="verify up to 64 cutoffs and emit NDJSON in input order")
        cutoffs.add_argument("--recorded-window", nargs=2, type=int, metavar=("BEFORE", "AFTER"),
                             help="compare two cutoffs in the same verified packet")
    else:
        parser.add_argument("--recorded", required=True, type=int)
        parser.set_defaults(recorded_series=None, recorded_window=None)
    parser.add_argument("--origin-source")
    parser.add_argument("--origin-head")
    if strict:
        parser.set_defaults(require_origin=True)
    else:
        parser.add_argument("--require-origin", action="store_true")
    parser.add_argument("--show-status", action="store_true",
                        help="report the verification status to stderr; JSON stdout is unchanged")
    args = parser.parse_args()
    try:
        if args.require_origin and (args.origin_source is None or args.origin_head is None):
            fail("origin verification is required; supply source and independent hash")
        if (args.origin_source is None) != (args.origin_head is None):
            fail("original source and independent hash are required together")
        if args.origin_head is not None and not valid_sha(args.origin_head):
            fail("independent origin hash must be SHA-256")
        days = args.recorded_window or args.recorded_series or [args.recorded]
        if args.recorded_window and day(days[1]) < day(days[0]):
            fail("knowledge cutoffs must be ordered")
        if len(days) > MAX_SERIES_DAYS:
            fail(f"recorded series accepts at most {MAX_SERIES_DAYS} cutoffs")
        packet = read(args.packet)
        for cutoff in days:
            require_scope(packet, args.subject, args.effective, cutoff)
        origin = read(args.origin_source) if args.origin_source is not None else None
        output = bytearray()
        if args.recorded_window:
            # This mode is deliberately strict-only. Compare within the verified
            # projection; endpoint heads must not be presented as full-source heads.
            _verify_projection(packet, args.subject, args.effective, origin, args.origin_head)
            report = {"schema": "comptext.delta.scoped-window.v1",
                      "origin_verified": True, "receipt_scope": "scoped_projection",
                      "origin_sha256": args.origin_head,
                      "continuity": compare(packet["data"], args.subject, args.effective, *days)}
            output.extend(canonical(report) + b"\n")
        else:
            for cutoff in days:
                result = receive(packet, args.subject, args.effective, cutoff,
                                 origin=origin, expected_origin=args.origin_head)
                output.extend(canonical(result) + b"\n")
                if args.recorded_series is not None and len(output) > MAX_SERIES_BYTES:
                    fail("recorded series output exceeds 8 MiB")
        # No verified prefix is emitted if any member of a series fails validation.
        sys.stdout.buffer.write(output)
        if args.show_status:
            status = "origin_verified" if origin is not None else "projection_only"
            print(f"comptext-delta status: {status}", file=sys.stderr)
        return 0
    except (OSError, ValueError, TypeError, RecursionError) as error:
        if args.show_status:
            print("comptext-delta status: rejected", file=sys.stderr)
        print(f"comptext-delta receive: {error}", file=sys.stderr)
        return 2


def main():
    return _run_cli(strict=False)


def decision_main():
    """Always require independent source verification; this grants no authority."""
    return _run_cli(strict=True)


if __name__ == "__main__":
    raise SystemExit(main())
