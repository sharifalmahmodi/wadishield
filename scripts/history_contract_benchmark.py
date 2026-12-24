#!/usr/bin/env python3
"""History-contract benchmark (0.2.0): cost of treating missing antecedent
history as dry, measured on the real prepared USGS/ERA5 rows with the
shipped model. The old 0.1.0 silent zero-padding is reproduced exactly by
assume_dry_history=True on a truncated series; the reference is the full
21-day history for the same basin-day. Also probes invalid inputs, which
0.2.0 must refuse. Pre-registered bars are in the release notes /
docs/benchmarks.md.

Usage: python scripts/history_contract_benchmark.py --workdir <prepared dir>
       (dir containing basins.json + <site>.npz, as built by fetch/train)
Writes docs/history-contract.json next to the repo root by default.
"""
from __future__ import annotations
import argparse, datetime, json, os, sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from wadishield.model import assess, model  # noqa: E402
from wadishield.policy import decide  # noqa: E402

RANK = {"OPEN": 0, "WATCH": 1, "CLOSE": 2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True,
                    help="prepared data dir (basins.json + <site>.npz)")
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(__file__), "..", "docs", "history-contract.json"))
    ap.add_argument("--stride", type=int, default=5)
    args = ap.parse_args()
    delta = model()["acc"]["delta"]
    meta = json.load(open(os.path.join(args.workdir, "basins.json")))
    keys = (14, 7, 3)
    res = {k: dict(n=0, flip=0, down=0, up=0, adp=0.0, alert=0,
                   alert_down=0, wet=0, wet_flip=0, wet_down=0)
           for k in keys}
    for m in meta:
        d = np.load(os.path.join(args.workdir, f"{m['site']}.npz"))
        rain, et0, q, dates = d["rain"], d["et0"], d["q"], d["dates"]
        for t in range(21, len(q) - 1, args.stride):
            if not (np.isfinite(q[t]) and np.isfinite(q[t - 1])):
                continue
            doy = datetime.date.fromisoformat(
                str(dates[t])).timetuple().tm_yday
            full = assess(list(rain[t - 20:t + 1]), list(et0[t - 20:t + 1]),
                          doy, m["area_km2"], m["aridity"])
            ft = decide(full["probability"], delta, 1.0, 20.0)["tier"]
            wet = float(np.sum(rain[t - 20:t - 6])) > 20
            for k in keys:
                r = assess(list(rain[t - k + 1:t + 1]),
                           list(et0[t - k + 1:t + 1]), doy,
                           m["area_km2"], m["aridity"],
                           assume_dry_history=True)  # = 0.1.0 behaviour
                tier = decide(r["probability"], delta, 1.0, 20.0)["tier"]
                s = res[k]
                s["n"] += 1
                s["adp"] += abs(r["probability"] - full["probability"])
                s["flip"] += tier != ft
                s["down"] += RANK[tier] < RANK[ft]
                s["up"] += RANK[tier] > RANK[ft]
                if RANK[ft] >= 1:
                    s["alert"] += 1
                    s["alert_down"] += RANK[tier] < RANK[ft]
                if wet:
                    s["wet"] += 1
                    s["wet_flip"] += tier != ft
                    s["wet_down"] += RANK[tier] < RANK[ft]
    out = {"sample": "stride-5 basin-days, shipped model, 20:1 cost ratio",
           "truncated_history": {}}
    for k, s in res.items():
        out["truncated_history"][f"{k}_days"] = dict(
            judgements=s["n"],
            tier_flip_rate=round(s["flip"] / s["n"], 4),
            dangerous_downgrade_rate=round(s["down"] / s["n"], 4),
            upgrade_rate=round(s["up"] / s["n"], 4),
            mean_abs_dp=round(s["adp"] / s["n"], 4),
            full_alerts=s["alert"],
            alert_downgraded_share=round(s["alert_down"] / max(1, s["alert"]), 4),
            wet_antecedent_days=s["wet"],
            wet_flip_rate=round(s["wet_flip"] / max(1, s["wet"]), 4),
            wet_downgrade_rate=round(s["wet_down"] / max(1, s["wet"]), 4))
    probes = {
        "negative_rain": lambda: assess([0] * 20 + [-30], [5] * 21, 220, 250, 0.15),
        "nan_rain": lambda: assess([0] * 20 + [float("nan")], [5] * 21, 220, 250, 0.15),
        "inf_rain": lambda: assess([0] * 20 + [float("inf")], [5] * 21, 220, 250, 0.15),
        "short_et0": lambda: assess([0] * 20 + [30], [5] * 3, 220, 250, 0.15),
        "short_history": lambda: assess([0] * 6 + [35], None, 220, 250, 0.15),
        "area_zero": lambda: assess([0] * 21, [5] * 21, 220, 0, 0.15),
        "aridity_5": lambda: assess([0] * 21, [5] * 21, 220, 250, 5.0),
        "doy_999": lambda: assess([0] * 21, [5] * 21, 999, 250, 0.15),
        "decide_nan": lambda: decide(float("nan"), delta, 1, 20),
        "decide_p_gt_1": lambda: decide(1.5, delta, 1, 20),
    }
    out["invalid_probes"] = {}
    for name, fn in probes.items():
        try:
            fn()
            out["invalid_probes"][name] = "ACCEPTED (bug)"
        except ValueError as exc:
            out["invalid_probes"][name] = f"refused: {exc}"
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
