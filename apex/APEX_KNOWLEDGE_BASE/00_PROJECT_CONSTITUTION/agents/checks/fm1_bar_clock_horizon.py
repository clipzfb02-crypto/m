#!/usr/bin/env python3
"""FM1: how long, in clock time, is an H = 60 bar horizon?

Question (Agent 01, market foundations). A vendor prints a 1m or 5m bar only when at
least one trade happens in that interval (KB02 §5, [K6-EM-T3(b)]). The engine counts its
horizon H in bars (ARCH §8; ETA50 is printed in bars). On a thin series, 60 bars can
therefore span much more than 60·tf of clock time inside an open session. This check
measures that stretch on every 1m and 5m file of the data lab.

Definitions (stated before running):
  - t: bar open time in minutes. For a window that starts at bar i, the clock span is
    span_i = t[i+H] - t[i], with H = 60 bar steps. Nominal span = H * tf.
  - A window is EXCLUDED when any single step inside it is >= 45 minutes: the CME daily
    halt (60 min), weekends, holidays and long data holes. The check therefore measures
    only the stretch made by missing prints inside open trading, not scheduled breaks.
  - stretch = span / nominal. Reported: share of included windows with stretch > 1.10 and
    > 1.50, the median and the 90th percentile, overall and split by the window's start
    time: RTH = 09:30-16:00 America/New_York on weekdays, ETH = every other start.
  - BTC (Bitstamp spot, 24/7) is read for its last 365 days only.
  - Auxiliary column: the share of bars with zero volume. A vendor that fills
    minutes without trades with flat zero-volume bars shows no stretch at all, so the two
    conventions (skip or fill) must be told apart before the stretch is read.

Run:
  python3 apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.out.txt
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

H = 60
BIG_GAP_MIN = 45.0
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../validation/data"))


def load_times(path, last_days=None):
    df = pd.read_csv(path, usecols=["time", "volume"]).drop_duplicates("time").sort_values("time")
    if last_days is not None and len(df):
        df = df[df["time"] >= df["time"].iloc[-1] - last_days * 86_400_000]
    t = df["time"].to_numpy(dtype=np.int64)
    vol0 = float((df["volume"].to_numpy() == 0).mean()) if len(df) else float("nan")
    return t, vol0


def stretch_stats(t_ms, tf_min):
    n = t_ms.size
    if n <= H + 1:
        return None
    t = t_ms / 60_000.0
    dt = np.diff(t)                         # dt[k] = t[k+1] - t[k]
    big = (dt >= BIG_GAP_MIN).astype(np.int64)
    cbig = np.concatenate([[0], np.cumsum(big)])   # cbig[k] = number of big steps among dt[0..k-1]
    i = np.arange(0, n - H)
    nbig = cbig[i + H] - cbig[i]            # big steps among dt[i .. i+H-1]
    keep = nbig == 0
    span = t[i + H] - t[i]
    s = span[keep] / (H * tf_min)
    start = pd.to_datetime(t_ms[i[keep]], unit="ms", utc=True).tz_convert("America/New_York")
    mins = start.hour * 60 + start.minute
    rth = (start.dayofweek < 5) & (mins >= 570) & (mins < 960)
    out = {"n_win": int(i.size), "excl": float(1 - keep.mean())}
    for name, mask in (("all", np.ones(s.size, bool)), ("RTH", np.asarray(rth)), ("ETH", ~np.asarray(rth))):
        x = s[mask]
        if x.size == 0:
            out[name] = None
            continue
        out[name] = {
            "n": int(x.size),
            "gt110": float((x > 1.10).mean()),
            "gt150": float((x > 1.50).mean()),
            "med": float(np.median(x)),
            "p90": float(np.quantile(x, 0.90)),
        }
    return out


def fmt(d):
    if d is None:
        return "      -       -      -      -"
    return f"{100*d['gt110']:6.1f}% {100*d['gt150']:6.1f}% {d['med']:5.2f} {d['p90']:5.2f}"


def main():
    print("FM1 bar-clock stretch of an H = 60 bar window (windows with a step >= 45 min excluded)")
    print(f"data: {ROOT}")
    for tf, tf_min in (("1m", 1.0), ("5m", 5.0)):
        rows = []
        for path in sorted(glob.glob(os.path.join(ROOT, f"*_{tf}.csv.gz"))):
            name = os.path.basename(path)[: -len(f"_{tf}.csv.gz")]
            last = 365 if name == "BTC" else None
            t, vol0 = load_times(path, last)
            st = stretch_stats(t, tf_min)
            if st is None:
                continue
            st["vol0"] = vol0
            rows.append((name, t, st))
        rows.sort(key=lambda r: -(r[2]["all"]["gt110"] if r[2]["all"] else 0))
        print()
        print(f"== {tf} bars: columns = share stretch>1.10, share >1.50, median, p90")
        print(f"{'root':10s} {'first':10s} {'last':10s} {'windows':>8s} {'excl':>6s} | "
              f"{'ALL':^28s} | {'RTH starts':^28s} | {'ETH starts':^28s} | vol0")
        for name, t, st in rows:
            d0 = pd.to_datetime(t[0], unit="ms", utc=True).strftime("%Y-%m-%d")
            d1 = pd.to_datetime(t[-1], unit="ms", utc=True).strftime("%Y-%m-%d")
            print(f"{name:10s} {d0} {d1} {st['n_win']:8d} {100*st['excl']:5.1f}% | "
                  f"{fmt(st['all'])} | {fmt(st['RTH'])} | {fmt(st['ETH'])} | {100*st['vol0']:5.2f}%")
        allv = [r[2]["all"]["gt110"] for r in rows if r[2]["all"]]
        print(f"roots: {len(rows)}; median share >1.10: {100*np.median(allv):.1f}%; "
              f"roots with share >1.10 above 50%: {sum(v > 0.5 for v in allv)}; "
              f"below 5%: {sum(v < 0.05 for v in allv)}")


if __name__ == "__main__":
    sys.exit(main())
