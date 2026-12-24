#!/usr/bin/env python3
"""Synthetic 5m OHLCV on CME hours (Sun-Fri 17:00-16:00 Chicago winter time = 23:00-22:00 UTC), fixed seed.
A walk with persistent log-volatility and a weak pull to 21,000 (a ranging market, so prices are revisited), 0.25 tick. Usage: gen_data.py OUT.csv [bars] [seed]"""
import csv
import datetime as dt
import math
import random
import sys

out, n, seed = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3000, int(sys.argv[3]) if len(sys.argv) > 3 else 66
rng = random.Random(seed)
t, end = dt.datetime(2026, 1, 25, 23, 0), dt.datetime(2026, 3, 31)
stamps = []
while t < end and len(stamps) < n:
    wd, h = t.weekday(), t.hour                      # Mon = 0; closed 22:00-23:00 UTC and Fri 22:00 to Sun 23:00
    if h != 22 and wd != 5 and not (wd == 4 and h >= 22) and not (wd == 6 and h < 23):
        stamps.append(t)
    t += dt.timedelta(minutes=5)
tick, px, lv = 0.25, 21000.0, 0.0
q = lambda x: round(x / tick) * tick
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["time", "open", "high", "low", "close", "volume"])
    for s in stamps:
        lv = 0.995 * lv + 0.05 * rng.gauss(0, 1)     # stationary sd 0.5
        sd = 12.0 * math.exp(lv) / math.sqrt(12)
        o = p = q(px)
        hi = lo = p
        for _ in range(12):
            p += sd * rng.gauss(0, 1) - 0.004 / 12 * (p - 21000.0)
            hi, lo = max(hi, p), min(lo, p)
        c = q(p)
        w.writerow([s.strftime("%Y-%m-%dT%H:%M:%SZ"), o, max(q(hi), o, c), min(q(lo), o, c), c, int(1000 * math.exp(lv + 0.3 * rng.gauss(0, 1))) + 1])
        px = c
