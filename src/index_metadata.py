"""Optional build-time metadata cache; the original manifest remains authoritative."""

import hashlib
import json
from pathlib import Path


def sha256(body):
    return hashlib.sha256(body).hexdigest()


def signature(documents, config):
    return {
        "config": config,
        "documents": [
            {key: value for key, value in doc.items()
             if key not in {"attempts", "checked_at", "sec_metadata"}}
            for doc in documents
        ],
    }


def coverage(documents):
    return {company: sorted({d["fiscal_year"] for d in documents if d["company"] == company})
            for company in sorted({d["company"] for d in documents})}


def verified(body):
    return list({d["document_id"]: d for d in json.loads(body)["documents"]
                 if d["status"] == "verified"}.values())


def read_manifest(corpus, config=None):
    """Use the cache only when both source bytes and canonical payload validate."""
    corpus = Path(corpus)
    body = (corpus / "manifest.json").read_bytes()
    try:
        header = json.loads((corpus / "runtime-metadata.json").read_bytes())
        if header["schema"] == 1 and header["manifest_sha256"] == sha256(body):
            payload = (corpus / "runtime-signature.json").read_bytes()
            if sha256(payload) == header["fingerprint"]:
                cached = json.loads(payload)
                if config is None or cached["config"] == config:
                    return cached["documents"], header["fingerprint"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    documents = verified(body)
    fingerprint = sha256(json.dumps(signature(documents, config), sort_keys=True).encode()) if config is not None else None
    return documents, fingerprint


def prepare(corpus, config):
    """Generate immutable runtime inputs, preserving the existing index fingerprint."""
    corpus = Path(corpus)
    body = (corpus / "manifest.json").read_bytes()
    documents = verified(body)
    payload = json.dumps(signature(documents, config), sort_keys=True).encode()
    header = {"schema": 1, "manifest_sha256": sha256(body), "fingerprint": sha256(payload)}
    (corpus / "runtime-signature.json").write_bytes(payload)
    (corpus / "runtime-metadata.json").write_text(json.dumps(header, sort_keys=True) + "\n", encoding="utf-8")
    return {**header, "payload_bytes": len(payload), "coverage": coverage(documents)}
