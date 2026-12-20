# Operations and safety
- **Role:** screening/decision aid for crossing closure. NOT an official
  warning system; never overrides official warnings or local observation.
  Never cross flowing water regardless of output.
- **Runbook:** feed daily rain (gauge, satellite estimate, or forecast) for
  the upstream basin, area and aridity class; print/post the sheet; log the
  audit hash with the decision and who took it. Re-assess after any new
  upstream rain report. If rain data is stale >24 h, treat output as void.
- **Failure modes:** point rain misses upstream cells (main risk); daily
  resolution misses intra-day peaks; snowmelt/ dam-release floods are out
  of scope; basin transfer beyond arid ephemeral regimes is unvalidated.
- **Rollback:** model artifact is versioned JSON; pin the previous release
  tag to revert. Decisions are reproducible from inputs + audit hash.
- **Security:** zero runtime dependencies, no network, no secrets, inputs
  are numbers only; HTML sheet escapes all text.
- **Support/SLA (open core):** community issues on GitHub; paid calibration
  packs carry their own terms. No uptime claim for the open tool.
