"""Offline-mode configuration shared by data loading and model clients."""

import os


def enabled() -> bool:
    """Whether external model and dataset network access is explicitly disabled."""
    return os.environ.get("SENTINEL_OFFLINE", "").strip().lower() in {
        "1", "true", "yes", "on",
    }
