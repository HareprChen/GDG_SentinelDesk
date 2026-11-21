"""STUB data module. Owner: Stream 1 (Data & Evaluation). Issues: #3, #5. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Stream 1 replaces the STUB parts. clean() and ticket_text() are real enough to keep.
"""
import re
from typing import FrozenSet, Iterable, Optional

_TOKEN_RE = re.compile(r"<\s*(name|tel_num|email|[a-z_]+)\s*>|\[Name\]|<br\s*/?>", re.I)


def clean(text: Optional[str]) -> str:
    """Strip scrub placeholders (<name>, <tel_num>, <email>, [Name]), <br>, and literal backslash-n.
    None -> "". Never raises. (FR-R3, NV7, G7)"""
    if text is None:
        return ""
    out = text.replace("\\n", " ")        # literal two characters: backslash + n
    out = _TOKEN_RE.sub(" ", out)
    return re.sub(r"[ \t]+", " ", out).strip()


def ticket_text(subject: Optional[str], body: Optional[str]) -> str:
    """The one agreed way to join subject and body. Safe for None/""/whitespace subject."""
    subj = clean(subject)
    return (subj + "\n" + clean(body)).strip() if subj else clean(body)


def kb_train_ids() -> FrozenSet[str]:
    """STUB: Stream 1 returns the real kb_train ids (TKT-xxxxx). Fake ids here."""
    return frozenset("TKT-%05d" % i for i in range(1, 4))


def assert_index_ids_subset(index_ids: Iterable[str]) -> None:
    """Raise AssertionError if any id is not in kb_train (NV1, FR-R2)."""
    extra = set(index_ids) - set(kb_train_ids())
    assert not extra, "index contains non-kb_train ids: %s" % sorted(extra)[:5]
