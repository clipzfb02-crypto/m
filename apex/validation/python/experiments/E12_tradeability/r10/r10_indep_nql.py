"""R10 independent re-implementation of E12 A5/A7 from the pre-registration text (no e12lib code at all: own loader, ATR,
pivots, stops, DOL targets, P0 grid, bracket engine, m_h and TQ). NQ from the NQL file. usage: r10_indep_nql.py 5min|15min|1h.
Compares decision bars, exits and the H3a cell statistic with E12's stored trades (out/p3/NQ_<tf>_NQL.npz)."""
import sys, math
import numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
TF = sys.argv[1] if len(sys.argv) > 1 else "5min"
TAG = {"5min": "5m", "15min": "15m", "1h": "1h"}[TF]
x = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv", usecols=[0, 1, 2, 3, 4])
x.columns = ["ts", "o", "h", "l", "c"]
x["ts"] = pd.to_datetime(x.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
x = x.drop_duplicates("ts").sort_values("ts").set_index("ts")
d = x.resample(TF, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().reset_index()
ts = d.ts; o, h, l, c = (d[k].to_numpy(float) for k in "ohlc"); n = len(d); tick = 0.25; H = 12
# Wilder ATR14
tr = np.r_[h[0] - l[0], np.maximum.reduce([h[1:] - l[1:], abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])])]
atr = np.full(n, np.nan); atr[13] = tr[:14].mean()
for i in range(14, n): atr[i] = (atr[i - 1] * 13 + tr[i]) / 14
# pivots p=3 (A5), usable at i+3
p = 3; ph = np.full(n, np.nan); pl = np.full(n, np.nan)
for i in range(p, n - p):
    if h[i] > h[i - p:i].max() and h[i] >= h[i + 1:i + p + 1].max(): ph[i + p] = h[i]
    if l[i] < l[i - p:i].min() and l[i] <= l[i + 1:i + p + 1].min(): pl[i + p] = l[i]
# PDH/PWH from session day = date(ts+6h), ISO week of the session date
sess = (ts + pd.Timedelta(hours=6)).dt.normalize()
iso = sess.dt.isocalendar(); wk = (iso.year * 100 + iso.week).to_numpy()
def prev_hl(key):
    g = pd.DataFrame({"k": key, "h": h, "l": l}).groupby("k", sort=False).agg(h=("h", "max"), l=("l", "min"))
    return pd.Series(key).map(g.h.shift(1)).to_numpy(float), pd.Series(key).map(g.l.shift(1)).to_numpy(float)
pdh, pdl = prev_hl(sess.to_numpy()); pwh, pwl = prev_hl(wk)
# stops (last 10 confirmed lows/highs) and DOL targets (PDH, PWH + 5 most recent untraded swing highs)
sl = np.full(n, np.nan); ss = np.full(n, np.nan); up = np.full(n, np.nan); dn = np.full(n, np.nan)
lows, highs, tH, tL = [], [], [], []
for t in range(n):
    if not math.isnan(pl[t]): lows.append(pl[t]); lows = lows[-10:]; tL.append(pl[t])
    if not math.isnan(ph[t]): highs.append(ph[t]); highs = highs[-10:]; tH.append(ph[t])
    if len(tH) > 5: tH = tH[-5:]
    if len(tL) > 5: tL = tL[-5:]
    tH = [v for v in tH if not h[t] > v]; tL = [v for v in tL if not l[t] < v]
    if not math.isnan(atr[t]):
        buf = max(2 * tick, 0.10 * atr[t])
        for v in reversed(lows):
            if v < c[t]: sl[t] = v - buf; break
        for v in reversed(highs):
            if v > c[t]: ss[t] = v + buf; break
    cu = [v for v in tH + [pdh[t], pwh[t]] if not math.isnan(v) and v > c[t]]
    cd = [v for v in tL + [pdl[t], pwl[t]] if not math.isnan(v) and v < c[t]]
    up[t] = min(cu) if cu else np.nan; dn[t] = max(cd) if cd else np.nan
# P0 grid and bracket engine (A7)
split = int(0.6 * n); dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)
def trades(lo, hi):
    out = []; t = lo + np.flatnonzero(elig[lo:hi])[0]; free = lo
    grid = set(range(t, hi, H))
    for t in range(lo, hi):
        if t < free or t not in grid: continue
        dd = dirs[t]; xe = t + H
        if xe >= hi: break
        stp = sl[t] if dd > 0 else ss[t]; tg = up[t] if dd > 0 else dn[t]
        if math.isnan(stp): continue
        e = t + 1; ent = o[e]; has = not math.isnan(tg)
        if (dd > 0 and (ent <= stp or (has and ent >= tg))) or (dd < 0 and (ent >= stp or (has and ent <= tg))): continue
        ex = None; xb = xe
        for j in range(e, xe + 1):
            if j > e:
                if (dd > 0 and o[j] <= stp) or (dd < 0 and o[j] >= stp): ex, xb = o[j], j; break
                if has and ((dd > 0 and o[j] >= tg) or (dd < 0 and o[j] <= tg)): ex, xb = tg, j; break
            hs = l[j] <= stp if dd > 0 else h[j] >= stp
            ht = has and (h[j] >= tg if dd > 0 else l[j] <= tg)
            if hs and ht:
                bull = c[j] >= o[j]; stopfirst = bull if dd > 0 else not bull
                ex, xb = (stp if stopfirst else tg), j; break
            if hs: ex, xb = stp, j; break
            if ht: ex, xb = tg, j; break
        if ex is None: ex = c[xe]
        out.append((t, dd, ent, ex, stp, tg)); free = xb
    return np.array(out)
IS = trades(100, split); OOS = trades(split + H, n)
Z = np.load(f"/home/user/m/apex/validation/python/experiments/E12_tradeability/out/p3/NQ_{TAG}_NQL.npz")
for nm, T in (("IS", IS), ("OOS", OOS)):
    E = Z[f"sp|P0|{nm}|tr"]
    same_t = len(T) == len(E) and np.array_equal(T[:, 0], E[:, 0])
    same_x = same_t and np.allclose(T[:, 3], E[:, 3])
    print(f"{nm}: R10 trades {len(T)}, E12 trades {len(E)}, same decision bars {same_t}, same exit prices {same_x}")
# H3a statistic, NQ BASE cost
cst = (1.5 + 2 * 0.5 + 2 * 2.88 / 5.0) * tick
# m_h from IS windows (t>=100, t+H<split, no >4h gap inside t+1..t+H)
gap4 = np.r_[False, np.diff(ts.to_numpy()).astype("timedelta64[s]").astype(float) > 4 * 3600]
mx = np.full(n, np.nan); mn = np.full(n, np.nan)
for t in range(n - H): mx[t] = h[t + 1:t + H + 1].max(); mn[t] = l[t + 1:t + H + 1].min()
cg = np.r_[0, np.cumsum(gap4)]; tt = np.arange(n)
okw = (tt >= 100) & (tt + H < n) & (cg[np.minimum(tt + H + 1, n)] - cg[np.minimum(tt + 1, n)] == 0) & elig
isw = okw & (tt + H < split); hr = ts.dt.hour.to_numpy()
m_all = np.median(np.r_[((mx - c) / atr)[isw], ((c - mn) / atr)[isw]]); mh = np.full(24, m_all)
for k in range(24):
    s = isw & (hr == k)
    if s.sum() >= 20: mh[k] = np.median(np.r_[((mx - c) / atr)[s], ((c - mn) / atr)[s]])
def tq_rn(T):
    t = T[:, 0].astype(int); dd = T[:, 1]; ent, ex, stp, tg = T[:, 2], T[:, 3], T[:, 4], T[:, 5]
    S = abs(c[t] - stp); D = abs(tg - c[t]); EM = atr[t] * mh[hr[t]]
    Rw = np.where(np.isfinite(D), np.minimum(D, EM), EM); TQ = (Rw - cst) / (S + cst)
    Se = abs(ent - stp); Rn = (dd * (ex - ent) - cst) / (Se + cst)
    return TQ, Rn
TQi, _ = tq_rn(IS); TQo, Rno = tq_rn(OOS)
q1, q2 = np.quantile(TQi, [1 / 3, 2 / 3]); b, tp = TQo < q1, TQo >= q2
print(f"OOS n {len(Rno)}  n_bot {b.sum()} n_top {tp.sum()}  R_net bottom {Rno[b].mean():.4f} top {Rno[tp].mean():.4f}  d_net {Rno[b].mean()-Rno[tp].mean():.4f}")
