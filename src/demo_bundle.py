"""Offline demo bundle: preflight check, pack and unpack. Owner: Stream 5. Issue: #27 (NFR-8).

Venue Wi-Fi may fail, so the demo must cold-start with no network for data or artifacts.
Prepare everything on a connected machine, pack it once, and unpack it on the demo machine:

    python -m src.demo_bundle pack sentineldesk-demo-bundle.tar.gz   # connected machine
    python -m src.demo_bundle unpack sentineldesk-demo-bundle.tar.gz # demo machine, no network
    python -m src.demo_bundle check                                  # what the demo will load

The bundle holds `data/` (the canonical raw CSV and the frozen split) and `artifacts/` (trained
triage model, retrieval index and its cached embedding model once those exist; #35, #69) plus a
SHA-256 manifest. `unpack` verifies every file against the manifest before writing anything.
Nothing here uses the network. The dataset is CC-BY-NC-4.0: never commit the bundle to git.

`check` lists the files the demo loads, then runs one ticket through the pipeline with
SENTINEL_OFFLINE=1 (the model is off by design) and fails if that ticket hits a system error.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import List, Optional, Sequence

REPO = Path(__file__).resolve().parent.parent
BUNDLE_DIRS = ("data", "artifacts")
MANIFEST_NAME = "sentineldesk-bundle-manifest.json"
BUNDLE_FORMAT = 1
SMOKE_TICKET = ("Login", "I cannot log in to the customer portal since this morning.")


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    required: bool = True

    @property
    def label(self) -> str:
        if self.ok:
            return "OK"
        return "MISSING" if self.required else "WARN"


# ---- check -------------------------------------------------------------------------------------
def _file_check(name: str, path: Path, required: bool = True, note: str = "") -> Check:
    if path.is_file():
        return Check(name, True, "%s (%.1f MB)" % (_rel(path), path.stat().st_size / 1e6), required)
    return Check(name, False, "%s not found%s" % (_rel(path), note), required)


def _rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def _import_check(module: str, required: bool, why: str) -> Check:
    try:
        __import__(module)
    except ImportError:
        return Check("package " + module, False, "not installed (%s)" % why, required)
    return Check("package " + module, True, why, required)


def file_checks() -> List[Check]:
    """Every local file the demo loads, and whether it is there. No network, no model load."""
    from . import classifier, retriever
    from .sentineldesk import split

    checks = []
    raw = split.RAW_PATH
    if raw.is_file():
        digest = split.file_sha256(raw)
        ok = digest == split.CANONICAL_SHA256
        checks.append(Check("raw dataset", ok, "%s sha256 %s" % (
            _rel(raw), "matches the canonical file" if ok else "%s... is not the canonical file"
            % digest[:12])))
    else:
        checks.append(Check("raw dataset", False, "%s not found" % _rel(raw)))

    manifest_path = split.PROCESSED_DIR / "split_manifest.json"
    for name in ("kb_train.csv", "test.csv"):
        checks.append(_file_check("split " + name, split.PROCESSED_DIR / name))
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if not isinstance(manifest, dict):
                manifest = {}
        except (ValueError, OSError):
            manifest = {}
        ok = manifest.get("split_hash_sha256") == split.CANONICAL_SPLIT_HASH
        checks.append(Check("split manifest", ok, "split hash %s" % (
            "matches the canonical split" if ok else "differs from the canonical split")))
    else:
        checks.append(Check("split manifest", False, "%s not found" % _rel(manifest_path)))

    checks.append(_file_check("triage model", classifier.MODEL_PATH,
                              note=" (python -m src.classifier train; #35)"))

    index_path = getattr(retriever, "INDEX_PATH", None)
    if index_path is None:
        checks.append(Check("retrieval index", False, "retriever is still the stub (#13, #69); "
                            "precedents are fake; wait for the retrieval integration"))
    else:
        index_path = Path(os.environ.get("SENTINEL_RAG_INDEX", str(index_path)))
        checks.append(_file_check("retrieval index", index_path,
                                  note=" (python -m src.retriever build)"))
    if getattr(retriever, "MODEL_NAME", None):
        checks.append(_import_check("sentence_transformers", True, "retrieval query encoder"))
        cache = Path(os.environ.get("SENTINEL_RAG_MODEL_CACHE", str(REPO / "artifacts" / "models")))
        has_files = cache.is_dir() and any(p.is_file() for p in cache.rglob("*"))
        checks.append(Check("embedding model cache", has_files, "%s %s" % (
            _rel(cache), "present" if has_files else "empty or missing: query embedding needs "
            "the network")))

    checks += [
        _import_check("streamlit", True, "console"),
        _import_check("sklearn", True, "triage model"),
        _import_check("lingua", False, "language detection; word-list fallback otherwise"),
        _import_check("google.genai", False, "LLM drafts; without it every draft is model-down"),
    ]
    return checks


def smoke_check() -> Check:
    """One ticket through the real pipeline with the model off. Must not be a system error."""
    from . import offline
    from .interfaces import GR7

    saved = dict(os.environ)
    os.environ["SENTINEL_OFFLINE"] = "1"
    offline.apply()
    try:
        from . import pipeline
        started = time.perf_counter()
        result = pipeline.run(*SMOKE_TICKET)
        elapsed = time.perf_counter() - started
    finally:  # leave the caller's environment exactly as it was
        os.environ.clear()
        os.environ.update(saved)
    codes = [r.code for r in result.gate.reasons]
    if GR7 in codes:
        message = next(r.message for r in result.gate.reasons if r.code == GR7)
        return Check("offline smoke ticket", False, message)
    n_precedents = len(result.retrieval.results) if result.retrieval else 0
    return Check("offline smoke ticket", True, "%s, %d precedents, draft: %s (%.1f s)" % (
        result.gate.status, n_precedents, result.draft_note or "shown", elapsed))


def run_check(smoke: bool = True, out=sys.stdout) -> int:
    checks = file_checks()
    if smoke:
        checks.append(smoke_check())
    width = max(len(c.name) for c in checks)
    for c in checks:
        print("%-7s %-*s  %s" % (c.label, width, c.name, c.detail), file=out)
    missing = [c for c in checks if c.required and not c.ok]
    if missing:
        print("\nNot ready for an offline demo: %d required item(s) missing." % len(missing),
              file=out)
        return 1
    print("\nReady for an offline demo: SENTINEL_OFFLINE=1 streamlit run app.py", file=out)
    return 0


# ---- pack / unpack -----------------------------------------------------------------------------
def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _bundle_files(root: Path) -> List[Path]:
    files = []
    for top in BUNDLE_DIRS:
        base = root / top
        if base.is_dir():
            files += sorted(p for p in base.rglob("*")
                            if p.is_file() and not p.is_symlink() and p.name != ".DS_Store")
    return files


def pack(out_path: Path, root: Path = REPO) -> dict:
    """Write data/ and artifacts/ plus a SHA-256 manifest into a .tar.gz. Returns the manifest."""
    out_path = Path(out_path).resolve()
    files = [p for p in _bundle_files(root) if p.resolve() != out_path]
    if not files:
        raise SystemExit("Nothing to pack: %s has no data/ or artifacts/ files." % root)
    manifest = {"format": BUNDLE_FORMAT, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "files": {p.relative_to(root).as_posix(): {"sha256": _sha256(p),
                                                           "bytes": p.stat().st_size}
                          for p in files}}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_path, "w:gz") as tar:
        blob = json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8")
        info = tarfile.TarInfo(MANIFEST_NAME)
        info.size, info.mtime = len(blob), int(time.time())
        tar.addfile(info, io.BytesIO(blob))
        for p in files:
            tar.add(p, arcname=p.relative_to(root).as_posix(), recursive=False)
    return manifest


def _safe_member_name(name: str) -> Optional[str]:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        return None
    if path.parts[0] not in BUNDLE_DIRS:
        return None
    return path.as_posix()


def unpack(bundle_path: Path, root: Path = REPO, overwrite: bool = False) -> List[str]:
    """Verify every bundle file against its manifest, then extract under root. Refuses links,
    paths outside data/ or artifacts/, unlisted files and hash mismatches. Returns written paths.
    Existing files with a different hash are kept unless overwrite=True."""
    root = Path(root).resolve()
    with tarfile.open(bundle_path, "r:gz") as tar:
        try:
            manifest = json.load(tar.extractfile(MANIFEST_NAME))
        except KeyError:
            raise SystemExit("Not a SentinelDesk bundle: %s is missing." % MANIFEST_NAME)
        expected = manifest.get("files", {})
        payload = {}
        for member in tar.getmembers():
            if member.name == MANIFEST_NAME:
                continue
            name = _safe_member_name(member.name)
            if name is None or not member.isfile():
                raise SystemExit("Refusing bundle entry %r: only regular files under %s."
                                 % (member.name, " or ".join(BUNDLE_DIRS)))
            if name not in expected:
                raise SystemExit("Refusing bundle entry %r: not in the manifest." % name)
            payload[name] = member
        absent = sorted(set(expected) - set(payload))
        if absent:
            raise SystemExit("Bundle is incomplete; missing: %s" % ", ".join(absent[:5]))

        # Stream each file into a staging folder while hashing it, so a bad bundle writes
        # nothing into data/ or artifacts/ and large model files never sit in memory.
        staging = root / ".bundle-staging"
        shutil.rmtree(staging, ignore_errors=True)
        try:
            for name, member in payload.items():
                digest = hashlib.sha256()
                staged = staging / name
                staged.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, open(staged, "wb") as dst:
                    for chunk in iter(lambda: src.read(1 << 20), b""):
                        digest.update(chunk)
                        dst.write(chunk)
                if digest.hexdigest() != expected[name]["sha256"]:
                    raise SystemExit("Bundle file %s fails its SHA-256 check; re-download it."
                                     % name)

            written, kept = [], []
            for name in sorted(payload):
                target = root / name
                if target.is_file() and not overwrite:
                    if _sha256(target) != expected[name]["sha256"]:
                        kept.append(name)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(staging / name, target)
                written.append(name)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
    if kept:
        print("Kept %d existing file(s) that differ from the bundle (use --overwrite): %s"
              % (len(kept), ", ".join(kept[:5])), file=sys.stderr)
    return written


# ---- CLI ---------------------------------------------------------------------------------------
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.demo_bundle", description=__doc__.split(
        "\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="list what the demo loads and run one offline ticket")
    check.add_argument("--no-smoke", action="store_true", help="skip the pipeline smoke ticket")
    pk = sub.add_parser("pack", help="write data/ and artifacts/ into a verified .tar.gz")
    pk.add_argument("bundle", type=Path)
    up = sub.add_parser("unpack", help="verify and extract a bundle, then run check")
    up.add_argument("bundle", type=Path)
    up.add_argument("--overwrite", action="store_true",
                    help="replace existing files that differ from the bundle")
    args = parser.parse_args(argv)

    if args.command == "check":
        return run_check(smoke=not args.no_smoke)
    if args.command == "pack":
        manifest = pack(args.bundle)
        total = sum(f["bytes"] for f in manifest["files"].values())
        print("Packed %d files (%.1f MB uncompressed) into %s. Do not commit it (CC-BY-NC-4.0)."
              % (len(manifest["files"]), total / 1e6, args.bundle))
        return 0
    written = unpack(args.bundle, overwrite=args.overwrite)
    print("Unpacked %d file(s) from %s.\n" % (len(written), args.bundle))
    return run_check()


if __name__ == "__main__":
    sys.exit(main())
