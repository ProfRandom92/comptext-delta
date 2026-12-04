"""CTD-DOG-006c: compare review reuse policies; synthetic map metadata only."""
import json

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import canonical, digest

POLICY = "map-review-v1"
SCOPES = {"display": ("region", "dataset"), "routing": ("region", "dataset", "travel_mode")}
BASE = {"region":"north","dataset":"rivers-1","travel_mode":"foot","label":"Map","updated":"day-1"}
CONTRACT={"schema":"comptext.delta.context-contract.v1","task":"map-review",
          "required":["artifact","review"],"obligations":{
              x:{"subject":"map:"+x,"requires":[]} for x in ("artifact","review")}}

# label, changes, revision, review scope, requested scope, policy, withdrawn, expected reuse.
# The same review always predates the candidate and binds revision 1.
CASES=[
    ("unchanged",{},1,"display","display",POLICY,False,True),
    ("same-bytes-new-revision",{},2,"display","display",POLICY,False,True),
    ("rename-label",{"label":"Overview"},2,"display","display",POLICY,False,True),
    ("timestamp",{"updated":"day-2"},2,"display","display",POLICY,False,True),
    ("mode-irrelevant-to-display",{"travel_mode":"cycle"},2,"display","display",POLICY,False,True),
    ("region-changed",{"region":"south"},2,"display","display",POLICY,False,False),
    ("dataset-changed",{"dataset":"rivers-2"},2,"display","display",POLICY,False,False),
    ("mode-required-for-routing",{"travel_mode":"cycle"},2,"routing","routing",POLICY,False,False),
    ("scope-changed-no-byte-change",{},1,"display","routing",POLICY,False,False),
    ("policy-changed-no-byte-change",{},1,"display","display","map-review-v2",False,False),
    ("review-withdrawn",{},1,"display","display",POLICY,True,False),
    ("unknown-artifact-field",{"extra":"needs-classification"},2,"display","display",POLICY,False,False),
    ("invalid-known-field",{"label":7},2,"display","display",POLICY,False,False),
    ("missing-critical-field",{"dataset":None},2,"display","display",POLICY,False,False),
    ("routing-cosmetic",{"label":"Routes"},2,"routing","routing",POLICY,False,True),
]

def decode_artifact(doc):
    return type(doc) is dict and doc.keys()==BASE.keys() and all(
        type(item) is str and 0 < len(item) <= 64 for item in doc.values())

def scoped(doc, scope, policy):
    return digest({"policy":policy,"scope":scope,
                   "fields":{k:doc[k] for k in SCOPES[scope]}})

def receipt(scope,withdrawn):
    return dict(revision=1,full=digest(BASE),scope=scope,policy=POLICY,
                scoped=scoped(BASE,scope,POLICY),withdrawn=withdrawn)

def witness(artifact,review):
    rows=[dict(id=x,kind="assert",subject="map:"+x,start=0,end=None,
               recorded=day,state="PRESENT") for x,day in (("artifact",2),("review",1))]
    env=dict(schema="comptext.delta.context-source.v1",
             journal=dict(schema="comptext.delta.events.v2",events=rows),
             notes={k:canonical(v).decode("utf-8") for k,v in (("artifact",artifact),("review",review))})
    out=compile_brief(env,CONTRACT,5,2,source_sha256=digest(env),contract_sha256=digest(CONTRACT))
    if out["status"]!="ready" or out["authorizes_action"] is not False:
        raise AssertionError("selection or authority")
    return {x["obligation"]:json.loads(x["text"]) for x in out["context"]}

def evaluate(case):
    name,updates,rev,review_scope,scope,policy,withdrawn,expected=case
    found=witness({"data":BASE|updates,"revision":rev},receipt(review_scope,withdrawn))
    a,b=found["artifact"],found["review"]
    data=a["data"]
    gate=(decode_artifact(data) and b["scope"]==scope and b["policy"]==policy
          and not b["withdrawn"])
    current=digest(data)
    return {
        "revision_plus_full":gate and a["revision"]==b["revision"] and current==b["full"],
        "full_content":gate and current==b["full"],
        "scoped_content":gate and scoped(data,scope,policy)==b["scoped"],
    }

def main():
    report={}
    for c in CASES:
        for name,reuse in evaluate(c).items():
            stats=report.setdefault(name,{"false_reuse":[],"unnecessary_rereview":[]})
            if reuse and not c[-1]:
                stats["false_reuse"].append(c[0])
            if c[-1] and not reuse:
                stats["unnecessary_rereview"].append(c[0])
    counts={k:(len(v["false_reuse"]),len(v["unnecessary_rereview"])) for k,v in report.items()}
    if counts!={"revision_plus_full":(0,5),"full_content":(0,4),"scoped_content":(0,0)}:
        raise AssertionError(counts)
    # Negative control: intentionally omit a required field in both producer
    # and consumer. This tests that a matching hash is not a completeness proof.
    original=SCOPES["routing"]
    try:
        SCOPES["routing"]=SCOPES["display"]
        omission=[c[0] for c in CASES if not c[-1] and evaluate(c)["scoped_content"]]
    finally:
        SCOPES["routing"]=original
    if omission!=["mode-required-for-routing"]: raise AssertionError(omission)
    print(json.dumps({"cases":len(CASES),"design_sha256":digest(CASES),
                      "outcomes":report,"incomplete_scope_false_reuse":omission},sort_keys=True))

if __name__=="__main__":
    main()