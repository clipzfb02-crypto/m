# Data QC for E6: timezone alignment (1h file vs 1-minute resample), session-open hour, coverage, gaps, GC evidence.
import glob
import numpy as np, pandas as pd
import e6lib as L

out = []
P = lambda *a: out.append(" ".join(str(x) for x in a))

# 1) CME 1h clone vs the 1-minute clone resampled to 1h on the same (ET) clock
for sym in ["ES", "NQ", "YM", "RTY", "CL", "GC"]:
    f = glob.glob(L.CME + f"{sym}/{sym}_1h_*.csv")[0]
    d = pd.read_csv(f)
    d["t"] = pd.to_datetime(d.datetime).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    m = L._resample(L.load_1min(sym), "1h")
    j = d.merge(m, on="t", suffixes=("_h", "_m"))
    full = j  # hours present in both
    for col in ("open", "high", "low", "close"):
        pass
    mh = (np.abs(j.high_h - j.high_m) <= 1e-9).mean(); ml = (np.abs(j.low_h - j.low_m) <= 1e-9).mean()
    mc = (np.abs(j.close_h - j.close_m) <= 1e-9).mean()
    # shifted alignment check (+-1h) to detect a timezone/label offset
    alt = {}
    for sh in (-1, 1):
        m2 = m.copy(); m2["t"] = m2.t + pd.Timedelta(hours=sh)
        j2 = d.merge(m2, on="t", suffixes=("_h", "_m"))
        alt[sh] = (np.abs(j2.close_h - j2.close_m) <= 1e-9).mean()
    P(f"{sym}: 1h n={len(d)} {d.t.min()}..{d.t.max()}; overlap hours={len(j)}; exact match high {mh:.3f} low {ml:.3f} "
      f"close {mc:.3f}; close match if shifted -1h {alt[-1]:.3f} / +1h {alt[1]:.3f}")

# 2) session-open hour (ET) of each Globex day: should be 18:00 ET for CME products
for name in ["NQL", "ES", "6E", "6B"]:
    d = L.load_1min(name)
    gap = d.t.diff().dt.total_seconds() / 3600 > 0.5
    hrs = d.t[gap].dt.strftime("%H:%M").value_counts().head(4).to_dict()
    P(f"{name} 1min: n={len(d)} {d.t.min()}..{d.t.max()}; first-bar-after-break times (ET) {hrs}")

# 3) BTC: UTC stamps -> continuous hourly series
d = pd.read_csv(L.BTC_FILE); tu = pd.to_datetime(d.datetime)
st = tu.diff().dt.total_seconds().dropna() / 3600
P(f"BTC 1h: n={len(d)} {tu.min()}..{tu.max()}; steps==1h {np.mean(st == 1):.4f}; steps>3h {int((st > 3).sum())}")

# 4) per dataset/TF coverage after loading
for tf in L.TFS:
    for nm in L.DATASETS[tf]:
        df = L.load(nm, tf)
        lab, oos_first = L.split_labels(df)
        a = df.atr.values
        gapb = np.abs(df.open.values[1:] - df.close.values[:-1]) > 2 * a[:-1]
        P(f"{tf} {nm}: bars={len(df)} {df.t.min()}..{df.t.max()} segs={df.seg.nunique()} days={df.day.nunique()} "
          f"IS bars={(lab == 0).sum()} OOS bars={(lab == 1).sum()} embargo={(lab == -1).sum()} OOS from {df.t.iloc[oos_first]} "
          f"gap bars(|O-C1|>2ATR)={int(np.nansum(gapb))}")

# 5) GC evidence (excluded): open gaps > 4 ATR and jump-and-back on the 1h and 1-minute files
for tf in ("1h", "1min"):
    if tf == "1h":
        f = glob.glob(L.CME + "GC/GC_1h_*.csv")[0]; d = pd.read_csv(f)
    else:
        d = L.load_1min("GC")
    o, h, l, c = d.open.values, d.high.values, d.low.values, d.close.values
    a = L.rma(L.true_range(h, l, c), 14)
    g = np.abs(o[1:] - c[:-1]) / a[:-1]
    big = g > 4
    jb = 0
    for i in np.flatnonzero(big):
        if i + 2 < len(o) and abs(o[i + 2] - c[i]) / a[i] < 1.0 and np.sign(o[i + 1] - c[i]) != 0:
            jb += 1
    P(f"GC {tf}: n={len(d)} open gaps > 4 ATR = {int(np.nansum(big))}; of which jump-and-back within 1 bar = {jb}")

open(L.OUT + "qc.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
