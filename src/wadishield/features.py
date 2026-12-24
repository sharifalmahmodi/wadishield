"""Feature construction shared by training and runtime (single source)."""
from __future__ import annotations
import math
from .hydrology import wadi_memory_index, scs_runoff_fixed, scs_runoff_modified

FEATURE_NAMES = [
    "rain_1d", "rain_3d", "rain_7d", "rain_14d", "rain_max_3d",
    "wmi", "runoff_fixed_mm", "runoff_modified_mm", "runoff_ratio",
    "et0_7d", "season_sin", "season_cos", "log_area_km2", "aridity",
    "rain_1d_x_wmi", "dry_spell_days", "rain_2d", "rain_5d", "rain_21d",
    "intensity_share", "rain_3d_per_sqrt_area", "wmi_x_season",
]

HISTORY_DAYS = 21  # antecedent window the model was trained on

class InputContractError(ValueError):
    """Input violates the documented contract; message names the field."""

def _series(name, values, hi):
    if isinstance(values, (str, bytes)):
        raise InputContractError(
            f"{name} must be a sequence of numbers, not a string")
    out = []
    for i, x in enumerate(values):
        if isinstance(x, bool):
            raise InputContractError(f"{name}[{i}]={x!r} is not a number")
        try: v = float(x)
        except (TypeError, ValueError):
            raise InputContractError(f"{name}[{i}]={x!r} is not a number")
        if not math.isfinite(v) or v < 0.0 or v > hi:
            raise InputContractError(
                f"{name}[{i}]={v} outside physical range [0, {hi:g}] mm/day")
        out.append(v)
    return out

def validate_inputs(rain_mm, et0_mm, day_of_year, area_km2, aridity,
                    assume_dry_history=False):
    """Enforce the input contract (0.2.0). Returns cleaned (rain, et0).

    Missing antecedent history is NOT dry history: a series shorter than
    HISTORY_DAYS is refused unless the caller explicitly assumes the
    unobserved days were dry (assume_dry_history=True), which is then
    declared in the assessment output. Measured cost of the old silent
    zero-padding: docs/history-contract.json.
    """
    r = _series("rain_mm", rain_mm, 2000.0)
    if not r:
        raise InputContractError("rain_mm is empty; last value must be today")
    if len(r) < HISTORY_DAYS and not assume_dry_history:
        raise InputContractError(
            f"rain_mm has {len(r)} days; the model needs {HISTORY_DAYS} days "
            "of antecedent history (missing days are not dry days). Supply "
            "the full series or pass assume_dry_history=True / "
            "--assume-dry-history to declare the unobserved days dry.")
    if et0_mm is None:
        e = [4.0] * len(r)
    else:
        e = _series("et0_mm", et0_mm, 30.0)
        if len(e) != len(r):
            raise InputContractError(
                f"et0_mm has {len(e)} days but rain_mm has {len(r)}; "
                "series must align day for day (oldest..newest)")
    if not (isinstance(day_of_year, int)
            and not isinstance(day_of_year, bool)
            and 1 <= day_of_year <= 366):
        raise InputContractError(f"day_of_year={day_of_year!r} outside 1..366")
    for _name, _val in (("area_km2", area_km2), ("aridity", aridity)):
        if isinstance(_val, bool) or not isinstance(_val, (int, float)):
            raise InputContractError(f"{_name}={_val!r} is not a number")
    if not (math.isfinite(area_km2) and 0.0 < area_km2 <= 1e7):
        raise InputContractError(f"area_km2={area_km2!r} outside (0, 1e7]")
    if not (math.isfinite(aridity) and 0.0 < aridity <= 1.0):
        raise InputContractError(
            f"aridity={aridity!r} outside (0, 1] (mean precip / PET; "
            "training basins 0.062-0.406)")
    return r, e

def build_features(rain_mm, et0_mm, day_of_year: int, area_km2: float,
                   aridity: float, assume_dry_history: bool = False) -> dict:
    """rain_mm/et0_mm: daily series oldest..newest, last element = today
    (observed or forecast rain for the danger day). Danger is assessed for
    the coming 24 h given rain up to and including today."""
    r, e = validate_inputs(rain_mm, et0_mm, day_of_year, area_km2, aridity,
                           assume_dry_history)
    while len(r) < HISTORY_DAYS: r.insert(0, 0.0); e.insert(0, 4.0)
    # 0.3.0 window contract: training always used exactly HISTORY_DAYS.
    # Extra supplied days are ignored (declared by assess()), never fed to
    # WMI/dry-spell as out-of-distribution antecedent history.
    r, e = r[-HISTORY_DAYS:], e[-HISTORY_DAYS:]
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
        "rain_2d": sum(r[-2:]), "rain_5d": sum(r[-5:]), "rain_21d": sum(r[-21:]),
        "intensity_share": r[-1] / (sum(r[-7:]) + 1.0),
        "rain_3d_per_sqrt_area": sum(r[-3:]) / (area_km2 ** 0.5),
        "wmi_x_season": wmi * math.sin(ang) / 50.0,
    }

def vector(feats: dict) -> list:
    out = []
    for k in FEATURE_NAMES:
        if k not in feats:
            raise InputContractError(f"feature {k!r} is missing")
        v = feats[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            raise InputContractError(f"feature {k}={v!r} is not finite")
        out.append(float(v))
    return out
