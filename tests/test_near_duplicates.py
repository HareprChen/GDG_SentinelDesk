import pandas as pd
import pytest

from sentineldesk.near_duplicates import (
    build_report,
    exact_body_duplicates,
    nearest_train_similarity,
    run,
)


@pytest.fixture
def split_frames():
    kb_train = pd.DataFrame(
        {
            "ticket_id": [f"TKT-{i:05d}" for i in range(4)],
            "subject": [
                "VPN connection fails",
                "Refund request for order",
                "Printer offline in office",
                "Password reset not working",
            ],
            "body": [
                "Dear support team, my VPN connection fails every morning since the update.",
                "Hello, I would like a refund for my recent order, it arrived broken.",
                "The office printer shows offline and nobody can print documents today.",
                "I tried resetting my password three times but the email never arrives.",
            ],
        }
    )
    test = pd.DataFrame(
        {
            "ticket_id": ["TKT-00004", "TKT-00005", "TKT-00006"],
            "subject": [
                "VPN connection fails",  # exact twin of train row 0
                "Refund request for order",  # near twin of train row 1
                "Completely unrelated gardening question",
            ],
            "body": [
                "Dear support team, my VPN connection fails every morning since the update.",
                "Hello, I would like a refund for my recent order, it arrived damaged.",
                "What soil acidity do tomatoes prefer in a greenhouse environment setting?",
            ],
        }
    )
    return kb_train, test


def test_nearest_similarity_detects_twins(split_frames):
    kb_train, test = split_frames
    nearest = nearest_train_similarity(kb_train, test)

    assert list(nearest["ticket_id"]) == list(test["ticket_id"])
    sims = nearest.set_index("ticket_id")["nearest_train_similarity"]
    assert sims["TKT-00004"] == pytest.approx(1.0, abs=1e-9)
    assert sims["TKT-00005"] > 0.5
    assert sims["TKT-00006"] < sims["TKT-00005"]
    matched = nearest.set_index("ticket_id")["nearest_train_ticket_id"]
    assert matched["TKT-00004"] == "TKT-00000"
    assert matched["TKT-00005"] == "TKT-00001"


def test_exact_body_duplicates(split_frames):
    kb_train, test = split_frames
    assert exact_body_duplicates(kb_train, test) == 1


def test_build_report_counts(split_frames):
    kb_train, test = split_frames
    nearest = nearest_train_similarity(kb_train, test)
    report = build_report(kb_train, test, nearest)

    assert report["kb_train_rows"] == 4
    assert report["test_rows"] == 3
    assert report["exact_body_duplicates_across_split"] == 1
    assert report["near_duplicates_at_threshold"][">=0.99"] >= 1
    assert "decision" in report


def test_run_writes_artifacts(split_frames, tmp_path):
    kb_train, test = split_frames
    kb_train.to_csv(tmp_path / "kb_train.csv", index=False)
    test.to_csv(tmp_path / "test.csv", index=False)

    report = run(processed_dir=tmp_path)

    assert (tmp_path / "test_nearest_train.csv").exists()
    assert (tmp_path / "near_duplicate_report.json").exists()
    per_row = pd.read_csv(tmp_path / "test_nearest_train.csv")
    assert len(per_row) == 3
    assert report["test_rows"] == 3
