"""R10 red-team (third pass, 2026-12-01): two checks not covered by the earlier R10 scripts.

Written before running; post-hoc for E7 (chosen by R10), reported as diagnostics, not verdicts.

(1) Block-length sensitivity of the registered verdicts.
    E7 bootstraps circular blocks of 4 event-days (1h family). Overlapping 20/60-bar horizons are covered, but
    slower dependence (volatility regimes, premium/discount regimes, the every-bar Q6 state) may need longer
    blocks. For every primary test of the questions that hold a registered PASS (Q1, Q3, Q4) and for the
    secondary statistics the report leans on (Q6 hit20 - drift, Q2 close-rule false5 - ext5), the pooled 1h OOS
    estimate is re-bootstrapped with blocks of 4, 10, 20 and 40 event-days (2,000 reps, same seed), and Holm is
    re-applied within each question.
    Reading rule (fixed now): a registered PASS is "block-fragile" if at Lb = 20 its OOS CI includes 0 or its
    Holm-adjusted p >= 0.05.

(2) Tick ties on the intraday corroboration (NQ_5m, NQ_15m), Q1 F3 / F5.
    The report cites NQ 5m F3/F5 as outside their sign-flip null bands. NQ trades on a 0.25 grid, and 5m bars are
    small relative to the tick, so a later high can equal the pivot exactly far more often than on 1h. E7 counts
    a tie as "held" (strict >), while the continuous sign-flip null has no ties.
    Statistics per dataset (OOS): tie share, D_gt (registered), D_ge (touch = through), D_mid, each with the exact
    distance-matched baseline. Null: the same 20 seeds as `e7run.py null id` (1000-1019) on continuous prices,
    and the same null with prices rounded to a grid that is the same FRACTION of price as NQ's real 0.25 tick at
    that bar (grid_t = 0.25 * C_null,t / C_real,t), so that the null's tie mass matches the real grid.
    Reading rule (fixed now): the intraday corroboration stands only if real D_gt is below the 2.5% point of the
    grid-rounded null (the like-for-like comparison).
Run: python r10b_blocklen_intraday.py  -> out/r10b_blocklen.md, out/r10b_intraday_ties.md, out/r10b.json
"""
import os
import sys
import json
import pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402
import e7run as R  # noqa: E402
from r10_q1_ties import q1_frame  # noqa: E402  (exact distance-matched baseline; audited in the second pass)

OUT = L.OUT
LBS = (4, 10, 20, 40)
REPS = 2000
NSEED = 20


def load(name):
    return pickle.load(open(os.path.join(OUT, f"frames_v1_{name}.pkl"), "rb"))


def blocklen():
    FR = {n: load(n) for n in L.FAM_1H}
    tests = [t for t in R.PRIMARY if t[1] in ("Q1", "Q3", "Q4")]
    rows = {}
    for tid, fam, kind, fr, col in tests:
        df = pd.concat([FR[n][fr] for n in L.FAM_1H], ignore_index=True)
        d1, d0 = df[df.sp == 1], df[df.sp == 0]
        rows[tid] = dict(fam=fam, IS=float(d0[col].mean()),
                         r={Lb: L.boot_mean(d1, col, Lb=Lb, reps=REPS) for Lb in LBS})
    for Lb in LBS:
        for fam in ("Q1", "Q3", "Q4"):
            ids = [t for t in rows if rows[t]["fam"] == fam]
            adj = L.holm([rows[t]["r"][Lb]["p"] for t in ids])
            for t, a in zip(ids, adj):
                rows[t]["r"][Lb]["holm"] = float(a)
    sec = {}
    for st in ("F3", "F5", "ZA3", "HTF"):
        df = pd.concat([FR[n]["Q6_" + st] for n in L.FAM_1H], ignore_index=True)
        d1 = df[df.sp == 1]
        sec[f"Q6_{st} hit20-drift"] = {Lb: L.boot_mean(d1, "exh20", Lb=Lb, reps=REPS) for Lb in LBS}
    for m in ("F2", "F3", "F5", "ZA1.5"):
        df = pd.concat([FR[n][f"Q2_{m}_close"] for n in L.FAM_1H], ignore_index=True)
        df = df.assign(fme=df.false5 - df.ext5)
        d1 = df[df.sp == 1]
        sec[f"Q2_{m}_close false5-ext5"] = {Lb: L.boot_mean(d1, "fme", Lb=Lb, reps=REPS) for Lb in LBS}
    df = pd.concat([FR[n]["Q5_PD_F3"] for n in L.FAM_1H], ignore_index=True)
    sec["Q5_PD_F3 slope"] = {Lb: L.boot_slope(df[df.sp == 1], "x", "y20", Lb=Lb, reps=REPS) for Lb in LBS}

    lines = ["| test | IS | OOS est | CI Lb=4 · Holm | CI Lb=10 · Holm | CI Lb=20 · Holm | CI Lb=40 · Holm | "
             "registered PASS | block-fragile (Lb=20) |", "|---|---|---|---|---|---|---|---|---|"]
    reg = {"Q1_F2", "Q1_F3", "Q1_F5", "Q1_ZP1.5", "Q3_DB2.0", "Q4a_NR7"}
    out = {}
    for t, v in rows.items():
        cells = []
        for Lb in LBS:
            r = v["r"][Lb]
            cells.append(f"[{r['lo']:+.3f}, {r['hi']:+.3f}] · {r['holm']:.3g}")
        r20 = v["r"][20]
        frag = (r20["lo"] <= 0 <= r20["hi"]) or r20["holm"] >= 0.05
        lines.append(f"| {t} | {v['IS']:+.3f} | {v['r'][4]['est']:+.3f} | " + " | ".join(cells) +
                     f" | {'PASS' if t in reg else ''} | {('yes' if frag else 'no') if t in reg else ''} |")
        out[t] = {str(Lb): {k: float(x) for k, x in v["r"][Lb].items()} for Lb in LBS}
    lines += ["", "Secondary statistics the report leans on (pooled 1h OOS):", "",
              "| statistic | est | CI Lb=4 | CI Lb=10 | CI Lb=20 | CI Lb=40 |", "|---|---|---|---|---|---|"]
    for k, v in sec.items():
        lines.append(f"| {k} | {v[4]['est']:+.4f} | " +
                     " | ".join(f"[{v[Lb]['lo']:+.4f}, {v[Lb]['hi']:+.4f}]" for Lb in LBS) + " |")
        out[k] = {str(Lb): {kk: float(x) for kk, x in v[Lb].items()} for Lb in LBS}
    return lines, out


def grid_round(ds_null, ds_real, tick, name):
    """Grid = the same fraction of price as NQ's real 0.25 tick, held CONSTANT within each session (a bar-by-bar
    grid puts neighbouring bars on different grids, so exact ties could never occur: first run, corrected)."""
    ratio = pd.Series(ds_null.c / ds_real.c).groupby(ds_real.sess).transform("median").values
    g = tick * ratio
    o, h, l, c = (np.round(x / g) * g for x in (ds_null.o, ds_null.h, ds_null.l, ds_null.c))
    return L.DS(name, o, h, l, c, ds_real.sess, ds_real.guard)


def intraday_ties():
    lines = ["| dataset | pivots | n OOS | tie share | D_gt (registered) [CI] | D_ge [CI] | D_mid | "
             "null cont. mean [band] (tie) | null grid mean [band] (tie) | D_gt below cont. band | "
             "D_gt below grid band |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    out = {}
    for name in ("NQ_15m", "NQ_5m"):
        ds = L.load_real(name)
        tick = ds.meta["tick"]
        real = {m: q1_frame(ds, m) for m in ("F3", "F5")}
        nc = {m: [] for m in real}
        ng = {m: [] for m in real}
        for s in range(NSEED):
            sf = L.signflip(ds, 1000 + s)          # the seeds of `e7run.py null id`
            sg = grid_round(sf, ds, tick, sf.name + "_grid")
            for m in real:
                fc = q1_frame(sf, m)
                fc = fc[fc.sp == 1]
                nc[m].append((fc.D_gt.mean(), fc.tie.mean()))
                fg = q1_frame(sg, m)
                fg = fg[fg.sp == 1]
                ng[m].append((fg.D_gt.mean(), fg.tie.mean()))
            print("seed", name, s, flush=True)
        Lb = L.block_len(ds.bars_per_sess)
        for m, df in real.items():
            d1 = df[df.sp == 1]
            rg, re_ = L.boot_mean(d1, "D_gt", Lb=Lb, reps=REPS), L.boot_mean(d1, "D_ge", Lb=Lb, reps=REPS)
            vc = np.array([x[0] for x in nc[m]]); tc = np.mean([x[1] for x in nc[m]])
            vg = np.array([x[0] for x in ng[m]]); tg = np.mean([x[1] for x in ng[m]])
            bc, bg = np.percentile(vc, [2.5, 97.5]), np.percentile(vg, [2.5, 97.5])
            lines.append(f"| {name} | {m} | {len(d1)} | {100 * d1.tie.mean():.2f}% | {L.fmt(rg, 2, True)} | "
                         f"{L.fmt(re_, 2, True)} | {100 * d1.D_mid.mean():+.2f} | "
                         f"{100 * vc.mean():+.2f} [{100 * bc[0]:+.2f}, {100 * bc[1]:+.2f}] ({100 * tc:.2f}%) | "
                         f"{100 * vg.mean():+.2f} [{100 * bg[0]:+.2f}, {100 * bg[1]:+.2f}] ({100 * tg:.2f}%) | "
                         f"{'yes' if rg['est'] < bc[0] else 'no'} | {'yes' if rg['est'] < bg[0] else 'no'} |")
            out[f"{name}|{m}"] = dict(tie=float(d1.tie.mean()), D_gt={k: float(v) for k, v in rg.items()},
                                      D_ge={k: float(v) for k, v in re_.items()}, D_mid=float(d1.D_mid.mean()),
                                      null_cont=vc.tolist(), null_cont_tie=float(tc),
                                      null_grid=vg.tolist(), null_grid_tie=float(tg))
    return lines, out


if __name__ == "__main__":
    which = sys.argv[1:] or ["block", "ties"]
    res = {}
    if "block" in which:
        lb_lines, res["block"] = blocklen()
        open(os.path.join(OUT, "r10b_blocklen.md"), "w").write("\n".join(lb_lines) + "\n")
        print("\n".join(lb_lines), flush=True)
    if "ties" in which:
        t_lines, res["ties"] = intraday_ties()
        open(os.path.join(OUT, "r10b_intraday_ties.md"), "w").write("\n".join(t_lines) + "\n")
        print("\n".join(t_lines), flush=True)
    fn = os.path.join(OUT, "r10b.json")
    old = json.load(open(fn)) if os.path.exists(fn) else {}
    old.update(res)
    json.dump(old, open(fn, "w"), indent=1)
