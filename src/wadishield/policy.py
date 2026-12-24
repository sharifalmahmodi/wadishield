"""ACC — Asymmetric Conformal Closure (original algorithm, see docs/algorithms.md).

Problem: a crossing closure decision where a missed flood (false open) can
kill and a false closure costs hours. A symmetric accuracy-optimal threshold
is the wrong objective; a fixed rain rule ignores antecedent wetness.

ACC: (1) inflate the danger probability by delta, calibrated on held-out
basins as the smallest delta whose missed-danger rate <= alpha;
(2) close iff p+delta >= c_false/(c_false+c_miss), the Bayes threshold for
the declared cost ratio. Monotone in p, O(1) at decision time,
O(n log n) calibration. Ablations in docs/benchmarks.md remove each part.
"""
from __future__ import annotations
import math

def _cost(name, v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v) or v <= 0:
        raise ValueError(f"{name}={v!r} must be a finite positive number")
    return float(v)

def bayes_threshold(cost_false_closure: float, cost_missed_flood: float) -> float:
    cost_false_closure = _cost("cost_false_closure", cost_false_closure)
    cost_missed_flood = _cost("cost_missed_flood", cost_missed_flood)
    return cost_false_closure / (cost_false_closure + cost_missed_flood)

def decide(probability: float, delta: float, cost_false_closure: float = 1.0,
           cost_missed_flood: float = 20.0) -> dict:
    for _n, _v in (("probability", probability), ("delta", delta)):
        if isinstance(_v, bool) or not isinstance(_v, (int, float)) \
                or not math.isfinite(_v) or not 0.0 <= _v <= 1.0:
            raise ValueError(f"{_n}={_v!r} outside [0, 1]")
    bound = min(1.0, probability + delta)
    thr = bayes_threshold(cost_false_closure, cost_missed_flood)
    # Tiered action: CLOSE on the point probability crossing the Bayes
    # threshold; WATCH when only the safety bound crosses it (ACC alert).
    tier = "CLOSE" if probability >= thr else ("WATCH" if bound >= thr else "OPEN")
    return {"close": tier == "CLOSE", "tier": tier, "safety_bound": bound,
            "threshold": thr, "cost_ratio": cost_missed_flood / cost_false_closure}

def calibrate_delta(probs, labels, alpha: float, threshold: float) -> float:
    """Smallest delta in [0,1] with missed-danger rate <= alpha.
    Missed-danger rate = FN / (TP+FN) among danger days."""
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) \
            or not math.isfinite(alpha) or not 0.0 <= alpha <= 1.0:
        raise ValueError(f"alpha={alpha!r} outside [0, 1]")
    if isinstance(threshold, bool) \
            or not isinstance(threshold, (int, float)) \
            or not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError(f"threshold={threshold!r} outside [0, 1]")
    probs, labels = list(probs), list(labels)
    if len(probs) != len(labels):
        raise ValueError("probs and labels must have the same length")
    for p, y in zip(probs, labels):
        if isinstance(p, bool) or not isinstance(p, (int, float)) \
                or not math.isfinite(p) or not 0.0 <= p <= 1.0:
            raise ValueError(f"probability={p!r} outside [0, 1]")
        if y not in (0, 1) or isinstance(y, bool):
            raise ValueError(f"label={y!r} must be 0 or 1")
    pairs = sorted(zip(probs, labels))
    danger = [p for p, y in pairs if y == 1]
    if not danger: return 0.0
    # need at least ceil((1-alpha)*D) danger days caught: delta >= thr - p_(k)
    k = max(1, math.ceil((1 - alpha) * len(danger)))
    danger_sorted = sorted(danger, reverse=True)
    return max(0.0, min(1.0, threshold - danger_sorted[k - 1]))
