"""Verify byte integrity of the delivered public package; not a full-reproduction certificate."""
import argparse, hashlib, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "MANIFEST.sha256.json"
IGNORE_DIRS = {".git", ".venv", "__pycache__", ".ipynb_checkpoints", "runs", ".vscode", ".pytest_cache"}

def release_files():
    return {p.relative_to(ROOT).as_posix(): p for p in ROOT.rglob("*") if p.is_file() and not any(x in IGNORE_DIRS for x in p.relative_to(ROOT).parts) and p.suffix != ".pyc" and p.name not in {MANIFEST, ".DS_Store", "Thumbs.db"}}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--strict",action="store_true");a=p.parse_args()
    expected=json.loads((ROOT/MANIFEST).read_text())["files"]
    actual=release_files()
    missing=set(expected)-set(actual);extra=set(actual)-set(expected)
    bad=[name for name in expected if name in actual and hashlib.sha256(actual[name].read_bytes()).hexdigest()!=expected[name]]
    if missing or extra or bad:
        raise SystemExit(f"Integrity failure: missing={sorted(missing)}; extra={sorted(extra)}; modified={sorted(bad)}")
    print(f"File integrity verified: {len(expected)} files")
    print("Status: partial reproduction; see docs/RELEASE_CHECKLIST.md")
    if a.strict:
        raise SystemExit("Full reproduction gate not satisfied: simulator equivalence and outstanding R3 evidence remain unverified.")
if __name__=="__main__": main()
