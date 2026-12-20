# Architecture
`hydrology.py` (SCS-CN original + modified, WMI) → `features.py` (single
feature source for train/runtime) → `model.py` (stump-boost JSON artifact,
Platt calibration) → `policy.py` (ACC closure decision) → `report.py`
(English/Arabic sheet, audit hash) → `cli.py` (assess/info/backtest,
`--fail-on-close` exit 2 for automation). Training (`scripts/train.py`)
implements histogram stump boosting, logistic baseline, metrics, LOBO and
temporal evaluation, ablations and ACC split-basin backtest from scratch;
runtime needs only the standard library. Tradeoff: stumps over deep nets —
auditable, tiny artifact, runs on any laptop/phone terminal offline; the
cost is capacity, measured against logistic and physics baselines.
