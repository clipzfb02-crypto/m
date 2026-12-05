# R10: brute-force leakage / correctness audit of the H3-H6 candidate table (out/cands_{tf}.pkl).
# For a random sample of rows, every feature and the outcome is recomputed from RAW bars with code written here
# (r10lib loader, explicit loops), using only bars <= t for features and bars t+1..t+60 for the outcome.
# A level counts as legitimate only if it exists, by independent construction, with avail <= t and is still
# untraded at t. Mismatches are counted and printed.
import pickle
import numpy as np, pandas as pd
import r10lib as R
from r10levels import levels as indep_levels

E3OUT = "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses/out/"
KN = {0: "SW", 1: "SES", 2: "PD", 3: "PW", 4: "FVG"}
rng = np.random.default_rng(5)
lines = []


def htf_daily_bias(df):
    """Independent HTF structure bias on trading-day bars, L = R = 2; value for each chart bar = bias of the
    previous COMPLETED trading day."""
    g = df.groupby("day")
    H, Lo, C = g.high.max().values, g.low.min().values, g.close.last().values
    m = len(H); b = np.zeros(m); sh = sl = np.nan; cur = 0
    for i in range(m):
        p = i - 2
        if p >= 2:
            if H[p] > max(H[p - 2], H[p - 1]) and H[p] >= max(H[p + 1], H[p + 2]):
                sh = H[p]
            if Lo[p] < min(Lo[p - 2], Lo[p - 1]) and Lo[p] <= min(Lo[p + 1], Lo[p + 2]):
                sl = Lo[p]
        if np.isfinite(sh) and C[i] > sh:
            cur = 1
        elif np.isfinite(sl) and C[i] < sl:
            cur = -1
        b[i] = cur
    d = df.day.values
    return np.where(d >= 1, b[np.maximum(d - 1, 0)], 0.0)


for tf, ds in (("1h", "NQ"), ("1h", "YM"), ("1h", "BTC"), ("5m", "NQL"), ("5m", "ES")):
    C = pd.read_pickle(E3OUT + f"cands_{tf}.pkl")
    C = C[C.ds == ds].reset_index(drop=True)
    lv = pickle.load(open(E3OUT + f"cache_{ds}_{tf}.pkl", "rb"))["lv"]
    df = R.load(ds, tf)
    h, l, c, atr, n = df.high.values, df.low.values, df.close.values, df.atr.values, len(df)
    L = indep_levels(df)
    bias = htf_daily_bias(df) if tf == "1h" else None
    samp = rng.choice(len(C), size=400, replace=False)
    bad = {k: 0 for k in ("d", "hit60", "level_not_active", "ntouch", "n_opp", "stack", "htf", "prior_sweeps", "fresh")}
    for i in samp:
        r = C.iloc[i]
        t, s, P, kind = int(r.t), int(r.side), float(lv.price.values[int(r.lvl)]), int(r.kind)
        d = s * (P - c[t]) / atr[t]
        bad["d"] += abs(d - r.d) > 1e-3 * max(1, abs(d))
        win_h, win_l = h[t + 1:t + 61], l[t + 1:t + 61]
        if kind == 4:
            hit = (win_h >= P).any() if s > 0 else (win_l <= P).any()
        else:
            hit = (win_h > P).any() if s > 0 else (win_l < P).any()
        bad["hit60"] += int(hit) != int(r.hit60)
        # legitimacy: level exists by independent construction, known by t, untraded through t
        if kind == 4:
            f = int(lv.avail.values[int(r.lvl)])
            ok = (f <= t) and (t < f + 500)
            if s > 0:
                ok &= h[f] < l[f - 2] and h[f] == P and not (h[f + 1:t + 1] >= P).any()
            else:
                ok &= l[f] > h[f - 2] and l[f] == P and not (l[f + 1:t + 1] <= P).any()
        else:
            cand = L[(L.kind == KN[kind]) & (L.side == s) & (np.isclose(L.price, P)) & (L.avail <= t) & (L.stop > t)]
            ok = len(cand) > 0
            a = int(lv.avail.values[int(r.lvl)])
            # touches: episode starts on bars a+1..t within 0.10 ATR, separated by > 3 bars
            near = [j for j in range(a + 1, t + 1) if ((h[j] >= P - 0.10 * atr[j]) if s > 0 else (l[j] <= P + 0.10 * atr[j]))]
            ep = [j for k_, j in enumerate(near) if k_ == 0 or j - near[k_ - 1] > 3]
            bad["ntouch"] += len(ep) != r.ntouch
            fr = (t - ep[-1]) if ep else (t - a)
            bad["fresh"] += abs(fr - r.fresh) > 0
        bad["level_not_active"] += not ok
        # opposing untouched FVGs strictly between price and target (same side as target)
        cnt = 0
        for f in range(max(2, t - 499), t + 1):
            if s > 0 and h[f] < l[f - 2] and (l[f - 2] - h[f]) >= 0.10 * atr[f] and c[t] < h[f] < P and not (h[f + 1:t + 1] >= h[f]).any():
                cnt += 1
            if s < 0 and l[f] > h[f - 2] and (l[f] - h[f - 2]) >= 0.10 * atr[f] and P < l[f] < c[t] and not (l[f + 1:t + 1] <= l[f]).any():
                cnt += 1
        bad["n_opp"] += cnt != r.n_opp
        lo_, hi_ = (c[t], P) if s > 0 else (P, c[t])
        act = L[(L.side == s) & (L.avail <= t) & (L.stop > t) & (L.price > lo_) & (L.price < hi_)]
        bad["stack"] += len(act) != r.stack
        sw = L[(L.side == s) & (L.end < L.exp) & (L.end <= t) & (L.end > t - 24)]
        bad["prior_sweeps"] += len(sw) != r.prior_sweeps
        if bias is not None:
            bad["htf"] += s * bias[t] != r.htf
    lines.append(f"{ds} {tf}: 400 sampled rows, mismatches = " + ", ".join(f"{k} {v}" for k, v in bad.items()))
    print(lines[-1], flush=True)
open(R.OUT + "r10_features.txt", "w").write("\n".join(lines))
