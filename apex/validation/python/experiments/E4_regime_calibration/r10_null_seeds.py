"""R10 red-team: spread of the R1 shuffle null. r1_vol_regime.py draws ONE shuffle per symbol, and the report compares
real OOS R^2(Y) with that single draw. Here: 10 shuffle seeds, Hys-A ATR14-pct and RV20-pct states, H = 20 and 60,
OOS R^2 of the 3-state mean model (means fitted IS), point estimates only (no bootstrap). Same code path as R1."""
import json, sys
import numpy as np
import e4lib as E

SEEDS = 10
fams = sys.argv[1:] or list(E.FAMS)
res = {}
for fam in fams:
    dsets = E.datasets(fam)
    for seed in range(SEEDS):
        rng = np.random.default_rng(1000 + seed)
        store = []
        for name, a, mins in dsets:
            b = E.shuffle(a, rng)
            A14 = E.atr(b["H"], b["L"], b["C"], 14); A100 = E.atr(b["H"], b["L"], b["C"], 100)
            st = {"p_atr": E.classify(E.pct_rank(A14), **E.HYS["hysA"]), "p_rv": E.classify(E.pct_rank(E.rv(b["C"], 20)), **E.HYS["hysA"])}
            store.append((b, A14, A100, st))
        for H in (20, 60):
            for d in ("p_atr", "p_rv"):
                num = {"Y": 0.0, "Ya": 0.0}; den = {"Y": 0.0, "Ya": 0.0}
                for b, A14, A100, st in store:
                    s = st[d]
                    mx, mn = E.fwd_max_min(b["H"], b["L"], H)
                    for key, YY in (("Y", np.log((mx - mn) / A14)), ("Ya", np.log((mx - mn) / A100))):
                        isx, oos, cut = E.split_idx(len(b["C"]), H)
                        valid = np.isfinite(YY) & (s >= 0)
                        iv = isx[valid[isx]]; ov = oos[valid[oos]]
                        mu0 = YY[iv].mean(); mus = np.array([YY[iv][s[iv] == k].mean() if np.any(s[iv] == k) else mu0 for k in range(3)])
                        num[key] += ((YY[ov] - mus[s[ov]]) ** 2).sum(); den[key] += ((YY[ov] - mu0) ** 2).sum()
                for key in ("Y", "Ya"):
                    res.setdefault(f"{fam}|{H}|{d}|{key}", []).append(1 - num[key] / den[key])
        print(fam, "seed", seed, "done", flush=True)
real = {}
for f in fams:
    for r in json.load(open(E.OUT + f"/r1_{f}.json")):
        if not r["null"] and r["cls"] == "hysA" and r["defn"] in ("p_atr", "p_rv"):
            for key in ("Y", "Ya"):
                real[f"{f}|{r['H']}|{r['defn']}|{key}"] = (r[f"R2_{key}"], r[f"R2_{key}_lo"], r[f"R2_{key}_hi"])
out = {}
for k, v in res.items():
    v = np.array(v); rr = real[k]
    out[k] = dict(null_mean=float(v.mean()), null_min=float(v.min()), null_max=float(v.max()), real=rr)
    print(f"{k:22s} real {rr[0]:+.3f} [{rr[1]:+.3f},{rr[2]:+.3f}] | shuffle null over {SEEDS} seeds: mean {v.mean():+.3f} range [{v.min():+.3f},{v.max():+.3f}]"
          f" | real above null max: {rr[0] > v.max()}")
json.dump(out, open(E.OUT + "/r10_null_seeds.json", "w"), indent=1)
