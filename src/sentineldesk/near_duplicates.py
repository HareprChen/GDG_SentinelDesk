"""Near-duplicate templated rows across the split (issue #4, PRD NFR-2).

The dataset is templated (openers repeat), so a holdout row may have a
near-twin in ``kb_train``, inflating recall and "precedent found". Per NFR-2
the brief's split stays unchanged; this module *measures* the overlap:

- each holdout row's nearest ``kb_train`` cosine similarity
  (TF-IDF, word 1-2 grams, over subject + body);
- exact duplicate bodies spanning the split;
- counts above similarity thresholds and the low-similarity half boundary,
  so metrics can also be reported on the low-similarity subset.

Whether to filter near-twins is open question Q11 (team decision).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

PROCESSED_DIR = Path("data/processed")
THRESHOLDS = (0.80, 0.90, 0.95, 0.99)


def _combined_text(df: pd.DataFrame) -> pd.Series:
    return (
        df["subject"].fillna("").astype(str)
        + "\n"
        + df["body"].fillna("").astype(str)
    )


def nearest_train_similarity(
    kb_train_df: pd.DataFrame, test_df: pd.DataFrame
) -> pd.DataFrame:
    """For each holdout row, find its nearest kb_train row by cosine similarity.

    Returns a DataFrame with ``ticket_id``, ``nearest_train_ticket_id`` and
    ``nearest_train_similarity``, in test order.
    """
    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    train_vecs = vectorizer.fit_transform(_combined_text(kb_train_df))
    test_vecs = vectorizer.transform(_combined_text(test_df))

    nn = NearestNeighbors(n_neighbors=1, metric="cosine").fit(train_vecs)
    distances, indices = nn.kneighbors(test_vecs)

    return pd.DataFrame(
        {
            "ticket_id": test_df["ticket_id"].to_numpy(),
            "nearest_train_ticket_id": kb_train_df["ticket_id"]
            .to_numpy()[indices[:, 0]],
            "nearest_train_similarity": 1.0 - distances[:, 0],
        }
    )


def exact_body_duplicates(
    kb_train_df: pd.DataFrame, test_df: pd.DataFrame
) -> int:
    """Count holdout rows whose exact body also appears in kb_train."""
    train_bodies = set(kb_train_df["body"].fillna("").astype(str))
    return int(
        test_df["body"].fillna("").astype(str).isin(train_bodies).sum()
    )


def build_report(
    kb_train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    nearest: pd.DataFrame,
) -> dict:
    sims = nearest["nearest_train_similarity"]
    return {
        "kb_train_rows": len(kb_train_df),
        "test_rows": len(test_df),
        "exact_body_duplicates_across_split": exact_body_duplicates(
            kb_train_df, test_df
        ),
        "near_duplicates_at_threshold": {
            f">={t:.2f}": int((sims >= t).sum()) for t in THRESHOLDS
        },
        "similarity_median": float(sims.median()),
        "similarity_mean": float(sims.mean()),
        "low_similarity_half_boundary": float(sims.median()),
        "decision": (
            "proposed (NFR-2): keep the brief's split unchanged; report each "
            "holdout row's nearest kb_train similarity and report metrics "
            "also on the low-similarity half; caveat in README that scores "
            "describe agreement with a templated file. Filtering near-twins "
            "is open question Q11 (team decision)."
        ),
    }


def run(
    processed_dir: str | Path = PROCESSED_DIR,
) -> dict:
    """Measure near-duplicates across the saved split and write artifacts.

    Reads ``kb_train.csv`` and ``test.csv`` from ``processed_dir``; writes
    ``test_nearest_train.csv`` (per-row similarity) and
    ``near_duplicate_report.json``. Returns the report.
    """
    processed_dir = Path(processed_dir)
    kb_train_df = pd.read_csv(processed_dir / "kb_train.csv")
    test_df = pd.read_csv(processed_dir / "test.csv")

    nearest = nearest_train_similarity(kb_train_df, test_df)
    nearest.to_csv(processed_dir / "test_nearest_train.csv", index=False)

    report = build_report(kb_train_df, test_df, nearest)
    (processed_dir / "near_duplicate_report.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    return report


def main() -> None:
    print(json.dumps(run(), indent=2))


if __name__ == "__main__":
    main()
