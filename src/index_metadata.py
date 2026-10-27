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
    # Build-time only: page metadata never reads full texts or loads embeddings.
    words = {}
    for doc in documents:
        path = doc.get("extraction", {}).get("text_path")
        if path:
            text = (corpus / path).read_bytes()
            if sha256(text) != doc["extraction"]["text_sha256"]:
                raise ValueError("Document summary text checksum mismatch")
            words[doc["document_id"]] = len(text.decode("utf-8").split())
    header["document_words"] = words
    header["corpus_version"] = f"{json.loads(body).get('extractor_version', 'unknown extractor')}; prepared {json.loads(body).get('completed_at', 'date unavailable')}"
    (corpus / "runtime-signature.json").write_bytes(payload)
    (corpus / "runtime-metadata.json").write_text(json.dumps(header, sort_keys=True) + "\n", encoding="utf-8")
    return {**header, "payload_bytes": len(payload), "coverage": coverage(documents)}


def document_summary(corpus, index):
    """Read bounded prepared metadata, even while the research engine starts."""
    corpus, index = Path(corpus), Path(index)
    body = (corpus / "manifest.json").read_bytes()
    documents = verified(body)
    header = json.loads((corpus / "runtime-metadata.json").read_bytes())
    if header["manifest_sha256"] != sha256(body) or set(header.get("document_words", {})) != {d["document_id"] for d in documents}:
        raise ValueError("Document summary needs preparation for the current manifest")
    active = json.loads((index / "active.json").read_bytes())
    if active["fingerprint"] != header["fingerprint"] or active["documents"] != len(documents):
        raise ValueError("Document summary and active index differ")
    companies = []
    for company, years in coverage(documents).items():
        rows = [d for d in documents if d["company"] == company]
        forms = {}
        for d in rows:
            form = d.get("form") or "Earnings release"
            forms[form] = forms.get(form, 0) + 1
        companies.append({"company": company, "years": years, "forms": forms, "documents": len(rows)})
    by_form = {}
    for doc in documents:
        by_form.setdefault(doc.get("form") or "Earnings release", []).append(header["document_words"][doc["document_id"]])
    return {"documents": len(documents), "chunks": active["chunks"], "words": sum(header["document_words"].values()), "word_ranges": {form: {"min": min(values), "max": max(values)} for form, values in by_form.items()}, "companies": companies, "fingerprint": active["fingerprint"], "corpus_version": header["corpus_version"]}
