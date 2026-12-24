# Changelog
## 0.2.0 — 2026-12-24
Input contract: rain series shorter than the 21-day training window are
refused instead of silently zero-padded as dry (measured: 7-day input
downgraded 25.4% of alerts on 36,527 real basin-days); explicit
`assume_dry_history` / `--assume-dry-history` opt-in, declared in output
(`history_days`, `assumed_dry_days`, `et0_assumed`). Negative/NaN/inf or
physically impossible rain/ET0, misaligned ET0, out-of-range
area/aridity/day-of-year refused with the field named (CLI exit 3);
`decide()` refuses NaN/out-of-range probability/delta. Feature `rain_30d`
renamed `rain_21d` (it always summed 21 days; model coefficients unchanged,
full-history predictions identical). Breaking: short-series callers must
supply 21 days or declare the dry-history assumption.
## 0.1.0 — 2026-12-20
First release: rain-only ungauged flash-flood danger model (stump boosting
from scratch), modified SCS-CN + Wadi Memory Index, ACC closure policy,
English/Arabic crossing sheet, LOBO + temporal evaluation, ablations.
Compatibility: CLI flags and JSON keys are stable within 0.x; model
artifact format versioned in `info`. Deprecations announced here one
minor release ahead.
