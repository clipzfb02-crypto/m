"""T15 cross-venue daily extremes (Coinbase vs Bitstamp) and T16 MBT basis to spot (PREREG2 T15, T16)."""
import numpy as np
import pandas as pd

import k4lib as k

RNG = np.random.default_rng(7)
NB = 10_000
lines = ["T15 cross-venue daily OHLC: COINBASE BTCUSD (TradingView export) vs Bitstamp BTC/USD, UTC days", ""]

cb = k.load("BTCUSD_CB_D", "1D")[["time", "open", "high", "low", "close"]]
bs = k.load("BTC", "1D")[["time", "open", "high", "low", "close", "volume"]]
m = cb.merge(bs, on="time", suffixes=("_cb", "_bs"))
m["year"] = pd.to_datetime(m["time"], unit="ms", utc=True).dt.year
for c in ["open", "high", "low", "close"]:
    m["d" + c] = (m[c + "_cb"] - m[c + "_bs"]).abs() / m["close_bs"] * 1e4
yrs = []
lines.append(" year     n  med|dClose|bp  med|dHigh|  med|dLow|  med pooled ext  share ext>100bp  share ext>300bp")
for y, g in m.groupby("year"):
    pooled = np.concatenate([g["dhigh"].to_numpy(), g["dlow"].to_numpy()])
    big = ((g["dhigh"] > 100) | (g["dlow"] > 100)).mean()
    big3 = ((g["dhigh"] > 300) | (g["dlow"] > 300)).mean()
    ok = np.median(pooled) > g["dclose"].median()
    if len(g) >= 200:
        yrs.append(ok)
    lines.append(f" {y}  {len(g):4d}  {g['dclose'].median():12.2f}  {g['dhigh'].median():9.2f}  {g['dlow'].median():9.2f}"
                 f"  {np.median(pooled):14.2f}  {big:15.3f}  {big3:15.3f}")
share = np.mean(yrs)
lines.append(f"P15.1 pooled extreme diff > close diff in >= 80% of years with >= 200 days: {sum(yrs)}/{len(yrs)} = "
             f"{share:.0%} -> {'PASS' if share >= 0.8 else 'FAIL'}")
top = m.assign(ext=np.maximum(m["dhigh"], m["dlow"])).nlargest(8, "ext")
lines.append("Largest daily extreme disagreements (bp of Bitstamp close):")
for _, r in top.iterrows():
    lines.append(f"  {pd.to_datetime(r['time'], unit='ms', utc=True):%Y-%m-%d}: dHigh {r['dhigh']:.0f}, dLow {r['dlow']:.0f}, "
                 f"dClose {r['dclose']:.0f}  (CB low {r['low_cb']:.2f} vs BS low {r['low_bs']:.2f}; "
                 f"CB high {r['high_cb']:.2f} vs BS high {r['high_bs']:.2f})")

# ---------------- T16 ----------------
lines += ["", "T16 MBT (CME micro bitcoin, vendor front contract) minus Bitstamp spot, same 1h bar close", ""]
mb = k.load("MBT", "1h")[["time", "close"]]
b1 = k.load("BTC", "1h")[["time", "close"]]
j = mb.merge(b1, on="time", suffixes=("_f", "_s"))
t = pd.to_datetime(j["time"], unit="ms", utc=True)
expiry = pd.Timestamp("2026-03-27 16:00", tz="Europe/London").tz_convert("UTC")
j["tau"] = (expiry - (t + pd.Timedelta(hours=1))).dt.total_seconds() / (365.25 * 86400)
j["b"] = j["close_f"] - j["close_s"]
j["bS"] = j["b"] / j["close_s"]
j["day"] = t.dt.date
lines.append(f"n {len(j)} hourly pairs, {t.iloc[0]:%Y-%m-%d %H:%M} .. {t.iloc[-1]:%Y-%m-%d %H:%M} UTC; "
             f"tau {j['tau'].max()*365.25:.1f} .. {j['tau'].min()*365.25*24:.1f} h")
db = j["b"].diff().abs()
lines.append(f"largest hour-to-hour basis change {db.max():.0f} USD ({db.max() / j['close_s'].median() * 1e4:.1f} bp); "
             f"median {db.median():.0f} USD")
X = np.column_stack([np.ones(len(j)), j["tau"].to_numpy()])
yv = j["bS"].to_numpy()
beta = np.linalg.lstsq(X, yv, rcond=None)[0]
days = j["day"].unique()
idx = {d_: np.flatnonzero(j["day"].to_numpy() == d_) for d_ in days}
bs_ = []
for _ in range(NB):
    pick = RNG.choice(days, len(days), replace=True)
    ii = np.concatenate([idx[d_] for d_ in pick])
    bs_.append(np.linalg.lstsq(X[ii], yv[ii], rcond=None)[0][1])
lo, hi = np.percentile(bs_, [2.5, 97.5])
r2 = 1 - np.sum((yv - X @ beta) ** 2) / np.sum((yv - yv.mean()) ** 2)
lines.append(f"b/S = {beta[0]*1e4:.2f} bp + {beta[1]*100:.2f}% * tau  (slope = implied annual carry), "
             f"day-block CI [{lo*100:.2f}%, {hi*100:.2f}%], R2 {r2:.3f}")
lines.append(f"P16.1 slope > 0 with CI excluding 0: {'PASS' if lo > 0 else 'FAIL'}")
last = j[j["time"] >= j["time"].iloc[-1] - 23 * 3_600_000]
mab = (last["b"].abs() / last["close_s"]).median() * 1e4
lines.append(f"P16.2 median |b| over the last 24 h of data ({len(last)} bars) = {mab:.1f} bp (< 15): "
             f"{'PASS' if mab < 15 else 'FAIL'}")
j["wk"] = t.dt.isocalendar().week
lines.append("Median basis by ISO week (bp; annualised = bp / days-to-expiry * 365):")
for w_, g in j.groupby("wk"):
    lines.append(f"  week {w_}: basis {g['bS'].median()*1e4:6.1f} bp, days to expiry {g['tau'].median()*365.25:5.1f}, "
                 f"annualised {g['bS'].median() / g['tau'].median() * 100:5.2f}%")
k.write("t15_t16_crypto_venues.txt", "\n".join(lines))
