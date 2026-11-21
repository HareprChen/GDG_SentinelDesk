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
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RANDOM_STATE = 42
TRAIN_FRACTION = 0.8
RAW_PATH = REPO_ROOT / "data" / "raw" / "tickets.csv"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
HF_DATASET = "Tobi-Bueck/customer-support-tickets"


def load_raw(path: str | Path | None = None) -> pd.DataFrame:
    """Load the raw tickets. Local CSV first; fall back to Hugging Face.

    A Hugging Face download is cached to ``path`` so later runs are local.
    """
    path = Path(path) if path is not None else RAW_PATH
    if path.exists():
        return pd.read_csv(path)
    if os.environ.get("SENTINEL_OFFLINE", "").strip().lower() in {
            "1", "true", "yes", "on"}:
        raise FileNotFoundError(
            f"{path} not found while SENTINEL_OFFLINE is enabled; "
            "offline mode will not download the dataset."
        )
    try:
        from datasets import load_dataset
    except ImportError as exc:  # pragma: no cover
        raise FileNotFoundError(
            f"{path} not found and the 'datasets' package is not installed. "
            f"Either place the CSV at {path} or `pip install sentineldesk[data]`."
        ) from exc
    ds = load_dataset(HF_DATASET)
    df = ds["train"].to_pandas()
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df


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
) -> dict:
    """Write kb_train.csv, test.csv and split_manifest.json. Returns the manifest."""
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
    (out_dir / "split_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> None:
    df = load_raw()
    kb_train_df, test_df = make_split(df)
    manifest = save_split(kb_train_df, test_df)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
