"""Deterministic handoff information/size benchmark. Not a model or token benchmark."""
import json
from pathlib import Path
from statistics import median

from comptext_delta.continuity import compare
from comptext_delta.contracts import canonical, load
from comptext_delta.handoff import prepare
from comptext_delta.intervals import EVENTS_SCHEMA, replay

FIXTURE = Path("tests/fixtures/v2-inventory-oracle.json")
KEYS = ("endpoints", "added", "removed", "retractions", "window", "winner_interval")
CASES = (
    (10, 2, 3, ("count-1",)),
    (10, 3, 5, ("hold-2",)),
    (10, 5, 8, ("void-count",)),
    (10, 8, 10, ("void-hold",)),
    (10, 2, 10, ("count-1", "hold-2", "void-count", "void-hold")),
    (20, 5, 10, ("shift-3",)),
)
SUBJECT = "stock:bin-a"


def scoped(events, when, known):
    assertions = [row for row in events if row["kind"] == "assert" and
                  row["subject"] == SUBJECT and row["start"] <= when and
                  (row["end"] is None or when < row["end"]) and row["recorded"] <= known]
    ids = {row["id"] for row in assertions}
    return assertions + [row for row in events if row["kind"] == "retract"
                         and row["target"] in ids and row["recorded"] <= known]


def endpoint_delta(first, last):
    stages = ("state", "witness")
    return {
        "endpoints": [[row[key] for key in stages] for row in (first, last)],
        "added": [v for v in last["evidence_ids"] if v not in first["evidence_ids"]],
        "removed": [v for v in first["evidence_ids"] if v not in last["evidence_ids"]],
        "retractions": [v for v in last["retractions"] if v not in first["retractions"]],
    }


def from_journal(events, when, before, after):
    """Separate baseline resolver from the underlying normalized rows."""
    relevant = scoped(events, when, after)
    def endpoint(horizon):
        active_rows = [r for r in relevant if r["recorded"] <= horizon]
        retracted = {r["target"]: r["id"] for r in active_rows if r["kind"] == "retract"}
        claims = sorted((r for r in active_rows if r["kind"] == "assert"),
                        key=lambda r: (r["start"], r["recorded"]))
        live = [r for r in claims if r["id"] not in retracted]
        return dict(state=live[-1]["state"] if live else "UNKNOWN",
                    witness=live[-1]["id"] if live else None,
                    evidence_ids=[r["id"] for r in live],
                    retractions=[{"target": r["id"], "by": retracted[r["id"]]}
                                 for r in claims if r["id"] in retracted])
    first, last = endpoint(before), endpoint(after)
    return dict(endpoint_delta(first, last),
                window=[r["id"] for r in sorted(relevant,key=lambda r: (r["recorded"],r["id"]))
                        if before < r["recorded"] <= after],
                winner_interval=next(([r["start"], r["end"]] for r in relevant
                                      if r["id"] == last["witness"]), None))


def run():
    fixture = load(FIXTURE.read_bytes())
    indexed = {(q["effective"],q["recorded"]): q for q in fixture["checks"] if q["subject"] == SUBJECT}
    original = fixture["events"]
    intervals = {r["id"]:[r["start"],r["end"]] for r in original if r["kind"]=="assert"}
    rows = []
    for distractors in (0, 32, 512):
        data = original + [
            dict(kind="assert",id=f"d{i}",subject=f"irrelevant-{i}",start=0,end=None,
                 recorded=2,state="PRESENT") for i in range(distractors)
        ]
        source = dict(schema=EVENTS_SCHEMA,events=data)
        stats = {name:dict(bytes=[],correct=0,unanswered=0,wrong=0) for name in
                 ("whole_journal","scoped_journal","scoped_transfer","endpoint_pair","continuity_diff")}
        for when,before,after,window in CASES:
            meta = dict(subject=SUBJECT,effective=when,before=before,after=after)
            first,last = indexed[(when,before)],indexed[(when,after)]
            gold = dict(endpoint_delta(first,last),window=list(window),
                        winner_interval=intervals[last["witness"]])
            small = scoped(data,when,after)
            packet = dict(prepare(source,SUBJECT,when,after),before=before)
            endpoints = [replay(source,SUBJECT,when,cutoff)["result"] for cutoff in (before,after)]
            delta = compare(source,SUBJECT,when,before,after)
            delta_answer = dict(
                endpoints=[[delta[x]["state"],delta[x]["witness"]] for x in ("before","after")],
                added=delta["evidence_added"], removed=delta["evidence_removed"],
                retractions=delta["new_retractions"], window=[v["id"] for v in delta["window_events"]],
            )
            variants = (
                ("whole_journal",dict(meta,data=source),from_journal(data,when,before,after)),
                ("scoped_journal",dict(meta,data=dict(schema=EVENTS_SCHEMA,events=small)),from_journal(small,when,before,after)),
                ("scoped_transfer",packet,from_journal(packet["data"]["events"],when,before,after)),
                ("endpoint_pair",dict(meta,data=endpoints),endpoint_delta(*endpoints)),
                ("continuity_diff",delta,delta_answer),
            )
            for name,payload,answer in variants:
                score=stats[name]
                score["bytes"].append(len(canonical(payload)))
                for key in KEYS:
                    label="unanswered" if key not in answer else "correct" if answer[key]==gold[key] else "wrong"
                    score[label]+=1
        for score in stats.values():
            score["median_bytes"]=median(score["bytes"])
        rows.append(dict(distractors=distractors,results=stats))
    return dict(cases=len(CASES),questions_per_case=len(KEYS),rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
