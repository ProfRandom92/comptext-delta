"""Run a synthetic museum brief through the actual CLI and a deterministic reader."""
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/context-museum-source.json"
CONTRACT = ROOT / "examples/context-museum-contract.json"
SOURCE_PIN = "3d1a8b871257af195aa310c64797338ae80b770373f99bcfebdac4a005516711"
CONTRACT_PIN = "77db6cfa0816d8e4f10583c5a7592365696711bed8788c8dce4b9c97b06e1e58"
GOLD = {"opening-note", "route-lift", "local-map"}


def main():
    all_source = json.loads(SOURCE.read_bytes())
    # Same time, not a straw-man "latest state" baseline. At the demo's first
    # cutoff there are no applicable retractions or competing visible versions.
    visible = {event["id"]: all_source["notes"][event["id"]]
               for event in all_source["journal"]["events"]
               if event["kind"] == "assert" and event["recorded"] <= 4}
    terms = set(re.findall(r"\w+", "museum opening visitor brief".casefold()))
    lexical = sorted(visible, key=lambda i: (-len(terms & set(re.findall(r"\w+", visible[i].casefold()))), i))[:3]
    cmd = [sys.executable, "-B", "-m", "comptext_delta.context_compile",
           str(SOURCE), str(CONTRACT), "--source-sha256", SOURCE_PIN,
           "--contract-sha256", CONTRACT_PIN, "--effective", "10"]
    gates = {4: 0, 5: 3, 7: 0}
    successes = {}
    for cutoff, expected in gates.items():
        proc = subprocess.run([*cmd, "--recorded", str(cutoff)], cwd=ROOT, timeout=15, capture_output=True)
        if proc.returncode != expected:
            raise RuntimeError(f"unexpected compile outcome at cutoff {cutoff}: {proc.stderr!r}")
        result = json.loads(proc.stdout)
        if cutoff==5:
            if result["context"] or [b["obligation"] for b in result["blockers"]] != ["route"]:
                raise RuntimeError("blocked brief may not contain operational text")
        else:
            successes[cutoff] = (result, len(proc.stdout))
    result, report_bytes = successes[4]
    # The reader is deliberately not a model: it consumes only ready context.
    selected = {row["witness"] for row in result["context"]}
    if selected != GOLD or result["status"] != "ready" or result["authorizes_action"]:
        raise RuntimeError("incomplete or mislabelled reader input")
    print("# Visitor brief")
    for row in result["context"]:
        print(f"- {row['text']} [{row['witness']}]")
    print(json.dumps({
        "result": "ready -> blocked -> ready",
        "full_visible": {"notes": len(visible), "hits": len(GOLD & visible.keys()),
                         "text_bytes": sum(len(t.encode()) for t in visible.values())},
        "lexical_top3": {"notes": len(lexical), "hits": len(GOLD & set(lexical)),
                         "text_bytes": sum(len(visible[i].encode()) for i in lexical)},
        "compiled": {"notes": len(selected), "hits": len(GOLD & selected),
                     "text_bytes": sum(len(r["text"].encode()) for r in result["context"]),
                     "whole_report_bytes": report_bytes},
        "input_document_bytes": SOURCE.stat().st_size + CONTRACT.stat().st_size,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
