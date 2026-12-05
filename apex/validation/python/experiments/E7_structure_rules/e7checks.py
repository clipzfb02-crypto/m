"""E7 verification checks run after the primary results (labelled post-hoc in the report, section C):
1. sign-flip null bands for key SECONDARY statistics (same 20 copies / seeds as the primary null);
2. robustness of the one clean pass (Q3 DB2.0): without BTC, a finer size-matched baseline, winsorised mean,
   per-year stability;
3. per-dataset IS/OOS and per-year slopes for Q5 PD_F3 (regime dependence);
4. per-year Q1 F3 D10 and Q2 close false5 - ext5.
Writes out/checks.md and out/null_sec_1h.pkl."""
import os
import sys
import pickle
import numpy as np
import pandas as pd
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402
import e7run as R  # noqa: E402

OUT = L.OUT
SEC = []
for m in R.METH7:
    SEC += [("Q1_" + m, "D5"), ("Q1_" + m, "D20")]
for m in R.METH5:
    SEC += [(f"Q2_{m}_close", "false5"), (f"Q2_{m}_close", "fme"), (f"Q2_{m}_close", "flip10"),
            (f"Q2_{m}_wick", "false5"), (f"Q2_{m}_wick", "flip10")]
for d in R.DISP:
    SEC += [("Q3_" + d, "exm20"), ("Q3_" + d, "exh20")]
for d in R.DETS:
    SEC += [("Q4_" + d, "hitnear"), ("Q4_" + d, "fme"), ("Q4_" + d, "rrx"), ("Q4_" + d, "rrxm")]
for s in R.STATES:
    SEC += [("Q6_" + s, "exh20")]
SEC += [("A_SCHOCH", "ex20"), ("A_SBOS", "exft"), ("A_SBIAS", "ex20"), ("A_SBIAS", "exh20")]


def col(df, c):
    if c == "fme" and "fme" not in df:
        return (df["false5"] - df["ext5"])
    return df[c]


def suff_sec(F):
    out = {}
    for fr, c in SEC:
        df = F[fr]
        df = df[df.sp == 1]
        v = col(df, c).dropna().values
        out[(fr, c)] = (float(v.sum()), float(len(v)))
    return out


def job(args):
    name, seed = args
    ds = L.load_real(name)
    sf = L.signflip(ds, 1000 + seed)
    F, _ = R.analyze(sf, full=False, seed=11 + seed)
    return name, seed, suff_sec(F)


def fr(version, frame, names=L.FAM_1H):
    return pd.concat([pickle.load(open(os.path.join(OUT, f"frames_{version}_{n}.pkl"), "rb"))[frame] for n in names],
                     ignore_index=True)


def f3(r, k=3):
    return "n/a" if not np.isfinite(r["est"]) else f"{r['est']:+.{k}f} [{r['lo']:+.{k}f}, {r['hi']:+.{k}f}]"


if __name__ == "__main__":
    md = []
    fn = os.path.join(OUT, "null_sec_1h.pkl")
    if not os.path.exists(fn):
        jobs = [(n, s) for s in range(R.NSEED) for n in L.FAM_1H]
        with Pool(int(os.environ.get("E7_PROC", "3"))) as p:
            res = list(p.imap_unordered(job, jobs))
        pickle.dump(res, open(fn, "wb"))
    res = pickle.load(open(fn, "rb"))
    by = {}
    for name, seed, s in res:
        by.setdefault(seed, {})[name] = s
    md.append("## C1. Sign-flip null bands for secondary statistics (pooled 1h OOS; 20 copies)")
    md.append("")
    md.append("| Frame | Statistic | real OOS [CI] | null mean | null 2.5-97.5% | real − null mean | outside band |")
    md.append("|---|---|---|---|---|---|---|")
    for frm, c in SEC:
        vals = []
        for seed, d in sorted(by.items()):
            A = np.array([d[n][(frm, c)] for n in L.FAM_1H]).sum(0)
            vals.append(A[0] / A[1] if A[1] else np.nan)
        vals = np.array(vals)
        df = fr("v1", frm)
        df = df[df.sp == 1].copy()
        df["_v"] = col(df, c)
        r = L.boot_mean(df, "_v", Lb=4)
        lo, hi = np.nanpercentile(vals, [2.5, 97.5])
        md.append(f"| {frm} | {c} | {f3(r)} | {np.nanmean(vals):+.3f} | [{lo:+.3f}, {hi:+.3f}] | {r['est'] - np.nanmean(vals):+.3f} | "
                  f"{'yes' if (r['est'] < lo or r['est'] > hi) else 'no'} |")
    md.append("")

    # ---- C2 DB2.0 robustness
    md.append("## C2. Robustness of Q3 DB2.0 (body ≥ 2·ATR[1], body/range ≥ 0.6)")
    md.append("")
    allf = {n: pickle.load(open(os.path.join(OUT, f"frames_v1_{n}.pkl"), "rb")) for n in L.FAM_1H}
    d = pd.concat([allf[n]["Q3_DB2.0"] for n in L.FAM_1H], ignore_index=True)
    nob = d[d.ds != "BTC_1h"]
    for lab, x in (("all 1h", d), ("1h without BTC", nob), ("BTC only", d[d.ds == "BTC_1h"])):
        md.append(f"- {lab}: IS {f3(L.boot_mean(x[x.sp == 0], 'ex20'))} (n {int((x.sp == 0).sum())}); "
                  f"OOS {f3(L.boot_mean(x[x.sp == 1], 'ex20'))} (n {int((x.sp == 1).sum())})")
    # winsorised and hit
    d2 = d.copy()
    d2["exw"] = np.clip(d2.y20, -10, 10) - (d2.y20 - d2.ex20)
    md.append(f"- winsorised at ±10 ATR, OOS: {f3(L.boot_mean(d2[d2.sp == 1], 'exw'))}; hit20 − drift OOS "
              f"{f3(L.boot_mean(d2[d2.sp == 1], 'exh20'))}")
    # finer size-matched baseline: non-DB2.0 bars with the same direction and |r1| in the same bin
    rows = []
    for n in L.FAM_1H:
        ds = L.load_real(n)
        body = np.abs(ds.c - ds.o)
        rngb = ds.h - ds.l
        ratio = np.where(rngb > 0, body / np.where(rngb > 0, rngb, 1), 0)
        atrp = np.concatenate([[np.nan], ds.atr[:-1]])
        dirc = np.sign(ds.c - ds.o)
        with np.errstate(invalid="ignore"):
            ev = (body >= 2.0 * atrp) & (ratio >= 0.6) & (dirc != 0)
        r1 = ds.r1
        bins = np.array([0, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, np.inf])
        b = np.digitize(np.abs(np.nan_to_num(r1)), bins) - 1
        sg = np.sign(np.nan_to_num(r1))
        for s in (0, 1):
            pool = (ds.sp == s) & ~ev & np.isfinite(ds.R[20])
            cm = {}
            for bb in range(len(bins) - 1):
                for g in (-1, 1):
                    k = pool & (b == bb) & (sg == g)
                    cm[(bb, g)] = (ds.R[20][k].mean() if k.sum() >= 30 else np.nan, int(k.sum()))
            idx = np.flatnonzero(ev & (ds.sp == s))
            for t in idx:
                m_, cnt = cm[(b[t], sg[t])]
                if sg[t] == dirc[t] and np.isfinite(m_):
                    rows.append(dict(ds=n, day=ds.sess[t], sp=s, exf=dirc[t] * (ds.R[20][t] - m_), b=b[t]))
    xf = pd.DataFrame(rows)
    md.append(f"- size-matched (same sign and |1-bar return| bin of 0.5 ATR width among non-DB2.0 bars): IS "
              f"{f3(L.boot_mean(xf[xf.sp == 0], 'exf'))}; OOS {f3(L.boot_mean(xf[xf.sp == 1], 'exf'))} (n {int((xf.sp == 1).sum())})")
    # per year, every bar (fixed rule, no fitting): BTC and NQ
    md.append("")
    md.append("| Year | BTC n | BTC mean ex20 | NQ_1h n | NQ_1h mean ex20 | CME 1h (ES/YM/RTY/CL) n | mean ex20 |")
    md.append("|---|---|---|---|---|---|---|")
    yrs = {}
    for n in L.FAM_1H:
        ds = L.load_real(n)
        x = allf[n]["Q3_DB2.0"]
        yy = pd.to_datetime(ds.ts[x.t.values]).year
        key = "BTC" if n == "BTC_1h" else ("NQ" if n == "NQ_1h" else "CME")
        for y, v in zip(yy, x.ex20.values):
            yrs.setdefault((y, key), []).append(v)
    for y in sorted(set(k[0] for k in yrs)):
        cells = []
        for key in ("BTC", "NQ", "CME"):
            v = yrs.get((y, key), [])
            cells += [str(len(v)), f"{np.mean(v):+.3f}" if len(v) else "–"]
        md.append(f"| {y} | " + " | ".join(cells) + " |")
    md.append("")

    # ---- C3 Q5 PD_F3 regime dependence
    md.append("## C3. Q5 PD_F3 slope by dataset and split, and by year (H = 20)")
    md.append("")
    md.append("| Dataset | IS slope [CI] | OOS slope [CI] |")
    md.append("|---|---|---|")
    for n in L.FAM_1H:
        x = allf[n]["Q5_PD_F3"]
        md.append(f"| {n} | {f3(L.boot_slope(x[x.sp == 0], 'x', 'y20', reps=500))} | {f3(L.boot_slope(x[x.sp == 1], 'x', 'y20', reps=500))} |")
    md.append("")
    md.append("| Year | BTC slope | NQ_1h slope | CME (ES/YM/RTY/CL) slope |")
    md.append("|---|---|---|---|")
    yr = {}
    for n in L.FAM_1H:
        ds = L.load_real(n)
        x = allf[n]["Q5_PD_F3"].copy()
        x["yr"] = pd.to_datetime(ds.ts[x.t.values]).year
        key = "BTC" if n == "BTC_1h" else ("NQ" if n == "NQ_1h" else "CME")
        x["key"] = key
        yr[n] = x
    xx = pd.concat(yr.values())
    for y in sorted(xx.yr.unique()):
        cells = []
        for key in ("BTC", "NQ", "CME"):
            s = xx[(xx.yr == y) & (xx.key == key)]
            if len(s) > 500:
                r = L.boot_slope(s, "x", "y20", reps=300)
                cells.append(f"{r['est']:+.2f} [{r['lo']:+.2f}, {r['hi']:+.2f}] (n {len(s)})")
            else:
                cells.append("–")
        md.append(f"| {y} | " + " | ".join(cells) + " |")
    md.append("")

    # ---- C4 per-year Q1 F3 D10 and Q2 close fme (F3)
    md.append("## C4. Per-year stability (all bars, fixed rules): Q1 F3 D10 and Q2 F3-close false5 − ext5")
    md.append("")
    md.append("| Year | Q1 F3 D10 BTC (n) | Q1 F3 D10 NQ+CME (n) | Q2 F3-close fme BTC (n) | fme NQ+CME (n) |")
    md.append("|---|---|---|---|---|")
    acc = {}
    for n in L.FAM_1H:
        ds = L.load_real(n)
        key = "BTC" if n == "BTC_1h" else "IDX"
        a = allf[n]["Q1_F3"]
        for y, v in zip(pd.to_datetime(ds.ts[a.t.values]).year, a.D10.values):
            acc.setdefault((y, key, "q1"), []).append(v)
        b = allf[n]["Q2_F3_close"]
        for y, v in zip(pd.to_datetime(ds.ts[b.t.values]).year, (b.false5 - b.ext5).values):
            acc.setdefault((y, key, "q2"), []).append(v)
    for y in sorted(set(k[0] for k in acc)):
        cells = []
        for q in ("q1", "q2"):
            for key in ("BTC", "IDX"):
                v = acc.get((y, key, q), [])
                cells.append(f"{np.mean(v):+.3f} ({len(v)})" if len(v) else "–")
        md.append(f"| {y} | " + " | ".join(cells) + " |")
    md.append("")
    open(os.path.join(OUT, "checks.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))
