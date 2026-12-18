"""E12 QC: (1) my numba levels vs E2's reference implementation; (2) data guards, holes and in-out bars."""
import sys
import time
import numpy as np
import pandas as pd
import e12lib as L

sys.path.insert(0, L.E2DIR)
import e2features as E2F  # noqa: E402

out = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)


# (1) cross-check on NQ 5m (NQL) and ES 1h (C1H)
for src, ser, tf, tick in (("NQL", "NQ", "5m", 0.25), ("C1H", "ES", "1h", 0.25), ("BTC1H", "BTC", "1h", 0.01)):
    d = L.load_series(src, ser, tf)
    t0 = time.time()
    F = L.base_features(d, tick)
    t1 = time.time()
    G = E2F.compute_features(d)
    t2 = time.time()
    a = F["atr"]
    ok = np.isfinite(a) & np.isfinite(G["atr"])
    p(f"[{src} {ser} {tf}] n={len(d)} numba {t1-t0:.1f}s  E2 python {t2-t1:.1f}s")
    p("  atr max |diff|", np.nanmax(np.abs(a[ok] - G["atr"][ok])))
    ph, pl = E2F.confirmed_pivots(d.high.values.astype(float), d.low.values.astype(float))
    p("  pivots equal:", np.array_equal(np.isnan(ph), np.isnan(F["ph3"])), np.array_equal(np.isnan(pl), np.isnan(F["pl3"])))
    du = np.where(np.isnan(F["tgt_up"]), 10.0, np.minimum(10.0, (F["tgt_up"] - F["c"]) / a))
    dd = np.where(np.isnan(F["tgt_dn"]), 10.0, np.minimum(10.0, (F["c"] - F["tgt_dn"]) / a))
    m = np.isfinite(G["d_up"]) & (a > 0)
    p("  d_up match share", np.mean(np.isclose(du[m], G["d_up"][m], atol=1e-9)),
      " d_dn match share", np.mean(np.isclose(dd[m], G["d_dn"][m], atol=1e-9)), " n", m.sum())
    p("  share bars with no up target", np.mean(np.isnan(F["tgt_up"][100:])), " no long stop", np.mean(np.isnan(F["sl_p3"][100:])))

# (2) data quality
p("\n[data guards / holes / in-out bars]")
for src, ser in (("C1M", "ES"), ("C1M", "NQ"), ("C1M", "YM"), ("C1M", "RTY"), ("C1M", "GC"), ("C1M", "CL"),
                 ("MBT1M", "BTC"), ("NQL", "NQ")):
    d = L.load_series(src, ser, "1m")
    o, h, l, c = (d[k].values for k in ("open", "high", "low", "close"))
    med = np.median(h - l) if np.median(h - l) > 0 else np.mean(h - l)
    g1 = np.r_[np.nan, o[1:] - c[:-1]] / med
    g2 = np.r_[o[1:] - c[:-1], np.nan] / med
    inout = (np.abs(g1) > 8) & (np.abs(g2) > 8) & (np.sign(g1) != np.sign(g2))
    holes = d.gap_h.values
    wk = d.ts.dt.dayofweek.values
    long_nonwk = np.flatnonzero((holes > 4) & ~((holes > 40) & (holes < 60) & (wk == 6)))
    p(f"{src} {ser}: n={len(d)} {d.ts.iloc[0]} -> {d.ts.iloc[-1]} guard={int(d.guard.sum())} "
      f"in-out(8 med ranges)={int(inout.sum())} gaps>4h={int((holes>4).sum())} non-weekend gaps>4h={len(long_nonwk)}")
    for j in long_nonwk[:12]:
        p(f"     non-weekend gap {holes[j]:.1f}h before {d.ts.iloc[j]}")
for ser in ("ES", "YM", "RTY", "NQ", "CL"):
    for gv in (1, 2):
        d = L.load_series("C1H", ser, "1h", guard_version=gv)
        p(f"C1H {ser} guard v{gv}: n={len(d)} guard bars={int(d.guard.sum())} gaps>50h={(d.gap_h>50).sum()} max gap {d.gap_h.max():.0f}h")
d = L.load_series("BTC1H", "BTC", "1h")
p(f"BTC1H n={len(d)} {d.ts.iloc[0]} -> {d.ts.iloc[-1]} gaps>1.5h={(d.gap_h>1.5).sum()} max gap {d.gap_h.max():.1f}h")
open(L.RES + "/qc.txt", "w").write("\n".join(out) + "\n")
