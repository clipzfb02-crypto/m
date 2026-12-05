"""R10 check 2: independent re-implementation of the Q1 primary family (N1 NQ 5m, H1.1-H1.4) from the TEXT of
pre-registration A2/A3 only. Shares no code with q1_volume_events.py / common.py / e10lib.py (own loader, ATR, RVOL,
VPCT, swing/PDH-PDL events, race outcome, range strata and session-block bootstrap).
Also: Monte Carlo precision of the H1.4 bootstrap p (the 9-test Holm in F1 multiplies it by 9), block-length
sensitivity (session-day vs ISO-week blocks) and a purge check.
Run: python3 -I r10_q1_independent.py -> ../out/r10_q1_independent.txt
"""
import numpy as np
import pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
SRC = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
OUT = "/home/user/m/apex/validation/python/experiments/E10_volume_vwap/out/r10_q1_independent.txt"
SPLIT = pd.Timestamp("2024-07-01")
H, P = 24, 5
lines = []


def say(s=""):
    print(s, flush=True); lines.append(s)


# ------------------------------------------------------------------ data (A1: ET, close-labelled -> open label)
raw = pd.read_csv(SRC)
raw = raw.iloc[:, :6]; raw.columns = ["t", "o", "h", "l", "c", "v"]
raw["t"] = pd.to_datetime(raw.t, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
raw = raw.drop_duplicates("t").set_index("t").sort_index()
b = raw.resample("5min", label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
b = b[b.o.notna()].reset_index()
b["sess"] = (b.t + pd.Timedelta(hours=6)).dt.floor("D")
n = len(b)
o, h, l, c, v = (b[k].to_numpy(float) for k in "ohlcv")

# ------------------------------------------------------------------ Wilder ATR(14)
pc = np.concatenate([[c[0]], c[:-1]])
tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)]); tr[0] = h[0] - l[0]
A = np.full(n, np.nan); A[13] = tr[:14].mean()
for i in range(14, n):
    A[i] = (A[i - 1] * 13 + tr[i]) / 14

# ------------------------------------------------------------------ RVOL: slot = HH:MM ET; mean over previous 20 sessions (min 10)
b["slot"] = b.t.dt.strftime("%H:%M")
pv = b.pivot_table(index="sess", columns="slot", values="v", aggfunc="sum")
base = pv.shift(1).rolling(20, min_periods=10).mean()        # literal: previous 20 SESSIONS (missing slot = no obs)
lk = base.stack().rename("base").reset_index()
b = b.merge(lk, on=["sess", "slot"], how="left")
rvol = (b.v / b.base).to_numpy()
# row-count variant (previous 20 occurrences of the slot) to measure the ambiguity
rv2 = np.full(n, np.nan)
for _, idx in b.groupby("slot").indices.items():
    s = pd.Series(v[idx]); rv2[idx] = v[idx] / s.shift(1).rolling(20, min_periods=10).mean().to_numpy()

# ------------------------------------------------------------------ VPCT: rank of V_t among the 99 previous bars (+ half ties)
from numpy.lib.stride_tricks import sliding_window_view as swv
W = swv(v, 100)                       # W[k] = v[k..k+99], current bar = k+99
cur = W[:, -1:]
pr = ((W[:, :-1] < cur).mean(1) + 0.5 * (W[:, :-1] == cur).mean(1))
vpct = np.full(n, np.nan); vpct[99:] = pr
# (min 50 obs in E10's rolling_pct only changes the first 50 bars of the file)

# ------------------------------------------------------------------ levels and events (A3)
ev = []
# swings: i is a swing high if h_i > max(h[i-5:i]) and h_i >= max(h[i+1:i+6]); usable after bar i+5 closes
hs = swv(h, 2 * P + 1); ls = swv(l, 2 * P + 1)
mid = hs[:, P]
sh = np.zeros(n, bool); sl = np.zeros(n, bool)
sh[P:n - P] = (mid > hs[:, :P].max(1)) & (mid >= hs[:, P + 1:].max(1))
midl = ls[:, P]
sl[P:n - P] = (midl < ls[:, :P].min(1)) & (midl <= ls[:, P + 1:].min(1))
actH = np.nan; actL = np.nan
for j in range(n):
    # level known at the close of bar j-1 can be traded through at bar j
    if actH == actH and h[j] > actH:
        ev.append((j, +1, actH, "swing")); actH = np.nan
    if actL == actL and l[j] < actL:
        ev.append((j, -1, actL, "swing")); actL = np.nan
    i = j - P                           # pivot confirmed at the close of bar j
    if i >= 0 and sh[i]:
        actH = h[i]
    if i >= 0 and sl[i]:
        actL = l[i]
# PDH/PDL: first bar of the session trading through the prior session's high/low
sess = b.sess.to_numpy()
starts = np.r_[0, np.nonzero(sess[1:] != sess[:-1])[0] + 1, n]
for k in range(1, len(starts) - 1):
    p0, p1, q0, q1 = starts[k - 1], starts[k], starts[k], starts[k + 1]
    PH, PL = h[p0:p1].max(), l[p0:p1].min()
    u = np.nonzero(h[q0:q1] > PH)[0]; d = np.nonzero(l[q0:q1] < PL)[0]
    if len(u):
        ev.append((q0 + u[0], +1, PH, "pdhl"))
    if len(d):
        ev.append((q0 + d[0], -1, PL, "pdhl"))

rows = []
for t, side, lev, kind in ev:
    if t < 1 or t + H >= n or not np.isfinite(A[t - 1]):
        continue
    a = A[t - 1]
    up, dn = lev + side * a, lev - side * a          # continuation / reversal barrier
    x = side * (c[t] - dn) / (2 * a)                 # driftless P(continuation first) = (C - D)/(U - D)
    if not (0 < x < 1):
        continue
    hh, ll = h[t + 1:t + H + 1], l[t + 1:t + H + 1]
    hitU = (hh >= up) if side > 0 else (ll <= up)
    hitD = (ll <= dn) if side > 0 else (hh >= dn)
    k = np.nonzero(hitU | hitD)[0]
    if not len(k) or (hitU[k[0]] and hitD[k[0]]):
        continue                                     # unresolved or tie: excluded from the statistic
    e = float(hitU[k[0]]) - x
    rows.append((t, kind, "HOLD" if side * (c[t] - lev) > 0 else "REJECT", e, (h[t] - l[t]) / a,
                 rvol[t], rv2[t], vpct[t], sess[t]))
E = pd.DataFrame(rows, columns=["t", "kind", "cls", "e", "rng", "rvol", "rv2", "vpct", "sess"])
E["split"] = np.where(E.sess < SPLIT, "IS", "OOS")
E["day"] = E.sess.values.astype("datetime64[D]").astype(np.int64)
iso = pd.to_datetime(E.sess).dt.isocalendar()
E["week"] = (iso.year.astype(int) * 100 + iso.week.astype(int)).values
say(f"R10 independent Q1 (N1 NQ 5m): bars {n}, raw events {len(ev)}, resolved {len(E)} "
    f"(HOLD OOS {((E.cls=='HOLD')&(E.split=='OOS')).sum()}, REJECT OOS {((E.cls=='REJECT')&(E.split=='OOS')).sum()})")
say(f"  RVOL definition ambiguity: previous-20-sessions vs previous-20-occurrences differ on "
    f"{np.mean(np.abs(E.rvol - E.rv2) > 1e-9)*100:.2f}% of resolved events")


def strat(e, g, s, blk, nb=2000, seed=123):
    ub, inv = np.unique(blk, return_inverse=True); B = len(ub)
    S = np.zeros((B, 3, 2)); N = np.zeros((B, 3, 2))
    np.add.at(S, (inv, s, g), e); np.add.at(N, (inv, s, g), 1)

    def f(w):
        s_ = np.tensordot(w, S, 1); n_ = np.tensordot(w, N, 1)
        ok = (n_ > 0).all(1)
        m = np.where(n_ > 0, s_ / np.where(n_ > 0, n_, 1), 0)
        wt = np.where(ok, n_[:, 0] * n_[:, 1] / np.where(ok, n_.sum(1), 1), 0)
        return (wt * (m[:, 1] - m[:, 0])).sum() / wt.sum()
    est = f(np.ones(B))
    rng = np.random.default_rng(seed)
    bs = np.array([f(np.bincount(rng.integers(0, B, B), minlength=B).astype(float)) for _ in range(nb)])
    return est, np.percentile(bs, 2.5), np.percentile(bs, 97.5), 2 * min((bs <= 0).mean(), (bs >= 0).mean()), \
        int(N[:, :, 1].sum()), int(N[:, :, 0].sum()), bs


cuts = {k: np.percentile(E[(E.split == "IS") & (E.cls == k)].rng, [100 / 3, 200 / 3]) for k in ["HOLD", "REJECT"]}
say(f"  IS range/ATR tercile cuts: " + ", ".join(f"{k} {v[0]:.3f}/{v[1]:.3f}" for k, v in cuts.items()))
fam = [("H1.1", "HOLD", "rvol", 1.5, 0.8), ("H1.2", "REJECT", "rvol", 1.5, 0.8),
       ("H1.3", "HOLD", "vpct", 0.8, 0.4), ("H1.4", "REJECT", "vpct", 0.8, 0.4)]
keep = {}
for tag, cls, f, hi, lo in fam:
    for sp in ["IS", "OOS"]:
        X = E[(E.cls == cls) & (E.split == sp)]
        x = X[f].to_numpy()
        g = np.where(x >= hi, 1, np.where((x < lo) if f == "rvol" else (x <= lo), 0, -1))
        m = (g >= 0) & np.isfinite(x)
        st = np.digitize(X.rng.to_numpy()[m], cuts[cls])
        r = strat(X.e.to_numpy()[m], g[m], st, X.day.to_numpy()[m])
        keep[(tag, sp)] = (X[m], g[m], st)
        say(f"  {tag} {cls:6s} {f} {sp:3s}: stratified diff {r[0]*100:+.2f} pp [{r[1]*100:+.2f}, {r[2]*100:+.2f}] "
            f"p={r[3]:.4f} n_hi {r[4]} n_lo {r[5]}")

# ------------------------------------------------------------------ H1.4: Monte Carlo precision of p and block-length sensitivity
X, g, st = keep[("H1.4", "OOS")]
say("\n  H1.4 OOS bootstrap p precision (two-sided, as E10): 20 seeds x 2,000 resamples, and 1 x 50,000 resamples")
ps = [strat(X.e.to_numpy(), g, st, X.day.to_numpy(), 2000, sd)[3] for sd in range(20)]
say(f"    2,000-resample p over 20 seeds: min {min(ps):.4f} median {np.median(ps):.4f} max {max(ps):.4f}; "
    f"Holm(9) = 9p: {9*min(ps):.3f}-{9*max(ps):.3f}; share of seeds with 9p < 0.05: {np.mean(np.array(ps)*9 < 0.05)*100:.0f}%")
r = strat(X.e.to_numpy(), g, st, X.day.to_numpy(), 50000, 99)
say(f"    50,000 resamples: p {r[3]:.4f} (MC s.e. {np.sqrt(r[3]*(1-r[3])/50000):.4f}); 9p {9*r[3]:.3f}")
from math import erf, sqrt
zs = r[0] / r[6].std()
say(f"    normal-approximation p from the bootstrap s.e.: {2*(1-0.5*(1+erf(abs(zs)/sqrt(2)))):.4f} (z {zs:.2f})")
rw = strat(X.e.to_numpy(), g, st, X.week.to_numpy(), 20000, 7)
say(f"    ISO-week blocks (20,000): {rw[0]*100:+.2f} pp [{rw[1]*100:+.2f}, {rw[2]*100:+.2f}] p {rw[3]:.4f}")
# purge: drop OOS events whose session is within 1 session of the split (horizon 2 h cannot reach farther)
first_oos = E[E.split == "OOS"].sess.min()
mm = X.sess.to_numpy() > first_oos
rp = strat(X.e.to_numpy()[mm], g[mm], st[mm], X.day.to_numpy()[mm], 2000, 7)
say(f"    purge first OOS session: {rp[0]*100:+.2f} pp [{rp[1]*100:+.2f}, {rp[2]*100:+.2f}] (n {mm.sum()} of {len(mm)})")
open(OUT, "w").write("\n".join(lines) + "\n")
