"""CTD-DOG-006d: prior restore fixture, scoped digest vs structural field diff."""
from copy import deepcopy
from pathlib import Path
import json

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import digest

# Names in the gold do not come from compiler output.
# case, variant, policy, effective, known, state, changed fields:
CASES=[
    ("original",None,1,3,1,"reuse",[]),
    ("irrelevant-tenant","guest",1,3,3,"reuse",[]),
    ("calendar","calendar",1,3,3,"reuse",[]),
    ("known-future-digest","d17",1,3,1,"reuse",[]),
    ("now-known-digest","d17",1,3,3,"review",["digest"]),
    ("same-note-new-witness","same",1,3,3,"review",["digest"]),
    ("nested-dependency","m17",1,3,3,"review",["manifest"]),
    ("root-note","v17",1,3,3,"review",["verify"]),
    ("veto-known",None,1,3,4,"blocked",["digest"]),
    ("veto-cleared",None,1,3,6,"reuse",[]),
    ("second-reader-missing",None,2,3,6,"blocked",["second-reader"]),
    ("second-reader-required",None,2,3,7,"review",["contract","second-reader"]),
    ("second-reader-expired",None,2,10,7,"blocked",["second-reader"]),
]

def brief(src,contract,e,k):
    obj=compile_brief(src,contract,e,k,source_sha256=digest(src),contract_sha256=digest(contract))
    if obj["authorizes_action"] is not False: raise AssertionError("authority leaked")
    return obj

def fieldrows(packet):
    return {r["obligation"]:(r["witness"],r["text"]) for r in packet["context"]}

def note_variant(source,variant):
    data=deepcopy(source)
    if variant in ("d17","m17","v17","guest","calendar","same"):
        ident="d17" if variant=="same" else variant
        old=next(x for x in data["journal"]["events"] if x["id"]==ident)
        new=ident+"-new"
        data["journal"]["events"].append(dict(old,id=new,recorded=2))
        data["notes"][new]=data["notes"][ident]+("" if variant=="same" else " Revised note.")
    return data

def main():
    directory=Path("examples")
    source=json.loads((directory/"context-restore-source.json").read_bytes())
    policies={i:json.loads((directory/f"context-restore-verify-r{i}.json").read_bytes()) for i in (1,2)}
    prior=brief(source,policies[1],3,1)
    left=fieldrows(prior)
    by_hash=lambda packet:digest([packet["contract_sha256"],fieldrows(packet)])
    results={}
    for name,variant,policy,e,k,expected,expected_fields in CASES:
        pkt=brief(note_variant(source,variant),policies[policy],e,k)
        if pkt["status"]=="blocked":
            changed=sorted(r["obligation"] for r in pkt["blockers"])
            structural,hashed="blocked","blocked"
        else:
            right=fieldrows(pkt)
            changed=sorted(key for key in left.keys()|right.keys() if left.get(key)!=right.get(key))
            if pkt["contract_sha256"]!=prior["contract_sha256"]:
                changed=sorted([*changed,"contract"])
            structural="review" if changed else "reuse"
            hashed="reuse" if by_hash(pkt)==by_hash(prior) else "review"
        if (structural,hashed,changed)!=(expected,expected,expected_fields):
            raise AssertionError((name,structural,hashed,changed,expected,expected_fields))
        results[name]=[expected,changed]
    assert sum(x[0]=="review" for x in results.values())==5
    print(json.dumps({"per_arm":len(results),"localized_changes":5,"results":results,
                      "design_sha256":digest(CASES),"source_sha256":digest(source),
                      "contracts":[digest(policies[i]) for i in (1,2)]},sort_keys=True))

if __name__=="__main__":
    main()