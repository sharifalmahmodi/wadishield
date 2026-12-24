# CLI reference
- `wadishield assess --rain <21+ daily mm> [--et0 ...] [--area-km2 250]
  [--aridity 0.15] [--day-of-year 220] [--cost-ratio 50] [--place NAME]
  [--assume-dry-history] [--html sheet.html] [--fail-on-close]` — JSON
  decision incl. `history_days`/`window_days`/`days_ignored`/`assumed_dry_days`/`et0_assumed`; exit 2 on
  CLOSE with the flag (automation/CI gate); exit 3 on input-contract
  violations (short history without `--assume-dry-history`, negative/NaN
  values, misaligned ET0, out-of-range area/aridity/day-of-year), with the
  offending field named on stderr.
- `wadishield info` — model version, basins, ACC parameters, danger def.
- `wadishield backtest file.csv` — row/column sanity; full reproducible
  backtest is `scripts/train.py` (see benchmarks).
Rain series: daily mm oldest..newest, last value = today/forecast day.
