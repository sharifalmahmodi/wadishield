#!/usr/bin/env python3
"""Window/parsing/decision contract benchmark (0.3.0).

Legacy behaviours reproduced exactly in this script (labelled):
(a) window: 0.2.0 fed ALL supplied antecedent days to WMI/dry-spell while
    training used exactly 21; reproduced by recomputing those features
    over the full supplied series.
(b) blank tokens: 0.2.0 CLI parser deleted empty comma tokens, shifting
    every earlier day; reproduced by dropping 3 seeded interior blanks
    from a 30-day series (positions disclosed, seed 7).
Reference: true last-21-day assessment, shipped model, 20:1 cost ratio.
Also probes invalid inputs 0.3.0 must refuse by name.

Usage: python scripts/window_contract_benchmark.py --workdir <prepared dir>
"""
from __future__ import annotations
import argparse, datetime, json, math, os, random, sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from wadishield.features import build_features  # noqa: E402
from wadishield.hydrology import scs_runoff_modified, wadi_memory_index  # noqa: E402
from wadishield.model import assess, model, predict_proba  # noqa: E402
from wadishield.policy import decide  # noqa: E402

RANK = {"OPEN": 0, "WATCH": 1, "CLOSE": 2}


def legacy_window_p(rain, et0, doy, area, aridity):
    """0.2.0: WMI/dry-spell over every supplied antecedent day."""
    f = build_features(rain[-21:], et0[-21:], doy, area, aridity)
    wmi = wadi_memory_index(rain[:-1], et0[:-1])
    dry = 0
    for x in reversed(rain[:-1]):
        if x < 1.0:
            dry += 1
        else:
            break
    f["wmi"] = wmi
    f["runoff_modified_mm"] = scs_runoff_modified(rain[-1], wmi)
    f["runoff_ratio"] = f["runoff_modified_mm"] / (f["runoff_fixed_mm"] + 0.05)
    f["rain_1d_x_wmi"] = rain[-1] * wmi / 50.0
    f["dry_spell_days"] = float(min(dry, 60))
    f["wmi_x_season"] = wmi * math.sin(2 * math.pi * (doy % 365) / 365.0) / 50.0
    return predict_proba(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(__file__), "..", "docs", "window-contract.json"))
    ap.add_argument("--stride", type=int, default=7)
    args = ap.parse_args()
    delta = model()["acc"]["delta"]
    meta = json.load(open(os.path.join(args.workdir, "basins.json")))
    win = {L: dict(n=0, flip=0, adp=0.0, maxdp=0.0) for L in (42, 60, 90)}
    blank = dict(n=0, flip=0, down=0, alert=0, alert_down=0, adp=0.0)
    invariant_max = 0.0
    rng = random.Random(7)
    for m in meta:
        d = np.load(os.path.join(args.workdir, f"{m['site']}.npz"))
        rain, et0, dates = d["rain"], d["et0"], d["dates"]
        for t in range(200, len(rain) - 1, args.stride):
            if not np.all(np.isfinite(rain[t - 89:t + 1])):
                continue
            doy = datetime.date.fromisoformat(
                str(dates[t])).timetuple().tm_yday
            ref = assess(list(rain[t - 20:t + 1]), list(et0[t - 20:t + 1]),
                         doy, m["area_km2"], m["aridity"])
            tier_ref = decide(ref["probability"], delta, 1.0, 20.0)["tier"]
            for L, s in win.items():
                r = list(rain[t - L + 1:t + 1]); e = list(et0[t - L + 1:t + 1])
                p_old = legacy_window_p(r, e, doy, m["area_km2"], m["aridity"])
                s["n"] += 1
                s["adp"] += abs(p_old - ref["probability"])
                s["maxdp"] = max(s["maxdp"], abs(p_old - ref["probability"]))
                s["flip"] += decide(p_old, delta, 1.0, 20.0)["tier"] != tier_ref
                now = assess(r, e, doy, m["area_km2"], m["aridity"])
                invariant_max = max(
                    invariant_max, abs(now["probability"] - ref["probability"]))
            # blank-token compression: 30 tokens, 3 seeded interior blanks
            rt = [float(x) for x in rain[t - 29:t + 1]]
            et = [float(x) for x in et0[t - 29:t + 1]]
            drop = set(rng.sample(range(5, 29), 3))
            rc = [x for i, x in enumerate(rt) if i not in drop]
            ec = [x for i, x in enumerate(et) if i not in drop]
            p_old = legacy_window_p(rc, ec, doy, m["area_km2"], m["aridity"])
            tier_old = decide(p_old, delta, 1.0, 20.0)["tier"]
            blank["n"] += 1
            blank["adp"] += abs(p_old - ref["probability"])
            blank["flip"] += tier_old != tier_ref
            blank["down"] += RANK[tier_old] < RANK[tier_ref]
            if RANK[tier_ref] >= 1:
                blank["alert"] += 1
                blank["alert_down"] += RANK[tier_old] < RANK[tier_ref]
    probes = {}
    def probe(name, fn):
        try:
            fn(); probes[name] = "accepted (BUG)"
        except Exception as exc:  # noqa: BLE001
            probes[name] = f"refused: {exc}"
    from wadishield.cli import _floats
    probe("cost_ratio_nan", lambda: decide(0.9, delta, 1.0, float("nan")))
    probe("cost_ratio_inf", lambda: decide(0.9, delta, 1.0, float("inf")))
    probe("blank_token", lambda: _floats("0,0,,35", "rain"))
    probe("string_series", lambda: assess("0" * 20 + "9", None, 220, 250, 0.15))
    probe("bool_rain", lambda: assess([True] * 21, None, 220, 250, 0.15))
    f = build_features([0] * 21, [5] * 21, 220, 250.0, 0.15)
    f["rain_1d"] = float("nan")
    probe("nan_feature", lambda: predict_proba(f))
    out = {
        "sample": f"stride-{args.stride} real basin-days, shipped model, "
                  "20:1 cost ratio; legacy 0.2.0 behaviours reproduced "
                  "in-script",
        "legacy_longer_window": {
            f"{L}_days": dict(
                judgements=s["n"], tier_flips=s["flip"],
                mean_abs_dp=round(s["adp"] / s["n"], 6),
                max_abs_dp=round(s["maxdp"], 6))
            for L, s in win.items()},
        "window_invariance_after_fix_max_abs_dp": invariant_max,
        "legacy_blank_token_compression": dict(
            judgements=blank["n"], tier_flips=blank["flip"],
            tier_flip_rate=round(blank["flip"] / blank["n"], 4),
            dangerous_downgrades=blank["down"],
            full_alerts=blank["alert"],
            alert_downgraded_share=round(
                blank["alert_down"] / max(1, blank["alert"]), 4),
            mean_abs_dp=round(blank["adp"] / blank["n"], 6)),
        "invalid_probes": probes,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
