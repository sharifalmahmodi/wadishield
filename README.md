# WadiShield — flash-flood danger nowcast & crossing-closure gate for arid basins

**A dry wadi crossing can become lethal from rain that fell upstream, out of
sight. WadiShield turns daily rain into a calibrated danger probability and a
CLOSE / WATCH / OPEN decision for crossings with no gauge — offline, in
English and Arabic.**

![CI](https://github.com/sharifalmahmodi/wadishield/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Measured result (real instrument labels, basin never seen)
Leave-one-basin-out over **24 arid gauges, 182,602 basin-days (2005–2025)**,
labels from USGS daily discharge, rain from Open-Meteo ERA5:

| Model (identical rows/labels) | AUC | Avg. precision |
|---|---:|---:|
| Climatology | 0.500 | 0.004 (base rate) |
| 3-day rain total | 0.883 | 0.056 |
| SCS-CN runoff, original fixed CN | 0.621 | 0.069 |
| SCS-CN runoff, antecedent-moisture modified | 0.667 | 0.083 |
| Logistic regression (from scratch) | 0.943 | 0.105 |
| **WadiShield** | **0.949** | **0.121** |

Median per-basin AUC **0.937**; temporal holdout (train ≤2018, test 2019+)
AUC **0.945**. Danger = flash surge today: discharge above the basin's
98th-percentile danger level (2005–2015 regime) **and** at least doubling vs
yesterday. Full tables, ablations, policy frontier and error analysis:
[docs/benchmarks.md](docs/benchmarks.md). Raw evaluation:
[docs/evaluation.json](docs/evaluation.json).

![CLI](docs/screenshots/01-cli-assess.png)
![Leave-one-basin-out AUC](docs/screenshots/02-lobo-auc.png)
![Baselines and policy frontier](docs/screenshots/03-baselines-policy.png)

## Quick start
```bash
pip install git+https://github.com/sharifalmahmodi/wadishield
wadishield assess --rain 0,0,2,6,14,22,35 --area-km2 250 --aridity 0.15 \
  --place "Wadi crossing" --html sheet.html   # Arabic/English crossing sheet
```
Rain = daily mm oldest..newest, last value = today (observed or forecast).
`--fail-on-close` exits 2 on CLOSE for automation/CI. Zero runtime
dependencies; works offline on any laptop.

## How it works
- **Modified known algorithm:** SCS Curve Number runoff with CN driven by a
  Wadi Memory Index (evaporation-decayed antecedent rain) — dry beds absorb,
  pre-wetted beds run off. Before/after above: AUC 0.621 → 0.667, AP +21%.
- **Model:** gradient-boosted stumps implemented from scratch (histogram
  splits, logistic loss), Platt-calibrated per fold, exported as auditable
  JSON. No ML library at training or runtime.
- **Original algorithm — ACC (Asymmetric Conformal Closure):** Bayes
  threshold from a declared missed-flood:false-closure cost ratio (default
  20:1) plus a probability inflation `delta` calibrated on held-out basins
  for missed-danger tolerance. CLOSE on the point probability, WATCH on the
  bound. Split-basin backtest: WATCH-or-CLOSE on 5.8–7.0% of days catches
  74–83% of flash surges. Provenance/ablations: [docs/algorithms.md](docs/algorithms.md).

## Honest limits (read before use)
Screening/decision aid, **not an official warning system**; official
warnings and eyes on the water override it, and never cross flowing water.
Daily resolution (not minute-scale), point/basin rain can miss upstream
cells, snowmelt and dam-release floods are out of scope, training basins are
arid US gauges — Arabian-wadi transfer is a pilot to validate, not a claim.
One basin (Manti Creek, UT) fails badly (AUC 0.382) and four snowmelt basins
had no surge events; both are printed, not hidden, in the benchmark.

## Who pays / roadmap
Municipalities, road authorities, civil defense and flood-season NGOs own
crossing decisions; paid basin-calibration packs (local fitting, thresholds,
training) sit around the open core — no customers/revenue claimed yet.
Roadmap by user value: basin-average satellite rain input, hourly nowcast
where data quality proves out, Arabian-wadi pilot with a local partner,
SMS/WhatsApp sheet delivery. Prior art & market: [docs/prior-art-and-market.md](docs/prior-art-and-market.md).

## Reproduce
```bash
python scripts/fetch_data.py   # USGS (public domain) + Open-Meteo (CC BY 4.0)
python scripts/train.py --workdir data-work --out docs/evaluation.json --export-model
```
Built with AI assistance; every number above is from the shipped evaluation
script on real data. MIT license.
