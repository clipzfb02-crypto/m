"""R10 (re-run, 2026-12-01): one-bar-lookahead test AT the last bar before the cut.

E16's test_e16.py and R10's r10_prefix_features.py compare triggers only at t < cut - 1, so a detector that reads bar
t + 1 would not be caught (at t = cut - 2 the prefix still contains bar t + 1). This test compares, at t = cut - 1
exactly, (a) all 61 feature arrays except `flat` (calendar flag, depends on the next bar by definition), (b) the raw
triggers of e16setups.detect() and (c) the finalized events of e16setups.finalize(), between the full data and the
data truncated at the cut. The truncated frame keeps the loader's `flat_before` column (a calendar flag), so any
difference at t = cut - 1 would be lookahead. Cuts are placed on bars that carry a trigger in the full data, so the
test is not vacuous."""
import numpy as np
import pandas as pd

import r10_common  # noqa: F401  (paths)
import e16data  # noqa: E402
import e16feat  # noqa: E402
import e16setups  # noqa: E402


def raw_at(raw, t0):
    rows = [(s, t, d, round(I, 9), (round(T, 9) if np.isfinite(T) else np.nan), k)
            for s, L in raw.items() for (t, d, I, T, k) in L if t == t0]
    return pd.DataFrame(rows, columns=["s", "t", "d", "I", "T", "k"]).sort_values(["s", "t", "d"]).reset_index(drop=True)


def ev_at(ev, t0):
    e = ev[ev.t == t0][["setup", "t", "dir", "I", "T", "fb"]].round(9)
    return e.sort_values(["setup", "t", "dir"]).reset_index(drop=True)


rng = np.random.default_rng(20261201)
n_cuts = n_trig = n_ev = 0
bad_feat = bad_raw = bad_ev = 0
for name, ncut, lim in (("CL_1h", 25, None), ("RTY_1h", 25, None), ("ES_15m", 25, None), ("NQ_5m", 25, None),
                        ("NQL_15m", 25, 40000), ("BTC_1h", 25, 30000)):
    df, meta = e16data.load(name)
    if lim:
        df = df.iloc[:lim].reset_index(drop=True)
    Ff = e16feat.compute(df, meta)
    rawf = e16setups.detect(Ff, meta)
    evf, _ = e16setups.finalize(rawf, Ff, meta)
    n = len(df)
    # cuts placed ON bars that carry a raw trigger in the full data (otherwise the test is vacuous)
    trig_t = np.array(sorted({t for L in rawf.values() for (t, *_ ) in L if 0.2 * n < t < n - 5}))
    cuts = sorted(rng.choice(trig_t, size=ncut, replace=False) + 1)
    for m in cuts:
        sub = df.iloc[:m].reset_index(drop=True).copy()
        Fp = e16feat.compute(sub, meta)
        rawp = e16setups.detect(Fp, meta)
        evp, _ = e16setups.finalize(rawp, Fp, meta)
        fb = [k for k, v in Ff.items() if k != "flat" and not (
            np.array_equal(np.asarray(v)[m - 1:m], np.asarray(Fp[k])[m - 1:m], equal_nan=True)
            if np.asarray(v).dtype.kind == "f" else np.array_equal(np.asarray(v)[m - 1:m], np.asarray(Fp[k])[m - 1:m]))]
        A, B = raw_at(rawf, m - 1), raw_at(rawp, m - 1)
        EA, EB = ev_at(evf, m - 1), ev_at(evp, m - 1)
        n_cuts += 1; n_trig += len(A); n_ev += len(EA)
        same_raw, same_ev = A.equals(B), EA.equals(EB)
        bad_feat += bool(fb); bad_raw += (not same_raw)
        bad_ev += (not same_ev)
        if fb or not same_raw or not same_ev:
            print(f"{name} cut={m}: feat_diff={fb} raw_same={same_raw} ({len(A)} vs {len(B)}) "
                  f"ev_same={same_ev} ({len(EA)} vs {len(EB)}) full_flat[m-1]={bool(Ff['flat'][m-1])}", flush=True)
    print(f"{name}: {len(cuts)} cuts done", flush=True)
print(f"LASTBAR: {n_cuts} cuts on trigger bars; raw triggers at t=cut-1 compared {n_trig}, events {n_ev}; "
      f"cuts with feature diffs {bad_feat}, with raw-trigger diffs {bad_raw}, with event diffs {bad_ev}")
