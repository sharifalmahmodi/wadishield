# Algorithms — provenance, modification, and the original ACC

| Algorithm | Source | Status here | Measured against |
|---|---|---|---|
| SCS Curve Number runoff | USDA TR-55 (fixed CN, Ia=0.2S) | **Modified** (below) | original fixed-CN on identical rows |
| Wadi Memory Index | antecedent-precipitation-index family | **Adapted**: evaporation-decayed API | ablation removing WMI features |
| Gradient-boosted stumps | Friedman GBM, logistic loss | Implemented from scratch (histogram splits), no ML library at runtime or training | logistic regression from scratch, climatology |
| Platt calibration | Platt 1999 | As-is, fitted per fold | Brier/log-loss reported |
| **ACC — Asymmetric Conformal Closure** | **Designed from scratch for this problem** | Original policy layer | no-delta, symmetric 0.5, fixed rain rule, always-open |

## Modified known algorithm: antecedent-moisture SCS-CN
Fixed CN assumes the same infiltration behaviour every day. Ephemeral arid
channels violate this twice: a dry bed absorbs the first storm almost
entirely (transmission loss), while a pre-wetted bed converts the next storm
to runoff efficiently. Modification: `CN_eff = CN_dry + (CN_wet-CN_dry) *
WMI/(WMI+K)` and initial-abstraction ratio falls 0.20 → 0.05 as WMI grows,
where WMI is evaporation-decayed antecedent precipitation. Before/after is
measured two ways in `docs/benchmarks.md`: runoff score AUC/AP (fixed vs
modified) and full-model ablation with WMI features removed. Where it does
not help, that is printed too.

## Original algorithm: ACC (Asymmetric Conformal Closure)
**Problem.** Closure decisions have asymmetric loss: a missed flash flood can
kill; a false closure costs hours. Accuracy-optimal (0.5) thresholds and
fixed rain rules both ignore this, and point probabilities ignore basin-shift
uncertainty when the crossing has no gauge.

**Formulation.** Given danger probability `p`, cost ratio `r = c_miss/c_false`,
and tolerance `alpha` for missed danger:
1. Calibrate `delta` on held-out basins = smallest value with
   missed-danger rate `FN/(TP+FN) <= alpha` when closing iff `p+delta >= tau`.
2. Bayes threshold `tau = 1/(1+r)`.
3. Decide CLOSE iff `p + delta >= tau`.

**Pseudocode:** `policy.calibrate_delta` sorts danger-day probabilities
(O(n log n)); decision is O(1) and monotone in `p` (a higher probability can
never flip CLOSE to OPEN — a safety invariant, unit-tested).

**Correctness/edge cases.** On calibration basins the missed-danger bound
holds by construction; on unseen basins it is an empirical claim, measured
by split-basin backtest (calibrate on half the basins, test on the other
half, both directions) — never asserted as a distribution-free guarantee,
because basin shift breaks exchangeability. `delta` saturates at 1; zero
danger days in calibration returns 0 and is flagged in the model card.
Costs must be positive; the ratio is a declared policy input, not hidden.

**Why ready-made methods were not enough.** Conformal prediction gives
coverage for a label, not a cost-asymmetric action; cost-sensitive
thresholding gives the Bayes action for a point estimate, not a bound
calibrated under basin shift. ACC is the composition, with each part
ablated in the benchmark.
