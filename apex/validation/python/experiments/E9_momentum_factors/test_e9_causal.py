"""E9 no-lookahead prefix test (run before any outcome statistic).

For each dataset tested, every feature, normalised feature, regime label, the DOL comparator and the RSI-divergence
event list are computed on the full series and on prefixes cut at random bars. Values at bars < cut must be identical
(NaN == NaN; |diff| <= 1e-9 * max(1, |x|)). Events with t < cut must be identical. Exit code 1 on any mismatch.
usage: python -I test_e9_causal.py [names...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e9lib as L  # noqa: E402


def feats(d):
    f = L.features(d)
    n = len(d)
    out = {k: np.asarray(v, float) for k, v in f.items() if isinstance(v, np.ndarray) and len(v) == n}
    for k in L.DIR_FEATS + ["dol"]:
        out["n_" + k] = L.norm(f[k])
    return out


def events(d, f, p):
    ev = L.div_events(d.high.values.astype(float), d.low.values.astype(float), f["rsi_raw"], p)
    return ev


def run(name, cuts=8, seed=0):
    d, _ = L.load(name)
    full = feats(d)
    evf = {p: events(d, full, p) for p in (3, 5)}
    rng = np.random.default_rng(seed)
    n = len(d)
    bad = 0
    for cut in sorted(rng.integers(L.WARM + 50, n - 1, size=cuts)):
        dp = d.iloc[:cut].reset_index(drop=True)
        pre = feats(dp)
        for k, v in pre.items():
            a = full[k][:cut]
            same = (np.isnan(a) & np.isnan(v)) | (np.abs(a - v) <= 1e-9 * np.maximum(1.0, np.abs(a)))
            if not same.all():
                bad += 1
                j = int(np.flatnonzero(~same)[0])
                print(f"  MISMATCH {name} cut={cut} feature={k} first_bar={j} full={a[j]} prefix={v[j]}")
        for p in (3, 5):
            e1 = evf[p][evf[p].t < cut].reset_index(drop=True)
            e2 = events(dp, pre, p)
            e2 = e2[e2.t < cut].reset_index(drop=True)
            if not e1.equals(e2):
                bad += 1
                print(f"  MISMATCH {name} cut={cut} divergence events p={p}: {len(e1)} vs {len(e2)}")
    print(f"{name}: n={n} cuts={cuts} features={len(full)} mismatches={bad}", flush=True)
    return bad


if __name__ == "__main__":
    names = sys.argv[1:] or ["ES_1h", "YM_5m", "6E_5m", "BTC_1d", "BTC_4h"]
    tot = sum(run(nm) for nm in names)
    print("TOTAL MISMATCHES", tot)
    sys.exit(1 if tot else 0)
