"""#27 (NFR-8): the offline demo bundle packs, verifies and restores data and artifacts."""
import io
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src import classifier, demo_bundle
from src.sentineldesk import split


def make_tree(root: Path) -> None:
    (root / "data" / "processed").mkdir(parents=True)
    (root / "data" / "raw").mkdir(parents=True)
    (root / "artifacts" / "models" / "e5").mkdir(parents=True)
    (root / "data" / "raw" / "tickets.csv").write_text("subject,body\nA,B\n")
    (root / "data" / "processed" / "kb_train.csv").write_text("id\nTKT-00001\n")
    (root / "artifacts" / "triage_model.joblib").write_bytes(b"\x00model")
    (root / "artifacts" / "models" / "e5" / "weights.bin").write_bytes(b"\x01" * 1000)
    (root / "README.md").write_text("not bundled")


class TestPackUnpack(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.src, self.dst = self.tmp / "src", self.tmp / "dst"
        make_tree(self.src)
        self.dst.mkdir()
        self.bundle = self.tmp / "bundle.tar.gz"

    def test_round_trip_restores_only_data_and_artifacts(self):
        manifest = demo_bundle.pack(self.bundle, root=self.src)
        self.assertEqual(set(manifest["files"]), {
            "data/raw/tickets.csv", "data/processed/kb_train.csv",
            "artifacts/triage_model.joblib", "artifacts/models/e5/weights.bin"})
        written = demo_bundle.unpack(self.bundle, root=self.dst)
        self.assertEqual(sorted(written), sorted(manifest["files"]))
        for name in manifest["files"]:
            self.assertEqual((self.dst / name).read_bytes(), (self.src / name).read_bytes())
        self.assertFalse((self.dst / "README.md").exists())
        self.assertEqual(demo_bundle.unpack(self.bundle, root=self.dst), [])  # idempotent

    def test_existing_different_file_is_kept_unless_overwrite(self):
        demo_bundle.pack(self.bundle, root=self.src)
        target = self.dst / "artifacts" / "triage_model.joblib"
        target.parent.mkdir(parents=True)
        target.write_bytes(b"newer local model")
        demo_bundle.unpack(self.bundle, root=self.dst)
        self.assertEqual(target.read_bytes(), b"newer local model")
        demo_bundle.unpack(self.bundle, root=self.dst, overwrite=True)
        self.assertEqual(target.read_bytes(), b"\x00model")

    def _rewrite(self, mutate):
        """Copy the bundle, letting `mutate(name, data)` change or add entries."""
        demo_bundle.pack(self.bundle, root=self.src)
        entries = []
        with tarfile.open(self.bundle, "r:gz") as tar:
            for m in tar.getmembers():
                entries.append((m.name, tar.extractfile(m).read()))
        entries = mutate(entries)
        bad = self.tmp / "bad.tar.gz"
        with tarfile.open(bad, "w:gz") as tar:
            for name, data in entries:
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        return bad

    def test_tampered_file_is_refused_and_nothing_written(self):
        bad = self._rewrite(lambda es: [(n, b"evil" if n.endswith(".joblib") else d)
                                        for n, d in es])
        with self.assertRaisesRegex(SystemExit, "SHA-256"):
            demo_bundle.unpack(bad, root=self.dst)
        self.assertEqual(list(self.dst.iterdir()), [])

    def test_path_outside_bundle_dirs_is_refused(self):
        for name in ("../escape.txt", "/etc/passwd", "src/evil.py"):
            with self.subTest(name=name):
                bad = self._rewrite(lambda es: es + [(name, b"x")])
                with self.assertRaisesRegex(SystemExit, "Refusing"):
                    demo_bundle.unpack(bad, root=self.dst)

    def test_missing_manifest_or_file_is_refused(self):
        no_manifest = self._rewrite(
            lambda es: [(n, d) for n, d in es if n != demo_bundle.MANIFEST_NAME])
        with self.assertRaisesRegex(SystemExit, "Not a SentinelDesk bundle"):
            demo_bundle.unpack(no_manifest, root=self.dst)
        incomplete = self._rewrite(lambda es: [(n, d) for n, d in es if "weights" not in n])
        with self.assertRaisesRegex(SystemExit, "incomplete"):
            demo_bundle.unpack(incomplete, root=self.dst)


class TestCheck(unittest.TestCase):
    def test_missing_artifacts_fail_the_check_but_smoke_ticket_still_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch.object(split, "RAW_PATH", root / "raw.csv"), \
                    mock.patch.object(split, "PROCESSED_DIR", root), \
                    mock.patch.object(classifier, "MODEL_PATH", root / "none.joblib"), \
                    mock.patch.dict(os.environ, {"SENTINEL_RAG_INDEX": str(root / "none.npz")}):
                out = io.StringIO()
                code = demo_bundle.run_check(smoke=True, out=out)
        text = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("MISSING raw dataset", text)
        self.assertIn("MISSING triage model", text)
        self.assertRegex(text, r"MISSING\s+offline smoke ticket")
        self.assertIn("System error", text)
        self.assertIn("Not ready for an offline demo", text)

    def test_smoke_ticket_reports_system_error(self):
        from src import pipeline
        with mock.patch.object(pipeline.triage_mod, "triage", side_effect=OSError("corrupt")):
            result = demo_bundle.smoke_check()
        self.assertFalse(result.ok)
        self.assertIn("System error", result.detail)


if __name__ == "__main__":
    unittest.main()
