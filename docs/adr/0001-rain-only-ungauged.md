# ADR 0001: Rain-only ungauged formulation
Gauge-input models cannot serve ungauged crossings, the lethal case.
Decision: features from rain/ET0/area/aridity/season only; proof is
leave-one-basin-out, so the held basin is genuinely unseen. Cost: lower
ceiling than gauge persistence (reported as a baseline, not hidden).
