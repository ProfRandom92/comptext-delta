"""Conservative scan of committed/staged Git blobs; never echoes matched content."""
import argparse
import hashlib
from pathlib import PurePosixPath
import re
import subprocess
import sys

IMAGE = {"branding/master/comptext-delta-compy-infinity.png",
         "branding/banners/github-social-preview.jpg", "branding/banners/readme-hero.jpg"}
MASTER = "branding/master/comptext-delta-compy-infinity.png"
MASTER_SHA = "18b2240cd3e889614dad301eabda794e9c2d365fa476af7dc66272ce23517d41"
SYNTHETIC_RECEIPTS = {"examples/intervals.receipt.json", "examples/synthetic.receipt.json"}
BLOCK_DIR = {".venv", "venv", "node_modules", "__pycache__", "backups", "scratch", "raw_data",
             "private_data", "secrets", "captures", "dist", "build", ".pytest_cache"}
BLOCK_EXT = {".db", ".sqlite", ".sqlite3", ".pem", ".key", ".pfx", ".p12", ".zip",
             ".7z", ".tar", ".gz", ".log", ".safetensors", ".pt", ".onnx",
             ".csv", ".parquet", ".xlsx", ".dcm", ".bak"}
SIGNATURES = (
    ("private-key block", rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    ("GitHub token pattern", rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{35,})"),
    ("model access token pattern", rb"(?:hf_[A-Za-z0-9]{28,}|sk-(?:proj-)?[A-Za-z0-9_-]{35,})"),
    ("cloud key pattern", rb"(?:AKIA|ASIA)[A-Z0-9]{16}"),
    ("Google API key pattern", rb"AIza[0-9A-Za-z_-]{35}"),
    ("secret in HTTP URI", rb"https?://[^/\s:@]+:[^/\s@]+@"),
)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], stderr=subprocess.PIPE)


def entries(index):
    raw = git("ls-files", "-s", "-z") if index else git("ls-tree", "-r", "-z", "HEAD")
    for record in raw.split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        mode, second, third = meta.decode("ascii").split()
        if index and third != "0":
            raise ValueError("unmerged staged index")
        yield mode, second if index else third, name.decode("utf-8")


def path_problem(path):
    item = PurePosixPath(path)
    name = item.name.lower()
    if any(p.lower() in BLOCK_DIR for p in item.parts[:-1]) or item.suffix.lower() in BLOCK_EXT:
        return "blocked artifact path"
    if name == ".env" or name.startswith(".env.") and name != ".env.example":
        return "environment file"
    if name.endswith(".receipt.json") and path not in SYNTHETIC_RECEIPTS:
        return "receipt outside synthetic allowlist"
    return None


MEDIA_KIT_SHA256 = {
    "branding/media-kit-v1/compy-final.webp": "b8259337232f3323cea0b8e2a2e4b5476cebc746551bb7ef23f430845ca28a22",
    "branding/media-kit-v1/readme-motion.gif": "9105cb45786dd6b4eff5b9bf1d30047eed9cf29b761863031db58cd4d1d3eb90",
}


def content_problem(path, blob):
    if path in MEDIA_KIT_SHA256:
        if hashlib.sha256(blob).hexdigest() != MEDIA_KIT_SHA256[path]:
            return "approved media kit checksum mismatch"
        return None
    if path == MASTER and hashlib.sha256(blob).hexdigest() != MASTER_SHA:
        return "original branding master checksum mismatch"
    if path in IMAGE:
        magic = b"\x89PNG\r\n\x1a\n" if path == MASTER else b"\xff\xd8\xff"
        return None if blob.startswith(magic) else "invalid approved image signature"
    try:
        blob.decode("utf-8")
    except UnicodeError:
        return "unexpected binary file"
    if b"\x00" in blob:
        return "unexpected binary file"
    for label, pattern in SIGNATURES:
        if re.search(pattern, blob):
            return label
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", action="store_true", help="scan staged blobs instead of HEAD")
    args = parser.parse_args()
    failures, count = 0, 0
    try:
        for mode, blob, path in entries(args.index):
            count += 1
            problem = path_problem(path)
            if problem is None and mode not in ("100644", "100755"):
                problem = "unsupported Git file mode"
            if problem is None:
                size = int(git("cat-file", "-s", blob))
                problem = ("unexpected blob size" if size > 3_000_000
                           else content_problem(path, git("cat-file", "blob", blob)))
            if problem:
                failures += 1
                print(f"{problem}: {path!r}", file=sys.stderr)
    except (OSError, ValueError, subprocess.SubprocessError):
        print("Repository scan could not complete.", file=sys.stderr)
        return 2
    print(f"Scanned {count} Git blobs; {failures} findings.")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
