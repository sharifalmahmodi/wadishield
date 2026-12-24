"""Gradient-boosted decision stumps, trained from scratch (scripts/train.py),
exported to JSON, evaluated here with zero dependencies."""
from __future__ import annotations
import json, math, os
from .features import FEATURE_NAMES, build_features, vector

def _load():
    path = os.path.join(os.path.dirname(__file__), "data", "model.json")
    with open(path, encoding="utf-8") as f: return json.load(f)

_MODEL = None
def model():
    global _MODEL
    if _MODEL is None: _MODEL = _load()
    return _MODEL

def predict_proba(feats: dict) -> float:
    m = model(); x = vector(feats); score = m["init_log_odds"]
    for st in m["stumps"]:
        score += st["lr"] * (st["left"] if x[st["feature"]] <= st["threshold"] else st["right"])
    # Platt calibration fitted on validation basins
    a, b = m["platt"]["a"], m["platt"]["b"]
    z = a * score + b
    return 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, z))))

def assess(rain_mm, et0_mm, day_of_year, area_km2, aridity,
           assume_dry_history: bool = False) -> dict:
    from .features import HISTORY_DAYS
    feats = build_features(rain_mm, et0_mm, day_of_year, area_km2, aridity,
                           assume_dry_history)
    p = predict_proba(feats)
    m = model()
    bound = min(1.0, p + m["acc"]["delta"])  # asymmetric conformal-style bound
    return {"probability": p, "safety_bound": bound, "features": feats,
            "model_version": m["version"], "trained_basins": m["trained_basins"],
            "history_days": len(rain_mm),
            "window_days": HISTORY_DAYS,
            "days_ignored": max(0, len(rain_mm) - HISTORY_DAYS),
            "assumed_dry_days": max(0, HISTORY_DAYS - len(rain_mm)),
            "et0_assumed": et0_mm is None}
