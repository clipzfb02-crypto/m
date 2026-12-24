"""R10: cross-instrument consistency of the OOS segment of the CME equity 1h files (after the NQ 1m data ends,
the g2 detector (c) has no reference). For each of ES/YM/RTY, the 1h log return close-to-close is regressed on the
CME NQ 1h return of the same bar; bars whose residual exceeds 10 robust sigma are listed. A data defect shows up as
an idiosyncratic jump; a real move is shared. Writes out/r10/oos_cross.txt."""
import glob, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); E2 = os.path.dirname(HERE)
sys.path.insert(0, E2)
import e2data as D  # noqa
def load(sym):
    d = pd.read_csv(glob.glob(D.CME + f"{sym}/{sym}_1h_*.csv")[0], parse_dates=["datetime"])
    return d.set_index("datetime")
nq = load("NQ"); rows = []
for sym in ["ES", "YM", "RTY"]:
    df, _ = D.load_cme1h(sym); i60 = int(0.6 * len(df))
    x = load(sym).join(nq[["close"]].rename(columns={"close": "close_nq"}), how="inner")
    r = np.log(x.close).diff(); rn = np.log(x.close_nq).diff()
    ok = r.notna() & rn.notna()
    split_utc = pd.Timestamp(df.ts.iloc[i60]).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
    oos = ok & (x.index >= split_utc)
    b = np.polyfit(rn[ok], r[ok], 1)[0]
    res = (r - b * rn)
    sd = 1.4826 * np.median(np.abs(res[ok]))
    flag = oos & (np.abs(res) > 10 * sd)
    rows.append(f"{sym}: OOS bars {int(oos.sum())}, beta {b:.2f}, robust sd {sd:.5f}; bars with |residual| > 10 sd: {int(flag.sum())} "
                + str([(str(t), round(float(res[t] / sd), 1), round(float(r[t] * 1e4), 1), round(float(rn[t] * 1e4), 1)) for t in x.index[flag]]))
    print(rows[-1])
open(os.path.join(E2, "out", "r10", "oos_cross.txt"), "w").write("\n".join(rows) + "\n")
