"""R10 (2026-12-04): prefix-invariance (lookahead) test of E12's decision-time features.
For each dataset, every feature E12 uses at the decision bar (ATR, PDH/PDL/PWH/PWL, p=3/p=5 pivots, swing stops (3 variants),
DOL targets, E2 C1/C2 raw states and sweep flags) is computed on the full series and on truncated prefixes d[:k].
A feature that uses any bar after t changes at some t < k. Guards are loader-level data repair and stay as loaded.
usage: r10c_prefix.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import e12lib as L  # noqa: E402

sys.path.insert(0, L.E2DIR)
import e2features as E2F  # noqa: E402

CASES = [("NQL", "NQ", "5m", 1, 0.25), ("C1H", "ES", "1h", 1, 0.25), ("C1H", "ES", "1h", 2, 0.25), ("BTC1H", "BTC", "1h", 1, 0.01),
         ("C1M", "CL", "5m", 1, 0.01), ("C1M", "NQ", "1m", 2, 0.25), ("C1M", "GC", "15m", 1, 0.10)]
KEYS = ["atr", "pdh", "pdl", "pwh", "pwl", "ph3", "pl3", "ph5", "pl5", "tgt_up", "tgt_dn", "sl_p3", "ss_p3", "sl_p3w", "ss_p3w",
        "sl_p5", "ss_p5"]


def feats(d, tick):
    F = L.base_features(d, tick)
    G = E2F.compute_features(d)
    R = E2F.raw_states(G)
    out = {k: np.asarray(F[k], float) for k in KEYS}
    out["C1"] = np.asarray(R["C1_STRUCT_MOM"], float)
    out["C2"] = np.asarray(R["C2_SWEEP_RECLAIM"], float)
    out["sw_bull"] = np.asarray(G["sw_bull"], float)
    out["sw_bear"] = np.asarray(G["sw_bear"], float)
    return out


tot_bad = 0
for src, ser, tf, gv, tick in CASES:
    d = L.load_series(src, ser, tf, guard_version=gv)
    n = len(d)
    full = feats(d, tick)
    cuts = sorted({int(n * 0.37), int(n * 0.61), int(n * 0.83), n - 7})
    bad = []
    for k in cuts:
        pre = feats(L.finish(d.iloc[:k][["ts", "open", "high", "low", "close", "guard"]].copy(), futures=src not in ("BTC1H", "MBT1M")), tick)
        for nm, a in full.items():
            b = pre[nm]
            if not np.array_equal(a[:k], b, equal_nan=True):
                j = int(np.flatnonzero(~((a[:k] == b) | (np.isnan(a[:k]) & np.isnan(b))))[0])
                bad.append(f"{nm}@cut{k} first t={j}")
    tot_bad += len(bad)
    print(f"{src} {ser} {tf} g{gv}: n={n}, cuts={cuts}, features={len(full)}: "
          + ("IDENTICAL on every prefix" if not bad else "DIFFERS: " + "; ".join(bad[:6])), flush=True)
print("RESULT:", "PASS (no feature uses bars after t)" if tot_bad == 0 else f"FAIL ({tot_bad} feature/cut pairs differ)")
