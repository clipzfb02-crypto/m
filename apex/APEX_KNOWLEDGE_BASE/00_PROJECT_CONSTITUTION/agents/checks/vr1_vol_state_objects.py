"""Agent-06 check VR1: the engine's three volatility-state objects, measured side by side.

The engine keeps three separate volatility states (ARCH §3.1 rows 02, 09, 20; MATH F-03, F-16..F-20):
  pi_ds / vState  M09: TR / mean TR of the same home-zone slot over the previous <= 20 occurrences (>= 5, else 1),
                  RMA 14, percentrank over 500 (F-17); Hys-B 15/35, 85/65, dwell 10 (F-18); WARMUP latch (R-32).
  psi / g         M09 -> M20 cone tercile: percentrank(ATR14 / close, 500), cut at 33.33 / 66.67 (F-19). Not
                  deseasonalised.
  lvr             M02 -> M17 prior level: ln(ATR14 / ATR100) (F-03).
plus the shock flag TR >= 3 * ATR14[1] (F-20) whose window ceil(H/4) blocks markers.

Questions (descriptive, no outcome is used, nothing is fitted):
  Q1  How much of each variable is time of day? eta2 = between-slot share of its variance (30-minute home-zone slots
      on 5m, 60-minute on 1h), on post-warm-up bars. pi_raw = percentrank(ATR14, 500) is shown for reference.
  Q2  How closely do the three agree? Spearman rank correlations; vState x g cross-tab.
  Q3  How often does each label change? Switches per 1,000 bars; share of bars on which F-19's Q_reg = 0.8
      (tercile age < ceil(H/6)) for H = 20 and 60.
  Q4  How often does volatility alone block a marker (V check, H = 60)? Share EXPANDED, share with shockAge < 15,
      their union, and P(shock window | EXPANDED).
  Q5  CME only: share of bars in the US cash session (09:30-16:00 New York) among all bars, among g = 2 bars and
      among EXPANDED bars.
Controls on the ES 5m timestamps (OHLC from 12 Brownian sub-steps per bar, seed fixed): an iid walk with constant
volatility, and the same walk scaled by ES 5m's median-TR slot profile (a pure clock, no clustering).

Also printed first: unit self-tests of the helpers (Pine percentrank, RMA seed, Hys-B EX-16, ages) and the bar at
which the pct_ds warm-up latch first holds on each dataset (to compare with MATH AI-5).
Simplifications against the built engine (stated, not hidden): slot tables are written from bar 0, not bar 13;
the occurrence key is (home-zone calendar date, slot); data are loaded as stored (no clean, no roll repair), as
in KB12 check V1; no engine-bar / dataOK gating.

Run from the repository root with the scratchpad venv used by the other checks:
  /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python \
      apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/vr1_vol_state_objects.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/vr1_vol_state_objects.out.txt
Data: apex/validation/data (git-ignored), apexdata.load(sym, tf).
"""
import math
import os
import sys

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
import apexdata  # noqa: E402

SEED = 20261211
W = 500


def rma(x, n):
    """Wilder RMA seeded with the SMA of the first n values (Pine ta.rma); x must be finite from index 0."""
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.mean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def true_range(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    tr[0] = h[0] - l[0]
    return tr


def percentrank(x, n=W):
    """Pine ta.percentrank: 100 * #{i = 1..n : x[t-i] <= x[t]} / n; na if any value in the window (or x[t]) is na."""
    out = np.full(len(x), np.nan)
    if len(x) <= n:
        return out
    win = sliding_window_view(x[:-1], n)          # row k = x[k .. k+n-1], the window for t = k + n
    cur = x[n:]
    step = 20000
    for s in range(0, len(cur), step):
        w = win[s:s + step]
        c = cur[s:s + step]
        bad = ~np.isfinite(w).all(axis=1) | ~np.isfinite(c)
        v = 100.0 * (w <= c[:, None]).sum(axis=1) / n
        v[bad] = np.nan
        out[n + s:n + s + len(c)] = v
    return out


def slots(t_ms, home, minutes):
    ts = pd.to_datetime(t_ms, unit="ms", utc=True).tz_convert(home)
    width = 60 if minutes >= 60 else 30
    slot = (ts.hour * 60 + ts.minute) // width
    date = np.asarray(ts.normalize().view("int64"))
    return ts, np.asarray(slot), date


def ds_ratio(tr, slot, date):
    """F-17: per (slot, date) occurrence the mean TR; m = mean over the previous min(n, 20) occurrences of the slot;
    ratio = TR / m if n >= 5 and m > 0 else 1.0. Returns ratio and n (previous occurrences, capped at 20)."""
    df = pd.DataFrame({"tr": tr, "slot": slot, "date": date})
    per = df.groupby(["slot", "date"], sort=True)["tr"].mean().reset_index()
    g = per.groupby("slot")["tr"]
    per["m"] = g.transform(lambda s: s.shift(1).rolling(20, min_periods=1).mean())
    per["n"] = per.groupby("slot").cumcount().clip(upper=20)
    m = df.merge(per[["slot", "date", "m", "n"]], on=["slot", "date"], how="left")
    mv, nv = m["m"].to_numpy(), m["n"].to_numpy()
    ok = (nv >= 5) & np.isfinite(mv) & (mv > 0)
    ratio = np.where(ok, tr / np.where(ok, mv, 1.0), 1.0)
    return ratio, nv


def hys_b(pi, lo_in=15, lo_out=35, hi_in=85, hi_out=65, dwell=10):
    """F-18. States 0 C, 1 N, 2 E; -1 before the first valid pi (WARMUP)."""
    st = np.full(len(pi), -1, dtype=int)
    cur, dw = -1, 0
    for i, p in enumerate(pi):
        if np.isfinite(p):
            if cur == -1:
                cur = 0 if p <= lo_in else (2 if p >= hi_in else 1)
                dw = 0
            elif dw < dwell:
                dw += 1
            else:
                new = cur
                if cur == 1:
                    new = 0 if p <= lo_in else (2 if p >= hi_in else 1)
                elif cur == 0:
                    new = 2 if p >= hi_in else (1 if p > lo_out else 0)
                else:
                    new = 0 if p <= lo_in else (1 if p < hi_out else 2)
                dw = 0 if new != cur else dw + 1
                cur = new
        st[i] = cur
    return st


def age_since_change(lab):
    age = np.zeros(len(lab), dtype=int)
    for i in range(1, len(lab)):
        age[i] = 0 if lab[i] != lab[i - 1] else age[i - 1] + 1
    return age


def shock_age(shock):
    age = np.full(len(shock), 10 ** 9)
    last = -10 ** 9
    for i, s in enumerate(shock):
        if s:
            last = i
        age[i] = i - last
    return age


def eta2(v, slot):
    s = pd.Series(v)
    tot = float(((s - s.mean()) ** 2).sum())
    if tot <= 0:
        return float("nan")
    within = float(((s - s.groupby(slot).transform("mean")) ** 2).sum())
    return 1.0 - within / tot


def switches_per_1000(lab):
    return 1000.0 * float(np.mean(lab[1:] != lab[:-1]))


def analyse(name, t_ms, h, l, c, home, cme, minutes):
    tr = true_range(h, l, c)
    a = rma(tr, 14)
    abar = rma(tr, 100)
    lvr = np.log(a / abar)
    psi = percentrank(a / c)
    g = np.where(psi < 100 / 3, 0, np.where(psi < 200 / 3, 1, 2)).astype(float)
    g[~np.isfinite(psi)] = np.nan
    pi_raw = percentrank(a)
    ts, slot, date = slots(t_ms, home, minutes)
    ratio, nocc = ds_ratio(tr, slot, date)
    x = rma(ratio, 14)
    pi_ds = percentrank(x)
    warm_ok = pd.Series((nocc >= 5).astype(float)).rolling(W, min_periods=W).min().to_numpy() == 1.0
    warm_ok &= np.isfinite(pi_ds)
    latch = np.maximum.accumulate(warm_ok)
    pi_feed = np.where(latch, pi_ds, np.nan)
    vst = hys_b(pi_feed)
    a1 = np.r_[np.nan, a[:-1]]
    shock = np.isfinite(a1) & (tr >= 3 * a1)
    sage = shock_age(shock)

    valid = latch & np.isfinite(psi) & np.isfinite(lvr) & np.isfinite(pi_raw) & (vst >= 0)
    n = int(valid.sum())
    if n < 2000:
        return {"name": name, "bars": n, "short": True}
    sl = slot[valid]
    r = {"name": name, "bars": n, "first_valid": int(np.argmax(valid)), "latch_bar": int(np.argmax(latch)),
         "total": len(c)}
    r["eta_pids"] = eta2(pi_ds[valid], sl)
    r["eta_piraw"] = eta2(pi_raw[valid], sl)
    r["eta_psi"] = eta2(psi[valid], sl)
    r["eta_lvr"] = eta2(lvr[valid], sl)
    d = pd.DataFrame({"pids": pi_ds[valid], "psi": psi[valid], "lvr": lvr[valid], "piraw": pi_raw[valid]})
    sp = d.corr(method="spearman")
    r["rho_pids_psi"] = sp.loc["pids", "psi"]
    r["rho_pids_lvr"] = sp.loc["pids", "lvr"]
    r["rho_psi_lvr"] = sp.loc["psi", "lvr"]
    r["rho_piraw_psi"] = sp.loc["piraw", "psi"]
    v, gg = vst[valid], g[valid].astype(int)
    r["shareC"], r["shareN"], r["shareE"] = [float(np.mean(v == k)) for k in (0, 1, 2)]
    r["g2_given_E"] = float(np.mean(gg[v == 2] == 2)) if (v == 2).any() else float("nan")
    r["g0_given_E"] = float(np.mean(gg[v == 2] == 0)) if (v == 2).any() else float("nan")
    r["g0_given_C"] = float(np.mean(gg[v == 0] == 0)) if (v == 0).any() else float("nan")
    r["opposite"] = float(np.mean(((v == 2) & (gg == 0)) | ((v == 0) & (gg == 2))))
    r["sw_v"] = switches_per_1000(v)
    r["sw_g"] = switches_per_1000(gg)
    gage = age_since_change(g[valid])
    r["qreg08_H20"] = float(np.mean(gage < math.ceil(20 / 6)))
    r["qreg08_H60"] = float(np.mean(gage < math.ceil(60 / 6)))
    sv = sage[valid]
    blk = sv < 15
    r["blk_E"] = float(np.mean(v == 2))
    r["blk_shock60"] = float(np.mean(blk))
    r["blk_union"] = float(np.mean((v == 2) | blk))
    r["shockwin_given_E"] = float(np.mean(blk[v == 2])) if (v == 2).any() else float("nan")
    if cme:
        tv = ts[valid]
        mins = tv.hour * 60 + tv.minute
        rth = np.asarray((mins >= 570) & (mins < 960) & (tv.day_of_week < 5))
        r["rth_all"] = float(np.mean(rth))
        r["rth_g2"] = float(np.mean(rth[gg == 2])) if (gg == 2).any() else float("nan")
        r["rth_E"] = float(np.mean(rth[v == 2])) if (v == 2).any() else float("nan")
    return r


def synth(t_ms, scale, rng, sub=12):
    n = len(t_ms)
    steps = rng.standard_normal((n, sub)) * (scale[:, None] / math.sqrt(sub))
    paths = np.cumsum(steps, axis=1)
    start = np.r_[0.0, np.cumsum(paths[:, -1])[:-1]]
    o = start
    c = start + paths[:, -1]
    full = start[:, None] + paths
    h = np.maximum(o, full.max(axis=1))
    l = np.minimum(o, full.min(axis=1))
    base = 10000.0
    return h + base, l + base, c + base


def fmt(v, p=3):
    return "-" if v is None or (isinstance(v, float) and not np.isfinite(v)) else ("%.*f" % (p, v))


def self_test():
    """Unit cases for the helpers (printed, so a reader can see them pass)."""
    out = []
    pr = percentrank(np.array([1.0, 2, 3, 4, 2.5, 5, 0]), 4)
    out.append(("percentrank n=4 at t=4..6 is 50/100/0 (Pine: share of the previous n values <= x[t])",
                list(pr[4:]) == [50.0, 100.0, 0.0]))
    rm = rma(np.array([1.0, 2, 3, 4, 5]), 2)
    out.append(("rma n=2 seeds with the SMA 1.5, then 2.25, 3.125, 4.0625", np.allclose(rm[1:], [1.5, 2.25, 3.125, 4.0625])))
    st = hys_b(np.r_[np.full(3, 50.0), np.full(4, 90.0), np.full(20, 10.0)])
    out.append(("Hys-B EX-16: a 4-bar burst to 90 inside the first dwell is ignored; pi = 10 enters C at bar 11",
                (st[:11] == 1).all() and (st[11:] == 0).all()))
    st2 = hys_b(np.r_[np.full(1, 90.0), np.full(30, 50.0)])
    out.append(("Hys-B: E entered on the first valid bar holds 11 bars (D + 1), then N", (st2[:11] == 2).all() and st2[11] == 1))
    sa = shock_age(np.array([False, True, False, False]))
    out.append(("shockAge 0 on the shock bar, then 1, 2", list(sa[1:]) == [0, 1, 2]))
    ga = age_since_change(np.array([0, 0, 1, 1, 1]))
    out.append(("gAge 0 on the change bar (R-86)", list(ga) == [0, 1, 0, 1, 2]))
    return out


def main():
    rng = np.random.default_rng(SEED)
    jobs = [("ES", "5m", "America/New_York", True), ("NQL", "5m", "America/New_York", True),
            ("CL", "5m", "America/New_York", True), ("GC", "5m", "America/New_York", True),
            ("ES", "1h", "America/New_York", True), ("NQL", "1h", "America/New_York", True),
            ("BTC", "1h", "UTC", False)]
    rows, es5 = [], None
    for sym, tf, home, cme in jobs:
        try:
            df = apexdata.load(sym, tf)
        except Exception as e:  # report, do not hide
            print("LOAD FAIL", sym, tf, repr(e))
            continue
        df = df.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)
        t = df["time"].to_numpy()
        span = "%s..%s" % (pd.to_datetime(t[0], unit="ms").date(), pd.to_datetime(t[-1], unit="ms").date())
        minutes = apexdata.TF_MIN[tf]
        rows.append(analyse("%s %s (%s)" % (sym, tf, span), t, df["high"].to_numpy(), df["low"].to_numpy(),
                            df["close"].to_numpy(), home, cme, minutes))
        if sym == "ES" and tf == "5m":
            es5 = df
    if es5 is not None:
        t = es5["time"].to_numpy()
        tr = true_range(es5["high"].to_numpy(), es5["low"].to_numpy(), es5["close"].to_numpy())
        _, slot, _ = slots(t, "America/New_York", 5)
        prof = pd.Series(tr).groupby(slot).median()
        s = prof.reindex(slot).to_numpy()
        s = s / np.nanmean(s)
        h, l, c = synth(t, np.ones(len(t)), rng)
        rows.append(analyse("control: iid walk, constant vol (ES 5m times)", t, h, l, c, "America/New_York", True, 5))
        h, l, c = synth(t, s, rng)
        rows.append(analyse("control: iid walk x ES 5m slot clock", t, h, l, c, "America/New_York", True, 5))

    print("Agent-06 check VR1 - the engine's three volatility-state objects (pi_ds/vState, psi/g, lvr); seed %d" % SEED)
    print("Self-test:")
    for label, ok in self_test():
        print("  %s  %s" % ("PASS" if ok else "FAIL", label))
    print("Warm-up: first bar index (0-based, from the first loaded bar) at which the pct_ds latch holds; compare MATH")
    print("F-17 / AI-5 (5m 1,894, 1h 629 bars at 5 sessions, counted from bar 13 on a 23 h CME day):")
    for r in rows:
        print("  %-52s latch at bar %7d of %7d" % (r["name"], r.get("latch_bar", -1), r.get("total", -1)))
    print()
    print("Post-warm-up bars only (pct_ds latch, 500-bar windows, ATR100). eta2 = between-slot variance share.\n")
    print("Q1 time of day (eta2) and Q2 agreement (Spearman)")
    print("%-52s %7s %7s %7s %7s %7s | %7s %7s %7s %7s" % ("dataset", "bars", "pi_ds", "pi_raw", "psi", "lvr",
                                                          "ds~psi", "ds~lvr", "psi~lvr", "raw~psi"))
    for r in rows:
        if r.get("short"):
            print("%-52s %7d  (too few post-warm-up bars)" % (r["name"], r["bars"]))
            continue
        print("%-52s %7d %7s %7s %7s %7s | %7s %7s %7s %7s" % (
            r["name"], r["bars"], fmt(r["eta_pids"]), fmt(r["eta_piraw"]), fmt(r["eta_psi"]), fmt(r["eta_lvr"]),
            fmt(r["rho_pids_psi"]), fmt(r["rho_pids_lvr"]), fmt(r["rho_psi_lvr"]), fmt(r["rho_piraw_psi"])))
    print("\nQ2 cross-tab and Q3 label churn")
    print("%-52s %6s %6s %6s %7s %7s %7s %7s | %6s %6s %7s %7s" % (
        "dataset", "C", "N", "E", "g2|E", "g0|E", "g0|C", "oppos", "sw_v", "sw_g", "Qr.8H20", "Qr.8H60"))
    for r in rows:
        if r.get("short"):
            continue
        print("%-52s %6s %6s %6s %7s %7s %7s %7s | %6s %6s %7s %7s" % (
            r["name"], fmt(r["shareC"]), fmt(r["shareN"]), fmt(r["shareE"]), fmt(r["g2_given_E"]),
            fmt(r["g0_given_E"]), fmt(r["g0_given_C"]), fmt(r["opposite"]), fmt(r["sw_v"], 1), fmt(r["sw_g"], 1),
            fmt(r["qreg08_H20"]), fmt(r["qreg08_H60"])))
    print("\nQ4 volatility-only marker blocks at H = 60 (EXPANDED; shockAge < 15) and Q5 US cash-session share (CME)")
    print("%-52s %7s %7s %7s %9s | %7s %7s %7s" % ("dataset", "E", "shock15", "union", "shock|E",
                                                  "RTH all", "RTH g2", "RTH E"))
    for r in rows:
        if r.get("short"):
            continue
        print("%-52s %7s %7s %7s %9s | %7s %7s %7s" % (
            r["name"], fmt(r["blk_E"]), fmt(r["blk_shock60"]), fmt(r["blk_union"]), fmt(r["shockwin_given_E"]),
            fmt(r.get("rth_all")), fmt(r.get("rth_g2")), fmt(r.get("rth_E"))))


if __name__ == "__main__":
    main()
