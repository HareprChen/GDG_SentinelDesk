# classifier

- **Last reviewed:** 2026-11-21
- **Owner:** S2 (Triage & Gate)
- **Keywords:** classifier, train, model, TF-IDF, logistic regression, calibration, sigmoid, p_high, p_incident, joblib, artifacts, scikit-learn

> **Trained (#8) and cross-validated (#9) on kb_train, 2026-11-21.** Split hash `0908a3d55c1b...`. Model file is local only (`artifacts/`, git-ignored): rebuild with `python -m src.classifier train` (about 3 minutes).

## Purpose

Learns type, queue and priority from kb_train and returns calibrated probabilities. Not for the escalate decision (gate) or language (triage.detect_language). Source: `src/classifier.py`. Tests: `tests/test_classifier.py`.

## Interfaces

- `train(rows, calibrate=True, cv=5, split_hash=None) -> TriageModel`: rows are dicts with subject, body, type, queue, priority (kb_train ONLY). TF-IDF word 1-2 grams + char 3-5 grams, then one `LinearSVC(class_weight="balanced", C=0.5)` per head, wrapped in `CalibratedClassifierCV(method="sigmoid", cv=5)` (PRD ST1, ST2). Logistic regression is the fallback only for a head too small to calibrate.
- `TriageModel.predict(subject, body) -> TriageResult`: `conf_*` = top probability per head; `conf_overall` = min of the three (FR-T1); `p_high` = P(priority=high); `p_incident` = P(type=Incident).
- `TriageModel.predict_proba(texts)`: batch, head -> list of {label: prob}. For the eval script (S6).
- `save(model, path)` / `load(path)`: joblib file, default `artifacts/triage_model.joblib` (git-ignored). `meta` records rows, split hash, sklearn version and calibration folds per head.
- `kb_train_rows()`: `data.load_split()` first (agreed interface); falls back to PR #32's `data/processed/kb_train.csv`. Never reads holdout rows.
- CLI: `python -m src.classifier train`.
- `src/classifier_cv.py`: `python -m src.classifier_cv 3` writes `artifacts/triage_cv_report.json` (out-of-fold on kb_train only: macro-F1, reliability tables, GR1/GR2 sweeps, GR6 share). About 5 minutes.

## Results (3-fold out-of-fold on kb_train, 22,869 rows; holdout NOT read)

| head | macro-F1 | accuracy |
|---|---|---|
| type | 0.854 | 0.850 |
| queue | 0.544 | 0.555 |
| priority | 0.563 | 0.592 |

- Model choice spike (3-fold, 6,000 kb_train rows): LinearSVC beat logistic regression on every head (type .811 vs .807, queue .369 vs .353, priority .469 vs .461) and fit about 6x faster.
- Reliability (#9): per head, mean confidence tracks accuracy (e.g. priority 0.50 -> 0.54, 0.67 -> 0.75, 0.83 -> 0.90). `conf_overall` (min of heads) vs all-three-right: top bin minus lowest bin = 0.93, so confidence is informative and CUT5 does not apply.
- GR1 sweep (true high-Incident share 17.2%): tau 0.50 -> recall 0.565, flags 16.5%; 0.40 -> 0.742, 25.6%; 0.35 -> 0.812, 30.9%; 0.30 -> 0.871, 36.2%; 0.25 -> 0.918, 42.1%.
- GR2 sweep: `CONF_FLOOR` 0.45 escalates 59.8% of tickets; 0.40 -> 41.2%; 0.35 -> 23.4%; 0.30 -> 10.4%; 0.25 -> 2.3%. Queue is the weak head and drags the min down.
- GR6 (`MIN_TEXT_WORDS`=5) catches 19 of 22,869 tickets (0.08%).

## Connects to

- Uses: data (`ticket_text`, `load_split`, `split_hash`); triage (`detect_language`); scikit-learn, joblib.
- Used by: triage (`triage()` loads the saved model when the file exists); S6 eval via `predict_proba`; S5 #35 `train.py`.

## Gotchas

- Leakage: train on kb_train only. Calibration and every threshold come from kb_train cross-validation (FR-E5, NV1). The holdout is for S6's report only.
- A model file that exists but fails to load raises; the pipeline then escalates with GR7. No file at all falls back to the STUB (development only). The demo must ship the trained file (S5 #27).
- Calibration folds per head = min(5, smallest class count). Below 2 the head is uncalibrated and `meta.calibrated_folds[head] = 0` (then CUT5: "confidence is indicative only").
- `class_weight="balanced"` helps rare classes and high-Incident recall; sigmoid calibration corrects the probabilities afterwards.
- Training on all 22,869 kb_train rows takes about 3 minutes on a laptop CPU (logistic regression would take 10-20). Train before the demo; S5 #27 ships the file.
- scikit-learn with numpy and scipy is about 200 MB installed.

## Review flags

- Decided 2026-11-21 (`docs/decisions.md`): GR1 0.35 and GR2 0.35, from the sweeps above. GR1 + GR2 send 50.0% to a person, catch 86.0% of high Incidents; GR2 fires almost only on queue uncertainty (98.8%); German tickets escalate more (56.7% vs 47.0% English).
- [REVIEW NEEDED] The model file is local (`artifacts/`, git-ignored). The demo machine must run `python -m src.classifier train` (about 3 minutes) or receive the file (S5 #27); without it `triage()` falls back to the STUB.
