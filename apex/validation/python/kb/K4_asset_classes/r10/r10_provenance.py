"""R10 red team: re-derive two K4 outputs that have no producing script in the folder
(out/t1c_granularity_counts.txt and out/t2b_eurusd_d_structure.txt). Descriptive only."""
import sys, pathlib
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import k4lib as L

out = []
p = lambda *a: out.append(" ".join(str(x) for x in a))

# --- T1c: granularity regimes from the T1 atlas csv
atl = pd.read_csv(pathlib.Path(__file__).resolve().parents[1] / "out" / "t1_scale_atlas.csv")
par = atl[~atl["id"].isin(["MES", "MNQ", "MYM", "M2K", "MGC", "MCL", "SIL", "MHG", "MNG", "QM", "QG", "M6E", "E7", "M6B", "M6A",
                           "NQL", "BTC", "EURUSD", "EURUSD_D", "SPX", "GOOG"])]
p("T1c re-derived from t1_scale_atlas.csv; parent rows:", len(par))
for tf in ["1m", "5m", "15m", "1h"]:
    g = par["G_" + tf]
    p(f"{tf}: coarse(<4) {int((g < 4).sum())} granular(4-8) {int(((g >= 4) & (g < 8)).sum())} fine(>=8) {int((g >= 8).sum())}"
      f" | coarse: {','.join(par.loc[g < 4, 'id'])}")

# --- T2b: EURUSD_D yearly structure
d = L.load("EURUSD_D", "1D")
a = L.atr(d, 14)
z = (d["close"].diff().abs() / a.shift(1))
rng = (d["high"] - d["low"]) / a.shift(1)
gap = (d["open"] - d["close"].shift(1)).abs() / a.shift(1)
t = pd.to_datetime(d["time"], unit="ms", utc=True).dt.tz_convert("America/New_York") if "time" in d else d.index
y = t.dt.year.values
sun = (t.dt.day_of_week == 6).values
df = pd.DataFrame({"y": y, "z": z.values, "rng": rng.values, "gap": gap.values, "sun": sun})
g = df.groupby("y")
res = pd.DataFrame({"z_p90": g["z"].quantile(0.9), "z_med": g["z"].median(), "rng_med": g["rng"].median(),
                    "gap_med": g["gap"].median(), "sun_share": g["sun"].mean(),
                    "sun_rng_atr": df[df.sun].groupby("y")["rng"].median()}).round(3)
p("T2b re-derived (EURUSD_D, ATR14 lagged one bar):")
p(res.to_string())
(pathlib.Path(__file__).resolve().parent / "out" / "r10_provenance.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
