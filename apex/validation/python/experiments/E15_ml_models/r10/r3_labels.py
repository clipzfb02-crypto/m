"""R10 R3: independent brute-force check of target (a) rows (level identity, untaken-ness, nearest-ness, label,
HEUR0) and of target (c) trades (entry/exit/cost), written from the pre-registration text only (A3, A4), not from
e15feat. Uses e15data.load for the bars (the data layer is checked separately)."""
import pickle, sys, math
import numpy as np, pandas as pd
from scipy.stats import norm
E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, E15)
import e15data
OUT = E15 + "/out"
rng = np.random.default_rng(7)

def wilder_atr(h, l, c, n=14):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h-l, np.abs(h-pc), np.abs(l-pc)]), 0); tr[0] = h[0]-l[0]
    out = np.full(len(c), np.nan); s = tr[:n].mean(); out[n-1] = s
    for i in range(n, len(c)):
        s = s + (tr[i]-s)/n; out[i] = s
    return out

def check(ds, nsamp=1500, H=20):
    d, meta = e15data.load(ds)
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close"))
    tick = meta["tick"]; n = len(d)
    A = wilder_atr(h, l, c)
    chg = np.r_[np.nan, np.diff(c)]
    sess = d.sess.values
    # session boundaries
    first_of_day = np.r_[True, sess[1:] != sess[:-1]]
    day_start = np.maximum.accumulate(np.where(first_of_day, np.arange(n), 0))
    # previous session high/low
    dayid = np.cumsum(first_of_day) - 1
    dh = pd.Series(h).groupby(dayid).max().values; dl = pd.Series(l).groupby(dayid).min().values
    r15 = pickle.load(open(f"{OUT}/rows15_{ds}.pkl", "rb"))[f"a{H}"]
    sel = rng.choice(len(r15), min(nsamp, len(r15)), replace=False)
    bad = dict(level=0, untaken=0, nearest=0, label=0, heur0=0, window=0)
    for i in sel:
        r = r15.iloc[i]; t = int(r.t); side = r.side; dist = math.exp(r.log_d) * A[t]
        lv = c[t] + side * dist
        # label
        win = slice(t+1, t+H+1)
        y = int(h[win].max() >= lv + tick - 1e-9) if side > 0 else int(l[win].min() <= lv - tick + 1e-9)
        if y != int(r.y): bad["label"] += 1
        # window validity
        if not ((d.seg.values[t+1:t+H+1] == d.seg.values[t]).all() and not d.bad.values[t:t+H+1].any()):
            bad["window"] += 1
        # HEUR0
        s50 = np.std(chg[t-49:t+1])
        p0 = np.clip(2*norm.sf(dist/(s50*math.sqrt(H))), .005, .995)
        if abs(p0 - r.p_heur0) > 1e-6: bad["heur0"] += 1
        if r.is_pd == 1:
            k = dayid[t]
            ref = dh[k-1] if side > 0 else dl[k-1]
            if abs(ref - lv) > 1e-6*max(1, abs(lv)): bad["level"] += 1; continue
            seg = slice(day_start[t], t+1)
            taken = (h[seg] >= lv + tick - 1e-9).any() if side > 0 else (l[seg] <= lv - tick + 1e-9).any()
            if taken: bad["untaken"] += 1
        else:
            # swing: find confirmed pivots i (L=R=5) with i+5 <= t, usable within life 500, untaken over i+6..t
            cands = []
            for i0 in range(max(5, t-5-500), t-4):
                if side > 0:
                    if h[i0] > h[i0-5:i0].max() and h[i0] >= h[i0+1:i0+6].max():
                        av = i0 + 5
                        if t - av > 500: continue
                        if av < t and (h[av+1:t+1] >= h[i0] + tick - 1e-9).any(): continue
                        if h[i0] > c[t]: cands.append(h[i0])
                else:
                    if l[i0] < l[i0-5:i0].min() and l[i0] <= l[i0+1:i0+6].min():
                        av = i0 + 5
                        if t - av > 500: continue
                        if av < t and (l[av+1:t+1] <= l[i0] - tick + 1e-9).any(): continue
                        if l[i0] < c[t]: cands.append(l[i0])
            if not cands: bad["level"] += 1; continue
            near = min(cands) if side > 0 else max(cands)
            if abs(near - lv) > 1e-6*max(1, abs(lv)): bad["nearest"] += 1
    print(ds, f"a{H}", "sampled", len(sel), "mismatches", bad, flush=True)
    # (c) trades
    rc = pickle.load(open(f"{OUT}/rows15_{ds}.pkl", "rb"))["c12"]
    sel = rng.choice(len(rc), min(500, len(rc)), replace=False)
    nb = 0
    for i in sel:
        r = rc.iloc[i]; t = int(r.t)
        g = (o[t+13] - o[t+1]) / A[t]
        side = 1.0 if r.gross * g > 0 or (g == 0) else -1.0
        cost = (2*meta["cost_side"]*o[t+1]/A[t]) if meta["pct"] else (2*meta["cost_side"]/A[t])
        if abs(abs(r.gross) - abs(g)) > 1e-9 or abs((r.gross - r.net) - cost) > 1e-9 or int(r.y) != int(r.net > 0):
            nb += 1
    print(ds, "c12 sampled", len(sel), "mismatches", nb, "cost/side", meta["cost_side"], "pct", meta["pct"], flush=True)

for ds in sys.argv[1:]:
    check(ds)
