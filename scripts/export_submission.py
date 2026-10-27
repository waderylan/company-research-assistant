"""Export committed source plus the verified current corpus, without an index or secrets."""
import argparse
import io
import json
import hashlib
import subprocess
import sys
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EXCLUDED_DIRS = {".git", ".codex", ".claude", ".codex-tmp", ".ssh", ".config", "artifacts", "__pycache__", ".venv", "venv", "env", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", "node_modules", ".idea", ".vscode"}
EXCLUDED_FILES = {"AI_TRANSCRIPT.md", ".DS_Store", "Thumbs.db", ".cloud-run-url", "auth.json", "credentials.json", "cookies.txt"}
GENERATED = ("chroma_index", "data/corpus", "data/financials")


def sha(body):
    return hashlib.sha256(body).hexdigest()


def included(path, *, with_runtime_data=False):
    parts = PurePosixPath(path).parts
    if not parts or PurePosixPath(path).is_absolute() or ".." in parts:
        return False
    name = parts[-1]
    if any(p in EXCLUDED_DIRS or p.endswith(".egg-info") for p in parts[:-1]) or name in EXCLUDED_FILES:
        return False
    if name.startswith(".env") and name != ".env.example" or name.endswith((".pyc", ".pyo", ".pem", ".key")):
        return False
    return with_runtime_data or not any(path == g or path.startswith(g + "/") for g in GENERATED)


def tracked_files():
    data = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=ROOT, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar:
            if member.isfile() and included(member.name):
                yield member.name, tar.extractfile(member).read()


def bind_inventory(body, prepared_inventory, committed_inventory):
    """Bind an archive payload to committed bytes, allowing formatting-only differences."""
    manifest = json.loads(body)
    if manifest["inventory_sha256"] != sha(prepared_inventory) or json.loads(prepared_inventory) != json.loads(committed_inventory):
        raise ValueError("Prepared data differs from the committed inventory")
    if prepared_inventory != committed_inventory:
        manifest["inventory_sha256"] = sha(committed_inventory)
        return (json.dumps(manifest, indent=2) + "\n").encode()
    return body


def current_corpus(expected_inventory):
    """Select manifest-referenced files only; old runs/blobs/indexes never enter."""
    from src.research_index import ResearchIndex, CONFIG
    from src.index_metadata import document_summary
    corpus = ROOT / "data/corpus"
    index = ResearchIndex(corpus, ROOT / "chroma_index")
    summary = document_summary(corpus, index.path)
    original_manifest = (corpus / "manifest.json").read_bytes()
    prepared_inventory = (ROOT / "data/source_inventory.json").read_bytes()
    manifest_body = bind_inventory(original_manifest, prepared_inventory, expected_inventory)
    manifest = json.loads(manifest_body)
    if manifest["inventory_sha256"] != sha(expected_inventory):
        raise ValueError("Prepared corpus differs from the committed inventory")
    header = json.loads((corpus / "runtime-metadata.json").read_bytes())
    header["manifest_sha256"] = sha(manifest_body)
    files = {"data/corpus/manifest.json": manifest_body,
             "data/corpus/runtime-metadata.json": json.dumps(header, indent=2).encode()}

    def add(base, relative, expected_hash=None):
        path = (base / relative).resolve()
        if not path.is_relative_to(base.resolve()):
            raise ValueError("Corpus path escapes selected data directory")
        name = path.relative_to(ROOT).as_posix()
        if not included(name, with_runtime_data=True) or "/runs/" in name:
            raise ValueError("Unsafe runtime payload path")
        body = path.read_bytes()
        if expected_hash and sha(body) != expected_hash:
            raise ValueError("Corpus payload checksum mismatch")
        files[name] = body

    for doc in index.documents.values():
        add(corpus, doc["body"]["path"], doc["body"]["sha256"])
        add(corpus, doc["extraction"]["text_path"], doc["extraction"]["text_sha256"])
        add(corpus, doc["extraction"]["details_path"])
        if doc.get("sec_metadata"):
            add(corpus, doc["sec_metadata"]["path"], doc["sec_metadata"]["sha256"])
    financials = ROOT / "data/financials"
    financial_body = bind_inventory((financials / "manifest.json").read_bytes(), prepared_inventory, expected_inventory)
    financial = json.loads(financial_body)
    if financial["inventory_sha256"] != sha(expected_inventory):
        raise ValueError("Financial snapshots differ from the committed inventory")
    files["data/financials/manifest.json"] = financial_body
    for record in financial["snapshots"].values():
        add(financials, record["path"], record["sha256"])
    collection = index.collection()
    records = collection.get(include=["documents", "metadatas"])
    rows = []
    texts = {d["document_id"]: files["data/corpus/" + d["extraction"]["text_path"]].decode("utf-8") for d in index.documents.values()}
    for cid, text, metadata in sorted(zip(records["ids"], records["documents"], records["metadatas"])):
        doc = index.documents[metadata["document_id"]]
        source = texts[doc["document_id"]]
        if source[metadata["start"]:metadata["end"]] != text or metadata["text_sha256"] != doc["extraction"]["text_sha256"]:
            raise ValueError("Active chunk differs from its prepared source")
        rows.append(json.dumps({"chunk_id": cid, "text": text, "metadata": metadata}, sort_keys=True))
    if len(rows) != summary["chunks"]:
        raise ValueError("Active chunk count differs from metadata")
    files["data/corpus/chunks.jsonl"] = ("\n".join(rows) + "\n").encode()
    corpus_record = {"fingerprint": index.fingerprint, "documents": len(index.documents), "chunks": len(rows),
                     "corpus_version": summary["corpus_version"], "config": CONFIG,
                     "inventory_sha256": sha(expected_inventory), "manifest_sha256": sha(manifest_body),
                     "original_local_manifest_sha256": sha(original_manifest),
                     "inventory_serialization": "Archive manifests bind to committed inventory bytes; formatting-only local differences preserve all document identities and the corpus fingerprint",
                     "originals": "Selected current originals, extraction details, SEC identity records and financial snapshots included",
                     "index": "Rebuild locally with scripts/research.py ingest; no embeddings API required"}
    files["data/corpus/archive-corpus.json"] = json.dumps(corpus_record, indent=2).encode()
    return files, corpus_record


def build(output, *, with_runtime_data=False):
    if with_runtime_data:
        raise ValueError("The default export includes selected corpus data; copying an entire runtime/index is unsupported")
    from scripts.release_identity import identity
    checkout = identity(ROOT)
    if checkout["revision_source"] != "git checkout":
        raise ValueError("Export requires this project's Git checkout; deployment and evaluation use the archive's embedded revision")
    revision = checkout["git_revision"]
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, text=True).strip())
    files = dict(tracked_files())
    payload, corpus = current_corpus(files["data/source_inventory.json"])
    files.update(payload)
    manifest = {"schema_version": 2, "git_revision": revision, "revision_source": "git archive HEAD",
                "uncommitted_tracked_changes_excluded": dirty, "with_runtime_data": False,
                "created": datetime.now(timezone.utc).isoformat(timespec="seconds"), "corpus": corpus,
                "file_hashes": {name: sha(body) for name, body in sorted(files.items())},
                "hash_scope": "All payload files except SUBMISSION_REVISION.json itself"}
    files["SUBMISSION_REVISION.json"] = json.dumps(manifest, indent=2).encode()
    manifest["file_count"] = len(files)
    manifest["files"] = sorted(files)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in sorted(files.items()):
            archive.writestr(name, body)
    manifest["archive_sha256"] = sha(output.read_bytes())
    manifest_path = output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest, manifest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/submission.zip")
    parser.add_argument("--with-runtime-data", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    manifest, path = build(args.output, with_runtime_data=args.with_runtime_data)
    print(json.dumps({"archive": str(args.output), "manifest": str(path), "files": manifest["file_count"], "mib": round(args.output.stat().st_size / 1048576, 2), "revision": manifest["git_revision"]}))
    if manifest["uncommitted_tracked_changes_excluded"]:
        print("Uncommitted tracked edits are excluded; finalize and commit the reflection before the submission export.", file=sys.stderr)


if __name__ == "__main__":
    main()
