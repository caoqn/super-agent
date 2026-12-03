#!/usr/bin/env python3
"""Check or apply the benchmark bridge to the pinned external DSH checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, help="External dsh-superagent-prototype Git checkout")
    parser.add_argument("--check", action="store_true", help="Validate without modifying the checkout")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    lock = json.loads((here / "bridge-lock.json").read_text())
    patch = here / lock["patch"]
    if hashlib.sha256(patch.read_bytes()).hexdigest() != lock["sha256"]:
        parser.error("Patch checksum differs from bridge-lock.json")
    root = args.upstream.expanduser().resolve()

    def git(*command):
        return subprocess.run(["git", "-C", str(root), *command], capture_output=True, text=True)

    head = git("rev-parse", "HEAD")
    if head.returncode or head.stdout.strip() != lock["upstream_commit"]:
        parser.error("Use a Git checkout at upstream commit " + lock["upstream_commit"])
    if git("apply", "--reverse", "--check", str(patch)).returncode == 0:
        print("Benchmark bridge is already applied; no changes made.")
        return
    # Never overwrite existing tracked edits or apply half of a patch.
    if git("diff", "--quiet").returncode or git("diff", "--cached", "--quiet").returncode:
        parser.error("Upstream has tracked edits; use a clean checkout before applying the bridge")
    checked = git("apply", "--check", str(patch))
    if checked.returncode:
        parser.error("Patch cannot be applied:\n" + checked.stderr)
    if args.check:
        print("Pinned revision and patch checksum verified; patch can be applied.")
        return
    applied = git("apply", str(patch))
    if applied.returncode:
        parser.error("Patch application failed:\n" + applied.stderr)
    print("Benchmark bridge applied. Install dependencies and build in the external checkout.")


if __name__ == "__main__":
    main()
