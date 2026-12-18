"""T6: 2-state Markov switching (switching mean and variance) fitted on the first half; filtered probabilities OOS."""
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t6_markov.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def ewma(x2, lam, init):
    s = np.empty(len(x2))
    v = init
    for i, x in enumerate(x2):
        v = lam * v + (1 - lam) * x
        s[i] = v
    return s


rows = []
btc = K.add_returns(K.load_1h("BTC"))
btc_d = np.log(btc["close"].groupby(btc.index.date).last()).diff().dropna()
sets = [("BTC", "1d", btc_d.values), ("NQ", "1h", K.add_returns(K.load_1h("NQ"))["r"].values),
        ("ES", "1h", K.add_returns(K.load_1h("ES"))["r"].values)]
for s, tf, r in sets:
    n = len(r)
    t0 = n // 2
    y = r / r[:t0].std()
    mod_tr = MarkovRegression(y[:t0], k_regimes=2, trend="c", switching_variance=True)
    best = None
    for seed in range(2):
        try:
            np.random.seed(seed)
            res = mod_tr.fit(search_reps=20, disp=False)
            if best is None or res.llf > best.llf:
                best = res
        except Exception as ex:
            P("fit fail", ex)
    res = best
    pr = res.params
    names = mod_tr.param_names
    pd_ = dict(zip(names, pr))
    s2 = np.array([pd_["sigma2[0]"], pd_["sigma2[1]"]])
    hi = int(np.argmax(s2))
    lo = 1 - hi
    p00, p10 = pd_["p[0->0]"], pd_["p[1->0]"]
    Pm = np.array([[p00, 1 - p00], [p10, 1 - p10]])   # Pm[i, j] = P(s_t = j | s_{t-1} = i)
    dur = 1 / (1 - np.diag(Pm))
    # filtered probabilities on full sample with fixed params (causal: P(s_t | y_<=t))
    mod_full = MarkovRegression(y, k_regimes=2, trend="c", switching_variance=True)
    fr = mod_full.filter(pr)
    fp = np.asarray(fr.filtered_marginal_probabilities)
    if fp.ndim == 2 and fp.shape[0] == 2:
        fp = fp.T
    phi_ = fp[:, hi]
    # 1-step variance forecast: sum_j P(s_{t+1}=j | t) * (sigma_j^2 + mu_j^2) - (sum P mu)^2
    mu = np.array([pd_["const[0]"], pd_["const[1]"]])
    pred = fp @ Pm
    m1 = pred @ mu
    v_ms = pred @ (s2 + mu ** 2) - m1 ** 2
    y2 = y ** 2
    # EWMA lambda fitted on training (1-step QLIKE)
    lams = [0.8, 0.85, 0.9, 0.92, 0.94, 0.95, 0.96, 0.97, 0.98, 0.99]
    tgt = np.r_[y2[1:], np.nan]
    best_l, best_q = None, np.inf
    for lam in lams:
        e = ewma(y2, lam, y2[:50].mean())
        q = np.nanmean(np.log(e[50:t0 - 1]) + tgt[50:t0 - 1] / e[50:t0 - 1])
        if q < best_q:
            best_q, best_l = q, lam
    e = ewma(y2, best_l, y2[:50].mean())
    o = np.arange(t0, n - 1)
    q_ms = np.log(v_ms[o]) + tgt[o] / v_ms[o]
    q_e = np.log(e[o]) + tgt[o] / e[o]
    dm = K.dm_test(q_ms, q_e, 1)
    # percentile of EWMA variance within trailing 500 bars
    pct = pd.Series(e).rolling(500).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True).values
    ok = o[np.isfinite(pct[o])]
    corr = np.corrcoef(phi_[ok], pct[ok])[0, 1]
    corr_lv = np.corrcoef(phi_[o], np.log(e[o]))[0, 1]
    lab = (phi_[o] > 0.5).astype(int)
    sw = np.sum(np.abs(np.diff(lab)))
    P(f"{s} {tf}: n={n}; sigma2 low/high = {s2[lo]:.3f}/{s2[hi]:.3f} (ratio {s2[hi] / s2[lo]:.1f}); "
      f"mu low/high = {mu[lo]:+.4f}/{mu[hi]:+.4f}; P(stay) low/high = {Pm[lo, lo]:.4f}/{Pm[hi, hi]:.4f}; "
      f"expected duration low/high = {dur[lo]:.1f}/{dur[hi]:.1f} bars")
    P(f"   OOS: corr(P_high filtered, EWMA-var percentile[500]) = {corr:.3f}; corr(P_high, log EWMA var) = {corr_lv:.3f}; "
      f"label switches per 100 bars = {100 * sw / len(o):.2f}; share in high state = {lab.mean():.2f}")
    P(f"   OOS 1-step QLIKE: MS {q_ms.mean():.4f} vs EWMA(lambda={best_l}) {q_e.mean():.4f}; DM t (MS - EWMA) = {dm[1]:.2f}")
    rows.append(dict(set=s, tf=tf, n=n, s2_ratio=s2[hi] / s2[lo], p_stay_lo=Pm[lo, lo], p_stay_hi=Pm[hi, hi],
                     dur_lo=dur[lo], dur_hi=dur[hi], mu_lo=mu[lo], mu_hi=mu[hi], corr_pct=corr, corr_logvar=corr_lv,
                     switches_per100=100 * sw / len(o), qlike_ms=q_ms.mean(), qlike_ewma=q_e.mean(), dm_t=dm[1],
                     lam=best_l))
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t6_markov.csv", index=False)
P(df.round(4).to_string(index=False))
P("\nP17 corr >= 0.6:", (df.corr_pct >= 0.6).sum(), "of", len(df), "; MS not better than EWMA (DM t > -2):",
  (df.dm_t > -2).sum(), "of", len(df))
out.close()
