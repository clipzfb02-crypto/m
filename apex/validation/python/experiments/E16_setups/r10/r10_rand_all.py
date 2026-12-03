"""R10 (pass 3, 2026-12-03): independent matched-random baseline (A.5) for EVERY setup and baseline cell.

The first R10 pass rebuilt the matched random entries for TC_RETEST 1h only. The edge vs matched random is the quantity
that every A.10 gate (E1, E2, CONTEXT) rests on, so this script rebuilds it for all 59 setup cells and the 12 baseline
cells, both splits, primary variant (FAST, structural target, H = 24, BASE cost), with code that shares nothing with
e16feat / e16run / e16sim:
  - ATR14, the 500-bar percentile and the C/N/E hysteresis regime come from r10_retest.feats (written from Part A);
  - session bucket from the ET hour of the bar open (A.1); EX_ORB bucket = bars opening in [10:00, 12:00) ET (Part C.3);
  - split / purge / embargo from the A.8 text; warm-up 100 bars per segment;
  - candidate pool = same dataset, split, bucket and vol regime; 60 draws with replacement, own RNG (seed 20261203);
    the first M = 10 draws that give a valid FAST trade are kept (A.5); levels copied in ATR units;
  - own numba trade engine (A.4: next-open fill, gap exits, stop first on ties, +1 tick target, time / flatten exit,
    EX_ORB 16:00 flatten); BASE cost charged once, divided by the random bar's own planned risk.
Only the data loader (OHLC, segments, flatten flag, cost) and the stored event geometry (t, dir, S, A, D; reproduced
earlier by r10_resim / r10_retest) are taken from E16. The test split was already spent: everything here is descriptive.

Output: out/r10/r10_rand_all<tag>.pkl (per event), r10_rand_all<tag>_cells.csv and the log; compares per cell with
out/{dev,test}_setups.csv. Options: --M (matches kept, default 10 as in A.5), --R (draws, 60), --seed, --tag, --cells
(re-run only the cell statistics from the saved pickle). run_all.sh runs M = 10 and a low-noise M = 50 check."""
import numpy as np
import pandas as pd
from numba import njit

from r10_common import BAS, FAMS, OUT, R10OUT, SET, sboot
from r10_retest import feats
import e16data  # noqa: E402  (loader only)

import sys

V = "k0_S_24"
_arg = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d   # noqa: E731
M, R = _arg("--M", 10), _arg("--R", 60)                 # matches kept per event, candidate draws per event
SEED = _arg("--seed", 20261203)
TAG = _arg("--tag", "")                                 # output suffix, e.g. "_m50"


@njit(cache=True)
def sim(o, h, l, c, flat, rthf, use_rth, t, d, I, T, H, tick):
    """FAST (k = 0) trade. Returns ok, entry, exit price, hit (1 target, 0 otherwise)."""
    n = len(c)
    e = t + 1
    if e >= n or flat[t] or (use_rth and rthf[t]):
        return 0, 0.0, 0.0, 0
    ent = o[e]
    if d * (ent - I) <= 0 or d * (T - ent) <= 0:
        return 0, 0.0, 0.0, 0
    b = e
    while b < n:
        if b > e:
            if d * (o[b] - I) <= 0:
                return 1, ent, o[b], 0
            if d * (o[b] - T) >= 0:
                return 1, ent, o[b], 1
        stp = (l[b] <= I) if d == 1 else (h[b] >= I)
        tgt = (h[b] >= T + tick) if d == 1 else (l[b] <= T - tick)
        if stp:
            return 1, ent, I, 0
        if tgt:
            return 1, ent, T, 1
        if b == e + H - 1 or flat[b] or (use_rth and rthf[b]):
            return 1, ent, c[b], 0
        b += 1
    return 1, ent, c[n - 1], 0


@njit(cache=True)
def rand_events(o, h, l, c, atr, flat, rthf, useorb, cand, ds, s_atr, d_atr, H, tick, cost, pct, M):
    m, R = cand.shape
    mn = np.full(m, np.nan); mg = np.full(m, np.nan); hit = np.full(m, np.nan); cnt = np.zeros(m, np.int64)
    for i in range(m):
        sn = 0.0; sg = 0.0; sh = 0.0; kk = 0
        for r in range(R):
            tp = cand[i, r]
            if tp < 0:
                break
            A = atr[tp]
            d = ds[i]
            Sp = s_atr[i] * A
            I = c[tp] - d * Sp
            T = c[tp] + d * d_atr[i] * A
            ok, ent, ex, hh = sim(o, h, l, c, flat, rthf, useorb[i], tp, d, I, T, H, tick)
            if ok == 0:
                continue
            g = d * (ex - ent)
            cs = cost * ent if pct else cost
            sg += g / Sp; sn += (g - cs) / Sp; sh += hh; kk += 1
            if kk >= M:
                break
        if kk > 0:
            mn[i] = sn / kk; mg[i] = sg / kk; hit[i] = sh / kk
        cnt[i] = kk
    return mn, mg, hit, cnt


def split_all(n):
    t = np.arange(n)
    b1, b2 = int(0.5 * n), int(0.7 * n)
    sp = np.where(t < b1, 0, np.where(t < b2, 1, 2))
    st = np.choose(sp, [0, b1, b2]); en = np.choose(sp, [b1, b2, n])
    bad = ((sp > 0) & (t < st + 30)) | ((sp < 2) & (t + 27 >= en))
    return np.where(bad, -1, sp)


CELLS_ONLY = "--cells" in sys.argv
rows = []
chk = []
for fam, dss in ({} if CELLS_ONLY else FAMS).items():
    for ds in dss:
        df, meta = e16data.load(ds)
        o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
        seg = df.seg.values.astype(np.int64)
        flat = df.flat_before.values.astype(np.bool_)
        n = len(c); tick = float(meta["tick"])
        atr, pos, vr, *_ = feats(o, h, l, c, seg)
        hr = df.ts.dt.hour.values; mins = hr * 60 + df.ts.dt.minute.values
        sess = np.select([(hr >= 18) | (hr < 2), hr < 8, hr < 12, hr < 16], [0, 1, 2, 3], 4)
        step = {"5m": 5, "15m": 15, "1h": 60}[meta["tf"]]
        orb_ok = meta["sym"] != "BTC" and meta["tf"] in ("5m", "15m")
        rthf = ((mins + step >= 960) & (mins < 960)) if orb_ok else np.zeros(n, bool)
        sp_all = split_all(n)
        okbar = (pos >= 100) & np.isfinite(atr) & (atr > 0)
        E = pd.concat([pd.read_pickle(f"{OUT}/events_{ds}.pkl"), pd.read_pickle(f"{OUT}/events_{ds}_TEST.pkl")],
                      ignore_index=True)
        E = E[E[f"st_{V}"] == 0].reset_index(drop=True)
        t = E.t.values.astype(np.int64)
        orb = (E.setup_name.values == "EX_ORB")
        my_sp = sp_all[t]
        e16_sp = np.where(E.split.values >= 2, 2, E.split.values)
        chk.append(dict(ds=ds, n=len(E), split_diff=int((my_sp != e16_sp).sum()),
                        vr_diff=int((vr[t] != E.volreg.values).sum()), sess_diff=int((sess[t] != E.sess.values).sum())))
        bucket = np.where(orb, 5, sess[t])
        key = my_sp * 100 + bucket * 10 + (vr[t] + 1)
        rng = np.random.default_rng(SEED + sum(map(ord, ds)))
        cand = np.full((len(E), R), -1, np.int64)
        for kk in np.unique(key):
            spk, bk, vk = kk // 100, (kk // 10) % 10, kk % 10 - 1
            if spk < 0:
                continue
            base = okbar & (sp_all == spk) & (vr == vk)
            pool = np.flatnonzero(base & ((mins >= 600) & (mins < 720) if bk == 5 else (sess == bk)))
            rr = np.flatnonzero(key == kk)
            if len(pool):
                cand[rr] = pool[rng.integers(0, len(pool), size=(len(rr), R))]
        S, A, D = E.S.values, E.A.values, E.D.values
        mn, mg, hit, cnt = rand_events(o, h, l, c, atr, flat, rthf, orb, cand, E.dir.values.astype(np.int64), S / A,
                                       D / A, 24, tick, float(meta["cost_rt"]), bool(meta["pct"]), M)
        out = pd.DataFrame(dict(fam=fam, ds=ds, setup=E.setup_name.values, t=t, dir=E.dir.values,
                                split=np.where(e16_sp == 2, "test", "dev"), date=pd.to_datetime(E.sday).values.astype("datetime64[D]"),
                                oc=E[f"oc_{V}"].values, gR=E[f"gR_{V}"].values, nR=E[f"nR_{V}"].values,
                                e16_rnR=E[f"rnR_{V}"].values, e16_rgR=E[f"rgR_{V}"].values, e16_rhit=E[f"rhit_{V}"].values,
                                r10_rnR=mn, r10_rgR=mg, r10_rhit=hit, r10_cnt=cnt))
        rows.append(out)
        print(f"{ds}: traded {len(E)}, R10 matches <10: {int((cnt < 10).sum())}, none: {int((cnt == 0).sum())}", flush=True)
if CELLS_ONLY:
    X = pd.read_pickle(f"{R10OUT}/r10_rand_all{TAG}.pkl")
else:
    X = pd.concat(rows, ignore_index=True)
    X.to_pickle(f"{R10OUT}/r10_rand_all{TAG}.pkl")
    C = pd.DataFrame(chk)
    print("feature agreement at traded event bars (R10 own vs E16):", C[["split_diff", "vr_diff", "sess_diff"]].sum().to_dict(),
          "over", int(C.n.sum()), "events")
ok = np.isfinite(X.e16_rgR) & np.isfinite(X.r10_rgR)
print(f"per-event correlation of the random-mean gross R, E16 vs R10: {np.corrcoef(X.e16_rgR[ok], X.r10_rgR[ok])[0, 1]:.3f}; "
      f"mean E16 {X.e16_rgR[ok].mean():+.4f}, R10 {X.r10_rgR[ok].mean():+.4f}")

# ---------------------------------------------------------------- per cell
cells = []
for (fam, setup, sp), g in X.groupby(["fam", "setup", "split"]):
    ok = np.isfinite(g.r10_rnR.values)
    n, e_r10, lo, hi, p = sboot((g.nR - g.r10_rnR).values[ok], g.date.values[ok], seed=11)
    _, ge_r10, glo, ghi, gp = sboot((g.gR - g.r10_rgR).values[ok], g.date.values[ok], seed=12)
    hd = ((g.oc.values == 1).astype(float) - g.r10_rhit.values)[ok]
    _, hd_r10, hlo, hhi, hp = sboot(hd, g.date.values[ok], seed=13)
    cells.append(dict(fam=fam, setup=setup, split=sp, n=len(g), n_r10=int(ok.sum()), edge_r10=e_r10, edge_lo_r10=lo,
                      edge_hi_r10=hi, edge_p_r10=p, gedge_r10=ge_r10, gedge_lo_r10=glo, gedge_hi_r10=ghi, gedge_p_r10=gp,
                      hitdiff_r10=hd_r10, hd_lo_r10=hlo, hd_hi_r10=hhi, hd_p_r10=hp))
Cc = pd.DataFrame(cells)
ref = pd.concat([pd.read_csv(f"{OUT}/dev_setups.csv").assign(split="dev"),
                 pd.read_csv(f"{OUT}/test_setups.csv").assign(split="test")], ignore_index=True)
Cc = Cc.merge(ref[["fam", "setup", "split", "n", "edge", "edge_lo", "edge_hi", "edge_p", "gedge", "gedge_lo", "gedge_hi",
                   "gedge_p", "hitdiff"]], on=["fam", "setup", "split"], suffixes=("", "_e16"))
Cc.to_csv(f"{R10OUT}/r10_rand_all{TAG}_cells.csv", index=False)
print(f"cells: {len(Cc)}; n identical to E16 in {int((Cc.n == Cc.n_e16).sum())}")
for sp in ("dev", "test"):
    s = Cc[(Cc.split == sp) & Cc.setup.isin(SET)]
    b = Cc[(Cc.split == sp) & Cc.setup.isin(BAS)]
    print(f"--- {sp}: {len(s)} setup cells")
    print(f"  mean over cells: edge E16 {s.edge.mean():+.3f} vs R10 {s.edge_r10.mean():+.3f}; gross edge E16 "
          f"{s.gedge.mean():+.3f} vs R10 {s.gedge_r10.mean():+.3f}")
    print(f"  max |cell edge diff| {np.abs(s.edge - s.edge_r10).max():.3f}, median {np.abs(s.edge - s.edge_r10).median():.3f}; "
          f"corr of cell gross edges {np.corrcoef(s.gedge, s.gedge_r10)[0, 1]:.3f}")
    for lab, a, b_ in (("E16", "gedge", ""), ("R10", "gedge", "_r10")):
        lo, hi = s[f"{a}_lo{b_}"], s[f"{a}_hi{b_}"]
        print(f"  {lab}: gross-edge CI > 0 in {int((lo > 0).sum())}, < 0 in {int((hi < 0).sum())} cells; "
              f"net-edge one-sided p < 0.05: {int((s[f'edge_p{b_}'] < 0.05).sum())}; "
              f"hit diff within +-0.03: {int((np.abs(s[f'hitdiff{b_}']) <= 0.03).sum())}")
    print(f"  baselines: R10 net-edge CI excludes 0 in {int(((b.edge_lo_r10 > 0) | (b.edge_hi_r10 < 0)).sum())} of {len(b)}; "
          f"R10 edges {dict(zip(b.fam + ':' + b.setup, b.edge_r10.round(3)))}")
    print("  cells whose R10 gross-edge CI excludes 0:",
          s[(s.gedge_lo_r10 > 0) | (s.gedge_hi_r10 < 0)][["fam", "setup", "gedge", "gedge_r10", "gedge_lo_r10",
                                                           "gedge_hi_r10"]].round(3).to_dict("records"))

# A.10 CONTEXT rule and E1 (BH) re-applied with the R10 baseline
D = Cc[(Cc.split == "dev") & Cc.setup.isin(SET)].set_index(["fam", "setup"])
T = Cc[(Cc.split == "test") & Cc.setup.isin(SET)].set_index(["fam", "setup"])
ctx = []
for k, d in D.iterrows():
    if k not in T.index:
        continue
    t_ = T.loc[k]
    for col in ("gedge", "hd"):
        lo, hi = (d.gedge_lo_r10, d.gedge_hi_r10) if col == "gedge" else (d.hd_lo_r10, d.hd_hi_r10)
        if lo > 0 or hi < 0:
            sg = 1 if lo > 0 else -1
            est = t_.gedge_r10 if col == "gedge" else t_.hitdiff_r10
            pp = t_.gedge_p_r10 if col == "gedge" else t_.hd_p_r10
            okt = bool((est > 0 and pp < 0.05) if sg > 0 else (est < 0 and 1 - pp < 0.05))
            ctx.append(dict(fam=k[0], setup=k[1], via=col, dev_sign=sg, dev=round(float(d.gedge_r10 if col == "gedge" else d.hitdiff_r10), 3),
                            test=round(float(est), 3), test_p_same_sign=round(float(pp if sg > 0 else 1 - pp), 4),
                            test_ok=okt))
Cx = pd.DataFrame(ctx)
print("R10-baseline CONTEXT candidates (dev CI excludes 0):\n" + Cx.to_string())
print("cells that would be (INVERSE_)CONTEXT with the R10 baseline:",
      Cx[Cx.test_ok][["fam", "setup", "via", "dev_sign"]].drop_duplicates(["fam", "setup"]).to_dict("records"))
# the same route with E16's own columns (dev_setups / test_setups): which cells had a dev hit-diff CI excluding 0?
Dd = pd.read_csv(f"{OUT}/dev_setups.csv"); Td = pd.read_csv(f"{OUT}/test_setups.csv")
Dd = Dd[Dd.setup.isin(SET)].merge(Td[["fam", "setup", "hitdiff", "hitdiff_p"]], on=["fam", "setup"], suffixes=("", "_t"))
hx = Dd[(Dd.hitdiff_lo > 0) | (Dd.hitdiff_hi < 0)]
print("E16 dev hit-diff CI excludes 0:", hx[["fam", "setup", "hitdiff", "hitdiff_lo", "hitdiff_hi", "hitdiff_t",
                                              "hitdiff_p_t"]].round(4).to_dict("records"))
p = D.edge_p_r10.values
o = np.argsort(p)
thr = 0.10 * np.arange(1, len(p) + 1) / len(p)
below = np.flatnonzero(p[o] <= thr)
print(f"E1 with the R10 baseline: BH q = 0.10 over {len(p)} dev cells -> {len(below) and below.max() + 1} rejections; "
      f"smallest p {p.min():.4f}; cells with dev net R > 0 and R10 edge > 0: "
      f"{int(((D.edge_r10 > 0)).sum())} with edge > 0")
