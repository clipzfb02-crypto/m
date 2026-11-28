"""E16 checks (outcome-free): (1) prefix / no-lookahead test of every detector; (2) simulator unit tests."""
import sys

import numpy as np
import pandas as pd

import e16data
import e16feat
import e16setups
import e16sim


def events_for(df, meta):
    F = e16feat.compute(df, meta)
    raw = e16setups.detect(F, meta)
    ev, _ = e16setups.finalize(raw, F, meta)
    return ev


def prefix_test(name, cuts, limit=None):
    df, meta = e16data.load(name)
    if limit:
        df = df.iloc[:limit].reset_index(drop=True)
    full = events_for(df, meta)
    bad = 0
    for m in cuts:
        sub = df.iloc[:m].reset_index(drop=True).copy()
        sub.loc[sub.index[-1], "flat_before"] = True
        pe = events_for(sub, meta)
        a = full[full.t < m - 1][["setup", "t", "dir", "I", "T", "fb"]].round(9).reset_index(drop=True)
        b = pe[pe.t < m - 1][["setup", "t", "dir", "I", "T", "fb"]].round(9).reset_index(drop=True)
        a = a.sort_values(["setup", "t", "dir"]).reset_index(drop=True)
        b = b.sort_values(["setup", "t", "dir"]).reset_index(drop=True)
        same = a.equals(b)
        if not same:
            bad += 1
            mg = a.merge(b, how="outer", indicator=True)
            print(name, m, "MISMATCH", mg[mg._merge != "both"].head(10).to_string())
        print(f"{name} cut={m}: events<cut full={len(a)} prefix={len(b)} identical={same}")
    return bad


def sim_tests():
    # long trade: entry at open[t+1]=100, stop 99, target 102 (tick 0.25)
    o = np.array([100, 100, 100.5, 101.0, 101.5, 101.0])
    h = np.array([100, 100.6, 101.2, 101.8, 102.3, 101.2])
    l = np.array([100, 99.8, 100.2, 100.8, 101.2, 100.5])
    c = np.array([100, 100.5, 101.0, 101.5, 102.0, 100.8])
    fl = np.zeros(6, np.bool_); orb = np.zeros(6, np.bool_)
    r = e16sim.sim_one(o, h, l, c, fl, orb, False, 0, 1, 99.0, 102.0, 0, 24, 0.25)
    assert r[0] == 0 and r[1] == 1 and r[5] == 1 and r[4] == 102.0 and r[2] == 4, r
    # target needs a trade-through by one tick: high 102.2 < 102.25 -> not filled at bar 4 if T=102.0? (102.3 >= 102.25: filled)
    h2 = h.copy(); h2[4] = 102.2
    r = e16sim.sim_one(o, h2, l, c, fl, orb, False, 0, 1, 99.0, 102.0, 0, 24, 0.25)
    assert r[5] == 0 and r[2] == 5, r   # no target fill, time exit at last bar (end of data)
    # stop and target on the same bar -> stop (tie)
    h3 = h.copy(); l3 = l.copy(); h3[2] = 102.5; l3[2] = 98.9
    r = e16sim.sim_one(o, h3, l3, c, fl, orb, False, 0, 1, 99.0, 102.0, 0, 24, 0.25)
    assert r[5] == -1 and r[6] == 1 and r[4] == 99.0, r
    # gap through the stop at a later open -> exit at the open
    o4 = o.copy(); o4[3] = 98.0; l4 = l.copy(); l4[3] = 97.5
    r = e16sim.sim_one(o4, h, l4, c, fl, orb, False, 0, 1, 99.0, 102.0, 0, 24, 0.25)
    assert r[5] == -1 and r[4] == 98.0, r
    # flatten flag on bar 2 -> time exit at close[2]
    fl5 = fl.copy(); fl5[2] = True
    r = e16sim.sim_one(o, h, l, c, fl5, orb, False, 0, 1, 99.0, 102.0, 0, 24, 0.25)
    assert r[5] == 0 and r[2] == 2 and r[4] == 101.0, r
    # BALANCED: bar 1 closes above c[0] and stays inside -> entry at open[2]
    r = e16sim.sim_one(o, h, l, c, fl, orb, False, 0, 1, 99.0, 102.0, 1, 24, 0.25)
    assert r[0] == 0 and r[1] == 2 and r[3] == 100.5, r
    # BALANCED fails if the confirmation bar does not close beyond c[t]
    c6 = c.copy(); c6[1] = 99.9
    r = e16sim.sim_one(o, h, l, c6, fl, orb, False, 0, 1, 99.0, 102.0, 1, 24, 0.25)
    assert r[0] == 1, r
    # invalid fill: next open already beyond the target
    o7 = o.copy(); o7[1] = 102.5
    r = e16sim.sim_one(o7, h, l, c, fl, orb, False, 0, 1, 99.0, 102.0, 0, 24, 0.25)
    assert r[0] == 2, r
    # short mirror
    r = e16sim.sim_one(-o, -l, -h, -c, fl, orb, False, 0, -1, -99.0, -102.0, 0, 24, 0.25)
    assert r[0] == 0 and r[5] == 1 and r[4] == -102.0, r
    # horizon: H=2 -> time exit at close of bar e+1
    r = e16sim.sim_one(o, h, l, c, fl, orb, False, 0, 1, 99.0, 102.0, 0, 2, 0.25)
    assert r[5] == 0 and r[2] == 2 and r[4] == 101.0, r
    print("simulator unit tests: OK")


if __name__ == "__main__":
    sim_tests()
    bad = 0
    bad += prefix_test("NQL_1h", [3000, 9000, 15000])
    bad += prefix_test("ES_5m", [4000, 9000, 15000])
    bad += prefix_test("YM_1h", [2500, 5000])
    bad += prefix_test("BTC_1h", [6000, 15000], limit=20000)
    print("PREFIX MISMATCHES:", bad)
    sys.exit(1 if bad else 0)
