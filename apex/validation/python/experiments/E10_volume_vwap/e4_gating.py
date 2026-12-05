"""E10 extension E4 (pre-registered in section E): data-quality gating rules on natural data.
 (a) ATR-scaled interleave detector (VX-08-8)      (b) missing / zero volume on natural feeds
 (c) roll-window RVOL depression (VX-08-11)        (d) median-baseline cut-off portability (VX-08-2, part 2)
Run: python3 -I e4_gating.py -> out/e4_gating.txt
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import ext_common as X  # noqa: E402
from x2_rvol_variants import tod_rvol_median, kappa  # noqa: E402

OUT = L.OUT + "e4_gating.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


# ------------------------------------------------------------------------------------------------ (a)
def interleave_rate(d, x):
    c = d.close.values.astype(float)
    A = L.atr(d)
    a_prev = np.r_[np.nan, A[:-1]]
    m1 = np.r_[np.nan, np.diff(c)]                       # C_t - C_{t-1}
    back = np.r_[np.abs(c[2:] - c[:-2]), np.nan, np.nan]  # |C_{t+1} - C_{t-1}| aligned at t
    back = np.r_[np.nan, back[:-1]]
    ok = ~np.isnan(a_prev) & ~np.isnan(back) & ~np.isnan(m1)
    ev = ok & (np.abs(m1) > x * a_prev) & (back <= 0.1 * np.abs(m1))
    return 1000.0 * ev.sum() / ok.sum(), int(ev.sum()), int(ok.sum())


def part_a():
    say("(a) ATR-scaled interleave detector: |C_t - C_t-1| > x*A_t-1 and |C_t+1 - C_t-1| <= 0.1*|C_t - C_t-1| (per 1,000 bars)")
    gc1h = L.load_cme("GC", "1h")
    clean1h = [(f"C2 {s} 1h", L.load_cme(s, "1h")) for s in ["ES", "NQ", "YM", "RTY", "CL"]]
    clean1h += [("N1 NQ 1h", C.n1("1h")), ("B1 BTC 1h", L.load_btc_csv()), ("B2 BTC 1h", L.load_btc_binance())]
    desc = [("raw GC 1min (amt_data)", L.load_cme("GC", "1min")),
            ("data-lab GC 1h (clean rule)", X.load_lab("GC", "1h", clean=True)),
            ("data-lab GC 1h (no clean)", X.load_lab("GC", "1h", clean=False)),
            ("data-lab GC 1m (clean rule)", X.load_lab("GC", "1m", clean=True)),
            ("data-lab GC 1m (no clean)", X.load_lab("GC", "1m", clean=False))]
    desc += [(f"C1 {s} 1min", L.load_cme(s, "1min")) for s in ["ES", "NQ", "YM", "RTY", "CL"]]
    res = {}
    for name, d in [("raw GC 1h (amt_data) [positive control]", gc1h)] + clean1h + desc:
        r = {x: interleave_rate(d, x) for x in (1.0, 1.5, 2.0)}
        res[name] = r
        say(f"  {name:42s} n={r[1.5][2]:7d}  x=1.0: {r[1.0][0]:6.2f}  x=1.5: {r[1.5][0]:6.2f} ({r[1.5][1]} ev)  x=2.0: {r[2.0][0]:6.2f}")
    pos = res["raw GC 1h (amt_data) [positive control]"][1.5][0]
    worst = max(res[n][1.5][0] for n, _ in clean1h)
    ok = pos >= 20 and worst <= 2
    say(f"  PRE-REGISTERED RULE (x=1.5): GC 1h {pos:.2f} >= 20 and max clean 1h {worst:.2f} <= 2  -> {'PASS' if ok else 'FAIL'}")


# ------------------------------------------------------------------------------------------------ (b)
def bar_flags(v):
    v = pd.Series(v, dtype=float)
    vz = v.fillna(0.0)
    nav = v.isna().astype(float).rolling(100, min_periods=100).mean() == 1.0
    sum50 = vz.rolling(50, min_periods=50).sum() == 0
    novol = nav | sum50
    zero = ((vz == 0).astype(float).rolling(100, min_periods=100).mean() > 0.10)
    std0 = v.rolling(100, min_periods=100).std() == 0
    same = (v.diff() == 0).astype(int)
    run = same.groupby((same == 0).cumsum()).cumsum() + 1   # length of the identical run ending at t
    const = std0 | (run >= 20)
    have = v.index >= 99
    return novol.values & have, zero.values & have, const.values & have, have


def zero_runs(v, min_len=100):
    z = (pd.Series(v, dtype=float).fillna(0.0).values == 0)
    runs = []
    i, n = 0, len(z)
    while i < n:
        if z[i]:
            j = i
            while j < n and z[j]:
                j += 1
            if j - i >= min_len:
                runs.append((i, j))
            i = j
        else:
            i += 1
    return runs


def part_b():
    say("\n(b) missing / zero volume on natural feeds (bar-level flags over the last 100 bars)")
    clean = [(f"C1 {s} 1min", L.load_cme(s, "1min")) for s in ["ES", "NQ", "YM", "RTY", "CL"]]
    clean += [("N1 NQ 5m", C.n1("5min")), ("EURUSD 15m broker (MT5)", X.load_lab("EURUSD_15M", "15m", clean=False, tz="UTC")),
              ("EURUSD 1h broker", X.load_lab("EURUSD_1H", "1h", clean=False, tz="UTC")), ("B2 Binance BTC 1h", L.load_btc_binance())]
    fp_ok = True
    for name, d in clean:
        nv, zh, cs, have = bar_flags(d.volume.values)
        anyf = (nv | zh | cs)[have]
        rate = anyf.mean()
        fp_ok &= rate <= 0.01
        say(f"  CLEAN {name:28s} n={have.sum():8d} flagged any {rate*100:6.3f}%  (NO-VOL {nv[have].mean()*100:.3f}%, "
            f"ZERO-HEAVY {zh[have].mean()*100:.3f}%, CONSTANT {cs[have].mean()*100:.3f}%)")
    bad = [("MNQ_SK 1m (zero-volume stretch)", X.load_lab("MNQ_SK", "1m", clean=False)),
           ("Bitstamp BTC 1h", X.load_lab("BTC", "1h", clean=False, tz="UTC")),
           ("Bitstamp BTC 1m", X.load_lab("BTC", "1m", clean=False, tz="UTC"))]
    sens_ok = True
    for name, d in bad:
        v = d.volume.values.astype(float)
        nv, zh, cs, have = bar_flags(v)
        runs = zero_runs(v, 100)
        inrun = np.zeros(len(v), bool)
        lags = []
        for a, b in runs:
            inrun[a:b] = True
            hit = np.nonzero((nv | zh)[a:b])[0]
            lags.append(hit[0] if len(hit) else b - a)
        s = (nv | zh)[inrun].mean() if inrun.any() else np.nan
        sens_ok &= (s >= 0.95) if inrun.any() else True
        say(f"  BAD   {name:32s} bars {len(v):8d}; zero runs >=100 bars: {len(runs)} covering {inrun.sum()} bars; "
            f"flagged (NO-VOL or ZERO-HEAVY) inside runs {s*100:6.2f}%; lag to first flag median {np.median(lags) if lags else np.nan:.0f} "
            f"max {max(lags) if lags else np.nan} bars; flagged any outside runs {(nv | zh | cs)[~inrun & have].mean()*100:.2f}%")
        if name.startswith("Bitstamp BTC 1h"):
            yr = d.ts.dt.year.values
            for y in range(2012, 2027):
                m = (yr == y) & have
                if m.any():
                    say(f"      {y}: ZERO-HEAVY {zh[m].mean()*100:5.1f}%  NO-VOL {nv[m].mean()*100:5.1f}%  share V==0 {np.mean(v[m] == 0)*100:5.1f}%")
    say(f"  PRE-REGISTERED RULE: false-positive <= 1% on every clean series: {'PASS' if fp_ok else 'FAIL'}; "
        f">= 95% of zero-run bars flagged: {'PASS' if sens_ok else 'FAIL'}")


# ------------------------------------------------------------------------------------------------ (c)
def part_c():
    say("\n(c) roll-window RVOL depression, C2 1h unadjusted (vendor rolls ROLL_UTC)")
    rows = []
    for s in ["ES", "NQ", "YM", "RTY"]:
        d = C.c2_1h(s)
        d["slot"] = d.ts.dt.strftime("%H")
        d["rv_mean"] = L.tod_rvol(d, "slot", 20, 10)
        d["rv_med"] = tod_rvol_median(d, "slot", 20, 10)
        sess = d.sess.values
        us = np.unique(sess)
        win_all = np.zeros(len(d), bool)
        for r in L.ROLL_UTC:
            i0 = int(np.searchsorted(d.ts_utc.values, np.datetime64(pd.Timestamp(r))))
            if i0 >= len(d):
                continue
            k = int(np.searchsorted(us, sess[i0]))
            pre = np.isin(sess, us[max(0, k - 2):k])
            post = np.isin(sess, us[k:k + 3])
            win_all |= pre | post
            for lab, m in [("PRE", pre), ("POST", post)]:
                rows.append((s, r, lab, np.nanmedian(d.rv_mean.values[m]), np.nanmedian(d.rv_med.values[m]), int(m.sum())))
        ctrl = ~win_all & ~np.isnan(d.rv_med.values)
        rows.append((s, "all other bars", "CTRL", np.nanmedian(d.rv_mean.values[ctrl]), np.nanmedian(d.rv_med.values[ctrl]), int(ctrl.sum())))
    for r in rows:
        say(f"  {r[0]:4s} {str(r[1]):18s} {r[2]:4s} median RVOL mean-baseline {r[3]:.3f}  median-baseline {r[4]:.3f}  (n {r[5]})")
    for lab in ["PRE", "POST", "CTRL"]:
        mm = [r[3] for r in rows if r[2] == lab and not np.isnan(r[3])]
        md = [r[4] for r in rows if r[2] == lab and not np.isnan(r[4])]
        say(f"  pooled {lab:4s}: median over windows of the window medians: mean-baseline {np.median(mm):.3f}, median-baseline {np.median(md):.3f} (windows {len(mm)})")
    for lab in ["PRE", "POST"]:
        say(f"  rule (doc 08) on the pooled {lab} value, median baseline: "
            + ("<= 0.8 -> keep exclusion" if np.median([r[4] for r in rows if r[2] == lab]) <= 0.8 else
               "0.9-1.1 -> no exclusion needed" if 0.9 <= np.median([r[4] for r in rows if r[2] == lab]) <= 1.1 else "inconclusive"))


# ------------------------------------------------------------------------------------------------ (d)
def part_d():
    say("\n(d) median-baseline cut-off portability: shares with mean (>=1.5, <0.8) vs median (>=1.75, <0.93)")
    sets = [(f"C1 {s} 5m", C.c1_5m(s), "%H:%M") for s in ["ES", "NQ", "YM", "RTY", "CL"]]
    sets += [(f"C2 {s} 1h", C.c2_1h(s), "%H") for s in ["ES", "NQ", "YM", "RTY", "CL"]]
    sets += [("N1 NQ 1h", C.n1("1h"), "%H")]
    allok = True
    for name, d, fmt in sets:
        d["slot"] = d.ts.dt.strftime(fmt)
        a = L.tod_rvol(d, "slot", 20, 10)
        b = tod_rvol_median(d, "slot", 20, 10)
        m = ~np.isnan(a) & ~np.isnan(b) & np.isfinite(a) & np.isfinite(b)
        a, b = a[m], b[m]
        hi_a, hi_b, lo_a, lo_b = (a >= 1.5).mean(), (b >= 1.75).mean(), (a < 0.8).mean(), (b < 0.93).mean()
        ok = abs(hi_a - hi_b) <= 0.03 and abs(lo_a - lo_b) <= 0.03
        allok &= ok
        say(f"  {name:10s} n={m.sum():6d}  high {hi_a*100:5.1f}% vs {hi_b*100:5.1f}%  low {lo_a*100:5.1f}% vs {lo_b*100:5.1f}%  "
            f"kappa(high) {kappa(a >= 1.5, b >= 1.75):.3f} kappa(low) {kappa(a < 0.8, b < 0.93):.3f}  -> {'within 3 pp' if ok else 'OUTSIDE 3 pp'}")
    say(f"  PRE-REGISTERED RULE: all within +/-3 pp -> {'PASS' if allok else 'FAIL'}")


if __name__ == "__main__":
    say("E10 extension E4: gating rules on natural data")
    part_a()
    part_b()
    part_c()
    part_d()
    open(OUT, "w").write("\n".join(lines) + "\n")
