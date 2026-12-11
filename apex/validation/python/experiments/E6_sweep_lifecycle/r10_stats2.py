# R10 red-team (E6): robustness of the report's POSITIVE level effects to the dependence model.
# (a) same-bar close-back-inside excess h0 (real matched - placebo, T5b) and (b) the reaction-by-age contrast (B.6b),
# with moving-block day bootstraps of 1/2 (base), 5 and 10 days, and with placebos clustered on their OWN date instead
# of the paired real event's date. Own bootstrap code (r10_stats.MB). Usage: r10_stats2.py [frames_dir]
import pickle, sys
import numpy as np, pandas as pd
from scipy.stats import norm
sys.argv += [] if len(sys.argv) > 1 else ["/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle/out/"]
SRC = sys.argv[1]
OUT = "/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle/out/"
DS = {"1h": ["ES", "NQ", "YM", "RTY", "CL", "NQL", "BTC"], "15m": ["NQL", "ES", "NQ", "YM", "RTY", "CL"],
      "5m": ["NQL", "ES", "NQ", "YM", "RTY", "CL", "6E", "6B"]}
AGE = [(0, 0, "0"), (1, 1, "1"), (2, 2, "2")]


class MB:
    def __init__(self, dates, block, nrep=1000, seed=2026):
        self.ud = np.unique(np.asarray(dates)); nd = len(self.ud)
        rng = np.random.default_rng(seed); nb = int(np.ceil(nd / block))
        self.M = np.zeros((nrep, nd))
        for r in range(nrep):
            st = rng.integers(0, nd - block + 1, nb)
            self.M[r] = np.bincount((st[:, None] + np.arange(block)[None, :]).ravel()[:nd], minlength=nd)

    def ratio(self, dates, num, den):
        i = np.searchsorted(self.ud, np.asarray(dates))
        a = np.bincount(i, weights=np.asarray(num, float), minlength=len(self.ud))
        b = np.bincount(i, weights=np.asarray(den, float), minlength=len(self.ud))
        return a.sum() / b.sum(), (self.M @ a) / np.maximum(self.M @ b, 1e-12)


lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))
for tf in ("1h", "15m", "5m"):
    E = pd.read_pickle(SRC + f"E_{tf}.pkl"); PL = pd.read_pickle(SRC + f"P_{tf}.pkl")
    alld = np.unique(np.concatenate([pickle.load(open(OUT + f"obj_{nm}_{tf}.pkl", "rb"))["bars"]["dates"] for nm in DS[tf]]))
    base = 1 if tf == "5m" else 2
    Bs = {b: MB(alld, b) for b in sorted({base, 5, 10})}
    P_(f"===== {tf}")
    for spl, sp in (("IS", 0), ("OOS", 1)):
        er = E[(E.split == sp) & (~E.gap) & (E.navail >= 20) & (E.nmatch > 0)]
        pr = PL[(PL.split_real == sp) & (~PL.gap) & (PL.navail >= 20)]
        cells = [("h0 (k=0 hazard)", er, pr)]
        for lo, hi, lab in AGE:
            cells.append((f"reaction age {lab}",
                          E[(E.split == sp) & (~E.gap) & (E.nmatch > 0) & (E.age_days >= lo) & (E.age_days <= hi) & (E.navail >= 3)],
                          PL[(PL.split_real == sp) & (~PL.gap) & (PL.age_days >= lo) & (PL.age_days <= hi) & (PL.navail >= 3)]))
        for name, e, p in cells:
            out = []
            for b, B in Bs.items():
                a, ab = B.ratio(e.date.values, (e.c0.values == 0).astype(float), np.ones(len(e)))
                q, qb = B.ratio(p.date_pair.values, (p.c0.values == 0) * p.w.values, p.w.values)
                d, db = a - q, ab - qb
                out.append(f"block{b} [{100 * np.percentile(db, 2.5):+.1f},{100 * np.percentile(db, 97.5):+.1f}] p {2 * norm.sf(abs(d) / db.std()):.4f}")
            B = Bs[base]
            q2, qb2 = B.ratio(p.date.values, (p.c0.values == 0) * p.w.values, p.w.values)
            a, ab = B.ratio(e.date.values, (e.c0.values == 0).astype(float), np.ones(len(e)))
            d2 = a - q2
            P_(f"  {spl:3s} {name:16s} n {len(e)}/{len(p)}: real {100 * a:.1f} placebo {100 * (a - d):.1f} Δ {100 * d:+.1f} | "
               + " | ".join(out) + f" | placebo own-date p {2 * norm.sf(abs(d2) / (ab - qb2).std()):.4f}")
open(OUT + "r10/stats2.txt", "w").write("\n".join(lines) + "\n")
