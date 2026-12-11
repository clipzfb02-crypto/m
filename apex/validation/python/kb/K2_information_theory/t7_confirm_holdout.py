"""T7 (CONFIRMATORY for the post-hoc T6 finding; this docstring is hashed into out/t7_prereg.sha256 BEFORE the
first run, and nothing about this dataset had been computed in K2 before that hash).

Holdout dataset: NQ_5m26 = CME NQ 1-min 2026-01-20 -> 2026-04-15 resampled to 5 min (UTC bins, Panama-adjusted at
the 2026-03-15 roll, as ES/YM/RTY_5m). Its period is disjoint from F2 (NQ 2022-12 -> 2025-12-11); it was excluded
from the K2 pre-registration as a duplicate instrument, so it has not been used by any K2 test.

Everything else is fixed by T2/T6: 600-bar warm-up, chronological 60/40 split with an H-bar embargo, B1 = lrv5,
lrv20, lrv120, er20, er120; mad = lmad20, lmad120 (ln median |r| over 20/120 bars + floor); OLS for M2 (forward
log realised volatility), logistic C=1e4 for M1 (|R_H| above the train median); block bootstrap of the per-row
loss difference, block = max(2H, bars per session), 2000 reps; seeds by label as in T6.

Hypotheses (each H in {5, 20}), decided in advance:
  R1 (M2): B1+mad vs B1 has mean loss difference < 0 with 95% CI upper bound < 0.
  R2 (M2): B1+mad+sampen vs B1+mad does NOT have CI upper bound < 0 (no significant SampEn gain beyond robust scale).
  R3 (M1): B1+mad vs B1 mean loss difference < 0 (sign only; one dataset is underpowered for the binary target).
Verdict: CONFIRMED if R1 and R2 hold at both H; PARTIAL if R1 holds at exactly one H; NOT CONFIRMED otherwise.
Writes out/t7_confirm.txt and out/t7_confirm.csv.
"""
import zlib

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression

import itlib as L

NAME = "NQ_5m"
L.FAMILY[NAME] = "F5_nq26_holdout"
B1 = ["lrv5", "lrv20", "lrv120", "er20", "er120"]
MAD = ["lmad20", "lmad120"]
BPV = ["lbpv20", "lbpv120"]
txt, rows = [], []


def P(s):
    print(s, flush=True); txt.append(s)


d, info = L.load(NAME)
f = L.features(d)
for H in (5, 20):
    R, frv = L.outcomes(d, H)
    f[f"absR{H}"] = np.abs(R); f[f"frv{H}"] = frv
f = f.iloc[600:].reset_index(drop=True)
r = f.r.values; ar = np.abs(r); fl = np.nanmedian(ar[r != 0]) * 1e-3
prod = ar * np.r_[np.nan, ar[:-1]]
for w in (20, 120):
    f[f"lmad{w}"] = np.log(pd.Series(ar).rolling(w, min_periods=w).median().values + fl)
    f[f"lbpv{w}"] = 0.5 * np.log(np.pi / 2 * pd.Series(prod).rolling(w, min_periods=w).mean().values + fl ** 2)
bps = info["bars_per_session"]
P(f"{NAME}: {info['start']} -> {info['end']}, n after warm-up {len(f)}, bars/session {bps}, panama {info.get('panama')},"
  f" zero-return share {np.mean(r == 0):.3f}")
n = len(f); cut = int(0.6 * n)
verdict = {}
for H in (5, 20):
    tr0 = np.zeros(n, bool); tr0[: cut - H] = True; te0 = np.zeros(n, bool); te0[cut: n - H] = True
    cols = B1 + MAD + BPV + ["sampen", f"frv{H}", f"absR{H}"]
    ok = np.all(np.isfinite(f[cols].values), axis=1); tr, te = tr0 & ok, te0 & ok
    for target in ("M2", "M1"):
        y = f[f"frv{H}"].values if target == "M2" else (f[f"absR{H}"].values > np.median(f[f"absR{H}"].values[tr])).astype(float)
        pairs = [("A B1+sampen vs B1", B1, B1 + ["sampen"]), ("B B1+mad vs B1", B1, B1 + MAD),
                 ("C B1+mad+sampen vs B1+mad", B1 + MAD, B1 + MAD + ["sampen"]), ("D B1+bpv vs B1", B1, B1 + BPV),
                 ("F B1+mad vs B1+sampen", B1 + ["sampen"], B1 + MAD)]
        cache = {}
        for lab, base, aug in pairs:
            for cs in (base, aug):
                if tuple(cs) not in cache:
                    X = f[cs].values; mu = X[tr].mean(0); sd = X[tr].std(0); sd[sd == 0] = 1; X = (X - mu) / sd
                    if target == "M2":
                        cache[tuple(cs)] = LinearRegression().fit(X[tr], y[tr]).predict(X[te])
                    else:
                        cache[tuple(cs)] = LogisticRegression(C=1e4, max_iter=3000).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
            yt = y[te]; pb, pa = cache[tuple(base)], cache[tuple(aug)]
            if target == "M2":
                lb, la = (yt - pb) ** 2, (yt - pa) ** 2
            else:
                pb, pa = np.clip(pb, 1e-12, 1 - 1e-12), np.clip(pa, 1e-12, 1 - 1e-12)
                lb = -(yt * np.log(pb) + (1 - yt) * np.log(1 - pb)); la = -(yt * np.log(pa) + (1 - yt) * np.log(1 - pa))
            dd = la - lb
            bm = L.block_boot_mean(dd, max(2 * H, bps), 2000, seed=zlib.crc32(f"{NAME}|{H}|{target}|{lab}".encode()))
            lo, hi = np.percentile(bm, [2.5, 97.5])
            rows.append(dict(H=H, target=target, comparison=lab, n_train=int(tr.sum()), n_test=int(te.sum()),
                             rel_pct=100 * dd.mean() / lb.mean(), mean_d=dd.mean(), ci_lo=lo, ci_hi=hi))
            P(f"H={H:<2} {target} {lab:<28} n_test {te.sum():>5}  rel {100 * dd.mean() / lb.mean():+.3f}%  mean d {dd.mean():+.3e}"
              f"  CI [{lo:+.3e}, {hi:+.3e}]")
    df = pd.DataFrame(rows)
    g = df[(df.H == H) & (df.target == "M2")]
    b = g[g.comparison.str.startswith("B")].iloc[0]; c = g[g.comparison.str.startswith("C")].iloc[0]
    m1 = df[(df.H == H) & (df.target == "M1") & df.comparison.str.startswith("B")].iloc[0]
    verdict[H] = dict(R1=bool(b.mean_d < 0 and b.ci_hi < 0), R2=bool(not c.ci_hi < 0), R3=bool(m1.mean_d < 0))
    P(f"H={H}: R1 {verdict[H]['R1']}  R2 {verdict[H]['R2']}  R3 {verdict[H]['R3']}")
r1 = [verdict[H]["R1"] for H in (5, 20)]; r2 = [verdict[H]["R2"] for H in (5, 20)]
v = "CONFIRMED" if all(r1) and all(r2) else ("PARTIAL" if sum(r1) == 1 else "NOT CONFIRMED")
P(f"VERDICT: {v}")
pd.DataFrame(rows).to_csv(f"{L.OUT}/t7_confirm.csv", index=False)
open(f"{L.OUT}/t7_confirm.txt", "w").write("\n".join(txt) + "\n")
