# ADR 0005 — Exact 21-day window, blank days refused
Status: accepted, 0.3.0 (2026-12-25).
Training features are built from exactly 21 days; runtime now truncates
longer series to the last 21 and declares days_ignored (legacy impact
measured small, 0 flips/max |dp| 0.0033, but train/serve parity is the
contract). A blank CLI token is a missing day: deleting it shifts
alignment and downgraded 5.19% of alerts in measurement, so it is
refused by position rather than compressed or zero-filled.
