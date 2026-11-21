# classifier

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate)
- **Keywords:** classifier, train, model, TF-IDF, logistic regression, calibration, sigmoid, p_high, p_incident, joblib, artifacts, scikit-learn

> **Code is real (#8, first half of #9); NOT trained yet.** It is tested only on a small made-up dataset. Real training waits for Stream 1's split (#3).

## Purpose

Learns type, queue and priority from kb_train and returns calibrated probabilities. Not for the escalate decision (gate) or language (triage.detect_language). Source: `src/classifier.py`. Tests: `tests/test_classifier.py`.

## Interfaces

- `train(rows, calibrate=True, cv=5, split_hash=None) -> TriageModel`: rows are dicts with subject, body, type, queue, priority (kb_train ONLY). TF-IDF word 1-2 grams + char 3-5 grams, then one `LogisticRegression(class_weight="balanced")` per head, wrapped in `CalibratedClassifierCV(method="sigmoid")` (PRD ST1, ST2).
- `TriageModel.predict(subject, body) -> TriageResult`: `conf_*` = top probability per head; `conf_overall` = min of the three (FR-T1); `p_high` = P(priority=high); `p_incident` = P(type=Incident).
- `TriageModel.predict_proba(texts)`: batch, head -> list of {label: prob}. For the eval script (S6).
- `save(model, path)` / `load(path)`: joblib file, default `artifacts/triage_model.joblib` (git-ignored). `meta` records rows, split hash, sklearn version and calibration folds per head.
- `kb_train_rows()`: `data.load_split()` first (agreed interface); falls back to PR #32's `data/processed/kb_train.csv`. Never reads holdout rows.
- CLI: `python -m src.classifier train`.

## Connects to

- Uses: data (`ticket_text`, `load_split`, `split_hash`); triage (`detect_language`); scikit-learn, joblib.
- Used by: triage (`triage()` loads the saved model when the file exists); S6 eval via `predict_proba`; S5 #35 `train.py`.

## Gotchas

- Leakage: train on kb_train only. Calibration and every threshold come from kb_train cross-validation (FR-E5, NV1). The holdout is for S6's report only.
- A model file that exists but fails to load raises; the pipeline then escalates with GR7. No file at all falls back to the STUB (development only). The demo must ship the trained file (S5 #27).
- Calibration folds per head = min(5, smallest class count). Below 2 the head is uncalibrated and `meta.calibrated_folds[head] = 0` (then CUT5: "confidence is indicative only").
- `class_weight="balanced"` helps rare classes and high-Incident recall; sigmoid calibration corrects the probabilities afterwards.
- Training time on ~22.9k rows is not measured yet (char n-grams x 5 folds x 3 heads). Measure after #3.
- scikit-learn with numpy and scipy is about 200 MB installed.

## Review flags

- [REVIEW NEEDED] Not trained on real data yet; macro-F1, high-Incident recall and the reliability table (#9) come after #3.
- [REVIEW NEEDED] PRD ST1 also lists Michael's LinearSVC + CalibratedClassifierCV; compare in the spike once data lands.
