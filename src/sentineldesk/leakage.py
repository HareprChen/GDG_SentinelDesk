"""Leakage guards (issue #3, PRD G8 / NFR-1 / FR-R2).

Three guarantees:

1. The inference path receives only ``subject`` and ``body``
   (:func:`to_inference_input`, :func:`load_test_inference_only`).
2. Vector-index ids are a subset of kb_train ids
   (:func:`assert_index_ids_subset`).
3. Holdout ``answer``/``type``/``queue``/``priority`` are never read before
   scoring — enforced by loading the holdout via
   :func:`load_test_inference_only`, which never parses those columns.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

INFERENCE_FIELDS = ("subject", "body")
HOLDOUT_FORBIDDEN = ("answer", "type", "queue", "priority")


class LeakageError(RuntimeError):
    """Raised when holdout labels or answers would leak into the pipeline."""


def to_inference_input(row: Mapping) -> dict:
    """Project a ticket row to the only fields inference may see.

    Returns ``{"subject": ..., "body": ...}``. Any forbidden holdout field
    present in the row is dropped, never forwarded.
    """
    return {field: row.get(field) for field in INFERENCE_FIELDS}


def assert_index_ids_subset(
    index_ids: Iterable[str], kb_train_ids: Iterable[str]
) -> None:
    """Assert every vector-index id belongs to kb_train (FR-R2).

    Raises :class:`LeakageError` listing the offending ids otherwise.
    """
    extra = set(index_ids) - set(kb_train_ids)
    if extra:
        sample = ", ".join(sorted(extra)[:10])
        raise LeakageError(
            f"{len(extra)} index id(s) are not in kb_train (holdout leakage): "
            f"{sample}"
        )


def load_test_inference_only(path: str | Path = "data/processed/test.csv") -> pd.DataFrame:
    """Load the holdout with only ticket_id, subject and body.

    The forbidden columns (answer, type, queue, priority) are never read:
    pandas skips them at parse time via ``usecols``.
    """
    return pd.read_csv(path, usecols=["ticket_id", *INFERENCE_FIELDS])
