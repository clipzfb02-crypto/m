"""T5: structural breaks in volatility: ICSS (IT and kappa-2), BIC least-squares segmentation (Bai-Perron style),
Chow at the pre-specified midpoint (HAC), and null calibration on no-break AR(1) log-RV paths."""
import warnings
import numpy as np
import pandas as pd
import ruptures as rpt
import statsmodels.api as sm
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t5_breaks.txt", "w")
rng = np.random.default_rng(55)


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def it_stat(e, kappa2=False):
    """Inclan-Tiao centred CUSUM of squares; kappa-2 version per Sanso-Arago-Carrion (Bartlett long-run variance of e^2)."""
    e = np.asarray(e, float)
    T = len(e)
    a2 = e ** 2
    C = np.cumsum(a2)
    k = np.arange(1, T + 1)
    if not kappa2:
        D = C / C[-1] - k / T
        stat = np.sqrt(T / 2) * np.abs(D)
    else:
        s2 = a2.mean()
        u = a2 - s2
        m = int(4 * (T / 100) ** 0.25)
        w = u @ u / T
        for j in range(1, m + 1):
            w += 2 * (1 - j / (m + 1)) * (u[j:] @ u[:-j]) / T
        G = (C - k / T * C[-1]) / np.sqrt(T * max(w, 1e-300))
        stat = np.abs(G)
    i = int(np.argmax(stat))
    return stat[i], i


def icss(e, kappa2=False, crit=1.358, minseg=50):
    """Simplified ICSS: recursive binary segmentation with the IT (or kappa-2) statistic at 5% (crit 1.358)."""
    cps = []

    def rec(lo, hi):
        if hi - lo < 2 * minseg:
            return
        st, i = it_stat(e[lo:hi], kappa2)
        if st > crit and minseg <= i <= hi - lo - minseg:
            cps.append(lo + i)
            rec(lo, lo + i)
            rec(lo + i, hi)
    rec(0, len(e))
    return sorted(cps)


def bic_segment(x, minsize=20, maxbk=8, jump=1):
    """Global least-squares segmentation of the mean (dynamic programming), number of breaks by BIC
    (Gaussian, mean shifts; penalty (m+1+m) ln T counts segment means and break dates)."""
    T = len(x)
    algo = rpt.Dynp(model="l2", min_size=minsize, jump=jump).fit(x.reshape(-1, 1))
    best = None
    for m in range(0, maxbk + 1):
        if m == 0:
            bk = [T]
        else:
            try:
                bk = algo.predict(n_bkps=m)
            except Exception:
                break
        rss = 0.0
        s = 0
        for e_ in bk:
            seg = x[s:e_]
            rss += np.sum((seg - seg.mean()) ** 2)
            s = e_
        bic = T * np.log(rss / T) + (2 * m + 1) * np.log(T)
        if best is None or bic < best[0]:
            best = (bic, m, bk[:-1])
    return best[1], best[2]


P("=== T5 structural breaks in volatility ===")
rows = []
for s in K.SYM_1H:
    rv = K.daily_rv(s)
    x = np.log(rv.values)
    dates = rv.index
    T = len(x)
    # AR(1) persistence of log RV
    ar = sm.OLS(x[1:], sm.add_constant(x[:-1])).fit()
    phi, c0 = ar.params[1], ar.params[0]
    sig = np.std(ar.resid)
    JMP = 5 if s == "BTC" else 1
    m_bic, bks = bic_segment(x, minsize=20, jump=JMP)
    seg_means = []
    st = 0
    for e_ in list(bks) + [T]:
        seg_means.append(np.exp(x[st:e_].mean()))
        st = e_
    # Chow at the pre-specified midpoint (mean shift), HAC
    dmy = (np.arange(T) >= T // 2).astype(float)
    ch = sm.OLS(x, sm.add_constant(dmy)).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
    chi = sm.OLS(x, sm.add_constant(dmy)).fit()
    # ICSS on hourly returns (demeaned)
    d = K.add_returns(K.load_1h(s))
    e = d["r"].values - d["r"].values.mean()
    cp_it = icss(e, kappa2=False)
    cp_k2 = icss(e, kappa2=True)
    P(f"{s}: days={T}, log-RV AR(1) phi={phi:.3f}; BIC breaks={m_bic} at "
      f"{[str(dates[b]) for b in bks]}; segment mean RV ratios (max/min)={max(seg_means) / min(seg_means):.2f}")
    P(f"   Chow@midpoint: shift={ch.params[1]:+.3f} log-units, HAC t={ch.tvalues[1]:.2f} (classical t={chi.tvalues[1]:.2f})")
    P(f"   ICSS on {len(e)} hourly returns: IT change points={len(cp_it)}, kappa-2 change points={len(cp_k2)}")
    # null calibration: AR(1) with fitted phi, no breaks, same length
    nsim = 500 if s != "BTC" else 50
    hits, cnt_it, cnt_k2 = 0, 0, 0
    for _ in range(nsim):
        z = np.empty(T)
        z[0] = c0 / (1 - phi) + rng.standard_normal() * sig / np.sqrt(1 - phi ** 2)
        for t in range(1, T):
            z[t] = c0 + phi * z[t - 1] + sig * rng.standard_normal()
        mb, _ = bic_segment(z, minsize=20, jump=JMP)
        hits += mb >= 1
    P(f"   null (AR(1) phi={phi:.3f}, no breaks, {nsim} paths): BIC finds >=1 break in {hits / nsim:.1%} of paths")
    # null for ICSS: GARCH-type returns without breaks (simulate from fitted IGARCH-ish params not needed): use
    # stationary GARCH(1,1) alpha=0.08 beta=0.9 (common daily-type values) of the same length for the hourly test
    nsim2 = 100
    w_, a_, b_ = 0.02, 0.08, 0.90
    fi, fk = 0, 0
    n_e = min(len(e), 6000)
    for _ in range(nsim2):
        h = w_ / (1 - a_ - b_)
        ee = np.empty(n_e)
        for t in range(n_e):
            ee[t] = np.sqrt(h) * rng.standard_t(5) / np.sqrt(5 / 3)
            h = w_ + a_ * ee[t] ** 2 + b_ * h
        fi += len(icss(ee, False)) > 0
        fk += len(icss(ee, True)) > 0
    P(f"   null for ICSS (stationary GARCH(1,1) a=0.08 b=0.90 t5, n={n_e}, {nsim2} paths): IT false-detection "
      f"{fi / nsim2:.0%}, kappa-2 false-detection {fk / nsim2:.0%}")
    rows.append(dict(sym=s, days=T, phi=phi, bic_breaks=m_bic, null_bic_rate=hits / nsim, chow_t_hac=ch.tvalues[1],
                     chow_t_cls=chi.tvalues[1], icss_it=len(cp_it), icss_k2=len(cp_k2),
                     null_it=fi / nsim2, null_k2=fk / nsim2,
                     breaks=";".join(str(dates[b]) for b in bks)))
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t5_breaks.csv", index=False)
P(df.round(3).to_string(index=False))
P("\nP16a BIC >=1 break:", (df.bic_breaks >= 1).sum(), "of", len(df))
P("P16b null rate > 20%:", (df.null_bic_rate > 0.2).sum(), "of", len(df))
P("P16c kappa-2 fewer than IT:", (df.icss_k2 < df.icss_it).sum(), "of", len(df))
out.close()
