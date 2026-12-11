# PR92::INFINITY::DELTA
"""Offline, opt-in integrity verifier; no identity or authority claim."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re
import sys

SCHEMA = "PR92-DNA/1.0"
HEX = re.compile(r"[0-9a-f]{64}")
SAFE = re.compile(r"[A-Za-z0-9_.-]+")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def asset(root, name):
    parts = name.split("/")
    if not all(SAFE.fullmatch(x) and x not in (".", "..") and not x.endswith(".") for x in parts):
        raise ValueError("unsafe path")
    base = root.resolve(strict=True)
    path = base
    for part in parts:
        path = path / part
        if path.is_symlink() or path.resolve(strict=True) != path:
            raise ValueError("redirected path")
    if not path.is_file():
        raise ValueError("not a file")
    return digest(path.read_bytes())

def manifest(root, names):
    names = list(names)
    if not names or len({n.lower() for n in names}) != len(names):
        raise ValueError("empty or duplicate paths")
    data = {"schema": SCHEMA, "files": {n: asset(root, n) for n in sorted(names)}}
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")

def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out

def verify(root, raw, expected):
    try:
        if not HEX.fullmatch(expected) or not hmac.compare_digest(digest(raw), expected):
            return False
        obj = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(obj, dict) or set(obj) != {"schema", "files"} or obj["schema"] != SCHEMA:
            return False
        files = obj["files"]
        if not isinstance(files, dict) or not files or not all(isinstance(v, str) and HEX.fullmatch(v) for v in files.values()):
            return False
        return hmac.compare_digest(raw, manifest(root, files))
    except (OSError, ValueError, TypeError, RuntimeError):
        return False

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected", required=True)
    args = parser.parse_args()
    try:
        ok = verify(args.root, args.manifest.read_bytes(), args.expected)
    except OSError:
        ok = False
    print("PR92 integrity verified" if ok else "PR92 integrity rejected", file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 2

if __name__ == "__main__":
    raise SystemExit(main())
