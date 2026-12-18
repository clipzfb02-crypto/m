"""K7 T2: Monte Carlo of risk of ruin and drawdown distributions; Kelly estimation error; martingale sizing.

PREREG T2. Run after t1_hwr.py (S5 uses its saved net-R sequences).
Run: nice -n 10 $SP/apexvenv/bin/python t2_mc.py -> out/t2_mc.txt, out/t2_cells.csv
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)

NP = 20000
NMAX = 1000
HOR = [100, 250, 1000]
FRACS = [0.005, 0.01, 0.02, 0.05]
LAWS = {
    "S1 RR2 zero-gross CRR.05": (np.array([1.95, -1.05]), np.array([1 / 3, 2 / 3])),
    "S2 RR0.5 zero-gross CRR.05": (np.array([0.45, -1.05]), np.array([2 / 3, 1 / 3])),
    "S3 RR1.5 E=+0.05": (np.array([1.45, -1.05]), np.array([0.44, 0.56])),
    "S4 RR1 E=+0.10": (np.array([0.95, -1.05]), np.array([0.575, 0.425])),
}


def draw_law(xv, pv, rng):
    return xv[rng.choice(len(xv), size=(NP, NMAX), p=pv)]


def draw_empirical(x, rng, block=10.0):
    """Stationary bootstrap paths of length NMAX from a real net-R sequence."""
    n = x.size
    p = 1.0 / block
    R = np.empty((NP, NMAX))
    for i in range(NP):
        idx = np.empty(NMAX, dtype=np.int64)
        j = 0
        while j < NMAX:
            s0 = rng.integers(0, n)
            L = min(rng.geometric(p), NMAX - j)
            idx[j:j + L] = (s0 + np.arange(L)) % n
            j += L
        R[i] = x[idx]
    return R


def fh(mu, s, x, T):
    """P(min_{t<=T} (mu t + s B_t) <= -x), x > 0."""
    a = (-x - mu * T) / (s * math.sqrt(T)); b = (-x + mu * T) / (s * math.sqrt(T))
    return float(st.norm.cdf(a) + math.exp(min(-2 * mu * x / (s * s), 700)) * st.norm.cdf(b))


def simulate(R, f, scheme):
    """Equity paths (NP x NMAX+1) from per-trade R outcomes under a sizing scheme. E0 = 1."""
    E = np.ones(NP); M = np.ones(NP)
    path = np.empty((NP, NMAX + 1)); path[:, 0] = 1.0
    for t in range(NMAX):
        if scheme == "FF":
            risk = f * E
        elif scheme == "FD":
            risk = np.full(NP, f)
        elif scheme == "DA":
            dd = 1.0 - E / M
            risk = f * E * np.maximum(0.0, 1.0 - dd / 0.25)
        elif scheme == "GZ":
            risk = f * np.maximum(E - 0.8 * M, 0.0) / 0.2
        else:
            raise ValueError(scheme)
        risk = np.where(E > 0, risk, 0.0)
        E = E + risk * R[:, t]
        E = np.maximum(E, 0.0)
        M = np.maximum(M, E)
        path[:, t + 1] = E
    return path


rows = []
t0 = time.time()
rng = np.random.default_rng(20261204)
laws = dict(LAWS)
for lab in ("NQL-1m", "BTC-1h"):
    fp = os.path.join(K.OUT, f"t1_s5_{lab}.npy")
    if os.path.exists(fp):
        laws[f"S5 empirical {lab} C4 coin BASE"] = np.load(fp)

P("== T2-A: ruin and drawdown, 20,000 paths, E0 = 1, risk f per trade ==")
for name, law in laws.items():
    if isinstance(law, tuple):
        xv, pv = law
        mu = float(np.sum(xv * pv)); sd = math.sqrt(float(np.sum(pv * xv * xv)) - mu * mu)
        R = draw_law(xv, pv, rng)
    else:
        x = law[np.isfinite(law)]
        mu, sd = float(x.mean()), float(x.std())
        R = draw_empirical(x, rng)
        P(f"\n[{name}] source n={x.size} mean {mu:+.4f} sd {sd:.4f} p01 {np.quantile(x,.01):+.3f} min {x.min():+.3f} "
          f"max {x.max():+.3f}")
    P(f"\n--- {name}: E[R] {mu:+.4f}  sd {sd:.4f}  (sim mean {R.mean():+.4f})")
    for scheme in ("FF", "FD", "DA", "GZ"):
        for f in FRACS:
            path = simulate(R, f, scheme)
            for N in HOR:
                p_ = path[:, : N + 1]
                runmin = p_.min(axis=1)
                peak = np.maximum.accumulate(p_, axis=1)
                ddp = 1.0 - p_ / peak
                mdd = ddp.max(axis=1)
                r1 = float(np.mean(runmin <= 0.5)); r2 = float(np.mean(mdd >= 0.20))
                cum = np.log(np.maximum(p_, 1e-300))
                row = {"law": name, "scheme": scheme, "f": f, "N": N, "mu": mu, "sd": sd,
                       "P_R1": r1, "P_R2": r2, "mdd_p50": float(np.median(mdd)), "mdd_p90": float(np.quantile(mdd, .9)),
                       "mdd_p99": float(np.quantile(mdd, .99)), "P_loss": float(np.mean(p_[:, -1] < 1.0)),
                       "med_final": float(np.median(p_[:, -1]))}
                if N == NMAX or N == 250:
                    ld = K.longest_dd(cum[:5000, 1:] - 0.0)
                    row["longdd_p50"] = float(np.median(ld)); row["longdd_p90"] = float(np.quantile(ld, .9))
                # closed forms
                if scheme == "FD":
                    row["cf_R1"] = fh(mu, sd, 0.5 / f, N)
                if scheme == "FF":
                    lr = np.log1p(f * R[:, :N])
                    row["cf_R1"] = fh(float(lr.mean()), float(lr.std()), -math.log(0.5), N)
                rows.append(row)
            r = [z for z in rows if z["law"] == name and z["scheme"] == scheme and z["f"] == f]
            P(f"{scheme} f={f:.3f}: " + " | ".join(
                f"N={z['N']}: R1 {z['P_R1']:.3f}" + (f" (cf {z['cf_R1']:.3f})" if 'cf_R1' in z else "") +
                f" R2 {z['P_R2']:.3f} MDD p50/p90/p99 {z['mdd_p50']:.1%}/{z['mdd_p90']:.1%}/{z['mdd_p99']:.1%} "
                f"P(loss) {z['P_loss']:.3f} med {z['med_final']:.3f}" +
                (f" longDD p50/p90 {z['longdd_p50']:.0f}/{z['longdd_p90']:.0f}" if 'longdd_p50' in z else "")
                for z in r))
    P(f"  ({time.time()-t0:.0f}s)")

# ------------------------------------------------------------------------------------------------ Kelly
P("\n== T2-B: Kelly with an estimated edge (plug-in p_hat from n_est trades), 1,000 future trades ==")
krows = []
for (p, b) in [(0.55, 1.0), (0.5, 1.0), (1 / 3, 2.0)]:
    fstar = max(0.0, p - (1 - p) / b)
    for n_est in [50, 100, 250, 1000]:
        ph = rng.binomial(n_est, p, size=NP) / n_est
        fhat = np.clip(ph - (1 - ph) / b, 0.0, 0.99)
        se = np.sqrt(ph * (1 - ph) / n_est)
        flcb = np.clip((ph - 1.645 * se) - (1 - (ph - 1.645 * se)) / b, 0.0, 0.99)    # post-hoc variant
        W = rng.random((NP, NMAX)) < p
        for lab, fvec in [("oracle f*", np.full(NP, fstar)), ("oracle f*/2", np.full(NP, fstar / 2)),
                          ("plug-in full", fhat), ("plug-in half", fhat / 2), ("plug-in quarter", fhat / 4),
                          ("post-hoc LCB-95 Kelly", flcb)]:
            inc = np.where(W, np.log1p(fvec[:, None] * b), np.log1p(-fvec[:, None]))
            cum = np.cumsum(inc, axis=1)
            g = cum[:, -1] / NMAX
            mdd = 1 - np.exp(-K.max_dd_abs(cum))
            krows.append({"p": p, "b": b, "fstar": fstar, "n_est": n_est, "rule": lab,
                          "med_g_x1000": float(np.median(g) * 1000), "mean_g_x1000": float(np.mean(g) * 1000),
                          "P_final_lt_1": float(np.mean(cum[:, -1] < 0)), "P_mdd50": float(np.mean(mdd >= 0.5)),
                          "P_f_pos": float(np.mean(fvec > 0)), "P_f_gt_2fstar": float(np.mean(fvec > 2 * fstar + 1e-12)),
                          "mean_f": float(np.mean(fvec))})
        sub = [z for z in krows if z["p"] == p and z["b"] == b and z["n_est"] == n_est]
        P(f"p={p:.3f} b={b} f*={fstar:.3f} n_est={n_est}: " + " | ".join(
            f"{z['rule']}: med g {z['med_g_x1000']:+.2f}e-3 P(<1) {z['P_final_lt_1']:.3f} P(MDD>=50%) {z['P_mdd50']:.3f} "
            f"P(f>0) {z['P_f_pos']:.2f} P(f>2f*) {z['P_f_gt_2fstar']:.2f}" for z in sub))

# --------------------------------------------------------------------------------------------- martingale
P("\n== T2-C: martingale (double after a loss, cap 6 doublings), R:R 1, zero gross edge, CRR 0.05 ==")
base = 0.005
rngm = np.random.default_rng(99)
n_sess = 200000
lev = base * 2.0 ** np.arange(7)              # 0.5% .. 32% of E0
# a session ends at the first win or after 7 straight losses
L = rngm.random((n_sess, 7)) < 0.5            # True = loss
first_win = np.where((~L).any(1), np.argmax(~L, axis=1), 7)
pnl = np.zeros(n_sess)
for j in range(7):
    lost_j = j < first_win
    won_j = j == first_win
    pnl += np.where(lost_j, -1.05 * lev[j], 0.0) + np.where(won_j, 0.95 * lev[j], 0.0)
P(f"sessions {n_sess}: winning sessions {np.mean(pnl > 0):.4f}; mean session P&L {pnl.mean():+.5f} E0 "
  f"(se {pnl.std()/math.sqrt(n_sess):.5f}); typical win {np.median(pnl[pnl>0]):+.4f}; loss when the cap is hit "
  f"{pnl[first_win==7].mean():+.4f} E0 (share {np.mean(first_win==7):.4f})")
# equity over 300 sessions, fixed-dollar base, 20,000 accounts
S = 300
idx = rngm.integers(0, n_sess, size=(NP, S))
eq = 1.0 + np.cumsum(pnl[idx], axis=1)
P(f"over {S} sessions: P(any session-end equity <= 0.5) {np.mean(eq.min(1) <= 0.5):.3f}; P(final < 1) "
  f"{np.mean(eq[:,-1] < 1):.3f}; median final {np.median(eq[:,-1]):.3f}; share of sessions won per account (median) "
  f"{np.median((pnl[idx] > 0).mean(1)):.3f}")
P(f"same base risk without doubling (0.5% fixed, 7 bets max per session replaced by one bet): mean per bet "
  f"{0.5*0.95*base - 0.5*1.05*base:+.5f} E0")

pd.DataFrame(rows).to_csv(os.path.join(K.OUT, "t2_cells.csv"), index=False)
pd.DataFrame(krows).to_csv(os.path.join(K.OUT, "t2_kelly.csv"), index=False)
P(f"\nrun time {time.time()-t0:.0f}s")
open(os.path.join(K.OUT, "t2_mc.txt"), "w").write("\n".join(out) + "\n")
