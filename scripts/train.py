"""Prepare the frozen split, calibrated classifier and retrieval index (#35).

Run from the checkout: python scripts/train.py. Until Stream 3 lands, use
--triage-only to prepare Streams 1 and 2 without claiming the demo is ready.
No holdout scoring or external LLM calls happen here.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import classifier, data, retriever  # noqa: E402


def prepare(triage_only=False):
    build_index = getattr(retriever, "build", None)
    if not triage_only and not callable(build_index):
        raise RuntimeError(
            "Stream 3 retrieval builder is not integrated yet (PR #69). "
            "Use --triage-only to prepare the split and classifier; "
            "the full demo still requires retrieval.")
    rows, _inputs_only = data.load_split()
    digest = data.split_hash()
    print("Training on %d kb_train tickets; split %s" % (len(rows), digest), flush=True)
    model = classifier.train(rows, split_hash=digest)
    path = classifier.save(model)
    print("Saved classifier: %s" % path, flush=True)
    result = {"split_hash": digest, "training_rows": len(rows), "classifier": str(path),
              "retrieval_built": False}
    if not triage_only:
        build_index()
        result["retrieval_built"] = True
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--triage-only", action="store_true",
                        help="prepare S1/S2 while retrieval is pending; not a complete demo")
    args = parser.parse_args(argv)
    try:
        result = prepare(args.triage_only)
    except (RuntimeError, ValueError, OSError, ImportError) as exc:
        print("Preparation failed: %s" % exc, file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    if args.triage_only:
        print("Partial preparation only: retrieval and demo preflight remain required.")
    else:
        print("Artifacts built. Verify with: python -m src.demo_bundle check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
