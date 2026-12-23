"""Frozen scorer. Do not edit. rule(df) -> (side, stop, tgt): float arrays, one value per bar, known at that bar's close.
Entry = next bar's open. One trade at a time. Reward/risk must be at least 3 at the entry, else the trade is skipped.
Stop and target in one candle = loss. Gaps through the stop fill at the open. Cost per round trip is taken off. flat: minute of the NY day to close at (None = hold)."""
import numpy as np, pandas as pd, os
HERE = os.path.dirname(os.path.abspath(__file__)); MAXB = 1200
def load(path=None): return pd.read_pickle(path or HERE + "/train.pkl")
def trades(df, rule, flat=None, cost=1.0, minrisk=4.0, rr=3.0, flip=False):
    side, stop, tgt = [np.asarray(x, float) for x in rule(df)]; o, h, l, c = [df[k].values for k in ("open", "high", "low", "close")]
    n = len(o); mn = df["min"].values; assert len(side) == n; out = []; free = 0
    for s in np.flatnonzero(np.nan_to_num(side) != 0):
        if s < free or s + 1 >= n: continue
        d = 1 if side[s] > 0 else -1; e = o[s + 1]; r = (e - stop[s]) * d; w = (tgt[s] - e) * d
        if not (r >= minrisk and w >= rr * r - 1e-9): continue
        if flip: d = -d
        S, T = e - d * r, e + d * w; b = min(s + 1 + MAXB, n); H, L, O = h[s + 1:b], l[s + 1:b], o[s + 1:b]
        hs = (L <= S) if d > 0 else (H >= S); ht = (H >= T) if d > 0 else (L <= T); fl = np.zeros(b - s - 1, bool)
        if flat is not None: m = mn[s + 1:b]; fl[1:] = (m[1:] >= flat) & (m[:-1] < flat)
        a = hs | ht | fl; j = int(a.argmax()) if a.any() else b - s - 2
        if fl[j]: x = O[j]
        elif hs[j]: x = (min(O[j], S) if d > 0 else max(O[j], S)) if j else S
        elif ht[j]: x = T
        else: x = c[b - 1]
        out.append((s, d, r, w / r, (x - e) * d - cost, j + 1)); free = s + 1 + j
    return pd.DataFrame(out, columns=["bar", "side", "risk", "rr", "pts", "bars"])
def report(df, t, p=True):
    if len(t) < 5: print("  only", len(t), "trades") if p else None; return dict(n=len(t))
    R = (t.pts / t.risk).values; wk = df.time.values[t.bar] // 604800000; u, ix = np.unique(wk, return_inverse=True); g = np.random.default_rng(1).integers(0, len(u), (4000, len(u)))
    c = np.bincount(ix)[g].sum(1); f = lambda v: np.percentile(np.bincount(ix, v)[g].sum(1) / c, [2.5, 97.5]).round(3).tolist(); per = df.ny.values[t.bar].astype("datetime64[M]").astype(int) // 6
    q = dict(n=len(t), win=round(float((t.pts > 0).mean()), 3), avgR=round(float(R.mean()), 3), R95=f(R), pts=round(float(t.pts.mean()), 2), pts95=f(t.pts.values), med_risk=float(t.risk.median()), med_rr=round(float(t.rr.median()), 1),
             halfyears={str(1970 + k // 2) + "H" + str(k % 2 + 1): (int((per == k).sum()), round(float(R[per == k].mean()), 3)) for k in np.unique(per)})
    if p: print(q)
    return q
def test(df, rule, **k):
    """The rule, and the same trades taken in the opposite direction (a real edge beats its flip and zero)."""
    a = report(df, trades(df, rule, **k)); print("  flipped:", {x: v for x, v in report(df, trades(df, rule, flip=True, **k), False).items() if x in ("n", "win", "avgR", "pts")}); return a
def causal(df, rule, cuts=(30000, 47123, 61007)):
    """Look-ahead check: the answers up to a bar must not change when later bars are cut off."""
    A = [np.asarray(x, float) for x in rule(df)]
    for c in cuts:
        if c >= len(df): continue
        B = [np.asarray(x, float) for x in rule(df.iloc[:c].copy())]
        for a, b in zip(A, B): assert np.allclose(a[:c], b, equal_nan=True, rtol=0, atol=1e-6), "look-ahead or cut-dependent"
    return True
