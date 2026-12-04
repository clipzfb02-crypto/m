"""E10 extension E5 (pre-registered in section E): instrument hold-out of the only Q1 cells that showed anything.
21 CME instruments never used in Q1 (data lab 1-minute, cleaned) -> 5m; events/outcomes exactly as A3 (q1_volume_events.events).
HF1 (VX-08-1): REJECT, e(RVOLmed < 0.93) - e(RVOLmed >= 1.75) >= +3 pp, strata instrument x clock x range tercile
HF2 (H1.4)   : REJECT, e(VPCT >= 0.8) - e(VPCT <= 0.4) <= -3 pp, strata instrument x range tercile
HF3 (VX-08-5): HOLD,   e(RVOLmed >= 1.75) - e(RVOLmed < 0.93) >= +3 pp, strata instrument x range tercile
Bootstrap clusters = session dates shared across instruments.  Run: python3 -I e5_fresh_instruments.py
R10 note (2026-12-04): the continuous geometry g = (C - D)/(U - D) is biased on contracts whose 5m ATR is only a few
ticks (barriers are reached only at the next tick beyond them). The HOLD base rate -4.8 pp is that artefact (-0.95 pp
with tick-consistent g'). See r10/r10_e5_checks.py (a) and r10/r10_e5_cleanbase.py; this script is kept unchanged.
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import ext_common as X  # noqa: E402
import q1_volume_events as Q  # noqa: E402
from x2_rvol_variants import tod_rvol_median  # noqa: E402

OUT = L.OUT + "e5_fresh_instruments.txt"
SYMS = ["6A", "6B", "6C", "6E", "6J", "6N", "6S", "HG", "HO", "NG", "SI", "TN", "UB", "ZB", "ZF", "ZN", "ZT", "ZC", "ZM", "ZS", "ZW"]
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def clock3(ts):
    hm = ts.dt.hour * 60 + ts.dt.minute
    b = np.full(len(ts), 2)                          # US 09:30-17:00
    b[((hm >= 18 * 60) | (hm < 3 * 60)).values] = 0  # Asia 18:00-03:00
    b[((hm >= 3 * 60) & (hm < 9 * 60 + 30)).values] = 1
    return b


def build(sym):
    d1 = X.load_lab(sym, "1m", clean=True)
    d = X.to_5m_segments(d1, True)
    d["split"] = sym
    d["slot"] = d.ts.dt.strftime("%H:%M")
    d["rvol"] = tod_rvol_median(d, "slot", 20, 10)
    d["vpct"] = L.rolling_pct(d.volume.values.astype(float), 100, 50)
    E = Q.events(d, 24)
    E["sym"] = sym
    E["clk"] = clock3(pd.Series(pd.to_datetime(E.ts.values)))
    return d, E


def strat_codes(E, use_clock):
    """range-tercile cuts per instrument and class from that instrument's own resolved events."""
    code = np.full(len(E), -1)
    keys = {}
    for (sym, cls), idx in E.groupby(["sym", "cls"]).indices.items():
        q1, q2 = np.nanpercentile(E.rng.values[idx], [100 / 3, 200 / 3])
        t = np.digitize(E.rng.values[idx], [q1, q2])
        for j, ii in enumerate(idx):
            k = (sym, int(E.clk.values[ii]) if use_clock else 0, int(t[j]))
            code[ii] = keys.setdefault(k, len(keys))
    return code


def test(E, cls, feat, g1, g0, use_clock, label, direction):
    X_ = E[(E.cls == cls)].copy()
    x = X_[feat].values
    grp = np.where(g1(x), 1, np.where(g0(x), 0, -1))
    m = (grp >= 0) & ~np.isnan(x)
    X_ = X_[m]; grp = grp[m]
    st = np.unique(X_["st_clk" if use_clock else "st_rng"].values, return_inverse=True)[1]
    est, lo, hi, p, n1, n0 = C.strat_boot(X_.e.values, grp, st, X_.blk.values)
    agree = []; per = []
    for sym, idx in X_.groupby("sym").indices.items():
        g = grp[idx]
        if (g == 1).sum() >= 20 and (g == 0).sum() >= 20:
            Y = X_.iloc[idx]
            sy = np.unique(Y["st_clk" if use_clock else "st_rng"].values, return_inverse=True)[1]
            e1, l1, h1, p1, a1, b1 = C.strat_boot(Y.e.values, g, sy, Y.blk.values, n_boot=500)
            per.append(f"{sym} {e1*100:+.1f}({a1}/{b1})")
            agree.append(np.sign(e1) == direction)
    say(f"  {label}: pooled stratified diff {est*100:+.1f} pp [{lo*100:+.1f}, {hi*100:+.1f}] p={p:.4f} "
        f"(n group1 {n1}, group0 {n0}); sign in hypothesised direction in {sum(agree)}/{len(agree)} instruments with >= 20 per group")
    say("      per instrument: " + ", ".join(per))
    return est, lo, hi, p, sum(agree), len(agree)


def main():
    say("E10 extension E5: instrument hold-out (21 CME instruments not used in Q1; 5m; A3 events; H = 24)")
    allE = []
    for sym in SYMS:
        d, E = build(sym)
        r = E[E.res.isin(["U", "D"])]
        say(f"  {sym:3s}: 5m bars {len(d):6d}, sessions {d.sess.nunique():3d}, segments {d.seg.nunique():3d}, events {len(E):5d} "
            f"(resolved HOLD {int((r.cls=='HOLD').sum())}, REJECT {int((r.cls=='REJECT').sum())}); "
            f"RVOLmed defined on {np.mean(~np.isnan(d.rvol.values))*100:.0f}% of bars")
        allE.append(r)
    E = pd.concat(allE, ignore_index=True)
    E["st_rng"] = strat_codes(E, False)   # cuts from ALL resolved events of the instrument and class
    E["st_clk"] = strat_codes(E, True)
    for cls in ["HOLD", "REJECT"]:
        Y = E[E.cls == cls]
        est, lo, hi, _, p = L.block_boot_mean(Y.e.values, Y.blk.values, 2000)
        say(f"  base rate {cls}: n {len(Y)}, P(cont first) {(Y.res=='U').mean():.3f}, geometry {Y.g.mean():.3f}, "
            f"e {est*100:+.1f} pp [{lo*100:+.1f}, {hi*100:+.1f}]")
    corr = np.corrcoef(np.log(E.rvol[E.rvol > 0].dropna()), E.rng[E.rvol.notna() & (E.rvol > 0)])[0, 1]
    say(f"  corr(ln RVOLmed, range/ATR) at events {corr:.3f}")
    say("\n  PRIMARY FAMILY (Holm over 3):")
    r1 = test(E, "REJECT", "rvol", lambda x: x < 0.93, lambda x: x >= 1.75, True,
              "HF1 REJECT low-minus-high RVOLmed (clock x range strata)", +1)
    r2 = test(E, "REJECT", "vpct", lambda x: x >= 0.8, lambda x: x <= 0.4, False,
              "HF2 REJECT high-minus-low VPCT (range strata)", -1)
    r3 = test(E, "HOLD", "rvol", lambda x: x >= 1.75, lambda x: x < 0.93, False,
              "HF3 HOLD high-minus-low RVOLmed (range strata)", +1)
    adj = L.holm([r1[3], r2[3], r3[3]])
    for lab, r, a, sgn in [("HF1", r1, adj[0], +1), ("HF2", r2, adj[1], -1), ("HF3", r3, adj[2], +1)]:
        ok = sgn * r[0] >= 0.03 and (r[1] > 0 or r[2] < 0) and a < 0.05 and r[4] > r[5] / 2
        say(f"   {lab}: {r[0]*100:+.1f} pp [{r[1]*100:+.1f}, {r[2]*100:+.1f}] Holm p {a:.4f}; sign majority {r[4]}/{r[5]} -> {'PASS' if ok else 'FAIL'}")
    say("\n  [descriptive] HF2 with clock x range strata (the X2 question):")
    test(E, "REJECT", "vpct", lambda x: x >= 0.8, lambda x: x <= 0.4, True, "HF2c REJECT VPCT (clock x range strata)", -1)
    say("  [descriptive] share of low-VPCT (<= 0.4) REJECT events by clock bucket (Asia, London, US): "
        + ", ".join(f"{np.mean(E[(E.cls=='REJECT') & (E.vpct <= 0.4)].clk.values == k)*100:.1f}%" for k in range(3)))
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
