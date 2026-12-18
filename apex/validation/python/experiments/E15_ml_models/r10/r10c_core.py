"""R10 third pass (2026-12-04), part 1: independent recomputation of the headline numbers from the stored per-row
Test predictions (out/run_<ds>.pkl). Own code only: no apexstats, no e15analyze, no earlier r10 script.

  (1) (a) H=20/60: Test log loss per model, dLL% vs HEUR1 / HEUR2, medians, B.2 pass counts with an own non-circular
      moving-block day bootstrap (B = 1,000 and 20,000, fresh seeds), own Holm.
  (2) (a) H=20 calibration: slope / intercept by an own unpenalised Newton fit, CITL, ECE (10 equal-frequency bins).
  (3) (b) H=20 median dLL% vs ZERO; (c) TAKE-ALL gross / cost / net per Test trade.
  (4) B.1 Test rows / days.
Usage: python -I r10c_core.py > out/r10/r10c/core.txt
"""
import math
import pickle

import numpy as np

OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
MODELS_A = ["HEUR0", "HEUR2", "LR", "TREE", "GBM", "KNN", "HMM", "LR15"]
ML = ["LR", "TREE", "GBM", "KNN", "HMM", "LR15"]


def ll(y, p):
    p = np.clip(np.asarray(p, float), 0.005, 0.995)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def holm(p):
    p = np.asarray(p, float)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(np.argsort(p, kind="stable")):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1.0, run)
    return adj


def mbb(nd, blk, B, rng):
    nb = -(-nd // blk)
    st = rng.integers(0, nd - blk + 1, size=(B, nb))
    return (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(B, nb * blk)[:, :nd]


def newton_logit(x, y):
    """Unpenalised logistic y ~ a + b x; returns (a, b)."""
    X = np.column_stack([np.ones_like(x), x])
    beta = np.array([0.0, 1.0])
    for _ in range(100):
        mu = 1 / (1 + np.exp(-(X @ beta)))
        g = X.T @ (y - mu)
        Hm = X.T @ (X * (mu * (1 - mu))[:, None])
        st = np.linalg.solve(Hm, g)
        beta += st
        if np.max(np.abs(st)) < 1e-12:
            break
    return beta


def citl(lp, y):
    a = 0.0
    for _ in range(100):
        mu = 1 / (1 + np.exp(-(a + lp)))
        st = np.sum(y - mu) / np.sum(mu * (1 - mu))
        a += st
        if abs(st) < 1e-12:
            break
    return a


def ece(p, y, k=10):
    o = np.argsort(p, kind="mergesort")
    bins = np.array_split(o, k)
    return float(sum(len(b) / len(p) * abs(y[b].mean() - p[b].mean()) for b in bins))


RUNS = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb")) for d in DSS}
BPD = {d: RUNS[d]["meta"]["bars_per_day"] for d in DSS}

print("== (4) Test rows / session days")
for d in DSS:
    r = RUNS[d]["runs"]
    s = []
    for rk in ("a20", "b20", "c12"):
        e = r[rk]["folds"]["test"]
        s.append(f"{rk} {len(e['y'])}/{len(np.unique(e['sess']))}")
    print(f"   {d:8s} " + "  ".join(s) + f"   (a20 rows total {r['a20']['n_rows']}, c12 onsets {r['c12']['n_rows']})")
tot = {rk: sum(len(RUNS[d]["runs"][rk]["folds"]["test"]["y"]) for d in DSS) for rk in ("a20", "b20", "c12")}
tot_rows = {rk: sum(RUNS[d]["runs"][rk]["n_rows"] for d in DSS) for rk in ("a20", "b20", "c12")}
print(f"   totals: rows {tot_rows}; Test {tot}")

for rk, H in (("a20", 20), ("a60", 60)):
    print(f"\n== (1) {rk}: Test dLL% vs HEUR1 (and vs HEUR2), own bootstrap; pass = dLL>0 & Holm p<0.05")
    for B, seed in ((1000, 41), (20000, 42)):
        rng = np.random.default_rng(seed)
        res = {}
        for d in DSS:
            e = RUNS[d]["runs"][rk]["folds"]["test"]
            y = e["y"].astype(float)
            u, inv = np.unique(e["sess"], return_inverse=True)
            nd = len(u)
            cnt = np.bincount(inv, minlength=nd).astype(float)
            idx = mbb(nd, math.ceil(H / BPD[d]) + 1, B, rng)
            for bk in ("HEUR1", "HEUR2"):
                lb = ll(y, e["P"][bk])
                for m in MODELS_A + ["HEUR1"]:
                    if m == bk:
                        continue
                    dv = lb - ll(y, e["P"][m])
                    s = np.bincount(inv, weights=dv, minlength=nd)
                    bs = s[idx].sum(1) / cnt[idx].sum(1)
                    p = min(1.0, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)))
                    res[(d, bk, m)] = (s.sum() / cnt.sum(), 100 * s.sum() / cnt.sum() / lb.mean(), p)
        for bk in ("HEUR1", "HEUR2"):
            line = []
            for m in MODELS_A + ["HEUR1"]:
                if m == bk:
                    continue
                vals = [res[(d, bk, m)] for d in DSS]
                adj = holm([v[2] for v in vals])
                ps = [DSS[i] for i in range(12) if vals[i][0] > 0 and adj[i] < 0.05]
                med = float(np.median([v[1] for v in vals]))
                line.append(f"{m} {len(ps)}/12 ({len({INS[x] for x in ps})} ins) med {med:+.2f}%")
            print(f"   B={B:5d} vs {bk}: " + "; ".join(line))
        if B == 1000:
            print("   per-dataset dLL% vs HEUR1 [LR15, HEUR2, HEUR0]: " + ", ".join(
                f"{d} {res[(d,'HEUR1','LR15')][1]:+.2f}/{res[(d,'HEUR1','HEUR2')][1]:+.2f}/{res[(d,'HEUR1','HEUR0')][1]:+.2f}"
                for d in DSS))
            print("   datasets with LR15 > HEUR1 point estimate: "
                  f"{sum(res[(d,'HEUR1','LR15')][0] > 0 for d in DSS)}/12; HEUR2 > HEUR1: "
                  f"{sum(res[(d,'HEUR1','HEUR2')][0] > 0 for d in DSS)}/12; LR15 > HEUR2: "
                  f"{sum(res[(d,'HEUR2','LR15')][0] > 0 for d in DSS)}/12")

print("\n== (2) a20 Test calibration (own unpenalised Newton): slope / CITL / ECE; count slope in [0.8, 1.25]")
for m in ["HEUR0", "HEUR1", "HEUR2", "LR", "GBM", "LR15"]:
    sl, ci, ec = [], [], []
    for d in DSS:
        e = RUNS[d]["runs"]["a20"]["folds"]["test"]
        y = e["y"].astype(float)
        p = np.clip(e["P"][m], 0.005, 0.995)
        lp = np.log(p / (1 - p))
        a, b = newton_logit(lp, y)
        sl.append(b)
        ci.append(citl(lp, y))
        ec.append(ece(p, y))
    sl, ci, ec = map(np.array, (sl, ci, ec))
    print(f"   {m:6s} slope med {np.median(sl):.3f} range [{sl.min():.3f}, {sl.max():.3f}] in-range "
          f"{int(((sl >= 0.8) & (sl <= 1.25)).sum())}/12; CITL>0 {int((ci > 0).sum())}/12 med {np.median(ci):+.3f}; "
          f"ECE med {np.median(ec):.4f}")
    if m in ("LR15", "HEUR1"):
        print("          per ds slope: " + ", ".join(f"{d} {v:.4f}" for d, v in zip(DSS, sl)))
        print("          per ds CITL : " + ", ".join(f"{d} {v:+.4f}" for d, v in zip(DSS, ci)))

print("\n== (3a) b20 median dLL% vs ZERO over datasets")
for m in ["CLIM", "TREND", "MOM", "LR", "TREE", "GBM", "KNN", "HMM", "LR15"]:
    v = []
    for d in DSS:
        e = RUNS[d]["runs"]["b20"]["folds"]["test"]
        y = e["y"].astype(float)
        l0 = ll(y, np.full(len(y), 0.5)).mean()
        v.append(100 * (l0 - ll(y, e["P"][m]).mean()) / l0)
    print(f"   {m:5s} median {np.median(v):+.2f}%  worse than ZERO on {sum(x < 0 for x in v)}/12")

print("\n== (3b) c12 TAKE-ALL Test: n / gross / cost / net per trade (ATR)")
ng = nn = 0
for d in DSS:
    e = RUNS[d]["runs"]["c12"]["folds"]["test"]
    g, c, n = e["gross"].mean(), e["cost"].mean(), e["net"].mean()
    ng += g > 0
    nn += n < 0
    print(f"   {d:8s} n {len(e['net']):5d} gross {g:+.3f} cost {c:.4f} net {n:+.3f}")
print(f"   gross > 0 on {ng}/12; net < 0 on {nn}/12")
