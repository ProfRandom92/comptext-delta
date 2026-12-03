"""CTD-CTX-006: offline reproducibility of a real CompText wheel."""
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "examples/wheel-byte-repro-design.json"


def cmd(args, cwd, env):
    res = subprocess.run([str(x) for x in args], cwd=cwd,
                         env=env, check=True, capture_output=True, timeout=100)
    return res.stdout


def wheel_review(path):
    with ZipFile(path) as archive:
        members = archive.infolist()
        names = [entry.filename for entry in members]
        if len(set(names)) != len(names) or archive.testzip() is not None:
            raise RuntimeError("unexpected duplicate or invalid wheel entry")
        inner = {name: sha256(archive.read(name)).hexdigest() for name in names}
        timestamps = sorted({entry.date_time for entry in members})
    return {"name": path.name, "sha256": sha256(path.read_bytes()).hexdigest(),
            "member_count": len(inner), "timestamps": timestamps}, inner


def run():
    spec = json.loads(DESIGN.read_bytes())
    for name, pin in spec["pinned_build_tools"].items():
        if version(name) != pin:
            raise RuntimeError("build tool not pinned: " + name)
    env = dict(os.environ, PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
               PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    actual, contents = [], []
    with tempfile.TemporaryDirectory(prefix="delta-wheel-repro-") as directory:
        root = Path(directory)
        for i, epoch in enumerate(spec["epochs"]):
            clone = root / ("clone-" + str(i))
            out = root / ("out-" + str(i))
            cmd(["git", "clone", "--no-checkout", "--no-local", ROOT, clone], root, env)
            cmd(["git", "checkout", "--detach", spec["revision"]], clone, env)
            if (cmd(["git", "rev-parse", "HEAD"], clone, env).decode().strip() != spec["revision"]
                    or cmd(["git", "status", "--porcelain"], clone, env)):
                raise RuntimeError("checkout did not match frozen revision")
            build_env = dict(env, SOURCE_DATE_EPOCH=str(epoch))
            cmd([sys.executable, "-B", "-m", "pip", "wheel", "--no-index",
                 "--no-build-isolation", "--no-deps", "--wheel-dir", out, "."], clone, build_env)
            wheel, = tuple(out.glob("comptext_delta-*.whl"))
            verdict, members = wheel_review(wheel)
            actual.append(verdict)
            contents.append(members)
    first, repeat, later = actual
    checks = {
        "first_pair_same_filename": first["name"] == repeat["name"],
        "first_pair_same_bytes": first["sha256"] == repeat["sha256"],
        "third_same_filename": first["name"] == later["name"],
        "third_same_uncompressed_members": contents[0] == contents[2],
        "third_same_bytes": first["sha256"] == later["sha256"],
    }
    expected = {key: value for key, value in spec["expectations"].items()
                if key != "historical_digest_match"}
    result = {"builds": actual, "checks": checks,
              "historical_digest_match": first["sha256"] == spec["historical_wheel_sha256"],
              "python": sys.version.split()[0]}
    print(json.dumps(result, sort_keys=True))
    if checks != expected:
        raise RuntimeError("measured results differ from frozen expectations")


if __name__ == "__main__":
    run()
