"""R10 red-team: independent data checks for E2 (no outcomes). Prints findings."""
import glob
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import e2data as D  # noqa: E402

# (a) NQ 1m labelling
raw = pd.read_csv(D.NQ1M, usecols=[0, 1, 2, 3, 4, 5])
raw.columns = ["ts", "open", "high", "low", "close", "vol"]
raw["ts"] = pd.to_datetime(raw.ts, format="%m/%d/%Y %H:%M")
hm = raw.ts.dt.strftime("%H:%M").value_counts()
print("(a) NQ1m rows", len(raw), "dups", int(raw.ts.duplicated().sum()), "sorted", bool(raw.ts.is_monotonic_increasing))
print("    count of stamps:", {k: int(hm.get(k, 0)) for k in ["16:59", "17:00", "17:01", "17:59", "18:00", "18:01", "09:30", "09:31"]})
# volume spike at the RTH open: in an open-labelled file the 09:30 bar has the open spike, close-labelled -> 09:31
v = raw.groupby(raw.ts.dt.strftime("%H:%M")).vol.median()
print("    median 1m volume at 09:29/09:30/09:31/09:32:", [float(v.get(k, np.nan)) for k in ["09:29", "09:30", "09:31", "09:32"]],
      "| 16:00/16:01:", [float(v.get(k, np.nan)) for k in ["15:59", "16:00", "16:01"]])
gaps = raw.ts.diff().dt.total_seconds() / 86400
print("    gaps > 3.5 days:", [(str(raw.ts[i]), round(g, 2)) for i, g in gaps[gaps > 3.5].items()])

# (b) CME 1h UTC check
for sym in ["NQ", "ES", "YM", "RTY", "CL", "GC"]:
    f = glob.glob(D.CME + f"{sym}/{sym}_1h_*.csv")[0]
    d = pd.read_csv(f, parse_dates=["datetime"])
    cnt = d.datetime.dt.hour.value_counts().sort_index()
    print(f"(b) {sym} rows {len(d)} dups {int(d.datetime.duplicated().sum())} sorted {bool(d.datetime.is_monotonic_increasing)}"
          f" least UTC hours {cnt.nsmallest(2).to_dict()} ")
nq1h, _ = D.load_nq("1h")
c = pd.read_csv(glob.glob(D.CME + "NQ/NQ_1h_*.csv")[0], parse_dates=["datetime"])
c["ts"] = c.datetime.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
for sh in [-1, 0, 1]:
    c2 = c.copy(); c2["ts"] = c2.ts + pd.Timedelta(hours=sh)
    mm = nq1h.merge(c2[["ts", "open", "high", "low", "close"]], on="ts", suffixes=("", "_c"))
    r1 = np.log(mm.close / mm.open); r2 = np.log(mm.close_c / mm.open_c)
    print(f"    NQ CME-1h vs NQ1m-1h shift {sh:+d}h: n {len(mm)} corr {np.corrcoef(r1, r2)[0,1]:.4f}  "
          f"median |range diff| {np.median(np.abs((mm.high-mm.low)-(mm.high_c-mm.low_c))):.2f}")

# (c) unguarded jumps in the OOS segment of the CME equity files (open gap vs prior close / median range)
for sym in ["ES", "YM", "RTY", "CL"]:
    df, meta = D.load_cme1h(sym)
    n = len(df); i60 = int(0.6 * n)
    med = float(np.median(df.high - df.low))
    gap = (df.open - df.close.shift()) / med
    oos = gap.iloc[i60:]
    top = oos.abs().nlargest(8)
    print(f"(c) {sym} OOS from {df.ts[i60]}: median range {med:.3f}; top |open gap|/medrange (ET ts, gap, guarded):")
    print("    ", [(str(df.ts[i]), round(float(gap[i]), 1), bool(df.guard[i])) for i in top.index])
    # in-out (interleaved bar) pattern in OOS
    g1 = gap.values; g2 = np.r_[gap.values[1:], np.nan]
    io = (np.abs(g1) > 2.5) & (np.abs(g2) > 2.5) & (np.sign(g1) != np.sign(g2))
    io_oos = np.flatnonzero(io[i60:]) + i60
    print(f"    in-out bars in OOS: {len(io_oos)}", [str(df.ts[i]) for i in io_oos[:10]])
