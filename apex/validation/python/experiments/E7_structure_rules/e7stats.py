"""E7 statistics: pooled 1h-family IS/OOS estimates with circular day-block bootstrap CIs, Holm within question,
BH across all primary tests, sign-flip null bands, the common pass rule, the repaired-data rerun (A11.1),
the intraday timeframe family, and every secondary table. Writes out/results.json and out/tables.md."""
import os
import sys
import json
import pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import e7lib as L  # noqa: E402
import e7run as R  # noqa: E402
import apexstats as AS  # noqa: E402

OUT = L.OUT
LB1H, LBID = 4, 2
REPS = 2000
md = []


def P(*a):
    md.append(" ".join(str(x) for x in a))


def load(version, name):
    fn = os.path.join(OUT, f"frames_{version}_{name}.pkl")
    return pickle.load(open(fn, "rb"))


def loadD(version, name):
    return pickle.load(open(os.path.join(OUT, f"desc_{version}_{name}.pkl"), "rb"))


FR = {"v1": {n: load("v1", n) for n in L.FAM_1H + L.FAM_ID}}
FR["v2"] = dict(FR["v1"])
for n in ["ES_1h", "YM_1h", "RTY_1h", "CL_1h"]:
    FR["v2"][n] = load("v2", n)
DE = {n: loadD("v1", n) for n in L.FAM_1H + L.FAM_ID}


def pool(version, frame, names=L.FAM_1H):
    return pd.concat([FR[version][n][frame] for n in names], ignore_index=True)


def est(df, kind, col, Lb):
    if kind == "mean":
        return L.boot_mean(df, col, Lb=Lb, reps=REPS)
    return L.boot_slope(df, col[0], col[1], Lb=Lb, reps=REPS)


def f3(r, k=3, scale=1.0):
    if r is None or not np.isfinite(r.get("est", np.nan)):
        return "n/a"
    return f"{r['est']*scale:+.{k}f} [{r['lo']*scale:+.{k}f}, {r['hi']*scale:+.{k}f}]"


def pt(x, k=3, scale=1.0):
    return "n/a" if x is None or not np.isfinite(x) else f"{x*scale:+.{k}f}"


# ------------------------------------------------------------------ null bands
def null_bands(fam):
    fn = os.path.join(OUT, f"null_{fam}.pkl")
    if not os.path.exists(fn):
        return None
    res = pickle.load(open(fn, "rb"))
    by_seed = {}
    for name, seed, s_oos, s_is in res:
        by_seed.setdefault(seed, {})[name] = s_oos
    out = {}
    if fam == "1h":
        vals = []
        for seed, d in sorted(by_seed.items()):
            if len(d) == len(L.FAM_1H):
                vals.append(R.pooled_from_suff([d[n] for n in L.FAM_1H]))
        for tid, *_ in R.PRIMARY:
            v = np.array([x[tid] for x in vals], float)
            out[tid] = (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5)), len(v),
                        float(np.nanmean(v)))
    else:
        for name in L.FAM_ID:
            vals = [R.pooled_from_suff([d[name]]) for seed, d in sorted(by_seed.items()) if name in d]
            for tid, *_ in R.PRIMARY:
                v = np.array([x[tid] for x in vals], float)
                out[(name, tid)] = (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5)), len(v),
                                    float(np.nanmean(v)))
    return out


NB1 = null_bands("1h")
NBI = null_bands("id")


# ------------------------------------------------------------------ primary tests
def primary(version):
    rows = []
    for tid, fam, kind, fr, col in R.PRIMARY:
        df = pool(version, fr)
        ris = est(df[df.sp == 0], kind, col, LB1H)
        roos = est(df[df.sp == 1], kind, col, LB1H)
        per = {}
        for n in L.FAM_1H:
            d = FR[version][n][fr]
            d = d[d.sp == 1]
            if kind == "mean":
                v = d[col].dropna()
                per[n] = (float(v.mean()) if len(v) else np.nan, int(len(v)))
            else:
                dd = d[list(col)].dropna()
                if len(dd) > 30:
                    x, y = dd[col[0]].values, dd[col[1]].values
                    per[n] = (float(np.cov(x, y, ddof=0)[0, 1] / np.var(x)), int(len(dd)))
                else:
                    per[n] = (np.nan, int(len(dd)))
        rows.append(dict(tid=tid, fam=fam, kind=kind, IS=ris, OOS=roos, per=per))
    # Holm within family, BH across all
    fams = sorted(set(r["fam"] for r in rows))
    for f in fams:
        idx = [i for i, r in enumerate(rows) if r["fam"] == f]
        _, adj = AS.holm([rows[i]["OOS"]["p"] for i in idx])
        adj2 = L.holm([rows[i]["OOS"]["p"] for i in idx])
        assert np.allclose(np.nan_to_num(adj), np.nan_to_num(adj2)), "holm mismatch"
        for j, i in enumerate(idx):
            rows[i]["holm"] = float(adj[j])
    _, bh = AS.benjamini_hochberg([r["OOS"]["p"] for r in rows])
    bh2 = L.bh([r["OOS"]["p"] for r in rows])
    assert np.allclose(np.nan_to_num(bh), np.nan_to_num(bh2)), "bh mismatch"
    for i, r in enumerate(rows):
        r["bh"] = float(bh[i])
        nb = NB1.get(r["tid"]) if NB1 else None
        r["null"] = nb
        o, s = r["OOS"], r["IS"]
        c1 = np.isfinite(o["lo"]) and (o["lo"] > 0 or o["hi"] < 0)
        c2 = np.isfinite(s["est"]) and np.sign(s["est"]) == np.sign(o["est"])
        c3 = r["holm"] < 0.05
        c4 = nb is not None and (o["est"] < nb[0] or o["est"] > nb[1])
        r["crit"] = (bool(c1), bool(c2), bool(c3), bool(c4))
        r["pass"] = bool(c1 and c2 and c3 and c4)
    return rows


ROWS = {v: primary(v) for v in ("v1", "v2")}

P("## Primary tests (pooled 1h family; OOS = last 40%; 95% circular day-block bootstrap CI, block 4 days, 2,000 reps)")
P("")
P("Pass = (1) OOS CI excludes 0, (2) IS same sign, (3) Holm-adjusted OOS p < 0.05 within the question, "
  "(4) OOS estimate outside the 20-copy sign-flip null band. Units: Q1 share (S10 − distance-matched baseline); "
  "Q2/Q3/Q4b/Q6 excess y20 in ATR; Q4a P(with trend) − 0.5; Q5 OLS slope of demeaned R20 (ATR) on (pos − 0.5); "
  "Q6R/A first-touch accuracy − drift baseline.")
P("")
P("| Test | n IS / OOS | IS estimate [CI] | OOS estimate [CI] | p OOS | Holm | BH | sign-flip band | criteria 1-4 | PASS | repaired-data OOS [CI] · Holm · pass |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for r1, r2 in zip(ROWS["v1"], ROWS["v2"]):
    nb = r1["null"]
    band = f"[{nb[0]:+.3f}, {nb[1]:+.3f}]" if nb else "n/a"
    crit = "".join("Y" if c else "n" for c in r1["crit"])
    P(f"| {r1['tid']} | {r1['IS']['n']} / {r1['OOS']['n']} | {f3(r1['IS'])} | {f3(r1['OOS'])} | {r1['OOS']['p']:.3g} | "
      f"{r1['holm']:.3g} | {r1['bh']:.3g} | {band} | {crit} | {'**PASS**' if r1['pass'] else 'no'} | "
      f"{f3(r2['OOS'])} · {r2['holm']:.3g} · {'PASS' if r2['pass'] else 'no'} |")
P("")
P("### Per-dataset OOS point estimates (n) — sign consistency")
P("")
P("| Test | " + " | ".join(L.FAM_1H) + " | same sign as pooled |")
P("|---|" + "---|" * (len(L.FAM_1H) + 1))
for r in ROWS["v1"]:
    s = np.sign(r["OOS"]["est"])
    cnt = sum(1 for n in L.FAM_1H if np.isfinite(r["per"][n][0]) and np.sign(r["per"][n][0]) == s)
    P(f"| {r['tid']} | " + " | ".join(f"{r['per'][n][0]:+.3f} ({r['per'][n][1]})" for n in L.FAM_1H) + f" | {cnt}/6 |")
P("")

# ------------------------------------------------------------------ intraday family
P("## Intraday timeframe family (NQ_5m, NQ_15m; same instrument as NQ_1h; block 2 days)")
P("")
P("| Test | NQ_15m IS | NQ_15m OOS [CI] | band | NQ_5m IS | NQ_5m OOS [CI] | band |")
P("|---|---|---|---|---|---|---|")
IDR = {}
for tid, fam, kind, fr, col in R.PRIMARY:
    cells = []
    for n in ["NQ_15m", "NQ_5m"]:
        df = FR["v1"][n][fr]
        ris = est(df[df.sp == 0], kind, col, LBID)
        roos = est(df[df.sp == 1], kind, col, LBID)
        IDR[(n, tid)] = (ris, roos)
        nb = NBI.get((n, tid)) if NBI else None
        band = f"[{nb[0]:+.3f}, {nb[1]:+.3f}]" if nb else "n/a"
        cells += [pt(ris["est"]), f3(roos), band]
    P(f"| {tid} | " + " | ".join(cells) + " |")
P("")


# ------------------------------------------------------------------ secondary: Q1
def pooled_desc(key, names):
    d = [DE[n][key] for n in names if key in DE[n]]
    npiv = sum(x["npiv"] for x in d)
    sess = sum(x["sessions"] for x in d)
    w = np.array([x["npiv"] for x in d], float)
    return dict(npiv=npiv, dens=npiv / sess, lag_mean=float(np.average([x["lag_mean"] for x in d], weights=w)),
                lag_med=float(np.median([x["lag_med"] for x in d])), lag_p90=float(np.average([x["lag_p90"] for x in d], weights=w)),
                alt=float(np.average([x["alt_viol"] for x in d], weights=w)),
                sw=float(np.average([x["swing_mean"] for x in d], weights=w)),
                swm=float(np.average([x["swing_med"] for x in d], weights=w)),
                per100=float(np.average([x["per100"] for x in d], weights=[x["sessions"] for x in d])))


P("## Q1 pivots: lag, density, alternation, swing size (descriptive; all eligible confirmed pivots)")
P("")
P("| Method | family | pivots | lag mean / median / p90 (bars) | pivots per session day | per 100 bars | same-type repeats | swing size mean / median (ATR) |")
P("|---|---|---|---|---|---|---|---|")
for m in R.METH7:
    for fam, names in (("1h", L.FAM_1H), ("NQ_15m", ["NQ_15m"]), ("NQ_5m", ["NQ_5m"])):
        x = pooled_desc("Q1_" + m, names)
        P(f"| {m} | {fam} | {x['npiv']} | {x['lag_mean']:.1f} / {x['lag_med']:.0f} / {x['lag_p90']:.1f} | {x['dens']:.2f} | "
          f"{x['per100']:.2f} | {x['alt']*100:.1f}% | {x['sw']:.2f} / {x['swm']:.2f} |")
P("")
P("### Q1 stability: share traded through within N bars (S_N), distance-matched random level (B_N), difference D_N (pooled 1h, OOS)")
P("")
P("| Method | n OOS | S5 | B5 | D5 [CI] | S10 | B10 | D10 [CI] | S20 | B20 | D20 [CI] | median distance d (ATR) |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in R.METH7:
    df = pool("v1", "Q1_" + m)
    o = df[df.sp == 1]
    cells = []
    for N in (5, 10, 20):
        r = L.boot_mean(o, f"D{N}", Lb=LB1H, reps=REPS)
        cells += [f"{o[f'S{N}'].mean():.3f}", f"{o[f'B{N}'].mean():.3f}", f3(r)]
    P(f"| {m} | {len(o)} | " + " | ".join(cells) + f" | {o.d.median():.2f} |")
P("")
P("Same, intraday OOS (D10 [CI]): " + "; ".join(
    f"{n} {m}: " + f3(L.boot_mean(FR['v1'][n]['Q1_' + m][FR['v1'][n]['Q1_' + m].sp == 1], 'D10', Lb=LBID, reps=REPS))
    for n in ("NQ_15m", "NQ_5m") for m in ("F3", "F5", "ZA3")))
P("")
P("### Q1 pivot density by ET session segment (pivots per 100 bars; NQ; added descriptive A11.5)")
P("")
P("| Series | Method | Asia 18-03 | London 03-09:30 | NY 09:30-16 | post 16-18 |")
P("|---|---|---|---|---|---|")
for n in ("NQ_1h", "NQ_15m", "NQ_5m"):
    for m in ("F3", "F5", "ZA1.5", "ZA3"):
        x = DE[n].get("Q1seg_" + m)
        if x:
            P(f"| {n} | {m} | " + " | ".join(f"{v:.2f}" for v in x["per100"]) + " |")
P("")

# ------------------------------------------------------------------ Q2 secondary
P("## Q2 BOS / CHoCH: close vs wick (pooled 1h, OOS)")
P("")
P("| Pivots | Rule | n | ex5 | ex20 [CI] | ex60 | false5 [Wilson, deff] | ext5 | flip10 | BOS n · ex20 | CHoCH n · ex20 | wick-only n · ex20 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in R.METH5:
    for rule in ("close", "wick"):
        df = pool("v1", f"Q2_{m}_{rule}")
        o = df[df.sp == 1]
        r20 = L.boot_mean(o, "ex20", Lb=LB1H, reps=REPS)
        rf = L.boot_mean(o, "false5", Lb=LB1H, reps=REPS)
        deff = max(1.0, rf["deff"]) if np.isfinite(rf["deff"]) else 1.0
        lo, hi = AS.wilson_ci(o.false5.sum(), len(o), deff=deff)
        b = o[o.lab == 1]
        ch = o[o.lab == 2]
        wo = o[o.wickonly == 1]
        P(f"| {m} | {rule} | {len(o)} | {o.ex5.mean():+.3f} | {f3(r20)} | {o.ex60.mean():+.3f} | {o.false5.mean():.3f} [{lo:.3f}, {hi:.3f}; {deff:.2f}] | "
          f"{o.ext5.mean():.3f} | {o.flip10.mean():.3f} | {len(b)} · {b.ex20.mean():+.3f} | {len(ch)} · {ch.ex20.mean():+.3f} | "
          f"{len(wo)} · {wo.ex20.mean() if len(wo) else np.nan:+.3f} |")
P("")
P("### Q2 paired close − wick (same pivots; joint day bootstrap; Holm over 5)")
P("")
P("| Pivots | Δ ex20 close − wick [CI] | p | Holm | Δ false5 close − wick [CI] | close false5 − ext5 [CI] | BOS − CHoCH ex20 (close) [CI] |")
P("|---|---|---|---|---|---|---|")
pr = []
for m in R.METH5:
    a = pool("v1", f"Q2_{m}_close"); b = pool("v1", f"Q2_{m}_wick")
    a, b = a[a.sp == 1], b[b.sp == 1]
    d20 = L.boot_diff(a, b, "ex20", Lb=LB1H, reps=REPS)
    dfa = L.boot_diff(a, b, "false5", Lb=LB1H, reps=REPS)
    a2 = a.copy(); a2["fme"] = a2.false5 - a2.ext5
    fme = L.boot_mean(a2, "fme", Lb=LB1H, reps=REPS)
    bc = L.boot_diff(a[a.lab == 1], a[a.lab == 2], "ex20", Lb=LB1H, reps=REPS)
    pr.append((m, d20, dfa, fme, bc))
_, hp = AS.holm([x[1]["p"] for x in pr])
for (m, d20, dfa, fme, bc), h in zip(pr, hp):
    P(f"| {m} | {f3(d20)} | {d20['p']:.3g} | {h:.3g} | {f3(dfa)} | {f3(fme)} | {f3(bc)} |")
P("")

# ------------------------------------------------------------------ Q3 secondary
P("## Q3 displacement (pooled 1h, OOS)")
P("")
P("| Definition | share of bars (1h / 15m / 5m) | per day (1h) | n OOS | ex5 | ex20 [CI] | ex60 | matched ex20 [CI] | hit20 − drift | with prior F3 state: n · ex20 | against: n · ex20 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for k in R.DISP:
    df = pool("v1", "Q3_" + k)
    o = df[df.sp == 1]
    sh = [sum(DE[n]["Q3_" + k]["n"] for n in L.FAM_1H) / sum(DE[n]["Q3_" + k]["n"] / DE[n]["Q3_" + k]["share"] for n in L.FAM_1H)]
    sh += [DE[n]["Q3_" + k]["share"] for n in ("NQ_15m", "NQ_5m")]
    pdy = sum(DE[n]["Q3_" + k]["n"] for n in L.FAM_1H) / sum(DE[n]["Q3_" + k]["n"] / DE[n]["Q3_" + k]["per_day"] for n in L.FAM_1H)
    r20 = L.boot_mean(o, "ex20", Lb=LB1H, reps=REPS)
    rm = L.boot_mean(o, "exm20", Lb=LB1H, reps=REPS)
    w = o[o.stwith == 1]; ag = o[o.stwith == -1]
    P(f"| {k} | {sh[0]*100:.1f}% / {sh[1]*100:.1f}% / {sh[2]*100:.1f}% | {pdy:.2f} | {len(o)} | {o.ex5.mean():+.3f} | {f3(r20)} | {o.ex60.mean():+.3f} | "
      f"{f3(rm)} | {o.exh20.mean()*100:+.1f} pp | {len(w)} · {w.ex20.mean():+.3f} | {len(ag)} · {ag.ex20.mean():+.3f} |")
P("")
P("With − against prior structure, ex20 OOS [CI] (joint bootstrap): " + "; ".join(
    f"{k} {f3(L.boot_diff(pool('v1','Q3_'+k)[lambda d: (d.sp==1)&(d.stwith==1)], pool('v1','Q3_'+k)[lambda d: (d.sp==1)&(d.stwith==-1)], 'ex20', Lb=LB1H, reps=REPS))}"
    for k in R.DISP))
P("")

# ------------------------------------------------------------------ Q4 secondary
P("## Q4 compression and range formation")
P("")
P("| Detector | family | ranges | per day | broken ≤20 / ≤50 / ≤100 bars | P(up break) | median bars to break | median box width (ATR) |")
P("|---|---|---|---|---|---|---|---|")
for det in R.DETS:
    for fam, names in (("1h", L.FAM_1H), ("NQ_15m", ["NQ_15m"]), ("NQ_5m", ["NQ_5m"])):
        d = [DE[n]["Q4_" + det] for n in names]
        w = np.array([x["nranges"] for x in d], float)
        av = lambda k: float(np.average([x[k] for x in d], weights=w))  # noqa: E731
        P(f"| {det} | {fam} | {int(w.sum())} | {sum(x['nranges'] for x in d) / sum(x['nranges'] / x['per_day'] for x in d):.2f} | "
          f"{av('br20')*100:.1f}% / {av('br50')*100:.1f}% / {av('br100')*100:.1f}% | {av('pup'):.3f} | {np.median([x['dur_med'] for x in d]):.0f} | "
          f"{np.median([x['width_atr_med'] for x in d]):.2f} |")
P("")
P("| Detector | n OOS | P(break with prior 20-bar trend) [CI] | drift-adjusted expectation | nearer edge first − geometry [CI] | ex5 | ex20 [CI] | ex60 | false5 | ext5 | false5 − ext5 [CI] | post-break range/ATR − random [CI] | − ATR-decile matched [CI] |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for det in R.DETS:
    df = pool("v1", "Q4_" + det)
    o = df[df.sp == 1]
    rwt = L.boot_mean(o, "wt", Lb=LB1H, reps=REPS)
    ow = o.dropna(subset=["wt"])
    fu, ft_ = (ow.dir > 0).mean(), (ow.trend > 0).mean()
    expd = fu * ft_ + (1 - fu) * (1 - ft_)
    rn = L.boot_mean(o, "hitnear", Lb=LB1H, reps=REPS)
    r20 = L.boot_mean(o, "ex20", Lb=LB1H, reps=REPS)
    rf = L.boot_mean(o, "fme", Lb=LB1H, reps=REPS)
    rx = L.boot_mean(o, "rrx", Lb=LB1H, reps=REPS)
    rxm = L.boot_mean(o, "rrxm", Lb=LB1H, reps=REPS)
    P(f"| {det} | {len(o)} | {rwt['est']+0.5:.3f} [{rwt['lo']+0.5:.3f}, {rwt['hi']+0.5:.3f}] | {expd:.3f} | {f3(rn)} | {o.ex5.mean():+.3f} | {f3(r20)} | {o.ex60.mean():+.3f} | "
      f"{o.false5.mean():.3f} | {o.ext5.mean():.3f} | {f3(rf)} | {f3(rx, 2)} | {f3(rxm, 2)} |")
P("")

# ------------------------------------------------------------------ Q5 secondary
P("## Q5 premium / discount (pooled 1h; slope of demeaned R_H in ATR on pos − 0.5; + = momentum, − = reversion)")
P("")
P("| Range | share of bars inside | n OOS | slope H20 OOS [CI] | slope H20 | z20 | slope H60 OOS [CI] | H60 | z20 | IS slope H20 | quintile means of y20 OOS (Q1 discount … Q5 premium) |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for nm in R.PDR:
    df = pool("v1", "Q5_" + nm)
    o = df[df.sp == 1]
    i = df[df.sp == 0]
    s20 = L.boot_slope(o, "x", "y20", Lb=LB1H, reps=REPS)
    s20z = L.boot_slope(o, "x", "y20", zcol="z20", Lb=LB1H, reps=REPS)
    s60 = L.boot_slope(o, "x", "y60", Lb=LB1H, reps=REPS)
    s60z = L.boot_slope(o, "x", "y60", zcol="z20", Lb=LB1H, reps=REPS)
    si = L.boot_slope(i, "x", "y20", Lb=LB1H, reps=200)
    inside = np.average([DE[n]["Q5_" + nm]["inside"] for n in L.FAM_1H], weights=[DE[n]["Q5_" + nm]["n"] for n in L.FAM_1H])
    qm = o.groupby("q").y20.mean().reindex(range(5))
    P(f"| {nm} | {inside*100:.0f}% | {len(o)} | {f3(s20)} | | {f3(s20z)} | {f3(s60)} | | {f3(s60z)} | {pt(si['est'])} | "
      + " / ".join(f"{v:+.3f}" for v in qm.values) + " |")
P("")
P("Intraday Q5 slope H20 OOS [CI] (raw / controlling z20): " + "; ".join(
    f"{n} {nm}: {f3(L.boot_slope(FR['v1'][n]['Q5_'+nm][FR['v1'][n]['Q5_'+nm].sp==1], 'x', 'y20', Lb=LBID, reps=REPS))} / "
    f"{f3(L.boot_slope(FR['v1'][n]['Q5_'+nm][FR['v1'][n]['Q5_'+nm].sp==1], 'x', 'y20', zcol='z20', Lb=LBID, reps=REPS))}"
    for n in ("NQ_15m", "NQ_5m") for nm in R.PDR))
P("")

# ------------------------------------------------------------------ Q6 secondary
P("## Q6 which side first vs direction (pooled 1h, OOS)")
P("")
o = pool("v1", "Q6R_F3")
o = o[o.sp == 1]
rr = L.boot_mean(o, "exft", Lb=LB1H, reps=REPS)
P(f"Replication (F3 close-rule state calls the first-touched side of C ± 1.5 ATR within 30 bars): accuracy {o.hitft.mean():.4f}, "
  f"minus drift baseline {f3(rr, 4)}, n {len(o)} bars (heavily overlapping).")
P("")
P("| State | n OOS bars | ex5 | ex20 [CI] | ex60 | hit20 − drift [CI] |")
P("|---|---|---|---|---|---|")
for s in R.STATES:
    df = pool("v1", "Q6_" + s)
    o = df[df.sp == 1]
    r20 = L.boot_mean(o, "ex20", Lb=LB1H, reps=REPS)
    rh = L.boot_mean(o, "exh20", Lb=LB1H, reps=REPS)
    P(f"| {s} | {len(o)} | {o.ex5.mean():+.3f} | {f3(r20)} | {o.ex60.mean():+.3f} | {f3(rh, 1, 100)} pp |")
P("")

# ------------------------------------------------------------------ A11.3 swing CHoCH
P("## A11.3 engine swing machine (f_structure port, pivot length 3)")
P("")
P("| Event | n IS / OOS | first-touch continuation OOS | − drift [CI] | IS − drift | ex20 OOS [CI] |")
P("|---|---|---|---|---|---|")
for k in ("A_SCHOCH", "A_SBOS"):
    df = pool("v1", k)
    o, i = df[df.sp == 1], df[df.sp == 0]
    r = L.boot_mean(o, "exft", Lb=LB1H, reps=REPS)
    r20 = L.boot_mean(o, "ex20", Lb=LB1H, reps=REPS)
    hit = (o.ft == o.dir)[o.ft.isin([1, -1])].mean()
    P(f"| {k} | {len(i)} / {len(o)} | {hit:.3f} | {f3(r)} | {i.exft.mean():+.3f} | {f3(r20)} |")
df = pool("v1", "A_SBIAS")
o = df[df.sp == 1]
P(f"| A_SBIAS (every bar) | – / {len(o)} | – | – | – | {f3(L.boot_mean(o, 'ex20', Lb=LB1H, reps=REPS))} |")
P("")

# ------------------------------------------------------------------ dump
def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


json.dump(clean(dict(primary=ROWS, intraday={f"{k[0]}|{k[1]}": v for k, v in IDR.items()},
                     null1h=NB1, nullid={f"{k[0]}|{k[1]}": v for k, v in (NBI or {}).items()})),
          open(os.path.join(OUT, "results.json"), "w"), indent=1)
open(os.path.join(OUT, "tables.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
