# R10 red-team (E6), 2026-12-03: placebo-draw (Monte Carlo) sensitivity of the real-vs-placebo contrasts.
# The matched placebos are a random draw (group shuffle seed 12345, draw seed 777 in build.py). The day-block bootstrap
# resamples days but keeps the drawn placebos fixed, so it does not include the variability from WHICH placebos were
# drawn. Fixing the BTC DST bug changed BTC's bar list and therefore re-drew its placebos, which moved several 1h
# contrasts by 0.5-1.5 pp. This script re-draws every placebo with 10 alternative seed pairs (seed 0 = the pipeline's
# seeds, as a reproduction check), re-runs the placebo lifecycle / classification / races with the pipeline's own
# functions, and recomputes against the FIXED real events (out/E_<tf>.pkl):
#   (a) A.8: Delta = matched real excess - placebo excess (X = 1) per subtype x split, Holm within TF x split, decision;
#   (b) the same-bar rejection excess h0 (real matched - placebo), and the reaction-by-age cells (A.4-6 b);
#   (c) Youden J matched real - placebo for the 10 acceptance rules (pre-registered target).
# Output: out/r10/seeds.txt, out/r10/seeds.json
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
import analyze as AN

SEEDS = [(12345, 777)] + [(12345 + 101 * s, 777 + 13 * s) for s in range(1, 11)]
SUBS = AN.SUBS
lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))


def draw(o, ev, seed_shuffle, seed_draw):
    """build.py's placebo section, verbatim apart from the seeds."""
    b = o["bars"]; op, h, l, c = b["open"], b["high"], b["low"], b["close"]; atr, seg = b["atr"], b["seg"]
    n = len(c); bar_split = b["bar_split"]; sbk = b["sbk"]; dates = b["dates"]
    c1 = np.r_[np.nan, c[:-1]]; A1 = np.r_[np.nan, atr[:-1]]
    hm10 = pd.Series(h).shift(1).rolling(10).max().values
    lm10 = pd.Series(l).shift(1).rolling(10).min().values
    seg_ok = np.zeros(n, bool); seg_ok[10:] = seg[10:] == seg[:-10]
    valid = seg_ok & np.isfinite(A1) & (A1 > 0)
    uh10 = np.where(valid, (hm10 - c1) / A1, np.nan); uh = np.where(valid, (h - c1) / A1, np.nan)
    uo = np.where(valid, (op - c1) / A1, np.nan)
    dl10 = np.where(valid, (c1 - lm10) / A1, np.nan); dlw = np.where(valid, (c1 - l) / A1, np.nan)
    dov = np.where(valid, (c1 - op) / A1, np.nan)
    gkey = np.where((bar_split >= 0) & valid, bar_split * 10 + sbk, -1)
    groups = sorted(set(gkey[gkey >= 0].tolist())); gid = {g: i for i, g in enumerate(groups)}
    rng = np.random.default_rng(seed_shuffle)
    gbars, gstart, glen, pos = [], [], [], 0
    for g in groups:
        bb = np.flatnonzero(gkey == g); rng.shuffle(bb)
        gbars.append(bb); gstart.append(pos); glen.append(len(bb)); pos += len(bb)
    gbars = np.concatenate(gbars).astype(np.int64)
    elig = ev.placebo_elig.values
    egrp = np.array([gid.get(int(sp * 10 + sb), -1) if el else -1
                     for sp, sb, el in zip(ev.split.values, ev.sbk.values, elig)], np.int64)
    pb = np.array([L.pen_bin(x) for x in ev.pen0.values], np.int64)
    s = ev.side.values.astype(np.int64); ts = ev.ts.values
    mt = L.match_placebo(ev.a_off.values.astype(float), pb, s, egrp, ts, np.array(gstart, np.int64),
                         np.array(glen, np.int64), gbars, uh10, uh, uo, dl10, dlw, dov, 3, 400000, seed_draw)
    rows = [(e, mt[e, k]) for e in range(len(ev)) for k in range(3) if mt[e, k] >= 0]
    pl = pd.DataFrame(rows, columns=["real", "ts"])
    pl["side"] = ev.side.values[pl.real.values]
    pl["A"] = A1[pl.ts.values]
    pl["price"] = c1[pl.ts.values] + pl.side.values * ev.a_off.values[pl.real.values] * pl.A.values
    out = L.event_paths(op, h, l, c, seg, pl.ts.values.astype(np.int64), pl.price.values,
                        pl.side.values.astype(np.int64), pl.A.values, L.KMAX)
    for k, v in zip(("gap", "pen0", "c0", "cens", "first_in", "mp_rec", "z20", "dmax2", "ba2", "navail", "mp20", "wick"), out):
        pl[k] = v
    pl["date"] = dates[pl.ts.values]; pl["split"] = bar_split[pl.ts.values]
    pl["age_days"] = ev.age_days.values[pl.real.values]; pl["age_bars"] = ev.age_bars.values[pl.real.values]
    return pl


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    adj = np.maximum.accumulate((m - np.arange(m)) * p[o]); r = np.empty(m); r[o] = np.minimum(adj, 1)
    return r


res = {}
for tf in (sys.argv[1:] or L.TFS):
    R = json.load(open(L.OUT + f"res_{tf}.json"))
    N, p, K, M = (R["params"][k] for k in ("N", "p", "K", "M"))
    objs = AN.load_family(tf)
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl")
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    B = AN.Boot(alld, 1 if tf == "5m" else 2)
    # real side, fixed
    real = {}
    for spl, sp in (("IS", 0), ("OOS", 1)):
        e = E[E.split == sp]
        for s_ in SUBS:
            sel, col = AN.subtype_mask(e, s_, K, N)
            real[(spl, s_)] = AN.race_stats(B, e, sel & (e.nmatch.values > 0), col, 1.0, "date")
    out = []
    for si, (s1, s2) in enumerate(SEEDS):
        pls = []
        off = 0
        for nm, o in objs.items():
            ev = o["ev"]
            pl = draw(o, ev, s1, s2); pl["ds"] = nm; pl["eid_real"] = pl.real.values + off
            nmatch = pl.groupby("real").size()
            pl["w"] = 1.0 / nmatch.reindex(pl.real.values).values
            pl["date_pair"] = ev.date.values[pl.real.values]; pl["split_real"] = ev.split.values[pl.real.values]
            off += len(ev); pls.append(pl)
        P = pd.concat(pls, ignore_index=True)
        sub, sub2, sub3, td1, td2, td3 = AN.classify(P, N, p, K, M)
        P["sub"] = sub; P["sub2"] = sub2; P["sub3"] = sub3; P["td1"] = td1; P["td2"] = td2; P["td3"] = td3
        for col, tdc in (("C1", "td1"), ("C2", "td2"), ("C3", "td3")):
            P[f"code_{col}_1.0"] = -9; P[f"g_{col}_1.0"] = np.nan
            for nm, o in objs.items():
                idx = np.flatnonzero(P.ds.values == nm)
                r = AN.races(o, P.iloc[idx], P[tdc].values[idx], Xs=(1.0,))
                P.iloc[idx, P.columns.get_loc(f"code_{col}_1.0")] = r[1.0][0]
                P.iloc[idx, P.columns.get_loc(f"g_{col}_1.0")] = r[1.0][2]
        row = {"seed": [s1, s2], "n_placebo": int(len(P)), "cells": {}, "a8": {}, "h0": {}, "reaction": {}, "J": {}}
        for spl, sp in (("IS", 0), ("OOS", 1)):
            pp = P[P.split_real == sp]
            ps_ = []
            for s_ in SUBS:
                sel, col = AN.subtype_mask(pp, s_, K, N)
                ps = AN.race_stats(B, pp, sel, col, 1.0, "date_pair", w="w")
                rm = real[(spl, s_)]
                d = rm["excess"] - ps["excess"]; pv = L.p_from_boot(d, rm["_eb"] - ps["_eb"])
                row["cells"][f"{s_}|{spl}"] = {"d": d, "p": pv}; ps_.append(pv)
            for s_, hh in zip(SUBS, holm(ps_)):
                row["cells"][f"{s_}|{spl}"]["holm"] = float(hh)
            e = E[E.split == sp]
            hz = AN.hazard_reclaim(B, e, pp, kmax=0)[0]
            row["h0"][spl] = {"d": hz["excess"], "ci": hz["ci"], "p": hz["p"]}
            row["reaction"][spl] = {r_["bucket"]: {"d": r_["same_bar"]["diff"], "p": r_["same_bar"]["p"]}
                                    for r_ in AN.expiry_reaction(B, E, P, N, sp) if "same_bar" in r_}
            kk = AN.est_K(B, e, pp)
            row["J"][spl] = {k: {"d": v["J_diff"], "ci": v["J_diff_ci"]} for k, v in kk["rules"].items()}
        npass = 0
        for s_ in SUBS:
            a, b = row["cells"][f"{s_}|IS"], row["cells"][f"{s_}|OOS"]
            ok = abs(b["d"]) >= 0.02 and b["holm"] < 0.05 and np.sign(a["d"]) == np.sign(b["d"])
            row["a8"][s_] = bool(ok); npass += ok
        out.append(row)
        best = min(SUBS, key=lambda s_: row["cells"][f"{s_}|OOS"]["holm"])
        P_(f"{tf} seed {si} {(s1, s2)}: placebos {len(P)}; A.8 passes {npass}; min OOS Holm {row['cells'][f'{best}|OOS']['holm']:.3f} ({best}); "
           + " ".join(f"{s_} {100 * row['cells'][f'{s_}|IS']['d']:+.1f}/{100 * row['cells'][f'{s_}|OOS']['d']:+.1f}" for s_ in SUBS)
           + f" | h0 {100 * row['h0']['IS']['d']:+.1f} (p {row['h0']['IS']['p']:.3f}) / {100 * row['h0']['OOS']['d']:+.1f} (p {row['h0']['OOS']['p']:.3f})"
           + " | reaction age0/1/2 IS " + " ".join(f"{100 * row['reaction']['IS'][k]['d']:+.1f}(p{row['reaction']['IS'][k]['p']:.3f})" for k in ("0", "1", "2") if k in row['reaction']['IS'])
           + " OOS " + " ".join(f"{100 * row['reaction']['OOS'][k]['d']:+.1f}(p{row['reaction']['OOS'][k]['p']:.3f})" for k in ("0", "1", "2") if k in row['reaction']['OOS']))
    # summary across the 10 alternative seeds (seed 0 = pipeline seeds)
    alt = out[1:]
    P_(f"== {tf} summary over {len(alt)} alternative placebo draws (seed 0 shown first = pipeline)")
    for spl in ("IS", "OOS"):
        for s_ in SUBS:
            ds_ = np.array([r["cells"][f"{s_}|{spl}"]["d"] for r in alt]); hs = np.array([r["cells"][f"{s_}|{spl}"]["holm"] for r in alt])
            P_(f"   {s_} {spl}: Delta pipeline {100 * out[0]['cells'][f'{s_}|{spl}']['d']:+.2f}; alt mean {100 * ds_.mean():+.2f} "
               f"SD {100 * ds_.std(ddof=1):.2f} range [{100 * ds_.min():+.2f}, {100 * ds_.max():+.2f}]; family-Holm < 0.05 in "
               f"{int((hs < 0.05).sum())} of {len(alt)}; min Holm {hs.min():.3f}")
    P_(f"   A.8 passes per alternative draw: {[sum(r['a8'].values()) for r in alt]} (cells: "
       f"{sorted(set(s_ for r in alt for s_, v in r['a8'].items() if v))})")
    for spl in ("IS", "OOS"):
        hd = np.array([r["h0"][spl]["d"] for r in alt]); hp = np.array([r["h0"][spl]["p"] for r in alt])
        P_(f"   h0 {spl}: pipeline {100 * out[0]['h0'][spl]['d']:+.2f}; alt mean {100 * hd.mean():+.2f} SD {100 * hd.std(ddof=1):.2f}; "
           f"p < 0.05 in {int((hp < 0.05).sum())} of {len(alt)}")
        for k in ("0", "1", "2"):
            if k not in out[0]["reaction"][spl]:
                continue
            rd = np.array([r["reaction"][spl][k]["d"] for r in alt]); rp = np.array([r["reaction"][spl][k]["p"] for r in alt])
            P_(f"   reaction age {k} {spl}: pipeline {100 * out[0]['reaction'][spl][k]['d']:+.2f} (p {out[0]['reaction'][spl][k]['p']:.3f}); "
               f"alt mean {100 * rd.mean():+.2f} SD {100 * rd.std(ddof=1):.2f}; p < 0.05 in {int((rp < 0.05).sum())} of {len(alt)}")
        jz = {k: sum(1 for r in alt if r["J"][spl][k]["ci"][0] > 0 or r["J"][spl][k]["ci"][1] < 0) for k in alt[0]["J"][spl]}
        jr = {k: (min(r["J"][spl][k]["d"] for r in alt), max(r["J"][spl][k]["d"] for r in alt)) for k in alt[0]["J"][spl]}
        P_(f"   J real - placebo {spl}: range over draws {min(v[0] for v in jr.values()):+.3f} .. {max(v[1] for v in jr.values()):+.3f}; "
           f"draws with a CI excluding 0, per rule: {jz}")
    res[tf] = out
json.dump(res, open(L.OUT + "r10/seeds.json", "w"), default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
open(L.OUT + "r10/seeds.txt", "w").write("\n".join(lines) + "\n")
