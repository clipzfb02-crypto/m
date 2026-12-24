"""E17 verification: (1) truncation test (features on data[:N0] == full-data features for every bar < N0),
(2) Kalman filtered states are causal, (3) trade-simulator unit cases, (4) touch-time unit case,
(5) analytic two-barrier race vs Monte Carlo, (6) landmark event counts are causal (window (t, t+j])."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e17core as K  # noqa: E402
import e17data  # noqa: E402
import e17feat  # noqa: E402
from e17run import brownian_race  # noqa: E402

KEYS = ["atr14", "atr100", "lvr", "pct", "regime", "terc", "e20", "e50", "bias", "tgt_up", "tgt_dn", "sw_up",
        "sw_dn", "swept_hi", "swept_lo", "bear_disp", "bull_disp", "m5", "m20", "m60", "zema", "vshock", "I2_bull",
        "I2_bear", "I5_bull", "I5_bear", "reg_run"]


def same(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def trunc_test(name, cuts):
    df, meta = e17data.load(name)
    full = e17feat.compute(df)
    bfull = K.rolling_slope(df.close.values, 100)
    A = full["atr14"].copy()
    A[~np.isfinite(A)] = A[np.isfinite(A)][0]
    _, muf, bef = K.kalman_llt(df.close.values, A, df.bad.values.astype(bool), 0.25, 0.6, 1e-4, len(df) - 1, 600)
    bad = []
    for N0 in cuts:
        part = e17feat.compute(df.iloc[:N0].reset_index(drop=True))
        for k in KEYS:
            if not same(part[k], full[k][:N0]):
                bad.append((N0, k))
        if not same(K.rolling_slope(df.close.values[:N0], 100), bfull[:N0]):
            bad.append((N0, "beta100"))
        A0 = part["atr14"].copy()
        A0[~np.isfinite(A0)] = A0[np.isfinite(A0)][0]
        _, mup, bep = K.kalman_llt(df.close.values[:N0], A0, df.bad.values[:N0].astype(bool), 0.25, 0.6, 1e-4,
                                   N0 - 1, 600)
        if not (np.allclose(mup, muf[:N0], equal_nan=True) and np.allclose(bep, bef[:N0], equal_nan=True)):
            bad.append((N0, "kalman"))
    return bad


def trade_cases():
    # long scenario: entry at open of bar 1 = 100, stop 98, target 104, tick 0.25
    o = np.array([100, 100, 101, 103, 104.5, 104])
    h = np.array([100.5, 101, 102, 104.1, 105, 104])
    l = np.array([99.5, 99.5, 100.5, 102, 104, 103])
    c = np.array([100, 100.5, 101.5, 104, 104.5, 103.5])
    orig = np.array([0])
    res = {}
    st, ent, kev, pev, tie = K.trade(o, h, l, c, orig, np.array([1]), np.array([104.0]), np.array([98.0]), 0.25,
                                     np.array([5]))
    res["target_needs_tradethrough"] = (st[0], ent[0], kev[0], pev[0])  # bar 3 high 104.1 < 104.25 -> bar 4 gap
    st, ent, kev, pev, tie = K.trade(o, h, l, c, orig, np.array([1]), np.array([104.0]), np.array([99.6]), 0.25,
                                     np.array([5]))
    res["stop_on_entry_bar"] = (st[0], kev[0], pev[0])  # bar 1 low 99.5 <= 99.6
    st, ent, kev, pev, tie = K.trade(o, h, l, c, orig, np.array([1]), np.array([104.0]), np.array([100.0]), 0.25,
                                     np.array([5]))
    res["invalid_fill"] = int(st[0])  # entry 100 at stop 100
    return res


def touch_case():
    h = np.array([10, 10.5, 11, 12, 11, 10], float)
    l = np.array([9, 9.5, 10, 11, 9, 8], float)
    c = np.array([10, 10, 10.8, 11.5, 9.5, 8.5], float)
    atr = np.ones(6)
    Z, tT, tI, XU, XD = K.forward(h, l, c, atr, np.array([0]), np.array([1]), np.array([12.0]), np.array([8.5]),
                                  np.array([5]))
    return int(tT[0]), int(tI[0]), Z[0, :6].tolist()


def race_mc(a, b, H, sig=1.0, nsim=40000, sub=20, seed=1):
    rng = np.random.default_rng(seed)
    x = np.zeros(nsim)
    hit = np.zeros(nsim, bool)
    done = np.zeros(nsim, bool)
    dt = 1.0 / sub
    for _ in range(int(H * sub)):
        x = x + rng.standard_normal(nsim) * sig * np.sqrt(dt)
        up = (~done) & (x >= a)
        dn = (~done) & (x <= -b)
        hit |= up
        done |= up | dn
    return hit.mean()


if __name__ == "__main__":
    out = {}
    out["trunc_NQL_1h"] = trunc_test("NQL_1h", [3001, 9999])
    out["trunc_ES_1h"] = trunc_test("ES_1h", [2500, 4999])
    out["trunc_NQ_5m"] = trunc_test("NQ_5m", [7777])
    out["trade_cases"] = trade_cases()
    out["touch_case"] = touch_case()
    rc = []
    for a, b, H in [(1, 1, 5), (2, 1, 20), (1, 3, 60), (4, 4, 10)]:
        rc.append((a, b, H, float(brownian_race(np.array([a], float), np.array([b], float), 1.0, H)[0]),
                   float(race_mc(a, b, H))))
    out["race_analytic_vs_mc"] = rc
    for k, v in out.items():
        print(k, v)
    with open(os.path.join(HERE, "out", "verify.txt"), "w") as fh:
        for k, v in out.items():
            fh.write(f"{k}: {v}\n")
