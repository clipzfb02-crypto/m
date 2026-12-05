"""T5 (run 2): structural breaks in volatility.
Pre-registered procedures (PREREG.md T5), unchanged:
  (i)  Inclan-Tiao ICSS on hourly returns, IT and kappa-2 (Sanso-Arago-Carrion) statistics, 5% crit 1.358;
  (ii) Bai-Perron-style global least-squares segmentation of mean log daily RV (min segment 20 days, <= 8 breaks,
       number of breaks by BIC);
  (iii) Chow mean-shift test at the pre-specified sample midpoint with HAC SE;
  (iv) null calibration on no-break AR(1) log-RV paths with the fitted persistence (500 paths; BTC 200).
Run 1 (t5_breaks_run1.py, output out/t5_breaks_run1_partial.txt) used ruptures.Dynp inside the null loop and was cut
off by the session limit after NQ, ES and part of YM. Run 2 replaces Dynp by an equivalent O(1)-cost dynamic programme
(cumulative sums) and checks that it returns the same break dates as ruptures.Dynp on every real series.
Added after pre-registration (labelled as such in the report, no prediction attached):
  (v)  OLS-CUSUM (Ploberger-Kraemer) on the log-RV mean, with its own AR(1) null rejection rate;
  (vi) kappa-2 sensitivity with a wider Bartlett bandwidth m = floor(sqrt(T)) on the same GARCH null.
"""
import warnings
import numpy as np
import pandas as pd
import ruptures as rpt
import statsmodels.api as sm
from scipy.signal import lfilter
from statsmodels.stats.diagnostic import breaks_cusumolsresid
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t5_breaks.txt", "w")
rng = np.random.default_rng(55)


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def it_stat(e, kappa2=False, bw="default"):
    e = np.asarray(e, float)
    T = len(e)
    a2 = e ** 2
    C = np.cumsum(a2)
    k = np.arange(1, T + 1)
    if not kappa2:
        stat = np.sqrt(T / 2) * np.abs(C / C[-1] - k / T)
    else:
        u = a2 - a2.mean()
        m = int(4 * (T / 100) ** 0.25) if bw == "default" else int(np.sqrt(T))
        w = u @ u / T
        for j in range(1, m + 1):
            w += 2 * (1 - j / (m + 1)) * (u[j:] @ u[:-j]) / T
        stat = np.abs((C - k / T * C[-1]) / np.sqrt(T * max(w, 1e-300)))
    i = int(np.argmax(stat))
    return stat[i], i


def icss(e, kappa2=False, crit=1.358, minseg=50, bw="default"):
    cps = []

    def rec(lo, hi):
        if hi - lo < 2 * minseg:
            return
        st, i = it_stat(e[lo:hi], kappa2, bw)
        if st > crit and minseg <= i <= hi - lo - minseg:
            cps.append(lo + i)
            rec(lo, lo + i)
            rec(lo + i, hi)
    rec(0, len(e))
    return sorted(cps)


def dp_segment(x, minsize=20, maxbk=8, jump=1):
    """Exact least-squares segmentation of the mean for m = 0..maxbk breaks (breakpoints on multiples of `jump`,
    every segment >= minsize). Returns {m: (rss, [break indices])}. Segment cost via cumulative sums (O(1))."""
    x = np.asarray(x, float)
    T = len(x)
    S1 = np.r_[0.0, np.cumsum(x)]
    S2 = np.r_[0.0, np.cumsum(x * x)]
    pts = np.r_[np.arange(0, T, jump), T]
    pts = np.unique(pts)
    Pn = len(pts)

    def cost(i, j):          # i, j arrays of positions (indices into x), segment x[i:j]
        L = j - i
        return S2[j] - S2[i] - (S1[j] - S1[i]) ** 2 / np.maximum(L, 1)
    INF = np.inf
    best = np.full((maxbk + 1, Pn), INF)
    arg = np.full((maxbk + 1, Pn), -1, dtype=int)
    best[0] = np.where(pts >= minsize, cost(np.zeros(Pn, int), pts), INF)
    best[0][0] = INF
    for m in range(1, maxbk + 1):
        for jj in range(1, Pn):
            j = pts[jj]
            ii = np.arange(1, jj)
            ok = (pts[ii] >= minsize * m) & (j - pts[ii] >= minsize)
            if not ok.any():
                continue
            ii = ii[ok]
            c = best[m - 1][ii] + cost(pts[ii], np.full(len(ii), j))
            k = int(np.argmin(c))
            best[m][jj], arg[m][jj] = c[k], ii[k]
    res = {}
    for m in range(0, maxbk + 1):
        if not np.isfinite(best[m][Pn - 1]):
            break
        bks, jj = [], Pn - 1
        for mm in range(m, 0, -1):
            jj = arg[mm][jj]
            bks.append(int(pts[jj]))
        res[m] = (best[m][Pn - 1], sorted(bks))
    return res


def bic_choose(x, res):
    T = len(x)
    bics = {m: T * np.log(rss / T) + (2 * m + 1) * np.log(T) for m, (rss, _) in res.items()}
    m = min(bics, key=bics.get)
    return m, res[m][1]


def ruptures_bks(x, m, minsize, jump):
    if m == 0:
        return []
    return rpt.Dynp(model="l2", min_size=minsize, jump=jump).fit(x.reshape(-1, 1)).predict(n_bkps=m)[:-1]


def ar1_paths(T, c0, phi, sig, nsim):
    z0 = c0 / (1 - phi) + rng.standard_normal(nsim) * sig / np.sqrt(1 - phi ** 2)
    eps = rng.standard_normal((nsim, T)) * sig
    eps[:, 0] = z0 - c0 / (1 - phi)          # deviation form: d_t = phi d_{t-1} + eps_t
    d = lfilter([1.0], [1.0, -phi], eps, axis=1)
    return d + c0 / (1 - phi)


def garch_path(n, w_=0.02, a_=0.08, b_=0.90, nu=5):
    h = w_ / (1 - a_ - b_)
    z = rng.standard_t(nu, n) / np.sqrt(nu / (nu - 2))
    ee = np.empty(n)
    for t in range(n):
        ee[t] = np.sqrt(h) * z[t]
        h = w_ + a_ * ee[t] ** 2 + b_ * h
    return ee


P("=== T5 (run 2) structural breaks in volatility ===")
# ICSS null (independent of the series): stationary GARCH(1,1) a=0.08 b=0.90, t5, n=6000, 200 paths
NG = 200
fi = fk = fkw = 0
cnt = {"IT": [], "k2": [], "k2w": []}
for _ in range(NG):
    ee = garch_path(6000)
    a_, b_, c_ = icss(ee, False), icss(ee, True), icss(ee, True, bw="wide")
    cnt["IT"].append(len(a_)); cnt["k2"].append(len(b_)); cnt["k2w"].append(len(c_))
null_icss = {k: (np.mean(np.array(v) > 0), np.mean(v)) for k, v in cnt.items()}
P(f"ICSS null: stationary GARCH(1,1) a=0.08 b=0.90 (persistence 0.98) t5, n=6000, {NG} paths, nominal 5%:")
for k, (rate, mean_cp) in null_icss.items():
    P(f"   {k:4s}: share of paths with >=1 change point {rate:.1%}; mean number of change points {mean_cp:.2f}")
# iid null for the kappa-2 statistic (size check of my implementation)
fk_iid = np.mean([len(icss(rng.standard_t(5, 6000) / np.sqrt(5 / 3), True)) > 0 for _ in range(200)])
fi_iid = np.mean([len(icss(rng.standard_normal(6000), False)) > 0 for _ in range(200)])
P(f"   implementation size check, iid data, 200 paths: IT on Gaussian {fi_iid:.1%}; kappa-2 on t5 {fk_iid:.1%}")

rows = []
for s in K.SYM_1H:
    rv = K.daily_rv(s)
    x = np.log(rv.values)
    dates = rv.index
    T = len(x)
    ar = sm.OLS(x[1:], sm.add_constant(x[:-1])).fit()
    phi, c0 = ar.params[1], ar.params[0]
    sig = np.std(ar.resid)
    JMP = 5 if s == "BTC" else 1
    res = dp_segment(x, 20, 8, JMP)
    m_bic, bks = bic_choose(x, res)
    rp = ruptures_bks(x, m_bic, 20, JMP)
    same = list(rp) == list(bks)
    segm = []
    st = 0
    for e_ in list(bks) + [T]:
        segm.append(np.exp(x[st:e_].mean()))
        st = e_
    dmy = (np.arange(T) >= T // 2).astype(float)
    ch = sm.OLS(x, sm.add_constant(dmy)).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
    chi = sm.OLS(x, sm.add_constant(dmy)).fit()
    cus_stat, cus_p, _ = breaks_cusumolsresid(x - x.mean(), ddof=1)
    d = K.add_returns(K.load_1h(s))
    e = d["r"].values - d["r"].values.mean()
    cp_it, cp_k2, cp_k2w = icss(e, False), icss(e, True), icss(e, True, bw="wide")
    P(f"\n{s}: days={T} ({dates[0]} to {dates[-1]}), log-RV AR(1) phi={phi:.3f}")
    P(f"   BIC segmentation: {m_bic} breaks at {[str(dates[b]) for b in bks]}; ruptures.Dynp identical: {same}; "
      f"segment mean RV max/min = {max(segm) / min(segm):.2f}")
    P(f"   Chow at midpoint {dates[T // 2]}: shift={ch.params[1]:+.3f} log units, HAC t={ch.tvalues[1]:.2f} "
      f"(classical t={chi.tvalues[1]:.2f})")
    P(f"   OLS-CUSUM on log RV (added): sup stat={cus_stat:.3f}, iid p={cus_p:.4f}")
    P(f"   ICSS on {len(e)} hourly returns: IT {len(cp_it)} change points; kappa-2 {len(cp_k2)}; kappa-2 wide-bw "
      f"{len(cp_k2w)}")
    nsim = 500 if s != "BTC" else 200
    Z = ar1_paths(T, c0, phi, sig, nsim)
    hits, cus_rej = 0, 0
    nb = []
    for z in Z:
        mb, _ = bic_choose(z, dp_segment(z, 20, 8, JMP))
        hits += mb >= 1
        nb.append(mb)
        cus_rej += breaks_cusumolsresid(z - z.mean(), ddof=1)[1] < 0.05
    P(f"   null AR(1) phi={phi:.3f}, no breaks, {nsim} paths: BIC finds >=1 break in {hits / nsim:.1%} "
      f"(mean {np.mean(nb):.2f} breaks; share >= observed {m_bic}: {np.mean(np.array(nb) >= m_bic):.1%}); "
      f"OLS-CUSUM rejects at 5% in {cus_rej / nsim:.1%}")
    rows.append(dict(sym=s, days=T, phi=phi, bic_breaks=m_bic, same_as_ruptures=same,
                     null_bic_rate=hits / nsim, null_share_ge_obs=float(np.mean(np.array(nb) >= m_bic)),
                     chow_t_hac=ch.tvalues[1], chow_t_cls=chi.tvalues[1], cusum_p=cus_p,
                     null_cusum_rej=cus_rej / nsim, icss_it=len(cp_it), icss_k2=len(cp_k2), icss_k2w=len(cp_k2w),
                     segratio=max(segm) / min(segm), breaks=";".join(str(dates[b]) for b in bks)))
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t5_breaks.csv", index=False)
pd.set_option("display.width", 250)
P("\n" + df.drop(columns=["breaks"]).round(3).to_string(index=False))
P("\nP16a BIC >=1 break:", int((df.bic_breaks >= 1).sum()), "of", len(df))
P("P16b null BIC false-break rate > 20%:", int((df.null_bic_rate > 0.2).sum()), "of", len(df))
P("P16c kappa-2 fewer change points than IT:", int((df.icss_k2 < df.icss_it).sum()), "of", len(df))
out.close()
