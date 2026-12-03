"""Bounded read-only helper for one CTD-DOG-002 agent attempt."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("build", "mcp", "context"))
    parser.add_argument("cutoff", nargs=2, type=int, choices=(1, 2))
    args = parser.parse_args()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, timeout=5).decode().strip()
    rows = []
    for cutoff in args.cutoff:
        start = time.perf_counter()
        proc = subprocess.run([sys.executable, "-B", "scripts/resume_delta.py", args.profile,
                               "--recorded", str(cutoff)], cwd=ROOT, capture_output=True, timeout=10)
        value = json.loads(proc.stdout)
        rows.append(dict(cutoff=cutoff, status=value["status"], code=proc.returncode,
                         context_count=len(value["context"]), authorizes_action=value["authorizes_action"],
                         revision_witness=next((x["witness"] for x in value["context"]
                                                if x["obligation"]=="revision"), None),
                         seconds=round(time.perf_counter()-start,3)))
    print(json.dumps({"checkout":rev, "profile":args.profile,"observations":rows},sort_keys=True))


if __name__ == "__main__":
    main()
