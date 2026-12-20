# Prior art, gap, and market

## Problem scale (named sources)
Floods were the deadliest disaster type in 2024: 5,885 deaths and 48.8M
people affected (EM-DAT 2024, via UNDRR/ReliefWeb). WMO's State of Global
Water Resources 2024 records >2,500 flood deaths and 4M displaced in Africa
alone that year. In arid regions the lethal form is the wadi flash flood:
a dry crossing becomes impassable in minutes, often from rain that fell
upstream, out of sight — the exact failure mode of "it isn't raining here".

## Strongest alternatives (searched 2026-12-20)
- **Google Flood Hub + open-sourced hydrology framework** (2026): LSTM river
  forecasting trained on Caravan; state of the art for gauged riverine
  basins, needs ML infrastructure and basin attributes.
- **MRRpy** (2026): distributed physics rainfall-runoff + inundation maps
  from DEM; powerful, compute/DEM-heavy, maps water rather than deciding a
  crossing closure under asymmetric loss.
- **National Water Level Forecast / GEOGLOWS**: operational national systems.
- Fixed rain thresholds and local rules of thumb: the real incumbent at
  rural crossings.

## Gap claimed (combination, within searched sources)
None found combining: (1) rain-only danger probability for an **ungauged**
arid basin, proven leave-one-basin-out on real instrument gauges;
(2) an asymmetric-cost closure policy with a bound calibrated under basin
shift (ACC); (3) offline zero-dependency CLI + Arabic RTL crossing sheet
for low-connectivity communities; (4) audit hash + CI gate exit code.
Each ingredient exists somewhere; the combination and the decision framing
are the contribution. No "first/only in the world" claim beyond this.

## Payer and livelihood
- **Primary:** municipalities / road authorities / civil-defense units
  responsible for wadi crossings; humanitarian NGOs running flood-season
  access. Pain: deaths, stranded vehicles, cut-off villages, liability.
- **Fallback:** insurers/reinsurers and infrastructure operators screening
  crossing portfolios; paid basin-calibration packs (local gauge fitting,
  threshold setting, training) around the open core.
- **Pricing anchors (assumptions, not revenue):** crossing-season pack
  $300–1,500 per crossing cluster; portfolio screening $5k–25k. No
  customers or revenue are claimed. Payment route and any outreach are the
  maintainer's decision per engagement; nothing is sent automatically.
- **Objections answered honestly:** "Google already does floods" — riverine
  gauged forecasting, not offline ungauged crossing closure. "Your basins
  are American" — true; transfer to Arabian wadis is unvalidated and is the
  pilot, not a claim. "Daily resolution" — a nowcast/screening aid, not a
  minute-scale warning system; official warnings override.
