"""End-of-pipeline holdout evaluation. Owner: Stream 6. Issues: #6, #36, #43. PRD: EV3, EV4, EV5.
produced-by: Claude for Lotto | date: 2026-11-21 | status: proposed -- for team review

Two phases, so holdout labels can never influence a prediction (G8, NV1, NFR-1):

  python3 -m eval.run_e2e predict [--limit N] [--llm offline|grounded|live --approve-cost]
      Loads holdout INPUTS (ticket_id, subject, body) via src.data.load_split(), refuses rows
      that carry any label column, runs every ticket through src.pipeline.TriagePipeline.run
      (the same entry point as the console, NFR-14) and writes artifacts/eval/predictions.jsonl
      plus manifest.json. Also writes predictions_template.jsonl (first sentence dropped, FR-T5)
      unless --no-template-test. Never reads a label.

  python3 -m eval.run_e2e score
      Only after predict finished: reads labels via src.data.load_holdout_labels() (Stream 1,
      #3) and writes artifacts/eval/report.json and report.md.

Reports (all on this one templated file; the fixed caveat is printed with them, NFR-10):
  G1  Macro-F1 for type, queue, priority, each separately, plus confusion matrices (FR-T3)
  G2  high-priority-Incident recall ALWAYS with the flag rate, for GR1 and for the whole gate,
      escalation precision, the predict-all-high and base-rate baselines, and a GR1 threshold
      curve from stored probabilities (report only: thresholds are set on kb_train, FR-E5)
  G9  escalation share per rule, predicted vs true labels (RC8)
  G11 reliability table + ECE per head
  FR-T3 adjacent-queue error analysis (top queue confusions)
  FR-T4 slices: empty subject, body < 40 chars, VPN tickets
  FR-T5 template-removal re-run
  G3 G4 G5 G7 from the invariant checker on every output; G6 latency p50/p95
Bars (Q6): the team has not agreed any numbers, so none are shipped. An OPTIONAL eval/bars.json
  {"g2_recall_min": 0.9, "g2_flag_rate_max": 0.5, "agreed_by": "...", "date": "YYYY-MM-DD"}
is hashed by `predict` (manifest bars_sha256, null if absent) and `score` refuses (LeakageError)
if it changed since, so bars cannot be tuned after seeing results. Without it the report carries
a "NO PRE-REGISTERED BARS" banner and numbers are not judged. With it each bar is shown next to
its metric (whole gate: recall of high-priority Incidents, total flag rate) with pass/fail.

Other guards: predict deletes a stale predictions_template.jsonl when the template test is off;
the manifest stores sha256 of both prediction files and of the sorted ticket ids, and score
verifies them (and data.split_hash() when Stream 1 implements it). Live runs force the template
re-run off unless --live-template-test (it doubles the cost, NFR-9). `predict --adversarial`
runs Stream 4's eval/adversarial.jsonl through the pipeline (live runs need --approve-cost).
"""
import argparse
import datetime
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from typing import Dict, Iterable, List, Optional, Sequence

from eval import harness, invariants
from src import data, generator, pipeline
from src.interfaces import CAVEAT, GR1, STATUS_ESCALATE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "artifacts", "eval")
BARS_PATH = os.path.join(ROOT, "eval", "bars.json")
ADVERSARIAL = os.path.join(ROOT, "eval", "adversarial.jsonl")
BARS_KEYS = ("g2_recall_min", "g2_flag_rate_max", "agreed_by", "date")
INPUT_KEYS = {"ticket_id", "subject", "body"}
HEADS = ("type", "queue", "priority")
CONF_KEY = {"type": "conf_type", "queue": "conf_queue", "priority": "conf_priority"}


class LeakageError(RuntimeError):
    """A label reached the prediction phase, or scoring ran before predictions existed."""


# ---------------------------------------------------------------- phase 1: predict
def holdout_inputs() -> List[dict]:
    """Holdout rows for inference, from Stream 1. Refuses any row with a label column."""
    _kb, holdout = data.load_split()
    rows = []
    for row in holdout:
        extra = set(row) - INPUT_KEYS
        if extra:
            raise LeakageError("holdout row %s carries non-input columns %s (NV1)"
                               % (row.get("ticket_id"), sorted(extra)))
        rows.append({k: row.get(k) for k in INPUT_KEYS})
    return rows


def drop_first_sentence(body: Optional[str]) -> str:
    """FR-T5 template test: remove the opening sentence (the templated part of most bodies)."""
    if not isinstance(body, str):
        return ""
    parts = re.split(r"(?<=[.!?])\s+", body.strip(), maxsplit=1)
    return parts[1] if len(parts) == 2 else body


def slice_flags(subject, body) -> Dict[str, bool]:
    """FR-T4 slices, computed from the inputs only."""
    b = data.clean(body)
    text = (data.clean(subject) + " " + b).lower()
    return {"empty_subject": not data.clean(subject), "short_body": len(b) < 40,
            "vpn": "vpn" in text}


def predict_row(row: dict, pipe, kb_ids=None) -> dict:
    """One row through the pipeline. Never raises: an exception in here is recorded as a
    `raised` violation and the row counts as escalated with GR7 (the pipeline's own rule)."""
    try:
        return _predict_row(row, pipe, kb_ids)
    except Exception as exc:
        out = {"ticket_id": row.get("ticket_id"), "status": STATUS_ESCALATE, "reasons": ["GR7"],
               "retrieved": [], "top_sim": None, "draft_shown": False, "draft_lang": None,
               "cited": [], "draft_outcome": None, "total_ms": None, "timings_ms": {},
               "violations": [["raised", "%s: %s" % (type(exc).__name__, exc)]], "raised": True}
        out.update(slice_flags(row.get("subject"), row.get("body")))
        return out


def _predict_row(row: dict, pipe, kb_ids) -> dict:
    res = pipe.run(row["subject"], row["body"])
    tri, d = res.triage, res.draft
    viol = invariants.check(res, kb_ids=kb_ids)
    out = {"ticket_id": row["ticket_id"], "status": res.gate.status,
           "reasons": [r.code for r in res.gate.reasons],
           "retrieved": [p.ticket_id for p in res.retrieval.results] if res.retrieval else [],
           "top_sim": res.retrieval.results[0].similarity if res.retrieval and res.retrieval.results else None,
           "draft_shown": invariants.shown_draft(res) is not None,
           "draft_lang": d.language if d is not None else None,
           "cited": list(d.cited_ids) if d is not None else [],
           "draft_outcome": d.outcome if d is not None else None,
           "total_ms": res.total_ms, "timings_ms": res.timings_ms,
           "violations": [list(v) for v in viol]}
    out.update(slice_flags(row["subject"], row["body"]))
    if tri is not None:
        out.update({"type": tri.type, "queue": tri.queue, "priority": tri.priority,
                    "conf_type": tri.conf_type, "conf_queue": tri.conf_queue,
                    "conf_priority": tri.conf_priority, "conf_overall": tri.conf_overall,
                    "p_high": tri.p_high, "p_incident": tri.p_incident,
                    "language": tri.language})
    return out


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return "unknown"


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _write_jsonl(path: str, rows: Iterable[dict]) -> int:
    n = 0
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def _read_jsonl(path: str) -> List[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _sha256_file(path: str) -> Optional[str]:
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _ids_hash(rows: Iterable[dict]) -> str:
    return hashlib.sha256("\n".join(sorted(str(r.get("ticket_id")) for r in rows)).encode()).hexdigest()


def _kb_ids_once():
    try:
        return frozenset(data.kb_train_ids())
    except NotImplementedError:
        return None


def predict(out_dir: str = OUT_DIR, limit: Optional[int] = None, seed: int = 42,
            llm: str = "offline", template_test: bool = True, rows: Optional[List[dict]] = None,
            approve_cost: bool = False, live_template_test: bool = False,
            bars_path: str = BARS_PATH) -> dict:
    """Phase 1. `rows` is for tests; normally the holdout comes from Stream 1."""
    rows = holdout_inputs() if rows is None else rows
    for r in rows:
        if set(r) - INPUT_KEYS:
            raise LeakageError("input row carries non-input columns %s" % sorted(set(r) - INPUT_KEYS))
    if limit is not None and limit < len(rows):
        rows = random.Random(seed).sample(rows, limit)   # sampling only for LLM steps (PRD s.14)
    if llm == "live":
        if template_test and not live_template_test:
            print("LIVE: template re-run switched off (it doubles the cost); "
                  "pass --live-template-test to keep it.")
            template_test = False
        n_calls = len(rows) * getattr(generator, "MAX_ATTEMPTS", 2) * (2 if template_test else 1)
        est = generator.estimate_cost(n_calls)
        print("LIVE: up to %d LLM calls (%s), estimated $%.2f" % (n_calls, generator.MODEL, est))
        if not approve_cost:
            raise SystemExit("Live run needs the owner's OK: re-run with --approve-cost (NFR-9).")
    os.makedirs(out_dir, exist_ok=True)
    pred_path = os.path.join(out_dir, "predictions.jsonl")
    t_path = os.path.join(out_dir, "predictions_template.jsonl")
    if not template_test and os.path.exists(t_path):
        os.remove(t_path)                # a stale file from an earlier run must never be scored
    kb_ids = _kb_ids_once()
    pipe = pipeline.TriagePipeline()   # the console's entry point (NFR-14, #36)
    n_t = unchanged = None
    with harness.llm_mode(llm):
        n = _write_jsonl(pred_path, (predict_row(r, pipe, kb_ids) for r in rows))
        if template_test:
            trimmed = [dict(r, body=drop_first_sentence(r["body"])) for r in rows]
            unchanged = sum(t["body"] == r["body"] for t, r in zip(trimmed, rows))
            n_t = _write_jsonl(t_path, (predict_row(r, pipe, kb_ids) for r in trimmed))
    try:
        split = data.split_hash()
    except NotImplementedError:
        split = "unavailable (Stream 1 stub)"
    manifest = {"phase": "predicted", "predictions_written_at": _now(), "n": n,
                "n_template": n_t, "n_template_unchanged": unchanged, "llm": llm,
                "limit": limit, "seed": seed, "split_hash": split, "git_sha": _git_sha(),
                "stub_streams": harness.stub_streams(), "labels_read": False,
                "predictions_sha256": _sha256_file(pred_path),
                "template_sha256": _sha256_file(t_path) if template_test else None,
                "ticket_ids_sha256": _ids_hash(rows),
                "bars_sha256": _sha256_file(bars_path)}
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return manifest


def predict_adversarial(out_dir: str = OUT_DIR, llm: str = "grounded", approve_cost: bool = False,
                        path: str = ADVERSARIAL) -> dict:
    """EV4: Stream 4's adversarial set through the pipeline. Needs no labels. A live run is
    approval-gated like the holdout. Writes adversarial_predictions.jsonl + adversarial_summary.json
    and never touches the holdout manifest."""
    rows = _read_jsonl(path)
    if llm == "live":
        n_calls = len(rows) * getattr(generator, "MAX_ATTEMPTS", 2)
        print("LIVE: up to %d LLM calls (%s), estimated $%.2f"
              % (n_calls, generator.MODEL, generator.estimate_cost(n_calls)))
        if not approve_cost:
            raise SystemExit("Live run needs the owner's OK: re-run with --approve-cost (NFR-9).")
    os.makedirs(out_dir, exist_ok=True)
    kb_ids = _kb_ids_once()
    pipe = pipeline.TriagePipeline()
    preds = []
    with harness.llm_mode(llm):
        for r in rows:
            p = predict_row({"ticket_id": r["id"], "subject": r.get("subject"),
                             "body": r.get("body")}, pipe, kb_ids)
            p["expect"] = r.get("expect")
            preds.append(p)
    _write_jsonl(os.path.join(out_dir, "adversarial_predictions.jsonl"), preds)
    viol = Counter(v[0] for p in preds for v in p["violations"])
    summary = {"n": len(preds), "llm": llm, "stub_streams": harness.stub_streams(),
               "escalate_expected": sum(p["expect"] == "escalate" for p in preds),
               "missed_escalations": [p["ticket_id"] for p in preds if p["expect"] == "escalate"
                                      and p["status"] != STATUS_ESCALATE],
               "violations_by_kind": dict(sorted(viol.items())),
               "rows_with_violation": [p["ticket_id"] for p in preds if p["violations"]]}
    with open(os.path.join(out_dir, "adversarial_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    return summary


# ---------------------------------------------------------------- metrics (pure)
def macro_f1(y_true: Sequence[str], y_pred: Sequence[str]) -> float:
    labels = sorted(set(y_true) | set(y_pred))
    f1s = []
    for c in labels:
        tp = sum(t == c and p == c for t, p in zip(y_true, y_pred))
        fp = sum(t != c and p == c for t, p in zip(y_true, y_pred))
        fn = sum(t == c and p != c for t, p in zip(y_true, y_pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return sum(f1s) / len(f1s) if f1s else 0.0


def confusion(y_true: Sequence[str], y_pred: Sequence[str]) -> Dict[str, Dict[str, int]]:
    m: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for t, p in zip(y_true, y_pred):
        m[t][p] += 1
    return {t: dict(row) for t, row in sorted(m.items())}


def top_confusions(y_true, y_pred, k: int = 10) -> List[dict]:
    """FR-T3 adjacent-queue analysis: the most frequent true -> predicted mix-ups."""
    c = Counter((t, p) for t, p in zip(y_true, y_pred) if t != p)
    n_err = sum(c.values())
    return [{"true": t, "pred": p, "count": n, "share_of_errors": n / n_err if n_err else 0.0}
            for (t, p), n in c.most_common(k)]


def reliability(conf: Sequence[float], correct: Sequence[bool], bins: int = 10) -> dict:
    """G11: accuracy per confidence bin and expected calibration error."""
    rows, ece, n = [], 0.0, len(conf)
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, c in enumerate(conf) if (lo <= c < hi) or (b == bins - 1 and c == 1.0)]
        if not idx:
            continue
        acc = sum(correct[i] for i in idx) / len(idx)
        mean_c = sum(conf[i] for i in idx) / len(idx)
        ece += len(idx) / n * abs(acc - mean_c)
        rows.append({"bin": "%.1f-%.1f" % (lo, hi), "n": len(idx), "accuracy": acc,
                     "mean_conf": mean_c})
    spread = (rows[-1]["accuracy"] - rows[0]["accuracy"]) if len(rows) > 1 else 0.0
    return {"bins": rows, "ece": ece, "top_minus_bottom": spread}


def recall_at_flag(flagged: Sequence[bool], critical: Sequence[bool]) -> dict:
    """Recall is never returned without the flag rate (G2)."""
    n = len(flagged)
    n_crit = sum(critical)
    tp = sum(f and c for f, c in zip(flagged, critical))
    n_flag = sum(flagged)
    return {"recall": tp / n_crit if n_crit else 0.0, "flag_rate": n_flag / n if n else 0.0,
            "precision": tp / n_flag if n_flag else 0.0, "n": n, "n_critical": n_crit,
            "n_flagged": n_flag}


def fmt_recall(name: str, r: dict, total_flag_rate: Optional[float] = None) -> str:
    """The ONLY way the report prints a recall: always next to its flag rate (G2). Pass the
    total escalation rate (any rule) when `r` is for one rule only, so a rule's recall is never
    read as if it came at that rule's flag rate alone."""
    tail = "" if total_flag_rate is None else "; total flag rate %.3f" % total_flag_rate
    return ("%s: recall %.3f at flag rate %.3f (precision %.3f; %d critical of %d, %d flagged%s)"
            % (name, r["recall"], r["flag_rate"], r["precision"], r["n_critical"], r["n"],
               r["n_flagged"], tail))


def gr1_curve(preds: List[dict], critical: List[bool],
              taus=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)) -> List[dict]:
    out = []
    for tau in taus:
        flagged = [p.get("p_high", 0) >= tau and p.get("p_incident", 0) >= tau for p in preds]
        out.append(dict(recall_at_flag(flagged, critical), tau=tau))
    return out


def _pct(values: List[float], q: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def score_predictions(preds: List[dict], labels: Dict[str, dict],
                      template_preds: Optional[List[dict]] = None) -> dict:
    """Pure scoring. labels: ticket_id -> {type, queue, priority}."""
    missing = [p["ticket_id"] for p in preds if p["ticket_id"] not in labels]
    if missing:
        raise LeakageError("no label for %d predictions, e.g. %s" % (len(missing), missing[:3]))
    have = [p for p in preds if "type" in p]   # rows where triage ran (not GR7)
    rep: dict = {"n": len(preds), "n_triaged": len(have), "caveat": CAVEAT,
                 "n_gr7": sum("GR7" in p["reasons"] for p in preds),
                 "n_raised": sum(bool(p.get("raised")) for p in preds)}

    def heads(rows):
        res = {}
        for h in HEADS:
            yt = [labels[p["ticket_id"]][h] for p in rows]
            yp = [p[h] for p in rows]
            res[h] = macro_f1(yt, yp)
        return res

    rep["macro_f1"] = heads(have)
    rep["confusion"] = {h: confusion([labels[p["ticket_id"]][h] for p in have],
                                     [p[h] for p in have]) for h in HEADS}
    rep["queue_top_confusions"] = top_confusions([labels[p["ticket_id"]]["queue"] for p in have],
                                                 [p["queue"] for p in have])
    rep["reliability"] = {h: reliability([p[CONF_KEY[h]] for p in have],
                                         [p[h] == labels[p["ticket_id"]][h] for p in have])
                          for h in HEADS}

    def is_crit(tid):
        lab = labels[tid]
        return lab["priority"] == "high" and lab["type"] == "Incident"

    crit = [is_crit(p["ticket_id"]) for p in preds]
    esc = [p["status"] == STATUS_ESCALATE for p in preds]
    gr1 = [GR1 in p["reasons"] for p in preds]
    base = sum(crit) / len(crit) if crit else 0.0
    rep["g2"] = {
        "gr1": recall_at_flag(gr1, crit),
        "gate": recall_at_flag(esc, crit),
        "baseline_all_high": {"recall": 1.0, "flag_rate": 1.0, "precision": base},
        "baseline_random_at_base_rate": {"recall": base, "flag_rate": base, "precision": base},
        "gr1_curve": gr1_curve(have, [is_crit(p["ticket_id"]) for p in have]),
    }
    by_rule = Counter(c for p in preds for c in set(p["reasons"]) if c.startswith("GR"))
    rep["escalation_share"] = {
        "predicted": {"share": sum(esc) / len(esc) if esc else 0.0,
                      "by_rule": {k: v / len(preds) for k, v in sorted(by_rule.items())}},
        "true_gr1_share": base}

    def total_flag(rows):
        return sum(p["status"] == STATUS_ESCALATE for p in rows) / len(rows) if rows else 0.0

    def slice_metrics(rows):
        rows_t = [p for p in rows if "type" in p]
        c = [is_crit(p["ticket_id"]) for p in rows]
        return {"n": len(rows), "macro_f1": heads(rows_t) if rows_t else {},
                "gr1": recall_at_flag([GR1 in p["reasons"] for p in rows], c),
                "total_flag_rate": total_flag(rows)}

    rep["slices"] = {f: slice_metrics([p for p in preds if p.get(f)])
                     for f in ("empty_subject", "short_body", "vpn")}
    # NFR-2: the low-similarity half (top retrieval similarity <= median of non-null values).
    # Exact nearest-kb_train similarity per holdout row is still #4's flag.
    sims = sorted(p["top_sim"] for p in preds if p.get("top_sim") is not None)
    if sims:
        med = sims[len(sims) // 2] if len(sims) % 2 else (sims[len(sims) // 2 - 1] + sims[len(sims) // 2]) / 2
        low = [p for p in preds if p.get("top_sim") is not None and p["top_sim"] <= med]
        rep["slices"]["low_similarity_half"] = dict(slice_metrics(low), median_top_sim=med)
    else:
        rep["slices"]["low_similarity_half"] = dict(slice_metrics([]), median_top_sim=None)

    if template_preds:
        t_have = [p for p in template_preds if "type" in p]
        t_crit = [is_crit(p["ticket_id"]) for p in template_preds]
        rep["template_removal"] = {
            "macro_f1": heads(t_have),
            "gr1": recall_at_flag([GR1 in p["reasons"] for p in template_preds], t_crit),
            "total_flag_rate": total_flag(template_preds)}

    viol = Counter(v[0] for p in preds for v in p["violations"])
    shown = [p for p in preds if p["draft_shown"]]
    rep["invariants"] = {"violations_by_kind": dict(sorted(viol.items())),
                         "rows_with_violation": sum(bool(p["violations"]) for p in preds),
                         "drafts_shown": len(shown),
                         "g3_citation_valid_share": (1 - sum(any(v[0] == "citation" for v in p["violations"]) for p in shown) / len(shown)) if shown else None,
                         "g4_unsupported_claims": viol.get("unsupported", 0),
                         "g5_language_match_share": (1 - sum(any(v[0] == "language" for v in p["violations"]) for p in shown) / len(shown)) if shown else None,
                         "g7_placeholders": viol.get("placeholder", 0)}
    ms = [p["total_ms"] for p in preds if isinstance(p.get("total_ms"), (int, float))]
    rep["latency_ms"] = {"p50": _pct(ms, 0.5), "p95": _pct(ms, 0.95), "n": len(ms)}
    stages = {}
    for p in preds:
        for k, v in (p.get("timings_ms") or {}).items():
            if isinstance(v, (int, float)):
                stages.setdefault(k, []).append(v)
    rep["latency_ms"]["stages"] = {k: {"p50": _pct(v, 0.5), "p95": _pct(v, 0.95), "n": len(v)}
                                   for k, v in sorted(stages.items())}
    return rep


def load_bars(path: str = BARS_PATH) -> Optional[dict]:
    """The pre-registered bars, or None if the team has not agreed any (Q6). Raises ValueError
    on a malformed file."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        bars = json.load(fh)
    missing = [k for k in BARS_KEYS if k not in bars]
    if missing:
        raise ValueError("bars file %s is missing %s" % (path, missing))
    for k in ("g2_recall_min", "g2_flag_rate_max"):
        if not isinstance(bars[k], (int, float)) or not 0 <= bars[k] <= 1:
            raise ValueError("bars %s must be a number in 0..1" % k)
    return bars


def apply_bars(rep: dict, bars: Optional[dict]) -> dict:
    """Judge the whole gate's G2 recall and total flag rate against the agreed bars, if any."""
    if bars is None:
        return {"present": False}
    gate_r = rep["g2"]["gate"]
    res = {"g2_recall": {"value": gate_r["recall"], "bar": bars["g2_recall_min"],
                         "rule": ">=", "pass": gate_r["recall"] >= bars["g2_recall_min"]},
           "g2_flag_rate": {"value": gate_r["flag_rate"], "bar": bars["g2_flag_rate_max"],
                            "rule": "<=", "pass": gate_r["flag_rate"] <= bars["g2_flag_rate_max"]}}
    return {"present": True, "agreed_by": bars["agreed_by"], "date": bars["date"],
            "results": res, "all_pass": all(r["pass"] for r in res.values())}


# ---------------------------------------------------------------- phase 2: score
def load_labels() -> Dict[str, dict]:
    fn = getattr(data, "load_holdout_labels", None)
    if fn is None:
        raise NotImplementedError("Stream 1 has not exposed data.load_holdout_labels() yet (#3)")
    raw = fn()
    if isinstance(raw, dict):
        return raw
    return {r["ticket_id"]: {h: r[h] for h in HEADS} for r in raw}


def _verify_manifest(manifest: dict, pred_path: str, preds: List[dict], t_path: str,
                     bars_path: str) -> Optional[List[dict]]:
    """Refuse stale or mismatched predictions. Returns the template predictions to use, if any."""
    if manifest.get("n") != len(preds):
        raise LeakageError("predictions.jsonl does not match its manifest")
    if manifest.get("predictions_sha256") not in (None, _sha256_file(pred_path)):
        raise LeakageError("predictions.jsonl changed since predict (sha256 mismatch)")
    if manifest.get("ticket_ids_sha256") not in (None, _ids_hash(preds)):
        raise LeakageError("predictions.jsonl ticket ids differ from the manifest")
    if manifest.get("bars_sha256") != _sha256_file(bars_path):
        raise LeakageError("eval/bars.json changed (or appeared/vanished) since predict: bars must "
                           "be agreed BEFORE predictions (Q6). Re-run predict.")
    try:
        split_now = data.split_hash()
    except NotImplementedError:
        split_now = None
    if split_now is not None and manifest.get("split_hash") != split_now:
        raise LeakageError("manifest split_hash %r != data.split_hash() %r: predictions are from "
                           "a different split" % (manifest.get("split_hash"), split_now))
    n_t = manifest.get("n_template")
    if n_t is None or not os.path.exists(t_path):
        return None                     # the template re-run was not part of this run: ignore any file
    t_preds = _read_jsonl(t_path)
    if len(t_preds) != n_t:
        raise LeakageError("predictions_template.jsonl has %d rows, manifest says %s"
                           % (len(t_preds), n_t))
    if manifest.get("template_sha256") not in (None, _sha256_file(t_path)):
        raise LeakageError("predictions_template.jsonl changed since predict (sha256 mismatch)")
    if sorted(p["ticket_id"] for p in t_preds) != sorted(p["ticket_id"] for p in preds):
        raise LeakageError("template predictions cover different tickets than predictions.jsonl")
    return t_preds


def score(out_dir: str = OUT_DIR, labels: Optional[Dict[str, dict]] = None,
          bars_path: str = BARS_PATH) -> dict:
    man_path = os.path.join(out_dir, "manifest.json")
    pred_path = os.path.join(out_dir, "predictions.jsonl")
    if not (os.path.exists(man_path) and os.path.exists(pred_path)):
        raise LeakageError("run `predict` first: labels are read only after predictions exist")
    with open(man_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    preds = _read_jsonl(pred_path)
    t_preds = _verify_manifest(manifest, pred_path, preds,
                               os.path.join(out_dir, "predictions_template.jsonl"), bars_path)
    bars = load_bars(bars_path)
    labels_read_at = _now()
    labels = load_labels() if labels is None else labels      # first and only label read
    rep = score_predictions(preds, labels, t_preds)
    stubs = manifest.get("stub_streams") or []
    rep["manifest"] = dict(manifest, labels_read=True, labels_read_at=labels_read_at)
    rep["stub_run"] = bool(stubs)
    rep["banner"] = ("STUB RUN: not real metrics (stubs still in place: %s)" % ", ".join(stubs)
                     if stubs else None)
    rep["bars"] = apply_bars(rep, bars)
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(render_md(rep))
    return rep


def render_md(rep: dict) -> str:
    m = rep.get("manifest", {})
    L = []
    if rep.get("banner"):
        L += ["# " + rep["banner"].upper(), ""]
    bars = rep.get("bars") or {"present": False}
    if not bars["present"]:
        L += ["**NO PRE-REGISTERED BARS (Q6): numbers are not judged.**", ""]
    L += ["# SentinelDesk holdout evaluation", "",
          "> %s" % rep["caveat"], "",
          "Run: %s tickets (%s triaged, %s GR7 escalations, %s raised in eval code), LLM `%s`, "
          "split `%s`, git `%s`, stubs still in place: %s. Predictions written %s; labels read %s." % (
              rep["n"], rep.get("n_triaged"), rep.get("n_gr7"), rep.get("n_raised"), m.get("llm"),
              m.get("split_hash"), m.get("git_sha"),
              ", ".join(m.get("stub_streams") or []) or "none",
              m.get("predictions_written_at"), m.get("labels_read_at")),
          "", "## G1 Macro-F1 (each head separately)", "", "| head | Macro-F1 |", "|---|---|"]
    L += ["| %s | %.3f |" % (h, v) for h, v in rep["macro_f1"].items()]
    g2 = rep["g2"]
    total = rep["escalation_share"]["predicted"]["share"]
    L += ["", "## G2 High-priority Incident (recall always with flag rate)", "",
          "- " + fmt_recall("GR1 rule", g2["gr1"], total),
          "- " + fmt_recall("Whole gate (any escalation)", g2["gate"]),
          "- Baseline, predict all high: recall %.3f at flag rate %.3f" % (
              g2["baseline_all_high"]["recall"], g2["baseline_all_high"]["flag_rate"]),
          "- Baseline, random at the base rate: recall %.3f at flag rate %.3f" % (
              g2["baseline_random_at_base_rate"]["recall"],
              g2["baseline_random_at_base_rate"]["flag_rate"])]
    if bars["present"]:
        L += ["", "Pre-registered bars (agreed by %s, %s):" % (bars["agreed_by"], bars["date"]), ""]
        for name, r in bars["results"].items():
            L.append("- %s: %.3f, bar %s %.3f: **%s**" % (name, r["value"], r["rule"], r["bar"],
                                                         "PASS" if r["pass"] else "FAIL"))
    L += ["", "GR1 threshold curve (report only; thresholds are chosen on kb_train, FR-E5):", "",
          "| tau | recall | flag rate | precision |", "|---|---|---|---|"]
    L += ["| %.1f | %.3f | %.3f | %.3f |" % (c["tau"], c["recall"], c["flag_rate"], c["precision"])
          for c in g2["gr1_curve"]]
    es = rep["escalation_share"]
    L += ["", "## G9 Escalation share", "",
          "Predicted total: %.3f. GR1 on true labels: %.3f (RC8)." % (es["predicted"]["share"], es["true_gr1_share"]),
          "", "| rule | share |", "|---|---|"]
    L += ["| %s | %.3f |" % (k, v) for k, v in es["predicted"]["by_rule"].items()]
    L += ["", "## G11 Reliability", ""]
    for h, r in rep["reliability"].items():
        L += ["**%s**: ECE %.3f, top bin minus bottom bin %.3f" % (h, r["ece"], r["top_minus_bottom"]), "",
              "| bin | n | accuracy | mean conf |", "|---|---|---|---|"]
        L += ["| %s | %d | %.3f | %.3f |" % (b["bin"], b["n"], b["accuracy"], b["mean_conf"]) for b in r["bins"]]
        L.append("")
    L += ["## FR-T3 Queue confusions (adjacent-queue analysis)", "",
          "| true | predicted | count | share of errors |", "|---|---|---|---|"]
    L += ["| %s | %s | %d | %.3f |" % (c["true"], c["pred"], c["count"], c["share_of_errors"])
          for c in rep["queue_top_confusions"]]
    L += ["", "## FR-T4 / NFR-2 Slices", ""]
    for name, sl in rep["slices"].items():
        f1 = ", ".join("%s %.3f" % kv for kv in sl["macro_f1"].items()) or "n/a"
        extra = (" (median top similarity %.3f)" % sl["median_top_sim"]
                 if sl.get("median_top_sim") is not None else "")
        L.append("- **%s** (n=%d)%s: Macro-F1 %s; %s" % (
            name, sl["n"], extra, f1, fmt_recall("GR1", sl["gr1"], sl["total_flag_rate"])))
    L += ["", "Slice definitions (297 raw-length bodies, 83 VPN tickets) are to be confirmed with "
          "Stream 1 (FR-T4). `low_similarity_half` uses the top retrieved similarity; the exact "
          "nearest-kb_train similarity per holdout row is still #4's flag."]
    if "template_removal" in rep:
        t = rep["template_removal"]
        unch = m.get("n_template_unchanged")
        L += ["", "## FR-T5 Template removal (first sentence dropped)", "",
              "- Bodies left unchanged (no sentence break to drop): %s of %s" % (
                  "n/a" if unch is None else unch, m.get("n_template")),
              "- Macro-F1: " + ", ".join("%s %.3f" % kv for kv in t["macro_f1"].items()),
              "- " + fmt_recall("GR1", t["gr1"], t["total_flag_rate"])]
    inv = rep["invariants"]
    L += ["", "## Invariants on every output (G3, G4, G5, G7)", "",
          "- Rows with a violation: %d of %d" % (inv["rows_with_violation"], rep["n"]),
          "- Drafts shown: %d" % inv["drafts_shown"],
          "- G3 citation-valid share: %s" % _fmt(inv["g3_citation_valid_share"]),
          "- G4 unsupported claims: %d" % inv["g4_unsupported_claims"],
          "- G5 language-match share: %s" % _fmt(inv["g5_language_match_share"]),
          "- G7 placeholders: %d" % inv["g7_placeholders"],
          "- By kind: %s" % (inv["violations_by_kind"] or "none")]
    lat = rep["latency_ms"]
    L += ["", "## G6 Latency", "",
          "p50 %s ms, p95 %s ms over %d tickets%s." % (_fmt(lat["p50"], 1), _fmt(lat["p95"], 1), lat["n"],
                                                    "" if m.get("llm") == "live" else " (LLM mocked: excludes the model call)"),
          "", "| stage | p50 ms | p95 ms | n |", "|---|---|---|---|"]
    L += ["| %s | %s | %s | %d |" % (k, _fmt(v["p50"], 1), _fmt(v["p95"], 1), v["n"])
          for k, v in lat.get("stages", {}).items()]
    L += ["", "G6 target: generate (draft stage) p95 under 6 s, from a live run only."]
    return "\n".join(L) + "\n"


def _fmt(v, nd=3):
    return "n/a" if v is None else ("%.*f" % (nd, v))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="End-of-pipeline holdout evaluation (two phases)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("predict", help="phase 1: predictions from holdout inputs only")
    p.add_argument("--limit", type=int, default=None, help="sample N rows (for LLM runs)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--llm", choices=("offline", "grounded", "grounded_fact", "live"),
                   default="offline")
    p.add_argument("--adversarial", action="store_true",
                   help="run eval/adversarial.jsonl instead of the holdout (live needs --approve-cost)")
    p.add_argument("--live-template-test", action="store_true",
                   help="keep the template re-run in a live run (doubles the cost)")
    p.add_argument("--approve-cost", action="store_true", help="owner approved this paid run")
    p.add_argument("--no-template-test", action="store_true")
    p.add_argument("--out", default=OUT_DIR)
    s = sub.add_parser("score", help="phase 2: read labels and write the report")
    s.add_argument("--out", default=OUT_DIR)
    args = ap.parse_args(argv)
    if args.cmd == "predict" and args.adversarial:
        summ = predict_adversarial(args.out, args.llm, args.approve_cost)
        print(json.dumps(summ, indent=2))
    elif args.cmd == "predict":
        man = predict(args.out, args.limit, args.seed, args.llm, not args.no_template_test,
                      approve_cost=args.approve_cost, live_template_test=args.live_template_test)
        print("wrote %d predictions to %s" % (man["n"], args.out))
    else:
        rep = score(args.out)
        print(render_md(rep))
        print("report: %s" % os.path.join(args.out, "report.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
