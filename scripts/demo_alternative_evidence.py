"""CTD-CTX-008: exact alternative evidence routes over a benign fixture."""
from collections import Counter
import json
from pathlib import Path
import random
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comptext_delta.context_compile import compile_brief, CONTRACT, SOURCE
from comptext_delta.contracts import digest

OBS = (
    ("slot1", "garden:slot", 1, None, 1, "slot reserved"),
    ("sensor1", "garden:local", 2, 8, 2, "local reading"),
    ("lab1", "garden:assay", 3, 10, 4, "external sample result"),
    ("seal1", "garden:seal", 4, 9, 4, "external sample identity"),
)
WITHDRAWALS = (("sensor1", 6),)
ROUTES = {"local": ("garden:slot", "garden:local"),
          "lab": ("garden:slot", "garden:assay", "garden:seal")}
# Hand-set gold: scenario, effective day, recorded day, text budget, exact output.
GOLD = (
    ("end_before_start", 1, 1, 80, ()),
    ("local_only", 2, 3, 80, ("slot1", "sensor1")),
    ("lab_not_yet_known", 4, 3, 80, ("slot1", "sensor1")),
    ("both_choose_small", 4, 4, 80, ("slot1", "sensor1")),
    ("retraction_switch", 4, 6, 80, ("slot1", "lab1", "seal1")),
    ("retraction_no_alternative", 2, 6, 80, ()),
    ("local_end_boundary", 8, 5, 80, ("slot1", "lab1", "seal1")),
    ("lab_seal_end_boundary", 9, 8, 80, ()),
    ("budget_excludes_lab", 4, 6, 40, ()),
    ("budget_allows_local_exact", 4, 4, 26, ("slot1", "sensor1")),
    ("budget_below_both", 4, 4, 25, ()),
)

def fixture():
    events = [dict(kind="assert", id=i, subject=k, start=lo, end=hi,
                   recorded=r, state="PRESENT") for i, k, lo, hi, r, _ in OBS]
    events += [dict(kind="retract", id="withdraw-" + i, target=i, recorded=r)
               for i, r in WITHDRAWALS]
    return {"schema": SOURCE, "journal": {"schema": "comptext.delta.events.v2", "events": events},
            "notes": {i:t for i, _, _, _, _, t in OBS}}

def contract(keys):
    return {"schema": CONTRACT, "task": "garden-review", "required": list(keys),
            "obligations": {k: {"subject": k, "requires": []} for k in keys}}

def compile_route(source, keys, day, known):
    c = contract(keys)
    b = compile_brief(source, c, day, known, source_sha256=digest(source),
                      contract_sha256=digest(c))
    assert b["authorizes_action"] is False
    if b["status"] == "blocked":
        assert b["context"] == []
    return [(e["witness"], e["text"]) for e in b["context"]]

def cost(proof):
    return sum(len(t.encode("utf-8")) for _,t in proof)

def choose(rows, budget):
    picked = min(((cost(p), label, p) for label,p in rows if p and cost(p) <= budget),
                 default=(0, "", ()))
    return tuple(i for i,_ in picked[2])

def oracle(con, keys, day, known):
    proof = []
    for key in keys:
        match = con.execute(
            "select id, note from obs where subject=? and lo<=? and (hi is null or ?<hi)"
            " and recorded<=? and not exists(select 1 from withdrawal w where w.id=obs.id and w.recorded<=?)"
            " order by lo desc, recorded desc limit 1", (key,day,day,known,known)).fetchone()
        if not match:
            return []
        proof.append(match)
    return proof

def main():
    con = sqlite3.connect(":memory:")
    con.execute("create table obs (id, subject, lo, hi, recorded, note)")
    con.executemany("insert into obs values(?,?,?,?,?,?)", OBS)
    con.execute("create table withdrawal (id, recorded)")
    con.executemany("insert into withdrawal values(?,?)", WITHDRAWALS)
    source = fixture()
    overall = Counter()
    union = tuple(dict.fromkeys(k for r in ROUTES.values() for k in r))
    for label, day, known, budget, expected in GOLD:
        baselines = {name: oracle(con, k, day, known) for name,k in ROUTES.items()}
        assert choose(baselines.items(), budget) == expected, label
        for n in range(10):
            random.Random(n).shuffle(source["journal"]["events"])
            routed = {name: compile_route(source, k, day, known) for name,k in ROUTES.items()}
            assert routed == baselines, label
            assert choose(routed.items(), budget) == expected, label
            overall["permutation_verified"] += 1
        for name, keys in (("local_only", ROUTES["local"]), ("all_fields", union)):
            p = compile_route(source, keys, day, known)
            simple = choose([(name,p)], budget)
            category = "exact" if expected == simple else "false_block" if expected and not simple else "different"
            overall[f"{name}_{category}"] += 1
        overall["scenarios"] += 1
    print(json.dumps(overall,sort_keys=True))

if __name__ == "__main__":
    main()
