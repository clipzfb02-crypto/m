"""R10 independent re-implementation of H3a (no E8 code): NQL 1m -> (date x minute) arrays; 20-min windows every 5 min
01:00-15:55 ET; pool = prior 60 min; z = near distance / sqrt(day Parkinson level x in-year minute clock); logistic in
(1, z, z^2, sqrt z, ln(z+0.05)) by statsmodels; residual at 09:20-09:40 starts; day-cluster SE.
Also: (a) the same with a TWO-SIDED z (near and far) to check the C.5 claim, (b) a day-block bootstrap CI."""
import os as _os
OUTR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "out", "r10")
_os.makedirs(OUTR, exist_ok=True)
import numpy as np, pandas as pd, statsmodels.api as sm
SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
d = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv", usecols=[0, 1, 2, 3, 4, 5])
d.columns = ["ts", "o", "h", "l", "c", "v"]
d["et"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
d = d.drop_duplicates("et")
d["date"] = d.et.dt.normalize(); d["m"] = d.et.dt.hour * 60 + d.et.dt.minute
dates = np.array(sorted(d.date.unique()))
di = np.searchsorted(dates, d.date.values)
nd = len(dates)
def arr(col):
    a = np.full((nd, 1440), np.nan); a[di, d.m.values] = d[col].values.astype(float); return a
O, Hh, Ll = arr("o"), arr("h"), arr("l")
cnt = np.isfinite(O).sum(1)
lr2 = np.log(Hh / Ll) ** 2
lvl = np.nanmean(lr2, 1)                       # same-day Parkinson level (as pre-registered: lookahead inside the null)
X = lr2 / lvl[:, None]
years = pd.DatetimeIndex(dates).year.values
rows = []
for s in range(60, 960, 5):
    pre_h = np.nanmax(Hh[:, s - 60:s], 1); pre_l = np.nanmin(Ll[:, s - 60:s], 1)
    npre = np.isfinite(O[:, s - 60:s]).sum(1); nwin = np.isfinite(O[:, s:s + 20]).sum(1)
    w = O[:, s:s + 20]
    first = np.where(np.isfinite(w).any(1), w[np.arange(nd), np.argmax(np.isfinite(w), 1)], np.nan)
    wh = np.nanmax(Hh[:, s:s + 20], 1); wl = np.nanmin(Ll[:, s:s + 20], 1)
    ok = (cnt >= 900) & (npre >= 50) & (nwin >= 16) & (pre_l < first) & (first < pre_h)
    for k in np.flatnonzero(ok):
        rows.append((k, s, first[k], pre_h[k], pre_l[k], int(wh[k] > pre_h[k] or wl[k] < pre_l[k])))
R = pd.DataFrame(rows, columns=["k", "s", "o", "ph", "pl", "y"])
R["year"] = years[R.k]; R["near"] = np.minimum(R.ph - R.o, R.o - R.pl); R["far"] = np.maximum(R.ph - R.o, R.o - R.pl)
print("windows", len(R), "dates", R.k.nunique())
def clstat(sub):
    g = sub.groupby("k").res.agg(["sum", "count"]); m = g["sum"].sum() / g["count"].sum()
    se = np.sqrt(((g["sum"] - m * g["count"]) ** 2).sum()) / g["count"].sum()
    return 100 * m, 100 * se, len(sub), len(g)
def F(z): return np.c_[np.ones(len(z)), z, z ** 2, np.sqrt(z), np.log(z + 0.05)]
out = []
rng = np.random.default_rng(0)
for yr in (2023, 2024, 2025):
    Ry = R[R.year == yr].copy()
    sel = years == yr
    clk = np.nanmean(X[sel], 0)                         # in-year minute clock
    clk = np.where(np.isfinite(clk), clk, np.nanmean(clk))
    wc = np.array([clk[s:s + 20].sum() for s in Ry.s])
    V = lvl[Ry.k] * wc * Ry.o.values ** 2 / (4 * np.log(2))
    zn = Ry.near.values / np.sqrt(V); zf = Ry.far.values / np.sqrt(V)
    for lab, Xd in (("near-only (pre-registered)", F(zn)), ("near+far", np.c_[F(zn), F(zf)[:, 1:]])):
        fit = sm.Logit(Ry.y.values, Xd).fit(disp=0, maxiter=200)
        Ry["res"] = Ry.y - fit.predict(Xd)
        cash = Ry[(Ry.s >= 560) & (Ry.s <= 580)]
        m, se, n, nd_ = clstat(cash)
        # day-block bootstrap (5 consecutive trading dates) of the cash-window mean residual
        g = cash.groupby("k").res.agg(["sum", "count"]).sort_index()
        S, C = g["sum"].values, g["count"].values; nn = len(S); L = 5
        st = rng.integers(0, nn - L + 1, (2000, -(-nn // L)))
        idx = (st[:, :, None] + np.arange(L)).reshape(2000, -1)[:, :nn]
        bm = 100 * S[idx].sum(1) / C[idx].sum(1)
        out.append(f"H3a indep NQL {yr} [{lab}]: resid {m:+.2f} pp, cluster CI [{m-1.96*se:+.2f}, {m+1.96*se:+.2f}], "
                   f"5-day block-bootstrap CI [{np.percentile(bm,2.5):+.2f}, {np.percentile(bm,97.5):+.2f}]; n={n} days={nd_}; "
                   f"obs {cash.y.mean():.3f}")
print("\n".join(out))
open(OUTR + "/indep_h3a.txt", "w").write("\n".join(out) + "\n")
