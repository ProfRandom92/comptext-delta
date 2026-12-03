"""Evaluate the installed-style CLI on frozen, synthetic restore decisions."""
from collections import Counter
import json
from math import log
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples"
PINS = {
    "export-r1": "086b74ba8fdbe1d2db162de484e5baabdff5b77df5766f1d28483d5d86b884f1",
    "export-r2": "0036fa32657f1ad0eb50c7f0d8012bf91a1fd8714295e4e817bb0507bcfb25a3",
    "source": "112621852518b26c793f05d9a4f12edf5cf9d1f6296d6e654fb9239d4e84a0ec",
    "verify-r1": "968c3ab8e2deba19b10f97f02da80481bb7c1240962bfc35122558457318f853",
    "verify-r2": "ac876cc9885436b7f82a8e94fcde9e40ae004f198de43976ff9843088f177d85"
}


def load(name):
    return json.loads(path(name).read_bytes())


def path(name):
    return FIXTURES / f"context-restore-{name}.json"


def visible(source, effective, recorded):
    """Independent resolver for the prevalidated benchmark inputs only."""
    winners = {}
    events = source["journal"]["events"]
    removed = {e["target"] for e in events if e["kind"] == "retract" and e["recorded"] <= recorded}
    for e in sorted(events, key=lambda row: (row.get("start", -1), row["recorded"])):
        if (e["kind"] == "assert" and e["subject"].startswith("copper:")
                and e["recorded"] <= recorded and e["start"] <= effective
                and (e["end"] is None or effective < e["end"]) and e["id"] not in removed):
            winners[e["subject"].split(":", 1)[1]] = e
    return winners


def flat_decision(fields, winners):
    selected, blockers = [], []
    for field in fields:
        row = winners.get(field)
        if row is None:
            blockers.append((field, "UNKNOWN", None))
        elif row["state"] != "PRESENT":
            blockers.append((field, row["state"], row["id"]))
        else:
            selected.append(row["id"])
    return ([] if blockers else selected), sorted(blockers)


def terms(value):
    return re.findall(r"\w+", value.casefold())


def bm25(query, pool, limit, cap):
    # Fixed k1 and b; index visible eligible text only. No gold/IDs in the query.
    counts = {i: Counter(terms(value)) for i, value in pool.items()}
    avgdl = sum(map(sum, (doc.values() for doc in counts.values()))) / max(1, len(counts))
    k1, b = 1.2, 0.75
    scores = dict.fromkeys(pool, 0.0)
    for term in sorted(set(terms(query))):
        df = sum(term in doc for doc in counts.values())
        idf = log(1 + (len(counts) - df + 0.5) / (df + 0.5))
        for ident, doc in counts.items():
            tf = doc[term]
            if tf:
                norm = 1 - b + b * sum(doc.values()) / avgdl
                scores[ident] += idf * tf * (k1 + 1) / (tf + k1 * norm)
    chosen, used = [], 0
    for ident in sorted(scores, key=lambda i: (-scores[i], i)):
        size = len(pool[ident].encode("utf-8"))
        if scores[ident] > 0 and len(chosen) < limit and used + size <= cap:
            chosen.append(ident)
            used += size
    return chosen


def run_cli(case, source_pin):
    name = case["contract"]
    return subprocess.run(
        [sys.executable, "-B", "-m", "comptext_delta.context_compile",
         str(path("source")), str(path(name)), "--source-sha256", source_pin,
         "--contract-sha256", PINS[name], "--effective", str(case["effective"]),
         "--recorded", str(case["recorded"])],
        cwd=ROOT, timeout=15, capture_output=True,
    )


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    source, design = load("source"), load("design")
    notes = source["notes"]
    rows = []
    for case in design["cases"]:
        name, gold = case["case"], case["witnesses"]
        expected_blockers = sorted(tuple(row) for row in case["blockers"])
        proc = run_cli(case, PINS["source"])
        require(proc.returncode == (3 if expected_blockers else 0), name + " CLI exit")
        require(not proc.stderr, name + " unexpected stderr")
        brief = json.loads(proc.stdout)
        require(brief["authorizes_action"] is False, name + " no authority")
        require(brief["status"] == ("blocked" if expected_blockers else "ready"), name + " status")
        actual = [row["witness"] for row in brief["context"]]
        blockers = sorted((row["obligation"], row["state"], row["witness"]) for row in brief["blockers"])
        require(actual == gold and blockers == expected_blockers, name + " evidence or blocker")
        require(all(row["text"] == notes[row["witness"]] for row in brief["context"]), name + " text")
        require("guest" not in actual, name + " unrelated witness")
        # A deterministic reader outputs read-only prose only for complete input.
        checklist = ["- " + row["text"] for row in brief["context"]] if brief["status"] == "ready" else []
        require(bool(checklist) == bool(gold), name + " read-only consumer")
        winners = visible(source, case["effective"], case["recorded"])
        pool = {row["id"]: notes[row["id"]] for row in winners.values()}
        present = {row["id"] for row in winners.values() if row["state"] == "PRESENT"}
        require(set(actual) <= present, name + " source eligibility")
        profile, rev = case["contract"].split("-")
        baseline = bm25(design["queries"][profile], pool, design["notes_cap"], design["text_byte_cap"])
        flat, flat_blocks = flat_decision(design["flat"][profile], winners)
        maintained, maintained_blocks = flat_decision(
            (design["updated_flat"] if rev == "r2" else design["flat"])[profile], winners)
        require(set(maintained) == set(gold) and len(maintained_blocks) == len(expected_blockers)
                and sorted((state, witness or "") for _, state, witness in maintained_blocks)
                == sorted((state, witness or "") for _, state, witness in expected_blockers),
                name + " maintained flat baseline disagrees")
        def measure(items):
            return sum(len(notes[i].encode("utf-8")) for i in items)

        require(measure(actual) <= design["text_byte_cap"] and len(actual) <= design["notes_cap"],
                name + " benchmark budget")
        rows.append(dict(case=name, checklist=checklist, compiled=actual, blockers=blockers, flat=flat,
                         flat_blockers=flat_blocks,
                         maintained=maintained, maintained_blockers=maintained_blocks,
                         bm25=baseline, bm25_hits=len(set(baseline) & set(gold)),
                         compiled_text_bytes=measure(actual), full_text_bytes=measure(pool),
                         bm25_text_bytes=measure(baseline), report_bytes=len(proc.stdout)))
    wrong = run_cli(design["cases"][0], "0" * 64)
    require(wrong.returncode == 2 and not wrong.stdout and b"SHA-256 mismatch" in wrong.stderr,
            "wrong source pin must emit no brief")
    print(json.dumps({"cases": rows, "wrong_pin": "rejected, empty stdout"}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
