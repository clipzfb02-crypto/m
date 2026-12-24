"""T9 spot FX quirks and T10 equity/cash-index quirks (descriptive, PREREG T9/T10)."""
import numpy as np
import pandas as pd
from k4lib import ad, atr, write

L = ["T9 spot EURUSD", ""]
for sid, tf in [("EURUSD_1H", "1h"), ("EURUSD_15M", "15m")]:
    d = ad.load(sid, tf, clean=True)
    px = pd.concat([d.open, d.high, d.low, d.close])
    on_pip = float((np.abs(px * 1e4 - np.round(px * 1e4)) < 1e-6).mean())
    on_half = float((np.abs(px * 2e4 - np.round(px * 2e4)) < 1e-6).mean())
    t = pd.to_datetime(d.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
    rng = (d.high - d.low) / 1e-4
    hr = rng.groupby(t.dt.hour).median()
    dt = d.time.diff() / 60_000.0
    reopen = t[dt >= 40 * 60]
    L.append(f"{sid}: share of prices on the 1-pip grid {on_pip:.3f}, on the 0.5-pip grid {on_half:.3f} "
             f"(a 5-decimal feed: pipettes are real price steps)")
    L.append(f"  median bar range by NY hour (pips): " + ", ".join(f"{h:02d}:{v:.1f}" for h, v in hr.items()))
    L.append(f"  17:00 NY hour median range / median over hours = {hr.get(17, np.nan)/hr.median():.2f}; min hour {hr.idxmin():02d}:00 ({hr.min():.1f} pips), "
             f"max hour {hr.idxmax():02d}:00 ({hr.max():.1f} pips)")
    L.append(f"  weekly reopen bar NY clock times: " + ", ".join(f"{k}:{v}" for k, v in reopen.dt.strftime('%a %H:%M').value_counts().head(4).items()))
    wk = t.dt.day_of_week
    L.append(f"  bars by NY weekday: " + ", ".join(f"{k}:{v}" for k, v in wk.value_counts().sort_index().items()) + " (0=Mon)")
    a = atr(d)
    L.append(f"  median ATR14 = {a.median()/1e-4:.2f} pips = {a.median()/1e-5:.1f} pipettes; median spread-free tick count per ATR (G on 1e-5) {a.median()/1e-5:.0f}")

L += ["", "T10 cash indices and equities (daily only)", ""]
for sid in ["SPX", "IXIC", "GOOG"]:
    d = ad.load(sid, "1D", clean=True)
    t = pd.to_datetime(d.time, unit="ms", utc=True)
    y = t.dt.year
    eq = (np.abs(d.open - d.close.shift()) < 0.005)
    by = eq.groupby(y).mean()
    L.append(f"{sid}: n={len(d)}, volume present {d.volume.notna().mean():.3f}; share of days open == previous close (+-0.005): " +
             ", ".join(f"{k}:{v:.2f}" for k, v in by.items()))
    on = np.log(d.open / d.close.shift())
    intr = np.log(d.close / d.open)
    tot = np.log(d.close / d.close.shift())
    ok = (~eq) & on.notna()
    share = (on[ok] ** 2).sum() / (tot[ok] ** 2).sum()
    corr = np.corrcoef(on[ok], intr[ok])[0, 1]
    L.append(f"  overnight share of daily return variance (days with a real open) = {share:.3f}; corr(overnight, intraday) = {corr:.3f}; n={int(ok.sum())}")
    # gap-through of the prior day's high/low at the open
    gpt_h = (d.open > d.high.shift()).mean()
    gpt_l = (d.open < d.low.shift()).mean()
    L.append(f"  open beyond the prior day's high: {gpt_h:.3f} of days; below the prior low: {gpt_l:.3f}")
write("t9_t10_fx_equity.txt", "\n".join(L))
