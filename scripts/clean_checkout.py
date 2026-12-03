"""Verify a committed local revision in an isolated clone and fresh venv."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]
PINNED = {"setuptools": "80.9.0", "wheel": "0.45.1"}
ORIGIN = "c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca"
ENV = dict(os.environ, PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
           PYTHONDONTWRITEBYTECODE="1")
ENV.pop("PYTHONPATH",None)
ENV.pop("PYTHONHOME",None)


def run(args, cwd, capture=False, check=True, env=ENV):
    return subprocess.run([str(x) for x in args], cwd=cwd,
                          env=env, check=check, capture_output=capture, timeout=180)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("revision")
    parser.add_argument("--skip-regression", action="store_true", help="CI already ran the suites")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}",args.revision):
        parser.error("use the full Git SHA")
    for package, expected in PINNED.items():
        if version(package) != expected:
            parser.error(f"host build tool must be {package}=={expected}")
    with tempfile.TemporaryDirectory(prefix="delta-clean-checkout-") as working:
        base=Path(working)
        source=base/"source"
        run(["git","clone","--no-local","--no-checkout",ROOT,source],base)
        run(["git","checkout","--detach",args.revision],source)
        actual=run(["git","rev-parse","HEAD"],source,True).stdout.decode("ascii").strip()
        if actual != args.revision or run(["git","status","--porcelain"],source,True).stdout:
            raise RuntimeError("fresh checkout did not match the requested clean revision")
        run([sys.executable,"-B","scripts/repo_guard.py"],source)
        if not args.skip_regression:
            run([sys.executable,"-B","scripts/validate.py","all"],source)
        epoch = run(["git", "show", "-s", "--format=%ct", actual],
                    source, True).stdout.decode("ascii").strip()
        if not re.fullmatch(r"[0-9]{1,10}", epoch) or not 315532800 <= int(epoch) < 4354819200:
            raise RuntimeError("commit timestamp is outside the supported ZIP range")
        build_env = dict(ENV, SOURCE_DATE_EPOCH=epoch)
        run([sys.executable,"-B","-m","pip","wheel","--no-index","--no-build-isolation","--no-deps",
             "--wheel-dir",base/"dist","."],source,env=build_env)
        wheel,=list((base/"dist").glob("comptext_delta-*.whl"))
        target=base/"installed"
        venv.EnvBuilder(with_pip=False).create(target)
        binary=target/("Scripts" if os.name=="nt" else "bin")
        suffix=".exe" if os.name=="nt" else ""
        python=binary/("python"+suffix)
        run([sys.executable,"-m","pip","--python",python,"install","--no-index","--no-deps",wheel],base)
        run([sys.executable,"-m","pip","--python",python,"check"],base)
        sample=source/"examples/museum.json"
        handoff=run([binary/("comptext-delta-handoff"+suffix),sample,"--subject",
                     "museum:meteorite","--effective","13","--through","7"],base,True).stdout
        packet=base/"packet.json"
        packet.write_bytes(handoff)
        result=run([binary/("comptext-delta-receive"+suffix),packet,"--subject",
                    "museum:meteorite","--effective","13","--recorded","7",
                    "--require-origin","--origin-source",sample,"--origin-head",ORIGIN],base,True)
        view=json.loads(result.stdout)
        if not view["origin_verified"] or view["receipt"]["result"]["witness"]!="standard-hours":
            raise RuntimeError("installed E2E did not verify original")
        decide = [binary/("comptext-delta-decide"+suffix),packet,"--subject",
                  "museum:meteorite","--effective","13","--recorded","7","--show-status"]
        verified = run([*decide,"--origin-source",sample,"--origin-head",ORIGIN],base,True)
        if verified.stdout != result.stdout or b"status: origin_verified" not in verified.stderr:
            raise RuntimeError("installed strict command differs from legacy strict receiver")
        series = [binary/("comptext-delta-decide"+suffix),packet,"--subject",
                  "museum:meteorite","--effective","13","--recorded-series","4","7",
                  "--origin-source",sample,"--origin-head",ORIGIN]
        lines = run(series,base,True).stdout.splitlines()
        if len(lines) != 2 or [json.loads(line)["receipt"]["result"]["witness"] for line in lines] != [
                "gallery-service", "standard-hours"]:
            raise RuntimeError("installed strict series output mismatch")
        blocked_series = run([*series[:9],"8",*series[9:]],base,True,check=False)
        if (blocked_series.returncode != 2 or blocked_series.stdout
                or b"newer than packet horizon" not in blocked_series.stderr):
            raise RuntimeError("installed strict series emitted a partial result")
        window = [*decide[:6], "--recorded-window", "2", "7",
                  "--origin-source", sample, "--origin-head", ORIGIN]
        comparison = json.loads(run(window, base, True).stdout)
        change = comparison["continuity"]
        if (comparison["origin_verified"] is not True or comparison["origin_sha256"] != ORIGIN
                or change["change"] != "evidence" or change["state_changed"]
                or [event["id"] for event in change["window_events"]] !=
                ["gallery-service", "cancel-service"]):
            raise RuntimeError("installed strict window missed transient evidence")
        blocked_window = run([*window[:8], "8", *window[9:]],base,True,check=False)
        if (blocked_window.returncode != 2 or blocked_window.stdout
                or b"newer than packet horizon" not in blocked_window.stderr):
            raise RuntimeError("installed strict window accepted stale packet")
        previous = base/"museum.before.json"
        old = json.loads(sample.read_bytes())
        old["events"] = [row for row in old["events"] if row["kind"] != "retract"]
        previous.write_text(json.dumps(old), encoding="utf-8")
        old_pin = "1cd0416ad46c322e5f38d40a279c9bed22f23916c9058deaf0b1428ca0526093"
        compare_sources = [binary/("comptext-delta-compare"+suffix), previous, sample,
                           "--subject", "museum:meteorite", "--effective", "13",
                           "--before", "4", "--after", "7", "--old-sha256", old_pin,
                           "--new-sha256", ORIGIN]
        snapshots = json.loads(run(compare_sources,base,True).stdout)
        if (snapshots["sources_changed"] is not True
                or snapshots["prior_history"] != {"added": [], "removed": [], "modified": []}
                or snapshots["before"]["witness"] != "gallery-service"
                or snapshots["after"]["witness"] != "standard-hours"
                or [event["id"] for event in snapshots["window_events"]] != ["cancel-service"]):
            raise RuntimeError("installed two-source comparison misclassified a later retraction")
        wrong = run([*compare_sources[:-1], old_pin],base,True,check=False)
        if wrong.returncode != 2 or wrong.stdout or b"new source SHA-256 mismatch" not in wrong.stderr:
            raise RuntimeError("installed two-source comparison accepted a wrong new pin")
        build_context = [binary/("comptext-delta-compile-context"+suffix),
                         source/"examples/context-museum-source.json",
                         source/"examples/context-museum-contract.json",
                         "--source-sha256", "3d1a8b871257af195aa310c64797338ae80b770373f99bcfebdac4a005516711",
                         "--contract-sha256", "77db6cfa0816d8e4f10583c5a7592365696711bed8788c8dce4b9c97b06e1e58",
                         "--effective", "10", "--recorded"]
        brief = json.loads(run([*build_context,"4"],base,True).stdout)
        if (brief["authorizes_action"] is not False
                or [row["witness"] for row in brief["context"]] !=
                ["local-map", "route-lift", "opening-note"]):
            raise RuntimeError("installed context compiler did not resolve transitive obligations")
        unavailable = run([*build_context,"5"],base,True,check=False)
        if unavailable.returncode != 3 or json.loads(unavailable.stdout)["context"]:
            raise RuntimeError("installed context compiler released a partial blocked brief")
        over_budget = run([*build_context,"7","--max-bytes","64"],base,True,check=False)
        if over_budget.returncode != 2 or over_budget.stdout:
            raise RuntimeError("installed context compiler released an oversized brief")
        rejected = run(decide,base,True,check=False)
        if rejected.returncode != 2 or rejected.stdout or b"status: rejected" not in rejected.stderr:
            raise RuntimeError("installed strict command accepted missing origin")
        run([binary/("comptext-delta"+suffix),"--help"],base,True)
        print(json.dumps({"build_receipt_schema":"comptext.delta.local-wheel-build.v1",
                          "source_date_epoch":int(epoch),
                          "python_version":sys.version.split()[0],
                          "build_tools":{name:version(name) for name in sorted(PINNED)},
                          "revision":actual,"wheel":wheel.name,
                          "wheel_sha256":sha256(wheel.read_bytes()).hexdigest(),
                          "installed_origin_verified":True,"witness":"standard-hours",
                          "installed_decision_missing_origin_rejected":True,
                          "installed_atomic_series_verified":True,
                          "installed_window_verified":True,
                          "installed_snapshot_comparison_verified":True,
                          "installed_context_compiler_verified":True,
                          "runtime_dependencies":"none"}))


if __name__=="__main__":
    main()
