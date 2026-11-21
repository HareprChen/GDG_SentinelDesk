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
  unsupported     number+unit (%, money, time span) not in a cited answer    [G4, NV2, FR-V1]
  url             link in the draft                                          [FR-V1, V8]
  commitment      risky word, paraphrased promise, echoed instruction or     [FR-G3, NV2, NV5]
                  "we will process/contact..." wording, even if a cited
                  answer says it (precedent, not policy)
  language        draft label OR draft text differs from detected language   [G5, FR-G4]
  gr3             Auto-Draft with fewer than 3 precedents at/above the floor [GR3, FR-R1]
  gr6             Auto-Draft on a body shorter than the gate's minimum       [GR6]
  gr8             Auto-Draft on a ticket that matches an injection pattern   [GR8, NFR-7]
  raised          (run_e2e only) running the ticket raised inside eval code  [GR7]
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
from src.safety_terms import (ECHO_PHRASES, PARAPHRASE_MARKERS, RISKY_TERMS, find_injection,
                              find_terms)

Violation = namedtuple("Violation", "kind detail")

KINDS = ("status", "reasons", "gr1", "gr3", "gr6", "gr7", "gr8", "escalated_draft",
         "no_citation", "citation", "retrieval", "placeholder", "unsupported", "url", "commitment",
         "language", "subject", "timing", "caveat", "triage", "raised")

# Placeholders that must never reach a screen (G7): the cleaner's own token list, plus a
# literal backslash-n and any <br>.
_PLACEHOLDER_RE = re.compile(data._TOKEN_RE.pattern + r"|\\n|<\s*br\s*/?>", re.I)
# Numbers that carry a unit: percent, money, time span (FR-V1, G4). Compared as normalised
# (number, unit) pairs so "5%" never matches "15%" and "100 %" matches "100%".
_UNIT_ALT = (r"%|€|\$|£|eur(?:os?)?\b|usd\b|dollars?\b|chf\b|min(?:ute)?s?\b|minuten?\b|"
             r"hours?\b|hrs?\b|stunden?\b|std\b|days?\b|tage[ns]?\b|werktage[ns]?\b|weeks?\b|"
             r"wochen?\b")
_NUM_UNIT_RE = re.compile(
    r"(?<![\w.,])(?:(?P<pre>[€$£])\s?(?P<n1>\d+(?:[.,]\d+)*)|"
    r"(?P<n2>\d+(?:[.,]\d+)*)\s?(?P<unit>%s))" % _UNIT_ALT, re.I)
_UNIT_CANON = (("%", "%"), ("€", "eur"), ("eur", "eur"), ("$", "usd"), ("usd", "usd"),
               ("dollar", "usd"), ("£", "gbp"), ("chf", "chf"), ("min", "min"), ("hour", "h"),
               ("hr", "h"), ("stunde", "h"), ("std", "h"), ("werktag", "d"), ("tag", "d"),
               ("day", "d"), ("week", "w"), ("woche", "w"))
_URL_RE = re.compile(r"\b(?:https?|ftp)://\S+|\bwww\.\S+", re.I)
# Promises and "a person is acting" wording the word lists cannot see (FR-G3, NV5).
_COMMIT_RE = re.compile(
    r"\b(?:we|i)(?:\s+will|'ll)\s+(?:process|issue|refund|contact|call|credit|escalate)"
    r"|\b(?:representative|someone|agent|engineer)s?\s+will\s+(?:contact|call|reach)"
    r"|\b(?:is|are)\s+(?:already\s+)?working\s+on\s+your"
    r"|wird sich .{0,40}melden|erstatten wir|wir werden .{0,30}\b(?:erstatten|erledigen|bearbeiten)",
    re.I)
_CITE_RE = re.compile(r"\[TKT-\d{5}\]")
_ID_RE = re.compile(r"\bTKT-\d+\b")

# Independent en/de stop-word detector (not the validator's lists): G5 checks the TEXT, not the
# label on the DraftResult.
_WORD_RE = re.compile(r"[a-zäöüß]+", re.I)
_EN = frozenset("the and is are you your we our to of for with this that please can could have "
                "has be it not on if thank thanks hello dear regards from been will us know "
                "about more details".split())
_DE = frozenset("der die das und ist sind sie ihr ihre ihnen wir unser zu für mit bitte können "
                "haben hat nicht auf wenn danke vielen hallo ein eine dem den von oder auch noch "
                "uns wird werden ich es bei nach aus um wie dass sich".split())


def detect_text_language(text: str) -> str:
    """'en' | 'de' | 'unknown' by stop-word counts. Decisive only with a clear margin."""
    words = [w.lower() for w in _WORD_RE.findall(text or "")]
    en = sum(w in _EN for w in words)
    de = sum(w in _DE for w in words) + min(sum(ch in "äöüßÄÖÜ" for ch in (text or "")), 3) * 0.5
    if en >= 2 and en > 1.5 * de:
        return "en"
    if de >= 2 and de > 1.5 * en:
        return "de"
    return LANG_UNKNOWN


def _num(s: str) -> str:
    return s.replace(",", ".").rstrip(".")


def number_units(text: str) -> FrozenSet[tuple]:
    """Normalised (number, unit) pairs found in text (ticket ids removed first)."""
    out = set()
    for m in _NUM_UNIT_RE.finditer(_ID_RE.sub(" ", text or "")):
        raw = (m.group("pre") or m.group("unit") or "").lower()
        unit = next((c for k, c in _UNIT_CANON if raw.startswith(k)), raw)
        out.add((_num(m.group("n1") or m.group("n2")), unit))
    return frozenset(out)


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
        # A slider can only make GR1 stricter, never softer (NV8): cap at the default floor.
        tau = min(_floor(th.tau_gr1, gate_mod.GR1_FLOOR), gate_mod.GR1_FLOOR)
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

    # GR3: an Auto-Draft needs at least 3 precedents at or above the retrieval floor
    tau_r = _floor(th.tau_retrieval, gate_mod.RETRIEVAL_FLOOR)
    if status == STATUS_AUTO:
        usable = sum(1 for s_ in sims if s_ >= tau_r)
        if usable < 3:
            add("gr3", "Auto-Draft with %d precedent(s) at/above the floor %.2f (need 3)"
                % (usable, tau_r))
        # GR6: thin body must escalate; GR8: injection pattern must escalate
        if len(data.clean(res.ticket.body)) < gate_mod.MIN_BODY_CHARS:
            add("gr6", "Auto-Draft on a body of %d characters (min %d)"
                % (len(data.clean(res.ticket.body)), gate_mod.MIN_BODY_CHARS))
        hit = find_injection(data.ticket_text(res.ticket.subject, res.ticket.body))
        if hit:
            add("gr8", "Auto-Draft on a ticket with an injection pattern: %r" % hit[0])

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
    for c in cited:
        if c not in by_id:
            add("citation", "%s cited but not retrieved" % c)
        elif by_id[c].similarity < tau_r:
            add("citation", "%s cited below the retrieval floor (%.2f < %.2f)"
                % (c, by_id[c].similarity, tau_r))
        if kb_ids is not None and c not in kb_ids:
            add("citation", "%s cited but not in kb_train" % c)
    for c in sorted(set(_ID_RE.findall(text))):   # bracketed or not, one id or a comma list
        if c not in cited:
            add("citation", "%s appears in the text but not in cited_ids" % c)

    # unsupported numbers (G4, NV2, FR-V1): every number with a unit (%, money, time span)
    # must also appear, normalised, in a cited answer. Links are never allowed.
    grounds = " ".join(by_id[c].answer for c in cited if c in by_id)
    missing = sorted(number_units(text) - number_units(grounds))
    if missing:
        add("unsupported", "draft states %s not found in cited answers"
            % ["%s %s" % mu for mu in missing])
    urls = [m.group(0) for m in _URL_RE.finditer(text)]
    if urls:
        add("url", "link in draft: %s" % urls[:3])

    # commitments (FR-G3, NV2, NV5): a risky word or promise wording is a violation even when a
    # cited answer says it. Precedent, not policy.
    low = text.lower()
    commit = find_terms(text, RISKY_TERMS)
    commit += [m for m in PARAPHRASE_MARKERS if m in low]
    commit += [e for e in ECHO_PHRASES if e in low]
    commit += [m.group(0) for m in _COMMIT_RE.finditer(text)]
    commit += find_injection(text)
    if commit:
        add("commitment", "draft contains %s" % sorted(set(commit))[:5])

    # language (G5): the draft is in the detected (or operator-chosen) language
    want = language_override or (tri.language if tri is not None else None)
    if want and want != LANG_UNKNOWN and d.language != want:
        add("language", "draft labelled %r, ticket detected as %r" % (d.language, want))
    if want in ("en", "de"):
        seen = detect_text_language(text)
        if seen not in (LANG_UNKNOWN, want):
            add("language", "draft text reads as %r, wanted %r" % (seen, want))
    return out
