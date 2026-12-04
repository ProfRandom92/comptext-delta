"""CTD-DOG-006b, version-aligned review against a SQLite baseline."""
import hashlib
import itertools
import json
import sqlite3

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import digest

# Each source independently updates its observed object, append-only.
# row = [event, obligation, valid_from, known_from, object_revision, content_key, withdrawn]
ROWS = [
    ("artifact-r1", "artifact", 0, 1, 1, "map-a", False),
    ("review-r1", "review", 0, 2, 1, "map-a", False),
    ("artifact-r2", "artifact", 10, 4, 2, "map-a", False),
    ("review-r2", "review", 10, 6, 2, "map-a", False),
    ("review-withdrawn", "review", 10, 7, 2, "map-a", True),
    ("artifact-r3", "artifact", 20, 8, 3, "map-b", False),
    ("review-r3-wrong", "review", 20, 9, 3, "map-a", False),
    ("review-r3-fixed", "review", 20, 10, 3, "map-b", False),
]
# Ground truth decided before running; includes retroactive requery and boundary.
QUERIES = [
    (5,0,"missing"), (5,1,"missing"), (5,2,"aligned"),
    (9,7,"aligned"), (10,3,"aligned"), (10,4,"mixed"),
    (10,5,"mixed"), (10,6,"aligned"), (10,7,"withdrawn"),
    (20,8,"withdrawn"), (20,9,"mixed"), (20,10,"aligned"),
    (19,10,"withdrawn"), (21,3,"aligned"), (21,6,"aligned"),
]
CONTRACT = {
    "schema":"comptext.delta.context-contract.v1",
    "task":"synthetic-map-catalog",
    "required":["artifact","review"],
    "obligations":{key:{"subject":"map:"+key,"requires":[]} for key in ("artifact","review")},
}

def token(key):
    return hashlib.sha256(key.encode()).hexdigest()

def compile_projection(rows,e,k):
    src={"schema":"comptext.delta.context-source.v1","journal":{
        "schema":"comptext.delta.events.v2","events":[
            dict(id=i,kind="assert",subject="map:"+o,start=s,end=None,recorded=t,state="PRESENT")
            for i,o,s,t,r,b,w in rows]},
        "notes":{i:json.dumps({"rev":r,"digest":token(b),"withdrawn":w},sort_keys=True)
                 for i,o,s,t,r,b,w in rows}}
    q=compile_brief(src,CONTRACT,e,k,source_sha256=digest(src),contract_sha256=digest(CONTRACT))
    if q["authorizes_action"] is not False:
        raise AssertionError("authority leaked")
    if q["status"]=="blocked": return "missing", False
    if q["status"]!="ready": raise AssertionError(q["status"])
    notes={x["obligation"]:json.loads(x["text"]) for x in q["context"]}
    a,b=notes["artifact"],notes["review"]
    if b["withdrawn"]: return "withdrawn", False
    if (a["rev"],a["digest"])!=(b["rev"],b["digest"]):
        return "mixed", a["digest"]==b["digest"]
    return "aligned", True

def baseline(db,e,k):
    # Independent selection and decision in SQL; no compiler/replay output used.
    return db.execute("""
        WITH ranked AS (
            SELECT lane, rev, sha, withdrawn, ROW_NUMBER() OVER (
                PARTITION BY lane ORDER BY valid_from DESC, known_from DESC
            ) AS position
            FROM evidence WHERE valid_from <= ? AND known_from <= ?
        )
        SELECT CASE
            WHEN a.lane IS NULL OR b.lane IS NULL THEN 'missing'
            WHEN b.withdrawn THEN 'withdrawn'
            WHEN a.rev = b.rev AND a.sha = b.sha THEN 'aligned'
            ELSE 'mixed'
        END
        FROM (SELECT 1) AS root
        LEFT JOIN ranked a ON a.lane = 'artifact' AND a.position = 1
        LEFT JOIN ranked b ON b.lane = 'review' AND b.position = 1
    """,(e,k)).fetchone()[0]

def main():
    variants=(ROWS,list(reversed(ROWS)),ROWS[::2]+ROWS[1::2])
    expected_digest_only_false_align=2
    exact=0
    controls=0
    false_align=[]
    with sqlite3.connect(":memory:") as db:
        db.execute("""CREATE TABLE evidence(
            lane TEXT, valid_from INTEGER, known_from INTEGER,
            rev INTEGER, sha TEXT, withdrawn INTEGER,
            UNIQUE(lane,valid_from,known_from))""")
        db.executemany("INSERT INTO evidence VALUES(?,?,?,?,?,?)",
                       [(o,s,t,r,token(b),w) for _,o,s,t,r,b,w in ROWS])
        for e,k,expected in QUERIES:
            sql=baseline(db,e,k)
            py,digest_only=compile_projection(ROWS,e,k)
            if (sql,py)!=(expected,expected): raise AssertionError((e,k,sql,py,expected))
            exact+=1
            if digest_only and expected!="aligned": false_align.append([e,k])
            for order in variants[1:]:
                if compile_projection(order,e,k)!=(py,digest_only): raise AssertionError("order dependence")
                controls+=1
    if len(false_align)!=expected_digest_only_false_align: raise AssertionError(false_align)
    print(json.dumps({"exact_each_arm":exact,"permutation_controls":controls,
          "digest_only_false_align_at":false_align,"design_sha256":digest([ROWS,QUERIES])},sort_keys=True))

if __name__=="__main__":
    main()