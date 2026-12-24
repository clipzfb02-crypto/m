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
    c = np.bincount(ix)[g].sum(1); f = lambda v: np.percentile(np.bincount(ix, v)[g].sum(1) / c, [.5, 99.5]).round(3).tolist(); per = df.ny.values[t.bar].astype("datetime64[Y]").astype(int)
    q = dict(n=len(t), win=round(float((t.pts > 0).mean()), 3), avgR=round(float(R.mean()), 3), R99=f(R), pts=round(float(t.pts.mean()), 2), pts99=f(t.pts.values), med_risk=float(t.risk.median()), med_rr=round(float(t.rr.median()), 1),
             years={str(1970 + k): (int((per == k).sum()), round(float(R[per == k].mean()), 3)) for k in np.unique(per)})
    if p: print(q)
    return q
def test(df, rule, **k):
    """The rule, and the same trades taken in the opposite direction (a real edge beats its flip and zero)."""
    a = report(df, trades(df, rule, **k)); print("  flipped:", {x: v for x, v in report(df, trades(df, rule, flip=True, **k), False).items() if x in ("n", "win", "avgR", "pts")}); return a
def causal(df, rule, cuts=(30000, 61007, 147123)):
    """Look-ahead check: the answers up to a bar must not change when later bars are cut off."""
    A = [np.asarray(x, float) for x in rule(df)]
    for c in cuts:
        if c >= len(df): continue
        B = [np.asarray(x, float) for x in rule(df.iloc[:c].copy())]
        for a, b in zip(A, B): assert np.allclose(a[:c], b, equal_nan=True, rtol=0, atol=1e-6), "look-ahead or cut-dependent"
    return True

def hit(df, keep, p=True, H=60):
    """Accuracy of the DOL itself: for each NEW target with keep true, is the target touched before the point the same distance away on the other side, within H bars?
    Ties in one candle and targets under 4 points away are left out; edge = share target first minus share mirror first (0 = coin flip)."""
    k = np.asarray(keep).astype(bool) & df.dol_new.values.astype(bool); h, l, c = df.high.values, df.low.values, df.close.values; out = []
    for s in np.flatnonzero(k):
        d = df.dolside.values[s]; T = df.dol.values[s]; w = (T - c[s]) * d
        if not w >= 4 or s + 1 + H > len(c): continue
        M = c[s] - d * w; a = (h[s+1:s+1+H] >= T) if d > 0 else (l[s+1:s+1+H] <= T); b = (l[s+1:s+1+H] <= M) if d > 0 else (h[s+1:s+1+H] >= M)
        i = a.argmax() if a.any() else H; j = b.argmax() if b.any() else H
        if i == j and i < H: continue
        out.append((s, (i < j) * 1. - (j < i), i < j, i == H and j == H))
    t = pd.DataFrame(out, columns=["bar", "e", "first", "none"]); wk = df.time.values[t.bar] // 604800000; u, ix = np.unique(wk, return_inverse=True); g = np.random.default_rng(1).integers(0, len(u), (4000, len(u))); b = np.bincount(ix, t.e)[g].sum(1) / np.bincount(ix)[g].sum(1); y = df.ny.values[t.bar].astype("datetime64[Y]").astype(int) + 1970
    q = dict(n=len(t), target_first=round(t["first"].mean(), 3), neither=round(t.none.mean(), 3), edge=round(t.e.mean(), 3), edge99=np.percentile(b, [.5, 99.5]).round(3).tolist(), years=t.e.groupby(y).mean().round(3).to_dict(), p=float((b <= 0).mean()))
    if p: print(q)
    return q
