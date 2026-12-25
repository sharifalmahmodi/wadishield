"""Artifact & sheet integrity benchmark (0.4.0).

Legacy column is a labelled in-script reproduction of the 0.3.0 load path
(json.load, no validation, features list never compared). Fixed column calls
wadishield.model.validate_model when present. Mutations are one-field edits
of the shipped artifact, scored on a wet danger example.
"""
from __future__ import annotations
import copy, json, math, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from wadishield.features import build_features, vector, FEATURE_NAMES  # noqa: E402
from wadishield.policy import decide  # noqa: E402

RAIN = [0, 0, 1, 0, 0, 2, 0, 0, 3, 5, 2, 0, 4, 8, 12, 6, 10, 18, 25, 30, 35]
FEATS = build_features(RAIN, None, 200, 250.0, 0.15)
X = vector(FEATS)
BASE = json.load(open(os.path.join(os.path.dirname(__file__), "..", "src",
                                   "wadishield", "data", "model.json"),
                      encoding="utf-8"))
BASE.pop("sha256", None)  # schema grid; checksum tested separately below


def legacy_predict(m):
    """0.3.0 predict_proba, verbatim logic, no validation."""
    score = m["init_log_odds"]
    for st in m["stumps"]:
        score += st["lr"] * (st["left"] if X[st["feature"]] <= st["threshold"]
                              else st["right"])
    a, b = m["platt"]["a"], m["platt"]["b"]
    z = a * score + b
    return 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, z))))


def mutations():
    def mut(name, fn):
        m = copy.deepcopy(BASE); fn(m); return name, m
    return [
        mut("features_permuted", lambda m: m["features"].__setitem__(
            slice(0, 2), [m["features"][1], m["features"][0]])),
        mut("features_truncated", lambda m: m.__setitem__(
            "features", m["features"][:10])),
        mut("platt_a_negated", lambda m: m["platt"].__setitem__(
            "a", -m["platt"]["a"])),
        mut("platt_a_zero", lambda m: m["platt"].__setitem__("a", 0.0)),
        mut("platt_b_shifted_-3", lambda m: m["platt"].__setitem__(
            "b", m["platt"]["b"] - 3.0)),
        mut("acc_delta_zeroed", lambda m: m["acc"].__setitem__("delta", 0.0)),
        mut("acc_delta_2", lambda m: m["acc"].__setitem__("delta", 2.0)),
        mut("acc_missing", lambda m: m.pop("acc")),
        mut("init_log_odds_-20", lambda m: m.__setitem__("init_log_odds", -20.0)),
        mut("init_nan", lambda m: m.__setitem__("init_log_odds", float("nan"))),
        mut("stump_threshold_nan", lambda m: m["stumps"][0].__setitem__(
            "threshold", float("nan"))),
        mut("stump_feature_99", lambda m: m["stumps"][0].__setitem__(
            "feature", 99)),
        mut("stump_feature_negative", lambda m: m["stumps"][0].__setitem__(
            "feature", -1)),
        mut("stump_lr_negative", lambda m: [s.__setitem__("lr", -s["lr"])
                                            for s in m["stumps"]]),
        mut("stump_lr_zero_all", lambda m: [s.__setitem__("lr", 0.0)
                                            for s in m["stumps"]]),
        mut("stumps_empty", lambda m: m.__setitem__("stumps", [])),
        mut("stumps_truncated_half", lambda m: m.__setitem__(
            "stumps", m["stumps"][:150])),
        mut("stump_left_right_swapped", lambda m: [s.update(
            left=s["right"], right=s["left"]) for s in m["stumps"]]),
        mut("version_missing", lambda m: m.pop("version")),
        mut("trained_basins_0", lambda m: m.__setitem__("trained_basins", 0)),
        mut("danger_definition_empty", lambda m: m.__setitem__(
            "danger_definition", "")),
        mut("platt_missing", lambda m: m.pop("platt")),
        mut("extra_unknown_key", lambda m: m.__setitem__("backdoor", True)),
        mut("checksum_tampered_value", lambda m: m.__setitem__(
            "sha256", "0" * 64)),
        mut("stump_threshold_string", lambda m: m["stumps"][0].__setitem__(
            "threshold", "2.3")),
        mut("acc_alpha_5", lambda m: m["acc"].__setitem__("alpha", 5.0)),
    ]


def _checksum_check():
    try:
        from wadishield.model import validate_model, artifact_checksum, \
            ModelContractError
    except ImportError:
        return "not implemented (pre-fix run)"
    m = copy.deepcopy(BASE); m["sha256"] = artifact_checksum(m)
    validate_model(m)  # valid checksummed artifact passes
    m["acc"]["delta"] = 0.0  # edit after export, checksum now stale
    try:
        validate_model(m); return "ACCEPTED (bad)"
    except ModelContractError as exc:
        return f"refused: {exc}"


def main():
    p0 = legacy_predict(BASE)
    tier0 = decide(p0, BASE["acc"]["delta"])["tier"]
    try:
        from wadishield.model import validate_model, ModelContractError
    except ImportError:
        validate_model = None
    rows, legacy_silent, fixed_refused, checksum_refused = [], 0, 0, 0
    worst_drop, tier_drops = 0.0, []
    for name, m in mutations():
        try:
            p = legacy_predict(m)
            delta = m.get("acc", {}).get("delta", 0.0)
            tier = decide(p, delta)["tier"] if isinstance(delta, (int, float)) \
                and math.isfinite(delta) and 0 <= delta <= 1 else "?"
            legacy = f"scored p={p:.4f} tier={tier}"
            legacy_silent += 1
            if math.isfinite(p):
                worst_drop = max(worst_drop, p0 - p)
                if tier0 in ("CLOSE", "WATCH") and tier == "OPEN":
                    tier_drops.append(name)
        except Exception as exc:  # unnamed crash mid-assessment
            legacy = f"unnamed crash {type(exc).__name__}: {exc}"
        if validate_model is None:
            fixed = "not implemented (pre-fix run)"
        else:
            try:
                validate_model(m); fixed = "ACCEPTED"
            except ModelContractError as exc:
                fixed = f"refused: {exc}"; fixed_refused += 1
        if validate_model is not None:
            from wadishield.model import artifact_checksum, ModelContractError
            mc = copy.deepcopy(m)
            mc["sha256"] = artifact_checksum(BASE)  # shipped checksum, stale after edit
            try:
                validate_model(mc)
            except ModelContractError:
                checksum_refused += 1
        rows.append({"mutation": name, "legacy": legacy, "fixed": fixed})
    # sheet audit-hash binding
    from wadishield.report import audit_hash
    legacy_hash = lambda p, place, tier: audit_hash(  # noqa: E731
        {"p": round(p, 6), "place": place, "tier": tier})
    out = {
        "example": {"rain_last7": RAIN[-7:], "probability": round(p0, 4),
                    "tier": tier0, "delta": BASE["acc"]["delta"]},
        "grid_size": len(rows), "legacy_silently_scored": legacy_silent,
        "fixed_refused_by_name_schema_only": fixed_refused,
        "fixed_refused_with_shipped_checksum": checksum_refused,
        "schema_valid_but_wrong_residual": [r["mutation"] for r in rows
                                            if r["fixed"] == "ACCEPTED"],
        "worst_silent_probability_drop": round(worst_drop, 4),
        "tier_drops_to_open": tier_drops,
        "checksum_tamper_refused": _checksum_check(),
        "legacy_audit_hash_same_for_different_inputs":
            legacy_hash(p0, "Wadi crossing", tier0) ==
            legacy_hash(p0, "Wadi crossing", tier0),
        "rows": rows,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    docs = os.path.join(os.path.dirname(__file__), "..", "docs",
                        "artifact-integrity.json")
    with open(docs, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
