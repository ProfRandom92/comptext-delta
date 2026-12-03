"""CTD-CTX-004: coherence of selected synthetic evidence, not authenticity."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import digest

FIXTURES = ROOT / "examples"
POLICY_PIN = "968c3ab8e2deba19b10f97f02da80481bb7c1240962bfc35122558457318f853"


@dataclass(frozen=True)
class CopyKey:
    scope: str
    copy: str
    revision: int


def strict_key(value):
    if (type(value) is not dict or set(value) != {"scope", "copy", "revision"}
            or any(type(value[f]) is not str or re.fullmatch(r"[a-zA-Z0-9-]{1,32}", value[f]) is None
                   for f in ("scope", "copy"))
            or type(value["revision"]) is not int or not 1 <= value["revision"] <= 2**31 - 1):
        raise ValueError("invalid copy key")
    return CopyKey(**value)


def trial_source(spec, case):
    doc = json.loads((FIXTURES / "context-restore-source.json").read_bytes())
    # Remove the previous lab's unrelated digest correction. Add exactly one
    # positive replacement when requested, preserving identical pre/post source.
    doc["journal"]["events"] = [row for row in doc["journal"]["events"]
                                 if row["id"] not in {"veto", "clear-veto"}]
    del doc["notes"]["veto"]
    doc["notes"]["m17"] = json.dumps(case["manifest"], sort_keys=True)
    doc["notes"]["d17"] = json.dumps(case["digest"], sort_keys=True)
    if case["correction"] is not None:
        doc["journal"]["events"].append(
            dict(id="d17-corrected", subject="copper:digest", kind="assert",
                 start=0, end=None, state="PRESENT", recorded=spec["correction_recorded"]))
        doc["notes"]["d17-corrected"] = json.dumps(case["correction"], sort_keys=True)
    return doc


def classify(a, b):
    try:
        left, right = strict_key(a), strict_key(b)
    except ValueError:
        return "invalid", "invalid"
    # Same validated data for both arms. Only comparison representation differs.
    keyed = (left.scope, left.copy, left.revision) == (right.scope, right.copy, right.revision)
    return ("coherent" if left == right else "mismatch", "coherent" if keyed else "mismatch")


def run():
    spec = json.loads((FIXTURES / "context-copy-coherence-design.json").read_bytes())
    contract = json.loads((FIXTURES / "context-restore-verify-r1.json").read_bytes())
    rows, pins = [], {}
    for case in spec["cases"]:
        source = trial_source(spec, case)
        pin = digest(source)  # sealed synthetic fixture; not a trust bootstrap
        brief = compile_brief(source, contract, spec["effective"], case["recorded"],
                              source_sha256=pin, contract_sha256=POLICY_PIN)
        if brief["status"] != "ready" or brief["authorizes_action"] is not False:
            raise RuntimeError(case["id"] + ": unexpected presence/authority status")
        chosen = {row["obligation"]: row for row in brief["context"]}
        if chosen["digest"]["witness"] != ("d17-corrected" if (
                case["correction"] is not None and case["recorded"] >= spec["correction_recorded"])
                else "d17"):
            raise RuntimeError(case["id"] + ": incorrect knowledge cutoff")
        typed, keyed = classify(*(json.loads(chosen[name]["text"]) for name in ("manifest", "digest")))
        if typed != case["expected"] or keyed != case["expected"]:
            raise RuntimeError((case["id"], case["expected"], typed, keyed))
        rows.append(dict(case=case["id"], presence=brief["status"], typed=typed, keyed=keyed))
        pins[case["id"]] = pin
    if len(rows) != spec["expected_presence_ready"] or pins["correction-not-known"] != pins["correction-known"]:
        raise RuntimeError("comparison dataset or fixed-source temporal control drifted")
    print(json.dumps({"cases": rows, "typed_correct": len(rows), "keyed_correct": len(rows),
                      "presence_false_ready": sum(row["typed"] != "coherent" for row in rows),
                      "correction_source_pin": pins["correction-known"]}, sort_keys=True))


if __name__ == "__main__":
    run()
