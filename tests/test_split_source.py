"""The raw source is the one canonical HF file, never the 61,765-row load_dataset() mix."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from src.sentineldesk import split


def _rows(n=6, **overrides):
    df = pd.DataFrame({
        "subject": ["s%d" % i for i in range(n)],
        "body": ["b%d" % i for i in range(n)],
        "answer": ["a%d" % i for i in range(n)],
        "type": ["Incident", "Request", "Problem", "Change", "Incident", "Request"][:n],
        "queue": ["Technical Support"] * n,
        "priority": ["high", "medium", "low", "high", "medium", "low"][:n],
        "language": ["en"] * n,
    })
    for column, values in overrides.items():
        df[column] = values
    return df


class TestValidateRaw(unittest.TestCase):
    def test_canonical_shape_passes(self):
        split.validate_raw(_rows())

    def test_extra_priorities_from_german_file_are_rejected(self):
        df = _rows(priority=["critical", "very_low", "low", "high", "medium", "low"])
        with self.assertRaisesRegex(ValueError, "high/medium/low"):
            split.validate_raw(df)

    def test_rows_without_type_are_rejected(self):
        df = _rows(type=["Incident", None, "Problem", "Change", None, "Request"])
        with self.assertRaisesRegex(ValueError, "no type"):
            split.validate_raw(df)

    def test_missing_answer_column_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing columns"):
            split.validate_raw(_rows().drop(columns=["answer"]))

    def test_error_says_how_to_fix(self):
        df = _rows().drop(columns=["type"])
        with self.assertRaisesRegex(ValueError, split.HF_FILE):
            split.validate_raw(df, "data/raw/tickets.csv")


class TestLoadRawFallback(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.hub_file = self.root / "hub_cache.csv"
        _rows().to_csv(self.hub_file, index=False)
        self.calls = []

        def fake_download(**kwargs):
            self.calls.append(kwargs)
            return str(self.hub_file)

        fake_hub = types.ModuleType("huggingface_hub")
        fake_hub.hf_hub_download = fake_download
        patcher = mock.patch.dict(sys.modules, {"huggingface_hub": fake_hub})
        patcher.start()
        self.addCleanup(patcher.stop)
        env = mock.patch.dict(os.environ, {"SENTINEL_OFFLINE": ""})
        env.start()
        self.addCleanup(env.stop)
        # The synthetic hub file stands in for the canonical 28,587-row file.
        canon = mock.patch.object(split, "CANONICAL_SHA256", split.file_sha256(self.hub_file))
        canon.start()
        self.addCleanup(canon.stop)

    def test_fallback_downloads_only_the_canonical_file(self):
        target = self.root / "raw" / "tickets.csv"
        df = split.load_raw(target)
        self.assertEqual(self.calls, [{
            "repo_id": split.HF_DATASET, "filename": split.HF_FILE,
            "repo_type": "dataset"}])
        self.assertEqual(target.read_bytes(), self.hub_file.read_bytes())
        self.assertEqual(len(df), 6)

    def test_cached_file_is_reused_without_download(self):
        target = self.root / "tickets.csv"
        _rows().to_csv(target, index=False)
        split.load_raw(target)
        self.assertEqual(self.calls, [])

    def test_stale_mixed_cache_is_rejected(self):
        target = self.root / "tickets.csv"
        _rows(priority=["critical"] * 6).to_csv(target, index=False)
        with self.assertRaisesRegex(ValueError, "Only the 28,587-row file is accepted"):
            split.load_raw(target)

    def test_valid_shaped_but_non_canonical_file_is_rejected(self):
        # Like the 20k file: correct columns and labels, but not the canonical file.
        target = self.root / "tickets.csv"
        _rows(body=["other %d" % i for i in range(6)]).to_csv(target, index=False)
        with self.assertRaisesRegex(ValueError, "is not " + split.HF_FILE):
            split.load_raw(target)


@unittest.skipUnless(split.RAW_PATH.is_file(), "data/raw/tickets.csv not present")
class TestRealRawFile(unittest.TestCase):
    def test_local_file_is_canonical(self):
        self.assertEqual(split.file_sha256(split.RAW_PATH), split.CANONICAL_SHA256)
        self.assertEqual(len(split.load_raw()), split.CANONICAL_ROWS)


if __name__ == "__main__":
    unittest.main()
