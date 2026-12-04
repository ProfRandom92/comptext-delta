"""Offline CTD-CTX-007 wire-size probe; fixed grids, no model or network."""
import copy
import gzip
import json
from pathlib import Path
import sys

repo = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(repo), str(repo / "scripts")]
from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import canonical, digest
from demo_restore_context import flat_decision, load, PINS, visible

COUNTS = (0, 1, 4, 16, 64)
ALPHABETS = ("ascii", "multilingual")

def wire(packet):
    raw = canonical(packet) + b"\n"
    return len(raw), len(gzip.compress(raw, compresslevel=6, mtime=0))

def independently_stage(source, case):
    winners = visible(source, case["effective"], case["recorded"])
    design = load("design")
    profile, rev = case["contract"].split("-")
    policy = (design["updated_flat"] if rev == "r2" else design["flat"])[profile]
    ids, missing = flat_decision(policy, winners)
    assert ids == case["witnesses"] and not missing
    rows = {r["id"]: {"subject": r["subject"], "witness": r["id"],
                       "state": r["state"], "text": source["notes"][r["id"]]}
            for r in winners.values()}
    return [rows[i] for i in sorted(rows)], [rows[i] for i in ids]

def variant(original, n, alphabet):
    source = copy.deepcopy(original)
    for i in range(n):
        ident = f"wire-{i:03d}"
        source["journal"]["events"].append(
            dict(id=ident, subject=f"copper:{ident}", kind="assert",
                 recorded=1, start=0, end=None, state="PRESENT"))
        base = f"Unrelated register entry {i:03d}; replacement lamp label and shelf count."
        if alphabet == "multilingual":
            base += " \u00e9clairage \u65e5\u672c\u8a9e \u062f\u0641\u062a\u0631"
        source["notes"][ident] = base
    return source

def main():
    original, design = load("source"), load("design")
    assert digest(original) == PINS["source"]
    cases = [c for c in design["cases"] if c["witnesses"]]
    records = []
    for alphabet in ALPHABETS:
        for n in COUNTS:
            source = variant(original, n, alphabet)
            source_pin = digest(source)
            for case in cases:
                contract = load(case["contract"])
                contract_pin = PINS[case["contract"]]
                b = compile_brief(source, contract, case["effective"], case["recorded"],
                                  source_sha256=source_pin, contract_sha256=contract_pin)
                assert [r["witness"] for r in b["context"]] == case["witnesses"]
                assert b["status"] == "ready" and b["blockers"] == [] and b["authorizes_action"] is False
                full, picked = independently_stage(source, case)
                assert [r["text"] for r in picked] == [r["text"] for r in b["context"]]
                same_metadata = {k:v for k,v in b.items() if k != "context"}
                policy = {v["subject"]: k for k,v in contract["obligations"].items()}
                equal_keyed = [{"obligation": policy[r["subject"]], "witness": r["witness"],
                                "text": r["text"]} for r in picked]
                assert canonical(dict(same_metadata, context=equal_keyed)) == canonical(b)
                raw, gz = wire(b)
                full_raw, full_gz = wire(dict(same_metadata, context=full))
                flat_raw, flat_gz = wire(dict(same_metadata, context=picked))
                records.append(dict(alphabet=alphabet, extras=n, case=case["case"],
                                    delta=[raw,gz], full=[full_raw,full_gz], keyed=[flat_raw,flat_gz]))
    for alphabet in ALPHABETS:
        for n in COUNTS:
            rows = [r for r in records if r["alphabet"]==alphabet and r["extras"]==n]
            assert len(rows)==len(cases)
            print(json.dumps(dict(alphabet=alphabet, extras=n, n=len(rows),
                totals={a:[sum(r[a][i] for r in rows) for i in (0,1)] for a in ("delta","full","keyed")},
                wins_against_full=[sum(r["delta"][i] < r["full"][i] for r in rows) for i in (0,1)],
                wins_against_keyed=[sum(r["delta"][i] < r["keyed"][i] for r in rows) for i in (0,1)]), sort_keys=True))
    print("posthoc-byte-identical-keyed-payloads", len(records))

if __name__ == "__main__":
    main()
