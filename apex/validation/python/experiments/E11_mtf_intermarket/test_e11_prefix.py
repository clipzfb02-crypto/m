"""Prefix (no-lookahead) test for e11lib, run BEFORE any outcome is computed.

For random cut points, every causal feature computed on data[:cut] must equal the full-series value on all bars < cut.
The LEAK variants must differ somewhere (the test has power)."""
import numpy as np
import pandas as pd
import e11lib as E

CAUSAL = ["c", "atr", "d_up", "d_dn"]
rng = np.random.default_rng(7)
cases = [("ES", "1h", [("D", "1D"), ("H4", "4h")], None, None),
         ("BTC", "1h", [("D", "1D"), ("H4", "4h")], "2024-01-01", "2024-12-31"),
         ("ES", "5m", [("H1", "1h"), ("M15", "15m")], None, None),
         ("NQL", "5m", [("H1", "1h"), ("M15", "15m")], "2024-01-01", "2024-03-31")]
lines = []
tot_bad = 0
tot_leak = 0
for rid, tf, rows, st, en in cases:
    full = E.load(rid, tf, st, en)
    F, _ = E.build_frame(rid, tf, rows, st, en)
    n = len(full)
    for cut in rng.integers(n // 3, n - 50, size=6):
        end_time = pd.Timestamp(int(full["time"].iloc[cut - 1]), unit="ms", tz="UTC")
        P, _ = E.build_frame(rid, tf, rows, st, end_time.isoformat())
        assert len(P) == cut, (len(P), cut)
        cols = list(CAUSAL)
        for nm, _h in rows:
            cols += [f"{nm}_conf", f"{nm}_dev", f"{nm}_dconf", f"{nm}_ddev"]
        bad = 0
        for col in cols:
            a = F[col].to_numpy()[:cut]
            b = P[col].to_numpy()
            same = (a == b) | (pd.isna(a) & pd.isna(b))
            bad += int((~same).sum())
            if (~same).any():
                lines.append(f"  MISMATCH {rid} {tf} cut {cut} {col}: {(~same).sum()} bars, first at {np.flatnonzero(~same)[0]}")
        leak = 0
        for nm, _h in rows:
            for col in (f"{nm}_leak", f"{nm}_dleak"):
                leak += int((F[col].to_numpy()[:cut] != P[col].to_numpy()).sum())
        tot_bad += bad
        tot_leak += leak
        lines.append(f"{rid} {tf} cut {cut}/{n}: causal mismatches {bad}; LEAK mismatches {leak}")
lines.append(f"TOTAL causal mismatches {tot_bad} (must be 0); LEAK mismatches {tot_leak} (must be > 0)")
txt = "\n".join(lines)
print(txt)
open(E.OUT + "/test_prefix.txt", "w").write(txt + "\n")
