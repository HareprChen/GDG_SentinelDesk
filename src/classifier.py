"""Triage classifier. Owner: Stream 2 (Triage & Gate). Issues: #8 (classifier), #9 (calibration).

TF-IDF (word 1-2 grams + character 3-5 grams) into one LinearSVC per head (type, queue, priority),
wrapped in sigmoid calibration on 5-fold cross-validation (PRD ST1, ST2). LinearSVC was chosen
over logistic regression after a 3-fold CV spike on 6,000 kb_train rows: equal or better macro-F1
on every head (type .811 vs .807, queue .369 vs .353, priority .469 vs .461) and about 6x faster.
Trains on kb_train ONLY (NV1, FR-E5). Inputs at inference are subject and body only (FR-T2).

Train:   python -m src.classifier train          (needs Stream 1's split, #3)
Output:  artifacts/triage_model.joblib            (git-ignored; records the split hash)
src/triage.py loads that file automatically when it exists.
"""
import csv
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from .data import ticket_text
from .interfaces import TriageResult

HEADS = ("type", "queue", "priority")
HIGH, INCIDENT = "high", "Incident"
REPO = Path(__file__).resolve().parent.parent
MODEL_PATH = REPO / "artifacts" / "triage_model.joblib"
KB_TRAIN_CSV = REPO / "data" / "processed" / "kb_train.csv"      # PR #32's output file
SPLIT_MANIFEST = REPO / "data" / "processed" / "split_manifest.json"
CV_FOLDS = 5          # PRD ST2: sigmoid on 5-fold kb_train
RANDOM_STATE = 42


def _sk():
    """Import scikit-learn lazily, so modules that never train or predict don't need it."""
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion
    return CalibratedClassifierCV, TfidfVectorizer, LogisticRegression, FeatureUnion


def build_vectorizer():
    """Word 1-2 grams catch phrases ("not working"); char 3-5 grams catch German compounds and
    typos ("Druckerausfall"). sublinear_tf damps long templated bodies."""
    _, TfidfVectorizer, _, FeatureUnion = _sk()
    return FeatureUnion([
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2,
                                 sublinear_tf=True, lowercase=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                                 sublinear_tf=True, lowercase=True, max_features=200_000)),
    ])


@dataclass
class TriageModel:
    vectorizer: Any
    heads: Dict[str, Any]                     # head -> fitted classifier with predict_proba
    meta: Dict[str, Any] = field(default_factory=dict)

    def classes(self, head: str) -> List[str]:
        return [str(c) for c in self.heads[head].classes_]

    def predict_proba(self, texts: Sequence[str]) -> Dict[str, List[Dict[str, float]]]:
        """Batch probabilities: head -> one {label: prob} dict per text. For the eval script."""
        X = self.vectorizer.transform(list(texts))
        out = {}
        for head, clf in self.heads.items():
            labels = self.classes(head)
            out[head] = [dict(zip(labels, map(float, row))) for row in clf.predict_proba(X)]
        return out

    def predict(self, subject: Optional[str], body: Optional[str]) -> TriageResult:
        """One ticket -> TriageResult. Language comes from triage.detect_language (text only)."""
        from .triage import detect_language
        text = ticket_text(subject, body)
        t = time.perf_counter()
        lang, lang_conf = detect_language(text)
        language_ms = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        probs = {h: p[0] for h, p in self.predict_proba([text]).items()}
        best = {h: max(p.items(), key=lambda kv: kv[1]) for h, p in probs.items()}
        conf = {h: best[h][1] for h in HEADS}
        return TriageResult(
            type=best["type"][0], queue=best["queue"][0], priority=best["priority"][0],
            conf_type=conf["type"], conf_queue=conf["queue"], conf_priority=conf["priority"],
            conf_overall=min(conf.values()),   # FR-T1: overall = min of the three heads
            language=lang, language_conf=lang_conf,
            p_high=probs["priority"].get(HIGH, 0.0),
            p_incident=probs["type"].get(INCIDENT, 0.0),
            language_ms=language_ms,
            classify_ms=(time.perf_counter() - t) * 1000)


def _labels(rows: List[dict], head: str) -> List[str]:
    out = []
    for i, r in enumerate(rows):
        v = r.get(head)
        if not isinstance(v, str) or not v.strip():
            raise ValueError("row %d has no %r label; train on labelled kb_train rows only" % (i, head))
        out.append(v.strip())
    return out


def train(rows: Iterable[dict], calibrate: bool = True, cv: int = CV_FOLDS,
          split_hash: Optional[str] = None) -> TriageModel:
    """Fit on kb_train rows (dicts with subject, body, type, queue, priority). NEVER pass holdout
    rows: thresholds and calibration must come from kb_train alone (NV1, FR-E5).
    Calibration per head uses min(cv, smallest class count) folds; if that is below 2 the head
    is left uncalibrated and meta says so (CUT5 then applies)."""
    CalibratedClassifierCV, _, LogisticRegression, _ = _sk()
    from sklearn.svm import LinearSVC
    rows = list(rows)
    if not rows:
        raise ValueError("no training rows")
    labels = {h: _labels(rows, h) for h in HEADS}
    texts = [ticket_text(r.get("subject"), r.get("body")) for r in rows]
    vec = build_vectorizer()
    X = vec.fit_transform(texts)
    heads, calibrated = {}, {}
    for h in HEADS:
        y = labels[h]
        smallest = min(y.count(c) for c in set(y))
        folds = min(cv, smallest)
        if calibrate and folds >= 2 and len(set(y)) >= 2:
            # LinearSVC (PRD ST1, Michael's pick): as accurate as logistic regression on kb_train
            # and about 6x faster. It has no probabilities of its own; sigmoid calibration adds them.
            clf = CalibratedClassifierCV(LinearSVC(class_weight="balanced", C=0.5),
                                         method="sigmoid", cv=folds)
            calibrated[h] = folds
        else:
            # Too few examples to calibrate: logistic regression still gives probabilities.
            clf = LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0)
            calibrated[h] = 0
        clf.fit(X, y)
        heads[h] = clf
    import sklearn
    meta = {"n_rows": len(rows), "split_hash": split_hash, "calibrated_folds": calibrated,
            "sklearn": sklearn.__version__,
            "classes": {h: sorted(set(labels[h])) for h in HEADS}}
    return TriageModel(vectorizer=vec, heads=heads, meta=meta)


def save(model: TriageModel, path: Path = MODEL_PATH) -> Path:
    import joblib
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"vectorizer": model.vectorizer, "heads": model.heads, "meta": model.meta}, path)
    return path


def load(path: Path = MODEL_PATH) -> TriageModel:
    """Load a saved model. Raises if the file is missing or broken (pipeline turns that into
    GR7, never an auto-draft)."""
    import joblib
    blob = joblib.load(Path(path))
    return TriageModel(vectorizer=blob["vectorizer"], heads=blob["heads"], meta=blob["meta"])


def kb_train_rows() -> List[dict]:
    """kb_train rows from Stream 1. Prefers data.load_split() (the agreed interface); falls back
    to PR #32's data/processed/kb_train.csv. Holdout rows are never read here."""
    from . import data
    try:
        kb_train, _holdout = data.load_split()
        return list(kb_train)
    except NotImplementedError:
        pass
    if not KB_TRAIN_CSV.exists():
        raise FileNotFoundError("No split yet: wait for #3, then run Stream 1's split so %s exists"
                                % KB_TRAIN_CSV)
    with open(KB_TRAIN_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _split_hash() -> Optional[str]:
    from . import data
    try:
        return data.split_hash()
    except NotImplementedError:
        pass
    if SPLIT_MANIFEST.exists():
        return json.loads(SPLIT_MANIFEST.read_text(encoding="utf-8")).get("split_hash_sha256")
    return None


def main(argv: Sequence[str]) -> int:
    if list(argv[:1]) != ["train"]:
        print("usage: python -m src.classifier train")
        return 2
    rows = kb_train_rows()
    model = train(rows, split_hash=_split_hash())
    path = save(model)
    print(json.dumps({"saved": str(path), **model.meta}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
