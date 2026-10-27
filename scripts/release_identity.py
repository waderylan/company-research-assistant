"""Resolve this checkout/archive only; never inherit a parent repository's revision."""
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def identity(root=ROOT):
    root = Path(root).resolve()
    if (root / ".git").exists():
        try:
            top = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()
            if Path(top).resolve() == root:
                revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()
                return {"git_revision": revision, "revision_source": "git checkout"}
        except (OSError, subprocess.CalledProcessError):
            pass
    manifest = root / "SUBMISSION_REVISION.json"
    if manifest.exists():
        revision = json.loads(manifest.read_text(encoding="utf-8"))["git_revision"]
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("Invalid archive revision")
        return {"git_revision": revision, "revision_source": "submission archive"}
    return {"git_revision": None, "revision_source": "unversioned source"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--short", action="store_true")
    args = parser.parse_args()
    result = identity()
    print((result["git_revision"] or "unversioned-source")[:12] if args.short else json.dumps(result))
