"""Re-run the fixed resume pilot checks and measure material bytes."""
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from comptext_delta.contracts import digest
from comptext_delta.handoff import prepare
from comptext_delta.receive import receive
from resume_delta import SOURCE_PIN

JOURNAL_PIN = "2381edd81aaa5f373f4a64b58fabff694855710012878ab7c385b372a8427117"
EXAMPLES = ROOT / "examples"
EFFECTIVE = 20261203


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def cli(args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, timeout=25,
                          capture_output=True)


def main():
    source = json.loads((EXAMPLES / "resume-project-source.json").read_bytes())
    require(digest(source) == SOURCE_PIN, "unexpected pilot source")
    arms = json.loads((EXAMPLES / "resume-eval-arms.json").read_bytes())
    report = {}
    for task in ("build", "mcp", "context"):
        command = ["scripts/resume_delta.py", task]
        start = time.perf_counter()
        ready = cli(command)
        elapsed = round(time.perf_counter() - start, 3)
        require(ready.returncode == 0, "CLI failed: " + task)
        brief = json.loads(ready.stdout)
        require(brief["authorizes_action"] is False, "authority overclaim")
        require([r["obligation"] for r in brief["context"]] ==
                ["goal", "revision", "tests", "limits", task + "-finding", task + "-next"], "scope")
        require(brief["context"][1]["witness"] == "revision-19", "current revision witness")
        older = cli([*command, "--recorded", "1"])
        require(older.returncode == 3 and not json.loads(older.stdout)["context"], "historical blocker")
        report[task] = {k: len(v.encode("utf-8")) for k, v in arms[task].items()}
        report[task]["C"] = len(ready.stdout.rstrip(b"\n"))
        report[task]["compiler_process_seconds"] = elapsed
    bad = cli(["-m", "comptext_delta.context_compile", "examples/resume-project-source.json",
               "examples/resume-build-contract.json", "--source-sha256", "0"*64,
               "--contract-sha256", "0"*64, "--effective", str(EFFECTIVE), "--recorded", "2"])
    require(bad.returncode == 2 and not bad.stdout, "bad pins returned context")
    journal = source["journal"]
    subject = "delta:revision"
    packet = prepare(journal, subject, EFFECTIVE, 2)
    for cutoff, witness in ((1, "revision-old"), (2, "revision-19")):
        result = receive(packet, subject, EFFECTIVE, cutoff,
                         origin=journal, expected_origin=JOURNAL_PIN)
        require(result["origin_verified"] and result["receipt"]["result"]["witness"] == witness,
                "handoff witness")
    print(json.dumps({"materials": report, "origin_verified_handoff_cutoffs": 2,
                      "early_blocked_profiles": 3, "wrong_pin_no_output": True}, sort_keys=True))


if __name__ == "__main__":
    main()
