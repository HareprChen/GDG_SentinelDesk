"""Persisted, train-only vector index for Stream 3 retrieval (issues #13–15).

The encoder is supplied by the caller. Index files contain JSON and numeric arrays,
never pickled Python objects. Building is explicit; serving never embeds the corpus.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import data
from .interfaces import Precedent, RetrievalResult

SCHEMA_VERSION = 1
SNIPPET_CHARS = 240
MIN_PRECEDENTS = 3


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalized(vectors, rows: int | None = None) -> np.ndarray:
    values = np.asarray(vectors, dtype=np.float32)
    if values.ndim != 2 or not values.shape[1] or (rows is not None and len(values) != rows):
        raise ValueError("encoder returned an invalid embedding shape")
    if not np.isfinite(values).all():
        raise ValueError("embeddings must be finite")
    norms = np.linalg.norm(values, axis=1, keepdims=True)
    if (norms <= 0).any() or not np.isfinite(norms).all():
        raise ValueError("embeddings must have finite, nonzero norms")
    return values / norms


def prepare_records(rows, kb_ids) -> list[dict]:
    """Only subject/body form the search text. Answers supply grounding, not labels."""
    allowed, seen, records = set(kb_ids), set(), []
    for row in rows:
        tid = row.get("ticket_id")
        if not isinstance(tid, str) or not re.fullmatch(r"TKT-\d{5}", tid):
            raise ValueError("invalid ticket id in retrieval corpus")
        if tid not in allowed:
            raise ValueError("retrieval corpus contains a non-kb_train id: " + tid)
        if tid in seen:
            raise ValueError("duplicate retrieval ticket id: " + tid)
        seen.add(tid)
        text = data.ticket_text(row.get("subject"), row.get("body"))
        answer = data.clean(row.get("answer"))
        if text and answer:
            records.append({"ticket_id": tid, "text": text, "answer": answer})
    if not records:
        raise ValueError("kb_train has no tickets with usable text and answers")
    return records


@dataclass
class VectorIndex:
    records: list[dict]
    vectors: np.ndarray
    metadata: dict

    def search(self, query_vector, k: int = 5) -> RetrievalResult:
        k = max(0, min(int(k), 5))
        query = normalized(query_vector, rows=1)
        if query.shape[1] != self.vectors.shape[1]:
            raise ValueError("query embedding dimension differs from saved index")
        # Clamp float rounding at the cosine limits; never rescale model scores.
        scores = np.clip(self.vectors @ query[0], -1.0, 1.0)
        floor = self.metadata["similarity_floor"]
        eligible = [i for i in range(len(scores)) if scores[i] >= floor]
        ranked = sorted(eligible, key=lambda i: (-float(scores[i]), self.records[i]["ticket_id"]))
        results = []
        for i in ranked[:k]:
            row = self.records[i]
            answer = data.clean(row["answer"])
            snippet = " ".join(answer.split())
            if len(snippet) > SNIPPET_CHARS:
                snippet = snippet[:SNIPPET_CHARS - 1].rstrip() + "…"
            results.append(Precedent(row["ticket_id"], float(scores[i]), snippet, answer))
        insufficient = len(results) < MIN_PRECEDENTS
        reason = (f"Only {len(results)} usable precedents meet cosine floor {floor:.3f}; "
                  f"at least {MIN_PRECEDENTS} are required") if insufficient else ""
        return RetrievalResult(results, insufficient, reason)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # One atomic replacement prevents readers from seeing mixed build versions.
        name = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as out:
                name = out.name
                np.savez_compressed(out, vectors=self.vectors,
                                    records=json.dumps(self.records, ensure_ascii=False),
                                    metadata=json.dumps(self.metadata, sort_keys=True))
            os.replace(name, path)
        finally:
            if name and os.path.exists(name):
                os.unlink(name)


def build_index(rows, kb_ids, encoder, *, split_hash: str, source_hash: str,
                model_name: str, model_revision: str, similarity_floor: float) -> VectorIndex:
    if not np.isfinite(similarity_floor) or not 0 <= similarity_floor <= 1:
        raise ValueError("similarity floor must be between zero and one")
    records = prepare_records(rows, kb_ids)
    vectors = normalized(encoder.encode(["passage: " + row["text"] for row in records]),
                         rows=len(records))
    metadata = {"schema_version": SCHEMA_VERSION, "split_hash": split_hash,
                "source_hash": source_hash, "model_name": model_name,
                "model_revision": model_revision, "similarity_floor": similarity_floor,
                "count": len(records), "dimension": vectors.shape[1],
                "input_fields": ["subject", "body"], "query_prefix": "query: ",
                "passage_prefix": "passage: "}
    return VectorIndex(records, vectors, metadata)


def load_index(path: Path, *, kb_ids, split_hash: str, source_hash: str) -> VectorIndex:
    """Reject wrong-split, stale-source, malformed and non-training index artifacts."""
    with np.load(path, allow_pickle=False) as archive:
        if not {"metadata", "records", "vectors"} <= set(archive.files):
            raise ValueError("retrieval index is missing required arrays")
        metadata = json.loads(str(archive["metadata"]))
        records = json.loads(str(archive["records"]))
        vectors = archive["vectors"]
    if not isinstance(metadata, dict) or not isinstance(records, list):
        raise ValueError("invalid retrieval index metadata or records")
    if metadata.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported retrieval index schema; rebuild the index")
    if metadata.get("split_hash") != split_hash or metadata.get("source_hash") != source_hash:
        raise ValueError("retrieval index belongs to different or changed training data; rebuild it")
    # Revalidate saved records, including cleaning, rather than trusting archive metadata.
    if any(not isinstance(row, dict) or set(row) != {"ticket_id", "text", "answer"}
           or not all(isinstance(value, str) for value in row.values()) for row in records):
        raise ValueError("invalid retrieval index record fields")
    prepared = prepare_records((dict(row, body=row["text"]) for row in records), kb_ids)
    if prepared != records:
        raise ValueError("retrieval index contains unclean or unusable records")
    if metadata.get("count") != len(records):
        raise ValueError("retrieval index record count mismatch")
    normalized(vectors, rows=len(records))
    if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5):
        raise ValueError("saved retrieval vectors are not normalized")
    if metadata.get("dimension") != vectors.shape[1]:
        raise ValueError("retrieval index dimension mismatch")
    floor = metadata.get("similarity_floor")
    if not isinstance(floor, (int, float)) or not np.isfinite(floor) or not 0 <= floor <= 1:
        raise ValueError("invalid retrieval similarity floor")
    if not metadata.get("model_name") or not metadata.get("model_revision"):
        raise ValueError("retrieval index is missing encoder identity")
    return VectorIndex(records, vectors, metadata)
