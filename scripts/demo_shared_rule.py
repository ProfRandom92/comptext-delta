"""CTD-CTX-003: one shared policy change, exception and rollback; no executor."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import digest

SOURCE = "112621852518b26c793f05d9a4f12edf5cf9d1f6296d6e654fb9239d4e84a0ec"
SUBJECTS = {
    "manifest": "manifest", "second-reader": "second-reader", "digest": "digest",
    "digest-exempt": "digest", "verify": "test", "export": "export",
}
GRAPH = [
    {"digest-requires": ("manifest",), "verify-requires": ("digest",)},
    {"digest-requires": ("manifest", "second-reader"), "verify-requires": ("digest",)},
    {"digest-requires": ("manifest", "second-reader"), "verify-requires": ("digest-exempt",)},
    {"digest-requires": ("manifest",), "verify-requires": ("digest",)},
]
FLAT = [
    {"common-prefix": ("manifest", "digest"), "verify-omit": ()},
    {"common-prefix": ("manifest", "second-reader", "digest"), "verify-omit": ()},
    {"common-prefix": ("manifest", "second-reader", "digest"), "verify-omit": ("second-reader",)},
    {"common-prefix": ("manifest", "digest"), "verify-omit": ()},
]
GOLD_SECOND = [(False, False), (True, True), (False, True), (False, False)]


def contract(policy, profile, version):
    defs = {
        "manifest": (), "second-reader": (), "digest": policy["digest-requires"],
        "digest-exempt": ("manifest",), "verify": policy["verify-requires"],
        "export": ("export-test",), "export-test": ("digest",),
    }
    subjects = dict(SUBJECTS, audit="test", **{"export-check": "test"})
    # Export requires the verification witness too; the fixed export branch does
    # not inherit verify's policy exception. Use a single actual test obligation.
    defs["export"] = ("export-test",)
    defs["export-test"] = ("digest",)
    subjects["export-test"] = "test"
    keep = {}

    def add(name):
        if name not in keep:
            keep[name] = {"subject": "copper:" + subjects[name], "requires": list(defs[name])}
            for dependency in defs[name]:
                add(dependency)

    add(profile)
    return dict(schema="comptext.delta.context-contract.v1",
                task=f"{profile}-v{version}", required=[profile], obligations=keep)


def direct(policy, profile, states):
    omit = policy["verify-omit"] if profile == "verify" else ()
    required = [name for name in policy["common-prefix"] if name not in omit]
    required += ["test"] if profile == "verify" else ["test", "export"]
    missing = [name for name in required if name not in states]
    return ([], [(name, "UNKNOWN", None) for name in missing]) if missing else (
        [states[name] for name in required], [])


def independently_visible(source, recorded):
    # Independent reference resolver for this fixed synthetic source, day 4.
    rows = source["journal"]["events"]
    revoked = {r["target"] for r in rows if r["kind"] == "retract" and r["recorded"] <= recorded}
    result = {}
    for row in sorted(rows, key=lambda x: (x.get("start", -1), x["recorded"])):
        if (row["kind"] == "assert" and row["subject"].startswith("copper:")
                and row["recorded"] <= recorded and row["id"] not in revoked
                and row["start"] <= 4 and (row["end"] is None or 4 < row["end"])):
            result[row["subject"].split(":")[1]] = row
    if any(row["state"] != "PRESENT" for row in result.values()):
        raise RuntimeError("direct baseline expects only positive winners at frozen cutoffs")
    return {name: row["id"] for name, row in result.items()}


def run():
    source = json.loads((ROOT / "examples/context-restore-source.json").read_bytes())
    # Freeze all compiled policy digests before evaluating any decision.
    contracts = {(i, p): contract(GRAPH[i], p, i+1)
                 for i in range(4) for p in ("verify", "export")}
    pins = {k: digest(v) for k, v in contracts.items()}
    blocks = 0
    compare = []
    for i, wanted in enumerate(GOLD_SECOND):
        for profile, second in zip(("verify", "export"), wanted):
            definition = contracts[i, profile]
            for recorded in (6, 7):
                brief = compile_brief(source, definition, 4, recorded,
                                      source_sha256=SOURCE, contract_sha256=pins[i, profile])
                witnesses = [x["witness"] for x in brief["context"]]
                blocked = [(x["obligation"], x["state"], x["witness"]) for x in brief["blockers"]]
                gold_block = [("second-reader", "UNKNOWN", None)] if second and recorded == 6 else []
                gold_witnesses = [] if gold_block else (
                    ["m17", *(["witness"] if second else []), "d17", "v17",
                     *(["x17"] if profile == "export" else [])])
                expected = (gold_witnesses, gold_block)
                other = direct(FLAT[i], profile, independently_visible(source, recorded))
                if (witnesses, blocked) != expected or other != expected or brief["authorizes_action"] is not False:
                    raise RuntimeError((i, profile, recorded, expected, witnesses, blocked, other))
                blocks += bool(blocked)
                compare.append([i + 1, profile, recorded, "blocked" if blocked else "ready"])
    try:
        compile_brief(source, contracts[1, "verify"], 4, 7,
                      source_sha256=SOURCE, contract_sha256=pins[0, "verify"])
    except ValueError as exc:
        if "context contract SHA-256 mismatch" not in str(exc):
            raise
    else:
        raise RuntimeError("wrong active contract pin accepted")

    def edits(snapshots):
        return [sum(a[k] != b[k] for k in a) for a, b in zip(snapshots, snapshots[1:])]

    print(json.dumps({"decisions": compare, "both_match_gold": len(compare), "blocks": blocks,
                      "graph_edits": edits(GRAPH), "flat_edits": edits(FLAT),
                      "wrong_version_pin_rejected": True}, sort_keys=True))


if __name__ == "__main__":
    run()
