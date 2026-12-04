# R10 red-team check (2026-12-04): knife-edge decisions and bootstrap Monte-Carlo noise.
# Several A.4 / A.8 decisions in the E6 report sit within a few hundredths of their threshold:
#   - expiry (a), 1h age 5-9 trading days: IS CI upper +0.04 pp (pooled S) / -0.00 pp (pre-registered side-specific S);
#   - universality of d50(H=5) and d80(H=20): max(lower) exceeds min(upper) by 0.013 / 0.005 ATR;
#   - stability of p at 1h: OOS 0.331 vs IS CI upper 0.328.
# A percentile bound from 1,000 block-bootstrap replicates has its own Monte-Carlo error, so such a decision can depend
# on the bootstrap seed alone. This script re-runs exactly the pipeline estimators (analyze.Boot / ratio, e6lib.pava_dec /
# crossing / hist_quantile) with seeds 0..NSEED-1 and reports how often each decision comes out each way.
# Usage: python r10_knife.py [nseed]   -> out/r10/knife.txt
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, ratio, AGE_DAYS, HS, FINE

NSEED = int(sys.argv[1]) if len(sys.argv) > 1 else 40
lines = []


def P_(*a):
    s = " ".join(str(x) for x in a)
    lines.append(s); print(s, flush=True)


def surv(sorted_u, d):
    return 1.0 - np.searchsorted(sorted_u, d, side="right") / len(sorted_u)


def frames(tf):
    objs = {nm: pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb")) for nm in L.DATASETS[tf]}
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    rows = []
    for nm, o in objs.items():
        b = o["bars"]; h, l, c, atr, seg = b["high"], b["low"], b["close"], b["atr"], b["seg"]
        sm = o["sm"]
        for H in HS:
            fmx, fmn = L.fwd_ext(h, l, seg, H)
            up = (fmx - c) / atr; dn = (c - fmn) / atr
            for sp in (0, 1):
                m = (b["bar_split"] == sp) & np.isfinite(up) & np.isfinite(dn)
                u_up = np.sort(up[m]); u_dn = np.sort(dn[m]); u_pool = np.sort(np.r_[up[m], dn[m]])
                s = sm[(sm.split.values == sp) & (sm[f"r{H}"].values >= 0)]
                d = s.d.values.astype(float); side = s.side.values
                rows.append(pd.DataFrame({"ds": nm, "H": H, "sp": sp, "d": d, "side": side,
                                          "r": s[f"r{H}"].values.astype(float), "S_pool": surv(u_pool, d),
                                          "S_side": np.where(side == 1, surv(u_up, d), surv(u_dn, d)),
                                          "age_days": s.age_days.values, "date": s.date.values}))
    return objs, alld, pd.concat(rows, ignore_index=True)


def expiry_rule(B, X):
    """A.4-6 (a) on H = 20, 0.25-4 ATR, for both baselines; returns {base: (decision, {bucket: (IS ci_hi, OOS ci_hi)})}."""
    E = X[(X.H == 20) & (X.d >= 0.25) & (X.d <= 4.0)]
    out = {}
    for base in ("S_pool", "S_side"):
        res = {0: [], 1: []}
        for sp in (0, 1):
            x = E[E.sp == sp]
            for lo, hi, lab in AGE_DAYS:
                mm = (x.age_days.values >= lo) & (x.age_days.values <= hi)
                if mm.sum() < 30:
                    res[sp].append(None); continue
                e, eb = ratio(B, x.date.values[mm], x.r.values[mm] - x[base].values[mm], np.ones(mm.sum()))
                res[sp].append((e, L.pci(eb)))
        hit = None
        for i, (lo, hi, lab) in enumerate(AGE_DAYS):
            a, bb = res[0][i], res[1][i]
            if a and bb and a[0] <= -0.02 and a[1][1] < 0 and bb[0] <= -0.02 and bb[1][1] < 0:
                hit = lab; break
        out[base] = (hit, {lab: (res[0][i][1][1] if res[0][i] else np.nan, res[1][i][1][1] if res[1][i] else np.nan)
                           for i, (_, _, lab) in enumerate(AGE_DAYS)})
    return out


def d_ci(B, X, sp, H, lev):
    """Level-curve crossing d (lev = 0.5 or 0.8) and its bootstrap CI, exactly as analyze.approach."""
    a = X[(X.H == H) & (X.sp == sp)]
    nb = 60; xc = (np.arange(nb) + 0.5) * 0.1
    k = np.clip((a.d.values / 0.1).astype(int), 0, nb - 1)
    hn, hnb = B.hist(a.date.values, k, nb); hr, hrb = B.hist(a.date.values, k, nb, w=a.r.values)

    def cr(h1, h0):
        y = np.where(h0 > 0, h1 / np.maximum(h0, 1e-12), 0)
        return L.crossing(xc, L.pava_dec(y, h0), lev)
    pt = cr(hr, hn)
    bs = np.array([cr(hrb[r], hnb[r]) for r in range(hnb.shape[0])])
    return pt, L.pci(bs)


def p_ci(B, E, N):
    m = (E.split == 0) & (~E.gap) & (E.navail >= N) & (E.first_in >= 0) & (E.first_in < N)
    x = np.clip(E.mp_rec[m].values, 0, 4.99999)
    k = np.searchsorted(FINE, x, side="right") - 1
    h, hb = B.hist(E.date[m].values, k, len(FINE) - 1)
    return float(L.hist_quantile(h, FINE, 0.5)[0]), L.pci(L.hist_quantile(hb, FINE, 0.5))


summary = {}
DC = {}
for tf in L.TFS:
    objs, alld, X = frames(tf)
    blk = 1 if tf == "5m" else 2
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl")
    R = json.load(open(L.OUT + f"res_{tf}.json"))
    N = R["params"]["N"]
    p_oos = float(R["cal"]["OOS"]["p"]["p"])
    dec = {"S_pool": [], "S_side": []}; edges = {"S_pool": [], "S_side": []}
    dci = {(H, lev): [] for H in HS for lev in (0.5, 0.8)}
    pc = []
    for seed in range(NSEED):
        B = Boot(alld, blk, seed=seed)
        ex = expiry_rule(B, X)
        for base in dec:
            dec[base].append(ex[base][0]); edges[base].append(ex[base][1])
        for H in HS:
            for lev in (0.5, 0.8):
                dci[(H, lev)].append(d_ci(B, X, 0, H, lev))
        pc.append(p_ci(B, E, N))
    P_(f"\n===== {tf}: {NSEED} bootstrap seeds (block {blk} day(s), 1,000 reps each; seed 0 = pipeline)")
    for base in dec:
        vals = pd.Series([str(v) for v in dec[base]]).value_counts().to_dict()
        P_(f"  expiry (a) A.4-6 decision with {base}: {vals} (seed 0: {dec[base][0]})")
        for lab in [a[2] for a in AGE_DAYS]:
            ish = np.array([e[lab][0] for e in edges[base]]); osh = np.array([e[lab][1] for e in edges[base]])
            if np.all(np.isnan(ish)):
                continue
            P_(f"     age {lab:>4}: IS CI upper {100 * np.nanmin(ish):+.2f} .. {100 * np.nanmax(ish):+.2f} pp "
               f"(< 0 in {int(np.sum(ish < 0))}/{NSEED}); OOS CI upper {100 * np.nanmin(osh):+.2f} .. {100 * np.nanmax(osh):+.2f} "
               f"(< 0 in {int(np.sum(osh < 0))}/{NSEED})")
    DC[tf] = dci
    pv = np.array([x[1][1] for x in pc])
    P_(f"  p stability (OOS point inside the IS CI): IS point {pc[0][0]:.4f}, OOS point {p_oos:.4f}; IS CI "
       f"[{min(x[1][0] for x in pc):.4f}..{max(x[1][0] for x in pc):.4f}, {pv.min():.4f}..{pv.max():.4f}]; "
       f"stable in {int(sum(x[1][0] <= p_oos <= x[1][1] for x in pc))}/{NSEED} seeds")
    summary[tf] = {"p_ci_hi": [float(pv.min()), float(pv.max())]}

P_("\n===== universality (A.8 / C4: the three per-TF IS CIs share a common value), per estimand, over seeds")
for H in HS:
    for lev in (0.5, 0.8):
        flags = []
        gaps = []
        for s in range(NSEED):
            lo = max(DC[tf][(H, lev)][s][1][0] for tf in L.TFS)
            hi = min(DC[tf][(H, lev)][s][1][1] for tf in L.TFS)
            flags.append(lo <= hi); gaps.append(hi - lo)
        P_(f"  d{int(lev * 100)}(H={H:2d}): universal in {int(np.sum(flags))}/{NSEED} seeds (seed 0: {'Y' if flags[0] else 'N'}); "
           f"min(upper) - max(lower) {np.min(gaps):+.3f} .. {np.max(gaps):+.3f} ATR")
open(L.OUT + "r10/knife.txt", "w").write("\n".join(lines) + "\n")
