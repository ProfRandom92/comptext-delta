"""CTD-CTX-005: verify actual fixture file bytes against an operator pin."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comptext_delta.context_compile import compile_brief
from comptext_delta.contracts import digest

EXAMPLES = ROOT / "examples"
SOURCE_PIN = "112621852518b26c793f05d9a4f12edf5cf9d1f6296d6e654fb9239d4e84a0ec"
POLICY_PIN = "968c3ab8e2deba19b10f97f02da80481bb7c1240962bfc35122558457318f853"
ABC_PIN = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def read_fixture(name):
    return json.loads((EXAMPLES / name).read_bytes())


def verify(brief, label, file, binding, trusted_pin):
    if digest(binding) != trusted_pin:
        return "binding-untrusted"
    if (binding["source"] != brief["source_sha256"]
            or binding["contract"] != brief["contract_sha256"]
            or binding["effective"] != brief["effective"]):
        return "snapshot-mismatch"
    if binding["recorded"] != brief["recorded"]:
        return "stale-binding"
    if brief["status"] != "ready":
        return "unready-brief"
    if label != binding["label"]:
        return "label-mismatch"
    witnesses = {row["obligation"]: row["witness"] for row in brief["context"]}
    if witnesses.get("digest") not in binding["by-witness"]:
        return "missing-binding"
    expected = binding["by-witness"][witnesses["digest"]]
    try:
        # The test harness owns this path; nothing in the evidence picks a path.
        with file.open("rb") as stream:
            data = stream.read(1025)
    except FileNotFoundError:
        return "missing-file"
    if len(data) > 1024 or sha256(data).hexdigest() != expected:
        return "byte-mismatch"
    return "verified"


def run():
    spec = read_fixture("context-artifact-byte-design.json")
    source = read_fixture("context-restore-source.json")
    contract = read_fixture("context-restore-verify-r1.json")
    label = {k: spec[k] for k in ("scope", "copy", "revision")}
    reference = {
        "source": SOURCE_PIN, "contract": POLICY_PIN,
        "recorded": spec["recorded"], "effective": spec["effective"],
        "label": label, "by-witness": {"d17": ABC_PIN},
    }
    # The fixture evaluator supplies reference hashes independently of observed
    # bytes. For missing/incorrect trusted bindings, provision the requested
    # reference variant before evaluating the candidate.
    brief = compile_brief(source, contract, spec["effective"], spec["recorded"],
                          source_sha256=SOURCE_PIN, contract_sha256=POLICY_PIN)
    if brief["status"] != "ready" or brief["authorizes_action"] is not False:
        raise RuntimeError("unexpected brief trust status")
    results = []
    with TemporaryDirectory(prefix="delta-synthetic-") as directory:
        for i, case in enumerate(spec["cases"]):
            observed = Path(directory) / f"case-{i}.txt"
            if case["artifact"] is not None:
                observed.write_bytes(case["artifact"].encode("ascii"))
            presented = dict(label)
            approved = deepcopy(reference)
            change = case["change"]
            if change == "missing":
                approved["by-witness"] = {}
            elif change == "source":
                approved["source"] = "0" * 64
            elif change == "stale":
                approved["recorded"] -= 1
            elif change == "label":
                presented["copy"] = "C18"
            elif change not in {"none", "rewrite"}:
                raise RuntimeError("unknown fixture override")
            pin = digest(approved)
            offered = deepcopy(approved)
            if change == "rewrite":
                offered["by-witness"]["d17"] = sha256(observed.read_bytes()).hexdigest()
            result = verify(brief, presented, observed, offered, pin)
            if result != case["expected"]:
                raise RuntimeError((case["name"], case["expected"], result))
            results.append((case["name"], result, presented == label))
    print(json.dumps({"cases": results, "correct": len(results),
                      "label_only_false_accepts": sum(ok and result != "verified"
                                                     for _, result, ok in results)}, sort_keys=True))


if __name__ == "__main__":
    run()
