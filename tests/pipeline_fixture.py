"""Explicit test-only retrieval/triage dependencies for pipeline contract tests.

This is not a runtime fallback or a retrieval-quality evaluation. Modules opt in via
setUpModule; the offline-demo class opts in per test so its missing-index test can
exercise the real loader. Real persistence/ranking tests remain in test_retriever.py
and test_rag_index.py; real E5 is an opt-in test_retriever_model.py smoke.
"""
from contextlib import ExitStack
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np

from eval.harness import no_network
from src import classifier, data, generator, retriever
from src.rag_index import build_index


class FixtureEncoder:
    def encode(self, texts):
        if all(text.startswith("passage: ") for text in texts):
            cosines = np.array([0.95, 0.90, 0.85])
            return np.column_stack((cosines, np.sqrt(1 - cosines ** 2)))
        return np.array([[1.0, 0.0] for _ in texts])


def install_pipeline_fixture(add_cleanup=unittest.addModuleCleanup, *, mock_llm=True):
    """Register scoped doubles for cleanup; the returned stack also supports early close."""
    stack = ExitStack()
    add_cleanup(stack.close)
    root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
    rows = [dict(ticket_id=f"TKT-{i:05d}", body="Please help with this support request.",
                 answer="Please send more details about the problem.") for i in range(1, 4)]
    ids = frozenset(row["ticket_id"] for row in rows)
    encoder = FixtureEncoder()
    index = build_index(rows, ids, encoder, split_hash="synthetic-test-split",
                        source_hash="synthetic-test-source", model_name="test-only",
                        model_revision="test-only", similarity_floor=retriever.SIMILARITY_FLOOR)
    # Keep retrieve(), the pipeline, gate and validator real. Only their external
    # artifacts/model/data dependencies are replaced, regardless of local installs.
    stack.enter_context(mock.patch.object(retriever, "_load", return_value=(index, encoder)))
    stack.enter_context(mock.patch.object(data, "kb_train_ids", return_value=ids))
    stack.enter_context(mock.patch.object(data, "split_hash", return_value="synthetic-test-split"))
    stack.enter_context(mock.patch.object(classifier, "MODEL_PATH", root / "missing-model.joblib"))
    if mock_llm:
        stack.enter_context(mock.patch.object(generator, "call_llm",
                                             side_effect=generator.LLMUnavailable("test fixture: offline")))
    stack.enter_context(no_network())
    return stack
