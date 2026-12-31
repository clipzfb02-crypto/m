"""t15 IBS-NQ-1800, coder b. Weak close at 15:55, bought at 18:00, sold at 15:55 of the next trading day."""
import numpy as np
import pandas as pd

from b_common import DAY, MAX_AGE, el, hm, raw_bars, to_time

META = el.meta("t15")
BASE = {"key": "NAS100", "threshold": 0.20, "entry": "18:00"}
NEIGHBOURS = {**{f"ibs{x:.2f}": {"threshold": x} for x in (0.10, 0.15, 0.25)}, "entry0930": {"entry": "09:30"}}
SECONDARY = {}
OPEN, SIGNAL, EVENING = hm("09:30"), hm("15:55"), hm("18:00")


def day_ok(minutes, close):
    """Data rule 2 on the minutes of one day between 09:30 and `close` (16:00, or 13:00 on an early close)."""
    t = minutes
    return len(t) > 0 and t[0] <= OPEN + 1 and t[-1] >= close - 2 and (len(t) == 1 or np.diff(t).max() - 1 <= 5)


def run(P=None, end=None):
    q = {**BASE, **(P or {})}
    raw, night = raw_bars(q["key"], end), q["entry"] == "18:00"
    m, cost_key = raw["minute"], q["key"]
    if not night and q["entry"] != "09:30":
        raise ValueError("t15: entry is 18:00 or 09:30")
    cal = el.calendar()
    cd = cal.index.to_numpy().astype("datetime64[D]").astype("int64")
    inside = (cd >= m[0] // DAY) & (cd * DAY + OPEN <= m[-1])                # the last day must have reached 09:30
    days, full, early = cd[inside], cal["full"].to_numpy()[inside], cal["early"].to_numpy()[inside]

    at = lambda day, minute: int(np.searchsorted(m, day * DAY + minute))     # first bar from that moment on
    n = len(days)
    signal, exit_bar, suspect = np.zeros(n, bool), np.full(n, -1), np.zeros(n, bool)
    ibs = np.full(n, np.nan)
    for i, d in enumerate(days):
        if not (full[i] or early[i]):
            continue                                                         # late opening or odd close: not a valid day
        close = hm("16:00") if full[i] else hm("13:00")
        a, b = at(d, OPEN), at(d, close)
        if not day_ok(m[a:b] - d * DAY, close):
            continue
        suspect[i] = raw["suspect"][a:b].any()
        x = at(d, close - 5)                                                 # 15:55, or 12:55 on an early close
        exit_bar[i] = x if x < b else -1
        if full[i]:                                                          # signal from the bars 09:30 to 15:54
            hi, lo, c = raw["high"][a:x].max(), raw["low"][a:x].min(), raw["close"][x - 1]
            if hi > lo and d * DAY + SIGNAL - (m[x - 1] + 1) <= MAX_AGE:
                ibs[i] = (c - lo) / (hi - lo)
                signal[i] = ibs[i] <= q["threshold"]

    evening = np.flatnonzero(m % DAY >= EVENING)                             # bars with a clock time of 18:00 or later
    evening_min = m[evening]

    def first_evening(day, before):
        """First evening bar from 18:00 of `day` on and before day `before` (Friday to Monday: Sunday); len(m) = none."""
        j = int(np.searchsorted(evening_min, day * DAY + EVENING))
        return int(evening[j]) if j < len(evening) and evening_min[j] < before * DAY else len(m)

    table = []
    for i in range(1, n):
        if exit_bar[i] < 0:
            continue                                                         # invalid day: not traded, no row
        k = first_evening(days[i - 1], days[i]) if night else at(days[i], OPEN)
        if k >= exit_bar[i]:
            continue
        table.append((days[i], m[k], m[exit_bar[i]], raw["open"][k], raw["open"][exit_bar[i]], signal[i - 1],
                      suspect[i - 1] or suspect[i], days[i - 1]))
    t = pd.DataFrame(table, columns=["day", "in_min", "out_min", "in_px", "out_px", "on", "suspect", "sig_day"])
    e = t["on"].to_numpy(float)
    move = (t["out_px"] / t["in_px"] - 1).to_numpy(float)
    in_day = t["in_min"].to_numpy() // DAY
    held = (t["day"].to_numpy() - in_day).astype(float) if night else np.zeros(len(t))
    thin = el.thin_fill_cost(e)                                              # one fill at the 18:00 reopen or the 09:30 open
    if night:
        bill = el.bill_rate(to_time(in_day * DAY), end)
        charge = el.cfd_long_charge(np.ones(len(t)), held, bill)
    else:
        charge = np.zeros(len(t))
    x = move - charge                                                        # the benchmark pays the bill charge too
    # section 3 lists the bill charge under the costs: it is in the cost columns of the rule, gross is before costs
    cost = [e * el.rt_cost(cost_key, s) + thin + el.index_carry(e, held, cost_key, s) + e * charge for s in (False, True)]
    daily = el.make_daily(t["day"].to_numpy().astype("datetime64[D]").astype("datetime64[us]"), e * move, {"mkt": x}, {"mkt": e},
                          cost[0], cost[1], held=e > 0, suspect=t["suspect"].to_numpy(bool))
    on = t["on"].to_numpy(bool)
    trades = pd.DataFrame({"signal_time": to_time(t["sig_day"].to_numpy()[on] * DAY + SIGNAL), "entry_time": to_time(t["in_min"][on]),
                           "exit_time": to_time(t["out_min"][on]), "direction": 1, "entry_px": t["in_px"].to_numpy()[on],
                           "exit_px": t["out_px"].to_numpy()[on], "size": 1.0, "net": (e * move - cost[0])[on]})
    if night and n and signal[-1]:                                           # bought on the last evening of the data, still open
        k = first_evening(days[-1], 1 << 40)
        got = k < len(m)                                                     # else: signal given, evening bar not there yet
        p0, p1 = (raw["open"][k], raw["close"][-1]) if got else (np.nan, np.nan)
        net = p1 / p0 - 1 - el.rt_cost(cost_key) / 2 - float(el.thin_fill_cost(1)) if got else 0.0
        nat = pd.to_datetime([pd.NaT]).astype("datetime64[us]")
        last = pd.DataFrame({"signal_time": to_time([days[-1] * DAY + SIGNAL]), "entry_time": to_time([m[k]]) if got else nat,
                             "exit_time": nat, "direction": 1, "entry_px": [p0], "exit_px": [p1], "size": 1.0, "net": [net]})
        trades = pd.concat([trades, last], ignore_index=True)
    ib = pd.Series(ibs, index=pd.DatetimeIndex(days.astype("datetime64[D]").astype("datetime64[us]")))
    return el.Result(daily=daily, trades=trades, extras={"ibs": ib})
