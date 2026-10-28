"""Versioned semantic index over verified, immutable M2 passages."""

from __future__ import annotations

import json
import re
from functools import cached_property
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
from tokenizers import Tokenizer

from src.source_collection import DEFAULT_OUTPUT, ROOT, digest, write_json
from src.index_metadata import read_manifest
from src.retrieval_cache import RetrievalCache

INDEX = ROOT / "chroma_index"
CONFIG = {
    "schema": 1,
    "model": "all-MiniLM-L6-v2",
    "dimensions": 384,
    "artifact_sha256": ONNXMiniLM_L6_V2._MODEL_SHA256,
    "tokens": 220,
    "overlap": 40,
    "distance": "cosine",
}


class LocalEmbedding(ONNXMiniLM_L6_V2):
    """Bound CPU inference threads so embedding does not saturate the host."""

    @cached_property
    def model(self):
        options = self.ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        return self.ort.InferenceSession(
            str(self.DOWNLOAD_PATH / self.EXTRACTED_FOLDER_NAME / "model.onnx"),
            providers=["CPUExecutionProvider"],
            sess_options=options,
        )


def chunks(text, document, tokenizer):
    """Keep exact character offsets; never cross a page or selected section boundary."""
    sections = {
        name: section
        for name, section in document["extraction"].get("sections", {}).items()
        if "start" in section and "end" in section
    }
    pages = document["extraction"].get("pages", [])
    boundaries = {0, len(text)}
    boundaries.update(p[k] for p in pages for k in ("start", "end"))
    boundaries.update(s[k] for s in sections.values() if s for k in ("start", "end"))
    ordered = sorted(boundaries)
    for left, right in zip(ordered, ordered[1:]):
        offsets = tokenizer.encode(text[left:right], add_special_tokens=False).offsets
        for i in range(0, len(offsets), CONFIG["tokens"] - CONFIG["overlap"]):
            batch = offsets[i : i + CONFIG["tokens"]]
            start, end = left + batch[0][0], left + batch[-1][1]
            passage = text[start:end]
            if not passage.strip():
                continue
            section = next(
                (
                    name
                    for name, s in sections.items()
                    if s and s["start"] <= start < s["end"]
                ),
                "other",
            )
            page = next((p["page"] for p in pages if p["start"] <= start < p["end"]), 0)
            metadata = {
                key: document[key]
                for key in (
                    "document_id",
                    "company",
                    "fiscal_year",
                    "kind",
                    "period_end",
                    "version",
                    "canonical_url",
                )
            }
            metadata["form"] = document.get("form") or "Earnings release"
            metadata.update(
                start=start,
                end=end,
                page=page,
                section=section,
                text_sha256=document["extraction"]["text_sha256"],
            )
            chunk_id = digest(
                f"{metadata['document_id']}:{metadata['text_sha256']}:{start}:{end}".encode()
            )
            yield chunk_id, passage, metadata
            if i + CONFIG["tokens"] >= len(offsets):
                break


class ResearchIndex:
    @cached_property
    def query_vectors(self):
        return RetrievalCache(256)

    @cached_property
    def search_results(self):
        return RetrievalCache(128)

    def __init__(self, corpus: Path = DEFAULT_OUTPUT, index: Path = INDEX):
        self.corpus, self.path = corpus, index
        documents, self.fingerprint = read_manifest(corpus, CONFIG)
        self.documents = {d["document_id"]: d for d in documents}
        self.client = chromadb.PersistentClient(
            path=str(index), settings=Settings(anonymized_telemetry=False)
        )
        self.embedding = LocalEmbedding(preferred_providers=["CPUExecutionProvider"])

    def text(self, doc):
        path = (self.corpus / doc["extraction"]["text_path"]).resolve()
        if not path.is_relative_to(self.corpus.resolve()):
            raise ValueError("Prepared source path escapes corpus")
        body = path.read_bytes()
        if digest(body) != doc["extraction"]["text_sha256"]:
            raise ValueError(f"Prepared text checksum mismatch: {doc['document_id']}")
        return body.decode("utf-8")

    def collection(self):
        active = json.loads((self.path / "active.json").read_text(encoding="utf-8"))
        if active["fingerprint"] != self.fingerprint:
            raise ValueError(
                "Corpus/settings changed; run research.py ingest before querying."
            )
        return self.client.get_collection(active["collection"], embedding_function=None)

    def ingest(self):
        self.embedding(["Initialize local embedding model"])
        tokenizer = Tokenizer.from_str(self.embedding.tokenizer.to_str())
        tokenizer.no_truncation()
        tokenizer.no_padding()
        name = "filings-" + self.fingerprint[:24]
        collection = self.client.get_or_create_collection(
            name, embedding_function=None, configuration={"hnsw": {"space": "cosine"}}
        )
        total = 0
        for doc in self.documents.values():
            rows = list(chunks(self.text(doc), doc, tokenizer))
            for offset in range(0, len(rows), 128):
                batch = rows[offset : offset + 128]
                present = set(
                    collection.get(ids=[r[0] for r in batch], include=[])["ids"]
                )
                batch = [row for row in batch if row[0] not in present]
                if not batch:
                    continue
                ids, passages, metadata = map(list, zip(*batch))
                collection.upsert(
                    ids=ids,
                    documents=passages,
                    metadatas=metadata,
                    embeddings=self.embedding(passages),
                )
            total += len(rows)
            print(
                f"{doc['document_id']}: {len(rows)} chunks ({total} total)", flush=True
            )
        result = {
            "fingerprint": self.fingerprint,
            "collection": name,
            "documents": len(self.documents),
            "chunks": total,
            "config": CONFIG,
        }
        if collection.count() != total:
            raise ValueError("Index count differs from prepared chunk count")
        write_json(self.path / "active.json", result)
        return result

    def coverage(self):
        return {
            company: sorted(
                {
                    d["fiscal_year"]
                    for d in self.documents.values()
                    if d["company"] == company
                }
            )
            for company in sorted({d["company"] for d in self.documents.values()})
        }

    def search(
        self,
        query: str,
        companies: list[str],
        years: list[int],
        *,
        section=None,
        version=None,
        form=None,
        document_ids=None,
        k=6,
    ):
        if not companies or not years or not 1 <= k <= 12:
            raise ValueError("Specify companies, fiscal years, and k between 1 and 12")
        if document_ids is not None and not document_ids:
            return []
        filters = [{"company": {"$in": companies}}, {"fiscal_year": {"$in": years}}]
        if document_ids is not None:
            filters.append({"document_id": {"$in": document_ids}})
        for name, value in (("section", section), ("version", version), ("form", form)):
            if value:
                filters.append({name: value})
        # Validate active.json even on a hit; cached rows never hide a stale index.
        collection = self.collection()
        where = json.dumps(filters, sort_keys=True)
        key = (self.fingerprint, collection.name, query, where, k)
        found = self.search_results.get(key, lambda: collection.query(
            query_embeddings=self.query_vectors.get((self.fingerprint, query), lambda: self.embedding([query])),
            n_results=k,
            where={"$and": filters},
            include=["documents", "metadatas", "distances"],
        ))
        return [
            {"chunk_id": cid, "text": text, **metadata, "distance": distance}
            for cid, text, metadata, distance in zip(
                found["ids"][0],
                found["documents"][0],
                found["metadatas"][0],
                found["distances"][0],
            )
        ]

    def find_text(self, phrase, companies, years, *, form=None, version=None, document_ids=None, k=6):
        """Literal-label navigation alongside semantic retrieval, over scoped chunks.

        Results keep existing chunk IDs/hashes. No numbers are extracted or derived;
        the model receives the immutable passage and its table context as evidence.
        """
        if not companies or not years or not 1 <= k <= 12 or not isinstance(phrase, str) or not 3 <= len(phrase.strip()) <= 160:
            raise ValueError("Specify a 3–160 character phrase, company/year scope and k between 1 and 12")
        if document_ids is not None and not document_ids:
            return []
        filters = [{"company": {"$in": companies}}, {"fiscal_year": {"$in": years}}]
        if document_ids is not None:
            filters.append({"document_id": {"$in": document_ids}})
        for name, value in (("form", form), ("version", version)):
            if value:
                filters.append({name: value})
        rows = self.collection().get(where={"$and": filters}, include=["documents", "metadatas"])
        normalized = " ".join(phrase.casefold().split())
        found = []
        for cid, text, metadata in zip(rows["ids"], rows["documents"], rows["metadatas"]):
            match = re.search(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)", " ".join(text.casefold().split()))
            if match:
                labels = [" ".join(line.split("|")[0].casefold().split()) for line in text.splitlines() if "|" in line]
                row_rank = 0 if normalized in labels else 1 if any(normalized in label for label in labels) else 2
                found.append((metadata.get("form") != "10-K", row_rank, metadata["document_id"], metadata["start"], cid))
        # Document order and offsets make repeated lookups stable, independent of
        # Chroma's storage order. Overlapping chunks preserve their own identities.
        return [self.inspect(cid) for _, _, _, _, cid in sorted(found)[:k]]

    def inspect(self, chunk_id):
        result = self.collection().get(
            ids=[chunk_id], include=["metadatas", "documents"]
        )
        if not result["ids"]:
            raise KeyError("Passage unavailable in the active index")
        metadata = result["metadatas"][0]
        text = self.text(self.documents[metadata["document_id"]])
        if text[metadata["start"] : metadata["end"]] != result["documents"][0]:
            raise ValueError("Indexed passage differs from original prepared text")
        left, right = (
            max(0, metadata["start"] - 500),
            min(len(text), metadata["end"] + 500),
        )
        # HTML tables span several embedding chunks. Preserve their column dates,
        # units and row labels together instead of presenting a neighboring value.
        # PDF/prose and oversized tables retain the bounded ordinary context.
        line_start = text.rfind("\n", 0, metadata["start"]) + 1
        line_end = text.find("\n", line_start)
        line_end = len(text) if line_end < 0 else line_end
        if "|" in text[line_start:line_end]:
            table_left, table_right = line_start, line_end
            while table_left > 0 and table_right - table_left <= 12000:
                previous = text.rfind("\n", 0, table_left - 1) + 1
                if "|" not in text[previous:table_left]:
                    break
                table_left = previous
            while table_right < len(text) and table_right - table_left <= 12000:
                following = text.find("\n", table_right + 1)
                following = len(text) if following < 0 else following
                if "|" not in text[table_right + 1:following]:
                    break
                table_right = following
            if table_right - table_left <= 12000:
                left, right = min(left, table_left), max(right, table_right)
        document = self.documents[metadata["document_id"]]
        return {
            "chunk_id": chunk_id,
            **metadata,
            "text": result["documents"][0],
            "context": text[left:right],
            "context_start": left,
            "retrieval_url": document["body"]["retrieval_url"],
            "original_url": f"/api/originals/{metadata['document_id']}",
            **{
                key: document.get(key)
                for key in (
                    "fiscal_start",
                    "fiscal_end",
                    "amends_document_id",
                    "risk_context_note",
                )
            },
        }
