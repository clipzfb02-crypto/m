"""KB12 check V1: how often does the engine's shock rule fire, and how much of it is the intraday clock?

Rule under test (APEX_MATHEMATICS.md F-20, M09): shock_t = TR_t >= 3 * ATR14_{t-1}; the V check (no marker)
fails while shockAge < ceil(H/4).

For each dataset this script reports:
  rate        shocks per 1,000 bars (raw rule, exactly F-20);
  ds_rate     the same rule applied to the time-of-day-deseasonalised ratio TR / m_slot (m_slot = mean TR of the
              same 30-minute slot over the previous 20 trading days, >= 5 days else ratio 1; the F-17 slot table),
              i.e. ratio_t >= 3 * RMA14(ratio)_{t-1};
  top_slot    the home-clock slot holding the most raw shocks, its share of all raw shocks and its share of bars;
  open_share  CME only: share of raw shocks in the slot containing 09:30 ET (09:30 slot on 5m, 09:00 bar on 1h);
  blk20/blk60 share of bars on which shockAge < ceil(H/4) (H = 20 -> 5 bars, H = 60 -> 15 bars), i.e. bars on which
              F-20 alone blocks a marker.
Two synthetic controls on the ES 5m timestamps: an iid Gaussian walk with constant volatility, and the same walk with
ES's own per-slot volatility profile (a pure clock, no clustering). OHLC from 12 Brownian sub-steps per bar.

Run (from the repository root):
  /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/apexvenv/bin/python \
      apex/APEX_KNOWLEDGE_BASE/12_VOLATILITY/checks/shock_rule_rates.py \
      > apex/APEX_KNOWLEDGE_BASE/12_VOLATILITY/checks/shock_rule_rates.out.txt
Data: apex/validation/data (git-ignored), loaded with apexdata.load(sym, tf) as stored (no clean/drop_thin).
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
import apexdata  # noqa: E402

SEED = 20261211


def rma(x, n):
    """Wilder RMA seeded with the SMA of the first n valid values (Pine ta.rma)."""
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


def shock_age_block(shock, k):
    """share of bars with shockAge < k (bars since the last shock, 0 on the shock bar)."""
    age = np.full(len(shock), 10 ** 9)
    last = -10 ** 9
    for i, s in enumerate(shock):
        if s:
            last = i
        age[i] = i - last
    return float(np.mean(age < k))


def slot_frame(t_ms, home):
    ts = pd.to_datetime(t_ms, unit="ms", utc=True).tz_convert(home)
    if home == "UTC":
        day = ts.normalize()
    else:  # CME trading day = New York date of t + 6 h (day opens 18:00 ET)
        day = (ts + pd.Timedelta(hours=6)).normalize()
    slot = ts.hour * 2 + ts.minute // 30
    return ts, np.asarray(day.view("int64")), np.asarray(slot)


def deseason_ratio(tr, day, slot):
    """TR / mean TR of the same slot over the previous 20 trading days (>= 5 days, else 1)."""
    df = pd.DataFrame({"tr": tr, "day": day, "slot": slot})
    per = df.groupby(["slot", "day"])["tr"].mean().reset_index().sort_values(["slot", "day"])
    per["m"] = per.groupby("slot")["tr"].transform(lambda s: s.shift(1).rolling(20, min_periods=5).mean())
    m = df.merge(per[["slot", "day", "m"]], on=["slot", "day"], how="left")["m"].to_numpy()
    ratio = np.where((m > 0) & np.isfinite(m), tr / np.where(m > 0, m, 1.0), 1.0)
    return ratio


def analyse(name, t_ms, o, h, l, c, home, cme):
    tr = true_range(h, l, c)
    a = rma(tr, 14)
    a1 = np.r_[np.nan, a[:-1]]
    valid = np.isfinite(a1)
    shock = valid & (tr >= 3 * a1)
    ts, day, slot = slot_frame(t_ms, home)
    ratio = deseason_ratio(tr, day, slot)
    ar = rma(ratio, 14)
    ar1 = np.r_[np.nan, ar[:-1]]
    shock_ds = np.isfinite(ar1) & (ratio >= 3 * ar1)
    n = int(valid.sum())
    res = {"name": name, "bars": n,
           "rate": 1000 * shock[valid].mean(), "ds_rate": 1000 * shock_ds[valid].mean(),
           "blk20": shock_age_block(shock[valid], 5), "blk60": shock_age_block(shock[valid], 15),
           "blk60_ds": shock_age_block(shock_ds[valid], 15)}
    sv, slv = shock[valid], slot[valid]
    if sv.sum() > 0:
        counts = pd.Series(slv[sv]).value_counts()
        top = int(counts.index[0])
        res["top_slot"] = "%02d:%02d" % (top // 2, 30 * (top % 2))
        res["top_share"] = counts.iloc[0] / sv.sum()
        res["top_bar_share"] = float(np.mean(slv == top))
        if cme:
            open_slot = 19  # 09:30-09:59 slot; on 1h bars the 09:00 bar is slot 18
            minutes = np.median(np.diff(t_ms)) / 60000.0
            if minutes >= 60:
                open_slot = 18
            res["open_share"] = float(np.mean(slv[sv] == open_slot))
            res["open_bar_share"] = float(np.mean(slv == open_slot))
            res["open_share_ds"] = float(np.mean(slv[shock_ds[valid]] == open_slot)) if shock_ds[valid].sum() else float("nan")
    return res


def synth(t_ms, scale, rng, sub=12):
    n = len(t_ms)
    steps = rng.standard_normal((n, sub)) * (scale[:, None] / math.sqrt(sub))
    paths = np.cumsum(steps, axis=1)
    start = np.r_[0.0, np.cumsum(paths[:, -1])[:-1]]
    o = start
    c = start + paths[:, -1]
    h = np.maximum(o, start[:, None].repeat(sub, 1).__add__(paths).max(axis=1))
    l = np.minimum(o, (start[:, None] + paths).min(axis=1))
    base = 10000.0
    return o + base, h + base, l + base, c + base


def main():
    rng = np.random.default_rng(SEED)
    jobs = [("ES", "5m", "America/New_York", True), ("NQL", "5m", "America/New_York", True),
            ("CL", "5m", "America/New_York", True), ("GC", "5m", "America/New_York", True),
            ("ES", "1h", "America/New_York", True), ("NQL", "1h", "America/New_York", True),
            ("BTC", "1h", "UTC", False), ("BTC", "5m", "UTC", False)]
    rows = []
    es5 = None
    for sym, tf, home, cme in jobs:
        try:
            df = apexdata.load(sym, tf)
        except Exception as e:  # report, do not hide
            print("LOAD FAIL", sym, tf, repr(e))
            continue
        if sym == "BTC" and tf == "5m":
            df = df[df["time"] >= pd.Timestamp("2023-01-01", tz="UTC").value // 10 ** 6]
        df = df.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)
        t = df["time"].to_numpy()
        span = "%s..%s" % (pd.to_datetime(t[0], unit="ms").date(), pd.to_datetime(t[-1], unit="ms").date())
        r = analyse("%s %s (%s)" % (sym, tf, span), t, df["open"].to_numpy(), df["high"].to_numpy(),
                    df["low"].to_numpy(), df["close"].to_numpy(), home, cme)
        rows.append(r)
        if sym == "ES" and tf == "5m":
            es5 = df
    if es5 is not None:
        t = es5["time"].to_numpy()
        tr = true_range(es5["high"].to_numpy(), es5["low"].to_numpy(), es5["close"].to_numpy())
        _, day, slot = slot_frame(t, "America/New_York")
        prof = pd.Series(tr).groupby(slot).median()
        s = prof.reindex(slot).to_numpy()
        s = s / np.nanmean(s)
        o, h, l, c = synth(t, np.ones(len(t)), rng)
        rows.append(analyse("synthetic RW, constant vol (ES 5m times)", t, o, h, l, c, "America/New_York", True))
        o, h, l, c = synth(t, s, rng)
        rows.append(analyse("synthetic RW, ES 5m median-TR clock only", t, o, h, l, c, "America/New_York", True))

    print("KB12 check V1 - shock rule F-20 (TR >= 3*ATR14[1]); seed %d" % SEED)
    print("rate/ds_rate per 1,000 bars; blkH = share of bars with shockAge < ceil(H/4)\n")
    hdr = "%-48s %8s %6s %7s %7s %7s %8s %6s %8s %8s %9s %9s %9s" % (
        "dataset", "bars", "rate", "ds_rate", "blk20", "blk60", "blk60ds", "top", "top_sh", "top_bar",
        "open_sh", "open_bar", "open_ds")
    print(hdr)
    for r in rows:
        print("%-48s %8d %6.2f %7.2f %7.3f %7.3f %8.3f %6s %8.3f %8.3f %9s %9s %9s" % (
            r["name"], r["bars"], r["rate"], r["ds_rate"], r["blk20"], r["blk60"], r["blk60_ds"],
            r.get("top_slot", "-"), r.get("top_share", float("nan")), r.get("top_bar_share", float("nan")),
            ("%.3f" % r["open_share"]) if "open_share" in r else "-",
            ("%.3f" % r["open_bar_share"]) if "open_bar_share" in r else "-",
            ("%.3f" % r["open_share_ds"]) if "open_share_ds" in r else "-"))


if __name__ == "__main__":
    main()
