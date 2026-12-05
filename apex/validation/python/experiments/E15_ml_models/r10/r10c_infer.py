"""R10 third pass (2026-12-04), part 2: is the earlier R10 "size-corrected 4-6/12" verdict on (a) H=20 itself sound?

For LR15 vs HEUR1, HEUR2 vs HEUR1 and LR15 vs HEUR2 (Test, per dataset, from the stored per-row predictions):
  D  daily loss-difference sums s_d, row counts c_d, ratio estimate est = sum s / sum c, linearised u_d = s_d - est c_d;
     lag-1..3 autocorrelation of u_d (is a 2-day block long enough?).
  T1 HAC t-test on u_d (Newey-West Bartlett, lags L = floor(4 (n/100)^(2/9)) and L = 5), p from t(n-1).
  T2 sign-flip randomisation test, exchangeable unit = 1 session day (20,000 random sign vectors).
  T3 sign-flip randomisation test, unit = non-overlapping 2-day block (the earlier R10 null; exact enumeration when
     the number of blocks <= 16). Smallest attainable two-sided p = 2 / 2^(number of units).
  S  size of the frozen A8 test (percentile non-circular moving-block day bootstrap, block = ceil(20/bpd)+1, B=1000,
     p = 2 min(P(b<=0), P(b>=0))) under three nulls, 300 replicates each:
       N1 day-level sign flips of s_d; N2 2-day-block sign flips (earlier R10); N3 centred circular block resampling of
       u_d with 5-day blocks (keeps dependence up to ~5 days, which a 2-day MBB would miss).
Holm across the 12 datasets for every test; pass = est > 0 and Holm p < 0.05.
Usage: python -I r10c_infer.py > out/r10/r10c/infer.txt
"""
import itertools
import math
import pickle

import numpy as np
from scipy.stats import t as tdist

OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
H = 20
rng = np.random.default_rng(20261204)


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


def mbb(nd, blk, B):
    nb = -(-nd // blk)
    st = rng.integers(0, nd - blk + 1, size=(B, nb))
    return (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(B, nb * blk)[:, :nd]


def a8_p(s, c, blk, B=1000):
    idx = mbb(len(s), blk, B)
    bs = s[idx].sum(1) / c[idx].sum(1)
    return min(1.0, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)))


def hac_p(u, csum, L):
    n = len(u)
    g0 = np.dot(u, u)
    lrv = g0 + 2 * sum((1 - l / (L + 1)) * np.dot(u[l:], u[:-l]) for l in range(1, L + 1))
    se = math.sqrt(max(lrv, 1e-300)) / csum
    return se


def flip_p(s, unit, nmc=20000):
    nd = len(s)
    bid = np.arange(nd) // unit
    S = np.bincount(bid, weights=s)
    k = len(S)
    obs = abs(S.sum())
    if k <= 16:
        sg = np.array(list(itertools.product((-1.0, 1.0), repeat=k)))
        st = np.abs(sg @ S)
        return float(np.mean(st >= obs - 1e-12)), 2.0 / 2 ** k
    sg = rng.choice((-1.0, 1.0), size=(nmc, k))
    st = np.abs(sg @ S)
    return float((1 + np.sum(st >= obs - 1e-12)) / (nmc + 1)), 2.0 / 2 ** k


RUNS = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb")) for d in DSS}
BPD = {d: RUNS[d]["meta"]["bars_per_day"] for d in DSS}
COMP = [("LR15", "HEUR1"), ("HEUR2", "HEUR1"), ("LR15", "HEUR2")]
summary = {}
for m, bk in COMP:
    print(f"\n==== {m} vs {bk} (a, H = 20, Test)")
    rows = []
    for d in DSS:
        e = RUNS[d]["runs"]["a20"]["folds"]["test"]
        y = e["y"].astype(float)
        dv = ll(y, e["P"][bk]) - ll(y, e["P"][m])
        u_, inv = np.unique(e["sess"], return_inverse=True)
        nd = len(u_)
        s = np.bincount(inv, weights=dv, minlength=nd)
        c = np.bincount(inv, minlength=nd).astype(float)
        est = s.sum() / c.sum()
        u = s - est * c
        ac = [float(np.corrcoef(u[l:], u[:-l])[0, 1]) for l in (1, 2, 3)]
        blk = math.ceil(H / BPD[d]) + 1
        Lnw = int(math.floor(4 * (nd / 100) ** (2 / 9)))
        p_h = {}
        for L in (Lnw, 5):
            se = hac_p(u, c.sum(), L)
            p_h[L] = float(2 * tdist.sf(abs(est / se), nd - 1))
        p_f1, fl1 = flip_p(s, 1)
        p_f2, fl2 = flip_p(s, 2)
        p_a8 = a8_p(s, c, blk, 20000)
        sizes = {}
        for nk in ("N1", "N2", "N3"):
            rej = 0
            for _ in range(300):
                if nk == "N1":
                    sn, cn = s * rng.choice((-1.0, 1.0), size=nd), c
                elif nk == "N2":
                    sg = rng.choice((-1.0, 1.0), size=nd // 2 + 1)[np.arange(nd) // 2]
                    sn, cn = s * sg, c
                else:
                    nb = -(-nd // 5)
                    st = rng.integers(0, nd, size=nb)
                    j = ((st[:, None] + np.arange(5)[None, :]) % nd).reshape(-1)[:nd]
                    # circular blocks of the in-sample-centred u (sum u = 0): E[sum u*] = 0 exactly, dependence up
                    # to ~5 days kept. (A first draft re-centred each replicate, which forced est* = 0: size 0.)
                    sn, cn = u[j], c[j]
                rej += a8_p(sn, cn, blk) < 0.05
            sizes[nk] = rej / 300
        rows.append(dict(d=d, nd=nd, est=est, pct=100 * est / ll(y, e["P"][bk]).mean(), ac=ac, Lnw=Lnw,
                         p_hac=p_h[Lnw], p_hac5=p_h[5], p_f1=p_f1, fl1=fl1, p_f2=p_f2, fl2=fl2, p_a8=p_a8, **sizes))
        r = rows[-1]
        print(f"   {d:8s} days {nd:4d} dLL {r['pct']:+6.2f}%  acf(u) l1..3 {ac[0]:+.2f} {ac[1]:+.2f} {ac[2]:+.2f} | "
              f"p: A8(B=20k) {p_a8:.4f}  HAC(L={Lnw}) {r['p_hac']:.4f}  HAC(L=5) {r['p_hac5']:.4f}  "
              f"flip-day {p_f1:.4f} (floor {fl1:.1e})  flip-2day {p_f2:.4f} (floor {fl2:.1e}) | "
              f"A8 size N1 {sizes['N1']:.3f} N2 {sizes['N2']:.3f} N3 {sizes['N3']:.3f}")
    print("   -- pass counts (est > 0 and Holm p < 0.05 across 12 datasets):")
    for key, lab in (("p_a8", "A8 percentile MBB, B=20,000"), ("p_hac", "HAC t, NW lags"), ("p_hac5", "HAC t, L=5"),
                     ("p_f1", "sign flip, 1-day units"), ("p_f2", "sign flip, 2-day units")):
        adj = holm([r[key] for r in rows])
        ps = [rows[i]["d"] for i in range(12) if rows[i]["est"] > 0 and adj[i] < 0.05]
        summary[(m, bk, key)] = ps
        print(f"      {lab:30s}: {len(ps):2d}/12 ({len({INS[x] for x in ps})} instr) {ps}")
    for nk in ("N1", "N2", "N3"):
        v = np.array([r[nk] for r in rows])
        print(f"      A8 size under {nk}: long sets (NQL_1h, BTC_1h, NQL_15m, NQL_5m) "
              f"{v[[0, 5, 6, 7]].min():.3f}-{v[[0, 5, 6, 7]].max():.3f}; CME 1h {v[1:5].min():.3f}-{v[1:5].max():.3f}; "
              f"CME 5m {v[8:].min():.3f}-{v[8:].max():.3f}")
