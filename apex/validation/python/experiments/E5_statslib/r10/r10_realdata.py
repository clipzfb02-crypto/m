"""R10 red-team real-data re-checks of E5_statslib (pre-registered in E5_statslib.md, section R10.0).

- S2b : count S1 trades that span the roll bars found in the data (ES switches on 2025-05-22 00:00 UTC, not
        2025-06-08 22:00 as E5 assumed).
- S1b : random entries with ATR stop/target (side-dependent exit logic), corrected rolls.
- S1-power illustration: with random sides, timing bugs (fill at the signal bar's close or open) leave the mean
        gross at ~0, so S1 cannot detect them.
- S3b : distance-matched base rates (a) with the corrected ES roll, (b) also excluding thin back-month stretches
        and the ES flip-flop bar; E5's version recomputed alongside.
- deff: bootstrap deff vs Bartlett-HAC deff = LRV(y, lags 2H) / var(y).
- DSR : T15's numbers from an independent implementation (no apexstats).

Run:
    nice -n 10 <venv>/bin/python r10_realdata.py
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
E5 = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
sys.path.insert(0, E5)
import apexstats as ax  # noqa: E402
from smoke_real_data import ROLL_UTC, SEED, load_cme_1h  # noqa: E402

OUT = os.path.join(E5, "out")
# Contract-switch bars found in the data (R10.2): price jump >= 20x the median |open - prev close| AND a
# volume-regime change. NQ matches E5's list; ES's June switch is 3 weeks earlier.
ROLLS = {"NQ": ROLL_UTC,
         "ES": ["2025-05-22 00:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"]}
FLIP_BARS = {"ES": ["2025-09-03 04:00"], "NQ": []}  # a single front-month bar inside back-month data


def idx_of(d, stamps):
    out = []
    for s in stamps:
        m = np.flatnonzero(d.ts_utc.values == np.datetime64(pd.Timestamp(s)))
        if m.size != 1:
            raise RuntimeError(f"{s} not found exactly once")
        out.append(int(m[0]))
    return np.array(out, dtype=int)


def thin_mask(d, min_run=3, frac=0.10):
    """Bars on weekdays (UTC date) whose daily volume < frac x median weekday volume, in runs of >= min_run
    consecutive weekdays (single thin days are holidays and are kept)."""
    day = d.ts_utc.dt.floor("D")
    v = d.groupby(day).volume.sum()
    v = v[v.index.day_of_week < 5]
    thin = (v < frac * v.median()).values
    keep_days = set()
    i = 0
    while i < len(thin):
        if thin[i]:
            j = i
            while j + 1 < len(thin) and thin[j + 1]:
                j += 1
            if j - i + 1 >= min_run:
                keep_days.update(v.index[i:j + 1])
            i = j + 1
        else:
            i += 1
    m = day.isin(keep_days).values
    return m, sorted(str(x.date()) for x in keep_days)


def s3_table(h, lo, c, a14, n, rolls, extra_bad=None, B=1000):
    rows = []
    for H in [20, 60]:
        elig = np.ones(n, bool)
        for r in rolls:
            elig[max(0, r - H):r] = False
            elig[r:min(n, r + 42)] = False
        if extra_bad is not None:
            bad = np.flatnonzero(extra_bad)
            for b in bad:  # windows [t+1, t+H] touching a bad bar, the bad bar itself, ATR contamination after
                elig[max(0, b - H):min(n, b + 42)] = False
        for side in ["buy", "sell"]:
            t = ax.hit_rate_by_distance(h, lo, c, a14, H, [0.5, 1.0, 2.0, 3.0], side, eligible=elig, n_boot=B,
                                        block=2 * H, rng=SEED)
            up, dn = ax.forward_excursion(h, lo, c, H, a14)
            x = (up if side == "buy" else dn)
            msk = np.isfinite(x) & elig
            hac = []
            for dd in [0.5, 1.0, 2.0, 3.0]:
                y = (x[msk] >= dd).astype(float)
                var = y.var()
                hac.append(ax.newey_west_lrv(y, 2 * H, "bartlett") / var if var > 0 else np.nan)
            t["deff_hac"] = hac
            rows.append(t)
    return pd.concat(rows, ignore_index=True)


def dsr_independent():
    """Bailey & Lopez de Prado (2014) eqs. (1)-(2), written from the paper's formulas without apexstats."""
    g = 0.5772156649015329
    sr = 2.5 / math.sqrt(250)
    v = 0.5 / 250
    T = 1250

    def sr0(N):
        return math.sqrt(v) * ((1 - g) * stats.norm.ppf(1 - 1 / N) + g * stats.norm.ppf(1 - 1 / (N * math.e)))

    def dsr(N, sk, ku):
        z = (sr - sr0(N)) * math.sqrt(T - 1) / math.sqrt(1 - sk * sr + (ku - 1) / 4 * sr * sr)
        return stats.norm.cdf(z)

    return {"sr0_N100": sr0(100), "dsr_N100": dsr(100, -3, 10), "dsr_N46": dsr(46, -3, 10),
            "dsr_N88_normal": dsr(88, 0, 3)}


def main():
    res = {"dsr_independent": dsr_independent()}
    s3_all = []
    for sym in ["NQ", "ES"]:
        d, fname = load_cme_1h(sym)
        n = len(d)
        o, h, lo, c = (d[k].values.astype(float) for k in ["open", "high", "low", "close"])
        spec = ax.SPECS[sym]
        e5_rolls = idx_of(d, ROLL_UTC)
        rolls = idx_of(d, ROLLS[sym])
        flips = idx_of(d, FLIP_BARS[sym]) if FLIP_BARS[sym] else np.array([], int)
        thin, thin_days = thin_mask(d)
        rec = {"file": fname, "rolls_used": ROLLS[sym], "roll_idx": rolls.tolist(),
               "roll_gap_pts": [float(o[r] - c[r - 1]) for r in rolls],
               "roll_bar_volume": [int(d.volume.iloc[r]) for r in rolls],
               "thin_weekdays": thin_days, "thin_bars": int(thin.sum()), "flip_bars": FLIP_BARS[sym]}

        # ---- S1 exactly as E5 (E5 rolls), then S2b: spans against the data rolls
        rng = np.random.default_rng(SEED)
        sig = np.where(rng.random(n) < 0.10, np.where(rng.random(n) < 0.5, 1, -1), 0)
        fx_e5 = np.zeros(n, bool)
        fx_e5[e5_rolls - 1] = True
        bt = ax.backtest(o, h, lo, c, sig, spec, horizon=10, force_exit=fx_e5)
        tr = bt.trades
        spans = []
        for r in rolls:
            m = (tr.entry_bar.values < r) & (tr.exit_bar.values >= r)
            for _, t in tr[m].iterrows():
                spans.append({"roll_bar": str(d.ts_utc.iloc[r]), "entry": str(d.ts_utc.iloc[int(t.entry_bar)]),
                              "exit": str(d.ts_utc.iloc[int(t.exit_bar)]), "side": int(t.side),
                              "gross_pts": float(t.gross_pts), "roll_jump_pts": float(o[r] - c[r - 1])})
        rec["S1_reproduced_mean_gross"] = float(tr.gross_pts.mean())
        rec["S2b_trades_spanning_data_rolls"] = spans

        # ---- S1 with corrected rolls (same signals)
        fx = np.zeros(n, bool)
        fx[rolls - 1] = True
        btc = ax.backtest(o, h, lo, c, sig, spec, horizon=10, force_exit=fx)
        bc = ax.bootstrap_mean_ci(btc.trades.gross_pts.values, n_boot=2000, rng=SEED)
        rec["S1_corrected_rolls"] = {"n": int(len(btc.trades)), "mean_gross": float(btc.trades.gross_pts.mean()),
                                     "ci": [float(bc.ci_low), float(bc.ci_high)],
                                     "pass": bool(bc.ci_low <= 0 <= bc.ci_high)}

        # ---- S1b: random entries with ATR stop/target (pre-registered R10.0)
        a14 = ax.atr(h, lo, c, 14)
        sig_b = np.where(np.isfinite(a14), sig, 0)
        btb = ax.backtest(o, h, lo, c, sig_b, spec, horizon=10, stop_dist=1.0 * a14, target_dist=1.5 * a14,
                          force_exit=fx)
        tb = btb.trades
        bb = ax.bootstrap_mean_ci(tb.gross_pts.values, n_boot=2000, rng=SEED)
        rec["S1b"] = {"n": int(len(tb)), "exit_reasons": tb.exit_reason.value_counts().to_dict(),
                      "mean_gross": float(tb.gross_pts.mean()), "ci": [float(bb.ci_low), float(bb.ci_high)],
                      "block": float(bb.block), "mean_net": float(tb.net_pts.mean()),
                      "mean_gross_in_atr": float(np.mean(tb.gross_pts.values / a14[tb.signal_bar.values])),
                      "pass": bool(bb.ci_low <= 0 <= bb.ci_high)}

        # ---- S1-power illustration: timing bugs with random sides (NOT a test; arithmetic illustration)
        t_sig = np.flatnonzero(sig != 0)
        t_sig = t_sig[t_sig + 11 < n]
        side = np.where(sig[t_sig] > 0, 1.0, -1.0)
        ill = {}
        for name, ent in [("correct_open_t+1", o[t_sig + 1]), ("bug_close_t", c[t_sig]), ("bug_open_t", o[t_sig])]:
            g = side * (o[t_sig + 11] - ent)
            r = ax.bootstrap_mean_ci(g, n_boot=1000, rng=SEED)
            ill[name] = {"n": int(g.size), "mean": float(g.mean()), "ci": [float(r.ci_low), float(r.ci_high)]}
        # a bug that DOES leak (side chosen from the future) is caught at once
        side_leak = np.sign(o[t_sig + 11] - o[t_sig + 1])
        g = side_leak * (o[t_sig + 11] - o[t_sig + 1])
        r = ax.bootstrap_mean_ci(g, n_boot=1000, rng=SEED)
        ill["leak_side_from_future"] = {"n": int(g.size), "mean": float(g.mean()), "ci": [float(r.ci_low), float(r.ci_high)]}
        rec["S1_power_illustration"] = ill

        # ---- S3: E5 version, (a) corrected rolls, (b) corrected + thin stretches + flip bars
        bad = thin.copy()
        if flips.size:
            bad[flips] = True
        for ver, rl, eb in [("E5", e5_rolls, None), ("a_data_rolls", rolls, None), ("b_data_rolls_no_thin", rolls, bad)]:
            t = s3_table(h, lo, c, a14, n, rl, eb)
            t.insert(0, "version", ver)
            t.insert(0, "sym", sym)
            s3_all.append(t)
        res[sym] = rec
        print("==", sym, json.dumps({k: v for k, v in rec.items() if k != "thin_weekdays"}, default=str)[:3000])
    s3 = pd.concat(s3_all, ignore_index=True)
    res["S3"] = s3.round(5).to_dict(orient="records")
    wide = s3.pivot_table(index=["sym", "side", "H", "d"], columns="version", values=["n", "p0", "deff", "deff_hac"])
    print(wide.round(4).to_string())
    with open(os.path.join(OUT, "r10_realdata.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    wide.round(5).to_csv(os.path.join(OUT, "r10_s3_compare.csv"))


if __name__ == "__main__":
    main()
