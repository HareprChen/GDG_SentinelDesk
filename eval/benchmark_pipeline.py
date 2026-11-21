"""Offline end-to-end pipeline latency benchmark.

Runs at least 20 ticket submissions and reports end-to-end and per-step p95. A deterministic
fake model response exercises validation without network/API calls, so the benchmark measures
local pipeline overhead, not live LLM latency.
"""
import argparse
import math
import statistics
import sys
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import generator, judge, pipeline  # noqa: E402

P95_TARGET_MS = 8000.0
STEPS = ("clean", "language", "classify", "retrieve", "gate", "draft", "validate", "finalize")
TICKETS = (
    ("VPN", "The VPN disconnects every few minutes on my laptop."),
    ("Login", "I cannot log in to the portal and see an error message."),
    ("Email", "Please help me set up email on my new device."),
    ("Printer", "The office printer stopped working after the update."),
    ("Password", "Could you tell me how to reset my password?"),
)


def percentile95(values):
    """Nearest-rank p95, returning 0 for an empty sample."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]


def _offline_model_call(_system, _user):
    return {
        "draft": ("Thank you for contacting us. Could you share the exact error message, when "
                  "the issue started, and which device or app version you are using?"),
        "cited_ids": [],
        "coverage": "needs_details",
    }


def run_benchmark(calls=20):
    if calls < 20:
        raise ValueError("benchmark requires at least 20 calls")

    results = []
    with mock.patch.object(generator, "call_llm", side_effect=_offline_model_call), \
            mock.patch.object(judge, "enabled", return_value=False):
        for i in range(calls):
            subject, body = TICKETS[i % len(TICKETS)]
            results.append(pipeline.run(subject, body))

    total = [result.total_ms for result in results]
    step_p95 = {
        step: percentile95([result.timings_ms.get(step, 0.0) for result in results])
        for step in STEPS
    }
    return {
        "calls": calls,
        "p95_ms": percentile95(total),
        "mean_ms": statistics.fmean(total),
        "step_p95_ms": step_p95,
        "passed": percentile95(total) < P95_TARGET_MS,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--calls", type=int, default=20,
                        help="number of pipeline calls (minimum 20; default 20)")
    args = parser.parse_args(argv)
    try:
        report = run_benchmark(args.calls)
    except ValueError as exc:
        parser.error(str(exc))

    print("Offline benchmark: %d calls; deterministic fake model; no network/API calls" %
          report["calls"])
    print("End-to-end mean: %.2f ms" % report["mean_ms"])
    print("End-to-end p95: %.2f ms (target < %.0f ms): %s" % (
        report["p95_ms"], P95_TARGET_MS,
        "PASS" if report["passed"] else "FAIL"))
    print("Per-step p95:")
    for step, duration in report["step_p95_ms"].items():
        print("  %-10s %.2f ms" % (step, duration))
    print("Note: live LLM latency is excluded from this offline measurement.")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
