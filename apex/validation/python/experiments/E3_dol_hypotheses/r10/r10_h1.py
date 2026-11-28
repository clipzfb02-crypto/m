# R10: independent re-implementation of E3 H1a/H1b/H1c (prior-day extremes), from raw files, without e3lib.
# Also: (i) roll-contaminated days excluded as a robustness check; (ii) a second chronological split (50/50)
# as a walk-forward check that E3 did not run.
import sys, json
import numpy as np, pandas as pd
import r10lib as R

OUT = R.OUT
rows = []
for tf, names in (("1h", ["NQ", "ES", "YM", "RTY", "CL", "BTC"]), ("5m", ["NQL", "NQ", "ES", "YM", "RTY", "CL"])):
    for nm in names:
        df = R.load(nm, tf)
        h, l, c, o = df.high.values, df.low.values, df.close.values, df.open.values
        atr, seg, day = df.atr.values, df.seg.values, df.day.values
        n = len(df); nd = day.max() + 1
        H = 552 if tf == "5m" else (48 if nm == "BTC" else 46)
        step = 5 if tf == "5m" else 60
        tmin = (df.t.dt.hour * 60 + df.t.dt.minute).values
        fb = np.r_[0, np.flatnonzero(np.diff(day)) + 1]; lb = np.r_[fb[1:] - 1, n - 1]
        bad = R.roll_bad_mask(df, nm, tf)
        surf = {}
        for frac in (0.6, 0.5):
            oos0 = int(nd * frac)
            rng = np.random.default_rng(2024)
            cand = np.arange(200, fb[oos0] - H - 1)
            surf[frac] = (oos0, R.MC(df, np.sort(rng.choice(cand, size=min(3000, len(cand)), replace=False)), H, R.TICK[nm]))
        for D in range(2, nd):
            a, b = fb[D - 1], lb[D - 1]
            if seg[a] != seg[b] or seg[b] != seg[fb[D]]:
                continue
            PH, PL = h[a:b + 1].max(), l[a:b + 1].min()
            pdir = np.sign(c[b] - o[a])
            decs = {"E_open": fb[D]}
            k = np.flatnonzero((tmin[fb[D]:lb[D] + 1] <= 570) & (tmin[fb[D]:lb[D] + 1] + step > 570))
            if len(k):
                decs["E_ny"] = fb[D] + k[0]
            for ev, t in decs.items():
                if h[fb[D]:t + 1].max() > PH or l[fb[D]:t + 1].min() < PL or not (PL < c[t] < PH):
                    continue
                e = t + 1
                while e < n and e <= t + H and seg[e] == seg[t]:
                    e += 1
                hu = np.flatnonzero(h[t + 1:e] > PH); hd = np.flatnonzero(l[t + 1:e] < PL)
                iu = hu[0] if len(hu) else 10 ** 9; idn = hd[0] if len(hd) else 10 ** 9
                full = (e == t + H + 1)
                if iu == idn == 10 ** 9:
                    if not full:
                        continue
                    race = 9
                elif iu == idn:
                    race = 0
                else:
                    race = 1 if iu < idn else -1
                du, dd = (PH - c[t]) / atr[t], (c[t] - PL) / atr[t]
                rec = dict(ds=nm, tf=tf, ev=ev, day=D, t=t, du=du, dd=dd, race=race, eod=c[lb[D]] - c[t], pdir=pdir,
                           ru=float(iu < 10 ** 9), rd=float(idn < 10 ** 9), roll_bad=bool(bad[t:min(n, t + H + 1)].any()))
                for frac, (oos0, S) in surf.items():
                    tag = f"{int(frac * 100)}"
                    pu, pn = S.race(du, dd)
                    rec[f"pu_{tag}"] = pu; rec[f"pr_up_{tag}"] = S.reach(du, True); rec[f"pr_dn_{tag}"] = S.reach(dd, False)
                    rec[f"oos_{tag}"] = D >= oos0 + 3; rec[f"is_{tag}"] = D + 2 < oos0
                rows.append(rec)
        print(nm, tf, "done", sum(1 for r in rows if r["ds"] == nm and r["tf"] == tf), flush=True)
A = pd.DataFrame(rows)
A.to_pickle(OUT + "r10_h1_rows.pkl")


def summ(s, tag):
    res = s[s.race.isin([1, -1])]
    near_up = res.du < res.dd
    nf = np.where(near_up, res.race == 1, res.race == -1).astype(float)
    pn = np.where(near_up, res[f"pu_{tag}"], 1 - res[f"pu_{tag}"])
    blk = res.ds.map({k: i for i, k in enumerate(sorted(A.ds.unique()))}).values * 100000 + res.day.values
    m, lo, hi, se = R.boot_mean(nf - pn, blk)
    dr = s[s.eod != 0]
    acc = (np.sign(dr.eod) == np.where(dr.du < dr.dd, 1, -1)).astype(float)
    y = np.r_[s.ru, s.rd]; p = np.r_[s[f"pr_up_{tag}"], s[f"pr_dn_{tag}"]]
    b2 = s.ds.map({k: i for i, k in enumerate(sorted(A.ds.unique()))}).values * 100000 + s.day.values
    mr, lor, hir, _ = R.boot_mean(y - p, np.r_[b2, b2])
    return (f"n={len(s):5d} res={len(res):5d} near-first {100*nf.mean():.1f}% base {100*pn.mean():.1f}% edge {100*m:+.2f} [{100*lo:+.2f},{100*hi:+.2f}]"
            f" | H1b acc {100*acc.mean():.1f}% (n={len(dr)}) | H1c edge {100*mr:+.2f} [{100*lor:+.2f},{100*hir:+.2f}]")


lines = []
for tag in ("60", "50"):
    for tf in ("1h", "5m"):
        for ev in ("E_open", "E_ny"):
            for part in ("IS", "OOS"):
                s = A[(A.tf == tf) & (A.ev == ev) & A[f"{part.lower()}_{tag}"]]
                lines.append(f"split {tag}/{100-int(tag)} {tf} {ev:6s} {part:3s} ALL      " + summ(s, tag))
                if tag == "60" and part == "OOS":
                    s2 = s[~s.roll_bad]
                    lines.append(f"split {tag}/{100-int(tag)} {tf} {ev:6s} {part:3s} no-roll  " + summ(s2, tag))
txt = "\n".join(lines)
print(txt)
open(OUT + "r10_h1_results.txt", "w").write(txt)
