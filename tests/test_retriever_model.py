"""Opt-in local-weight smoke check: SENTINEL_RAG_SMOKE=1 pytest this file.

Uses hand-written tickets, never holdout data. No network or generator API calls.
"""
import os

import pytest

from eval.harness import no_network
from src.rag_index import build_index
from src.retriever import E5Encoder, MODEL_NAME, MODEL_REVISION


@pytest.mark.skipif(os.environ.get("SENTINEL_RAG_SMOKE") != "1",
                    reason="opt-in smoke requires pre-downloaded embedding weights")
def test_german_query_retrieves_english_password_precedent():
    rows = [
        {"ticket_id": "TKT-00001", "body": "I forgot my password and cannot sign in to my account.",
         "answer": "Use the password reset page to request a reset link."},
        {"ticket_id": "TKT-00002", "body": "My printer is jammed and will not print documents.",
         "answer": "Check the paper tray for a paper jam."},
        {"ticket_id": "TKT-00003", "body": "Please send me a copy of last month's invoice.",
         "answer": "Open the billing portal to download the invoice."},
    ]
    with no_network():
        encoder = E5Encoder(local_files_only=True)
        index = build_index(rows, {r["ticket_id"] for r in rows}, encoder,
                            split_hash="handwritten-smoke", source_hash="handwritten-smoke",
                            model_name=MODEL_NAME, model_revision=MODEL_REVISION,
                            similarity_floor=0.8)
        result = index.search(encoder.encode(["query: Ich habe mein Passwort vergessen und kann mich nicht anmelden."]))
    assert result.results
    assert result.results[0].ticket_id == "TKT-00001"
    assert result.results[0].answer == rows[0]["answer"]
    assert result.gr3  # one relevant case still cannot authorize a draft
