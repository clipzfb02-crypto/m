"""E16 final evaluation (pre-registration A.8 / A.10). Run ONCE, after `e16analysis.py dev` has written
out/dev_decisions.json.

1. Hash dev_decisions.json (out/dev_decisions.sha256) so the development decisions are provably frozen before the
   test split is read.
2. Run e16analysis.main("test"): the same tables on the untouched test split (out/test_*.csv).
3. Apply the A.10 decision rules mechanically (out/final_decisions.csv, which includes the FAST vs BALANCED rule as
   column `balanced_preferred`, and out/final_abstention.csv). No threshold is chosen here; every rule is the
   pre-registered one.
   (R10, 2026-11-30: docstring corrected; it previously listed an out/final_fast_balanced.csv that the code never wrote.
   No code path was changed.)
"""
import hashlib
import json
import os

import numpy as np
import pandas as pd

import e16analysis
import e16data

OUT = e16data.OUT
FAMS = list(e16data.FAMILIES)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def freeze():
    p = os.path.join(OUT, "dev_decisions.json")
    h = sha(p)
    stamp = pd.Timestamp.utcnow().isoformat()
    with open(os.path.join(OUT, "dev_decisions.sha256"), "w") as f:
        f.write(f"{h}  dev_decisions.json  frozen_before_test={stamp}\n")
    return h


def one_sided_same_sign(dev_sign, est, p_le0):
    """True if the test estimate has the dev sign with one-sided p < 0.05 (p_le0 = bootstrap P(mean <= 0))."""
    if not (np.isfinite(est) and np.isfinite(p_le0)) or dev_sign == 0:
        return False
    if dev_sign > 0:
        return est > 0 and p_le0 < 0.05
    return est < 0 and (1.0 - p_le0) < 0.05


def decide():
    dev = json.load(open(os.path.join(OUT, "dev_decisions.json")))
    T = pd.read_csv(os.path.join(OUT, "test_setups.csv"))
    TD = pd.read_csv(os.path.join(OUT, "dev_setups.csv"))
    FB_d = pd.read_csv(os.path.join(OUT, "dev_fast_balanced.csv"))
    FB_t = pd.read_csv(os.path.join(OUT, "test_fast_balanced.csv"))
    rows = []
    for fam in FAMS:
        for s in e16analysis.SETUPS:
            key = f"{fam}|{s}"
            d = dev["setups"][key]
            t = T[(T.fam == fam) & (T.setup == s)]
            td = TD[(TD.fam == fam) & (TD.setup == s)]
            if len(t) == 0 or int(t.n.iloc[0]) == 0:
                rows.append(dict(fam=fam, setup=s, decision="N/A", reason="no events on test"))
                continue
            t = t.iloc[0]; td = td.iloc[0]
            g = lambda r, k: float(r[k]) if k in r and pd.notna(r[k]) else np.nan
            E1 = bool(d["E1"])
            E2 = g(t, "nR") > 0 and g(t, "edge") > 0 and g(t, "edge_p") < 0.05
            E3 = bool(d["E3"])
            E4 = int(t.n) >= 30 and g(t, "share_ds_pos") >= 0.5
            E5 = g(t, "sR") > 0
            emit = E1 and E2 and E3 and E4 and E5
            # context: gross edge vs matched random (dev CI excludes 0, same sign on test p<0.05) or hit-rate difference
            gsign = int(np.sign(g(td, "gedge"))) if d["ctx_gross"] else 0
            hsign = int(np.sign(g(td, "hitdiff"))) if d["ctx_hit"] else 0
            ctx_g = d["ctx_gross"] and one_sided_same_sign(gsign, g(t, "gedge"), g(t, "gedge_p"))
            ctx_h = d["ctx_hit"] and one_sided_same_sign(hsign, g(t, "hitdiff"), g(t, "hitdiff_p"))
            if emit:
                dec = "EMIT"
            elif ctx_g or ctx_h:
                sgn = gsign if ctx_g else hsign
                dec = "CONTEXT" if sgn > 0 else "INVERSE_CONTEXT"
            else:
                dec = "DROP"
            # FAST vs BALANCED (A.10): per-signal net R higher with k=1 in dev AND test, test paired CI > 0
            fd = FB_d[(FB_d.fam == fam) & (FB_d.setup == s)]
            ft = FB_t[(FB_t.fam == fam) & (FB_t.setup == s)]
            bal = False
            if len(fd) and len(ft):
                bal = bool(fd.perSig1.iloc[0] > fd.perSig0.iloc[0] and ft.perSig1.iloc[0] > ft.perSig0.iloc[0]
                           and ft.sigdiff_lo.iloc[0] > 0)
            rows.append(dict(fam=fam, setup=s, decision=dec, E1=E1, E2=bool(E2), E3=E3, E4=bool(E4), E5=bool(E5),
                             ctx_gross=bool(ctx_g), ctx_hit=bool(ctx_h), balanced_preferred=bal,
                             dev_n=d["n"], dev_nR=d["nR"], dev_edge=d["edge"], dev_gedge=d["gedge"], dev_dsr=d["dsr"],
                             dev_pbo=d["pbo"], test_n=int(t.n), test_nR=g(t, "nR"), test_nR_lo=g(t, "nR_lo"),
                             test_nR_hi=g(t, "nR_hi"), test_gR=g(t, "gR"), test_sR=g(t, "sR"),
                             test_edge=g(t, "edge"), test_edge_lo=g(t, "edge_lo"), test_edge_hi=g(t, "edge_hi"),
                             test_edge_p=g(t, "edge_p"), test_gedge=g(t, "gedge"), test_gedge_lo=g(t, "gedge_lo"),
                             test_gedge_hi=g(t, "gedge_hi"), test_hitdiff=g(t, "hitdiff"),
                             test_share_ds_pos=g(t, "share_ds_pos")))
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(OUT, "final_decisions.csv"), index=False)
    # abstention (A.10): test delta > 0 with CI excluding 0 in >= 2 of 3 families, same sign in dev, and kept DD below
    # the median random-skip DD at the same skip rate (both in the same family)
    A_t = pd.read_csv(os.path.join(OUT, "test_abstention.csv"))
    A_t = A_t[A_t.setup == "ALL"]
    ab_rows = []
    for f in e16analysis.AB:
        fams_ok = []
        for fam in FAMS:
            dv = dev["abstention"].get(f"{fam}|{f}")
            tt = A_t[(A_t.fam == fam) & (A_t["filter"] == f)]
            if dv is None or len(tt) == 0:
                continue
            tt = tt.iloc[0]
            ok = (tt.delta > 0 and tt.lo > 0 and dv["delta"] > 0 and tt.dd_kept < tt.dd_rand_med)
            if ok:
                fams_ok.append(fam)
            ab_rows.append(dict(filter=f, fam=fam, dev_delta=dv["delta"], dev_lo=dv["lo"], dev_hi=dv["hi"],
                                test_delta=tt.delta, test_lo=tt.lo, test_hi=tt.hi, test_p_vs_random=tt.p_vs_random,
                                test_skip=tt.skip, test_dd_kept=tt.dd_kept, test_dd_all=tt.dd_all,
                                test_dd_rand_med=tt.dd_rand_med, family_pass=ok))
        for r in ab_rows:
            if r["filter"] == f:
                r["adopted"] = len(fams_ok) >= 2
    pd.DataFrame(ab_rows).to_csv(os.path.join(OUT, "final_abstention.csv"), index=False)
    print(D.groupby(["fam", "decision"]).size())
    print(pd.DataFrame(ab_rows)[["filter", "fam", "test_delta", "test_lo", "family_pass", "adopted"]])


if __name__ == "__main__":
    h = freeze()
    print("dev_decisions.json sha256", h)
    e16analysis.main("test")
    decide()
