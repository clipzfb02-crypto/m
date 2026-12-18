"""R10 (7): purge / embargo audit, guard-lookahead exposure, AB_TRACK / AB_HISTORY ledger causality, walk-forward
recomputation, and raw-trigger counts."""
import json

import numpy as np
import pandas as pd

from r10_common import BAS, FAMS, OUT, SET, VARS, V0 as V
import e16data  # noqa: E402

# 1. purge / embargo over every variant; 2. trades whose exit is a flatten caused by a guard segment break
viol = 0
guard_flat = 0
ntr = 0
for fam, dss in FAMS.items():
    for ds in dss + (["NQ_1h"] if fam == "1h" else []):
        m = json.load(open(f"{OUT}/meta_{ds}.json"))
        n = m["n"]
        b1, b2 = int(0.5 * n), int(0.7 * n)
        d = pd.read_pickle(f"{OUT}/events_{ds}.pkl")
        t = pd.read_pickle(f"{OUT}/events_{ds}_TEST.pkl")
        for v in VARS:
            tr = d[d[f"st_{v}"] == 0]
            viol += int((tr[f"x_{v}"].values >= np.where(tr.split == 0, b1, b2)).sum())
        viol += int((t.t < b2 + 30).sum()) + int(((d.split == 1) & (d.t < b1 + 30)).sum())
        if ds == "NQ_1h":
            continue
        df, _ = e16data.load(ds)
        nxt_guard = np.r_[df.guard.values[1:], False] & ~(np.r_[df.gap_h.values[1:], 0] > 4.0)
        for e in (d, t):
            tr = e[e[f"st_{V}"] == 0]
            ntr += len(tr)
            guard_flat += int((nxt_guard[tr[f"x_{V}"].values] & (tr[f"oc_{V}"].values == 0)).sum())
print(f"purge/embargo violations (all 12 variants, 19 datasets): {viol}")
print(f"primary-variant trades closed early by a guard-induced flatten: {guard_flat} of {ntr}")
# 3. ledger recomputed from scratch (resolved = exit bar < t)
for ds in ("BTC_1h", "NQL_15m", "CL_5m"):
    E = pd.concat([pd.read_pickle(f"{OUT}/events_{ds}.pkl"), pd.read_pickle(f"{OUT}/events_{ds}_TEST.pkl")], ignore_index=True)
    bad = chk = 0
    for s, g in E.groupby("setup"):
        tr = g[g[f"st_{V}"] == 0]
        xs, nr = tr[f"x_{V}"].values, tr[f"nR_{V}"].values
        o = np.argsort(xs, kind="stable")
        xs, nr = xs[o], nr[o]
        for r in g.itertuples():
            known = nr[xs < r.t]
            want = known[-30:].mean() if len(known) >= 30 else np.nan
            chk += 1
            bad += int(not ((np.isnan(want) and np.isnan(r.track30)) or abs(want - r.track30) < 1e-9))
            bad += int(len(known) != r.n_prior)
    print(f"{ds}: AB_TRACK / AB_HISTORY ledger rows checked {chk}, mismatches {bad}")
# 4. walk-forward (selection on folds < f, applied to fold f)
for fam, dss in FAMS.items():
    E = pd.concat([pd.read_pickle(f"{OUT}/events_{ds}.pkl") for ds in dss], ignore_index=True)
    tr = E[(E[f"st_{V}"] == 0) & E.setup_name.isin(SET) & (E.fold >= 0)]
    parts = []
    for f in range(1, 5):
        mu = tr[tr.fold < f].groupby("setup_name")[f"nR_{V}"].mean()
        parts.append(tr[(tr.fold == f) & tr.setup_name.isin(mu[mu > 0].index)])
    S = pd.concat(parts)
    print(f"walk-forward {fam}: selected n {len(S)}, net R {S[f'nR_{V}'].mean():+.3f}, edge {np.nanmean(S[f'nR_{V}'] - S[f'rnR_{V}']):+.3f}")
# 5. trigger counts
raw = kept = 0
for fam, dss in FAMS.items():
    for ds in dss:
        for s, v in json.load(open(f"{OUT}/meta_{ds}.json"))["skips"].items():
            if s not in BAS:
                raw += v["raw"]
                kept += v["kept"]
print(f"raw setup triggers {raw}, kept after cooldown and risk/target rules {kept}")
