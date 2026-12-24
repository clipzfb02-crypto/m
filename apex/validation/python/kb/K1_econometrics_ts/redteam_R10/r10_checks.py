"""R10 red-team checks on 16_ECONOMETRICS and 17_TIME_SERIES (K1_econometrics_ts). Written 2026-12-10 by R10.

Not a re-run of the author's tests (see rerun.py for those); these are independent checks:
  C1  re-derivations of formulas quoted in the documents (closed form vs independent numeric computation);
  C2  the Pine GARCH sketch in TIME_SERIES §5 F starts the H-step forecast from h = sigma2_t (stale by one bar);
      measure what that costs on a simulated GARCH(1,1);
  C3  the seasonality simulation (T0 item 6) used a mild 4x clock; real CME 1h hour profiles are 22-84x.
      Repeat it with the REAL NQ 1h first-half hour profile (and a 30x spike) at true persistence 0.95 and 0.99;
  C4  Holm correction of the T3c "E beats ATR14" DM tests (one-sided), which the documents report uncorrected;
  C5  T8 prefix (no-lookahead) test: features computed on a truncated history equal the full-history features;
  C6  RTY 1h logistic AUC 0.543: moving-block bootstrap CI (the document says "within noise, not tested formally").
Pre-specified before running (R10): C3 pass criterion for the author's claim "an ignored clock lowers persistence" =
median raw-fit persistence below the median deseasonalised-fit persistence in both true-persistence settings with
the real-shaped clock. C4 uses Holm over the 36 E-vs-A cells at family-wise 5 %, one-sided normal p from the DM t.
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import special, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import kbdata as K  # noqa: E402

warnings.filterwarnings("ignore")
OUT = os.path.join(HERE, "out_r10")
os.makedirs(OUT, exist_ok=True)
MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
out = open(os.path.join(OUT, f"r10_checks_{MODE}.txt"), "w")
rng = np.random.default_rng(20261210)


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def sim_garch(n, w, a, b, nu=None):
    h = w / (1 - a - b)
    e = np.empty(n)
    for t in range(n):
        z = rng.standard_normal() if nu is None else rng.standard_t(nu) / np.sqrt(nu / (nu - 2))
        e[t] = np.sqrt(h) * z
        h = w + a * e[t] ** 2 + b * h
    return e


if MODE in ("all", "c1"):
    P("=== C1 re-derivations ===")
    # local-level steady-state gain: closed form vs iterated Riccati (independent of the author's code)
    for q in (0.01, 0.1, 1.0, 10.0):
        p = 1.0
        for _ in range(10000):
            p = p - p * p / (p + 1) + q          # predicted variance / sigma_eps^2
        k_it = p / (p + 1)
        k_cf = (-q + np.sqrt(q * q + 4 * q)) / 2
        P(f"  local level q={q}: K Riccati {k_it:.6f} closed form {k_cf:.6f}; EMA length 2/K-1 = {2 / k_cf - 1:.3f}")
    # ARIMA(0,1,1) reduced form of the local level: rho1 = -1/(q+2); theta root; SES alpha = 1+theta = K
    q = 1.0
    rho1 = -1 / (q + 2)
    th = (1 - np.sqrt(1 - 4 * rho1 ** 2)) / (2 * rho1)       # invertible root of rho1*theta^2 - theta + rho1 = 0
    P(f"  ARIMA(0,1,1) q=1: rho1={rho1:.4f}, theta={th:.4f}, 1+theta={1 + th:.4f} (Kalman K 0.6180)")
    # HLN factor
    for n_, h_ in ((3000, 1), (3000, 12), (500, 30)):
        P(f"  HLN n={n_} h={h_}: {np.sqrt((n_ + 1 - 2 * h_ + h_ * (h_ - 1) / n_) / n_):.4f}")
    # OLS slope of n points = parabolic-weighted mean of the n-1 differences
    n_ = 20
    j = np.arange(1, n_)
    w = 6 * j * (n_ - j) / (n_ * (n_ ** 2 - 1))
    yv = np.cumsum(rng.standard_normal(n_))
    t_ = np.arange(n_)
    b_ols = np.polyfit(t_, yv, 1)[0]
    P(f"  OLS slope identity n=20: sum w = {w.sum():.12f}; polyfit slope {b_ols:.10f} vs sum w*dy {w @ np.diff(yv):.10f}")
    # corr(OLS slope over 20 prices, ROC20 over 20 returns) under iid returns (T8 definitions), and the atlas formula
    w20 = np.r_[0.0, w]                     # ROC20 uses one extra (oldest) return that the 20-point slope does not
    corr = (w20 @ np.ones(20)) / np.sqrt((w20 @ w20) * 20)
    atlas = np.sqrt(5 * n_ * (n_ + 1) / (6 * (n_ ** 2 + 1)))
    P(f"  corr(slope20, ROC20) with T8 windows (19 vs 20 returns) = {corr:.4f}; atlas formula (n=20) = {atlas:.4f}")
    # QLIKE floor for H=1 against one squared return with a perfect Gaussian forecast: -E ln chi2_1
    floor = -(special.digamma(0.5) + np.log(2))
    z2 = rng.standard_normal(2_000_000) ** 2
    P(f"  QLn floor -E ln chi2_1 = {floor:.4f}; simulated {np.mean(z2 - np.log(z2) - 1):.4f}")
    # Student-t(3) shocks make the floor larger (fat tails): simulated with unit-variance t3
    zt = (rng.standard_t(3, 2_000_000) / np.sqrt(3)) ** 2
    P(f"  QLn floor with unit-variance t3 shocks (simulated) = {np.mean(zt - np.log(zt) - 1):.4f}")
    # GARCH cumulative H-step variance closed form vs explicit sum
    om, al, be, s1, H = 0.05, 0.08, 0.90, 4.0, 30
    ph = al + be
    vb = om / (1 - ph)
    explicit = sum(vb + ph ** (k - 1) * (s1 - vb) for k in range(1, H + 1))
    closed = H * vb + (s1 - vb) * (1 - ph ** H) / (1 - ph)
    P(f"  GARCH V_H closed form {closed:.6f} vs explicit sum {explicit:.6f}")
    # ADF half-lives quoted
    P(f"  half-life phi=0.999: {np.log(.5) / np.log(.999):.1f} bars; phi=0.99: {np.log(.5) / np.log(.99):.1f} bars")
    P(f"  EWMA lambda 0.94: ema length {2 / 0.06 - 1:.2f}, rma length {1 / 0.06:.2f}, half-life {np.log(.5) / np.log(.94):.2f}; "
      f"Wilder 14: lambda {13 / 14:.4f}, half-life {np.log(.5) / np.log(13 / 14):.2f}")

if MODE in ("all", "c2"):
    P("\n=== C2 Pine GARCH sketch: H-step variance from h_t (stale) vs from h_{t+1} (correct) ===")
    om, al, be = 0.02, 0.08, 0.90
    n = 60000
    e = sim_garch(n, om, al, be, 5)
    h = np.empty(n)
    h[0] = om / (1 - al - be)
    for t in range(1, n):
        h[t] = om + al * e[t - 1] ** 2 + be * h[t - 1]          # sigma2_t (variance of e_t, known at t-1)
    hn = om + al * e ** 2 + be * h                              # sigma2_{t+1} (known at the close of t)
    ph = al + be
    vb = om / (1 - ph)
    for H in (1, 6, 30):
        RV = np.full(n, np.nan)
        c = np.r_[0.0, np.cumsum(e ** 2)]
        RV[: n - H] = c[H + 1: n + 1] - c[1: n - H + 1]
        stale = H * vb + (h - vb) * (1 - ph ** H) / (1 - ph)
        right = H * vb + (hn - vb) * (1 - ph ** H) / (1 - ph)
        m = np.isfinite(RV) & (RV > 0)
        q_s = np.mean(RV[m] / stale[m] - np.log(RV[m] / stale[m]) - 1)
        q_r = np.mean(RV[m] / right[m] - np.log(RV[m] / right[m]) - 1)
        d = (np.log(stale[m]) + RV[m] / stale[m]) - (np.log(right[m]) + RV[m] / right[m])
        _, tdm, _ = K.dm_test(np.log(stale[m]) + RV[m] / stale[m], np.log(right[m]) + RV[m] / right[m], H)
        P(f"  H={H:2d}: QLn stale {q_s:.4f} vs correct {q_r:.4f} (dQLIKE {d.mean():+.4f}, DM t {tdm:+.1f})")

if MODE in ("all", "c3"):
    P("\n=== C3 seasonality simulation with a realistic clock ===")
    d = K.add_returns(K.load_1h("NQ"))
    r = d["r"].values
    hr = np.asarray(K.ny_time(d.index).hour)
    h1 = slice(0, len(r) // 2)
    prof = pd.Series(r[h1] ** 2).groupby(hr[h1]).mean()
    prof = prof.reindex(range(24))
    prof = prof.fillna(prof.min())
    prof = (prof / prof.mean()).values
    P(f"  NQ 1h first-half NY-hour profile of mean r^2: max/min = {prof.max() / prof.min():.1f}")
    from arch import arch_model
    n = 24 * 250
    hh = np.arange(n) % 24
    spike30 = 1 + 29.0 * np.exp(-0.5 * ((hh - 15) / 1.5) ** 2)
    clocks = {"real NQ profile": prof[hh], "30x spike": spike30 / spike30.mean()}
    res = []
    for cname, s in clocks.items():
        for (a_, b_) in ((0.05, 0.90), (0.05, 0.94)):
            raw_p, ds_p, raw_a = [], [], []
            for _ in range(20):
                e = sim_garch(n, 0.02, a_, b_, 5) * np.sqrt(s)
                rr = arch_model(e / e.std(), mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
                ed = e / np.sqrt(s)
                rd = arch_model(ed / ed.std(), mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
                raw_p.append(rr.params["alpha[1]"] + rr.params["beta[1]"])
                raw_a.append(rr.params["alpha[1]"])
                ds_p.append(rd.params["alpha[1]"] + rd.params["beta[1]"])
            raw_p, ds_p = np.array(raw_p), np.array(ds_p)
            res.append(dict(clock=cname, true_pers=a_ + b_, raw_med=np.median(raw_p), raw_min=raw_p.min(),
                            raw_max=raw_p.max(), ds_med=np.median(ds_p), raw_alpha_med=np.median(raw_a),
                            share_raw_ge_0999=np.mean(raw_p >= 0.999)))
            P(f"  {cname:16s} true pers {a_ + b_:.2f}: raw fit pers median {np.median(raw_p):.3f} "
              f"(range {raw_p.min():.3f}-{raw_p.max():.3f}; >=0.999 in {np.mean(raw_p >= 0.999):.0%}; alpha median "
              f"{np.median(raw_a):.3f}) | deseasonalised median {np.median(ds_p):.3f}")
    R = pd.DataFrame(res)
    R.to_csv(os.path.join(OUT, "c3_clock_sim.csv"), index=False)
    real = R[R.clock == "real NQ profile"]
    P(f"  Pre-specified criterion (real-shaped clock, both settings): raw median < deseasonalised median -> "
      f"{int((real.raw_med < real.ds_med).sum())}/{len(real)}")

if MODE in ("all", "c4"):
    P("\n=== C4 Holm correction of T3c E-vs-ATR14 DM tests ===")
    df = pd.read_csv(os.path.join(os.path.dirname(HERE), "out", "t3c_vol_unit.csv"))
    e = df[df.model.str.startswith("E_")].copy()
    e["p1"] = stats.norm.cdf(e.t_vs_A)          # one-sided: E better than A (negative t)
    m = len(e)
    order = np.argsort(e.p1.values)
    padj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * e.p1.values[i]))
        padj[i] = run
    e["p_holm"] = padj
    P(f"  cells {m}; E better (dQ<0) {(e.dQ_vs_A < 0).sum()}; raw |t|>2 better {(e.t_vs_A < -2).sum()}; "
      f"Holm one-sided p<0.05 {(e.p_holm < 0.05).sum()}; raw t>2 worse {(e.t_vs_A > 2).sum()}")
    for tf, g in e.groupby("tf"):
        P(f"   {tf}: Holm-significant {(g.p_holm < 0.05).sum()}/{len(g)}")
    e[["set", "tf", "H", "dQ_vs_A", "t_vs_A", "p1", "p_holm"]].to_csv(os.path.join(OUT, "c4_t3c_holm.csv"), index=False)

if MODE in ("all", "c5"):
    P("\n=== C5 T8 prefix (no-lookahead) test on features ===")
    import importlib.util
    # import features() from t8 without running its main loop: exec only the function definitions
    src = open(os.path.join(os.path.dirname(HERE), "t8_regression.py")).read()
    head = src.split("rows, qrows, drows = [], [], []")[0].replace('out = open(f"{K.OUT}/t8_regression.txt", "w")', "out = None")
    ns = {}
    exec(compile(head, "t8_head", "exec"), ns)
    features = ns["features"]
    d = K.load_1h("NQ")
    f_full, fwd_full, _, sig_full, _ = features(d)
    worst = 0.0
    for k in (500, 1500, 3000, 4500, 6000):
        f_pre, _, _, _, _ = features(d.iloc[:k])
        a = f_full.iloc[k - 1].values
        b = f_pre.iloc[-1].values
        worst = max(worst, np.nanmax(np.abs(a - b)))
    P(f"  NQ 1h: max |feature(full history) - feature(prefix ending at t)| over 5 cut points x 14 features = {worst:.2e}")
    P(f"  target uses close[t+12] by construction (fwd = lc.shift(-12) - lc); train/test purge of 12 rows checked in code")

if MODE in ("all", "c6"):
    P("\n=== C6 RTY 1h logistic AUC: moving-block bootstrap CI ===")
    src = open(os.path.join(os.path.dirname(HERE), "t8_regression.py")).read()
    head = src.split("rows, qrows, drows = [], [], []")[0].replace('out = open(f"{K.OUT}/t8_regression.txt", "w")', "out = None")
    ns = {}
    exec(compile(head, "t8_head", "exec"), ns)
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import roc_auc_score
    H = 12
    for sym in ("RTY", "NQ"):
        d = K.load_1h(sym)
        f, fwd, y, sig, r = ns["features"](d)
        df = pd.concat([f, fwd.rename("fwd"), y.rename("y"), sig.rename("sig")], axis=1).dropna()
        n = len(df)
        ntr = int(0.6 * n)
        tr, te = df.iloc[: ntr - H], df.iloc[ntr:]
        cols = list(f.columns)
        sc = StandardScaler().fit(tr[cols].values)
        lg = LogisticRegression(C=1.0, max_iter=2000).fit(sc.transform(tr[cols].values), (tr.y.values > 0).astype(int))
        p = lg.predict_proba(sc.transform(te[cols].values))[:, 1]
        yb = (te.y.values > 0).astype(int)
        auc = roc_auc_score(yb, p)
        B, L = 2000, 4 * H
        m = len(yb)
        nb = int(np.ceil(m / L))
        bs = []
        for _ in range(B):
            starts = rng.integers(0, m - L, nb)
            idx = np.concatenate([np.arange(s, s + L) for s in starts])[:m]
            if yb[idx].min() == yb[idx].max():
                continue
            bs.append(roc_auc_score(yb[idx], p[idx]))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        P(f"  {sym} 1h: test n={m}, AUC {auc:.4f}; moving-block bootstrap (block {L} bars, {len(bs)} draws) 95% CI "
          f"[{lo:.3f}, {hi:.3f}]; share of draws <= 0.5: {np.mean(np.array(bs) <= 0.5):.3f}")
out.close()
