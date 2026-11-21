"""Frozen 80/20 kb_train / test split (issue #3, PRD NFR-1 / G8).

The shuffle, ticket ids and split point are byte-identical to the challenge
brief's quick-start snippet so the resulting split (and its hash) is
comparable across teams:

    df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    df["ticket_id"] = [f"TKT-{i:05d}" for i in range(len(df))]
    split_idx = int(len(df) * 0.8)
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RANDOM_STATE = 42
TRAIN_FRACTION = 0.8
RAW_PATH = REPO_ROOT / "data" / "raw" / "tickets.csv"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
HF_DATASET = "Tobi-Bueck/customer-support-tickets"

# The canonical source: ONE file from the HF repo, the brief's "Recommended File".
# Do not use load_dataset(HF_DATASET): its "train" split concatenates all three CSVs in
# the repo (61,765 rows). The other two are not cleaned for this task: the 20k file
# repeats 8,395 bodies of this one, and the German file has no answer or type column,
# 5 priorities and 42 queues.
HF_FILE = "aa_dataset-tickets-multi-lang-5-2-50-version.csv"
CANONICAL_ROWS = 28_587
CANONICAL_SHA256 = "f187c090e59581c2bbf3aa1377c8db4dd647464ecf2ae51bf8966e42e0ed6bc0"
# split_hash() of the canonical file's split (22,869 / 5,718). Used only to accept a split
# saved before manifests recorded source_sha256. split_hash() covers the id sequence, which
# depends only on the row count, so it cannot by itself prove which file was used.
CANONICAL_SPLIT_HASH = "0908a3d55c1bbba8e2da8eec3d2b5ab73962d90efcbbbbc6c142fc48789042b0"

REQUIRED_COLUMNS = ("subject", "body", "answer", "type", "queue", "priority")
TYPES = frozenset({"Incident", "Request", "Problem", "Change"})
PRIORITIES = frozenset({"high", "medium", "low"})


def _offline() -> bool:
    return os.environ.get("SENTINEL_OFFLINE", "").strip().lower() in {
        "1", "true", "yes", "on"}


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_raw(df: pd.DataFrame, path: str | Path = "") -> None:
    """Fail fast on a raw file that is not shaped like the canonical one.

    Catches the 61,765-row ``load_dataset()`` mix (rows with no type, priorities
    such as ``critical``), which an older fallback cached as ``tickets.csv``.
    """
    fix = (f" Delete {path} (and data/processed/) and rerun so the canonical "
           f"{HF_FILE} ({CANONICAL_ROWS:,} rows) is downloaded.")
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"raw tickets file is missing columns {missing}." + fix)
    bad_type = set(df["type"].dropna()) - TYPES
    if df["type"].isna().any() or bad_type:
        raise ValueError(
            f"raw tickets file has {int(df['type'].isna().sum())} rows with no type"
            f" and unknown types {sorted(bad_type)[:5]}." + fix)
    bad_priority = set(df["priority"].dropna()) - PRIORITIES
    if df["priority"].isna().any() or bad_priority:
        raise ValueError(
            f"raw tickets file has priorities outside high/medium/low: "
            f"{sorted(bad_priority)[:5]}." + fix)


def _download_canonical(path: Path) -> None:
    """Copy the canonical CSV from Hugging Face to ``path``, byte for byte."""
    try:
        from huggingface_hub import hf_hub_download
    except ImportError as exc:  # pragma: no cover
        raise FileNotFoundError(
            f"{path} not found and the 'huggingface_hub' package is not installed. "
            f"Either place {HF_FILE} at {path} or `pip install sentineldesk[data]`."
        ) from exc
    cached = hf_hub_download(repo_id=HF_DATASET, filename=HF_FILE, repo_type="dataset")
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(cached, path)


def load_raw(path: str | Path | None = None) -> pd.DataFrame:
    """Load the raw tickets. Local CSV first; fall back to Hugging Face.

    The fallback downloads only :data:`HF_FILE` and caches it to ``path`` so later
    runs are local. Only the canonical 28,587-row file is accepted: any other file
    (the 61,765-row load_dataset() mix, the 20k file, an edited copy) is refused by
    :func:`require_canonical`, then the shape is checked with :func:`validate_raw`.
    """
    path = Path(path) if path is not None else RAW_PATH
    if not path.exists():
        if _offline():
            raise FileNotFoundError(
                f"{path} not found while SENTINEL_OFFLINE is enabled; "
                "offline mode will not download the dataset."
            )
        _download_canonical(path)
    require_canonical(path)
    df = pd.read_csv(path)
    validate_raw(df, path)
    return df


def require_canonical(path: str | Path) -> None:
    """Raise ValueError unless ``path`` is byte-identical to the canonical HF_FILE."""
    digest = file_sha256(path)
    if digest != CANONICAL_SHA256:
        raise ValueError(
            f"{path} is not {HF_FILE} ({CANONICAL_ROWS:,} rows): sha256 {digest[:12]}... "
            f"instead of {CANONICAL_SHA256[:12]}.... Only the 28,587-row file is accepted, "
            f"not the 61,765-row load_dataset() mix. Delete {path} (and data/processed/) "
            f"and rerun to download the right file.")


def make_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Shuffle with random_state=42, assign TKT-xxxxx ids, split 80/20."""
    df = df.sample(frac=1.0, random_state=RANDOM_STATE).reset_index(drop=True)
    df["ticket_id"] = [f"TKT-{i:05d}" for i in range(len(df))]
    split_idx = int(len(df) * TRAIN_FRACTION)
    kb_train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()
    return kb_train_df, test_df


def split_hash(kb_train_df: pd.DataFrame, test_df: pd.DataFrame) -> str:
    """sha256 over the ordered ticket_id sequences of both splits.

    Independent of float formatting or column order, so the hash reproduces
    for any faithful re-run of :func:`make_split` on the same raw file.
    """
    payload = (
        "kb_train:" + ",".join(kb_train_df["ticket_id"].astype(str))
        + "|test:" + ",".join(test_df["ticket_id"].astype(str))
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def save_split(
    kb_train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    out_dir: str | Path = PROCESSED_DIR,
    source_sha256: str | None = None,
) -> dict:
    """Write kb_train.csv, test.csv and split_manifest.json. Returns the manifest.

    ``source_sha256`` is the sha256 of the raw CSV the split was made from. Readers in
    ``src/data.py`` refuse a saved split whose manifest lacks it or names another file.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    kb_train_df.to_csv(out_dir / "kb_train.csv", index=False)
    test_df.to_csv(out_dir / "test.csv", index=False)
    manifest = {
        "random_state": RANDOM_STATE,
        "train_fraction": TRAIN_FRACTION,
        "total_rows": len(kb_train_df) + len(test_df),
        "kb_train_rows": len(kb_train_df),
        "test_rows": len(test_df),
        "split_hash_sha256": split_hash(kb_train_df, test_df),
    }
    if source_sha256 is not None:
        manifest["source_sha256"] = source_sha256
    (out_dir / "split_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> None:
    df = load_raw()
    kb_train_df, test_df = make_split(df)
    manifest = save_split(kb_train_df, test_df, source_sha256=CANONICAL_SHA256)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
