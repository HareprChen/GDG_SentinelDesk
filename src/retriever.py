"""Stream 3: multilingual retrieval over a pre-built, kb_train-only vector index.

Build: python -m src.retriever build
Query: python -m src.retriever query 'Ich kann mich nicht anmelden'
The pipeline's retrieve(text, k=5) contract is unchanged. No fake precedents,
network requests or corpus embedding happen on the serving path.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import json
import os
from pathlib import Path
import threading

from . import data
from .interfaces import RetrievalResult
from .rag_index import build_index, file_hash, load_index

REPO = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO / "artifacts" / "retrieval_index.npz"
MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
# Provisional E5 floor, NOT a calibrated quality bar. Tune on kb_train only.
# E5 cosines cluster high; the gate's legacy 0.35 is not an E5 relevance bar.
SIMILARITY_FLOOR = 0.80
_CACHE = None
_CACHE_KEY = None
_LOCK = threading.RLock()


def index_path() -> Path:
    return Path(os.environ.get("SENTINEL_RAG_INDEX", str(INDEX_PATH))).expanduser().resolve()


def _split_files() -> tuple[Path, ...]:
    return tuple(data.split.PROCESSED_DIR / name for name in
                 ("kb_train.csv", "test.csv", "split_manifest.json"))


def _require_split() -> None:
    if any(not path.is_file() for path in _split_files()):
        raise FileNotFoundError("Frozen split missing; run python -m src.sentineldesk.split first")


class E5Encoder:
    def __init__(self, *, model_name=MODEL_NAME, model_revision=MODEL_REVISION,
                 local_files_only=True):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("Install retrieval dependencies: pip install -r requirements-rag.txt") from exc
        cache = Path(os.environ.get("SENTINEL_RAG_MODEL_CACHE", str(REPO / "artifacts" / "models")))
        self.model = SentenceTransformer(model_name, revision=model_revision,
                                         cache_folder=str(cache), device="cpu",
                                         local_files_only=local_files_only,
                                         trust_remote_code=False)
        self.model.max_seq_length = 512

    def encode(self, texts):
        return self.model.encode(texts, batch_size=32, normalize_embeddings=True,
                                 convert_to_numpy=True, show_progress_bar=False)


def build(path: Path | None = None, *, similarity_floor=SIMILARITY_FLOOR,
          encoder=None) -> dict:
    """Explicit build from the frozen training CSV. Holdout labels/answers are never read."""
    _require_split()
    digest = data.split_hash()
    kb_ids = data.kb_train_ids()
    source = _split_files()[0]
    source_hash = file_hash(source)
    with source.open(encoding="utf-8", newline="") as handle:
        rows = [{key: row.get(key) for key in ("ticket_id", "subject", "body", "answer")}
                for row in csv.DictReader(handle)]
    data.assert_index_ids_subset(row["ticket_id"] for row in rows)
    if encoder is None:
        encoder = E5Encoder(local_files_only=False)
    index = build_index(rows, kb_ids, encoder, split_hash=digest, source_hash=source_hash,
                        model_name=MODEL_NAME, model_revision=MODEL_REVISION,
                        similarity_floor=similarity_floor)
    if data.split_hash() != digest or file_hash(source) != source_hash:
        raise ValueError("training split changed during index build; retry")
    destination = Path(path) if path is not None else index_path()
    index.save(destination)
    clear_cache()
    return dict(index.metadata, path=str(destination))


def clear_cache() -> None:
    global _CACHE, _CACHE_KEY
    with _LOCK:
        _CACHE = _CACHE_KEY = None


def _load():
    global _CACHE, _CACHE_KEY
    path = index_path()
    if not path.is_file():
        raise FileNotFoundError("Retrieval index missing; run python -m src.retriever build")
    _require_split()
    files = (path, *_split_files())
    key = tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size, p.stat().st_ino) for p in files)
    with _LOCK:
        if _CACHE is None or key != _CACHE_KEY:
            index = load_index(path, kb_ids=data.kb_train_ids(), split_hash=data.split_hash(),
                               source_hash=file_hash(_split_files()[0]))
            data.assert_index_ids_subset(row["ticket_id"] for row in index.records)
            if (index.metadata["model_name"], index.metadata["model_revision"]) != (MODEL_NAME, MODEL_REVISION):
                raise ValueError("retrieval index uses an unsupported encoder; rebuild it")
            encoder = E5Encoder(model_name=index.metadata["model_name"],
                                model_revision=index.metadata["model_revision"], local_files_only=True)
            _CACHE, _CACHE_KEY = (index, encoder), key
        return _CACHE


def retrieve(text: str, k: int = 5) -> RetrievalResult:
    """Return up to five cleaned precedents; fewer than three above the floor fires GR3.

    Missing/corrupt/stale artifacts raise; the existing pipeline converts this to GR7.
    Blank input or zero requested results needs no artifact and returns GR3 directly.
    """
    text = data.clean(text)
    k = max(0, min(int(k), 5))
    if not text or k == 0:
        return RetrievalResult([], True, "No close precedent: empty query or zero requested results")
    index, encoder = _load()
    return index.search(encoder.encode(["query: " + text]), k=k)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    builder = commands.add_parser("build", help="Embed kb_train and save the index")
    builder.add_argument("--output", type=Path)
    builder.add_argument("--similarity-floor", type=float, default=SIMILARITY_FLOOR,
                         help="Provisional cosine floor; choose using kb_train only")
    query = commands.add_parser("query", help="Search a pre-built index, entirely locally")
    query.add_argument("text")
    query.add_argument("--k", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        result = (build(args.output, similarity_floor=args.similarity_floor)
                  if args.command == "build" else asdict(retrieve(args.text, args.k)))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Retrieval error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
