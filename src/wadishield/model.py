"""Gradient-boosted decision stumps, trained from scratch (scripts/train.py),
exported to JSON, evaluated here with zero dependencies.

0.4.0 artifact integrity contract: model.json is validated on load (schema,
feature order == FEATURE_NAMES, finite parameters, monotone Platt slope,
ACC delta in [0, 1], no unknown keys) and its `sha256` checksum over the
canonical form is verified when present. A corrupted or regenerated
artifact is refused by field name instead of silently scored. Measured
cost of the old unvalidated load: docs/artifact-integrity.json (23/26
one-field mutations silently scored; 6 dropped a CLOSE example to OPEN).
"""
from __future__ import annotations
import hashlib, json, math, os
from .features import FEATURE_NAMES, build_features, vector

class ModelContractError(ValueError):
    """Model artifact violates the integrity contract; message names the field."""

_KEYS = {"version", "trained_basins", "init_log_odds", "stumps", "platt",
         "acc", "danger_definition", "features", "sha256"}

def artifact_checksum(m: dict) -> str:
    body = {k: v for k, v in m.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def _finite(name, v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise ModelContractError(f"{name}={v!r} is not a finite number")
    return float(v)

def validate_model(m) -> dict:
    """Enforce the artifact contract; returns m unchanged when valid."""
    if not isinstance(m, dict):
        raise ModelContractError("model artifact is not a JSON object")
    unknown = sorted(set(m) - _KEYS)
    if unknown:
        raise ModelContractError(f"unknown artifact key(s): {unknown}")
    for k in sorted(_KEYS - {"sha256"}):
        if k not in m:
            raise ModelContractError(f"artifact is missing {k!r}")
    if not isinstance(m["version"], str) or not m["version"]:
        raise ModelContractError(f"version={m['version']!r} is not a version string")
    if isinstance(m["trained_basins"], bool) \
            or not isinstance(m["trained_basins"], int) \
            or m["trained_basins"] <= 0:
        raise ModelContractError(
            f"trained_basins={m['trained_basins']!r} must be a positive integer")
    _finite("init_log_odds", m["init_log_odds"])
    if m["features"] != FEATURE_NAMES:
        raise ModelContractError(
            "features list does not match FEATURE_NAMES order; stump feature "
            "indices would silently address the wrong inputs")
    if not isinstance(m["stumps"], list) or not m["stumps"]:
        raise ModelContractError("stumps must be a non-empty list")
    for i, st in enumerate(m["stumps"]):
        if not isinstance(st, dict) or set(st) != {"feature", "threshold",
                                                  "left", "right", "lr"}:
            raise ModelContractError(f"stumps[{i}] has wrong keys")
        if isinstance(st["feature"], bool) or not isinstance(st["feature"], int) \
                or not 0 <= st["feature"] < len(FEATURE_NAMES):
            raise ModelContractError(
                f"stumps[{i}].feature={st['feature']!r} outside "
                f"0..{len(FEATURE_NAMES) - 1}")
        for k in ("threshold", "left", "right", "lr"):
            _finite(f"stumps[{i}].{k}", st[k])
        if st["lr"] <= 0:
            raise ModelContractError(f"stumps[{i}].lr={st['lr']} must be > 0")
    platt = m["platt"]
    if not isinstance(platt, dict) or set(platt) != {"a", "b"}:
        raise ModelContractError("platt must be an object with keys a, b")
    if _finite("platt.a", platt["a"]) <= 0:
        raise ModelContractError(
            f"platt.a={platt['a']} must be > 0 (a non-positive slope inverts "
            "the danger ranking)")
    _finite("platt.b", platt["b"])
    acc = m["acc"]
    if not isinstance(acc, dict) or not {"delta"} <= set(acc) \
            <= {"delta", "alpha", "cost_ratio"}:
        raise ModelContractError("acc must carry delta (alpha/cost_ratio optional)")
    if not 0.0 <= _finite("acc.delta", acc["delta"]) <= 1.0:
        raise ModelContractError(f"acc.delta={acc['delta']} outside [0, 1]")
    if "alpha" in acc and not 0.0 <= _finite("acc.alpha", acc["alpha"]) <= 1.0:
        raise ModelContractError(f"acc.alpha={acc['alpha']} outside [0, 1]")
    if "cost_ratio" in acc and _finite("acc.cost_ratio", acc["cost_ratio"]) <= 0:
        raise ModelContractError(f"acc.cost_ratio={acc['cost_ratio']} must be > 0")
    if not isinstance(m["danger_definition"], str) \
            or not m["danger_definition"].strip():
        raise ModelContractError("danger_definition must be a non-empty string")
    if "sha256" in m and m["sha256"] != artifact_checksum(m):
        raise ModelContractError(
            "sha256 checksum mismatch: artifact content does not match its "
            "recorded checksum (corrupted or edited after export)")
    return m

def _load():
    path = os.path.join(os.path.dirname(__file__), "data", "model.json")
    with open(path, encoding="utf-8") as f:
        return validate_model(json.load(f))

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
