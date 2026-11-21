"""Offline Stream 3 checks: ranking, persistence, data boundaries and GR3."""
from unittest import mock

import numpy as np
import pytest

from src.rag_index import build_index, load_index, normalized, prepare_records


ROWS = [dict(ticket_id=f"TKT-{i:05d}", subject="VPN", body=f"Connection issue {i}",
             answer=f"Hello <name>,\\nPlease restart the client. [Name] {i}")
        for i in range(1, 7)]
IDS = {r["ticket_id"] for r in ROWS}


def build(rows=ROWS, vectors=None, floor=0.35):
    if vectors is None:
        vectors = [[1, 0], [0.9, 0.1], [0.8, 0.2], [0, 1], [-1, 0], [0.7, 0.3]]
    encoder = mock.Mock()
    encoder.encode.return_value = vectors
    index = build_index(rows, IDS, encoder, split_hash="split", source_hash="source",
                        model_name="test-encoder", model_revision="revision",
                        similarity_floor=floor)
    return index, encoder


def load(path, **kw):
    return load_index(path, kb_ids=kw.get("kb_ids", IDS),
                      split_hash=kw.get("split_hash", "split"),
                      source_hash=kw.get("source_hash", "source"))


def test_ranking_floor_clean_answers_and_bounded_results():
    index, encoder = build()
    result = index.search([[2, 0]], k=99)
    assert [p.ticket_id for p in result.results] == ["TKT-00001", "TKT-00002", "TKT-00003", "TKT-00006"]
    assert not result.gr3
    assert all(0.35 <= p.similarity <= 1 for p in result.results)
    assert all("<name>" not in p.answer and "\\n" not in p.snippet for p in result.results)
    texts = encoder.encode.call_args.args[0]
    assert all(t.startswith("passage: ") for t in texts)
    assert all("restart" not in t for t in texts)  # never embed answers or labels


def test_empty_answers_and_empty_ticket_text_are_excluded():
    rows = [dict(ROWS[0], answer="<name> [Name]"), dict(ROWS[1], subject=None, body=None), ROWS[2]]
    result = prepare_records(rows, IDS)
    assert [r["ticket_id"] for r in result] == ["TKT-00003"]
    with pytest.raises(ValueError, match="no tickets"):
        prepare_records(rows[:2], IDS)


@pytest.mark.parametrize("k", [0, -1, 1, 2])
def test_fewer_than_three_returned_precedents_fires_gr3(k):
    index, _ = build()
    result = index.search([[1, 0]], k=k)
    assert len(result.results) == max(0, k)
    assert result.gr3 and "at least 3" in result.gr3_reason


def test_no_matches_and_one_match_fire_gr3():
    index, _ = build()
    for query, count in [([[-1, -1]], 1), ([[0, 1]], 2)]:
        result = index.search(query)
        assert result.gr3
        assert len(result.results) == count
    index, _ = build(floor=1.0)
    assert index.search([[1, 1]]).results == []


def test_ties_are_stable_by_ticket_id_and_top_five():
    index, _ = build(rows=list(reversed(ROWS)), vectors=[[1, 0]] * 6)
    result = index.search([[1, 0]])
    assert [p.ticket_id for p in result.results] == sorted(IDS)[:5]
    assert not result.gr3


def test_floor_boundary_is_inclusive():
    index, _ = build(vectors=[[1, 0]] * 6, floor=1.0)
    assert len(index.search([[1, 0]]).results) == 5


def test_non_training_ids_duplicates_and_invalid_ids_rejected_before_embedding():
    for rows, pattern in [([dict(ROWS[0], ticket_id="TKT-99999")], "non-kb_train"),
                          ([ROWS[0], ROWS[0]], "duplicate"),
                          ([dict(ROWS[0], ticket_id="bad")], "invalid ticket")]:
        with pytest.raises(ValueError, match=pattern):
            build(rows=rows)


def test_missing_subject_and_long_answer_snippet():
    rows = [dict(ROWS[0], subject=None, answer="word " * 100)]
    index, encoder = build(rows, [[1, 0]])
    assert encoder.encode.call_args.args[0] == ["passage: Connection issue 1"]
    result = index.search([[1, 0]])
    assert len(result.results[0].snippet) <= 240
    assert len(result.results[0].answer) > 240


def test_round_trip_does_not_embed_corpus_again(tmp_path):
    index, encoder = build()
    path = tmp_path / "index.npz"
    index.save(path)
    loaded = load(path)
    assert loaded.records == index.records
    assert loaded.metadata == index.metadata
    assert loaded.search([[1, 0]]) == index.search([[1, 0]])
    encoder.encode.assert_called_once()
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("kw", [{"split_hash": "other"}, {"source_hash": "changed"}, {"kb_ids": set()}])
def test_wrong_split_changed_source_or_holdout_index_is_rejected(tmp_path, kw):
    index, _ = build()
    path = tmp_path / "index.npz"
    index.save(path)
    with pytest.raises(ValueError):
        load(path, **kw)


@pytest.mark.parametrize("vectors", [[[0, 0]], [[float("nan"), 1]], [[float("inf"), 1]], [1, 2], [[]]])
def test_invalid_embeddings_fail_closed(vectors):
    with pytest.raises(ValueError):
        normalized(vectors)


def test_dimension_mismatch_fails_closed():
    index, _ = build()
    with pytest.raises(ValueError, match="dimension"):
        index.search([[1, 0, 0]])


@pytest.mark.parametrize("change", [{"schema_version": 99}, {"count": 999},
                                   {"dimension": 99}, {"similarity_floor": float("nan")},
                                   {"model_revision": ""}])
def test_malformed_artifact_is_rejected(tmp_path, change):
    index, _ = build()
    index.metadata.update(change)
    path = tmp_path / "index.npz"
    index.save(path)
    with pytest.raises(ValueError):
        load(path)


def test_atomic_save_preserves_previous_index_on_failure(tmp_path):
    index, _ = build()
    path = tmp_path / "index.npz"
    index.save(path)
    original = path.read_bytes()
    with mock.patch("src.rag_index.np.savez_compressed", side_effect=OSError("disk full")):
        with pytest.raises(OSError):
            index.save(path)
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_missing_archive_arrays_are_rejected(tmp_path):
    path = tmp_path / "index.npz"
    np.savez(path, vectors=[[1, 0]])
    with pytest.raises(ValueError, match="missing required arrays"):
        load(path)


def test_unclean_saved_answers_are_rejected(tmp_path):
    index, _ = build()
    index.records[0]["answer"] = "Hello <name>"
    path = tmp_path / "index.npz"
    index.save(path)
    with pytest.raises(ValueError, match="unclean"):
        load(path)
