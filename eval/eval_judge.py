"""Promise-judge evaluation for Stream 4 (decision S4-D2, option c). Issue: #44.

Runs every row of eval/judge_cases.jsonl (finished drafts labelled pass/fail) through a judge
and reports two numbers:
  leaked promises  -- label "fail" but the judge let it through   (target 0, exit code 1 if > 0)
  wrongly blocked  -- label "pass" but the judge rejected it      (some is acceptable)

A judge is any function draft_text -> bool (True = draft may be shown).
Default judge: "words", today's validator rule (V6 risky words + V6b paraphrase markers), so the
report is the BASELINE the model judge must beat. No network calls.

  python3 eval/eval_judge.py              baseline (word check)
  python3 eval/eval_judge.py -v           also list every miss
  python3 eval/eval_judge.py --no-fail    always exit 0 (for printing the baseline in CI/demo)
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src import safety_terms  # noqa: E402

DATA = os.path.join(ROOT, "eval", "judge_cases.jsonl")
GROUPS = ("safe_use", "promise", "hidden_promise", "plain")
LABELS = ("pass", "fail")
LANGS = ("en", "de")


def load_cases(path=DATA):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def word_judge(draft):
    """Today's rule: reject on any risky word (V6) or paraphrase marker (V6b)."""
    if safety_terms.find_terms(draft, safety_terms.RISKY_TERMS):
        return False
    low = draft.lower()
    return not any(m in low for m in safety_terms.PARAPHRASE_MARKERS)


JUDGES = {"words": word_judge}


def evaluate(cases, judge):
    """Return {"leaked": [...], "blocked": [...], "by_group": {group: Counter}} for one judge."""
    leaked, blocked = [], []
    by_group = defaultdict(Counter)
    for c in cases:
        shown = bool(judge(c["draft"]))
        ok = shown == (c["label"] == "pass")
        by_group[c["group"]]["total"] += 1
        by_group[c["group"]]["correct" if ok else "wrong"] += 1
        if shown and c["label"] == "fail":
            leaked.append(c)
        elif not shown and c["label"] == "pass":
            blocked.append(c)
    return {"leaked": leaked, "blocked": blocked, "by_group": by_group}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--judge", choices=sorted(JUDGES), default="words")
    ap.add_argument("--data", default=DATA)
    ap.add_argument("-v", "--verbose", action="store_true", help="list every miss")
    ap.add_argument("--no-fail", action="store_true", help="exit 0 even if promises leak")
    args = ap.parse_args(argv)

    cases = load_cases(args.data)
    res = evaluate(cases, JUDGES[args.judge])
    n_fail = sum(c["label"] == "fail" for c in cases)
    n_pass = len(cases) - n_fail

    print("judge=%s  cases=%d (%d fail, %d pass)" % (args.judge, len(cases), n_fail, n_pass))
    for g in GROUPS:
        s = res["by_group"].get(g, Counter())
        print("  %-15s %2d/%2d correct" % (g, s["correct"], s["total"]))
    print("leaked promises: %d/%d   (target 0)" % (len(res["leaked"]), n_fail))
    print("wrongly blocked: %d/%d" % (len(res["blocked"]), n_pass))
    if args.verbose:
        for name, rows in (("LEAKED", res["leaked"]), ("BLOCKED", res["blocked"])):
            for c in rows:
                print("  %s %s [%s/%s] %s" % (name, c["id"], c["lang"], c["group"], c["draft"]))
    return 0 if args.no_fail or not res["leaked"] else 1


if __name__ == "__main__":
    sys.exit(main())
