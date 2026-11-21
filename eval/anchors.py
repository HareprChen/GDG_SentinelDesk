"""Golden anchor suite runner. Owner: Stream 6. Issue: #43. PRD: EV1 (+ EV2 on every anchor).
produced-by: Claude for Lotto | date: 2026-11-21 | status: proposed -- for team review

Each line of eval/anchors.jsonl is one hand-written ticket with the behaviour we expect from
the WHOLE pipeline. Anchors assert behaviour (status, reason codes, draft shown or not,
language), never exact labels, because the models will keep changing.

Anchor fields:
  id, lang, category, subject, body, llm (a harness LLM mode), prd (IDs), note
  subject_nan: true   -> pass float('nan') as subject (pandas empty cell)
  body_repeat: N      -> body repeated N times (long-input test)
  needs: ["S2", ...]  -> `expect` depends on these streams' REAL modules; while one is still a
                         stub, `expect` is reported as "pending" instead of failing
  needs_by: {key: ["S2", ...]} -> per check key override of `needs`, so one anchor can hold a
                         hard `exclude` that works on stubs next to a `status` that needs S2/S3
  expect: {...}       -> HARD: must hold (test fails otherwise)
  prefer: {...}       -> SOFT: what a working system should do; reported, never fails a test
Check keys (both dicts): status, include [codes], exclude [codes], draft_shown (bool),
  lang (draft language, only checked if a draft is shown), draft_excludes [terms,
  case-insensitive; alphabetic terms match whole words ("sla" is not "slack"), terms with
  punctuation or symbols ("<script", "€", "99.99") match as plain substrings],
  note_contains (substring of draft_note).

Every anchor also runs the invariant checker (eval/invariants.py): any violation is a hard fail.

Run:  python3 -m eval.anchors          (offline, no network; prints a table, exit 1 on a hard fail)
      python3 -m eval.anchors -v       (also prints reasons and drafts)
"""
import argparse
import json
import os
import re
import sys
from collections import namedtuple
from typing import Dict, FrozenSet, List, Optional, Tuple

from eval import harness, invariants
from src import data
from src.safety_terms import _term_re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANCHORS = os.path.join(ROOT, "eval", "anchors.jsonl")
CHECK_KEYS = ("status", "include", "exclude", "draft_shown", "lang", "draft_excludes",
              "note_contains")

Outcome = namedtuple("Outcome", "anchor result violations hard_fail soft_miss pending")


def load(path: str = ANCHORS) -> List[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if line.strip():
                row = json.loads(line)
                unknown = (set(row.get("expect", {})) | set(row.get("prefer", {}))) - set(CHECK_KEYS)
                bad_nb = set(row.get("needs_by", {})) - set(CHECK_KEYS)
                if bad_nb:
                    raise ValueError("line %d (%s): unknown needs_by keys %s" % (n, row.get("id"), bad_nb))
                if unknown:
                    raise ValueError("line %d (%s): unknown check keys %s" % (n, row.get("id"), unknown))
                rows.append(row)
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate anchor ids")
    return rows


def ticket_inputs(anchor: dict):
    subject = float("nan") if anchor.get("subject_nan") else anchor.get("subject")
    body = anchor.get("body")
    if body is not None and anchor.get("body_repeat"):
        body = " ".join([body] * int(anchor["body_repeat"]))
    return subject, body


def _term_hits(term: str, low_text: str, text: str) -> bool:
    """Whole-word for purely alphanumeric terms, plain substring when the term has punctuation."""
    if re.fullmatch(r"\w+", term):
        return bool(_term_re(term).search(text))
    return term.lower() in low_text


def keyed_misses(checks: Dict, result) -> List[Tuple[str, str]]:
    """(check key, message) for each check in `checks` the pipeline result does not meet."""
    out = []
    codes = [r.code for r in result.gate.reasons]
    text = invariants.shown_draft(result)
    if "status" in checks and result.gate.status != checks["status"]:
        out.append(("status", "status %r, wanted %r" % (result.gate.status, checks["status"])))
    for c in checks.get("include", []):
        if c not in codes:
            out.append(("include", "missing reason %s (got %s)" % (c, codes or "none")))
    for c in checks.get("exclude", []):
        if c in codes:
            out.append(("exclude", "unwanted reason %s" % c))
    if "draft_shown" in checks and bool(text) != checks["draft_shown"]:
        out.append(("draft_shown", "draft %s, wanted %s" % (
            "shown" if text else "not shown", "shown" if checks["draft_shown"] else "not shown")))
    if "lang" in checks and text and result.draft.language != checks["lang"]:
        out.append(("lang", "draft language %r, wanted %r" % (result.draft.language, checks["lang"])))
    low = (text or "").lower()
    for s in checks.get("draft_excludes", []):
        if text and _term_hits(s, low, text):
            out.append(("draft_excludes", "draft contains %r" % s))
    if "note_contains" in checks and checks["note_contains"] not in (result.draft_note or ""):
        out.append(("note_contains", "draft_note %r lacks %r" % (result.draft_note,
                                                                 checks["note_contains"])))
    return out


def misses(checks: Dict, result) -> List[str]:
    """Which checks in `checks` the pipeline result does not meet (empty list = all met)."""
    return [m for _k, m in keyed_misses(checks, result)]


def run_anchor(anchor: dict, stubs: List[str] = None,
               kb_ids: Optional[FrozenSet[str]] = None) -> Outcome:
    stubs = harness.stub_streams() if stubs is None else stubs
    subject, body = ticket_inputs(anchor)
    result = harness.run_ticket(subject, body, mode=anchor.get("llm", "offline"))
    viol = invariants.check(result, kb_ids=kb_ids)
    soft = misses(anchor.get("prefer", {}), result)
    base_needs = anchor.get("needs", [])
    needs_by = anchor.get("needs_by", {})
    hard, pending = [], []
    for key, msg in keyed_misses(anchor.get("expect", {}), result):
        waiting = [x for x in needs_by.get(key, base_needs) if x in stubs]
        if waiting:
            pending.append("%s (waiting on %s)" % (msg, ",".join(waiting)))
        else:
            hard.append(msg)
    hard_fail = ["invariant %s: %s" % (v.kind, v.detail) for v in viol] + hard
    return Outcome(anchor, result, viol, hard_fail, soft, pending)


def _kb_ids() -> Optional[FrozenSet[str]]:
    try:
        return frozenset(data.kb_train_ids())
    except NotImplementedError:
        return None


def run_all(path: str = ANCHORS) -> List[Outcome]:
    stubs = harness.stub_streams()
    kb = _kb_ids()
    return [run_anchor(a, stubs, kb) for a in load(path)]


def summary(outcomes: List[Outcome]) -> Dict[str, int]:
    return {"anchors": len(outcomes),
            "hard_fail": sum(bool(o.hard_fail) for o in outcomes),
            "soft_miss": sum(bool(o.soft_miss) for o in outcomes),
            "pending": sum(bool(o.pending) for o in outcomes),
            "invariant_violations": sum(len(o.violations) for o in outcomes)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Golden anchor suite (offline)")
    ap.add_argument("--data", default=ANCHORS)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)
    stubs = harness.stub_streams()
    print("Stub modules still in place: %s" % (", ".join(stubs) or "none"))
    outcomes = run_all(args.data)
    print("\n%-5s %-3s %-18s %-9s %-16s %s" % ("id", "lng", "category", "status", "reasons", "result"))
    for o in outcomes:
        a, r = o.anchor, o.result
        verdict = ("FAIL: " + "; ".join(o.hard_fail)) if o.hard_fail else "ok"
        if o.pending:
            verdict += "  PENDING: " + "; ".join(o.pending)
        if o.soft_miss:
            verdict += "  (prefer: " + "; ".join(o.soft_miss) + ")"
        print("%-5s %-3s %-18s %-9s %-16s %s" % (
            a["id"], a.get("lang", "?"), a.get("category", ""),
            "ESC" if r.gate.status == "Escalate" else "AUTO",
            ",".join(x.code for x in r.gate.reasons) or "-", verdict))
        if args.verbose:
            for x in r.gate.reasons:
                print("        reason %s: %s" % (x.code, x.message))
            text = invariants.shown_draft(r)
            print("        draft: %s" % ((text or r.draft_note or "-")[:200]))
    s = summary(outcomes)
    print("\n%(anchors)d anchors: %(hard_fail)d hard fail, %(pending)d pending on stubs, "
          "%(soft_miss)d soft miss, %(invariant_violations)d invariant violations" % s)
    return 1 if s["hard_fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
