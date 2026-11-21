import json
import re

import pandas as pd
import pytest

from sentineldesk.split import make_split, save_split, split_hash


@pytest.fixture
def raw_df():
    n = 50
    return pd.DataFrame(
        {
            "subject": [f"subject {i}" for i in range(n)],
            "body": [f"body {i}" for i in range(n)],
            "type": ["Incident", "Request", "Problem", "Change"] * 12 + ["Incident", "Request"],
            "queue": ["Technical Support"] * n,
            "priority": ["high", "medium", "low", "medium", "low"] * 10,
            "language": ["en", "de"] * 25,
            "answer": [f"answer {i}" for i in range(n)],
        }
    )


def test_split_sizes_and_disjoint(raw_df):
    kb_train, test = make_split(raw_df)
    assert len(kb_train) == int(len(raw_df) * 0.8) == 40
    assert len(test) == 10
    assert set(kb_train["ticket_id"]).isdisjoint(test["ticket_id"])


def test_ticket_id_format(raw_df):
    kb_train, test = make_split(raw_df)
    all_ids = list(kb_train["ticket_id"]) + list(test["ticket_id"])
    assert all(re.fullmatch(r"TKT-\d{5}", t) for t in all_ids)
    assert all_ids == [f"TKT-{i:05d}" for i in range(len(raw_df))]


def test_split_reproduces(raw_df):
    a_train, a_test = make_split(raw_df)
    b_train, b_test = make_split(raw_df.copy())
    assert list(a_train["ticket_id"]) == list(b_train["ticket_id"])
    assert list(a_test["ticket_id"]) == list(b_test["ticket_id"])
    assert split_hash(a_train, a_test) == split_hash(b_train, b_test)


def test_hash_changes_if_split_differs(raw_df):
    kb_train, test = make_split(raw_df)
    swapped_train = pd.concat([kb_train.iloc[1:], test.iloc[:1]])
    swapped_test = pd.concat([kb_train.iloc[:1], test.iloc[1:]])
    assert split_hash(kb_train, test) != split_hash(swapped_train, swapped_test)


def test_save_split_writes_files_and_manifest(raw_df, tmp_path):
    kb_train, test = make_split(raw_df)
    manifest = save_split(kb_train, test, out_dir=tmp_path)

    assert (tmp_path / "kb_train.csv").exists()
    assert (tmp_path / "test.csv").exists()
    on_disk = json.loads((tmp_path / "split_manifest.json").read_text())
    assert on_disk == manifest
    assert manifest["random_state"] == 42
    assert manifest["kb_train_rows"] == 40
    assert manifest["test_rows"] == 10
    assert manifest["split_hash_sha256"] == split_hash(kb_train, test)

    # the saved split round-trips to the same hash
    kb_back = pd.read_csv(tmp_path / "kb_train.csv")
    test_back = pd.read_csv(tmp_path / "test.csv")
    assert split_hash(kb_back, test_back) == manifest["split_hash_sha256"]
