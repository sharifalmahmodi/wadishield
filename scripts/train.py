#!/usr/bin/env python3
"""Train + evaluate WadiShield from scratch.

Data (not bundled): USGS NWIS daily discharge (public domain) for arid US
gauges + Open-Meteo ERA5 daily precip/ET0 (CC BY 4.0). Fetch with
scripts/fetch_data.py into ./data-work/, then run this script.

Evaluation: leave-one-basin-out (ungauged claim) + temporal holdout.
Baselines on identical rows: climatology, 3-day rain, original fixed-CN
SCS runoff, modified SCS runoff, logistic regression, gauge persistence.
Ablations: no WMI/modified-runoff features; no basin/season features;
ACC without delta; symmetric 0.5 threshold; fixed rain closure rule.
"""
from __future__ import annotations
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from wadishield.features import FEATURE_NAMES, build_features, vector  # noqa
from wadishield.policy import calibrate_delta  # noqa

# ---------- metrics ----------
def auc(y, s):
    y = np.asarray(y); s = np.asarray(s, float)
    order = np.argsort(s); ranks = np.empty(len(s), float); ranks[order] = np.arange(1, len(s)+1)
    # average ties
    ss = s[order]; i = 0
    while i < len(ss):
        j = i
        while j+1 < len(ss) and ss[j+1] == ss[i]: j += 1
        if j > i: ranks[order[i:j+1]] = ranks[order[i:j+1]].mean()
        i = j+1
    pos = y == 1; npos, nneg = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - npos*(npos+1)/2) / (npos*nneg)) if npos and nneg else float("nan")

def avg_precision(y, s):
    y = np.asarray(y); order = np.argsort(-np.asarray(s)); y = y[order]
    tp = np.cumsum(y); prec = tp / np.arange(1, len(y)+1)
    return float((prec * y).sum() / max(1, y.sum()))

def brier(y, p): return float(np.mean((np.asarray(p)-np.asarray(y))**2))
def logloss(y, p):
    p = np.clip(p, 1e-9, 1-1e-9); y = np.asarray(y, float)
    return float(-np.mean(y*np.log(p) + (1-y)*np.log(1-p)))

# ---------- histogram gradient boosting of stumps, from scratch ----------
class StumpBoost:
    def __init__(self, n_iter=350, lr=0.06, min_leaf=200, l2=10.0, n_bins=48, features=None):
        self.n_iter, self.lr, self.min_leaf, self.l2, self.n_bins = n_iter, lr, min_leaf, l2, n_bins
        self.features = features  # indices allowed
    def fit(self, X, y):
        X = np.asarray(X, float); y = np.asarray(y, float)
        feats = self.features if self.features is not None else list(range(X.shape[1]))
        self.edges_ = {}
        B = np.zeros(X.shape, dtype=np.int32)
        for j in feats:
            qs = np.unique(np.quantile(X[:, j], np.linspace(0, 1, self.n_bins+1)[1:-1]))
            self.edges_[j] = qs; B[:, j] = np.searchsorted(qs, X[:, j])
        prev = y.mean(); self.init_ = math.log(prev/(1-prev)); score = np.full(len(y), self.init_)
        self.stumps_ = []
        for _ in range(self.n_iter):
            p = 1/(1+np.exp(-score)); g = y - p; h = p*(1-p)
            best = None
            for j in feats:
                nb = len(self.edges_[j]) + 1
                G = np.bincount(B[:, j], weights=g, minlength=nb)
                H = np.bincount(B[:, j], weights=h, minlength=nb)
                C = np.bincount(B[:, j], minlength=nb)
                Gl, Hl, Cl = np.cumsum(G)[:-1], np.cumsum(H)[:-1], np.cumsum(C)[:-1]
                Gr, Hr, Cr = G.sum()-Gl, H.sum()-Hl, C.sum()-Cl
                ok = (Cl >= self.min_leaf) & (Cr >= self.min_leaf)
                if not ok.any(): continue
                gain = np.where(ok, Gl**2/(Hl+self.l2) + Gr**2/(Hr+self.l2) - G.sum()**2/(H.sum()+self.l2), -1e18)
                b = int(np.argmax(gain))
                if best is None or gain[b] > best[0]: best = (gain[b], j, b, Gl[b]/(Hl[b]+self.l2), Gr[b]/(Hr[b]+self.l2))
            if best is None or best[0] <= 0: break
            _, j, b, left, right = best
            thr = float(self.edges_[j][b]) if b < len(self.edges_[j]) else float(X[:, j].max())
            self.stumps_.append(dict(feature=int(j), threshold=thr, left=float(left), right=float(right), lr=self.lr))
            score += self.lr * np.where(X[:, j] <= thr, left, right)
        return self
    def raw(self, X):
        X = np.asarray(X, float); s = np.full(len(X), self.init_)
        for st in self.stumps_:
            s += st["lr"] * np.where(X[:, st["feature"]] <= st["threshold"], st["left"], st["right"])
        return s

def fit_platt(scores, y):
    a, b = 1.0, 0.0; s = np.asarray(scores, float); y = np.asarray(y, float)
    for _ in range(200):
        p = 1/(1+np.exp(-(a*s+b))); d = p-y
        ga, gb = (d*s).mean(), d.mean(); w = p*(1-p)
        haa, hab, hbb = (w*s*s).mean()+1e-6, (w*s).mean(), w.mean()+1e-6
        det = haa*hbb-hab*hab
        a -= (hbb*ga-hab*gb)/det; b -= (haa*gb-hab*ga)/det
    return a, b

def fit_logistic(X, y, iters=600, lr=0.5, l2=1e-4):
    mu, sd = X.mean(0), X.std(0)+1e-9; Z = (X-mu)/sd
    w = np.zeros(X.shape[1]); b = math.log(y.mean()/(1-y.mean()))
    for _ in range(iters):
        p = 1/(1+np.exp(-(Z@w+b))); d = p-y
        w -= lr*((Z.T@d)/len(y) + l2*w); b -= lr*d.mean()
    return (mu, sd, w, b)
def logistic_p(model, X):
    mu, sd, w, b = model; return 1/(1+np.exp(-(((X-mu)/sd)@w+b)))

# ---------- dataset ----------
def load_basins(workdir):
    meta = json.load(open(os.path.join(workdir, "basins.json")))
    basins = []
    for m in meta:
        d = np.load(os.path.join(workdir, f"{m['site']}.npz"))
        basins.append({**m, "dates": d["dates"], "q": d["q"], "rain": d["rain"], "et0": d["et0"]})
    return basins

def build_rows(basins, spec_threshold=None):
    """One row/day/basin: features from rain through day t, label = discharge
    on t+1 above the basin danger level = 98th percentile of its 2005-2015
    daily discharge (danger-regime exceedance; see docs/benchmarks.md)."""
    rows = []
    for bi, b in enumerate(basins):
        early = b["q"][[str(d) < '2016-01-01' for d in b['dates']]]
        thr = float(np.nanpercentile(early, 98))
        rain, et0, q, dates = b["rain"], b["et0"], b["q"], b["dates"]
        for t in range(21, len(q)-1):
            if not (np.isfinite(q[t+1]) and np.isfinite(q[t])): continue
            doy = int(str(dates[t])[5:7]) * 30  # coarse season proxy, refined below
            import datetime
            doy = datetime.date.fromisoformat(str(dates[t])).timetuple().tm_yday
            f = build_features(rain[t-20:t+1], et0[t-20:t+1], doy, b["area_km2"], b["aridity"])
            rows.append((bi, str(dates[t]), vector(f), int(q[t] > thr and q[t] > 2.0*max(q[t-1],1.0)),
                         float(q[t] > thr), f["rain_3d"], f["runoff_fixed_mm"], f["runoff_modified_mm"]))
    return rows

def subsample_idx(y, seed=0, neg_ratio=4):
    rng = np.random.default_rng(seed); pos = np.where(y == 1)[0]; neg = np.where(y == 0)[0]
    keep_neg = rng.choice(neg, size=min(len(neg), neg_ratio*len(pos)), replace=False)
    idx = np.concatenate([pos, keep_neg]); rng.shuffle(idx); return idx

def policy_cost(y, close, cost_miss=50.0, cost_false=1.0):
    y = np.asarray(y); close = np.asarray(close, bool)
    fn = int(((y == 1) & ~close).sum()); fp = int(((y == 0) & close).sum())
    tp = int(((y == 1) & close).sum())
    return dict(missed=fn, false_closures=fp, caught=tp,
                missed_rate=fn/max(1, fn+tp), closure_rate=float(close.mean()),
                cost_per_1000_days=(fn*cost_miss+fp*cost_false)/len(y)*1000)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workdir", default="data-work")
    ap.add_argument("--out", default="docs/evaluation.json"); ap.add_argument("--export-model", action="store_true")
    args = ap.parse_args()
    basins = load_basins(args.workdir)
    # danger threshold: median across basins of basin p99 specific discharge
    spec = float(np.median([np.nanpercentile(b["q"], 99)/b["area_km2"] for b in basins]))
    rows = build_rows(basins, spec)
    basin_id = np.array([r[0] for r in rows]); dates = np.array([r[1] for r in rows])
    X = np.array([r[2] for r in rows]); y = np.array([r[3] for r in rows])
    persist = np.array([r[4] for r in rows]); rain3 = np.array([r[5] for r in rows])
    qfix = np.array([r[6] for r in rows]); qmod = np.array([r[7] for r in rows])
    print(f"basins={len(basins)} rows={len(y)} danger_rate={y.mean():.4f} spec_thr={spec:.5f} cfs/km2")
    # ---- leave-one-basin-out ----
    oof = np.full(len(y), np.nan); oof_log = np.full(len(y), np.nan)
    oof_nowmi = np.full(len(y), np.nan); oof_nobasin = np.full(len(y), np.nan)
    wmi_feats = [FEATURE_NAMES.index(k) for k in ("wmi","runoff_modified_mm","runoff_ratio","rain_1d_x_wmi")]
    basin_feats = [FEATURE_NAMES.index(k) for k in ("log_area_km2","aridity","season_sin","season_cos")]
    allf = list(range(X.shape[1]))
    for bi in range(len(basins)):
        tr, te = basin_id != bi, basin_id == bi
        si = np.where(tr)[0][subsample_idx(y[tr], seed=bi)]; m = StumpBoost(n_iter=300).fit(X[si], y[si]); raw_tr, raw_te = m.raw(X[tr]), m.raw(X[te])
        a, b = fit_platt(raw_tr, y[tr]); oof[te] = 1/(1+np.exp(-(a*raw_te+b)))
        oof_log[te] = logistic_p(fit_logistic(X[tr], y[tr]), X[te])
        m2 = StumpBoost(n_iter=220, features=[j for j in allf if j not in wmi_feats]).fit(X[si], y[si])
        a2, b2 = fit_platt(m2.raw(X[tr]), y[tr]); oof_nowmi[te] = 1/(1+np.exp(-(a2*m2.raw(X[te])+b2)))
        m3 = StumpBoost(n_iter=220, features=[j for j in allf if j not in basin_feats]).fit(X[si], y[si])
        a3, b3 = fit_platt(m3.raw(X[tr]), y[tr]); oof_nobasin[te] = 1/(1+np.exp(-(a3*m3.raw(X[te])+b3)))
        print(f"LOBO {basins[bi]['site']} {basins[bi]['name'][:38]} n={te.sum()} danger={y[te].mean():.3f} auc={auc(y[te],oof[te]):.3f}", flush=True)
    def scores(p): return dict(auc=round(auc(y,p),4), ap=round(avg_precision(y,p),4),
                               brier=round(brier(y,p),5), logloss=round(logloss(y,p),4))
    per_basin_auc = [auc(y[basin_id==bi], oof[basin_id==bi]) for bi in range(len(basins))]
    # ---- ACC policy backtest on OOF (delta calibrated on half the basins, tested on other half, both ways) ----
    thr = 1/21.0; acc_results = []
    for fold in range(2):
        cal_b = [bi for bi in range(len(basins)) if bi % 2 == fold]
        cal = np.isin(basin_id, cal_b); te = ~cal
        delta = calibrate_delta(oof[cal], y[cal], alpha=0.20, threshold=thr)
        acc_results.append(dict(delta=round(delta,4),
            acc=policy_cost(y[te], oof[te]+delta >= thr),
            no_delta=policy_cost(y[te], oof[te] >= thr),
            symmetric_0p5=policy_cost(y[te], oof[te] >= 0.5),
            rain_rule_25mm=policy_cost(y[te], rain3[te] >= 25),
            always_open=policy_cost(y[te], np.zeros(te.sum(), bool))))
    frontier = []
    for ratio in (5, 10, 20, 50):
        t_r = 1/(1+ratio)
        frontier.append(dict(cost_ratio=ratio, threshold=round(t_r,4),
                             **policy_cost(y, oof >= t_r, cost_miss=ratio)))
    np.savez(os.path.join(args.workdir, "oof.npz"), oof=oof, y=y, basin_id=basin_id, dates=dates)
    # ---- temporal holdout ----
    tr, te = dates < "2019-01-01", dates >= "2019-01-01"
    sti = np.where(tr)[0][subsample_idx(y[tr], seed=99)]; mt = StumpBoost(n_iter=300).fit(X[sti], y[sti]); at, bt = fit_platt(mt.raw(X[tr]), y[tr])
    p_temp = 1/(1+np.exp(-(at*mt.raw(X[te])+bt)))
    ev = dict(basins=len(basins), rows=int(len(y)), danger_rate=round(float(y.mean()),4),
        spec_threshold_cfs_per_km2=spec,
        basin_list=[{k: b[k] for k in ("site","name","state","area_km2","aridity")} for b in basins],
        lobo=dict(wadishield=scores(oof), logistic=scores(oof_log),
                  climatology=scores(np.full(len(y), y.mean())),
                  rain_3d_score=dict(auc=round(auc(y,rain3),4), ap=round(avg_precision(y,rain3),4)),
                  scs_fixed_score=dict(auc=round(auc(y,qfix),4), ap=round(avg_precision(y,qfix),4)),
                  scs_modified_score=dict(auc=round(auc(y,qmod),4), ap=round(avg_precision(y,qmod),4)),
                  gauge_persistence=dict(auc=round(auc(y,persist),4), ap=round(avg_precision(y,persist),4)),
                  ablation_no_wmi=scores(oof_nowmi), ablation_no_basin_season=scores(oof_nobasin),
                  per_basin_auc=[round(float(v),3) for v in per_basin_auc],
                  median_per_basin_auc=round(float(np.nanmedian(per_basin_auc)),4)),
        acc_policy=acc_results, policy_frontier=frontier,
        temporal_holdout_2019plus=dict(n=int(te.sum()), danger_rate=round(float(y[te].mean()),4),
                                       wadishield=dict(auc=round(auc(y[te],p_temp),4),
                                                       ap=round(avg_precision(y[te],p_temp),4),
                                                       brier=round(brier(y[te],p_temp),5))))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(ev, open(args.out,"w"), indent=2)
    print(json.dumps({k: ev[k] for k in ("lobo","temporal_holdout_2019plus")}, indent=2))
    print(json.dumps(acc_results, indent=2))
    if args.export_model:
        fsi = subsample_idx(y, seed=7); full = StumpBoost(n_iter=300).fit(X[fsi], y[fsi]); a, b = fit_platt(full.raw(X), y)
        delta = calibrate_delta(oof, y, alpha=0.20, threshold=thr)
        art = dict(version="0.2.0", trained_basins=len(basins), init_log_odds=full.init_,
                   stumps=full.stumps_, platt=dict(a=a,b=b),
                   acc=dict(delta=delta, alpha=0.20, cost_ratio=20),
                   danger_definition="flash surge today: mean discharge exceeds basin 98th-percentile danger level (2005-2015) and at least doubles vs yesterday, given rain through today",
                   features=FEATURE_NAMES)
        path = os.path.join(os.path.dirname(__file__), "..", "src", "wadishield", "data", "model.json")
        json.dump(art, open(path,"w"), indent=1); print("model exported", path, "stumps", len(full.stumps_), "delta", delta)

if __name__ == "__main__":
    main()
