"""E16_setups runner: one dataset per call. Writes out/events_<ds>.pkl (train+validation only) and
out/events_<ds>_TEST.pkl (test split; read only by e16test.py), plus out/meta_<ds>.json."""
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd

import e16data
import e16feat
import e16setups
import e16sim

warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)

OUT = e16data.OUT
SEED = 20261128
KS = (0, 1, 2)
TGTS = ("S", "R2")
HS = (24, 12)
M_RAND = 10
R_DRAW = 40
EMB = 30
MAXHOLD = 1 + 2 + 24


def variants():
    return [(k, tg, H) for k in KS for tg in TGTS for H in HS]


def vname(k, tg, H):
    return f"k{k}_{tg}_{H}"


def split_of(t, n):
    """0 train, 1 validation, 2 test, -1 purged/embargoed."""
    b1, b2 = int(0.5 * n), int(0.7 * n)
    sp = np.where(t < b1, 0, np.where(t < b2, 1, 2))
    start = np.where(sp == 0, 0, np.where(sp == 1, b1, b2))
    end = np.where(sp == 0, b1, np.where(sp == 1, b2, n))
    bad = (t < start + EMB) & (sp > 0)
    bad |= (t + MAXHOLD >= end) & (sp < 2)
    return np.where(bad, -1, sp)


def fold_of(t, n):
    """Walk-forward folds over [0, 70%): 0..4, -1 outside / purged / embargoed."""
    bnd = [int(f * n) for f in (0.0, 0.14, 0.28, 0.42, 0.56, 0.70)]
    fo = np.full(len(t), -1)
    for i in range(5):
        a, b = bnd[i], bnd[i + 1]
        m = (t >= a + (EMB if i > 0 else 0)) & (t + MAXHOLD < b)
        fo[m] = i
    return fo


def run(name):
    t0 = time.time()
    df, meta = e16data.load(name)
    F = e16feat.compute(df, meta)
    raw = e16setups.detect(F, meta)
    ev, skips = e16setups.finalize(raw, F, meta)
    n = len(df)
    t = ev.t.values
    ev["setup_name"] = [e16setups.ALL[i] for i in ev.setup.values]
    ev["split"] = split_of(t, n)
    ev["fold"] = fold_of(t, n)
    ev["sess"] = F["sess"][t]
    ev["volreg"] = F["volreg"][t]
    ev["trreg"] = F["trreg"][t]
    ev["sday"] = df.sday.values[t]
    ev["ts"] = df.ts.values[t]
    ev["ds"] = name
    ev["tf"] = meta["tf"]
    orb = ev.setup_name.values == "EX_ORB"
    ev["bucket_sess"] = np.where(orb, 5, ev.sess.values)
    # ---------------- abstention features at t (A.7)
    st, z, htf = F["struct"][t], np.sign(F["z20"][t]), F["htf"][t]
    ev["ab_conflict"] = ~((st == z) & (z == htf) & (st != 0))
    vr, trg = F["volreg"], F["trreg"]
    unst = np.zeros(len(t), bool)
    for j in range(len(t)):
        a = max(t[j] - 10, 0)
        w1 = vr[a:t[j] + 1]; w2 = trg[a:t[j] + 1]
        w1 = w1[w1 >= 0]; w2 = w2[w2 >= 0]
        ch = (len(w1) > 1 and (w1 != w1[-1]).any()) or (len(w2) > 1 and (w2 != w2[-1]).any())
        unst[j] = ch or trg[t[j]] == 1
    ev["ab_unstable"] = unst
    cost = meta["cost_rt"] * (ev.C.values if meta["pct"] else 1.0)
    ev["cost_px"] = cost
    ev["rr_net_S"] = (ev.D.values - cost) / (ev.S.values + cost)
    ev["rr_net_R2"] = (2 * ev.S.values - cost) / (ev.S.values + cost)
    ev["warm"] = np.isfinite(F["atr_pct"][t])
    A1 = np.r_[np.nan, F["atr"][:-1]][t]
    ap = F["atr_pct"][t]
    gap = np.abs(F["o"][t] - np.r_[np.nan, F["c"][:-1]][t])
    ev["ab_volanom"] = (np.nan_to_num(ap, nan=50) >= 95) | (np.nan_to_num(ap, nan=50) <= 5) | \
                       (F["tr"][t] > 3 * A1) | (gap > 1.5 * A1)
    ev["held"] = np.where(np.isin(ev.setup_name.values, ["LQ_POST_CONT", "LQ_POST_REV"]),
                          np.where(ev.setup_name.values == "LQ_POST_CONT",
                                   ev.dir.values * (ev.C.values - (ev.I.values + ev["T"].values) / 2) > 0,
                                   ev.dir.values * (ev.C.values - (ev.I.values + ev["T"].values) / 2) < 0), False)
    ev = ev[ev.split >= 0].reset_index(drop=True)
    t = ev.t.values
    # ---------------- random candidate pools (same split, session bucket, vol regime)
    okbar = (F["segpos"] >= e16setups.WARM) & np.isfinite(F["atr"]) & (F["atr"] > 0)
    allt = np.arange(n)
    sp_all = split_of(allt, n)
    mins = F["mins"]
    sess_all = F["sess"].copy()
    rng = np.random.default_rng(SEED + sum(map(ord, name)))
    cand = np.full((len(ev), R_DRAW), -1, np.int64)
    keys = ev.split.values * 100 + ev.bucket_sess.values * 10 + (ev.volreg.values + 1)
    for key in np.unique(keys):
        spk, bs, vk = key // 100, (key // 10) % 10, key % 10 - 1
        if bs == 5:
            pool_m = okbar & (sp_all == spk) & (mins >= 600) & (mins < 720) & (F["volreg"] == vk)
        else:
            pool_m = okbar & (sp_all == spk) & (sess_all == bs) & (F["volreg"] == vk)
        pool = np.flatnonzero(pool_m)
        rows = np.flatnonzero(keys == key)
        if len(pool) == 0:
            continue
        cand[rows] = pool[rng.integers(0, len(pool), size=(len(rows), R_DRAW))]
    o, h, l, c = F["o"], F["h"], F["l"], F["c"]
    flat = F["flat"]; orbf = F["rthflat"].astype(np.bool_)
    useorb = orb[ev.index.values] if False else (ev.setup_name.values == "EX_ORB")
    tick = float(meta["tick"])
    ds_ = ev.dir.values.astype(np.int64)
    S = ev.S.values; A = ev.A.values
    for (k, tg, H) in variants():
        v = vname(k, tg, H)
        Tv = ev["T"].values if tg == "S" else ev["T2R"].values
        st_, ee, xx, ent, px, oc, ti, mfe, mae, mfef, maef = e16sim.sim_batch(
            o, h, l, c, flat, orbf, useorb, t.astype(np.int64), ds_, ev.I.values, Tv, k, H, tick)
        gross = ds_ * (px - ent)
        cst = meta["cost_rt"] * ent if meta["pct"] else np.full(len(ent), meta["cost_rt"])
        cst_s = meta["cost_rt_stress"] * ent if meta["pct"] else np.full(len(ent), meta["cost_rt_stress"])
        okv = st_ == 0
        ev[f"st_{v}"] = st_
        ev[f"oc_{v}"] = np.where(okv, oc, -9)
        ev[f"tie_{v}"] = ti
        ev[f"gR_{v}"] = np.where(okv, gross / S, np.nan)
        ev[f"nR_{v}"] = np.where(okv, (gross - cst) / S, np.nan)
        ev[f"sR_{v}"] = np.where(okv, (gross - cst_s) / S, np.nan)
        ev[f"nA_{v}"] = np.where(okv, (gross - cst) / A, np.nan)
        ev[f"nbp_{v}"] = np.where(okv, (gross - cst) / np.where(ent > 0, ent, np.nan) * 1e4, np.nan)
        ev[f"bars_{v}"] = np.where(okv, xx - ee + 1, -1)
        ev[f"x_{v}"] = xx
        ev[f"mfe_{v}"] = np.where(okv, mfe / A, np.nan)
        ev[f"mae_{v}"] = np.where(okv, mae / A, np.nan)
        ev[f"mfef_{v}"] = np.where(okv, mfef / A, np.nan)
        ev[f"maef_{v}"] = np.where(okv, maef / A, np.nan)
        d_atr = (ev.D.values if tg == "S" else 2 * S) / A
        mn, mg, hit, cnt = e16sim.rand_batch(o, h, l, c, F["atr"], flat, orbf, useorb, cand, ds_, S / A, d_atr,
                                             k, H, tick, float(meta["cost_rt"]), bool(meta["pct"]), M_RAND)
        ev[f"rnR_{v}"] = mn
        ev[f"rgR_{v}"] = mg
        ev[f"rhit_{v}"] = hit
        ev[f"rcnt_{v}"] = cnt
    # ---------------- AB_HISTORY / AB_TRACK from the primary variant (online ledger, resolved before t)
    pv = vname(0, "S", 24)
    ev = ev.sort_values(["setup", "t", "dir"]).reset_index(drop=True)
    nprior = np.zeros(len(ev), np.int64); track = np.full(len(ev), np.nan)
    for s, g in ev.groupby("setup"):
        idx = g.index.values
        tt = g.t.values; xx = g[f"x_{pv}"].values; nr = g[f"nR_{pv}"].values; ok_ = g[f"st_{pv}"].values == 0
        order = np.argsort(np.where(ok_, xx, np.iinfo(np.int64).max), kind="stable")
        xs = np.where(ok_, xx, np.iinfo(np.int64).max)[order]
        nrs = nr[order]
        csum = np.r_[0.0, np.cumsum(np.nan_to_num(nrs))]
        for j, tj in enumerate(tt):
            m = int(np.searchsorted(xs, tj, side="left"))   # resolved strictly before t (exit bar < t)
            nprior[idx[j]] = m
            if m >= 30:
                track[idx[j]] = (csum[m] - csum[m - 30]) / 30.0
    ev["n_prior"] = nprior
    ev["ab_history"] = (~ev.warm.values) | (nprior < 30)
    ev["ab_track"] = ~(track > 0)
    ev["track30"] = track
    ev["ab_poor_rr"] = ev.rr_net_S.values < 1.0
    ev["ab_any"] = ev.ab_conflict | ev.ab_unstable | ev.ab_poor_rr | ev.ab_history | ev.ab_volanom
    # ---------------- per-dataset meta (outcome-free calendars and counts)
    days = {}
    for sp in (0, 1, 2):
        b1, b2 = int(0.5 * n), int(0.7 * n)
        a, b = [(0, b1), (b1, b2), (b2, n)][sp]
        days[sp] = sorted(pd.Series(df.sday.values[a:b]).dt.strftime("%Y-%m-%d").unique().tolist())
    bh = {}
    for sp in (0, 1, 2):
        b1, b2 = int(0.5 * n), int(0.7 * n)
        a, b = [(0, b1), (b1, b2), (b2, n)][sp]
        bh[sp] = float((c[b - 1] / c[a] - 1) * 1e4)
    meta_out = dict(name=name, meta=meta, n=n, skips=skips, days=days, buyhold_bp=bh,
                    n_events=int(len(ev)), secs=time.time() - t0)
    dev = ev[ev.split < 2].reset_index(drop=True)
    test = ev[ev.split == 2].reset_index(drop=True)
    dev.to_pickle(os.path.join(OUT, f"events_{name}.pkl"))
    test.to_pickle(os.path.join(OUT, f"events_{name}_TEST.pkl"))
    with open(os.path.join(OUT, f"meta_{name}.json"), "w") as f:
        json.dump(meta_out, f, default=str)
    print(f"{name}: n={n} events dev={len(dev)} test={len(test)} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    for nm in sys.argv[1:]:
        run(nm)
