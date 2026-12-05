"""R10 independent re-implementation (no E8 code imported) of H2b, H2d (London) and H2c (London, Tokyo) on NQL.
Raw CSV -> ET bar-open minutes (label - 1 min, verified: 18:01 first label, 17:00 last, 09:31 volume spike)."""
import os as _os
OUTR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "out", "r10")
_os.makedirs(OUTR, exist_ok=True)
import numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
d = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv", usecols=[0, 1, 2, 3, 4, 5])
d.columns = ["ts", "o", "h", "l", "c", "v"]
d["et"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
d = d.drop_duplicates("et").sort_values("et").reset_index(drop=True)
d["date"] = d.et.dt.normalize()
d["m"] = d.et.dt.hour * 60 + d.et.dt.minute
out = []
# ---- H2b: NY AM [09:30,12:00) truth vs A1 on 1h clock-aligned bars (bars opening 10:00, 11:00)
am = d[(d.m >= 570) & (d.m < 720)]
g = am.groupby("date").agg(hi=("h", "max"), lo=("l", "min"), n=("h", "size"))
g = g[g.n >= 0.6 * 150]
# A1: 1h bars whose open is in [09:30,12:00) -> 10:00 and 11:00 bars = minutes [600,720)
a1 = d[(d.m >= 600) & (d.m < 720)].groupby("date").agg(ahi=("h", "max"), alo=("l", "min"))
j = g.join(a1, how="left")
wrong = (j.ahi.isna()) | (j.ahi != j.hi) | (j.alo != j.lo)
k, n = int(wrong.sum()), len(j)
from statsmodels.stats.proportion import proportion_confint as pc
lo, hi = pc(k, n, method="wilson")
err = np.r_[(j.hi - j.ahi)[j.ahi != j.hi].values, (j.alo - j.lo)[j.alo != j.lo].values]
fr = np.r_[((j.hi - j.ahi) / (j.hi - j.lo))[j.ahi != j.hi].values, ((j.alo - j.lo) / (j.hi - j.lo))[j.alo != j.lo].values]
out.append(f"H2b indep: NY AM 1h A1 wrong on {k}/{n} = {100*k/n:.1f}% (Wilson [{100*lo:.1f}, {100*hi:.1f}]); "
           f"wrong high {100*(j.ahi!=j.hi).mean():.1f}% low {100*(j.alo!=j.lo).mean():.1f}%; median |err| {np.median(err)/0.25:.0f} ticks; "
           f"mean err/range {100*np.mean(fr):.1f}%")
# ---- DST classes per ET date (evaluated at 12:00 UTC of that date, as E8 does)
dates = pd.DatetimeIndex(sorted(d.date.unique()))
def isdst(dates, tz):
    x = (dates + pd.Timedelta(hours=12)).tz_localize("UTC").tz_convert(tz)
    return np.array([bool(t.dst()) for t in x])
us, uk = isdst(dates, "America/New_York"), isdst(dates, "Europe/London")
cls = pd.Series(np.where(us == uk, "aligned", np.where(us & ~uk, "mismatch", "rev")), index=dates)
usd = pd.Series(us, index=dates)
# ---- H2d London: LON_ET [02,05) ET vs LON_UK [07,10) London (same date)
lon_et = d[(d.m >= 120) & (d.m < 300)].groupby("date").agg(hi=("h", "max"), lo=("l", "min"), n=("h", "size"))
lon_et = lon_et[lon_et.n >= 108]
d["utc"] = d.et.dt.tz_localize("America/New_York").dt.tz_convert("UTC")
lt = d.utc.dt.tz_convert("Europe/London")
d["lm"] = lt.dt.hour * 60 + lt.dt.minute
d["ldate"] = lt.dt.tz_localize(None).dt.normalize()
lon_uk = d[(d.lm >= 420) & (d.lm < 600)].groupby("ldate").agg(hi=("h", "max"), lo=("l", "min"), n=("h", "size"))
lon_uk = lon_uk[lon_uk.n >= 108]
jj = lon_et.join(lon_uk, rsuffix="_uk", how="inner")
jj["cls"] = cls.reindex(jj.index).values
for c_ in ("aligned", "mismatch"):
    s = jj[jj.cls == c_]
    diff = (s.hi != s.hi_uk) | (s.lo != s.lo_uk)
    out.append(f"H2d indep London {c_}: n={len(s)} differ {100*diff.mean():.1f}%")
# ---- H2c: per-day log volume step
d2 = d[d.v > 0].copy()
d2["tday"] = (d2.et + pd.Timedelta(hours=6)).dt.normalize()
d2["nv"] = d2.v / d2.groupby("tday").v.transform("mean")
P = d2.pivot_table(index="date", columns="m", values="nv", aggfunc="sum").reindex(columns=range(1440))
A = P.values
def step(T, w=15):
    a, b = A[:, T:T + w], A[:, T - w:T]
    na, nb = np.isfinite(a).sum(1), np.isfinite(b).sum(1)
    ok = (na >= 9) & (nb >= 9)
    return np.where(ok, np.log((np.nanmean(a, 1) + 1e-6) / (np.nanmean(b, 1) + 1e-6)), np.nan)
cl = cls.reindex(P.index).values
ud = usd.reindex(P.index).values.astype(bool)
wk = (P.index - pd.to_timedelta(P.index.dayofweek, unit="D")).values
rng = np.random.default_rng(1)
def clusterboot(x, g1, g0, B=4000):
    ok = np.isfinite(x)
    parts = []
    for g in (g1 & ok, g0 & ok):
        w = wk[g]; v = x[g]
        u = np.unique(w)
        parts.append([v[w == k] for k in u])
    est = np.concatenate(parts[0]).mean() - np.concatenate(parts[1]).mean()
    bs = np.empty(B)
    for b in range(B):
        m = []
        for p in parts:
            pick = rng.integers(0, len(p), len(p))
            m.append(np.concatenate([p[i] for i in pick]).mean())
        bs[b] = m[0] - m[1]
    return est, np.percentile(bs, [2.5, 97.5]), len(parts[0]), len(parts[1]), int((g1 & ok).sum()), int((g0 & ok).sum())
x = step(240) - step(180)
e, ci, k1, k0, n1, n0 = clusterboot(x, cl == "mismatch", cl == "aligned")
out.append(f"H2c indep London step(04)-step(03), mismatch-aligned: {e:+.3f} week-cluster [{ci[0]:+.3f},{ci[1]:+.3f}] days {n1} vs {n0}, weeks {k1} vs {k0}")
# mirror: step(03) alone and step(04) alone
for T, lab in ((180, "03:00"), (240, "04:00")):
    s_ = step(T); e2, ci2, *_ = clusterboot(s_, cl == "mismatch", cl == "aligned")
    out.append(f"    step({lab}) alone, mismatch-aligned: {e2:+.3f} [{ci2[0]:+.3f},{ci2[1]:+.3f}]")
x = step(1200) - step(1140)
e, ci, k1, k0, n1, n0 = clusterboot(x, ud, ~ud)
out.append(f"H2c indep Tokyo step(20)-step(19), US daylight-standard: {e:+.3f} week-cluster [{ci[0]:+.3f},{ci[1]:+.3f}] days {n1} vs {n0}, weeks {k1} vs {k0}")
# Seasonality confound check for Tokyo: restrict to the months adjacent to the US switches (Mar/Apr and Oct/Nov/Dec)
mo = P.index.month.values
near = np.isin(mo, [2, 3, 4, 10, 11, 12])
e, ci, *_ , n1, n0 = clusterboot(x, ud & near, (~ud) & near)
out.append(f"    Tokyo, only Feb-Apr and Oct-Dec dates: {e:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}] days {n1} vs {n0}")
# AU-DST confound: under US daylight, split by Sydney DST (both DST: ASX opens 19:00 EDT; AU standard: 20:00 EDT with Tokyo)
au = pd.Series(isdst(dates, "Australia/Sydney"), index=dates).reindex(P.index).values.astype(bool)
e, ci, *_, n1, n0 = clusterboot(x, ud & ~au, ~ud)
out.append(f"    Tokyo, US daylight & AU standard (ASX co-opens with Tokyo) minus US standard: {e:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}] days {n1} vs {n0}")
e, ci, *_, n1, n0 = clusterboot(x, ud & au, ~ud)
out.append(f"    Tokyo, US daylight & AU DST (ASX opens 19:00 EDT, Tokyo alone at 20:00) minus US standard: {e:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}] days {n1} vs {n0}")
print("\n".join(out))
open(OUTR + "/indep_p2.txt", "w").write("\n".join(out) + "\n")
