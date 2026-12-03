"""CTD-DOG-005: equal-status A/B comparison using synthetic data only."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import canonical, digest

EFFECTIVE = (10, 20, 30)
RECORDED = (1, 3, 5, 7, 9, 11)
GOLD = {
    "a": ("RRR", "RBR", "RRR", "RRB", "RRB", "RRR"),
    "b": ("RRR", "RBR", "RRR", "RRB", "RRB", "RRR"),
    "c": ("RRR", "RBR", "RRR", "RRB", "BRB", "BRR"),
}
# Manually normalized bitemporal status exceptions; no event replay or
# compiler output used by this arm. One row per exception, closed at the
# recorded retraction boundary when applicable.
WINDOWS = (
    ("shared", 20, 30, 3, 5),
    ("shared", 30, None, 7, 11),
    ("local-c", 0, 20, 9, None),
)


def direct(profile, effective, recorded):
    for subject, lo, hi, first, last in WINDOWS:
        if subject != "shared" and profile != "c":
            continue
        if lo <= effective and (hi is None or effective < hi) and (
            first <= recorded and (last is None or recorded < last)
        ):
            return "blocked"
    return "ready"


def assertion(ident, subject, recorded=1, start=0, end=None, state="PRESENT"):
    return {"id": ident, "kind": "assert", "subject": f"deploy:{subject}",
            "recorded": recorded, "start": start, "end": end, "state": state}


def retract(ident, recorded, target):
    return {"id": ident, "kind": "retract", "recorded": recorded, "target": target}


def source():
    events = [
        assertion("shared-approved", "shared"),
        assertion("local-approved", "local-c"),
        *(assertion("profile-" + p, p) for p in GOLD),
        assertion("shared-suspension-one", "shared", 3, 20, 30, "ABSENT"),
        retract("shared-restored-one", 5, "shared-suspension-one"),
        assertion("shared-suspension-two", "shared", 7, 30, None, "ABSENT"),
        assertion("local-suspension", "local-c", 9, 0, 20, "ABSENT"),
        retract("shared-restored-two", 11, "shared-suspension-two"),
    ]
    return {"schema": "comptext.delta.context-source.v1",
            "journal": {"schema": "comptext.delta.events.v2", "events": events},
            "notes": {r["id"]: "Synthetic deployment metadata " + r["id"]
                      for r in events if r["kind"] == "assert"}}


def contract(profile):
    overrides = {"local": {"subject": "deploy:local-c", "requires": []}} if profile == "c" else {}
    return {"schema": "comptext.delta.context-contract.v1", "task": "deploy-" + profile,
            "required": ["task"], "obligations": {
                "task": {"subject": "deploy:" + profile,
                         "requires": ["shared", *overrides.keys()]},
                "shared": {"subject": "deploy:shared", "requires": []}, **overrides}}


def output(profile, effective, recorded, verdict):
    return canonical({"profile": profile, "effective": effective, "recorded": recorded,
                      "status": verdict, "authorizes_action": False})


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: expected {expected!r}, got {actual!r}")


def main():
    src = source()
    sp = digest(src)
    outcomes = {}
    packets = []
    for p, rows in GOLD.items():
        co = contract(p)
        cp = digest(co)
        for k, row in zip(RECORDED, rows, strict=True):
            for e, char in zip(EFFECTIVE, row, strict=True):
                key = (p, e, k)
                expected = "ready" if char == "R" else "blocked"
                observed = compile_brief(src, co, e, k, source_sha256=sp, contract_sha256=cp)
                require(observed["authorizes_action"], False, key)
                require(observed["status"], expected, key)
                if expected == "blocked":
                    require(observed["context"], [], key)
                require(direct(*key), expected, key)
                packet = output(*key, observed["status"])
                require(packet, output(*key, direct(*key)), key)
                if b"Synthetic deployment metadata" in packet:
                    raise RuntimeError("note text escaped the status projection")
                outcomes[key] = observed
                packets.append(packet.decode())
    spots = {
        ("a", 20, 3): ["shared-suspension-one"],
        ("a", 20, 5): [],
        ("b", 30, 9): ["shared-suspension-two"],
        ("c", 10, 9): ["local-suspension"],
        ("c", 30, 11): [],
    }
    for key, expected in spots.items():
        require([b["witness"] for b in outcomes[key]["blockers"]], expected, key)
    # One direct authoring change for each introduced interval or closed
    # knowledge boundary. Count the normalized updates, not table cells.
    edits = sum(1 + (last is not None) for _, _, _, _, last in WINDOWS)
    replay_events = sum(r["recorded"] > 1 for r in src["journal"]["events"])
    require((edits, replay_events), (5, 5), "update count")
    print(json.dumps({"exact_outputs_per_arm": len(packets), "same_bytes": len(packets),
                      "witness_spot_checks": len(spots),
                      "direct_authoring_updates": edits, "replay_updates": replay_events,
                      "source_digest": sp, "output_digest": digest(packets)}, sort_keys=True))


if __name__ == "__main__":
    main()
