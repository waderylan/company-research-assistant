"""Build the Brightspace source archive from tracked files only (`git archive HEAD`).

The archive excludes secrets, local state and generated data. README.md documents the
ingest commands that rebuild the corpus and Chroma index. `--with-runtime-data` adds the
prepared corpus, financial snapshots and index for local verification only.

Usage: uv run --locked python scripts/export_submission.py [--output artifacts/submission.zip] [--with-runtime-data]
"""

import argparse
import io
import json
import subprocess
import sys
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {".git", ".codex-tmp", "artifacts", "__pycache__", ".venv", "venv", "env", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", "node_modules", ".idea", ".vscode"}
EXCLUDED_FILES = {"AI_TRANSCRIPT.md", ".DS_Store", "Thumbs.db"}
GENERATED = ("chroma_index", "data/corpus", "data/financials")


def included(path: str, *, with_runtime_data: bool = False) -> bool:
    """Whether a repository-relative POSIX path belongs in the archive."""
    parts = PurePosixPath(path).parts
    name = parts[-1]
    if any(part in EXCLUDED_DIRS or part.endswith(".egg-info") for part in parts[:-1]) or name in EXCLUDED_FILES:
        return False
    if name.startswith(".env") and name != ".env.example":
        return False
    if name.endswith((".pyc", ".pyo", ".pem", ".key")):
        return False
    if not with_runtime_data and any(path == g or path.startswith(g + "/") for g in GENERATED):
        return False
    return True


def tracked_files():
    data = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=ROOT, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar:
            if member.isfile():
                yield member.name, tar.extractfile(member).read()


def runtime_files():
    for base in GENERATED:
        for path in sorted((ROOT / base).rglob("*")):
            relative = path.relative_to(ROOT).as_posix()
            # Collection run logs are not read at run time.
            if path.is_file() and "/runs/" not in relative and included(relative, with_runtime_data=True):
                yield relative, path.read_bytes()


def build(output: Path, *, with_runtime_data: bool):
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip())
    files = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        sources = list(tracked_files()) + (list(runtime_files()) if with_runtime_data else [])
        for name, body in sources:
            if included(name, with_runtime_data=with_runtime_data):
                archive.writestr(name, body)
                files.append(name)
    manifest = {"git_revision": revision, "uncommitted_tracked_changes_excluded": dirty, "with_runtime_data": with_runtime_data,
                "created": datetime.now(timezone.utc).isoformat(timespec="seconds"), "file_count": len(files), "files": sorted(files)}
    manifest_path = output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest, manifest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/submission.zip")
    parser.add_argument("--with-runtime-data", action="store_true", help="also add the prepared corpus, financial snapshots and chroma_index (local verification only)")
    options = parser.parse_args()
    manifest, manifest_path = build(options.output, with_runtime_data=options.with_runtime_data)
    print(f"archive: {options.output}\nmanifest: {manifest_path}\nfiles: {manifest['file_count']}\nsize: {options.output.stat().st_size / 1_048_576:.2f} MiB\nrevision: {manifest['git_revision']}")
    if manifest["uncommitted_tracked_changes_excluded"]:
        print("warning: tracked files have uncommitted changes; the archive holds HEAD", file=sys.stderr)


if __name__ == "__main__":
    main()
