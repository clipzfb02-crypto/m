"""R10 check of E8 C.5 / B.3 'front-loaded extremes': the E8 benchmark (0.659) is a CONSTANT-variance random walk, but the
report says the open front-loads extremes 'beyond what the minute-variance clock ... implies'. Here the benchmark
random walk gets (i) the NQL minute-of-day variance clock (mean Parkinson variance per minute, all years) and (ii) the
realised per-minute Parkinson variance of each actual window, with prices rounded to the 0.25 tick (data argmax/argmin
take the first of tied bars, as numpy does). Statistic: share of windows whose earlier of argmax(high)/argmin(low) is
in bars 0-4, for starts 09:30, 09:40, 11:40, 13:20 (E8 observed 0.757, 0.713, 0.675, 0.676)."""
import os as _os
OUTR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "out", "r10")
_os.makedirs(OUTR, exist_ok=True)
import numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
d = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv", usecols=[0, 1, 2, 3, 4, 5])
d.columns = ["ts", "o", "h", "l", "c", "v"]
d["et"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
d = d.drop_duplicates("et"); d["date"] = d.et.dt.normalize(); d["m"] = d.et.dt.hour * 60 + d.et.dt.minute
dates = np.array(sorted(d.date.unique())); di = np.searchsorted(dates, d.date.values); nd = len(dates)
def arr(col):
    a = np.full((nd, 1440), np.nan); a[di, d.m.values] = d[col].values.astype(float); return a
Hh, Ll, Cc = arr("h"), arr("l"), arr("c")
VAR = (np.log(Hh / Ll) ** 2) / (4 * np.log(2)) * Cc ** 2         # per-minute Parkinson variance in points^2
rng = np.random.default_rng(0)
SUB, TICK = 30, 0.25
def sim(var_rows, reps, tick):
    """var_rows: (k, 20) per-minute variances; reps paths per row. Returns share first-extreme in bars 0-4."""
    hits = 0; tot = 0
    for v in var_rows:
        sd = np.sqrt(np.repeat(v, SUB) / SUB)
        inc = rng.standard_normal((reps, 20 * SUB)) * sd
        path = np.concatenate([np.zeros((reps, 1)), np.cumsum(inc, 1)], 1)
        if tick:
            path = np.round((path + rng.uniform(0, tick, (reps, 1))) / tick) * tick
        idx = np.arange(20)[:, None] * SUB + np.arange(SUB + 1)[None, :]
        seg = path[:, idx]; hi = seg.max(2); lo = seg.min(2)
        first = np.minimum(hi.argmax(1), lo.argmin(1))
        hits += int((first <= 4).sum()); tot += reps
    return hits / tot
lines = []
clock = np.nanmean(VAR, 0)
for s in (570, 580, 700, 800):
    full = np.isfinite(Hh[:, s:s + 20]).all(1)
    h, l = Hh[full, s:s + 20], Ll[full, s:s + 20]
    obs = (np.minimum(h.argmax(1), l.argmin(1)) <= 4).mean()
    cl = clock[s:s + 20][None, :]
    p_const = sim(np.full((1, 20), clock[s:s + 20].mean()), 20000, False)
    p_clock = sim(cl, 20000, False)
    p_clock_tick = sim(cl, 20000, True)
    p_real_tick = sim(VAR[full, s:s + 20], 20, True)
    p_real = sim(VAR[full, s:s + 20], 20, False)
    front = clock[s:s + 5].sum() / clock[s:s + 20].sum()
    lines.append(f"start {s//60:02d}:{s%60:02d}: observed {obs:.3f} (n={int(full.sum())}); RW constant var {p_const:.3f}; "
                 f"RW with minute clock {p_clock:.3f} (tick-rounded {p_clock_tick:.3f}); RW with each window's realised minute "
                 f"variance {p_real:.3f} (tick-rounded {p_real_tick:.3f}); clock share of window variance in bars 0-4 {front:.2f}")
print("\n".join(lines))
open(OUTR + "/rw_hetero.txt", "w").write("\n".join(lines) + "\n")
