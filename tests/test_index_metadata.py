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
