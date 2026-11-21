"""STUB data module. Owner: Stream 1 (Data & Evaluation). Issues: #3, #5. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Stream 1 replaces the STUB parts. clean() and ticket_text() are real enough to keep.
"""
import re
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

from .interfaces import (STATUS_ESCALATE, EscalationShare, PipelineResult)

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
    """STUB (Stream 1). Returns (kb_train, holdout) as lists of dicts, built from
    data/raw/tickets.csv: shuffle with random_state=42, then 80/20 (brief snippet); ids
    f"TKT-{i:05d}", i from 0 (TKT-00000), position in df.sample(frac=1.0,
    random_state=42).reset_index(drop=True); split is iloc[:int(n*0.8)] / iloc[int(n*0.8):].
    Ids reproduce only if the source rows are in the same order as the brief's HF dataset
    (Tobi-Bueck/customer-support-tickets, train); see interfaces.md item 13 (open).
    kb_train rows: ticket_id, subject, body, answer, type, queue, priority. Holdout rows handed to
    inference: ticket_id, subject, body ONLY (no answer/type/queue/priority; NV1). Labels for scoring
    come from a separate S1-only function, never from here. Real version may instead write
    parquet/csv under git-ignored artifacts/ and return paths; S1 decides."""
    raise NotImplementedError("STUB: Stream 1 implements load_split() (needs the raw csv + pandas)")


def split_hash() -> str:
    """STUB (Stream 1). Stable hex digest of the ordered kb_train and holdout id lists, so any
    artifact (index, model) can record which split it was built on (NV1)."""
    raise NotImplementedError("STUB: Stream 1 implements split_hash()")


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
    """STUB: Stream 1 returns the real kb_train ids (TKT-xxxxx). Fake ids here."""
    return frozenset("TKT-%05d" % i for i in range(1, 4))


def assert_index_ids_subset(index_ids: Iterable[str]) -> None:
    """Raise AssertionError if any id is not in kb_train (NV1, FR-R2)."""
    extra = set(index_ids) - set(kb_train_ids())
    assert not extra, "index contains non-kb_train ids: %s" % sorted(extra)[:5]
