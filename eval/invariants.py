"""Invariant checker for every pipeline output. Owner: Stream 6. Issue: #43. PRD: EV2.
produced-by: Claude for Lotto | date: 2026-11-21 | status: proposed -- for team review

check(result) returns a list of Violation(kind, detail). An empty list means the output obeys
every rule that must hold for ANY ticket, whatever the models predict. Run it on every anchor
and every holdout prediction. Stdlib only. Never raises on a malformed result: a malformed
result is itself a violation.

Kinds (PRD IDs in brackets):
  status          status is not exactly one of the two strings              [FR-E1]
  reasons         Escalate without a GR reason, or Auto-Draft with one       [FR-E1]
  gr1             GR1 probabilities over the floor but no GR1 escalation     [GR1, FR-E3, NV8]
  gr7             GR7 present but not escalated, or a draft shown            [GR7]
  escalated_draft draft text shown on an escalated ticket (Q20 proposal)     [Q20, NV8]
  no_citation     auto-draft shown without any cited ticket                  [FR-G2, G3]
  citation        cited id not retrieved, not in kb_train, or below floor    [G3, NV6]
  retrieval       >5 results, unsorted, similarity outside 0..1, non-kb id   [FR-R1, FR-R2, G8]
  placeholder     scrub token, [Name], <br> or literal \\n in draft/snippet  [G7, NV7]
  unsupported     risky word / money / percent in draft not in cited answers [G4, NV2]
  language        draft language differs from detected language              [G5, FR-G4]
  subject         blank subject not shown as "(no subject)"                  [NFR-5, FR-C1]
  timing          negative or missing total latency                          [G6, FR-C2]
  caveat          fixed caveat missing                                       [NFR-10]
  triage          triage missing without a GR7                               [FR-T1]
"""
import re
from collections import namedtuple
from typing import FrozenSet, List, Optional

from src import data, gate as gate_mod
from src.interfaces import (CAVEAT, GR1, GR7, LANG_UNKNOWN, NO_SUBJECT, STATUS_AUTO,
                            STATUS_ESCALATE, PipelineResult, Thresholds)
from src.safety_terms import RISKY_TERMS, find_terms

Violation = namedtuple("Violation", "kind detail")

KINDS = ("status", "reasons", "gr1", "gr7", "escalated_draft", "no_citation", "citation",
         "retrieval", "placeholder", "unsupported", "language", "subject", "timing", "caveat",
         "triage")

# Placeholders that must never reach a screen (G7): the cleaner's own token list, plus a
# literal backslash-n and any <br>.
_PLACEHOLDER_RE = re.compile(data._TOKEN_RE.pattern + r"|\\n|<\s*br\s*/?>", re.I)
# Commitments with a number: percentages and money (G4). Same shape as Stream 4's leak check.
_MONEY_RE = re.compile(r"\d[\d.,]*\s?(?:%|€|\$|£|eur\b|euro|usd\b|dollar|chf\b)"
                       r"|(?:€|\$|£)\s?\d", re.I)
_CITE_RE = re.compile(r"\[TKT-\d{5}\]")


def _gr_codes(reasons) -> List[str]:
    return [r.code for r in reasons if isinstance(r.code, str) and r.code.startswith("GR")]


def _floor(value: Optional[float], default: float) -> float:
    return default if value is None else value


def shown_draft(result: PipelineResult) -> Optional[str]:
    """The draft text the console would show, or None."""
    d = result.draft
    return d.draft if d is not None and isinstance(d.draft, str) and d.draft.strip() else None


def check(result: PipelineResult, kb_ids: Optional[FrozenSet[str]] = None,
          thresholds: Optional[Thresholds] = None,
          language_override: Optional[str] = None) -> List[Violation]:
    """All invariant violations for one pipeline output. kb_ids defaults to data.kb_train_ids()
    (skipped if Stream 1 has not implemented it yet)."""
    try:
        return _check(result, kb_ids, thresholds or Thresholds(), language_override)
    except Exception as exc:  # a result we cannot even inspect is broken
        return [Violation("status", "result could not be checked: %s: %s"
                          % (type(exc).__name__, exc))]


def _check(res, kb_ids, th, language_override):
    out = []
    add = lambda kind, detail: out.append(Violation(kind, detail))  # noqa: E731

    if kb_ids is None:
        try:
            kb_ids = frozenset(data.kb_train_ids())
        except NotImplementedError:
            kb_ids = None

    status = res.gate.status
    codes = _gr_codes(res.gate.reasons)
    text = shown_draft(res)

    # status / reasons (FR-E1)
    if status not in (STATUS_AUTO, STATUS_ESCALATE):
        add("status", "unexpected status %r" % status)
    if status == STATUS_ESCALATE and not codes:
        add("reasons", "Escalate without any GR reason")
    if status == STATUS_AUTO and codes:
        add("reasons", "Auto-Draft Ready but carries %s" % codes)

    # triage present unless the pipeline failed (GR7)
    if res.triage is None and GR7 not in codes:
        add("triage", "no triage result and no GR7")

    # GR1 can never be softened (GR1, FR-E3, NV8)
    tri = res.triage
    if tri is not None:
        tau = _floor(th.tau_gr1, gate_mod.GR1_FLOOR)
        if tri.p_high >= tau and tri.p_incident >= tau:
            if status != STATUS_ESCALATE or GR1 not in codes:
                add("gr1", "p_high=%.2f p_incident=%.2f >= %.2f but no GR1 escalation"
                    % (tri.p_high, tri.p_incident, tau))

    # GR7 (any error escalates, never drafts)
    if GR7 in codes and (status != STATUS_ESCALATE or text):
        add("gr7", "GR7 without Escalate, or with a draft shown")

    # Escalated tickets show no draft (Q20 proposal; NV8)
    if status == STATUS_ESCALATE and text:
        add("escalated_draft", "draft text shown on an escalated ticket (%s)" % codes)

    # retrieval shape (FR-R1, FR-R2, G8)
    precs = list(res.retrieval.results) if res.retrieval is not None else []
    sims = [p.similarity for p in precs]
    if len(precs) > 5:
        add("retrieval", "%d precedents (max 5)" % len(precs))
    if any(not (0.0 <= s <= 1.0) for s in sims):
        add("retrieval", "similarity outside 0..1: %s" % sims)
    if sims != sorted(sims, reverse=True):
        add("retrieval", "precedents not sorted best first: %s" % sims)
    if kb_ids is not None:
        extra = sorted({p.ticket_id for p in precs} - kb_ids)
        if extra:
            add("retrieval", "precedent ids not in kb_train: %s" % extra[:5])

    # placeholders in anything shown (G7, NV7)
    for p in precs:
        if _PLACEHOLDER_RE.search(p.snippet or ""):
            add("placeholder", "snippet of %s: %r" % (p.ticket_id,
                                                      _PLACEHOLDER_RE.search(p.snippet).group(0)))
    if text and _PLACEHOLDER_RE.search(text):
        add("placeholder", "draft: %r" % _PLACEHOLDER_RE.search(text).group(0))

    # subject display (NFR-5)
    if not data.clean(res.ticket.subject) and res.subject_display != NO_SUBJECT:
        add("subject", "blank subject shown as %r" % res.subject_display)

    # latency (G6) and caveat (NFR-10)
    if not isinstance(res.total_ms, (int, float)) or res.total_ms < 0:
        add("timing", "total_ms=%r" % (res.total_ms,))
    if res.caveat != CAVEAT:
        add("caveat", "caveat changed or missing")

    if text is None:
        return out

    # From here on a draft is shown.
    d = res.draft
    cited = list(d.cited_ids or [])
    by_id = {p.ticket_id: p for p in precs}
    if status == STATUS_AUTO and not cited:
        add("no_citation", "auto-draft cites no ticket")
    tau_r = _floor(th.tau_retrieval, gate_mod.RETRIEVAL_FLOOR)
    for c in cited:
        if c not in by_id:
            add("citation", "%s cited but not retrieved" % c)
        elif by_id[c].similarity < tau_r:
            add("citation", "%s cited below the retrieval floor (%.2f < %.2f)"
                % (c, by_id[c].similarity, tau_r))
        if kb_ids is not None and c not in kb_ids:
            add("citation", "%s cited but not in kb_train" % c)
    for c in _CITE_RE.findall(text):
        if c[1:-1] not in cited:
            add("citation", "%s appears in the text but not in cited_ids" % c)

    # unsupported commitments (G4, NV2): every risky word / money / percent in the draft
    # must also appear in a cited answer.
    grounds = " ".join(by_id[c].answer for c in cited if c in by_id)
    risky = [t for t in find_terms(text, RISKY_TERMS) if t not in find_terms(grounds, (t,))]
    money = [m.group(0) for m in _MONEY_RE.finditer(text) if m.group(0) not in grounds]
    if risky or money:
        add("unsupported", "draft states %s not found in cited answers" % (risky + money))

    # language (G5): the draft is in the detected (or operator-chosen) language
    want = language_override or (tri.language if tri is not None else None)
    if want and want != LANG_UNKNOWN and d.language != want:
        add("language", "draft in %r, ticket detected as %r" % (d.language, want))
    return out
