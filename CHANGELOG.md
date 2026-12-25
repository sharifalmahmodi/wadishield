# Changelog
## 0.4.0 — 2026-12-25
Artifact & sheet integrity contract: model.json validated on load (schema,
exact feature order vs FEATURE_NAMES, finite parameters, positive Platt
slope/learning rates, ACC delta in [0, 1], no unknown keys) with sha256
checksum over the canonical artifact verified; refusals named
(ModelContractError). Measured: 23/26 one-field mutations silently scored
under 0.3.0, 6 dropped a CLOSE example (p=0.4647) to OPEN; schema refuses
21/26, shipped checksum catches the schema-valid-but-wrong remainder.
Crossing sheet dated (valid only for the assessed day) and audit hash binds
the full decision record. Clean probabilities and headline metrics unchanged
(declared, not re-run). Preregistered bar B3 (schema alone refuses 26/26)
did not trip as written — recorded in docs/artifact-integrity.json.
## 0.3.0 — 2026-12-25
Window/parsing/decision contract: blank CLI tokens refused instead of
deleted (measured: 3 blanks in 30 days flipped 0.68% of tiers and
downgraded 5.19% of alerts on 25,608 real basin-days); series longer than
21 days use exactly the last 21 (training window) with `days_ignored`
declared (legacy impact small: 0 flips, max |dp| 0.0033, printed);
non-finite costs (NaN cost ratio silently forced OPEN), string/bool
series and NaN features refused by name; crossing sheet prints its
assumptions. Clean 21-day predictions unchanged.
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
