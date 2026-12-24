# Benchmarks — methodology, baselines, ablations, error analysis

**Data.** 24 arid/semi-arid gauges (AZ/NM/NV/UT, aridity index ≤0.45, area
64–4,356 km²), daily 2005–2025. Labels: USGS NWIS daily mean discharge
(public domain). Rain/ET0: Open-Meteo ERA5 archive (CC BY 4.0) at the gauge.
Raw data not bundled; `scripts/fetch_data.py` refetches the exact basins.
**Label.** Flash surge today: discharge > basin 98th percentile of 2005–2015
**and** ≥2× yesterday. 735 events / 182,602 days (0.40%).
**Splits.** Leave-one-basin-out (the ungauged claim: test basin absent from
training and calibration) and temporal (train ≤2018, test 2019–2025).
Training subsamples negatives 4:1; Platt calibration on full training rows;
all metrics on untouched full test rows. Identical rows for every baseline.

## Results (LOBO pooled)
WadiShield AUC 0.9486, AP 0.121, Brier 0.00377, log-loss 0.0176.
Logistic 0.9429/0.1053. Rain-3d 0.8833/0.0560. SCS modified 0.6672/0.0834 vs
SCS original fixed-CN 0.6208/0.0687 (**modification: +0.046 AUC, +21% AP**).
Gauge persistence (needs a gauge — the thing target crossings lack) AUC
0.9919 but AP only 0.1416. Median per-basin AUC 0.9368; temporal holdout
AUC 0.9448, AP 0.1252.

## Ablations (LOBO)
- No WMI/modified-runoff features: AUC 0.9474, AP 0.1168 (WMI adds +0.0012
  AUC, +3.6% AP — small but consistent; kept, and stated as small).
- No basin/season features: AUC 0.9114, AP 0.0741 (basin context matters).
- ACC policy, split-basin both directions (calibrate half the basins, test
  the other half): delta 0.039/0.041; WATCH-or-CLOSE 5.8%/7.0% of days,
  missed surges 26.2%/16.6%. Point-threshold frontier: 20:1 closes 1.26% of
  days catching 42.6%; 50:1 closes 3.08% catching 63.0%; symmetric 0.5 and
  fixed 25 mm rain rules are far worse (evaluation.json).

## Error analysis (printed, not hidden)
- **Manti Creek, UT: AUC 0.382** — worse than chance; small snow-influenced
  basin where surge timing decouples from gauge-point rain. A local
  calibration pack must detect and exclude such regimes.
- Four basins (Rio Hondo, W. Walker, Lamoille, Duchesne) had **zero** surge
  events in 21 years (perennial snowmelt regime) — excluded from per-basin
  AUC, included in pooled rows; the tool is for ephemeral/flashy basins.
- Point rain at the outlet misses upstream cells: the main known error
  source and the first roadmap item (basin-average satellite rain).
- Daily mean discharge smooths intra-day peaks; a same-day surge label is a
  screening proxy, not depth/arrival prediction.

## Comparison with strongest alternatives
Google Flood Hub / open hydrology framework and MRRpy solve gauged riverine
forecasting and inundation mapping with far more infrastructure; they are
not rerun here because inputs/outputs differ (no like-for-like crossing
decision). The like-for-like comparisons are the baselines above on
identical rows. Claim is the combination gap in prior-art-and-market.md.

## History contract (0.2.0)
Pre-registered bars before measuring: 7-day truncation tier flips >=1%, or
dangerous downgrades >=0.5%, or mean |dp| >=0.01, or any invalid probe
silently accepted. Measured (36,527 stride-5 real basin-days, shipped
model, 20:1): 14 days given flips 0.93% / alerts downgraded 12.4%;
7 days 1.91% / 25.4%; 3 days 3.22% / 42.8% — every flip a downgrade,
upgrade rate 0.0; wet-antecedent days flip up to 7.52% at 3 days.
Negative/NaN/inf rain, short ET0, aridity 5, day-of-year 999 and NaN
probability were all silently accepted by 0.1.0 (NaN probability decided
OPEN). All bars tripped. Fix and rerun:
`scripts/history_contract_benchmark.py`, raw `docs/history-contract.json`.

## Window/parsing/decision contract (0.3.0)
25,608 stride-7 real basin-days, shipped model, 20:1. Blank-token
compression (3 seeded interior blanks in 30 days, legacy parser
reproduced): 173 tier flips (0.68%), 96 downgrades, 5.19% of 1,849
alerts downgraded, mean |dp| 0.000364. Longer-than-21-day window legacy
impact: 0 flips at 42/60/90 days, mean |dp| 1e-6, max 0.003286 — small,
declared; after the fix window invariance is exact (max |dp| 0.0).
Invalid probes (NaN/inf cost, blank token, string/bool series, NaN
feature) all refused by name. Full output: docs/window-contract.json,
rerun scripts/window_contract_benchmark.py.
