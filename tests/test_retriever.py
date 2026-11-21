"""Stream 3 uses real saved artifacts with a tiny deterministic encoder in unit tests."""
import json
from unittest import mock

import numpy as np
import pandas as pd
import pytest

from src import data, generator, pipeline, retriever
from src.interfaces import GR3, GR7, STATUS_ESCALATE


class TinyEncoder:
    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(texts)
        return np.array([[0, 1] if "unrelated" in t else [1, 0] for t in texts], dtype=np.float32)


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    processed = tmp_path / "processed"
    train = pd.DataFrame([dict(ticket_id=f"TKT-{i:05d}", subject="Login", body="Please help me sign in",
                               answer="Please clear the browser cache.", type="Request", queue="IT", priority="low")
                          for i in range(1, 5)])
    test = pd.DataFrame([dict(ticket_id="TKT-00005", subject="holdout", body="input only",
                              answer="DO NOT READ", type="SECRET", queue="SECRET", priority="SECRET")])
    # Match S1's source-provenance contract without claiming these toy rows are canonical.
    monkeypatch.setattr(data.split, "CANONICAL_SHA256", "test-fixture-source")
    data.split.save_split(train, test, processed, source_sha256="test-fixture-source")
    monkeypatch.setattr(data.split, "PROCESSED_DIR", processed)
    monkeypatch.setenv("SENTINEL_RAG_INDEX", str(tmp_path / "index.npz"))
    monkeypatch.setattr(data, "load_holdout_labels", mock.Mock(side_effect=AssertionError("label leak")))
    monkeypatch.setattr(data, "load_split", mock.Mock(side_effect=AssertionError("do not load holdout bodies")))
    retriever.clear_cache()
    yield processed
    retriever.clear_cache()


def test_build_and_serve_reads_no_holdout_answers_or_labels(corpus, monkeypatch):
    original = pd.read_csv
    reads = []

    def checked_read(path, *args, **kwargs):
        if str(path).endswith("test.csv"):
            assert kwargs.get("usecols") == ["ticket_id"]
        reads.append(str(path))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(pd, "read_csv", checked_read)
    builder = TinyEncoder()
    metadata = retriever.build(encoder=builder)
    assert metadata["count"] == 4
    assert len(builder.calls) == 1
    assert all(t.startswith("passage: ") for t in builder.calls[0])
    serving = TinyEncoder()
    factory = mock.Mock(return_value=serving)
    monkeypatch.setattr(retriever, "E5Encoder", factory)
    for _ in range(2):
        result = retriever.retrieve("Please help me sign in")
        assert not result.gr3
        assert len(result.results) == 4
        assert {p.ticket_id for p in result.results} <= data.kb_train_ids()
    factory.assert_called_once_with(model_name=retriever.MODEL_NAME,
                                    model_revision=retriever.MODEL_REVISION, local_files_only=True)
    assert serving.calls == [["query: Please help me sign in"]] * 2
    assert reads


def test_changed_training_answers_invalidate_cached_index(corpus, monkeypatch):
    retriever.build(encoder=TinyEncoder())
    monkeypatch.setattr(retriever, "E5Encoder", mock.Mock(return_value=TinyEncoder()))
    retriever.retrieve("Login")
    path = corpus / "kb_train.csv"
    path.write_text(path.read_text().replace("browser cache", "saved password"))
    with pytest.raises(ValueError, match="changed training data"):
        retriever.retrieve("Login")


def test_replaced_index_reloads_and_respects_new_floor(corpus, monkeypatch):
    retriever.build(encoder=TinyEncoder())
    factory = mock.Mock(return_value=TinyEncoder())
    monkeypatch.setattr(retriever, "E5Encoder", factory)
    retriever.retrieve("Login")
    retriever.build(encoder=TinyEncoder(), similarity_floor=1.0)
    retriever.retrieve("Login")
    assert factory.call_count == 2


def test_real_retrieval_gr3_reaches_pipeline_gate(corpus, monkeypatch):
    retriever.build(encoder=TinyEncoder())
    monkeypatch.setattr(retriever, "E5Encoder", mock.Mock(return_value=TinyEncoder()))
    draft = mock.Mock(side_effect=AssertionError("must not draft without precedent"))
    monkeypatch.setattr(generator, "draft", draft)
    result = pipeline.run(None, "An unrelated question with enough detail for the gate.")
    assert result.gate.status == STATUS_ESCALATE
    assert GR3 in {reason.code for reason in result.gate.reasons}
    assert result.retrieval.results == []
    draft.assert_not_called()


def test_missing_index_fails_closed_without_downloading(corpus, monkeypatch):
    encoder = mock.Mock(side_effect=AssertionError("no network/model load"))
    monkeypatch.setattr(retriever, "E5Encoder", encoder)
    with pytest.raises(FileNotFoundError, match="index missing"):
        retriever.retrieve("Please help me sign in")
    result = pipeline.run(None, "Please help me sign in to the portal.")
    assert result.gate.status == STATUS_ESCALATE
    assert GR7 in {r.code for r in result.gate.reasons}
    assert result.draft is None
    encoder.assert_not_called()


@pytest.mark.parametrize("text,k", [(None, 5), (float("nan"), 5), ("  ", 5), ("login", 0), ("login", -3)])
def test_empty_queries_need_no_artifact(text, k, monkeypatch):
    monkeypatch.setattr(retriever, "_load", mock.Mock(side_effect=AssertionError("must not load")))
    result = retriever.retrieve(text, k)
    assert result.gr3 and result.results == []


def test_cli_query_serializes_shared_dataclass(corpus, monkeypatch, capsys):
    retriever.build(encoder=TinyEncoder())
    monkeypatch.setattr(retriever, "E5Encoder", mock.Mock(return_value=TinyEncoder()))
    assert retriever.main(["query", "Login", "--k", "3"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert len(output["results"]) == 3
    assert not output["gr3"]


def test_build_requires_explicit_split_preparation(tmp_path, monkeypatch):
    monkeypatch.setattr(data.split, "PROCESSED_DIR", tmp_path)
    with pytest.raises(FileNotFoundError, match="Frozen split missing"):
        retriever.build(encoder=TinyEncoder())


def test_split_changed_during_embedding_is_not_published(corpus):
    class MutatingEncoder(TinyEncoder):
        def encode(self, texts):
            path = corpus / "kb_train.csv"
            path.write_text(path.read_text().replace("browser cache", "saved password"))
            return super().encode(texts)

    with pytest.raises(ValueError, match="changed during index build"):
        retriever.build(encoder=MutatingEncoder())
    assert not retriever.index_path().exists()


def test_pipeline_contract_fixture_restores_real_dependencies():
    from src import classifier
    from tests.pipeline_fixture import install_pipeline_fixture

    original = (retriever._load, data.kb_train_ids, data.split_hash,
                classifier.MODEL_PATH, generator.call_llm)
    cleanups = []
    with install_pipeline_fixture(cleanups.append):
        assert retriever.retrieve("Please help me sign in").results
        assert data.split_hash() == "synthetic-test-split"
    assert (retriever._load, data.kb_train_ids, data.split_hash,
            classifier.MODEL_PATH, generator.call_llm) == original
    for cleanup in cleanups:
        cleanup()  # unittest also calls registered cleanup after an explicit close
