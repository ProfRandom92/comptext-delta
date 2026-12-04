"""Run offline checkout validation without additional packages."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NODE_TESTS = (
    "tests/dashboard-receipts.test.mjs",
    "tests/handoff-gate.test.mjs",
    "tests/receipt-parity.test.mjs",
    "tests/receipt-v2-parity.test.mjs",
)
MUSEUM_SOURCE = ROOT / "examples" / "museum.json"
# Published with the fixture; deliberately not copied from the packet under test.
ORIGIN = "c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca"
SUBJECT = "museum:meteorite"


def invoke(*args, capture=False, environment=None):
    return subprocess.run(
        args, cwd=ROOT, timeout=180, env=environment, capture_output=capture,
    )


def python_tests():
    return invoke(sys.executable, "-I", "-S", "-B", str(ROOT / "scripts" / "run_python_tests.py")).returncode


def node_tests():
    return invoke("node", "--test", *NODE_TESTS,
                  environment={**os.environ, "PYTHON": sys.executable}).returncode


def message(process):
    return process.stderr.decode("utf-8", errors="replace").strip()


def require(condition, description):
    if not condition:
        raise ValueError(description)


def handoff_e2e():
    with tempfile.TemporaryDirectory(prefix="comptext-delta-validation-") as temp:
        packet = Path(temp) / "museum.packet.json"
        sent = invoke(sys.executable, "-B", "-m", "comptext_delta.handoff", str(MUSEUM_SOURCE),
                      "--subject", SUBJECT, "--effective", "13", "--through", "7", capture=True)
        require(sent.returncode == 0, "packet generation failed: " + message(sent))
        projected = json.loads(sent.stdout)
        require(len(projected["data"]["events"]) < len(json.loads(MUSEUM_SOURCE.read_bytes())["events"]),
                "packet failed to narrow the source")
        packet.write_bytes(sent.stdout)
        command = (sys.executable, "-B", "-m", "comptext_delta.receive", str(packet),
                   "--subject", SUBJECT, "--effective", "13", "--require-origin")
        origin = ("--origin-source", str(MUSEUM_SOURCE), "--origin-head", ORIGIN)
        for day, state, witness in ((4, "ABSENT", "gallery-service"),
                                    (7, "PRESENT", "standard-hours")):
            got = invoke(*command, "--recorded", str(day), *origin, capture=True)
            require(got.returncode == 0, "origin check failed: " + message(got))
            response = json.loads(got.stdout)
            require(response["origin_verified"] is True, "receiver did not verify origin")
            data = response["receipt"]["result"]
            require((data["state"], data["witness"]) == (state, witness),
                    "wrong reconstructed state at cutoff " + str(day))
        for args, reason in (
            (("--recorded", "7"), b"origin verification is required"),
            (("--recorded", "8", *origin), b"newer"),
            (("--recorded", "7", "--origin-source", str(MUSEUM_SOURCE), "--origin-head", "0" * 64),
             b"hash mismatch"),
        ):
            rejected = invoke(*command, *args, capture=True)
            require(rejected.returncode == 2 and not rejected.stdout and reason in rejected.stderr,
                    "receiver did not fail closed: " + message(rejected))
    print("Museum handoff E2E: two verified states; three fail-closed cases.", flush=True)
    return 0


PHASES = {"python": python_tests, "node": node_tests, "e2e": handoff_e2e}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", nargs="?", choices=("all", *PHASES), default="all")
    args = parser.parse_args()
    phases = list(PHASES) if args.phase == "all" else [args.phase]
    failed = []
    for name in phases:
        print("== " + name + " ==", flush=True)
        try:
            if PHASES[name]():
                failed.append(name)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as err:
            print(f"{name}: {err}", file=sys.stderr, flush=True)
            failed.append(name)
    if failed:
        print("Failed: " + ", ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
