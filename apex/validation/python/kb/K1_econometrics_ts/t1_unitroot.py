"""T1: unit roots (ADF, KPSS, PP) on log price / returns / |returns| / log daily RV; T1b spurious regression; cointegration."""
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, kpss, coint
from arch.unitroot import PhillipsPerron
import kbdata as K

warnings.filterwarnings("ignore")
rng = np.random.default_rng(20261128)
out = open(f"{K.OUT}/t1_unitroot.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.write(s + "\n")


def tests(x, trend):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    a = adfuller(x, regression=trend, autolag="AIC")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        kp = kpss(x, regression=trend, nlags="auto")
    pp = PhillipsPerron(x, trend=trend)
    return dict(n=len(x), adf=a[0], adf_p=a[1], adf_lag=a[2], kpss=kp[0], kpss_p=kp[1], pp=pp.stat, pp_p=pp.pvalue)


rows = []
datasets = [(s, "1h", K.add_returns(K.load_1h(s))) for s in K.SYM_1H] + \
           [(s, "5m", K.add_returns(K.load_5m(s, with_rv=False))) for s in K.SYM_5M]
for s, tf, d in datasets:
    lp = np.log(d["close"].values)
    r = d["r"].values
    n = len(r)
    for part, sl in [("full", slice(0, n)), ("h1", slice(0, n // 2)), ("h2", slice(n // 2, n))]:
        for name, x, tr in [("logP_ct", lp[sl], "ct"), ("logP_c", lp[sl], "c"), ("ret", r[sl], "c"),
                            ("absret", np.abs(r[sl]), "c")]:
            t = tests(x, tr)
            t.update(sym=s, tf=tf, part=part, series=name)
            rows.append(t)
for s in K.SYM_1H:
    rv = K.daily_rv(s)
    x = np.log(rv.values)
    n = len(x)
    for part, sl in [("full", slice(0, n)), ("h1", slice(0, n // 2)), ("h2", slice(n // 2, n))]:
        t = tests(x[sl], "c")
        t.update(sym=s, tf="1d", part=part, series="logRV")
        rows.append(t)
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t1_unitroot.csv", index=False)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)
P(df[["sym", "tf", "part", "series", "n", "adf", "adf_p", "adf_lag", "kpss", "kpss_p", "pp", "pp_p"]]
  .round(4).to_string(index=False))

# prediction scoring (full sample)
f = df[df.part == "full"]
lp = f[(f.series == "logP_ct") & (f.tf != "1d")]
i1 = ((lp.adf_p > 0.05) & (lp.kpss_p < 0.05)).sum()
P("\nP1 log price I(1) pattern (ADF no reject & KPSS-ct reject):", i1, "of", len(lp))
lpc = f[(f.series == "logP_c") & (f.tf != "1d")]
P("   with KPSS level ('c'):", ((lp.adf_p.values > 0.05) & (lpc.kpss_p.values < 0.05)).sum(), "of", len(lpc))
rr = f[f.series == "ret"]
P("P2 returns ADF reject:", (rr.adf_p < 0.05).sum(), "PP reject:", (rr.pp_p < 0.05).sum(),
  "KPSS no-reject:", (rr.kpss_p >= 0.05).sum(), "of", len(rr))
ab = f[f.series == "absret"]
P("   |r|: ADF reject", (ab.adf_p < 0.05).sum(), "KPSS reject", (ab.kpss_p < 0.05).sum(), "of", len(ab))
lr = f[f.series == "logRV"]
P("P3 log daily RV ADF reject:", (lr.adf_p < 0.05).sum(), "KPSS reject:", (lr.kpss_p < 0.05).sum(), "of", len(lr))
hh = df[(df.part != "full") & (df.series == "ret")]
P("   returns halves: KPSS reject in", (hh.kpss_p < 0.05).sum(), "of", len(hh))

# T1b spurious regression (Granger-Newbold)
P("\nT1b spurious regression, independent Gaussian random walks, n=1000, 2000 sims")
nsim, n = 2000, 1000
tl, td, r2l, dwl = [], [], [], []
for _ in range(nsim):
    e1, e2 = rng.standard_normal(n), rng.standard_normal(n)
    y, x = np.cumsum(e1), np.cumsum(e2)
    X = sm.add_constant(x)
    m = sm.OLS(y, X).fit()
    tl.append(m.tvalues[1]); r2l.append(m.rsquared)
    dwl.append(np.sum(np.diff(m.resid) ** 2) / np.sum(m.resid ** 2))
    md = sm.OLS(e1, sm.add_constant(e2)).fit()
    td.append(md.tvalues[1])
tl, td = np.abs(tl), np.abs(td)
P(f"  levels: share |t|>1.96 = {np.mean(tl > 1.96):.3f}; median |t| = {np.median(tl):.2f}; median R2 = {np.median(r2l):.3f};"
  f" median DW = {np.median(dwl):.3f}")
P(f"  differences: share |t|>1.96 = {np.mean(td > 1.96):.3f}")
# with HAC on levels (does HAC fix it? it should not fully)
th = []
for _ in range(500):
    y, x = np.cumsum(rng.standard_normal(n)), np.cumsum(rng.standard_normal(n))
    m = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    th.append(abs(m.tvalues[1]))
P(f"  levels with NW-HAC(12) SE (500 sims): share |t|>1.96 = {np.mean(np.array(th) > 1.96):.3f}")

# Engle-Granger cointegration on CME 1h log prices
P("\nEngle-Granger cointegration (log prices, 1h, common timestamps); levels OLS R2 and DW; returns beta (HAC)")
px = {s: np.log(K.load_1h(s)["close"]) for s in ["NQ", "ES", "YM", "RTY"]}
for a, b in [("NQ", "ES"), ("YM", "ES"), ("RTY", "ES")]:
    j = pd.concat([px[a], px[b]], axis=1, join="inner").dropna()
    j.columns = [a, b]
    n = len(j)
    for part, sl in [("full", slice(0, n)), ("h1", slice(0, n // 2)), ("h2", slice(n // 2, n))]:
        y, x = j[a].values[sl], j[b].values[sl]
        st, p, _ = coint(y, x, trend="c", autolag="AIC")
        m = sm.OLS(y, sm.add_constant(x)).fit()
        dw = np.sum(np.diff(m.resid) ** 2) / np.sum(m.resid ** 2)
        ry, rx = np.diff(y), np.diff(x)
        mr = sm.OLS(ry, sm.add_constant(rx)).fit(cov_type="HAC", cov_kwds={"maxlags": 24})
        P(f"  {a}~{b} {part}: n={len(y)} EG stat={st:.3f} p={p:.3f}; levels beta={m.params[1]:.3f} R2={m.rsquared:.3f} "
          f"DW={dw:.4f}; returns beta={mr.params[1]:.3f} (HAC t={mr.tvalues[1]:.1f}) R2={mr.rsquared:.3f}")
out.close()
