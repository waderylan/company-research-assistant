"""The optional cache preserves fingerprints and never masks changed inputs."""

import json

import pytest

from src import index_metadata as metadata


@pytest.mark.parametrize("change", [None, "source", "payload", "config", "missing"])
def test_runtime_cache_matches_original_fingerprint_and_falls_back_safely(tmp_path, change):
    config = {"model": "fixed", "tokens": 220}
    documents = [{"document_id": "amd", "company": "AMD", "fiscal_year": 2025, "status": "verified",
                  "extraction": {"text": "Unicode π", "tables": [{"revenue": 42}]},
                  "attempts": ["audit"], "checked_at": "old", "sec_metadata": {"audit": True}}]
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"documents": documents}, indent=2), encoding="utf-8")
    if change != "missing":
        metadata.prepare(tmp_path, config)
    if change == "source":
        documents[0]["extraction"]["tables"][0]["revenue"] = 43
        manifest.write_text(json.dumps({"documents": documents}), encoding="utf-8")
    elif change == "payload":
        (tmp_path / "runtime-signature.json").write_text("{}")
    elif change == "config":
        config = {**config, "tokens": 221}
    result, fingerprint = metadata.read_manifest(tmp_path, config)
    original_signature = {"config": config, "documents": [
        {k: v for k, v in doc.items() if k not in {"attempts", "checked_at", "sec_metadata"}}
        for doc in documents]}
    assert fingerprint == metadata.sha256(json.dumps(original_signature, sort_keys=True).encode())
    assert result[0]["extraction"] == documents[0]["extraction"]
    assert metadata.coverage(result) == {"AMD": [2025]}


def test_document_summary_uses_verified_prepared_counts_and_rejects_stale_index(tmp_path):
    text = b"one two three"
    (tmp_path / "filing.txt").write_bytes(text)
    doc = {"document_id": "amd", "company": "AMD", "fiscal_year": 2025, "form": "10-K", "status": "verified", "extraction": {"text_path": "filing.txt", "text_sha256": metadata.sha256(text)}}
    (tmp_path / "manifest.json").write_text(json.dumps({"documents": [doc]}))
    header = metadata.prepare(tmp_path, {"model": "fixture"})
    active = {"fingerprint": header["fingerprint"], "documents": 1, "chunks": 2}
    (tmp_path / "active.json").write_text(json.dumps(active))
    summary = metadata.document_summary(tmp_path, tmp_path)
    assert summary["words"] == 3 and summary["chunks"] == 2
    assert summary["companies"] == [{"company": "AMD", "years": [2025], "forms": {"10-K": 1}, "documents": 1}]
    (tmp_path / "active.json").write_text(json.dumps({**active, "fingerprint": "old"}))
    with pytest.raises(ValueError, match="differ"):
        metadata.document_summary(tmp_path, tmp_path)
