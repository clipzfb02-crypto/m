"""R10 red-team check 1: data conventions of the E10 inputs (timezone, bar labelling, alignment between sources).
Run: python3 -I r10_data_conventions.py -> ../out/r10_data_conventions.txt
"""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import ext_common as X  # noqa: E402

lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)

# (1) N1: which clock hour is missing (daily halt)?  ET file -> halt 17:00-18:00 ET.
raw = pd.read_csv(L.NQ1M)
t = pd.to_datetime(raw.iloc[:, 0], format="%m/%d/%Y %H:%M")
hm = t.dt.hour * 60 + t.dt.minute
cnt = pd.Series(hm).value_counts().sort_index()
say("N1 raw labels: bars per minute-of-day around the halt (label):",
    {f"{m//60:02d}:{m%60:02d}": int(cnt.get(m, 0)) for m in [16*60+58, 16*60+59, 17*60, 17*60+1, 17*60+59, 18*60, 18*60+1, 18*60+2]})
# (2) N1 vs file's own ETH VWAP: confirm the session anchor + label shift reproduce Vwap_ETH
d = L.load_nq1m()
tp = (d.high + d.low + d.close) / 3
cv = d.volume.groupby(d.sess).cumsum(); vw = (tp * d.volume).groupby(d.sess).cumsum() / cv
dif = (vw - d.vwap_eth).abs()
say(f"N1 recomputed session VWAP vs file Vwap_ETH: median |diff| {dif.median():.2e}, p99 {dif.quantile(.99):.2e} pts")
# (3) N1 vs amt_data NQ 1h (unadjusted, UTC) on the overlap: lag of max return correlation (hours)
n1h = L.resample(d[["ts", "open", "high", "low", "close", "volume"]], "1h").set_index("ts")
c2 = L.load_cme("NQ", "1h").set_index("ts")
j = n1h[["close", "volume"]].join(c2[["close", "volume"]], rsuffix="_c2", how="inner")
r1 = np.log(n1h.close).diff(); r2 = np.log(c2.close).diff()
for lag in (-1, 0, 1):
    jj = pd.concat([r1, r2.shift(lag)], axis=1, join="inner").dropna()
    say(f"  N1 1h vs amt NQ 1h log-return corr at lag {lag:+d} h: {jj.corr().iloc[0,1]:.4f} (n {len(jj)})")
vv = j[(j.volume > 0) & (j.volume_c2 > 0)]
say(f"  volume ratio N1/amt same hour: median {np.median(vv.volume / vv.volume_c2):.3f}; corr(log) {np.corrcoef(np.log(vv.volume), np.log(vv.volume_c2))[0,1]:.3f}")
# (4) amt_data 1min: missing UTC hour = halt?  (EST 22:00 UTC, EDT 21:00 UTC)
for sym in ["NQ", "ES", "CL"]:
    a = L.load_cme(sym, "1min")
    h = a.ts.dt.hour * 60 + a.ts.dt.minute
    c = pd.Series(h).value_counts()
    say(f"amt {sym} 1min, ET labels: bars at 16:59 {int(c.get(16*60+59,0))}, 17:00 {int(c.get(17*60,0))}, 17:30 {int(c.get(17*60+30,0))}, "
        f"17:59 {int(c.get(17*60+59,0))}, 18:00 {int(c.get(18*60,0))}  (open-labelled ET => 16:59 present, 17:00-17:59 absent, 18:00 present)")
# (5) data-lab NQ 1m vs amt NQ 1min: identical bars?
lab = X.load_lab("NQ", "1m", clean=False)
a = L.load_cme("NQ", "1min")
m = a.merge(lab, on="ts", suffixes=("", "_lab"))
say(f"data-lab NQ 1m vs amt NQ 1min: {len(m)} common ET timestamps of {len(a)}; close equal {np.mean(np.isclose(m.close, m.close_lab))*100:.2f}%, "
    f"volume equal {np.mean(m.volume == m.volume_lab)*100:.2f}%")
# (6) Binance JSON vs Bitstamp 1h alignment (Q4b, E3 degradation)
b = L.load_btc_binance(); st = X.load_lab("BTC", "1h", clean=True, tz="UTC")
for lag in (-1, 0, 1):
    x = pd.concat([np.log(b.set_index("ts").close).diff(), np.log(st.set_index("ts").close).diff().shift(lag)], axis=1, join="inner").dropna()
    say(f"  Binance vs Bitstamp 1h log-return corr at lag {lag:+d}: {x.corr().iloc[0,1]:.4f} (n {len(x)})")
open(L.OUT + "r10_data_conventions.txt", "w").write("\n".join(lines) + "\n")
