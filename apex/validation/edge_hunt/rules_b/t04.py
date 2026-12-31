"""t04 LETF-NQ, coder b. Follow a 2% day from 14:45 to the 15:59 close (secondary: S&P 500)."""
import numpy as np
import pandas as pd

from b_common import DAY, Sessions, el, hm, trades_frame

META = el.meta("t04")
BASE = {"key": "NAS100", "threshold": 0.02, "entry": "14:45"}
NEIGHBOURS = {**{f"thr{100 * x:g}": {"threshold": x} for x in (0.015, 0.025, 0.030)},
              **{f"entry{t.replace(':', '')}": {"entry": t} for t in ("14:30", "15:00", "15:30")}}
SECONDARY = {"SPX500": {"key": "SPX500"}}


def run(P=None, end=None):
    q = {**BASE, **(P or {})}
    S, T, key = Sessions(q["key"], end), hm(q["entry"]), q["key"]
    p, (px, minute) = S.price(T), S.fill(T)
    before = np.r_[np.nan, S.last_close[:-1]]                       # 15:59 close of the previous valid session
    R = p / before - 1
    side = np.where(R >= q["threshold"], 1, np.where(R <= -q["threshold"], -1, 0))
    window = S.last_close / px - 1                                  # long return, entry open to 15:59 close
    k = np.flatnonzero(side)
    base, stress = el.rt_cost(key), el.rt_cost(key, True)
    trades = trades_frame([(S.day[i] * DAY + T, minute[i], S.day[i] * DAY + S.close_min[i], side[i], px[i], S.last_close[i])
                           for i in k], key)
    events = pd.DataFrame({"date": S.dates[k], "direction": side[k], "gross": side[k] * window[k],
                           "cost_base": base, "cost_stress": stress})
    c = np.flatnonzero((side == 0) & np.isfinite(window))
    controls = pd.DataFrame({"date": S.dates[c], "ret": window[c]})
    r = slice(1, None)                                              # the first session has no previous close
    on = side != 0
    daily = el.make_daily(S.dates[r], np.where(on, side * window, 0.0)[r], {}, {}, (on * base)[r], (on * stress)[r],
                          held=on[r], suspect=S.has_suspect[r])
    return el.Result(daily=daily, trades=trades, events=events, controls=controls)
