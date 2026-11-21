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
            # The synthetic raw file stands in for the canonical 28,587-row file.
            mock.patch.object(split, "CANONICAL_SHA256", split.file_sha256(self.raw_path)),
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

    def test_manifest_records_source_sha256(self):
        data.load_split()
        manifest = json.loads((self.processed_dir / "split_manifest.json").read_text())
        self.assertEqual(manifest["source_sha256"], split.file_sha256(self.raw_path))

    def test_split_saved_without_source_is_rejected(self):
        # A split saved before source_sha256 existed, e.g. from the 61,765-row mix.
        data.load_split()
        manifest_path = self.processed_dir / "split_manifest.json"
        manifest = json.loads(manifest_path.read_text())
        del manifest["source_sha256"]
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "no source_sha256"):
            data.load_split()
        with self.assertRaisesRegex(ValueError, "Only the 28,587-row dataset is accepted"):
            data.kb_train_ids()

    def test_split_from_a_non_canonical_source_is_rejected(self):
        data.load_split()
        manifest_path = self.processed_dir / "split_manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["source_sha256"] = "9be3" + "0" * 60  # e.g. the 20k file
        manifest_path.write_text(json.dumps(manifest))
        for reader in (data.load_split, data.split_hash, data.kb_train_ids,
                       data.load_holdout_labels):
            with self.assertRaisesRegex(ValueError, "was not built from"):
                reader()

    def test_rebuild_from_a_non_canonical_raw_file_is_refused(self):
        _raw_rows(30).to_csv(self.raw_path, index=False)  # same shape, different file
        with self.assertRaisesRegex(ValueError, "is not aa_dataset"):
            data.load_split()
        self.assertFalse((self.processed_dir / "split_manifest.json").exists())

    def test_canonical_split_works_without_raw_file(self):
        data.load_split()
        with mock.patch.object(split, "RAW_PATH", Path(self.temp.name) / "missing.csv"):
            kb_train, holdout = data.load_split()
        self.assertEqual((len(kb_train), len(holdout)), (16, 4))


class TestLegacyCanonicalSplit(unittest.TestCase):
    """A 28,587-row split saved before manifests had source_sha256 is still accepted."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.processed_dir = root / "processed"
        self.processed_dir.mkdir()
        n = split.CANONICAL_ROWS
        ids = pd.DataFrame({"ticket_id": ["TKT-%05d" % i for i in range(n)]})
        cut = int(n * split.TRAIN_FRACTION)
        ids.iloc[:cut].to_csv(self.processed_dir / "kb_train.csv", index=False)
        ids.iloc[cut:].to_csv(self.processed_dir / "test.csv", index=False)
        self.manifest = {"random_state": 42, "train_fraction": 0.8, "total_rows": n,
                         "kb_train_rows": cut, "test_rows": n - cut,
                         "split_hash_sha256": split.CANONICAL_SPLIT_HASH}
        for patcher in (mock.patch.object(split, "RAW_PATH", root / "missing.csv"),
                        mock.patch.object(split, "PROCESSED_DIR", self.processed_dir)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def _write_manifest(self, **changes):
        manifest = dict(self.manifest, **changes)
        (self.processed_dir / "split_manifest.json").write_text(json.dumps(manifest))

    def test_canonical_hash_matches_the_split(self):
        self._write_manifest()
        self.assertEqual(data.split_hash(), split.CANONICAL_SPLIT_HASH)
        self.assertEqual(len(data.kb_train_ids()), 22_869)

    def test_legacy_split_with_other_row_count_is_rejected(self):
        # The 61,765-row mix: different hash and total, no source_sha256.
        self._write_manifest(total_rows=61_765, split_hash_sha256="e429" + "0" * 60)
        with self.assertRaisesRegex(ValueError, "no source_sha256 and 61765 rows"):
            data.kb_train_ids()


if __name__ == "__main__":
    unittest.main()
