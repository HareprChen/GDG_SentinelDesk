import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from src import data
from src.sentineldesk import split


def _raw_rows(n=20):
    return pd.DataFrame({
        "subject": ["subject %d" % i for i in range(n)],
        "body": ["body %d" % i for i in range(n)],
        "answer": ["answer %d" % i for i in range(n)],
        "type": ["Incident" if i % 2 else "Request" for i in range(n)],
        "queue": ["Technical Support"] * n,
        "priority": ["high" if i % 2 else "low" for i in range(n)],
        "language": ["en"] * n,
    })


class TestDataSplit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.raw_path = root / "raw.csv"
        self.processed_dir = root / "processed"
        _raw_rows().to_csv(self.raw_path, index=False)
        self.patches = [
            mock.patch.object(split, "RAW_PATH", self.raw_path),
            mock.patch.object(split, "PROCESSED_DIR", self.processed_dir),
        ]
        for patcher in self.patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_load_split_creates_reproducible_files_and_inference_only_rows(self):
        kb_train, holdout = data.load_split()
        self.assertEqual(len(kb_train), 16)
        self.assertEqual(len(holdout), 4)
        self.assertTrue(all(set(row) == {"ticket_id", "subject", "body"} for row in holdout))
        self.assertTrue(all(row["ticket_id"].startswith("TKT-") for row in holdout))

        manifest = json.loads((self.processed_dir / "split_manifest.json").read_text())
        self.assertEqual(data.split_hash(), manifest["split_hash_sha256"])
        self.assertEqual(data.split_hash(), data.split_hash())
        self.assertEqual(
            set(data.load_holdout_labels()[0]), {"ticket_id", "type", "queue", "priority"})

    def test_kb_train_ids_and_index_guard_use_frozen_train_only(self):
        kb_train, holdout = data.load_split()
        train_ids = {row["ticket_id"] for row in kb_train}
        holdout_id = holdout[0]["ticket_id"]
        self.assertEqual(data.kb_train_ids(), frozenset(train_ids))
        data.assert_index_ids_subset([next(iter(train_ids))])
        with self.assertRaises(AssertionError):
            data.assert_index_ids_subset([holdout_id])

    def test_corrupted_manifest_is_rejected(self):
        data.load_split()
        manifest_path = self.processed_dir / "split_manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["split_hash_sha256"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            data.split_hash()

    def test_corrupt_split_ids_are_rejected(self):
        data.load_split()
        test_path = self.processed_dir / "test.csv"
        test_df = pd.read_csv(test_path)
        test_df.loc[0, "ticket_id"] = pd.read_csv(
            self.processed_dir / "kb_train.csv").loc[0, "ticket_id"]
        test_df.to_csv(test_path, index=False)
        with self.assertRaisesRegex(ValueError, "overlap"):
            data.load_split()


if __name__ == "__main__":
    unittest.main()
