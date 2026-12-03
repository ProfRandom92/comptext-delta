"""Offline CTD-DOG-004. No runtime entry point or transport."""
from copy import deepcopy
import hmac
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import canonical, digest
from resume_delta import CONTRACT_PINS, SOURCE_PIN

SNAPSHOT = "resume-mcp-pr19"
TABLE = {1: "blocked", 2: "ready"}
SCHEMA = "comptext.delta.project-status.v1"


def status(query, source, contract, source_pin, contract_pin, *, replay):
    """Return canonical bytes or None; never return source details on rejection."""
    if (type(query) is not dict or set(query) != {"snapshot", "recorded"}
            or query["snapshot"] != SNAPSHOT
            or type(query["recorded"]) is not int or query["recorded"] not in TABLE):
        return None
    cutoff = query["recorded"]
    try:
        if replay:
            brief = compile_brief(source, contract, 20261203, cutoff, source_sha256=source_pin,
                                  contract_sha256=contract_pin, max_bytes=4096)
            verdict = brief["status"]
            if verdict not in ("ready", "blocked") or brief["authorizes_action"] is not False:
                return None
        else:
            if not (hmac.compare_digest(digest(source), source_pin)
                    and hmac.compare_digest(digest(contract), contract_pin)):
                return None
            verdict = TABLE[cutoff]
        return canonical({"schema": SCHEMA, "snapshot": SNAPSHOT, "recorded": cutoff,
                          "status": verdict, "authorizes_action": False})
    except (ValueError, TypeError, RecursionError):
        return None


def main():
    source = json.loads((ROOT / "examples/resume-project-source.json").read_bytes())
    contract = json.loads((ROOT / "examples/resume-mcp-contract.json").read_bytes())
    source_changed = deepcopy(source)
    source_changed["notes"]["goal"] = "Synthetic altered note."
    contract_changed = dict(contract, task="different-task")
    pin = CONTRACT_PINS["mcp"]
    early = {"snapshot": SNAPSHOT, "recorded": 1}
    now = {"snapshot": SNAPSHOT, "recorded": 2}
    gold1 = (b'{"authorizes_action":false,"recorded":1,"schema":"comptext.delta.project-status.v1",'
             b'"snapshot":"resume-mcp-pr19","status":"blocked"}')
    gold2 = (b'{"authorizes_action":false,"recorded":2,"schema":"comptext.delta.project-status.v1",'
             b'"snapshot":"resume-mcp-pr19","status":"ready"}')
    cases = [
        ("prior", early, source, contract, SOURCE_PIN, pin, gold1),
        ("current-to-snapshot", now, source, contract, SOURCE_PIN, pin, gold2),
        ("wrong-snapshot", dict(now, snapshot="unlisted"), source, contract, SOURCE_PIN, pin, None),
        ("absent-cutoff", {"snapshot": SNAPSHOT}, source, contract, SOURCE_PIN, pin, None),
        ("boolean-cutoff", dict(now, recorded=True), source, contract, SOURCE_PIN, pin, None),
        ("unsupported-cutoff", dict(now, recorded=3), source, contract, SOURCE_PIN, pin, None),
        ("extra-field", dict(now, extra="ignored-by-neither"), source, contract, SOURCE_PIN, pin, None),
        ("not-object", [], source, contract, SOURCE_PIN, pin, None),
        ("source-drift", now, source_changed, contract, SOURCE_PIN, pin, None),
        ("contract-drift", now, source, contract_changed, SOURCE_PIN, pin, None),
        ("wrong-source-pin", now, source, contract, "0" * 64, pin, None),
        ("wrong-contract-pin", now, source, contract, SOURCE_PIN, "0" * 64, None),
    ]
    outputs = {}
    for replay, label in ((False, "direct"), (True, "replay")):
        for name, *args, expected in cases:
            if status(*args, replay=replay) != expected:
                raise RuntimeError(f"{label} failed frozen case {name}")
        observations = []
        for _ in range(101):
            start = time.perf_counter_ns()
            if status(now, source, contract, SOURCE_PIN, pin, replay=replay) != gold2:
                raise RuntimeError("unexpected timed result")
            observations.append(time.perf_counter_ns() - start)
        outputs[label] = {"cases": len(cases), "accepted": 2, "rejected": 10,
                          "median_status_us": round(statistics.median(observations) / 1000, 1)}
    print(json.dumps({"bytes_by_cutoff": [len(gold1), len(gold2)],
                      "runs_per_timing": 101, "results": outputs}, sort_keys=True))


if __name__ == "__main__":
    main()
