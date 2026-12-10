"""K8 T3: continuous-contract adjustment invariants (PREREG.md section T3; spec 27 "contract adjustments").

Series built from the vendor 1h files of ES and NQ (2025-03-21 .. 2026-04-15) and their confirmed roll tables:
  RAW          unadjusted vendor series
  PANAMA       apexdata adjust='panama' (each confirmed size added to all earlier bars)
  PANAMA_TICK  the same with every size rounded to the nearest tick
  RATIO        every earlier bar multiplied by f = (C_prev + size) / C_prev at each switch (cumulative)
Identities I1..I6 are checked on non-switch bars. Outcome-free.

Run:  nice -n 10 $APEXVENV/bin/python -I t3_rolls.py
Writes out/t3_rolls.json and prints a summary.
"""
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import k8lib as K  # noqa: E402
import apexdata as ad  # noqa: E402

OUT = os.path.join(HERE, "out")
START, END = "2025-03-21", "2026-04-15 23:59"


def on_grid(x, tick):
    q = x / tick
    return np.abs(q - np.round(q)) < 1e-6


def build(sym):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        raw = ad.load(sym, "1h", start=START, end=END)
        pan = ad.load(sym, "1h", start=START, end=END, adjust="panama")
    m = ad.meta(sym)
    tick = m["tick"]
    rolls = [r for r in m["rolls"] if r.get("status") == "confirmed"]
    t = raw.time.to_numpy()
    sw = []   # (index of switch bar, size)
    for r in rolls:
        rt = pd.Timestamp(r["time"]).value // 10**6
        i = int(np.searchsorted(t, rt))
        if i < len(t) and i > 0:
            sw.append((i, float(r["size_points"]), r["time"]))
    sw.sort()
    O = {c: raw[c].to_numpy(float) for c in ("open", "high", "low", "close")}
    # PANAMA_TICK
    adj_t = np.zeros(len(t))
    for i, s, _ in sw:
        adj_t[:i] += round(s / tick) * tick
    pant = {c: O[c] + adj_t for c in O}
    # RATIO: cumulative factor of all LATER switches; each factor is scale-free, so it uses the raw previous close
    fac = np.ones(len(t))
    for i, s, _ in sw:
        f = (O["close"][i - 1] + s) / O["close"][i - 1]
        fac[:i] *= f
    rat = {c: O[c] * fac for c in O}
    P = {c: pan[c].to_numpy(float) for c in O}
    return dict(sym=sym, tick=tick, t=t, ts=raw.ts, raw=O, pan=P, pant=pant, rat=rat, sw=sw, fac=fac,
                vol=raw.volume.to_numpy(float))


def checks(d):
    sym, tick, sw = d["sym"], d["tick"], d["sw"]
    n = len(d["t"])
    swi = np.array([i for i, _, _ in sw])
    non_sw = np.ones(n, bool); non_sw[0] = False; non_sw[swi] = False
    R, P, PT, Q = d["raw"], d["pan"], d["pant"], d["rat"]
    res = dict(sym=sym, n=n, switches=[dict(i=int(i), size=s, time=tm) for i, s, tm in sw])
    # I1 PANAMA delta-close identity; ATR difference after switches
    dR = np.diff(R["close"]); dP = np.diff(P["close"])
    res["I1_max_abs_dclose_diff_nonswitch"] = float(np.max(np.abs(dR - dP)[non_sw[1:]]))
    res["I1_pass_dclose"] = bool(res["I1_max_abs_dclose_diff_nonswitch"] <= 1e-9)
    aR = K.atr_wilder(R["high"], R["low"], R["close"]); aP = K.atr_wilder(P["high"], P["low"], P["close"])
    mask14 = np.zeros(n, bool)
    for i in swi:
        mask14[i:i + 14] = True
    diff = np.abs(aR - aP)
    ok = np.isfinite(diff)
    res["I1_atr_max_abs_diff_outside14"] = float(np.max(diff[ok & ~mask14]))
    res["I1_atr_max_rel_diff_outside14"] = float(np.max((diff / aP)[ok & ~mask14]))
    res["I1_pass_atr_identical_outside14"] = bool(res["I1_atr_max_abs_diff_outside14"] <= 1e-9)
    # decay profile after each switch (bars after switch at which the relative ATR difference falls below 1%)
    prof = []
    for i in swi:
        rel = (diff / aP)[i:i + 200]
        k1 = int(np.argmax(rel < 0.01)) if np.any(rel < 0.01) else None
        prof.append(dict(i=int(i), rel_at_switch=float(rel[0]), rel_at_14=float(rel[14]) if len(rel) > 14 else None,
                         bars_to_lt_1pct=k1, theory_bars=int(math.ceil(math.log(0.01 / rel[0]) / math.log(13 / 14)))
                         if rel[0] > 0.01 else 0))
    res["I1_atr_decay"] = prof
    # I2 RATIO delta-log-close identity
    lR = np.diff(np.log(R["close"])); lQ = np.diff(np.log(Q["close"]))
    res["I2_max_abs_dlog_diff_nonswitch"] = float(np.max(np.abs(lR - lQ)[non_sw[1:]]))
    res["I2_pass"] = bool(res["I2_max_abs_dlog_diff_nonswitch"] <= 1e-12)
    # I3 PANAMA simple-return distortion on old bars
    rR = dR / R["close"][:-1]; rP = dP / P["close"][:-1]
    okr = non_sw[1:] & (np.abs(rR) > 0)
    rel = np.abs(rP[okr] / rR[okr] - 1)
    res["I3_max_rel_err_simple_return"] = float(rel.max())
    res["I3_median_rel_err_first_quarter"] = float(np.median(rel[: max(1, int(0.2 * len(rel)))]))
    res["I3_prediction_sum_sizes_over_price"] = float(sum(s for _, s, _ in sw) / P["close"][0])
    # I4 RATIO: ranges scaled; tick-grid share of old bars
    last = int(swi.max())
    old = np.arange(n) < last
    rng_ratio = ((Q["high"] - Q["low"]) / np.where(R["high"] - R["low"] > 0, R["high"] - R["low"], np.nan))
    res["I4_range_scale_min_max_old"] = [float(np.nanmin(rng_ratio[old])), float(np.nanmax(rng_ratio[old]))]
    res["I4_cum_factor_first_bar"] = float(d["fac"][0])
    grid_Q = np.all([on_grid(Q[c], tick) for c in Q], axis=0)
    res["I4_tick_share_ratio_old"] = float(grid_Q[old].mean())
    res["I4_pass"] = bool(res["I4_tick_share_ratio_old"] < 0.10)
    # I5 PANAMA non-tick sizes; PANAMA_TICK restores the grid
    nontick = [i for i, s, _ in sw if abs(s / tick - round(s / tick)) > 1e-9]
    res["I5_nontick_switches"] = [dict(i=int(i), size=s) for i, s, _ in sw if i in nontick]
    if nontick:
        lastnt = max(nontick)
        oldnt = np.arange(n) < lastnt
        grid_P = np.all([on_grid(P[c], tick) for c in P], axis=0)
        grid_PT = np.all([on_grid(PT[c], tick) for c in PT], axis=0)
        grid_R = np.all([on_grid(R[c], tick) for c in R], axis=0)
        res["I5_tick_share_panama_old"] = float(grid_P[oldnt].mean())
        res["I5_tick_share_panama_tick_old"] = float(grid_PT[oldnt].mean())
        res["I5_tick_share_raw_old"] = float(grid_R[oldnt].mean())
        res["I5_pass"] = bool(res["I5_tick_share_panama_old"] < 0.10 and res["I5_tick_share_panama_tick_old"] == 1.0)
    # I6 RAW: gap at switch, spurious level crossings
    aRw = aR
    sh, sl = K.pivots(R["high"], R["low"], 3)
    out6 = []
    for i, s, tm in sw:
        cprev = R["close"][i - 1]; o = R["open"][i]
        lo, hi = min(cprev, o), max(cprev, o)
        cnt_h = cnt_l = 0; lv = []
        for j in range(max(3, i - 100), i - 3):       # pivot j confirmed at j+3 <= i-1
            if sh[j]:
                lvl = R["high"][j]
                if not np.any(R["high"][j + 1:i] > lvl) and lo < lvl < hi:
                    cnt_h += 1; lv.append(("H", float(lvl)))
            if sl[j]:
                lvl = R["low"][j]
                if not np.any(R["low"][j + 1:i] < lvl) and lo < lvl < hi:
                    cnt_l += 1; lv.append(("L", float(lvl)))
        out6.append(dict(time=tm, size=s, prev_close=float(cprev), open=float(o), gap=float(o - cprev),
                         gap_atr=float((o - cprev) / aRw[i - 1]), size_atr=float(s / aRw[i - 1]),
                         spurious_highs=cnt_h, spurious_lows=cnt_l, levels=lv,
                         vol_ratio_after_before=float(np.median(d["vol"][i:i + 46]) / np.median(d["vol"][max(0, i - 46):i]))))
    res["I6"] = out6
    res["I6_pass_NQ"] = bool(all(x["spurious_highs"] + x["spurious_lows"] >= 1 for x in out6)) if sym == "NQ" else None
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    allr = {}
    for sym in ("NQ", "ES"):
        d = build(sym)
        r = checks(d)
        allr[sym] = r
        print(json.dumps({k: v for k, v in r.items() if k not in ("I6",)}, indent=1, default=float))
        for x in r["I6"]:
            print(sym, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items() if k != "levels"})
    with open(os.path.join(OUT, "t3_rolls.json"), "w") as f:
        json.dump(allr, f, indent=1, default=float)


if __name__ == "__main__":
    main()
