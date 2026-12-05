"""R10 (re-run, 2026-12-01): independent pure-Python trade engine written from the A.4 / A.6 text, run on a stratified
random sample of events of EVERY setup and baseline, all 18 pooled datasets, both splits and all 12 variants
(k = 0/1/2 x structural/2R target x H = 24/12). The first R10 pass re-simulated TC_RETEST 1h only; E16's own test sampled
2,386 trades. Only the data loader (OHLC, calendar flatten flag) is shared with E16; the 16:00 ET flatten flag of EX_ORB,
the confirmation rule, fills, exits and costs are recomputed here.

Compared per (event, variant): status (traded / unconfirmed / invalid fill / flatten before entry / no data), exit bar,
gross R, net R at BASE cost and net R at STRESS cost."""
import numpy as np
import pandas as pd

from r10_common import FAMS, OUT, SET, BAS, VARS
import e16data  # noqa: E402

OKS, UNCONF, INVALID, FLAT, NODATA = 0, 1, 2, 3, 4
PER_SETUP = 6          # events per setup, per dataset and split
rng = np.random.default_rng(20261201)


def engine(o, h, l, c, flat, rth, use_rth, t, d, I, T, k, H, tick):
    n = len(c)
    stopped = (lambda b: l[b] <= I) if d == 1 else (lambda b: h[b] >= I)
    reached = (lambda b: h[b] >= T + tick) if d == 1 else (lambda b: l[b] <= T - tick)   # limit fill needs a trade-through
    closes_beyond = (lambda b: c[b] > c[t]) if d == 1 else (lambda b: c[b] < c[t])
    endflag = lambda b: bool(flat[b]) or (use_rth and bool(rth[b]))   # noqa: E731
    # A.6 confirmation: each of the next k bars closes beyond C_t without touching I or T; no flatten point before entry
    for j in range(1, k + 1):
        b = t + j
        if b >= n:
            return NODATA, None
        if endflag(b - 1):
            return FLAT, None
        if stopped(b) or reached(b) or not closes_beyond(b):
            return UNCONF, None
    e = t + k + 1
    if e >= n:
        return NODATA, None
    if endflag(e - 1):
        return FLAT, None
    ent = o[e]
    if d * (ent - I) <= 0 or d * (T - ent) <= 0:      # open already at/beyond I or T
        return INVALID, None
    b = e
    while True:
        if b >= n:
            return OKS, (n - 1, ent, c[n - 1])
        if b > e:                                       # gap exits at the open (not possible on the entry bar)
            if d * (o[b] - I) <= 0:
                return OKS, (b, ent, o[b])
            if d * (o[b] - T) >= 0:
                return OKS, (b, ent, o[b])
        if stopped(b):                                  # stop first if both on one bar (conservative)
            return OKS, (b, ent, I)
        if reached(b):
            return OKS, (b, ent, T)
        if b == e + H - 1 or endflag(b):
            return OKS, (b, ent, c[b])
        b += 1


rows = []
for fam, dss in FAMS.items():
    for ds in dss:
        df, meta = e16data.load(ds)
        o, h, l, c = (df[x].values.astype(float) for x in ("open", "high", "low", "close"))
        flat = df.flat_before.values.astype(bool)
        mins = (df.ts.dt.hour * 60 + df.ts.dt.minute).values
        step = {"5m": 5, "15m": 15, "1h": 60}[meta["tf"]]
        rth = (mins + step >= 960) & (mins < 960)
        tick = float(meta["tick"])
        for suf in ("", "_TEST"):
            E = pd.read_pickle(f"{OUT}/events_{ds}{suf}.pkl")
            pick = []
            for s, g in E.groupby("setup_name"):
                pick.append(g.sample(min(PER_SETUP, len(g)), random_state=int(rng.integers(1 << 31))))
            P = pd.concat(pick)
            for r in P.itertuples(index=False):
                rd = r._asdict()
                for v in VARS:
                    k = int(v[1]); tg, H = v.split("_")[1], int(v.split("_")[2])
                    Tv = rd["T"] if tg == "S" else rd["T2R"]
                    st, res = engine(o, h, l, c, flat, rth, rd["setup_name"] == "EX_ORB", int(rd["t"]), int(rd["dir"]),
                                     float(rd["I"]), float(Tv), k, H, tick)
                    row = dict(ds=ds, split="test" if suf else "dev", setup=rd["setup_name"], v=v, st_r10=st,
                               st_e16=int(rd[f"st_{v}"]))
                    if st == OKS:
                        x, ent, px = res
                        g_ = rd["dir"] * (px - ent)
                        cb = meta["cost_rt"] * ent if meta["pct"] else meta["cost_rt"]
                        cs = meta["cost_rt_stress"] * ent if meta["pct"] else meta["cost_rt_stress"]
                        row.update(x_r10=x, gR_r10=g_ / rd["S"], nR_r10=(g_ - cb) / rd["S"], sR_r10=(g_ - cs) / rd["S"])
                    row.update(x_e16=rd[f"x_{v}"], gR_e16=rd[f"gR_{v}"], nR_e16=rd[f"nR_{v}"], sR_e16=rd[f"sR_{v}"])
                    rows.append(row)
        print(f"{ds}: done", flush=True)
R = pd.DataFrame(rows)
both = (R.st_r10 == OKS) & (R.st_e16 == OKS)
print(f"RESIM: {R[['ds', 'split', 'setup']].drop_duplicates().shape[0]} dataset x split x setup strata; "
      f"{len(R) // len(VARS)} events x {len(VARS)} variants = {len(R)} simulations; setups covered "
      f"{sorted(set(R.setup) & set(SET)).__len__()}/20, baselines {sorted(set(R.setup) & set(BAS))}")
print(f"status agreement {int((R.st_r10 == R.st_e16).sum())}/{len(R)}; traded by both {int(both.sum())}")
print("status cross-tab (rows R10, cols E16):\n" + pd.crosstab(R.st_r10, R.st_e16).to_string())
for col in ("x", "gR", "nR", "sR"):
    dlt = np.abs(R.loc[both, f"{col}_r10"].astype(float) - R.loc[both, f"{col}_e16"].astype(float))
    print(f"max |{col} R10 - E16| on traded {dlt.max():.3g}; > 1e-9: {int((dlt > 1e-9).sum())}")
print("per variant traded / mismatches:", {v: (int(both[R.v == v].sum()),
      int(((R.st_r10 != R.st_e16) & (R.v == v)).sum())) for v in VARS})
bad = R[(R.st_r10 != R.st_e16) | (both & (np.abs(R.gR_r10.astype(float) - R.gR_e16.astype(float)) > 1e-9))]
if len(bad):
    print("first mismatches:\n" + bad.head(10).to_string())
