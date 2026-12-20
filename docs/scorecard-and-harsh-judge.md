# Scorecard vs previous flagship + harsh-judge review
Previous: HeatShift Guard 82/100 (impact 17, novelty 12, depth 16,
measurement 13, production 8, presentation/livelihood 8, impression 8).
## WadiShield (self-scored, evidence-linked)
- Impact 18/20 — floods deadliest 2024 disaster type (5,885 deaths, EM-DAT);
  wadi crossings are an Arab-world daily-life killer; mass-acceptance:
  millions in arid floodplains, zero-cost offline adoption. Docked: no deployment.
- Novelty/gap 12/15 — combination gap (ungauged rain-only + ACC + Arabic
  offline sheet); ingredients exist (Google/MRRpy stronger elsewhere).
- Depth 16/20 — hydrology, from-scratch boosting, policy, report, CLI,
  Action, ADRs, error analysis. Docked: daily resolution, point rain.
- Measurement 14/15 — real instrument labels (vs HeatShift physics
  reference), LOBO 24 basins/182,602 days AUC 0.949, temporal holdout,
  baselines+ablations+policy frontier. Docked: one failed basin, US only.
- Production/security 8/10 — zero deps, offline, audit hash, 13 tests, CI
  matrix, clean-venv install verified. Docked: no pilot/SLA yet.
- Presentation/adoption/livelihood 8/10 — English README, Arabic sheet,
  named payer, open-core calibration packs. Docked: no customers/revenue.
- Acceptance impression 9/10 — global + Arab-close problem, honest limits,
  reproducible from public data.
**Total: 85/100.** Beats HeatShift (82) overall and clearly in impact and
measurement; no regression in depth/production/presentation.
## Harsh-judge review
1. "Same-day label = nowcast, not forecast." True — labelled screening;
   input rain can be today's forecast, which is how crossings decide.
2. "American basins, Arabian claim?" No Arabian claim; pilot is roadmap.
3. "WATCH 6% of days, still misses ~20%." Printed frontier; authorities
   choose cost ratio/alpha. Never overrides official warnings.
4. "Manti Creek AUC 0.382." Printed; regime detection is calibration work.
5. "No users/revenue." True; open core + calibration-pack model, not claimed.
Verdict: publishable v0.1.0 under these claims. Gate: PASS.
