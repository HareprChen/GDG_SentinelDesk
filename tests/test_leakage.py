import pandas as pd
import pytest

from sentineldesk.leakage import (
    HOLDOUT_FORBIDDEN,
    INFERENCE_FIELDS,
    LeakageError,
    assert_index_ids_subset,
    load_test_inference_only,
    to_inference_input,
)


def test_to_inference_input_only_subject_and_body():
    row = {
        "ticket_id": "TKT-00001",
        "subject": "VPN down",
        "body": "Cannot connect since 9am",
        "answer": "SECRET",
        "type": "Incident",
        "queue": "IT Support",
        "priority": "high",
    }
    out = to_inference_input(row)
    assert out == {"subject": "VPN down", "body": "Cannot connect since 9am"}
    assert set(out) == set(INFERENCE_FIELDS)
    assert not set(out) & set(HOLDOUT_FORBIDDEN)


def test_to_inference_input_handles_missing_subject():
    out = to_inference_input({"body": "hello"})
    assert out == {"subject": None, "body": "hello"}


def test_assert_index_ids_subset_passes():
    assert_index_ids_subset(["TKT-00001", "TKT-00002"], ["TKT-00001", "TKT-00002", "TKT-00003"])


def test_assert_index_ids_subset_raises_on_holdout_id():
    with pytest.raises(LeakageError, match="TKT-99999"):
        assert_index_ids_subset(["TKT-00001", "TKT-99999"], ["TKT-00001"])


def test_load_test_inference_only_never_reads_labels(tmp_path):
    df = pd.DataFrame(
        {
            "ticket_id": ["TKT-00040", "TKT-00041"],
            "subject": ["a", "b"],
            "body": ["x", "y"],
            "answer": ["leak", "leak"],
            "type": ["Incident", "Request"],
            "queue": ["IT Support", "Billing and Payments"],
            "priority": ["high", "low"],
        }
    )
    path = tmp_path / "test.csv"
    df.to_csv(path, index=False)

    loaded = load_test_inference_only(path)
    assert sorted(loaded.columns) == ["body", "subject", "ticket_id"]
    assert not set(loaded.columns) & set(HOLDOUT_FORBIDDEN)
