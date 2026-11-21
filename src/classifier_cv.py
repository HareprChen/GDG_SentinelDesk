"""Cross-validated report for the triage classifier, on kb_train ONLY. Owner: Stream 2.
Issues: #8 (metrics), #9 (reliability table), #11 (GR6 share), #12 (threshold sweeps).

Every number here comes from out-of-fold predictions inside kb_train: each row is predicted by a
model that never saw it. The holdout (test.csv) is NOT read; Stream 6 scores it (FR-E5, NV1).

Run:  python -m src.classifier_cv [folds]      -> artifacts/triage_cv_report.json + printed summary
"""
import json
import sys
import time
from typing import Dict, List

from . import classifier, gate
from .classifier import HEADS, HIGH, INCIDENT

REPORT_PATH = classifier.REPO / "artifacts" / "triage_cv_report.json"
OOF_PATH = classifier.REPO / "artifacts" / "triage_cv_oof.json"   # per-row out-of-fold probs
BINS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0001)


def out_of_fold(rows: List[dict], folds: int = 3, seed: int = 42) -> List[Dict[str, Dict[str, float]]]:
    """For every row: {head: {label: prob}} from a model trained on the other folds."""
    from sklearn.model_selection import KFold
    from .data import ticket_text
    out: List[dict] = [None] * len(rows)
    texts = [ticket_text(r.get("subject"), r.get("body")) for r in rows]
    for k, (tr, te) in enumerate(KFold(folds, shuffle=True, random_state=seed).split(rows)):
        t = time.perf_counter()
        model = classifier.train([rows[i] for i in tr])
        probs = model.predict_proba([texts[i] for i in te])
        for j, i in enumerate(te):
            out[i] = {h: probs[h][j] for h in HEADS}
        print("  fold %d/%d done in %.0fs" % (k + 1, folds, time.perf_counter() - t), flush=True)
    return out


def _macro_f1(y: List[str], p: List[str]) -> float:
    from sklearn.metrics import f1_score
    return float(f1_score(y, p, average="macro"))


def reliability(conf: List[float], correct: List[bool]) -> List[dict]:
    """Bins of predicted confidence vs actual accuracy (#9)."""
    table = []
    for lo, hi in zip(BINS, BINS[1:]):
        idx = [i for i, c in enumerate(conf) if lo <= c < hi]
        if idx:
            table.append({"bin": "%.1f-%.1f" % (lo, min(hi, 1.0)), "n": len(idx),
                          "mean_conf": round(sum(conf[i] for i in idx) / len(idx), 3),
                          "accuracy": round(sum(correct[i] for i in idx) / len(idx), 3)})
    return table


def report(rows: List[dict], oof: List[dict]) -> dict:
    n = len(rows)
    best = [{h: max(p[h].items(), key=lambda kv: kv[1]) for h in HEADS} for p in oof]
    res: dict = {"n_rows": n, "basis": "out-of-fold on kb_train only (holdout not read)",
                 "split_hash": classifier._split_hash()}
    # #8: macro-F1 per head (brief) and accuracy
    res["macro_f1"] = {h: round(_macro_f1([r[h] for r in rows], [b[h][0] for b in best]), 3)
                       for h in HEADS}
    res["accuracy"] = {h: round(sum(r[h] == b[h][0] for r, b in zip(rows, best)) / n, 3)
                       for h in HEADS}
    # #9: reliability per head and for conf_overall (min of heads; "all three right")
    res["reliability"] = {}
    for h in HEADS:
        res["reliability"][h] = reliability([b[h][1] for b in best],
                                            [r[h] == b[h][0] for r, b in zip(rows, best)])
    overall = [min(b[h][1] for h in HEADS) for b in best]
    all_right = [all(r[h] == b[h][0] for h in HEADS) for r, b in zip(rows, best)]
    res["reliability"]["overall"] = reliability(overall, all_right)
    tab = res["reliability"]["overall"]
    gap = tab[-1]["accuracy"] - tab[0]["accuracy"] if len(tab) >= 2 else 0.0
    res["cut5"] = {"top_minus_lowest_bin_accuracy": round(gap, 3),
                   "confidence_is_informative": gap >= 0.15,
                   "rule": "#9: top bin at least 0.15 above lowest bin, else 'indicative only'"}
    # #12: GR1 sweep (true high-Incident recall vs share flagged), GR2 sweep (share escalated)
    true_hi = [r["priority"] == HIGH and r["type"] == INCIDENT for r in rows]
    n_true = sum(true_hi)
    res["true_high_incident_share"] = round(n_true / n, 4)
    sweep = []
    for tau in (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6):
        flag = [p["priority"].get(HIGH, 0) >= tau and p["type"].get(INCIDENT, 0) >= tau for p in oof]
        hit = sum(f and t for f, t in zip(flag, true_hi))
        sweep.append({"tau_gr1": tau, "recall_high_incident": round(hit / n_true, 3),
                      "precision": round(hit / max(1, sum(flag)), 3),
                      "flag_share": round(sum(flag) / n, 3)})
    res["gr1_sweep"] = sweep
    res["gr2_sweep"] = [{"conf_floor": tau, "escalated_share": round(sum(c < tau for c in overall) / n, 3),
                         "accuracy_of_kept": round(sum(a for a, c in zip(all_right, overall) if c >= tau)
                                                   / max(1, sum(c >= tau for c in overall)), 3)}
                        for tau in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5)]
    # #11: how many kb_train tickets GR6 (thin) would catch at the placeholder word count
    thin = [gate.thin_description(r.get("subject"), r.get("body")) is not None for r in rows]
    res["gr6"] = {"min_text_words": gate.MIN_TEXT_WORDS, "share_thin": round(sum(thin) / n, 4),
                  "n_thin": sum(thin)}
    return res


def main(argv) -> int:
    folds = int(argv[0]) if argv else 3
    rows = classifier.kb_train_rows()
    print("kb_train rows: %d; %d-fold out-of-fold predictions..." % (len(rows), folds), flush=True)
    oof = out_of_fold(rows, folds)
    # Keep the per-row out-of-fold probabilities (kb_train only, git-ignored) so threshold
    # questions can be answered without retraining.
    OOF_PATH.write_text(json.dumps([{"ticket_id": r.get("ticket_id"), **p}
                                    for r, p in zip(rows, oof)]), encoding="utf-8")
    res = report(rows, oof)
    res["folds"] = folds
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("macro_f1", "accuracy", "cut5", "gr6")}, indent=2))
    print("report:", REPORT_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
