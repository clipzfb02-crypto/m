"""T7: hour-of-day and weekday seasonality in r and |r| (HAC Wald), profile stability across halves."""
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t7_season.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def wald_dummies(y, cat, lag):
    """Regress y on a full set of category dummies minus one (+const); HAC Wald test that all dummy coefs are 0."""
    D = pd.get_dummies(pd.Series(cat), drop_first=True).astype(float)
    X = sm.add_constant(D.values)
    m = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
    k = D.shape[1]
    R = np.zeros((k, k + 1))
    R[:, 1:] = np.eye(k)
    w = m.wald_test(R, scalar=True)
    return float(w.statistic), float(w.pvalue), k


rows = []
for s in K.SYM_1H:
    d = K.add_returns(K.load_1h(s))
    r = d["r"].values * 100
    a = np.abs(r)
    if s == "BTC":
        hr = d.index.hour
        wd = d.index.dayofweek
    else:
        ny = K.ny_time(d.index)
        hr = ny.hour
        wd = (ny + pd.Timedelta(hours=6)).dayofweek   # CME day convention
    n = len(r)
    h1, h2 = slice(0, n // 2), slice(n // 2, n)
    res = dict(sym=s, n=n)
    for nm, y in [("r", r), ("absr", a)]:
        st, p, k = wald_dummies(y, hr, 24)
        res[f"{nm}_hour_W"], res[f"{nm}_hour_p"], res["k_hour"] = st, p, k
        st, p, k = wald_dummies(y, wd, 24)
        res[f"{nm}_wday_W"], res[f"{nm}_wday_p"] = st, p
        p1 = pd.Series(y[h1]).groupby(np.asarray(hr[h1])).mean()
        p2 = pd.Series(y[h2]).groupby(np.asarray(hr[h2])).mean()
        j = pd.concat([p1, p2], axis=1, join="inner")
        res[f"{nm}_hour_halfcorr"] = np.corrcoef(j.iloc[:, 0], j.iloc[:, 1])[0, 1]
        w1 = pd.Series(y[h1]).groupby(np.asarray(wd[h1])).mean()
        w2 = pd.Series(y[h2]).groupby(np.asarray(wd[h2])).mean()
        jw = pd.concat([w1, w2], axis=1, join="inner")
        res[f"{nm}_wday_halfcorr"] = np.corrcoef(jw.iloc[:, 0], jw.iloc[:, 1])[0, 1]
    prof = pd.Series(a).groupby(np.asarray(hr)).mean()
    res["absr_peak_hour"] = int(prof.idxmax())
    res["absr_max_min_ratio"] = prof.max() / prof.min()
    rows.append(res)
    P(s, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items() if k != "sym"})
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t7_season.csv", index=False)
pd.set_option("display.width", 250)
P(df.round(4).to_string(index=False))
P("\nP18 |r| hour Wald p<0.001 & halfcorr>0.8:", ((df.absr_hour_p < 0.001) & (df.absr_hour_halfcorr > 0.8)).sum(),
  "of", len(df))
P("    r hour halfcorr < 0.3:", (df.r_hour_halfcorr < 0.3).sum(), "of", len(df),
  "; r hour Wald p<0.05:", (df.r_hour_p < 0.05).sum())
out.close()
