#!/usr/bin/env python3
"""exercise_pair.py: two synthetic 1h series that exercise what no other parity pair is sure to reach (DEV-92, DEV-93).

  exercise_pair.py [--pair btc|nq] --out FILE.csv.gz
btc: a driftless walk (60 steps per bar, on the tick) with a mild daily volatility cycle, so the calibration gate, which tests whether
the reach formula is calibrated, turns ON; three breaks of more than 4 h (HOLE, discarded probes) and 300 bars without volume.
Nothing in it was fitted to a result of the script: seed 1 is the first one tried.
nq: a futures week (Sunday 18:00 to Friday 17:00 New York, a daily break at 17:00, over a clock change) with missing hours at a
session start, at a week start, in the middle of a session and before a session end; then two stairs of swing highs (lows) 0.75
apart, each ended by one bar through all of them: many live levels on one side, and many decisions on one bar.
No market data. The bytes are pinned.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import io
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

SEED, N, STEPS, T0, TICK, P0, VOL = 1, 8400, 60, 1767571200000, 0.25, 20000.0, 6.0
HOLES, NO_VOLUME = ((3000, 3006), (4100, 4108), (5200, 5206)), (2500, 2800)
SHA256 = "ee14e15ef3d695fc4a655daa2b932b924cec4ac3e702386d0095b3d4d19079fc"


def text() -> bytes:
    r = np.random.default_rng(SEED)
    s = VOL * np.exp(0.15 * np.sin(np.arange(N) * 2 * np.pi / 24))
    x = P0 + np.cumsum((r.standard_normal((N, STEPS)) * s[:, None]).ravel())
    x = (np.round(x / TICK) * TICK).reshape(N, STEPS)
    o = np.r_[P0, x[:-1, -1]]
    h, lo, v = np.maximum(o, x.max(1)), np.minimum(o, x.min(1)), r.integers(200, 2000, N)
    v[slice(*NO_VOLUME)] = 0
    out = io.StringIO()
    out.write("time,open,high,low,close,volume\n")
    for i in range(N):
        if not any(a <= i < b for a, b in HOLES):
            out.write(f"{(T0 + 3600000 * i) // 1000},{o[i]:.2f},{h[i]:.2f},{lo[i]:.2f},{x[i, -1]:.2f},{v[i]}\n")
    return out.getvalue().encode()


NQ_SHA256 = "ade8ffeda06b81ae377746172aa03c8bd85b6a20bafac45b0f2048233c6472c7"
NQ_SESSIONS = 125
# (session, first missing hour, missing hours): 0 is 18:00. Session 0 is Sunday 2026-01-04; a multiple of 5 starts a week.
NQ_HOLES = ((41, 0, 6), (45, 0, 6), (52, 0, 2), (55, 0, 2), (58, 8, 6), (62, 17, 6), (70, 0, 23), (77, 0, 5))
STAIRS = ((1800, 1), (2330, -1))                          # (first bar, 1: highs that step down, -1: lows that step up)
STEPS_N, HALF, GAP = 38, 6, 0.75


def text_nq() -> bytes:
    r, ny = np.random.default_rng(SEED), ZoneInfo("America/New_York")
    bars = []
    for k in range(NQ_SESSIONS):
        d = dt.datetime(2026, 1, 4, 18, tzinfo=ny) + dt.timedelta(days=k // 5 * 7 + k % 5)
        for j in range(23):
            if not any(k == a and b <= j < b + c for a, b, c in NQ_HOLES):
                w = d.replace(tzinfo=None) + dt.timedelta(hours=j)                      # New York wall time
                bars.append((int(w.replace(tzinfo=ny).timestamp()), 6.0 if j < 15 else 9.0))
    rows, c = [], P0
    stair = {b0 + i: (i, sg) for b0, sg in STAIRS for i in range(2 * HALF * STEPS_N + 1)}
    for n, (t, vol) in enumerate(bars):
        o = c
        if n in stair:
            i, sg = stair[n]
            if i == 0:
                top = o
            if i == 2 * HALF * STEPS_N:
                p = np.array([top + sg * 40.0])                                          # one bar through every step
            else:
                q, m = divmod(i, 2 * HALF)
                p = np.array([top - sg * (GAP * q + 4.0 * (HALF - m if m <= HALF else m - HALF))])
            x = np.r_[p, p]
            h, lo = max(o, x.max()) + (0.0 if sg == 1 else 2.0), min(o, x.min()) - (2.0 if sg == 1 else 0.0)
        else:
            x = np.round((o + np.cumsum(r.standard_normal(STEPS) * vol)) / TICK) * TICK
            h, lo = max(o, x.max()), min(o, x.min())
        c = float(x[-1])
        rows.append(f"{t},{o:.2f},{h:.2f},{lo:.2f},{c:.2f},{r.integers(200, 2000)}")
    return ("time,open,high,low,close,volume\n" + "\n".join(rows) + "\n").encode()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--pair", choices=("btc", "nq"), default="btc")
    a = ap.parse_args()
    b, want = (text(), SHA256) if a.pair == "btc" else (text_nq(), NQ_SHA256)
    if hashlib.sha256(b).hexdigest() != want:
        print("exercise_pair: the series is not the pinned one (another numpy?)", hashlib.sha256(b).hexdigest(), file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g:
        g.write(b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
