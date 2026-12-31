"""Controls of PLAN.md section 7, all through edgelib.evaluate().

  python controls.py single                 X1 and X2, full draws
  python controls.py convergence            20 series: do fewer draws change a verdict?
  python controls.py noise   A B            noise series, seeds A..B-1 (plan: 1000 to 1500), zero cost
  python controls.py planted A B            planted series, seeds A..B-1 (plan: 2000 to 2100), cost ES
  python controls.py summary                reads results/controls_*.csv
Batches start with 5,000 bootstrap draws and 250 placebo runs (--boot N --placebo N); a series near any limit is
run again with the plan's 20,000 and 1,000. Finished seeds are skipped, so a batch can be resumed.
"""
import argparse
import os
import sys
import time

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edgelib as el

OUT = os.path.join(el.E, "results")
P_SIGNAL, ADD = 0.20, 0.0030


@njit(cache=True)
def _redraw(n, src, mean_block, seed_u, seed_len):
    """Row numbers of a stationary bootstrap: with chance 1/mean_block a new random start, else the next row."""
    out = np.empty(n, np.int64)
    q = 0
    for i in range(n):
        if i == 0 or seed_len[i] < 1.0 / mean_block:
            q = int(seed_u[i] * src)
        else:
            q = q + 1 if q + 1 < src else 0
        out[i] = q
    return out


def source():
    r = el.etf_returns("etf_SPY", end=el.OPEN_END)["cc_x"].dropna()
    return r.to_numpy()


class Control:
    """Long 1.0x on the day after a signal. The signal of a day has chance 20% and is known at its close."""

    def __init__(self, name, rng_market, rng_signal, add, market="ES"):
        self.market, self.NEIGHBOURS, self.SECONDARY = market, {}, {}
        self.META = dict(id=name, name=name, type="A", family="X", D=("1994-01-01", "2009-12-31"), C=("2010-01-01", "2022-12-31"),
                         L=("2023-01-01", "2026-12-31"), Lstar_from="2023-01-01", block=10, nw_lag=10, regressors=["mkt"],
                         ceiling="PROVEN", needs=[], ppy=252, market=market)
        c = el.calendar().index
        self.dates = c[(c >= "1994-01-01") & (c <= "2026-12-31")]
        n, src = len(self.dates), source()
        self.x = src[_redraw(n, len(src), 10, rng_market.random(n), rng_market.random(n))].copy()
        self.signal = rng_signal.random(n) < P_SIGNAL
        self.pos = np.r_[False, self.signal[:-1]].astype(float)
        self.x += add * self.pos

    def run(self, P=None, end=None):
        n = len(self.dates) if end is None else int(self.dates.searchsorted(pd.Timestamp(end), side="right"))
        d, x, p = self.dates[:n], self.x[:n], self.pos[:n]
        cost = {}
        for s in (False, True):
            cost[s] = np.zeros(n) if self.market is None else (
                el.trade_cost(p, self.market, s) + el.index_carry(p, el.calendar_days(d), self.market, s))
        daily = el.make_daily(d, p * x, {"mkt": x}, {"mkt": p}, cost[False], cost[True])
        # a run of held days is one trade; entry at the close before its first day
        q = np.r_[0, p, self.signal[n - 1], 0]                                     # a buy at the last close counts too
        a, b = np.flatnonzero(np.diff(q) > 0), np.flatnonzero(np.diff(q) < 0)      # first held row, row after the last
        still = b > n - 1 + int(self.signal[n - 1] == 0)                           # open at the end of the data
        b = np.minimum(b, n)
        cs = np.r_[0, np.cumsum(p * x - cost[False])]
        close = pd.Timedelta(hours=16)
        px = np.cumprod(1 + x)
        out = pd.Series(d[b - 1] + close).where(~still)                            # NaT: marked, not closed
        tr = pd.DataFrame({"signal_time": d[a - 1] + close, "entry_time": d[a - 1] + close, "exit_time": out,
                           "direction": 1, "entry_px": px[a - 1], "exit_px": px[b - 1], "size": 1.0, "net": cs[b] - cs[a]})
        return el.Result(daily, tr)

    def placebo(self, rng, base):
        return el.placebo_shift(base, rng)


def X1():
    return Control("X1", np.random.default_rng(101), np.random.default_rng(102), ADD)


def X2():
    return Control("X2", np.random.default_rng(201), np.random.default_rng(202), 0.0)


def noise(seed):
    r = np.random.default_rng(seed)
    return Control(f"N{seed}", r, r, 0.0, market=None)


def planted(seed):
    r = np.random.default_rng(seed)
    return Control(f"P{seed}", r, r, ADD)


def near(e):
    """A sub-verdict could hang on the number of draws: close to one of the three p limits or the placebo limit."""
    p, q, s = e["raw_p"], e["p_lstar_raw"], e["placebo_share_below"]
    return 0.0005 <= p <= 0.003 or 0.035 <= p <= 0.065 or 0.035 <= q <= 0.065 or 0.90 <= s <= 0.99


def batch(kind, a, b, n_boot, n_placebo):
    """Few draws first; a series close to any limit is run again with the full draws of the plan."""
    path = os.path.join(OUT, f"controls_{kind}.csv")
    done = set(pd.read_csv(path)["id"]) if os.path.exists(path) else set()
    make, t0 = {"noise": noise, "planted": planted}[kind], time.time()
    for s in range(a, b):
        if f"{kind[0].upper()}{s}" in done:
            continue
        if time.time() - t0 > 500:
            print("time limit, call again to go on", flush=True)
            break
        c = make(s)
        e = el.evaluate(c, n_boot=n_boot, n_placebo=n_placebo, k=1, n_boot_info=200)
        if near(e) and (n_boot < el.N_BOOT or n_placebo < el.N_PLACEBO):
            e = el.evaluate(c, k=1, n_boot_info=200)
        row = el.to_row(e)
        pd.DataFrame([row]).to_csv(path, mode="a", header=not os.path.exists(path), index=False)
    print(kind, "rows", len(pd.read_csv(path)), f"{time.time() - t0:.0f}s")


def convergence(n_boot, n_placebo):
    """10 noise and 10 planted series: every gate and the label with few draws against the full draws."""
    rows = []
    for s, make in [(s, noise) for s in range(1000, 1010)] + [(s, planted) for s in range(2000, 2010)]:
        c = make(s)
        a = el.evaluate(c, n_boot=n_boot, n_placebo=n_placebo, n_boot_info=200)
        b = el.evaluate(c, n_boot_info=200)
        rows.append(dict(id=c.META["id"], label_few=a["label"], label_full=b["label"], same_gates=a["gates"] == b["gates"], near=near(a),
                         p_few=a["raw_p"], p_full=b["raw_p"], plstar_few=a["p_lstar_raw"], plstar_full=b["p_lstar_raw"],
                         placebo_few=a["placebo_share_below"], placebo_full=b["placebo_share_below"]))
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(OUT, "controls_convergence.csv"), index=False)
    print(d.round(4).to_string())


def summary():
    for kind in ("noise", "planted"):
        d = pd.read_csv(os.path.join(OUT, f"controls_{kind}.csv"))
        g = [c for c in d if c.startswith("gate_")]
        print(f"== {kind}: {len(d)} series, draws {sorted(set(zip(d.n_boot, d.n_placebo)))}")
        print("labels:", d.label.value_counts().to_dict())
        print(f"raw p < 0.05: {(d.raw_p < .05).mean():.3f}; Newey-West alone {(d.open_p_nw < .05).mean():.3f}, "
              f"bootstrap alone {(d.open_p_boot < .05).mean():.3f}; p < 0.00135: {(d.raw_p < el.P_OPEN).mean():.4f}; "
              f"L* p < 0.05: {(d.p_lstar_raw < .05).mean():.3f}")
        print("share passing each gate:", {c[5:]: round(float((d[c].astype(str) == 'True').mean()), 3) for c in g if d[c].notna().any()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what")
    ap.add_argument("range", nargs="*", type=int)
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--placebo", type=int, default=250)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.what == "single":
        rows = []
        for f in (X1, X2):
            t0, e = time.time(), None
            e = el.evaluate(f())
            rows.append(el.to_row(e))
            print(e["id"], e["label"], "raw p", e["raw_p"], "p L*", e["p_lstar_raw"], "failed", e["failed_gates"], f"{time.time() - t0:.1f}s")
            for q in ("open", "D", "C", "Lstar"):
                n = e["numbers"][q]
                print("  ", q, {k: (round(n[k], 5) if isinstance(n[k], float) else n[k]) for k in
                               ("trades", "net_per_trade_bp", "annual_return", "alpha_annual", "ir_alpha", "t", "p_nw", "p_boot")})
        pd.DataFrame(rows).to_csv(os.path.join(OUT, "controls_X.csv"), index=False)
    elif a.what in ("noise", "planted"):
        batch(a.what, *a.range, a.boot, a.placebo)
    elif a.what == "convergence":
        convergence(a.boot, a.placebo)
    elif a.what == "summary":
        summary()
