"""R10 (re-run, 2026-12-01): independent re-application of the pre-registered A.10 rules to the stored E16 tables, and
checks of the Part B claims that the first R10 pass verified by hand without a logged script.

Written from the Part A text, not from e16test.decide(): own Benjamini-Hochberg step-up, own E1-E5, own CONTEXT rule.
Reads out/{dev,test}_setups.csv, out/dev_dsr.csv, out/dev_pbo.json, out/{dev,test}_fast_balanced.csv,
out/{dev,test}_abstention.csv, out/{dev,test}_regime_session.csv, out/{dev,test}_by_dataset.csv and the event pickles
(random-match coverage). Compares with out/final_decisions.csv and out/final_abstention.csv. Writes nothing but the log."""
import json

import numpy as np
import pandas as pd

from r10_common import FAMS, OUT, SET

rd = lambda f: pd.read_csv(f"{OUT}/{f}", keep_default_na=False, na_values=[""])   # noqa: E731  ("N/A" stays a string)


def bh_reject(p, q):
    """Benjamini-Hochberg step-up on the finite p-values; returns a boolean array (NaN -> False) and m."""
    p = np.asarray(p, float)
    ok = np.isfinite(p)
    m = int(ok.sum())
    out = np.zeros(len(p), bool)
    if m == 0:
        return out, 0
    idx = np.flatnonzero(ok)
    o = idx[np.argsort(p[idx], kind="stable")]
    thr = q * np.arange(1, m + 1) / m
    below = np.flatnonzero(p[o] <= thr)
    if len(below):
        out[o[: below.max() + 1]] = True
    return out, m


Dv, Tt = rd("dev_setups.csv"), rd("test_setups.csv")
dsr = rd("dev_dsr.csv")
pbo = json.load(open(f"{OUT}/dev_pbo.json"))
key = ["fam", "setup"]
Dv = Dv[Dv.setup.isin(SET)].merge(dsr[key + ["dsr"]], on=key, how="left")
Dv = Dv[Dv.n.astype(float) > 0].reset_index(drop=True)
for q_m in (None, 60):
    rej, m = bh_reject(Dv.edge_p.astype(float).values, 0.10)
    if q_m:   # the pre-registration text says "across the 60 primary tests": BH with m = 60 is stricter
        p = Dv.edge_p.astype(float).values
        o = np.argsort(p)
        thr = 0.10 * np.arange(1, len(p) + 1) / 60
        rej = np.zeros(len(p), bool)
        b = np.flatnonzero(p[o] <= thr)
        if len(b):
            rej[o[: b.max() + 1]] = True
        m = 60
    print(f"BH q=0.10 on the dev one-sided edge p, m={m}: {int(rej.sum())} rejections; smallest p {np.nanmin(Dv.edge_p.astype(float)):.4f}, "
          f"first BH threshold {0.10 / m:.4f}")
Dv["bh_r10"], _ = bh_reject(Dv.edge_p.astype(float).values, 0.10)
if not (Dv.bh_r10.values == Dv.bh.astype(str).str.lower().eq("true").values).all():
    print("WARNING: R10 BH flags differ from E16's bh column")
else:
    print("BH flags identical to E16's bh column (59 cells)")

F = rd("final_decisions.csv")
rows = []
for _, d in Dv.iterrows():
    fam, s = d.fam, d.setup
    t = Tt[(Tt.fam == fam) & (Tt.setup == s)]
    if len(t) == 0 or float(t.n.iloc[0]) == 0:
        rows.append(dict(fam=fam, setup=s, dec="N/A"))
        continue
    t = t.iloc[0].copy()
    f = lambda r, c: float(r[c]) if str(r[c]) not in ("", "nan") else np.nan   # noqa: E731
    E1 = f(d, "nR") > 0 and f(d, "edge") > 0 and bool(d.bh_r10)
    E2 = f(t, "nR") > 0 and f(t, "edge") > 0 and f(t, "edge_p") < 0.05
    E3 = f(d, "dsr") >= 0.95 and pbo[fam][0] < 0.5
    E4 = float(t.n) >= 30 and f(t, "share_ds_pos") >= 0.5
    E5 = f(t, "sR") > 0
    # CONTEXT: dev CI excludes 0 and test same sign with one-sided p < 0.05 (p = P*(mean <= 0))
    def ctx(col):
        lo, hi = f(d, f"{col}_lo"), f(d, f"{col}_hi")
        if not (lo > 0 or hi < 0):
            return 0
        sg = 1 if lo > 0 else -1
        est, p = f(t, col), f(t, f"{col}_p")
        ok = (est > 0 and p < 0.05) if sg > 0 else (est < 0 and 1 - p < 0.05)
        return sg if ok else 0
    cg, ch = ctx("gedge"), ctx("hitdiff")
    if E1 and E2 and E3 and E4 and E5:
        dec = "EMIT"
    elif cg or ch:
        dec = "CONTEXT" if (cg or ch) > 0 else "INVERSE_CONTEXT"
    else:
        dec = "DROP"
    rows.append(dict(fam=fam, setup=s, dec=dec, E1=E1, E2=E2, E3=E3, E4=E4, E5=E5))
R = pd.DataFrame(rows)
# EX_ORB on 1h has no dev events, so it is not in Dv; add it from the test table / final table for the count
for _, r in F.iterrows():
    if not ((R.fam == r.fam) & (R.setup == r.setup)).any():
        R = pd.concat([R, pd.DataFrame([dict(fam=r.fam, setup=r.setup, dec="N/A")])], ignore_index=True)
M = R.merge(F[["fam", "setup", "decision"]], on=key)
print(f"A.10 re-applied: {len(R)} rows; counts {R.dec.value_counts().to_dict()}; "
      f"agreement with final_decisions.csv {int((M.dec == M.decision).sum())}/{len(M)}")
print("non-DROP cells:", M[M.dec != "DROP"][key + ["dec", "decision"]].to_dict("records"))
print(f"cells failing E1: {int((~R.E1.fillna(False).astype(bool))[R.dec != 'N/A'].sum())} of {int((R.dec != 'N/A').sum())}; "
      f"E3 failing: {int((~R.E3.fillna(False).astype(bool))[R.dec != 'N/A'].sum())}; E2 true: {int(R.E2.fillna(False).astype(bool).sum())}; "
      f"E5 true (test stress net > 0): {int(R.E5.fillna(False).astype(bool).sum())}")

# BALANCED preferred (A.10) and the paired cost of waiting (B.7)
Fd, Ft = rd("dev_fast_balanced.csv"), rd("test_fast_balanced.csv")
Fd = Fd[Fd.setup.isin(SET)]; Ft = Ft[Ft.setup.isin(SET)]
FB = Fd.merge(Ft, on=key, suffixes=("_d", "_t"))
num = lambda c: pd.to_numeric(FB[c], errors="coerce")   # noqa: E731
bal = (num("perSig1_d") > num("perSig0_d")) & (num("perSig1_t") > num("perSig0_t")) & (num("sigdiff_lo_t") > 0)
print(f"BALANCED preferred (A.10, R10): {int(bal.sum())} of {len(FB)}; E16 final_decisions: "
      f"{int(F.balanced_preferred.astype(str).str.lower().eq('true').sum())}")
print(f"per-signal net R higher with k=1 in dev: {int((num('perSig1_d') > num('perSig0_d')).sum())}, in test: "
      f"{int((num('perSig1_t') > num('perSig0_t')).sum())}, both: {int(((num('perSig1_d') > num('perSig0_d')) & (num('perSig1_t') > num('perSig0_t'))).sum())}")
for sp in ("d", "t"):
    w, whi = num(f"wait_{sp}"), num(f"wait_hi_{sp}")
    print(f"paired cost of waiting ({'dev' if sp == 'd' else 'test'}): cells {int(w.notna().sum())}, CI < 0 in {int((whi < 0).sum())}, "
          f"cell range {w.min():+.3f} to {w.max():+.3f}")
for sp in ("dev", "test"):
    x = rd(f"{sp}_fast_balanced.csv"); x = x[x.setup.isin(SET)]
    for fam in FAMS:
        g = x[x.fam == fam]
        w = pd.to_numeric(g.wait, errors="coerce"); n1 = pd.to_numeric(g.n1, errors="coerce")
        print(f"  {sp} {fam}: n1-weighted mean cost of waiting {np.nansum(w * n1) / n1[w.notna()].sum():+.3f} R")

# abstention adoption
Ad, At = rd("dev_abstention.csv"), rd("test_abstention.csv")
Ad, At = Ad[Ad.setup == "ALL"], At[At.setup == "ALL"]
A = Ad.merge(At, on=["fam", "filter"], suffixes=("_d", "_t"))
n_ = lambda c: pd.to_numeric(A[c], errors="coerce")   # noqa: E731
A["pass"] = (n_("delta_t") > 0) & (n_("lo_t") > 0) & (n_("delta_d") > 0) & (n_("dd_kept_t") < n_("dd_rand_med_t"))
ad = A.groupby("filter")["pass"].sum()
print(f"abstention: families passing per filter {ad.to_dict()}; adopted (>= 2 of 3): {list(ad[ad >= 2].index)}; "
      f"E16 final_abstention adopted: {sorted(set(rd('final_abstention.csv').query('adopted == True or adopted == \"True\"')['filter']))}")
neg = A[(n_("hi_t") < 0)][["fam", "filter", "delta_t", "lo_t", "hi_t"]]
print("abstention cells with test delta CI < 0:", neg.round(3).to_dict("records"))

# regime / session replication (B.10)
rD, rT = rd("dev_regime_session.csv"), rd("test_regime_session.csv")
k3 = ["fam", "setup", "dim", "level"]
RS = rD.merge(rT, on=k3, suffixes=("_d", "_t"))
RS = RS[RS.setup.isin(SET)]
for c in ("n_d", "n_t", "edge_d", "edge_lo_d", "edge_hi_d", "edge_t", "edge_lo_t", "edge_hi_t"):
    RS[c] = pd.to_numeric(RS[c], errors="coerce")
RS = RS[(RS.n_d >= 30) & (RS.n_t >= 30)]
sd = (RS.edge_lo_d > 0) | (RS.edge_hi_d < 0)
st = (RS.edge_lo_t > 0) | (RS.edge_hi_t < 0)
both = sd & st & (np.sign(RS.edge_d) == np.sign(RS.edge_t))
print(f"regime/session cells (n >= 30 both splits): {len(RS)}; dev significant {sd.mean():.3f}, test {st.mean():.3f}; "
      f"significant in both with the same sign: {int(both.sum())} (signs {np.sign(RS.edge_d[both]).astype(int).tolist()}); "
      f"expected under the null about {len(RS) * 0.05 * 0.025:.2f}")
print("  ", RS[both][k3 + ["edge_d", "edge_t"]].round(3).to_dict("records"))
dneg = sd & (RS.edge_d < 0); dpos = sd & (RS.edge_d > 0)
print(f"  dev-significant negative {int(dneg.sum())}, kept sign on test {int((dneg & (RS.edge_t < 0)).sum())}; "
      f"dev-significant positive {int(dpos.sum())}, kept sign {int((dpos & (RS.edge_t > 0)).sum())}")

# instruments (B.10)
bD, bT = rd("dev_by_dataset.csv"), rd("test_by_dataset.csv")
BD = bD.merge(bT, on=["fam", "ds", "setup"], suffixes=("_d", "_t"))
BD = BD[BD.setup.isin(SET)]
for c in ("n_d", "n_t", "edge_d", "edge_lo_d", "edge_hi_d", "edge_t", "edge_lo_t", "edge_hi_t", "nR_lo_d", "nR_lo_t", "nR_d", "nR_t"):
    BD[c] = pd.to_numeric(BD[c], errors="coerce")
BD = BD[(BD.n_d >= 30) & (BD.n_t >= 30)]
s2 = ((BD.edge_lo_d > 0) | (BD.edge_hi_d < 0)) & ((BD.edge_lo_t > 0) | (BD.edge_hi_t < 0)) & (np.sign(BD.edge_d) == np.sign(BD.edge_t))
print(f"instrument cells (n >= 30 both splits): {len(BD)}; significant in both, same sign: "
      f"{BD[s2][['ds', 'setup', 'edge_d', 'edge_t']].round(3).to_dict('records')}; dev net-R CI > 0: "
      f"{BD[BD.nR_lo_d > 0][['ds', 'setup', 'nR_d', 'n_d', 'nR_t', 'n_t']].round(3).to_dict('records')}; test net-R CI > 0: {int((BD.nR_lo_t > 0).sum())}")

# random-match coverage (A.5: M = 10 valid matches per event)
for k in (0, 1, 2):
    v = f"k{k}_S_24"
    lt, zero, tot = 0, 0, 0
    for fam, dss in FAMS.items():
        for ds in dss:
            for suf in ("", "_TEST"):
                e = pd.read_pickle(f"{OUT}/events_{ds}{suf}.pkl")
                tr = e[(e[f"st_{v}"] == 0) & e.setup_name.isin(SET)]
                tot += len(tr); lt += int((tr[f"rcnt_{v}"] < 10).sum()); zero += int((tr[f"rcnt_{v}"] == 0).sum())
    print(f"random-match coverage {v}: traded setup events {tot}, with < 10 valid matches {lt} ({lt / tot:.2%}), with 0 {zero}")
