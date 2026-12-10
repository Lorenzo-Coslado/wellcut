"""Audit the candidate list and known credential patterns without printing matched values."""
import argparse
from pathlib import Path
import re
import subprocess

SOURCE = Path(__file__).resolve().parents[1]
LIST = SOURCE / "tools/public-files.txt"
FORBIDDEN = re.compile(r"(^|/)(?:\.env(?:\.[^/]*)?|auth\.json|config\.local|sessions?|node_modules|\.git)(?:/|$)|\.(?:bundle|patch|sqlite\d*|jsonl|pem|p12)$|^/|(?:^|/)\.\.(?:/|$)", re.I)
PATTERNS = [
    rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----",
    rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b", rb"\bgithub_pat_[A-Za-z0-9_]{40,}",
    rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b", rb"\bAKIA[0-9A-Z]{16}\b",
    rb"\bxox[baprs]-[A-Za-z0-9-]{15,}",
    rb"/Users/[a-z][A-Za-z0-9_-]+/", rb"/home/[a-z][A-Za-z0-9_-]+/",
]


def scan(content, label):
    if any(re.search(p, content) for p in PATTERNS):
        raise ValueError(f"Sensitive pattern in {label}. Review locally.")


def public_files():
    names = LIST.read_text().splitlines()
    if names != sorted(set(names)) or LIST.relative_to(SOURCE).as_posix() not in names:
        raise ValueError("Check the sorted public source inventory.")
    for name in names:
        p = SOURCE / name
        if FORBIDDEN.search(name) or not p.is_file() or p.resolve() != p:
            raise ValueError(f"Unexpected public source path: {name}")
        scan(p.read_bytes(), name)
    return names


def history():
    def git(*args):
        return subprocess.check_output(["git", "-C", str(SOURCE), *args])
    if Path(git("rev-parse","--show-toplevel").decode().strip()).resolve() != SOURCE:
        raise ValueError("Run --history only in an independent copy of the public repository.")
    tracked = {p.decode() for p in git("ls-files", "-z").split(b"\0") if p}
    if tracked != set(public_files()):
        raise ValueError("Tracked files differ from the approved public inventory.")
    for row in git("rev-list","--objects","--all").splitlines():
        sha, _, name = row.partition(b" ")
        if name and FORBIDDEN.search(name.decode(errors="replace")):
            raise ValueError("Review private filename in history.")
        if git("cat-file","-t",sha).strip() in (b"blob", b"commit", b"tag"):
            scan(git("cat-file","-p",sha), sha.decode()[:12])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    args = parser.parse_args()
    print(f"Checked {len(public_files())} listed source files.")
    if args.history:
        history()
        print("Checked all reachable history objects.")
