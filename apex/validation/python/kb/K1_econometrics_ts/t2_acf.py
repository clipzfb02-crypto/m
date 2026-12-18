"""T2: ACF of r and |r| (robust SE), Ljung-Box vs robust portmanteau, deseasonalised |r|, AR/ARMA OOS forecasting."""
import warnings
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.ar_model import AutoReg, ar_select_order
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import pacf
import kbdata as K

import sys
warnings.filterwarnings("ignore")
# Optional resume mode: python t2_acf.py SYM:tf,SYM:tf ... runs only those series and writes t2_acf_part.txt/csv
ONLY = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None
TAG = ("_part_" + "_".join(sorted(x.replace(":", "") for x in ONLY))) if ONLY else ""
out = open(f"{K.OUT}/t2_acf{TAG}.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def acf_robust(x, lags):
    x = np.asarray(x, float) - np.mean(x)
    den = x @ x
    res = {}
    for k in lags:
        a, b = x[k:], x[:-k]
        rho = (a @ b) / den
        se = np.sqrt(np.sum(a * a * b * b)) / den
        res[k] = (rho, se)
    return res


def oos_ar(r, refit, maxlag=10):
    n = len(r)
    t0 = n // 2
    f_ar = np.full(n, np.nan)
    f_arma = np.full(n, np.nan)
    plist = []
    for T in range(t0, n, refit):
        tr = r[:T]
        sel = ar_select_order(tr, maxlag=maxlag, ic="aic", trend="c")
        p = max(sel.ar_lags) if sel.ar_lags else 0
        plist.append(p)
        end = min(T + refit, n)
        if p == 0:
            f_ar[T:end] = tr.mean()
        else:
            m = AutoReg(tr, lags=p, trend="c").fit()
            c, ph = m.params[0], m.params[1:]
            for t in range(T, end):
                f_ar[t] = c + ph @ r[t - 1::-1][:p] if t - p >= 0 else np.nan
        am = ARIMA(tr, order=(1, 0, 1), trend="c").fit()
        mu, phi, th = am.params[0], am.params[1], am.params[2]
        # innovations recursion with fixed params through the block (causal)
        e_prev = 0.0
        # warm the innovation from the last 200 training obs
        for t in range(max(1, T - 200), T):
            e_prev = (r[t] - mu) - phi * (r[t - 1] - mu) - th * e_prev
        for t in range(T, end):
            f_arma[t] = mu + phi * (r[t - 1] - mu) + th * e_prev
            e_prev = r[t] - f_arma[t]
    s = slice(t0, n)
    y = r[s]
    r2_ar = 1 - np.sum((y - f_ar[s]) ** 2) / np.sum(y ** 2)
    r2_arma = 1 - np.sum((y - f_arma[s]) ** 2) / np.sum(y ** 2)
    dm_ar = K.dm_test((y - f_ar[s]) ** 2, y ** 2, 1)
    dm_arma = K.dm_test((y - f_arma[s]) ** 2, y ** 2, 1)
    return r2_ar, r2_arma, dm_ar[1], dm_arma[1], plist


lags = list(range(1, 21))
rows = []
want = [(s, "1h") for s in K.SYM_1H] + [(s, "5m") for s in K.SYM_5M]
if ONLY:
    want = [w for w in want if f"{w[0]}:{w[1]}" in ONLY]
datasets = ((s, tf, K.add_returns(K.load_1h(s) if tf == "1h" else K.load_5m(s, with_rv=False))) for s, tf in want)
for s, tf, d in datasets:
    r = d["r"].values
    a = np.abs(r)
    dl = [23, 24] if tf == "1h" else [276, 288]
    ar = acf_robust(r, lags + dl)
    aa = acf_robust(a, lags + dl)
    lb = acorr_ljungbox(r, lags=[10, 20])
    qstar = {m: sum((ar[k][0] / ar[k][1]) ** 2 for k in range(1, m + 1)) for m in (10, 20)}
    lba = acorr_ljungbox(a, lags=[10, 20])
    nsig_iid = sum(abs(ar[k][0]) * np.sqrt(len(r)) > 1.96 for k in lags)
    nsig_rob = sum(abs(ar[k][0] / ar[k][1]) > 1.96 for k in lags)
    abs_pos_sig = sum((aa[k][0] > 0) and (aa[k][0] / aa[k][1] > 2) for k in range(1, 11))
    pac = pacf(r, nlags=5)
    row = dict(sym=s, tf=tf, n=len(r), rho1=ar[1][0], rho1_se=ar[1][1], rho1_iidse=1 / np.sqrt(len(r)),
               rho2=ar[2][0], pacf1=pac[1], pacf2=pac[2],
               LB10_p=lb["lb_pvalue"].iloc[0], LB20_p=lb["lb_pvalue"].iloc[1],
               Qrob10_p=1 - stats.chi2.cdf(qstar[10], 10), Qrob20_p=1 - stats.chi2.cdf(qstar[20], 20),
               nsig_iid=nsig_iid, nsig_rob=nsig_rob,
               arho1=aa[1][0], arho5=aa[5][0], arho10=aa[10][0], arho20=aa[20][0],
               arho_d1=aa[dl[0]][0], arho_d2=aa[dl[1]][0], abs_pos_sig_1to10=abs_pos_sig,
               LBabs20_p=lba["lb_pvalue"].iloc[1])
    # deseasonalised |r| ACF at the daily lag (5m: 30-min NY buckets estimated on first half, ACF on second half)
    if tf == "5m":
        n = len(r)
        b = K.tod_bucket(d.index, 30)
        h1 = slice(0, n // 2)
        prof = pd.Series(a[h1]).groupby(np.asarray(b[h1])).mean()
        prof = prof / a[h1].mean()
        fac = pd.Series(np.asarray(b)).map(prof).fillna(1.0).values
        a2 = a[n // 2:]
        ad2 = (a / fac)[n // 2:]
        r_raw = acf_robust(a2, [1, 12, 288])
        r_ds = acf_robust(ad2, [1, 12, 288])
        row.update(h2_arho288_raw=r_raw[288][0], h2_arho288_ds=r_ds[288][0],
                   h2_arho12_raw=r_raw[12][0], h2_arho12_ds=r_ds[12][0])
    refit = 5000 if s == "BTC" else (500 if tf == "1h" else 1000)
    r2a, r2m, dma, dmm, pl = oos_ar(r, refit)
    row.update(oosR2_AR=r2a, oosR2_ARMA=r2m, DM_t_AR=dma, DM_t_ARMA=dmm, AR_p=",".join(map(str, pl)))
    rows.append(row)
    P(s, tf, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items() if k not in ("sym", "tf")})

df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t2_acf{TAG}.csv", index=False)
pd.set_option("display.width", 250)
P("\n", df[["sym", "tf", "n", "rho1", "rho1_se", "rho1_iidse", "pacf1", "LB20_p", "Qrob20_p", "nsig_iid", "nsig_rob"]]
  .round(4).to_string(index=False))
P("\n", df[["sym", "tf", "arho1", "arho5", "arho10", "arho20", "arho_d1", "arho_d2", "abs_pos_sig_1to10"]]
  .round(3).to_string(index=False))
if "h2_arho288_raw" in df:
    P("\n", df[df.tf == "5m"][["sym", "h2_arho288_raw", "h2_arho288_ds", "h2_arho12_raw", "h2_arho12_ds"]]
      .round(3).to_string(index=False))
P("\n", df[["sym", "tf", "oosR2_AR", "oosR2_ARMA", "DM_t_AR", "DM_t_ARMA", "AR_p"]].round(5).to_string(index=False))
P("\nP4 |rho1(r)|<0.05:", (df.rho1.abs() < 0.05).sum(), "of", len(df))
P("P5 |r| ACF k=1..10 all positive & robust t>2:", (df.abs_pos_sig_1to10 == 10).sum(), "of", len(df))
P("P6 LB20 rejects:", (df.LB20_p < 0.05).sum(), " robust Q*20 rejects:", (df.Qrob20_p < 0.05).sum())
f5 = df[df.tf == "5m"]
if len(f5):
    P("P6b deseasonalising reduces daily-lag |r| ACF:", (f5.h2_arho288_ds < f5.h2_arho288_raw).sum(), "of", len(f5))
P("P7 OOS R2 <= 0.5% AR:", (df.oosR2_AR <= 0.005).sum(), " ARMA:", (df.oosR2_ARMA <= 0.005).sum(), "of", len(df),
  "; <=0 AR:", (df.oosR2_AR <= 0).sum(), " ARMA:", (df.oosR2_ARMA <= 0).sum())
out.close()
