"""Offline, fixed-snapshot runner for the real project resume pilot."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISION = "f3928ad5660a437dd741a27dab5a6dc2e8ad68f4"
SOURCE_PIN = "e5e17ffe9fa08280a96ecad46e0d1f0aa1c30fc15a871c3d86e6a6e0128c4b14"
CONTRACT_PINS = {
    "build": "1db700aa470bf7f301a048d5e1333572ab1bd1ac0d0070cb8a6bee92f973a3f9",
    "context": "5d898ca1f06cafcf46d57588a366bbb7fd65d9897b8499938da68435616b671e",
    "mcp": "999e7e1c616cd5531ad18820fd816bff6f9dc2ccd3ffb1240def753941b919a6",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=tuple(CONTRACT_PINS))
    parser.add_argument("--recorded", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    git = subprocess.run(["git", "merge-base", "--is-ancestor", REVISION, "HEAD"],
                         cwd=ROOT, timeout=5, capture_output=True)
    if git.returncode:
        print("resume snapshot revision is not in this checkout's ancestry", file=sys.stderr)
        return 2
    cmd = [sys.executable, "-B", "-m", "comptext_delta.context_compile",
           str(ROOT / "examples/resume-project-source.json"),
           str(ROOT / f"examples/resume-{args.profile}-contract.json"),
           "--source-sha256", SOURCE_PIN, "--contract-sha256", CONTRACT_PINS[args.profile],
           "--effective", "20261203", "--recorded", str(args.recorded), "--max-bytes", "4096"]
    return subprocess.run(cmd, cwd=ROOT, timeout=15).returncode


if __name__ == "__main__":
    raise SystemExit(main())
