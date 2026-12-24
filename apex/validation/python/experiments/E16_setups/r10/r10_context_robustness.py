"""R10 (pass 3, 2026-12-03): how robust are the A.10 CONTEXT decisions to the implementation of the matched-random
baseline and of the bootstrap? Post-test, descriptive; no decision is changed.

Four implementations of the same pre-registered rule (dev CI of the gross edge or hit-rate difference excludes 0, and the
test estimate has the same sign with one-sided p < 0.05):
  E16      - E16's random draws (seed 20261128, M = 10), circular day-block bootstrap B = 1000 (the pre-registered run);
  STAT     - E16's random draws, R10 day-level stationary bootstrap B = 2000 (out/r10/r10_{dev,test}_cells.csv);
  IND10    - R10's independent random draws (r10_rand_all.py, M = 10, seed 20261203), stationary bootstrap;
  IND50    - R10's independent random draws with M = 50 (seed 20261204): a low-noise baseline.
Also: how many cell-routes the rule carries from development to the test, and whether the development evidence of each
candidate survives a family-wide correction over 59 cells x 2 routes (normal approximation from the CI, because the
bootstrap with B = 1000 cannot resolve p < 0.002)."""
import numpy as np
import pandas as pd
from scipy import stats

from r10_common import OUT, R10OUT, SET

K = ["fam", "setup"]


def e16():
    d, t = pd.read_csv(f"{OUT}/dev_setups.csv"), pd.read_csv(f"{OUT}/test_setups.csv")
    m = d.merge(t, on=K, suffixes=("_d", "_t"))
    return m[m.setup.isin(SET) & (m.n_d > 0)]


def stat():
    d, t = pd.read_csv(f"{R10OUT}/r10_dev_cells.csv"), pd.read_csv(f"{R10OUT}/r10_test_cells.csv")
    m = d.merge(t, on=K, suffixes=("_d", "_t"))
    return m[m.setup.isin(SET)]


def ind(tag):
    c = pd.read_csv(f"{R10OUT}/r10_rand_all{tag}_cells.csv")
    c = c.drop(columns=[x for x in ("gedge", "gedge_lo", "gedge_hi", "gedge_p", "hitdiff") if x in c])   # E16's copies
    c = c[c.setup.isin(SET)].rename(columns={"gedge_r10": "gedge", "gedge_lo_r10": "gedge_lo", "gedge_hi_r10": "gedge_hi",
                                             "gedge_p_r10": "gedge_p", "hitdiff_r10": "hitdiff", "hd_lo_r10": "hitdiff_lo",
                                             "hd_hi_r10": "hitdiff_hi", "hd_p_r10": "hitdiff_p"})
    cols = K + ["gedge", "gedge_lo", "gedge_hi", "gedge_p", "hitdiff", "hitdiff_lo", "hitdiff_hi", "hitdiff_p"]
    d, t = c[c.split == "dev"][cols], c[c.split == "test"][cols]
    return d.merge(t, on=K, suffixes=("_d", "_t"))


def context(m):
    out = []
    for _, r in m.iterrows():
        for col in ("gedge", "hitdiff"):
            lo, hi = r[f"{col}_lo_d"], r[f"{col}_hi_d"]
            if not (lo > 0 or hi < 0):
                continue
            sg = 1 if lo > 0 else -1
            est, p = r[f"{col}_t"], r[f"{col}_p_t"]
            ok = (est > 0 and p < 0.05) if sg > 0 else (est < 0 and 1 - p < 0.05)
            z = r[f"{col}_d"] / ((hi - lo) / 3.92)
            out.append(dict(fam=r.fam, setup=r.setup, via=col, sign=sg, dev=r[f"{col}_d"], dev_lo=lo, dev_hi=hi,
                            dev_z=z, test=est, test_p=(p if sg > 0 else 1 - p), context=ok))
    return pd.DataFrame(out)


res = {}
for lab, m in (("E16", e16()), ("STAT", stat()), ("IND10", ind("")), ("IND50", ind("_m50"))):
    c = context(m)
    res[lab] = c
    sel = c[c.context]
    print(f"{lab}: cell-routes carried to the test {len(c)} (P(>= 1 chance pass at one-sided 0.05, independent) "
          f"{1 - 0.95 ** len(c):.2f}); CONTEXT: {sel[['fam', 'setup', 'via', 'sign']].to_dict('records')}")
for cell in (("15m", "EX_STRUCT"), ("1h", "TC_RETEST")):
    print(f"--- {cell[0]} {cell[1]}")
    for lab, c in res.items():
        x = c[(c.fam == cell[0]) & (c.setup == cell[1])]
        for _, r in x.iterrows():
            print(f"  {lab:5s} {r.via:7s} dev {r.dev:+.4f} [{r.dev_lo:+.4f}, {r.dev_hi:+.4f}] z {r.dev_z:+.2f} | test "
                  f"{r.test:+.4f} one-sided p {r.test_p:.4f} -> {'CONTEXT' if r.context else 'no'}")
        if len(x) == 0:
            print(f"  {lab:5s} dev CI includes 0 on both routes -> DROP")
m = e16()
r = m[(m.fam == "15m") & (m.setup == "EX_STRUCT")].iloc[0]
print(f"  EX_STRUCT 15m (E16 columns): n {int(r.n_d)} / {int(r.n_t)}; hit {r.hit_d:.3f} / {r.hit_t:.3f}; gross edge "
      f"{r.gedge_d:+.3f} [{r.gedge_lo_d:+.3f}, {r.gedge_hi_d:+.3f}] / {r.gedge_t:+.3f} [{r.gedge_lo_t:+.3f}, {r.gedge_hi_t:+.3f}]; "
      f"net R {r.nR_d:+.3f} [{r.nR_lo_d:+.3f}, {r.nR_hi_d:+.3f}] / {r.nR_t:+.3f} [{r.nR_lo_t:+.3f}, {r.nR_hi_t:+.3f}]")
# family-wide correction of the development evidence over 59 cells x 2 routes (normal approximation from the E16 CIs)
rows = []
for _, r in m.iterrows():
    for col in ("gedge", "hitdiff"):
        lo, hi = r[f"{col}_lo_d"], r[f"{col}_hi_d"]
        se = (hi - lo) / 3.92
        z = r[f"{col}_d"] / se if se > 0 else 0.0
        rows.append(dict(fam=r.fam, setup=r.setup, via=col, z=z, p=2 * stats.norm.sf(abs(z))))
P = pd.DataFrame(rows).sort_values("p").reset_index(drop=True)
mm = len(P)
P["bh"] = False
k = np.flatnonzero(P.p.values <= 0.10 * np.arange(1, mm + 1) / mm)
if len(k):
    P.loc[: k.max(), "bh"] = True
P["holm"] = np.cumprod(P.p.values <= 0.05 / (mm - np.arange(mm))).astype(bool)
print(f"family-wide over {mm} development cell-routes (normal approx.): BH q = 0.10 passes "
      f"{P[P.bh][['fam', 'setup', 'via']].to_dict('records')}; Holm 0.05 passes {P[P.holm][['fam', 'setup', 'via']].to_dict('records')}")
print(P.head(5).round(5).to_string())
