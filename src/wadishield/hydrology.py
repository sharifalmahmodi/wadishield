"""Runoff physics: SCS Curve Number, original and antecedent-moisture-modified.

Original SCS-CN (USDA TR-55): S = 25400/CN - 254 (mm), Ia = 0.2*S,
Q = (P-Ia)^2/(P-Ia+S) for P > Ia else 0, with a fixed CN.

Modified here (documented adaptation): CN is not fixed. It moves between a
dry and a wet bound with the Wadi Memory Index (evaporation-decayed
antecedent precipitation), because ephemeral arid channels switch from
near-total infiltration loss when dry to efficient runoff when pre-wetted:
    CN_eff = CN_dry + (CN_wet-CN_dry) * WMI/(WMI+K)
and initial abstraction ratio lambda shrinks as WMI grows. Parameters are
fitted on training basins and frozen in the model artifact; the unmodified
fixed-CN form is kept as `scs_runoff_fixed` for before/after measurement.
"""
from __future__ import annotations
import math

def scs_runoff_fixed(precip_mm: float, cn: float = 75.0, lam: float = 0.2) -> float:
    if precip_mm <= 0: return 0.0
    s = 25400.0 / cn - 254.0
    ia = lam * s
    if precip_mm <= ia: return 0.0
    return (precip_mm - ia) ** 2 / (precip_mm - ia + s)

def wadi_memory_index(rain_mm, et0_mm=None, tau_days: float = 6.0) -> float:
    """Evaporation-decayed antecedent precipitation (mm-equivalent).

    rain_mm is oldest..newest daily precipitation ending yesterday.
    Each day's rain is discounted by age and by cumulative evaporative
    demand since it fell, so a wet spell in cool weather is remembered
    longer than the same spell under extreme ET0.
    """
    total = 0.0; et_since = 0.0
    n = len(rain_mm)
    for i in range(n - 1, -1, -1):
        age = n - 1 - i
        if et0_mm is not None and i < len(et0_mm):
            et_since += max(0.0, et0_mm[i])
        total += max(0.0, rain_mm[i]) * math.exp(-age / tau_days) * math.exp(-et_since / 60.0)
    return total

def scs_runoff_modified(precip_mm: float, wmi: float, cn_dry: float = 62.0,
                        cn_wet: float = 92.0, k_wmi: float = 18.0) -> float:
    frac = wmi / (wmi + k_wmi) if wmi > 0 else 0.0
    cn = cn_dry + (cn_wet - cn_dry) * frac
    lam = 0.20 - 0.15 * frac  # pre-wetted channel abstracts less
    return scs_runoff_fixed(precip_mm, cn=cn, lam=lam)
