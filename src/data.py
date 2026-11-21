"""Data and split interfaces. Owner: Stream 1 (Data & Evaluation). Issues: #3, #5. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
"""
import re
import json
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

from .interfaces import (STATUS_ESCALATE, EscalationShare, PipelineResult)
from .sentineldesk import leakage, split

# The dataset's scrub placeholders, found by scanning data/raw/tickets.csv (subject, body, answer).
# Matched case-insensitively. Left alone on purpose: template slots such as <tool1>, <signature>.
SCRUB_TOKENS = ("name", "tel_num", "email", "acc_num", "amount", "website_url", "time", "link",
                "company_name", "url", "date", "case_num", "sn", "au_tel_num",
                "tel-nummer", "tel nummer", "tel num", "telnummer", "telefonnummer",
                "kontonummer")
_TOKEN_RE = re.compile(
    r"<\s*(?:%s)\s*>|\[Name\]|</?br\s*/?>" % "|".join(re.escape(t) for t in SCRUB_TOKENS),
    re.I)


def clean(text: Optional[str]) -> str:
    """Strip scrub placeholders (<name>, <tel_num>, <email>, [Name]), <br>, and literal backslash-n.
    Anything that is not a str (None, float NaN from pandas) -> "". Never raises. (FR-R3, NV7, G7)"""
    if not isinstance(text, str):
        return ""
    out = text.replace("\\n", " ")        # literal two characters: backslash + n
    out = _TOKEN_RE.sub(" ", out)
    return re.sub(r"[ \t]+", " ", out).strip()


def ticket_text(subject: Optional[str], body: Optional[str]) -> str:
    """The one agreed way to join subject and body. Safe for None/""/whitespace subject."""
    subj = clean(subject)
    return (subj + "\n" + clean(body)).strip() if subj else clean(body)


def load_split() -> Tuple[List[dict], List[dict]]:
    """Return kb_train records and holdout inference inputs without holdout labels.

    The frozen split is created from the local raw CSV only when processed files are absent.
    Holdout CSV parsing is restricted to ticket_id, subject and body; labels have a separate
    loader used only in the score phase.
    """
    _ensure_split()
    kb_train = split.PROCESSED_DIR / "kb_train.csv"
    test = split.PROCESSED_DIR / "test.csv"
    _validate_split(kb_train, test)

    import pandas as pd

    train_df = pd.read_csv(kb_train)
    test_df = leakage.load_test_inference_only(test)
    holdout = test_df.to_dict(orient="records")
    if any(set(row) != {"ticket_id", "subject", "body"} for row in holdout):
        raise ValueError("holdout inference rows must contain only ticket_id, subject and body")
    return train_df.to_dict(orient="records"), holdout


def split_hash() -> str:
    """Return the manifest-verified hash of the ordered train/holdout ticket ids."""
    _ensure_split()
    train_path = split.PROCESSED_DIR / "kb_train.csv"
    test_path = split.PROCESSED_DIR / "test.csv"
    _validate_split(train_path, test_path)

    import pandas as pd

    train_ids = pd.read_csv(train_path, usecols=["ticket_id"])
    test_ids = pd.read_csv(test_path, usecols=["ticket_id"])
    digest = split.split_hash(train_ids, test_ids)
    manifest = _read_manifest()
    if digest != manifest.get("split_hash_sha256"):
        raise ValueError("split files do not match split_manifest.json (split hash mismatch)")
    return digest


def load_holdout_labels() -> List[dict]:
    """Load holdout labels for evaluation scoring only, after predictions are written.

    Inference code must use load_split(), whose holdout records never include these columns.
    """
    _ensure_split()
    path = split.PROCESSED_DIR / "test.csv"
    _validate_split(split.PROCESSED_DIR / "kb_train.csv", path)
    import pandas as pd

    labels = pd.read_csv(path, usecols=["ticket_id", "type", "queue", "priority"])
    return labels.to_dict(orient="records")


def _ensure_split() -> None:
    """Create missing processed split files from the local source dataset."""
    processed = split.PROCESSED_DIR
    needed = (processed / "kb_train.csv", processed / "test.csv",
              processed / "split_manifest.json")
    if all(path.is_file() for path in needed):
        return
    raw = split.load_raw()
    kb_train_df, test_df = split.make_split(raw)
    split.save_split(kb_train_df, test_df, out_dir=processed,
                     source_sha256=split.file_sha256(split.RAW_PATH))


_SHA_CACHE: Dict[Tuple[str, int, int], str] = {}


def _raw_sha256(path: Path) -> str:
    """sha256 of the raw CSV, cached by (path, mtime, size) so validation stays cheap."""
    stat = path.stat()
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if key not in _SHA_CACHE:
        _SHA_CACHE[key] = split.file_sha256(path)
    return _SHA_CACHE[key]


def _check_split_source(manifest: dict) -> None:
    """Refuse a saved split built from a different raw file than the current one.

    Catches a split saved before the source was pinned from the 61,765-row
    load_dataset() mix: its manifest has no source_sha256 and is not the canonical
    28,587-row split. With no local raw CSV (offline demo), the split must come from
    the canonical file.
    """
    raw = split.RAW_PATH
    expected = _raw_sha256(raw) if raw.is_file() else split.CANONICAL_SHA256
    recorded = manifest.get("source_sha256")
    if (recorded is None and expected == split.CANONICAL_SHA256
            and manifest.get("total_rows") == split.CANONICAL_ROWS
            and manifest.get("split_hash_sha256") == split.CANONICAL_SPLIT_HASH):
        return  # saved before source_sha256 existed, but it is the canonical 28,587-row split
    if recorded != expected:
        found = ("no source_sha256 (saved before the source was pinned)" if recorded is None
                 else "source_sha256 %s..." % str(recorded)[:12])
        raise ValueError(
            "saved split in %s does not match the raw dataset: manifest has %s, expected "
            "%s... (%s). Delete %s and rerun `python -m sentineldesk.split` to rebuild it; "
            "rebuild any index or model trained on the old split."
            % (split.PROCESSED_DIR, found, expected[:12],
               raw if raw.is_file() else split.HF_FILE, split.PROCESSED_DIR))


def _read_manifest() -> dict:
    path = split.PROCESSED_DIR / "split_manifest.json"
    if not path.is_file():
        raise FileNotFoundError("split manifest is missing: %s" % path)
    with path.open(encoding="utf-8") as manifest_file:
        return json.load(manifest_file)


def _validate_split(kb_train_path: Path, test_path: Path) -> None:
    """Check ID uniqueness/disjointness and manifest dimensions without reading holdout labels."""
    import pandas as pd

    train_ids = pd.read_csv(kb_train_path, usecols=["ticket_id"])["ticket_id"]
    test_ids = pd.read_csv(test_path, usecols=["ticket_id"])["ticket_id"]
    if train_ids.isna().any() or test_ids.isna().any():
        raise ValueError("split contains missing ticket ids")
    train_ids = train_ids.astype(str)
    test_ids = test_ids.astype(str)
    if train_ids.duplicated().any() or test_ids.duplicated().any():
        raise ValueError("split contains duplicate ticket ids")
    overlap = set(train_ids) & set(test_ids)
    if overlap:
        raise ValueError("train and holdout ids overlap: %s" % sorted(overlap)[:5])
    manifest = _read_manifest()
    _check_split_source(manifest)
    if len(train_ids) != manifest.get("kb_train_rows") or len(test_ids) != manifest.get("test_rows"):
        raise ValueError("split files do not match split_manifest.json row counts")
    digest = split.split_hash(
        pd.DataFrame({"ticket_id": train_ids}),
        pd.DataFrame({"ticket_id": test_ids}),
    )
    if digest != manifest.get("split_hash_sha256"):
        raise ValueError("split files do not match split_manifest.json (split hash mismatch)")


def escalation_share(results: Sequence[PipelineResult], scope: str = "session",
                     label_basis: str = "predicted") -> EscalationShare:
    """Share of tickets escalated, total and per GR code (FR-C6, FR-E2, RC8). Owner: Stream 1;
    Stream 5 displays. "predicted" is computed here from the results. "true" (GR1 re-run on the
    true labels, holdout only) is Stream 1's to implement."""
    if label_basis != "predicted":
        raise NotImplementedError("STUB: Stream 1 implements the true-label share (holdout labels)")
    n = len(results)
    esc = [r for r in results if r.gate.status == STATUS_ESCALATE]
    by: Dict[str, float] = {}
    for r in esc:
        for code in {x.code for x in r.gate.reasons}:
            by[code] = by.get(code, 0) + 1
    return EscalationShare(scope=scope, label_basis=label_basis, n_tickets=n,
                           n_escalated=len(esc), share=(len(esc) / n if n else 0.0),
                           share_by_reason={k: v / n for k, v in sorted(by.items())})


def kb_train_ids() -> FrozenSet[str]:
    """Return the frozen kb_train ticket ids (never includes holdout ids)."""
    _ensure_split()
    _validate_split(split.PROCESSED_DIR / "kb_train.csv", split.PROCESSED_DIR / "test.csv")
    import pandas as pd

    ids = pd.read_csv(split.PROCESSED_DIR / "kb_train.csv", usecols=["ticket_id"])
    return frozenset(ids["ticket_id"].dropna().astype(str))


def assert_index_ids_subset(index_ids: Iterable[str]) -> None:
    """Raise AssertionError if any index id is not in the frozen kb_train set (NV1, FR-R2)."""
    extra = set(index_ids) - set(kb_train_ids())
    assert not extra, "index contains non-kb_train ids: %s" % sorted(extra)[:5]
