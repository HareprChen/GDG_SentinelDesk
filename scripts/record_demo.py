"""Run the real pipeline on eval/demo_tickets.jsonl and write site/assets/demo-data.js for the project page.

Usage (after scripts/train.py): python scripts/record_demo.py . site/assets/demo-data.js
"""
import json, sys, time
from pathlib import Path
repo = Path(sys.argv[1]); out = Path(sys.argv[2])
sys.path.insert(0, str(repo))
import os; os.chdir(repo)
from src import offline; offline.apply()
from src.pipeline import run
from src import gate
from src.console import ticket_summary

tickets = [json.loads(l) for l in open(repo / "eval/demo_tickets.jsonl", encoding="utf-8")]
run(None, "warm up the models before timing")  # first call loads the embedding model
rows = []
for t in tickets:
    r = run(t["subject"] or None, t["body"])
    v = ticket_summary(r)
    tri = r.triage
    rows.append({
        "id": t["id"], "subject": t["subject"], "body": t["body"],
        "expect": t["expect"], "status": v["status"],
        "reasons": v["reasons"],
        "labels": {"type": v["type"], "queue": v["queue"], "priority": v["priority"]},
        "confidence": v["confidence"],
        "p_high": tri.p_high if tri else None, "p_incident": tri.p_incident if tri else None,
        "language": v["language"], "language_confidence": v["language_confidence"],
        "precedents": [
            {"ticket_id": p.ticket_id, "similarity": round(p.similarity, 4), "snippet": p.snippet}
            for p in (r.retrieval.results if r.retrieval else [])
        ],
        "draft": v["draft"], "draft_note": v["draft_note"], "draft_outcome": v["draft_outcome"],
        "timings_ms": {k: round(x, 1) for k, x in v["timings_ms"].items()},
        "latency_ms": round(v["latency_ms"], 1),
    })
    print(t["id"], v["status"], [x["code"] for x in v["reasons"]], "expected", t["expect"].get("status"), t["expect"].get("reasons"))
meta = {"thresholds": {"GR1": gate.GR1_FLOOR, "GR2": gate.CONF_FLOOR, "GR3": gate.RETRIEVAL_FLOOR},
        "generated": time.strftime("%Y-%m-%d"), "drafts": any(x["draft"] for x in rows)}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("window.DEMO = " + json.dumps({"meta": meta, "tickets": rows}, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
print("wrote", out)
