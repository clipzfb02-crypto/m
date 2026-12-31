"""t03 NA-INTL, coder b. The rule of test 1 on six non-US indices, equal weight over the markets of the day."""
import numpy as np
import pandas as pd

from b_common import NOISE_NEIGHBOURS, Sessions, el, noise_area

META = el.meta("t03")
MARKETS = ("DAX", "CAC40", "FTSE100", "NIKKEI225", "HSI", "ASX200")
BASE = {"markets": MARKETS, "lookback": 14, "band": 1.0, "step": 30}
NEIGHBOURS = {**NOISE_NEIGHBOURS, **{f"only_{m}": {"markets": (m,)} for m in MARKETS}}
SECONDARY = {}


def run(P=None, end=None):
    q = {**BASE, **(P or {})}
    trades, tabs = [], []
    for m in q["markets"]:
        S = Sessions(m, end)
        t, d = noise_area(S, q["lookback"], q["band"], q["step"], True)
        del S
        t["market"], d["market"] = m, m
        d["cb"], d["cs"] = d["n"] * el.rt_cost(m), d["n"] * el.rt_cost(m, True)
        trades.append(t)
        tabs.append(d)
    d = pd.concat(tabs)
    g = d.groupby(level=0)
    count = g.size()
    mean = g[["gross", "x", "e", "cb", "cs"]].mean()
    daily = el.make_daily(mean.index, mean["gross"].to_numpy(), {"mkt": mean["x"].to_numpy()}, {"mkt": mean["e"].to_numpy()},
                          mean["cb"].to_numpy(), mean["cs"].to_numpy(), held=g["n"].sum().to_numpy() > 0,
                          suspect=g["suspect"].any().to_numpy(), markets=count.to_numpy())
    t = pd.concat(trades, ignore_index=True)
    t["size"] = 1.0 / count.reindex(t["entry_time"].dt.normalize()).to_numpy(float)
    t["net"] = t["net"] * t["size"]                 # part of the one equal-weight series
    t = t.sort_values(["entry_time", "market"], kind="stable", ignore_index=True)
    return el.Result(daily=daily, trades=t, extras={"by_market": d})
