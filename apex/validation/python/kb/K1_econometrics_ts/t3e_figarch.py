"""T3e (POST-HOC, exploratory; written 2026-11-30 after T3d showed that deseasonalising does NOT remove the
integrated GARCH(1,1) fit on 1h data). Not pre-registered.

Question: is the alpha+beta ~ 1 boundary a single-component model trying to fit long memory in volatility
(Ding, Granger & Engle 1993)? Descriptive check: on hour-of-day-deseasonalised 1h returns (first-half profile),
compare in-sample AIC of GARCH(1,1)-t with FIGARCH(1,d,1)-t (fractional integration d) and HARCH-t with lags
1, 24, 120 (hour, day, week). A clearly better AIC for the long-memory forms, with 0 < d < 1, is consistent with the
long-memory explanation; it does not prove it.
BTC uses its last 20,000 hourly bars (2022-09 onward) to keep the FIGARCH fit tractable.
"""
import warnings
import numpy as np
import pandas as pd
from arch import arch_model
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t3e_figarch.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def deseason(r, key):
    n = len(r)
    h1 = slice(0, n // 2)
    prof = pd.Series(r[h1] ** 2).groupby(key[h1]).mean() / np.mean(r[h1] ** 2)
    fac = pd.Series(key).map(prof).fillna(1.0).clip(lower=0.05).values
    return r / np.sqrt(fac)


rows = []
P("=== T3e (post-hoc) deseasonalised 1h: GARCH(1,1) vs FIGARCH(1,d,1) vs HARCH(1,24,120), Student-t ===")
for s in ["NQ", "ES", "YM", "RTY", "CL", "BTC"]:
    d = K.add_returns(K.load_1h(s))
    if s == "BTC":
        d = d.iloc[-20000:]
    r = d["r"].values
    key = np.asarray(d.index.hour if s == "BTC" else K.ny_time(d.index).hour)
    y = deseason(r, key)
    y = y / y[: len(y) // 2].std()
    g = arch_model(y, mean="Constant", vol="GARCH", p=1, q=1, dist="t").fit(disp="off", options={"maxiter": 500})
    f = arch_model(y, mean="Constant", vol="FIGARCH", p=1, q=1, dist="t").fit(disp="off", options={"maxiter": 500})
    h = arch_model(y, mean="Constant", vol="HARCH", lags=[1, 24, 120], dist="t").fit(disp="off",
                                                                                      options={"maxiter": 500})
    gp, fp = g.params, f.params
    row = dict(set=s, n=len(y), garch_pers=gp["alpha[1]"] + gp["beta[1]"], aic_garch=g.aic, aic_figarch=f.aic,
               aic_harch=h.aic, d=fp["d"], d_t=f.tvalues["d"], fig_phi=fp.get("phi", np.nan),
               fig_beta=fp.get("beta", np.nan))
    rows.append(row)
    P(f"{s} n={len(y)}: GARCH pers={row['garch_pers']:.4f} AIC={g.aic:.1f} | FIGARCH d={row['d']:.3f} (t {row['d_t']:.1f}) "
      f"AIC={f.aic:.1f} (dAIC {f.aic - g.aic:+.1f}) | HARCH(1,24,120) AIC={h.aic:.1f} (dAIC {h.aic - g.aic:+.1f})")
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t3e_figarch.csv", index=False)
P("\nFIGARCH AIC lower than GARCH in", int((df.aic_figarch < df.aic_garch).sum()), "of", len(df),
  "; 0<d<1 with |t|>2 in", int(((df.d > 0) & (df.d < 1) & (df.d_t.abs() > 2)).sum()),
  "; HARCH AIC lower than GARCH in", int((df.aic_harch < df.aic_garch).sum()))
out.close()
