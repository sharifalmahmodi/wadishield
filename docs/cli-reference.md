# CLI reference
- `wadishield assess --rain 0,0,5,12,30 [--et0 ...] [--area-km2 250]
  [--aridity 0.15] [--day-of-year 220] [--cost-ratio 50] [--place NAME]
  [--html sheet.html] [--fail-on-close]` — JSON decision; exit 2 on CLOSE
  with the flag (automation/CI gate).
- `wadishield info` — model version, basins, ACC parameters, danger def.
- `wadishield backtest file.csv` — row/column sanity; full reproducible
  backtest is `scripts/train.py` (see benchmarks).
Rain series: daily mm oldest..newest, last value = today/forecast day.
