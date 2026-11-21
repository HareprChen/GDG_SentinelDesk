"""Language report for #10 (FR-G4, NFR-4, G5). Owner: Stream 2. Reads kb_train ONLY.

Part 1, detector: detect_language() on every kb_train ticket, compared with the dataset's
`language` column. That column is a NOISY reference (wrong in about 1 in 8 rows), used here for
evaluation only, never at inference (FR-T2). Disagreements are listed for a human to read.

Part 2, drafts (#10 box 2): tickets go through the shared pipeline with the eval harness's
scripted well-behaved model ("grounded" mode: no network, no cost). For every shown draft we
check that its language equals the detected language ("unknown" -> English, as the generator
does) and that the draft text itself reads as that language. en and de are reported apart.
This checks the WIRING. Whether a real LLM obeys the language is the live check (#10, with an
API key and the team's OK).

Run:  python -m eval.language_report [n_per_language]   (default 200)
Writes artifacts/language_report.json (git-ignored) and prints a summary.
"""
import collections
import json
import random
import sys
import time

from src import classifier, triage, validator
from src.data import ticket_text
from src.interfaces import LANG_DE, LANG_EN, LANG_UNKNOWN

from . import harness

REPORT = classifier.REPO / "artifacts" / "language_report.json"


def detector_part(rows):
    det = [triage.detect_language(ticket_text(r.get("subject"), r.get("body"))) for r in rows]
    pairs = collections.Counter((r.get("language"), d[0]) for r, d in zip(rows, det))
    out = {"backend": triage.LANG_BACKEND, "n": len(rows),
           "by_label_and_detected": {"%s->%s" % k: v for k, v in sorted(pairs.items())},
           "unknown_ids": [r["ticket_id"] for r, d in zip(rows, det) if d[0] == LANG_UNKNOWN],
           "en_label_read_as_de": [r["ticket_id"] for r, d in zip(rows, det)
                                   if r.get("language") == LANG_EN and d[0] == LANG_DE]}
    for lab in (LANG_EN, LANG_DE):
        idx = [i for i, r in enumerate(rows) if r.get("language") == lab]
        out["agree_with_label_" + lab] = round(sum(det[i][0] == lab for i in idx) / max(1, len(idx)), 4)
    return out, det


def draft_part(rows, det, n_per_lang, seed=42):
    rng = random.Random(seed)
    pools = {lg: [i for i, d in enumerate(det) if d[0] == lg] for lg in (LANG_EN, LANG_DE, LANG_UNKNOWN)}
    picked = {lg: rng.sample(p, min(n_per_lang, len(p))) for lg, p in pools.items()}
    res = {}
    for lg, idx in picked.items():
        c = collections.Counter()
        bad = []
        for i in idx:
            r = rows[i]
            out = harness.run_ticket(r.get("subject"), r.get("body"), mode="grounded")
            c["tickets"] += 1
            if out.triage is None or out.triage.language != lg:
                c["triage_language_changed"] += 1      # pipeline must see the same detection
            d = out.draft
            if d is None or not d.draft:
                c["no_draft_shown"] += 1               # escalated or withheld: nothing to check
                continue
            expected = lg if lg in (LANG_EN, LANG_DE) else LANG_EN
            c["drafts"] += 1
            text_lang = validator.detect_draft_language(d.draft)
            ok = d.language == expected and text_lang in (expected, LANG_UNKNOWN)
            c["match" if ok else "mismatch"] += 1
            if not ok:
                bad.append({"ticket_id": r["ticket_id"], "detected": lg, "draft_language": d.language,
                            "text_reads_as": text_lang})
        res[lg] = dict(c, match_rate=round(c["match"] / c["drafts"], 4) if c["drafts"] else None,
                       mismatches=bad[:20])
    # Operator override reaches the draft (FR-G4): force German on English tickets.
    c = collections.Counter()
    for i in picked[LANG_EN][:50]:
        r = rows[i]
        out = harness.run_ticket(r.get("subject"), r.get("body"), mode="grounded", language_override=LANG_DE)
        if out.draft and out.draft.draft:
            c["drafts"] += 1
            c["de" if out.draft.language == LANG_DE else "other"] += 1
    res["override_en_to_de"] = dict(c)
    return res


def main(argv):
    n = int(argv[0]) if argv else 200
    rows = classifier.kb_train_rows()
    t = time.perf_counter()
    det_report, det = detector_part(rows)
    print("detector: %d tickets in %.0fs" % (len(rows), time.perf_counter() - t), flush=True)
    t = time.perf_counter()
    drafts = draft_part(rows, det, n)
    print("drafts: done in %.0fs" % (time.perf_counter() - t), flush=True)
    report = {"basis": "kb_train only; drafts from the harness's scripted model (grounded mode)",
              "detector": det_report, "drafts": drafts}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = {k: det_report[k] for k in ("backend", "agree_with_label_en", "agree_with_label_de",
                                           "by_label_and_detected")}
    summary["unknown_count"] = len(det_report["unknown_ids"])
    summary["drafts"] = {k: {kk: vv for kk, vv in v.items() if kk != "mismatches"} for k, v in drafts.items()}
    print(json.dumps(summary, indent=2))
    print("report:", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
