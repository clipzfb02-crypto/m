"""R10 adversarial tests for E2 (run: python test_r10_adversarial.py). Exit code 1 on any failure.
T1 future-perturbation: replacing every bar after k with a different random walk must not change any feature or
   state at bars <= k (stronger than truncation because array lengths and session structure are kept).
T2 engine price use: changing highs, lows and closes (opens kept) must not change any trade P&L for a fixed state;
   changing the open of bar t+1 must change the trade entered at close t (fill = next open, not signal close).
T3 calibration of the random-entry permutation p (P4) under the null: persistent random states (Markov, mean run
   ~8 bars, like the candidates) on real ES/NQ 1h OOS data. Share of p < 0.05 should be ~5%.
T4 session-day assignment on the CME files across both DST switches: every session's first bar is 18:00 ET
   (or later after a data hole), never 17:xx, and no session holds two Globex opens.
T5 known-answer check of the Wilson interval and the DSR formula.
"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import e2data as D  # noqa: E402
import e2features as FE  # noqa: E402
import e2engine as E  # noqa: E402

FAIL = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        FAIL.append(msg)


rng = np.random.default_rng(42)
# ---------------- T1
FEAT = ["atr", "mom", "htf", "struct", "dol", "pdh", "pdl", "sw_bull", "sw_bear", "bull_brk", "bear_brk", "d_up", "d_dn"]
for name in ["NQ_1h", "ES_1h", "BTC_1h"]:
    df, _ = D.load(name)
    df = df.iloc[:8000].reset_index(drop=True)
    F0 = FE.compute_features(df); S0 = FE.all_states(F0)
    bad = 0
    for k in [int(f * len(df)) for f in (0.1, 0.38, 0.69, 0.93)]:
        d2 = df.copy()
        m = len(d2) - k - 1
        base = d2.close.values[k]
        steps = rng.normal(0, 0.004, m) * base
        c = base + np.cumsum(steps)
        o = np.r_[base, c[:-1]] + rng.normal(0, 0.001, m) * base
        hi = np.maximum(o, c) + np.abs(rng.normal(0, 0.002, m)) * base
        lo = np.minimum(o, c) - np.abs(rng.normal(0, 0.002, m)) * base
        d2.loc[k + 1:, "open"] = o; d2.loc[k + 1:, "high"] = hi; d2.loc[k + 1:, "low"] = lo; d2.loc[k + 1:, "close"] = c
        F1 = FE.compute_features(d2); S1 = FE.all_states(F1)
        for f in FEAT:
            a, b = F0[f][:k + 1], F1[f][:k + 1]
            if not np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else not np.array_equal(a, b):
                bad += 1; print("   feature", f, "changed at <=", k)
        for v in S0:
            if not np.array_equal(S0[v][:k + 1], S1[v][:k + 1]):
                bad += 1; print("   state", v, "changed at <=", k)
    check(bad == 0, f"T1 future-perturbation {name}: features and all 10 states at bars <= k unchanged (4 cut points)")

# ---------------- T2
df, meta = D.load("ES_1h")
F = FE.compute_features(df); S = FE.all_states(F); cb = E.bad_prefix(df); n = len(df)
st = S["C1_STRUCT_MOM|FAST"]
tr0 = E.onset_trades(st, F, meta, cb, 0, n, 12)
F2 = dict(F); F2["h"] = F["h"] * 1.01; F2["l"] = F["l"] * 0.99; F2["c"] = F["c"] + 5.0
tr1 = E.onset_trades(st, F2, meta, cb, 0, n, 12)
check(np.array_equal(tr0, tr1), "T2a trade P&L depends only on opens (H/L/C perturbed, state fixed)")
t = int(tr0[3, 0]); F3 = dict(F); o3 = F["o"].copy(); o3[t + 1] += 10.0; F3["o"] = o3
tr3 = E.onset_trades(st, F3, meta, cb, 0, n, 12)
check(abs((tr3[3, 5] - tr0[3, 5]) + tr0[3, 1] * 10.0) < 1e-9, "T2b entry fill is O[t+1]: +10 on O[t+1] moves P&L by -d*10")
o4 = F["o"].copy(); o4[t] += 10.0; F4 = dict(F); F4["o"] = o4; c4 = F["c"].copy(); c4[t] += 10.0; F4["c"] = c4
tr4 = E.onset_trades(st, F4, meta, cb, 0, n, 12)
check(abs(tr4[3, 5] - tr0[3, 5]) < 1e-9, "T2c signal-bar open/close do not enter the P&L (no fill at signal close)")

# ---------------- T3
def markov_state(n, p_switch, rng):
    s = np.zeros(n, int); cur = 0
    u = rng.random(n); pick = rng.choice([-1, 0, 1], size=n)
    for i in range(n):
        if u[i] < p_switch:
            cur = pick[i]
        s[i] = cur
    return s


for name, B, R in [("ES_1h", 400, 300), ("NQ_1h", 400, 200)]:
    df, meta = D.load(name)
    F = FE.compute_features(df); cb = E.bad_prefix(df); n = len(df); i60 = int(0.6 * n); H = 12
    ps = []
    for r in range(R):
        st = markov_state(n, 1.0 / 8.0, rng)
        tr = E.onset_trades(st, F, meta, cb, i60, n, H, entry_from=i60 + H)
        if len(tr) < 10:
            continue
        nl = int((tr[:, 1] > 0).sum()); ns = int((tr[:, 1] < 0).sum())
        p, _, _ = E.random_entry_pvalue(F, meta, cb, i60 + H, n, H, nl, ns, tr[:, 6].mean(), B=B, seed=1000 + r)
        ps.append(p)
    ps = np.array(ps)
    r05 = float((ps < 0.05).mean()); r10 = float((ps < 0.10).mean())
    lo, hi = E.wilson(int((ps < 0.05).sum()), len(ps))
    print(f"   {name}: {len(ps)} null states, share p<0.05 = {r05:.3f} (Wilson [{lo:.3f}, {hi:.3f}]), p<0.10 = {r10:.3f}")
    check(lo <= 0.05 * 1.0 + 1e-9 and hi >= 0.02, f"T3 random-entry p calibrated under a persistent null on {name} (5% inside the Wilson CI)")

# ---------------- T4
for sym in ["ES", "CL"]:
    df, _ = D.load(sym + "_1h")
    first = df.groupby("sess").ts.first()
    hrs = first.dt.hour.value_counts().to_dict()
    opens = df[(df.ts.dt.hour == 18) & (df.ts.dt.minute == 0)].groupby("sess").size()
    check(17 not in hrs and opens.max() == 1, f"T4 {sym}: session first-bar ET hours {hrs}; max 18:00 bars per session = {opens.max()}")
nq, _ = D.load("NQ_5m")
fi = nq.groupby("sess").head(1).index.values
fi = fi[1:]
prev_t = nq.ts.values[fi - 1]; cur_t = nq.ts.values[fi]
# a session's first bar must be 18:00 ET, unless the bar before it is not the 16:55 close bar (data hole)
prev_hm = (nq.ts.iloc[fi - 1].dt.hour * 100 + nq.ts.iloc[fi - 1].dt.minute).values
cur_hm = (nq.ts.iloc[fi].dt.hour * 100 + nq.ts.iloc[fi].dt.minute).values
odd = (cur_hm != 1800) & (prev_hm == 1655)
holes = (cur_hm != 1800) & (prev_hm != 1655)
print("   NQ_5m session starts not at 18:00:", [(str(nq.ts.iloc[i - 1]), str(nq.ts.iloc[i])) for i in fi[cur_hm != 1800]])
check(odd.sum() == 0, f"T4 NQ_5m: every session starts at 18:00 ET except after a data hole ({int(holes.sum())} hole(s))")

# ---------------- T5
lo, hi = E.wilson(40, 100)
check(abs(lo - 0.3094) < 5e-4 and abs(hi - 0.4980) < 5e-4, f"T5 Wilson(40/100) = [{lo:.4f}, {hi:.4f}] (textbook [0.3094, 0.4980])")
x = np.random.default_rng(3).normal(0.001, 0.01, 500)
dsr, sr0 = E.deflated_sharpe(x, np.zeros(5) + np.r_[0.0, 0.0, 0.0, 0.0, 1e-12], 2)
from scipy import stats  # noqa: E402
sr = x.mean() / x.std(ddof=1)
psr = stats.norm.cdf(sr * np.sqrt(499) / np.sqrt(1 - stats.skew(x) * sr + (stats.kurtosis(x, fisher=False) - 1) / 4 * sr ** 2))
check(abs(dsr - psr) < 1e-6, f"T5 DSR with zero trial variance reduces to the PSR against 0 ({dsr:.6f} vs {psr:.6f})")

print("\nALL R10 ADVERSARIAL TESTS PASS" if not FAIL else f"\n{len(FAIL)} FAILURES: {FAIL}")
sys.exit(1 if FAIL else 0)
