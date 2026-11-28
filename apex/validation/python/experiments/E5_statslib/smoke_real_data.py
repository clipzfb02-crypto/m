"""E5_statslib real-data smoke test (pre-registered S1-S3 in apex/research/experiments/E5_statslib.md).

S1  Null engine check: random entries on NQ and ES 1h with H = 10. The 95% stationary-bootstrap CI of the
    mean gross points per trade must contain 0.
S2  Accounting invariants on real data:
    - entry = open[signal + 1];
    - all-market cost = BASE round trip;
    - sum of net = final equity;
    - no trade spans a roll.
S3  Descriptive distance-matched base rates p0(d) for buy/sell-side levels at d * ATR14, with H in {20, 60}.

Data: amt_data/cme NQ/ES 1h. The files are UTC and bar-open labelled; the contract is unadjusted.
The loader follows E10's conventions, because apexdata.py was not present.
Roll bars (UTC) are from E2/E10 pre-registration A6.
Run:
    nice -n 10 <venv>/bin/python smoke_real_data.py
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import apexstats as ax  # noqa: E402

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
CME = SP + "/brief/study/amt_data/cme/"
OUT = os.path.join(HERE, "out")
ROLL_UTC = ["2025-06-08 22:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"]
SEED = 20261128


def load_cme_1h(sym):
    f = glob.glob(CME + f"{sym}/{sym}_1h_*.csv")[0]
    d = pd.read_csv(f)
    d["ts_utc"] = pd.to_datetime(d.datetime)
    d = d[["ts_utc", "open", "high", "low", "close", "volume"]].sort_values("ts_utc").drop_duplicates("ts_utc")
    return d.reset_index(drop=True), os.path.basename(f)


def roll_index(d):
    idx = []
    for r in ROLL_UTC:
        m = np.flatnonzero(d.ts_utc.values == np.datetime64(pd.Timestamp(r)))
        if m.size != 1:
            raise RuntimeError(f"roll bar {r} not found exactly once")
        idx.append(int(m[0]))
    return np.array(idx)


def main():
    os.makedirs(OUT, exist_ok=True)
    results = {"seed": SEED, "roll_utc": ROLL_UTC}
    for sym in ["NQ", "ES"]:
        d, fname = load_cme_1h(sym)
        n = len(d)
        rolls = roll_index(d)
        o, h, lo, c = (d[k].values.astype(float) for k in ["open", "high", "low", "close"])
        spec = ax.SPECS[sym]
        # roll handling: force-exit at the close of the bar before each roll bar
        fx = np.zeros(n, bool)
        fx[rolls - 1] = True
        rec = {"file": fname, "n_bars": n, "first": str(d.ts_utc.iloc[0]), "last": str(d.ts_utc.iloc[-1]),
               "roll_bars": rolls.tolist(),
               "roll_gap_pts": [float(o[r] - c[r - 1]) for r in rolls]}

        # ---------------- S1: random-entry null
        rng = np.random.default_rng(SEED)
        sig = np.where(rng.random(n) < 0.10, np.where(rng.random(n) < 0.5, 1, -1), 0)
        bt = ax.backtest(o, h, lo, c, sig, spec, horizon=10, force_exit=fx, index=d.ts_utc.values)
        tr = bt.trades
        boot = ax.bootstrap_mean_ci(tr.gross_pts.values, n_boot=2000, method="stationary", rng=SEED)
        boot_net = ax.bootstrap_mean_ci(tr.net_pts.values, n_boot=2000, method="stationary", rng=SEED + 1)
        summ = bt.summary()
        rec["S1"] = {
            "n_trades": int(len(tr)), "skipped": bt.skipped, "exit_reasons": summ["exit_reasons"],
            "mean_gross_pts": float(tr.gross_pts.mean()), "gross_ci": [float(boot.ci_low), float(boot.ci_high)],
            "gross_block": boot.block,
            "mean_net_pts": float(tr.net_pts.mean()), "net_ci": [float(boot_net.ci_low), float(boot_net.ci_high)],
            "rt_cost_pts": spec.round_trip_cost(), "win_rate": summ["win_rate"], "win_ci": summ["win_ci"],
            "total_net_usd": summ["total_net_ccy"], "max_dd_usd": summ["max_drawdown_ccy"],
            "pass": bool(boot.ci_low <= 0.0 <= boot.ci_high),
        }

        # ---------------- S2: accounting invariants
        entry_ok = bool(np.all(tr.entry_price.values == o[tr.signal_bar.values + 1]))
        cost_ok = bool(np.allclose(tr.cost_pts.values, spec.round_trip_cost(), atol=1e-12, rtol=0))
        eq_ok = bool(abs(bt.equity[-1] - tr.net_ccy.sum()) <= 1e-6)
        span = 0
        for r in rolls:
            span += int(np.sum((tr.entry_bar.values < r) & (tr.exit_bar.values >= r)))
        rec["S2"] = {"entry_eq_next_open": entry_ok, "cost_eq_base_rt": cost_ok, "equity_eq_sum_net": eq_ok,
                     "trades_spanning_roll": span,
                     "rt_cost_ticks": spec.round_trip_cost() / spec.tick_size,
                     "rt_cost_usd": spec.round_trip_cost() * spec.point_value,
                     "pass": entry_ok and cost_ok and eq_ok and span == 0}

        # ---------------- S3: descriptive distance-matched base rates
        a14 = ax.atr(h, lo, c, 14)
        tabs = []
        for H in [20, 60]:
            elig = np.ones(n, bool)
            for r in rolls:
                elig[max(0, r - H):r] = False      # the window [t+1, t+H] contains the roll bar
                elig[r:min(n, r + 42)] = False     # ATR contaminated by the roll gap (3 x 14 bars)
            for side in ["buy", "sell"]:
                t = ax.hit_rate_by_distance(h, lo, c, a14, H, [0.5, 1.0, 2.0, 3.0], side, eligible=elig,
                                            n_boot=1000, block=2 * H, rng=SEED)
                t.insert(0, "sym", sym)
                tabs.append(t)
        s3 = pd.concat(tabs, ignore_index=True)
        rec["S3"] = s3.round(4).to_dict(orient="records")
        results[sym] = rec
        print(f"== {sym} ({fname}, n={n})")
        print(" S1", json.dumps(rec["S1"], default=str))
        print(" S2", json.dumps(rec["S2"]))
        print(s3.round(4).to_string(index=False))
    with open(os.path.join(OUT, "smoke_results.json"), "w") as f:
        json.dump(results, f, indent=1, default=str)


if __name__ == "__main__":
    main()
