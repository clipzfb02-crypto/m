"""T17 equities without equity intraday data; T18 intraday spot-FX normaliser test (PREREG2 T17, T18)."""
import numpy as np
import pandas as pd

import k4lib as k
from t2_normalisers_lib import frame, score

RNG = np.random.default_rng(7)
NB = 10_000
lines = ["T17 equities (cash index / stock emulation / adjustment arithmetic)", ""]

# ---------- P17.1 stale cash-index open: SPX overnight vs ES overnight ----------
es = k.load("ES", "1m")
t = k.ny(es)
es = es.assign(t=t, date=t.dt.date, hm=t.dt.strftime("%H:%M"))
o930 = es[es["hm"] == "09:30"].set_index("date")["open"]
c1559 = es[es["hm"] == "15:59"].set_index("date")["close"]
spx = k.load("SPX", "1D")
spx["date"] = k.ny(spx).dt.date
spx = spx.set_index("date")
spx["on"] = np.log(spx["open"] / spx["close"].shift(1))
dates = sorted(set(o930.index) & set(spx.index))
rows = []
for d_ in dates:
    prev = [x for x in c1559.index if x < d_]
    if not prev:
        continue
    p = prev[-1]
    # previous ES RTH close must be the previous SPX trading day
    sp_prev = [x for x in spx.index if x < d_]
    if not sp_prev or sp_prev[-1] != p:
        continue
    rows.append((d_, np.log(o930[d_] / c1559[p]), spx.loc[d_, "on"],
                 np.log(spx.loc[d_, "close"] / spx.loc[p, "close"])))
ov = pd.DataFrame(rows, columns=["date", "es_on", "spx_on", "spx_cc"]).dropna()
X = np.column_stack([np.ones(len(ov)), ov["es_on"]])
beta = np.linalg.lstsq(X, ov["spx_on"], rcond=None)[0]
bs = []
for _ in range(NB):
    ii = RNG.integers(0, len(ov), len(ov))
    bs.append(np.linalg.lstsq(X[ii], ov["spx_on"].to_numpy()[ii], rcond=None)[0][1])
lo, hi = np.percentile(bs, [2.5, 97.5])
corr = np.corrcoef(ov["es_on"], ov["spx_on"])[0, 1]
lines.append(f"P17.1 days {len(ov)} ({ov['date'].iloc[0]}..{ov['date'].iloc[-1]}): SPX overnight = {beta[0]*1e4:.1f} bp + "
             f"{beta[1]:.3f} * ES overnight, CI [{lo:.3f}, {hi:.3f}], corr {corr:.3f} -> "
             f"{'PASS' if 0 < beta[1] < 0.9 and hi < 1 else 'FAIL'}")
lines.append(f"  overnight share of close-to-close variance: SPX-open based {np.var(ov['spx_on']) / np.var(ov['spx_cc']):.3f}, "
             f"ES-based {np.var(ov['es_on']) / np.var(ov['spx_cc']):.3f} (same days; shares need not sum to 1)")

# ---------- P17.2 / P17.3 RTH-only ES 5m (stock-chart emulation) ----------
r = es[(es["hm"] >= "09:30") & (es["hm"] < "16:00")].copy()
r["b5"] = r["t"].dt.floor("5min")
g = r.groupby("b5").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                        date=("date", "first")).reset_index()
g["pos"] = g.groupby("date").cumcount()
full = g.groupby("date")["pos"].transform("max") == 77
g = g[full].reset_index(drop=True)
g["pos"] = g.groupby("date").cumcount()
pc = g["close"].shift(1)
tr_plain = np.maximum(g["high"] - g["low"], np.maximum((g["high"] - pc).abs(), (g["low"] - pc).abs()))
tr_plain.iloc[0] = g["high"].iloc[0] - g["low"].iloc[0]
tr_gap = tr_plain.where(g["pos"] > 0, g["high"] - g["low"])
a_plain = pd.Series(k.rma(tr_plain.to_numpy(), 14))
a_gap = pd.Series(k.rma(tr_gap.to_numpy(), 14))
y = (g["close"] - pc).abs()
ratio = y / a_plain.shift(1)
days = g["date"].unique()
cal_days = set(days[: len(days) // 4])
cal = g["date"].isin(cal_days)
kq = np.nanpercentile(ratio[cal], 90)
ev = (y > kq * a_plain.shift(1)) & ~cal
first_share = (ev & (g["pos"] == 0)).sum() / ev.sum()
lines.append(f"RTH-only ES 5m: {len(days)} full days (78 bars); k {kq:.3f}; OOS events {int(ev.sum())}, "
             f"of which first bar {int((ev & (g['pos'] == 0)).sum())}")
lines.append(f"P17.2 first-bar share of OOS events = {first_share:.3f} (>= 0.064): {'PASS' if first_share >= 0.064 else 'FAIL'}")
infl = (a_plain / a_gap - 1)[(g["pos"] >= 1) & (g["pos"] <= 19)]
med_infl = np.nanmedian(infl)
lines.append(f"P17.3 median plain/gap-aware ATR14 - 1 on bars 2-20 = {med_infl*100:.1f}% (>= 10%): "
             f"{'PASS' if med_infl >= 0.10 else 'FAIL'}")
by_pos = (a_plain / a_gap - 1).groupby(g["pos"]).median()
lines.append("  inflation by bar position (median %): " + " ".join(f"{p}:{v*100:.0f}" for p, v in by_pos.items() if p in
                                                                    (0, 1, 2, 5, 10, 15, 20, 30, 40, 77)))
fb = (tr_plain / a_plain.shift(1))[g["pos"] == 0]
lines.append(f"  first-bar TR / ATR14(prev, plain): median {fb.median():.2f}, p90 {fb.quantile(0.9):.2f}")

# ---------- descriptive: daily TR vs range ----------
lines.append("")
lines.append("Daily TR > H-L (gap contributes) and mean (TR-(H-L))/TR, by decade:")
for sid in ["SPX", "IXIC", "GOOG"]:
    d = k.load(sid, "1D")
    tr = k.true_range(d)
    rng_ = d["high"] - d["low"]
    dec = (k.utc(d).dt.year // 10) * 10
    real_open = (d["open"] - d["close"].shift(1)).abs() > 0.005
    for dv, gg in pd.DataFrame({"gt": tr > rng_ + 1e-9, "fr": (tr - rng_) / tr, "dec": dec, "ro": real_open}).groupby("dec"):
        lines.append(f"  {sid:4s} {dv}s: share TR>H-L {gg['gt'].mean():.3f}, mean gap share of TR {gg['fr'].mean():.3f}, "
                     f"share of days with a real open {gg['ro'].mean():.2f}, n {len(gg)}")

# ---------- unit checks ----------
lines += ["", "Unit checks (synthetic):"]
n = 2000
p = np.round(200 + np.cumsum(RNG.normal(0, 1.0, n)), 2)
split_at = n // 2
true_px = np.where(np.arange(n) < split_at, p, np.round(p / 2, 2))
adj = np.where(np.arange(n) < split_at, p / 2, true_px)
on_grid = lambda x: np.mean(np.abs(np.round(x * 100) - x * 100) < 1e-6)  # noqa: E731
lines.append(f"  2:1 split back-adjusted history: share of pre-split prices on the 0.01 grid {on_grid(adj[:split_at]):.3f} "
             f"(unadjusted 1.000); unadjusted chart jump at the split {abs(true_px[split_at] - true_px[split_at - 1]):.2f} "
             f"= {abs(true_px[split_at] - true_px[split_at - 1]) / np.mean(np.abs(np.diff(p[:split_at]))):.0f} x the mean |dP|")
divf = 1 - 0.8 / 200
adjd = np.where(np.arange(n) < split_at, p * divf, p)
lines.append(f"  0.4% dividend multiplicative adjustment: share of pre-ex-date prices on the grid {on_grid(adjd[:split_at]):.3f}; "
             f"ATR ratio adjusted/unadjusted before ex-date {np.mean(np.abs(np.diff(adjd[:split_at]))) / np.mean(np.abs(np.diff(p[:split_at]))):.4f}")
s = k.load("SPX", "1D")["close"].to_numpy()
rr = np.diff(s) / s[:-1]
rr = rr[np.isfinite(rr)]
for L in [2, 3, -1]:
    errs = []
    for st in range(0, len(rr) - 252, 21):
        w = rr[st:st + 252]
        if np.any(1 + L * w <= 0):
            continue
        exact = np.sum(np.log1p(L * w))
        approx = L * np.sum(np.log1p(w)) - (L * L - L) / 2 * np.sum(w * w)
        errs.append(abs(exact - approx))
    errs = np.array(errs)
    lines.append(f"  daily-reset L={L:+d}: |exact - approx| log points over 252-day windows: median {np.median(errs):.4f}, "
                 f"p95 {np.percentile(errs, 95):.4f}, max {errs.max():.4f} (n {len(errs)}); "
                 f"median drag term {(L*L-L)/2*np.median([np.sum(rr[st:st+252]**2) for st in range(0, len(rr)-252, 21)]):.4f}")

# ---------- T18 intraday spot FX normaliser ----------
lines += ["", "T18 intraday spot FX normaliser test (T2 design, 4 OOS blocks):"]
ok = []
for sid, tf in [("EURUSD_1H", "1h"), ("EURUSD_15M", "15m")]:
    d = k.load(sid, tf)
    f = frame(d)
    res = score(f, False)
    a = min(res["ATR14"][0], res["GM"][0])
    ok.append(res["FIXED"][0] - a >= 0.02)
    lines.append(f"  {sid:10s} n {len(f)}: " + " ".join(f"{nm}:{res[nm][0]*100:.2f}pp[{res[nm][1]*100:.1f},{res[nm][2]*100:.1f}]"
                                                      for nm in ["FIXED", "PCT", "ATR14", "ATR100", "GM"]))
lines.append(f"P18.1 ATR14 or GM beats FIXED by >= 2 pp on both files: {'PASS' if all(ok) else 'FAIL'}")
k.write("t17_t18_equity_fx.txt", "\n".join(lines))
