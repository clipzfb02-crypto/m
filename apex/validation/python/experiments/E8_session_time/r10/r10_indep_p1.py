"""R10 independent re-implementation (no E8 code) of one Part 1 cell family: NQL, 15m decision bars, H = 60, level types
PD, NYAM, LON, SW. Reach edge = y - p0 with p0 from IS bars in (3-h ET block x lvr tercile) strata.
Writes per-type IS/OOS mean edge and n, to compare with out/p1_reach_stats.csv (group NQL, tf 15, H 60)."""
import os as _os
OUTR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "out", "r10")
_os.makedirs(OUTR, exist_ok=True)
import math, numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
H, TF = 60, 15
d = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv", usecols=[0, 1, 2, 3, 4, 5])
d.columns = ["ts", "o", "h", "l", "c", "v"]
d["et"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
d = d.drop_duplicates("et").sort_values("et").reset_index(drop=True)
d["u"] = d.et.dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
d["tday"] = (d.et + pd.Timedelta(hours=6)).dt.normalize()
d["m"] = d.et.dt.hour * 60 + d.et.dt.minute
# jump guard (same rule as pre-registered A.1: open gap > 8 robust sigma at a continuous step -> bad)
g = np.log(d.o / d.c.shift()).values; oc = np.log(d.c / d.o).values
sig = 1.4826 * np.nanmedian(np.abs(oc[oc != 0]))
gap = np.r_[0, np.diff(d.u.values).astype("timedelta64[m]").astype(float)]
d["bad"] = (np.abs(np.nan_to_num(g)) > 8 * sig) & (gap < 30)
um = d.u.values.astype("datetime64[m]").astype(np.int64)      # 1m open, UTC minutes
# ---- 15m bars (clock-aligned in ET == 18:00 alignment)
d["k"] = d.et.dt.floor("15min")
B = d.groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), bad=("bad", "max"),
                       tday=("tday", "first"), u0=("u", "first")).reset_index()
B["uo"] = B.k.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
B["uo"] = B.uo.fillna(B.u0)
bo = B.uo.values.astype("datetime64[m]").astype(np.int64); bc = bo + TF
n = len(B)
h, l, c = B.h.values, B.l.values, B.c.values
def wilder(N):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc))); tr[0] = h[0] - l[0]
    a = np.full(n, np.nan); a[N - 1] = tr[:N].mean()
    for i in range(N, n): a[i] = a[i - 1] + (tr[i] - a[i - 1]) / N
    return a
a14, a100 = wilder(14), wilder(100)
badc = np.r_[0, np.cumsum(B.bad.values.astype(int))]
i = np.arange(n)
valid = (i >= 150) & (i + H < n) & (badc[np.minimum(i + H, n - 1) + 1] - badc[i] == 0) & np.isfinite(a100)
days = np.array(sorted(B.tday.unique())); nis = int(round(0.6 * len(days))); oos0 = days[nis]
emb = days[nis:nis + int(math.ceil(H * TF / 1440)) + 1]
t_oos0 = bo[np.searchsorted(B.tday.values, oos0)]
IS = (B.tday.values < oos0) & (bc[np.minimum(i + H, n - 1)] <= t_oos0)
OOS = (B.tday.values >= oos0) & ~np.isin(B.tday.values, emb)
# forward excursions
fh = np.full(n, np.nan); fl = np.full(n, np.nan)
for t in range(n - H):
    fh[t] = h[t + 1:t + H + 1].max(); fl[t] = l[t + 1:t + H + 1].min()
uu, ud = (fh - c) / a14, (c - fl) / a14
lvr = np.log(a14 / a100)
cut = np.nanpercentile(lvr[valid & IS], [100 / 3, 200 / 3])
strat = (B.k.dt.hour.values // 3) * 3 + np.digitize(lvr, cut)
tab = {s: (np.sort(uu[valid & IS & (strat == s)]), np.sort(ud[valid & IS & (strat == s)])) for s in range(24)}
dec_of_min = np.searchsorted(bo, um, "right") - 1               # decision bar containing each 1m bar
H1, L1 = d.h.values, d.l.values
def first_tt(price, side, j0, jmax):
    seg = H1[j0:jmax] if side > 0 else L1[j0:jmax]
    hit = seg > price if side > 0 else seg < price
    return j0 + int(np.argmax(hit)) if hit.any() else None
inst = []   # (type, side, price, avail_min, e_lo, e_hi)
tdays = np.array(sorted(d.tday.unique()))
grp = d.groupby("tday")
dec_td = B.tday.values
def rng_of(td):
    lo = np.searchsorted(dec_td, td, "left"); hi = np.searchsorted(dec_td, td, "right") - 1
    return lo, hi
for ti, td in enumerate(tdays[:-1]):
    nxt = tdays[ti + 1]
    x = grp.get_group(td)
    # PD
    if len(x) >= 0.6 * 1380:
        lo, hi = rng_of(nxt)
        if hi >= lo:
            av = int(um[x.index[-1]]) + 1
            inst += [("PD", 1, x.h.max(), av, lo, hi), ("PD", -1, x.l.min(), av, lo, hi)]
    for typ, s, e in (("NYAM", 570, 720), ("LON", 120, 300)):
        y = x[(x.m >= s) & (x.m < e)]
        if len(y) >= 0.6 * (e - s):
            nom = pd.Timestamp(y.et.iloc[-1]).normalize() + pd.Timedelta(minutes=e)
            nomu = int(pd.DatetimeIndex([nom]).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
                       .values.astype("datetime64[m]").astype(np.int64)[0])
            av = max(int(um[y.index[-1]]) + 1, nomu)
            lo, _ = rng_of(td); _, hi = rng_of(nxt)
            inst += [(typ, 1, y.h.max(), av, lo, hi), (typ, -1, y.l.min(), av, lo, hi)]
# swings: strict 5/5 on 15m, avail = close of bar p+5, life 500 bars
for p in range(5, n - 5):
    if badc[p + 6] - badc[p - 5] > 0: continue
    if all(h[p] > h[p - k] and h[p] > h[p + k] for k in range(1, 6)):
        inst.append(("SW", 1, h[p], int(bc[p + 5]), p + 5, min(p + 500, n - 1)))
    if all(l[p] < l[p - k] and l[p] < l[p + k] for k in range(1, 6)):
        inst.append(("SW", -1, l[p], int(bc[p + 5]), p + 5, min(p + 500, n - 1)))
print("instances", len(inst), flush=True)
ev = []
for typ, side, px, av, elo, ehi in inst:
    a_idx = int(np.searchsorted(bc, av, "left"))
    lo = max(elo, a_idx)
    if lo > ehi: continue
    j0 = int(np.searchsorted(um, av, "left"))
    jmax = int(np.searchsorted(um, bc[min(ehi + H, n - 1)], "left"))
    f = first_tt(px, side, j0, jmax)
    fdec = dec_of_min[f] if f is not None else 10 ** 9
    for t in range(lo, min(ehi, fdec - 1) + 1):
        if not valid[t] or not (IS[t] or OOS[t]): continue
        dd = side * (px - c[t]) / a14[t]
        if dd < 0.25 or dd > 6: continue
        arr = tab[strat[t]][0 if side > 0 else 1]
        p0 = 1 - np.searchsorted(arr, dd, "right") / len(arr) if len(arr) else np.nan
        ev.append((typ, side, t, "IS" if IS[t] else "OOS", int(fdec <= t + H), p0))
E = pd.DataFrame(ev, columns=["type", "side", "t", "split", "y", "p0"])
E["edge"] = E.y - E.p0
res = E.groupby(["type", "split"]).agg(n=("edge", "size"), y=("y", "mean"), p0=("p0", "mean"), edge=("edge", "mean"))
res["edge"] *= 100
print(res.round(4).to_string())
E.to_parquet(OUTR + "/indep_p1_events.parquet")
open(OUTR + "/indep_p1.txt", "w").write(res.round(4).to_string() + "\n")
