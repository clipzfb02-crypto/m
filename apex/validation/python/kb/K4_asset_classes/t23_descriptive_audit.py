"""T23 descriptive data audit for docs 25-27 (NO predictions; defined 2026-12-03 after T19-T22, labelled descriptive).

(a) commodity roots: contract metadata from the loader, share of 1m bars on thin trading days (loader flag thin_day:
    the followed contract is deferred or expiring), 1m window, updater contract month.
(b) GOOG daily: price, ATR14 in ticks of 0.01 and in bp; deseasonalised (weekday) Spearman rho of log volume vs
    log range; share of volume-zero days.
(c) Bitstamp BTC 1m: price grid (share of closes on whole dollars and on cents) by year.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from k4lib import ad, atr, write

L = ["T23 descriptive data audit (no predictions)", ""]
roots = ["CL", "MCL", "QM", "NG", "MNG", "QG", "HO", "RB", "GC", "MGC", "SI", "SIL", "HG", "MHG", "PL",
         "ZC", "ZS", "ZW", "ZL", "ZM", "HE", "LE"]
L.append("(a) commodity roots: loader metadata and thin-day share of 1m bars")
L.append(f"{'root':5s} {'name':42s} {'tick':>9s} {'pv':>8s} {'TV':>7s} {'session':14s} {'contract':8s} "
         f"{'1m from':10s} {'1m to':10s} {'thin%':>6s}")
for r in roots:
    m = ad.meta(r)
    try:
        d = ad.load(r, "1m", flags=True)
    except Exception as e:  # noqa: BLE001
        L.append(f"{r}: no 1m ({e})")
        continue
    thin = float(((d["flags"] & ad.F_THIN_DAY) != 0).mean() * 100)
    t = pd.to_datetime(d.time, unit="ms", utc=True)
    tk, pv = m.get("tick"), m.get("point_value")
    L.append(f"{r:5s} {str(m.get('name'))[:42]:42s} {tk:9g} {pv:8g} {tk * pv:7.2f} {m.get('session', ''):14s} "
             f"{str(m.get('updater_contract')):8s} {t.min():%Y-%m-%d} {t.max():%Y-%m-%d} {thin:6.1f}")

L.append("\n(b) GOOG daily scale and volume")
g = ad.load("GOOG", "1D", clean=True).reset_index(drop=True)
ts = pd.to_datetime(g.time, unit="ms", utc=True)
a = atr(g)
g["G"] = a / 0.01
g["bp"] = a / g.close * 1e4
L.append(f"GOOG {ts.min():%Y-%m-%d}..{ts.max():%Y-%m-%d} n {len(g)}: median close {g.close.median():.2f}, "
         f"median ATR14 {a.median():.2f} = {g.G.median():.0f} ticks of 0.01 = {g.bp.median():.0f} bp; "
         f"min close {g.close.min():.2f}")
by = g.assign(y=ts.dt.year).groupby("y").agg(close=("close", "median"), G=("G", "median"), bp=("bp", "median"))
L.append(by.round(1).to_string())
v = g.volume.replace(0, np.nan)
lr = np.log(g.high - g.low).replace(-np.inf, np.nan)
lv = np.log(v)
wd = ts.dt.dayofweek
lr_d = lr - lr.groupby(wd).transform("mean")
lv_d = lv - lv.groupby(wd).transform("mean")
ok = lr_d.notna() & lv_d.notna()
rho = spearmanr(lv_d[ok], lr_d[ok]).statistic
L.append(f"GOOG weekday-deseasonalised Spearman rho(log volume, log range) = {rho:.3f} (n {int(ok.sum())}); "
         f"zero-volume days {int((g.volume == 0).sum())}")
# what an intraday stock tick grid would look like (derived from the daily ATR and the K4 exponent b = 0.55)
for price, atr_bp in ((10, 300), (50, 200), (500, 150)):
    a_d = price * atr_bp / 1e4
    a5 = a_d * (5 / 390) ** 0.55
    L.append(f"  derived: price {price}, daily ATR {atr_bp} bp -> daily G {a_d / 0.01:.0f} ticks, 5m G ~ {a5 / 0.01:.1f} ticks")

L.append("\n(c) Bitstamp BTC 1m price grid by year (share of closes on whole dollars; on whole cents)")
b = ad.load("BTC", "1m", clean=True, start="2012-01-01")
tb = pd.to_datetime(b.time, unit="ms", utc=True)
c = b.close.to_numpy()
cents = np.round(c * 100)
on_cent = np.abs(c * 100 - cents) < 1e-6
on_dollar = np.abs(c - np.round(c)) < 1e-9
gg = pd.DataFrame({"y": tb.dt.year, "dollar": on_dollar, "cent": on_cent}).groupby("y").mean()
L.append(gg.round(3).to_string())
write("t23_descriptive_audit.txt", "\n".join(L))
