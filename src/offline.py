"""Offline-mode configuration shared by data loading and model clients."""

import os


def enabled() -> bool:
    """Whether external model and dataset network access is explicitly disabled."""
    return os.environ.get("SENTINEL_OFFLINE", "").strip().lower() in {
        "1", "true", "yes", "on",
    }


# Libraries that otherwise try the network at load time (Hugging Face model cache, used by the
# embedding retriever). Setting these makes them read only the local cache.
_LIBRARY_OFFLINE_ENV = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE")


def apply() -> bool:
    """If offline mode is on, tell model libraries to use only local caches (NFR-8).
    Call before importing modules that may load them. Never overrides a value already set.
    Returns enabled()."""
    on = enabled()
    if on:
        for name in _LIBRARY_OFFLINE_ENV:
            os.environ.setdefault(name, "1")
    return on
