"""R10 (2): feature-level prefix (no-lookahead) test. Every array returned by e16feat.compute() (ATR, EMAs, RSI, Donchian,
BBW, percentiles, both regimes, p=3 and p=5 pivots, structure, liquidity pools and targets, VWAP bands, prior value
area, opening range, sessions, HTF proxy ...) and every raw trigger of e16setups.detect() must be identical at bars < cut
when recomputed on the data truncated at the cut. Extends E16's own test (events only, 4 datasets) to all features."""
import numpy as np
import pandas as pd

import r10_common  # noqa: F401  (paths)
import e16data  # noqa: E402
import e16feat  # noqa: E402
import e16setups  # noqa: E402


def raw_df(raw, cut):
    rows = [(s, t, d, round(I, 9), (round(T, 9) if np.isfinite(T) else np.nan), k)
            for s, L in raw.items() for (t, d, I, T, k) in L if t < cut]
    return pd.DataFrame(rows, columns=["s", "t", "d", "I", "T", "k"]).sort_values(["s", "t", "d"]).reset_index(drop=True)


rng = np.random.default_rng(42)
tot_bad = 0
ncuts = 0
for name, ncut, lim in (("CL_1h", 4, None), ("RTY_1h", 4, None), ("ES_15m", 4, None), ("CL_5m", 3, None),
                        ("NQL_5m", 3, 60000), ("BTC_1h", 3, 30000)):
    df, meta = e16data.load(name)
    if lim:
        df = df.iloc[:lim].reset_index(drop=True)
    Ff = e16feat.compute(df, meta)
    rawf = e16setups.detect(Ff, meta)
    n = len(df)
    for m in sorted(rng.integers(int(0.2 * n), n - 5, size=ncut)):
        sub = df.iloc[:m].reset_index(drop=True).copy()
        Fp = e16feat.compute(sub, meta)
        rawp = e16setups.detect(Fp, meta)
        bad = []
        for k, v in Ff.items():
            if k == "flat":      # the flatten flag of the last bar depends on the next bar by definition (calendar)
                continue
            a = np.asarray(v)[:m]
            b = np.asarray(Fp[k])[:m]
            ok = np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b)
            if not ok:
                bad.append(k)
        A = raw_df(rawf, m - 1)
        B = raw_df(rawp, m - 1)
        same = A.equals(B)
        ncuts += 1
        tot_bad += int(bool(bad) or not same)
        print(f"{name} cut={m}: {len(Ff) - 1} feature arrays, mismatching={bad}; raw triggers < cut-1: "
              f"full={len(A)} prefix={len(B)} identical={same}", flush=True)
print(f"PREFIX: {ncuts} cuts, {tot_bad} with any mismatch")
