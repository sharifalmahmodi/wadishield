"""Feature construction shared by training and runtime (single source)."""
from __future__ import annotations
import math
from .hydrology import wadi_memory_index, scs_runoff_fixed, scs_runoff_modified

FEATURE_NAMES = [
    "rain_1d", "rain_3d", "rain_7d", "rain_14d", "rain_max_3d",
    "wmi", "runoff_fixed_mm", "runoff_modified_mm", "runoff_ratio",
    "et0_7d", "season_sin", "season_cos", "log_area_km2", "aridity",
    "rain_1d_x_wmi", "dry_spell_days", "rain_2d", "rain_5d", "rain_30d",
    "intensity_share", "rain_3d_per_sqrt_area", "wmi_x_season",
]

def build_features(rain_mm, et0_mm, day_of_year: int, area_km2: float,
                   aridity: float) -> dict:
    """rain_mm/et0_mm: daily series oldest..newest, last element = today
    (observed or forecast rain for the danger day). Danger is assessed for
    the coming 24 h given rain up to and including today."""
    r = [max(0.0, float(x)) for x in rain_mm]
    e = [max(0.0, float(x)) for x in (et0_mm if et0_mm is not None else [4.0] * len(r))]
    while len(r) < 21: r.insert(0, 0.0)
    while len(e) < len(r): e.insert(0, 4.0)
    wmi = wadi_memory_index(r[:-1], e[:-1])
    q_fixed = scs_runoff_fixed(r[-1])
    q_mod = scs_runoff_modified(r[-1], wmi)
    dry = 0
    for x in reversed(r[:-1]):
        if x < 1.0: dry += 1
        else: break
    ang = 2 * math.pi * (day_of_year % 365) / 365.0
    return {
        "rain_1d": r[-1], "rain_3d": sum(r[-3:]), "rain_7d": sum(r[-7:]),
        "rain_14d": sum(r[-14:]), "rain_max_3d": max(r[-3:]),
        "wmi": wmi, "runoff_fixed_mm": q_fixed, "runoff_modified_mm": q_mod,
        "runoff_ratio": q_mod / (q_fixed + 0.05),
        "et0_7d": sum(e[-7:]), "season_sin": math.sin(ang),
        "season_cos": math.cos(ang),
        "log_area_km2": math.log10(max(1.0, area_km2)),
        "aridity": float(aridity), "rain_1d_x_wmi": r[-1] * wmi / 50.0,
        "dry_spell_days": float(min(dry, 60)),
        "rain_2d": sum(r[-2:]), "rain_5d": sum(r[-5:]), "rain_30d": sum(r[-21:]),
        "intensity_share": r[-1] / (sum(r[-7:]) + 1.0),
        "rain_3d_per_sqrt_area": sum(r[-3:]) / (area_km2 ** 0.5),
        "wmi_x_season": wmi * math.sin(ang) / 50.0,
    }

def vector(feats: dict) -> list:
    return [float(feats[k]) for k in FEATURE_NAMES]
