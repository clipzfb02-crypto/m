"""T3d (POST-HOC, exploratory; written 2026-11-30 after the T3 in-sample fits were seen, NOT pre-registered).

Question: the pre-registered P8 failed because 1h GARCH(1,1) fits sit on the integrated boundary (alpha+beta = 1).
Two candidate causes from the literature are checked descriptively on real data:
  (a) deterministic intraday periodicity (Andersen & Bollerslev 1997): fit on returns divided by an hour-of-day
      profile estimated on the FIRST HALF only (New York hour for CME, UTC hour for BTC);
  (b) shifts in the volatility level across a long sample (Lamoureux & Lastrapes 1990): fit BTC 1h separately per
      calendar year (each fit sees only its own year).
In-sample, full-sample (or full-year) fits; Student-t; constant mean; returns scaled to unit SD of the fitting block's
first half. Persistence = alpha + beta. No forecasting claim is made from this script.
"""
import warnings
import numpy as np
import pandas as pd
from arch import arch_model
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t3d_persistence.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def fit(y):
    r = arch_model(y, mean="Constant", vol="GARCH", p=1, q=1, dist="t").fit(disp="off", options={"maxiter": 500})
    p = r.params
    return dict(alpha=p["alpha[1]"], beta=p["beta[1]"], pers=p["alpha[1]"] + p["beta[1]"], nu=p["nu"],
                conv=int(r.convergence_flag), n=len(y))


def hour_key(idx, sym):
    return np.asarray(idx.hour if sym == "BTC" else K.ny_time(idx).hour)


def deseason(r, key):
    """Divide returns by sqrt of the first-half hour-of-day mean of r^2 (normalised to mean 1); causal in the
    sense that the profile uses only the first half of the block."""
    n = len(r)
    h1 = slice(0, n // 2)
    prof = pd.Series(r[h1] ** 2).groupby(key[h1]).mean() / np.mean(r[h1] ** 2)
    fac = pd.Series(key).map(prof).fillna(1.0).clip(lower=0.05).values
    return r / np.sqrt(fac), float(prof.max() / prof.min())


rows = []
P("=== T3d (post-hoc) GARCH(1,1)-t persistence: raw vs hour-of-day deseasonalised; BTC by calendar year ===")
for s in ["NQ", "ES", "YM", "RTY", "CL", "BTC"]:
    d = K.add_returns(K.load_1h(s))
    r = d["r"].values
    key = hour_key(d.index, s)
    sd = r[: len(r) // 2].std()
    a = fit(r / sd)
    rd, ratio = deseason(r, key)
    b = fit(rd / rd[: len(rd) // 2].std())
    rows.append(dict(set=s, block="full", kind="raw", **a))
    rows.append(dict(set=s, block="full", kind="deseas", **b))
    P(f"{s} 1h full n={a['n']}: raw alpha={a['alpha']:.3f} beta={a['beta']:.3f} pers={a['pers']:.4f} nu={a['nu']:.2f} | "
      f"deseas alpha={b['alpha']:.3f} beta={b['beta']:.3f} pers={b['pers']:.4f} nu={b['nu']:.2f} "
      f"(hour profile max/min of mean r^2 = {ratio:.1f})")
    if s == "BTC":
        years = d.index.year
        for yv in sorted(set(years)):
            m = years == yv
            if m.sum() < 4000:
                continue
            ry = r[m]
            ky = key[m]
            a = fit(ry / ry[: len(ry) // 2].std())
            rdy, _ = deseason(ry, ky)
            b = fit(rdy / rdy[: len(rdy) // 2].std())
            rows.append(dict(set=s, block=str(yv), kind="raw", **a))
            rows.append(dict(set=s, block=str(yv), kind="deseas", **b))
            P(f"   BTC {yv} n={a['n']}: raw alpha={a['alpha']:.3f} beta={a['beta']:.3f} pers={a['pers']:.4f} | "
              f"deseas alpha={b['alpha']:.3f} beta={b['beta']:.3f} pers={b['pers']:.4f}")
df = pd.DataFrame(rows)
df.to_csv(f"{K.OUT}/t3d_persistence.csv", index=False)
cme = df[(df.set != "BTC")]
P("\nCME 1h: raw pers range", f"{cme[cme.kind == 'raw'].pers.min():.4f}-{cme[cme.kind == 'raw'].pers.max():.4f};",
  "deseas pers range", f"{cme[cme.kind == 'deseas'].pers.min():.4f}-{cme[cme.kind == 'deseas'].pers.max():.4f};",
  "deseas pers < 0.999 in", int((cme[cme.kind == 'deseas'].pers < 0.999).sum()), "of", int((cme.kind == 'deseas').sum()))
by = df[(df.set == "BTC") & (df.block != "full")]
if len(by):
    P("BTC per-year raw pers: median", f"{by[by.kind == 'raw'].pers.median():.4f}", "range",
      f"{by[by.kind == 'raw'].pers.min():.4f}-{by[by.kind == 'raw'].pers.max():.4f}; < 0.999 in",
      int((by[by.kind == 'raw'].pers < 0.999).sum()), "of", int((by.kind == 'raw').sum()))
out.close()
