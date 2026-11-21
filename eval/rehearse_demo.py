"""Demo rehearsal for the 5-minute live demo (PRD NFR-12, NFR-13 DM1-DM5, DP6). Issue #28.

Runs the exact tickets the presenter pastes (eval/demo_tickets.jsonl) through
src.pipeline.TriagePipeline.run -- the same entry point the console uses (NFR-14) -- several
times in a row, checks each one still does what the demo script says, and times it. It also
checks the things that make a live demo fail before anyone types: trained model present,
which streams are still stubs, holdout report present for DM5, Gemini key for a live draft.

  python3 -m eval.rehearse_demo                 # offline, scripted grounded LLM, 2 passes (DP6)
  python3 -m eval.rehearse_demo --llm offline   # model down: drafts withheld, gate unchanged
  python3 -m eval.rehearse_demo --llm live      # real Gemini (small cost: ~8 calls per pass)
  python3 -m eval.rehearse_demo --passes 3 --out artifacts/demo/rehearsal.md

Exit 1 if any demo-path ticket (DM2-DM4) misses its expectation in any pass. Backup tickets are
reported but only warn. This does not replace the timed run on the live UI with a stopwatch:
the human checklist in docs/launch/demo_runbook.md covers that.
"""
import argparse
import datetime
import json
import os
import sys
import time
from typing import List, Optional

from eval import harness, invariants
from src import classifier, generator, pipeline
from src.console import HOLDOUT_REPORT
from src.interfaces import PipelineResult

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICKETS = os.path.join(ROOT, "eval", "demo_tickets.jsonl")
DEFAULT_OUT = os.path.join(ROOT, "artifacts", "demo", "rehearsal.md")
DEMO_BUDGET_S = 300   # NFR-12: 5 minutes
DRAFT_MODES = ("grounded", "grounded_fact", "echo", "live")   # modes in which a draft can show


def load_tickets(path: str = TICKETS) -> List[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def check(ticket: dict, result: PipelineResult, llm: str) -> List[str]:
    """Problems with one result, against the ticket's `expect`. Empty list = as scripted.
    A draft is only required when the LLM mode can produce one; with the model down the
    expected outcome is the fallback (gate and precedents shown, draft withheld)."""
    exp = ticket.get("expect", {})
    problems = []
    if exp.get("status") and result.gate.status != exp["status"]:
        problems.append("status %r, expected %r" % (result.gate.status, exp["status"]))
    codes = [r.code for r in result.gate.reasons]
    for code in exp.get("reasons", []):
        if code not in codes:
            problems.append("reason %s missing (got %s)" % (code, codes or "none"))
    shown = invariants.shown_draft(result)
    if exp.get("draft_shown") is False and shown:
        problems.append("a draft is shown on an escalated demo ticket")
    if exp.get("draft_shown") is True and llm in DRAFT_MODES:
        if not shown:
            problems.append("no draft shown (%s)" % (result.draft_note or "no note"))
        elif exp.get("draft_lang") and result.draft.language != exp["draft_lang"]:
            problems.append("draft language %s, expected %s"
                            % (result.draft.language, exp["draft_lang"]))
        elif not result.draft.cited_ids:
            problems.append("draft has no citations")
    for kind, detail in invariants.check(result):
        problems.append("invariant %s: %s" % (kind, detail))
    return problems


def preflight(llm: str) -> List[str]:
    """Things to fix before going on stage. Warnings, not failures."""
    notes = []
    if not classifier.MODEL_PATH.is_file():
        notes.append("Trained triage model missing (%s): run `python3 -m src.classifier train`."
                     % os.path.relpath(classifier.MODEL_PATH, ROOT))
    stubs = harness.stub_streams()
    if stubs:
        notes.append("Still stubbed: %s. Demo labels/precedents come from placeholders "
                     "(S3 stub = fake precedent ids, so DM3's citation click shows stub text)."
                     % ", ".join(stubs))
    if not HOLDOUT_REPORT.is_file():
        notes.append("No holdout report for DM5: run `python3 -m eval.run_e2e predict` "
                     "then `python3 -m eval.run_e2e score`.")
    generator._load_dotenv()
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        notes.append("GEMINI_API_KEY not set (env or .env): the live console will show the "
                     "'No draft available' fallback on DM3/DM4 instead of a draft.")
    if llm != "live":
        notes.append("LLM mode %r is scripted: this rehearsal proves the gate, retrieval and "
                     "validator path, not live Gemini wording or latency." % llm)
    return notes


def rehearse(tickets: List[dict], llm: str, passes: int) -> dict:
    pipe = pipeline.TriagePipeline()
    runs = []
    with harness.llm_mode(llm):
        pipe.run("warm-up", "Warm-up ticket so model loading is not timed.")
        for n in range(1, passes + 1):
            for t in tickets:
                start = time.perf_counter()
                res = pipe.run(t.get("subject") or None, t.get("body"))
                wall = time.perf_counter() - start
                runs.append({"pass": n, "id": t["id"], "step": t["step"],
                             "demo_path": t["step"] != "backup",
                             "status": res.gate.status,
                             "reasons": [r.code for r in res.gate.reasons],
                             "draft": "shown" if invariants.shown_draft(res) else
                             (res.draft_note or "none"),
                             "seconds": wall, "problems": check(t, res, llm)})
    failed = [r for r in runs if r["demo_path"] and r["problems"]]
    return {"runs": runs, "failed": failed,
            "warned": [r for r in runs if not r["demo_path"] and r["problems"]]}


def report_md(tickets: List[dict], out: dict, llm: str, passes: int, notes: List[str]) -> str:
    planned = sum(t.get("seconds", 0) for t in tickets) + 30 + 60   # + DM1 slide + DM5 metrics
    lines = ["# Demo rehearsal (automated)", "",
             "Run %s, LLM mode `%s`, %d pass(es), via `TriagePipeline.run` (NFR-14)."
             % (datetime.datetime.now().isoformat(timespec="seconds"), llm, passes), "",
             "Planned demo time DM1-DM5: %d s of the %d s budget (NFR-12)."
             % (planned, DEMO_BUDGET_S), "",
             "**Result: %s**" % ("PASS: every demo-path ticket behaved as scripted in every pass"
                                 if not out["failed"] else
                                 "FAIL: %d demo-path run(s) off script" % len(out["failed"])), ""]
    if notes:
        lines += ["## Before going on stage", ""] + ["- " + n for n in notes] + [""]
    lines += ["## Runs", "", "| pass | ticket | step | status | reasons | draft | s | problems |",
              "|---|---|---|---|---|---|---|---|"]
    for r in out["runs"]:
        lines.append("| %d | %s | %s | %s | %s | %s | %.2f | %s |" % (
            r["pass"], r["id"], r["step"], r["status"], ", ".join(r["reasons"]) or "-",
            r["draft"], r["seconds"], "; ".join(r["problems"]) or "ok"))
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--llm", default="grounded", choices=harness.LLM_MODES)
    ap.add_argument("--passes", type=int, default=2, help="DP6: run the demo twice")
    ap.add_argument("--tickets", default=TICKETS)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    tickets = load_tickets(args.tickets)
    notes = preflight(args.llm)
    out = rehearse(tickets, args.llm, args.passes)
    md = report_md(tickets, out, args.llm, args.passes, notes)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    print("wrote %s" % args.out)
    return 1 if out["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
