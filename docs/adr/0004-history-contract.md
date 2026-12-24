# ADR 0004 — Missing antecedent history is refused, not assumed dry
Status: accepted, 0.2.0 (2026-12-24).
Context: build_features zero-padded series shorter than 21 days, so missing
antecedent rain was treated as observed dry weather — the exact state that
makes ephemeral channels absorb runoff. The README example itself passed
7 values. Measured on 36,527 real basin-days: 7-day input flipped 1.91% of
tiers (all downgrades) and downgraded 25.4% of alerts.
Decision: refuse <21 days by default; allow an explicit, output-declared
dry-history assumption for operators who genuinely know the prior days were
dry. Validate physical ranges and series alignment; name the field.
Alternatives rejected: widening delta for short history (unmeasured,
hides missing data behind a fudge); imputing climatological rain (fabricates
wetness in the other direction); warning-only (warnings get ignored in
automation, and --fail-on-close exists for gates).
Consequences: breaking for short-series callers, declared in CHANGELOG;
full-history predictions bit-identical; model unchanged.
