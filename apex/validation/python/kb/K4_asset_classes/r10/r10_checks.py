"""R10 independent red-team checks of the K4 asset-class documents (23_FUTURES .. 27_CRYPTO).

These are re-analyses and re-derivations by the red team, NOT new pre-registered predictions. Each block says what
claim of the author it checks. Data only through apexdata.load (via k4lib); no look-ahead is involved because every
block is descriptive (no forecast is scored).

A  T4 re-classification: the author's code labels every bar-to-bar SPACING of 30-120 min as a "daily halt"; on 1h
   bars an ordinary hour has spacing 60, so the class is dominated by ordinary transitions. PREREG T4 defines the
   daily-halt gap by the TIME GAP (30-120 min missing). Recompute with gap = spacing - 60 min.
B  The 9 "data holes" (> 80 h closed intervals) of the T12 post-hoc correction: holiday weekend or vendor hole?
C  EURUSD_D synthetic-open shares by year and weekday (doc 24 §0 #7, §6: figures not in any saved output).
D  T19 GC interleave: day-block bootstrap of median |d| (author: i.i.d. bootstrap, 2,000 draws vs 10,000 pre-registered).
E  CL 2026-02-01 "roll step": the loader sizes it as a raw Sunday-reopen jump; where does 2.37 ATR1h sit among CL
   weekend gaps?
F  Micro/parent volume: ratio of medians (author) vs ratio of totals on common 1m stamps.
G  Numeric re-derivations of the worked examples in docs 23-27.
H  Discrete-monitoring constant and range formula (doc 23 §3), Monte Carlo.
"""
import datetime as dt
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))          # K4 folder (k4lib)
import k4lib as k  # noqa: E402
from k4lib import ad  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
RNG = np.random.default_rng(10)
NB = 10_000
L = []


def sec(t):
    L.append("")
    L.append("=" * 100)
    L.append(t)
    L.append("=" * 100)


# ------------------------------------------------------------------------------------------------ A
sec("A  T4 gaps re-classified by TIME GAP (spacing - 60 min) instead of bar spacing")
per = []
for cls, roots in k.CLASSES.items():
    for r in roots:
        try:
            d = ad.load(r, "1h", clean=True)
        except Exception:
            continue
        a = k.atr(d).shift(1)
        sp = d.time.diff() / 60_000.0
        gm = sp - 60.0
        g = (d.open - d.close.shift(1)).abs() / a
        kind = np.select([sp >= 2400, (gm >= 30) & (gm <= 120), sp == 60, gm > 120],
                         ["weekend", "halt_true", "ordinary", "break"], "short_hole")
        author = np.where(sp >= 2400, "weekend", np.where(sp > 120, "break_2_40h",
                                                          np.where(sp >= 30, "halt_30_120m", "")))
        f = pd.DataFrame({"kind": kind, "author": author, "g": g, "t": d.time, "sp": sp}).dropna()
        f["root"], f["cls"] = r, cls
        per.append(f)
P = pd.concat(per, ignore_index=True)
L.append("Composition of the author's 'halt_30_120m' class (spacing 30-120 min) by true kind:")
comp = P[P.author == "halt_30_120m"].groupby(["cls", "kind"]).size().unstack(fill_value=0)
L.append(comp.to_string())
L.append("")
L.append("Corrected medians |open - prev close| / ATR14(1h, pre-gap bar):")
S = P.groupby(["cls", "kind"]).g.agg(n="size", median="median", p90=lambda x: x.quantile(.9), mx="max")
L.append(S.round(3).to_string())
L.append("")
ok = True
for cls in k.CLASSES:
    sub = P[P.cls == cls]
    wk = sub[sub.kind == "weekend"]
    nwk = wk.groupby("root").size().max() if len(wk) else 0
    hl = sub[sub.kind == "halt_true"]
    br = sub[sub.kind == "break"]
    if nwk >= 8 and len(hl):
        res = wk.g.median() > hl.g.median()
        ok &= bool(res)
        L.append(f"P4.1 (pre-registered definition, re-run by R10) {cls:13s}: weekend {wk.g.median():.3f} vs true halt "
                 f"{hl.g.median():.3f} (n {len(hl)}): {'PASS' if res else 'FAIL'}")
    elif nwk >= 8:
        L.append(f"P4.1 {cls:13s}: no true 30-120 min halts on 1h bars (only breaks: median {br.g.median():.3f}, "
                 f"n {len(br)}); weekend {wk.g.median():.3f} -> not evaluable as pre-registered")
    else:
        L.append(f"P4.1 {cls:13s}: not evaluable (weekends/root {nwk})")
L.append(f"P4.1 overall on evaluable classes: {'PASS' if ok else 'FAIL'}")

# ------------------------------------------------------------------------------------------------ B


def easter(y):
    a = y % 19
    b, c = divmod(y, 100)
    d_, e = divmod(b, 4)
    f = (b + 8) // 25
    g_ = (b - f + 1) // 3
    h = (19 * a + b - d_ - g_ + 15) % 30
    i, kk = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - kk) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    day = ((h + l_ - 7 * m + 114) % 31) + 1
    return dt.date(y, month, day)


def nth_weekday(y, mth, wd, n):
    d0 = dt.date(y, mth, 1)
    d1 = d0 + dt.timedelta(days=(wd - d0.weekday()) % 7)
    return d1 + dt.timedelta(weeks=n - 1)


def last_weekday(y, mth, wd):
    d0 = dt.date(y, mth + 1, 1) - dt.timedelta(days=1) if mth < 12 else dt.date(y, 12, 31)
    return d0 - dt.timedelta(days=(d0.weekday() - wd) % 7)


def observed(d0):
    return d0 + dt.timedelta(days=1) if d0.weekday() == 6 else (d0 - dt.timedelta(days=1) if d0.weekday() == 5 else d0)


def us_market_holidays(y):
    return {
        observed(dt.date(y, 1, 1)): "New Year", nth_weekday(y, 1, 0, 3): "MLK Day", nth_weekday(y, 2, 0, 3): "Presidents Day",
        easter(y) - dt.timedelta(days=2): "Good Friday", last_weekday(y, 5, 0): "Memorial Day",
        observed(dt.date(y, 6, 19)): "Juneteenth", observed(dt.date(y, 7, 4)): "Independence Day",
        nth_weekday(y, 9, 0, 1): "Labor Day", nth_weekday(y, 11, 3, 4): "Thanksgiving", observed(dt.date(y, 12, 25)): "Christmas"}


HOL = {}
for y in (2024, 2025, 2026):
    HOL.update(us_market_holidays(y))

sec("B  The > 80 h 'weekend' events: exchange holiday weekend or vendor data hole?")
days_with_bars = {}
for r in ["CL", "NG", "HE", "LE", "ZC", "ES", "GC"]:
    d = ad.load(r, "1h", clean=True)
    days_with_bars[r] = set(pd.to_datetime(d.time, unit="ms", utc=True).dt.tz_convert("America/Chicago").dt.date)
for r in ["HE", "LE", "CL", "NG"]:
    d = ad.load(r, "1h", clean=True).reset_index(drop=True)
    sp = d.time.diff() / 3_600_000.0
    for i in np.flatnonzero((sp > 80).to_numpy()):
        t_prev = pd.Timestamp(int(d.time.iloc[i - 1]), unit="ms", tz="UTC").tz_convert("America/Chicago")
        t_now = pd.Timestamp(int(d.time.iloc[i]), unit="ms", tz="UTC").tz_convert("America/Chicago")
        miss = [t_prev.date() + dt.timedelta(days=j) for j in range(1, (t_now.date() - t_prev.date()).days)]
        miss = [x for x in miss if x.weekday() < 5]
        hol = [HOL.get(x, "-") for x in miss]
        others = {o: sum(x in days_with_bars[o] for x in miss) for o in ("ZC", "ES", "GC") if o != r}
        verdict = ("HOLIDAY WEEKEND" if miss and all(h != "-" for h in hol) and len(miss) <= 2
                   else "DATA HOLE" if any(h == "-" for h in hol) else "check")
        L.append(f"{r:3s} prev bar {t_prev:%a %Y-%m-%d %H:%M} CT -> {t_now:%a %Y-%m-%d %H:%M} CT, closed {sp.iloc[i]:.0f} h; "
                 f"missing weekdays {len(miss)}: {[f'{x:%m-%d} {h}' for x, h in zip(miss, hol)][:6]}"
                 f"{' ...' if len(miss) > 6 else ''}; bars on those days in ZC/ES/GC {others} -> {verdict}")
L.append("Holiday dates are computed (NYSE-style US calendar); CME product-specific holiday hours were NOT opened.")

# ------------------------------------------------------------------------------------------------ C
sec("C  EURUSD_D: share of days with open == previous close, by year and by weekday (2002-2012)")
e = ad.load("EURUSD_D", "1D", clean=True).reset_index(drop=True)
ts = pd.to_datetime(e.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
pc = e.close.shift(1)
eq_exact = (e.open - pc).abs() < 1e-9
eq_half = (e.open - pc).abs() <= 0.5e-5
yr = pd.DataFrame({"y": ts.dt.year, "wd": ts.dt.dayofweek, "exact": eq_exact, "half_pipette": eq_half})[1:]
L.append(yr.groupby("y")[["exact", "half_pipette"]].mean().round(3).to_string())
sub = yr[(yr.y >= 2002) & (yr.y <= 2012)]
L.append("2002-2012 by NY weekday of the bar stamp (6 = Sunday stamp = Monday FX day):")
L.append(sub.groupby("wd")[["exact", "half_pipette"]].mean().round(3).to_string())

# ------------------------------------------------------------------------------------------------ D
sec("D  T19 GC vendor 1h interleave: bootstrap of median |d| by calendar-day blocks (10,000 draws)")
g = ad.load("GC", "1h_vendor", flags=True, allow_excluded=True).reset_index(drop=True)
off = (g["flags"].to_numpy() & ad.F_OFF_CONTRACT) != 0
c = g["close"].to_numpy()
on_idx = np.flatnonzero(~off)
ev = []
for i in np.flatnonzero(off):
    kk = np.searchsorted(on_idx, i)
    if kk == 0 or kk >= len(on_idx):
        continue
    b_, a_ = on_idx[kk - 1], on_idx[kk]
    if i - b_ > 3 or a_ - i > 3:
        continue
    ev.append((i, math.log(c[i] / (0.5 * (c[b_] + c[a_])))))
dd = np.array([x[1] for x in ev])
day = pd.to_datetime(g.time.to_numpy()[[x[0] for x in ev]], unit="ms", utc=True).date
ud = np.array(sorted(set(day)))
grp = {u: np.abs(dd[np.array([x == u for x in day])]) for u in ud}
bs = []
for _ in range(NB):
    pick = RNG.choice(len(ud), len(ud), replace=True)
    bs.append(np.median(np.concatenate([grp[ud[j]] for j in pick])))
bs = np.array(bs) * 1e4
L.append(f"n events {len(dd)} on {len(ud)} distinct days; median |d| {np.median(np.abs(dd)) * 1e4:.1f} bp; "
         f"day-block 95% CI [{np.percentile(bs, 2.5):.1f}, {np.percentile(bs, 97.5):.1f}] (author i.i.d.: [303.1, 318.5])")
mon = pd.Series(np.abs(dd) * 1e4, index=pd.to_datetime(g.time.to_numpy()[[x[0] for x in ev]], unit="ms", utc=True))
L.append("share of events per month with |d| < 50 bp (i.e. near the followed contract's price): " + "; ".join(
    f"{p}: {(v < 50).mean():.2f} (n {len(v)})" for p, v in mon.groupby(mon.index.to_period("M"))))

# ------------------------------------------------------------------------------------------------ E
sec("E  CL 2026-02-01 23:00 UTC 'roll step' (-1.50, loader size basis: raw jump at a session open)")
ev4 = pd.read_csv(os.path.join(HERE, "..", "out", "t4_gap_events.csv"))
clw = ev4[(ev4.root == "CL") & (ev4.kind == "weekend")]
L.append(f"CL weekend gaps (author T4 events, incl. holes) n {len(clw)}: median {clw.g.median():.2f}, p75 "
         f"{clw.g.quantile(.75):.2f}, p90 {clw.g.quantile(.9):.2f} ATR1h; share >= 2.37 ATR1h: {(clw.g >= 2.37).mean():.3f}")
row = clw.iloc[(clw.t - pd.Timestamp('2026-02-01T23:00Z').value // 10**6).abs().argsort()[:1]]
L.append(f"T4 event nearest 2026-02-01 23:00 UTC: g {float(row.g.iloc[0]):.2f} ATR1h at "
         f"{pd.Timestamp(int(row.t.iloc[0]), unit='ms', tz='UTC')}")
for r in ["CL", "SI"]:
    for x in ad.meta(r)["rolls"]:
        if str(x.get("status", "")).startswith("confirmed"):
            L.append(f"  loader {r} {x['time']}: size {x['size_points']} ({x.get('size_basis')}), hours since prev bar "
                     f"{x.get('hours_since_prev_bar')}, evidence {x.get('evidence')}")

# ------------------------------------------------------------------------------------------------ F
sec("F  Micro/parent 1m volume: ratio of medians (author) vs ratio of totals, common stamps")
for m_, p_ in [("MGC", "GC"), ("SIL", "SI"), ("MCL", "CL"), ("MHG", "HG")]:
    a = ad.load(m_, "1m", clean=True)[["time", "volume"]]
    b = ad.load(p_, "1m", clean=True)[["time", "volume"]]
    mm = a.merge(b, on="time", suffixes=("_m", "_p"))
    L.append(f"{m_}/{p_}: n {len(mm)}; ratio of medians {mm.volume_m.median() / mm.volume_p.median():.3f}; ratio of "
             f"totals {mm.volume_m.sum() / mm.volume_p.sum():.3f}; median of per-minute ratios "
             f"{np.median(mm.volume_m / mm.volume_p.replace(0, np.nan)):.3f}")

# ------------------------------------------------------------------------------------------------ G
sec("G  Numeric re-derivations")
S, A_gc = 5048.0, 3120.0 / 100.0
for tau_m in (2, 6):
    tau = tau_m / 12
    b_cont, b_lin = S * (math.exp(0.04 * tau) - 1), S * 0.04 * tau
    L.append(f"GC-XAU basis, S {S:.0f}, r-l 4%, tau {tau_m} m: continuous {b_cont:.2f} USD, linear {b_lin:.2f} USD = "
             f"{b_cont / A_gc:.2f} x GC 1h ATR ({A_gc:.1f} USD/oz)")
L.append(f"Funding 1 bp / 8 h: simple APR {3 * 365 * 1e-4 * 100:.2f}%, compounded {((1 + 1e-4) ** 1095 - 1) * 100:.2f}%")
for yy, mb in ((2020, 1.57), (2021, 2.80), (2026, 0.10)):
    L.append(f"  funding {yy}: mean {mb} bp -> simple APR {mb * 1095 / 100:.2f}%")
L.append(f"Brownian E[range]/(sigma sqrt T) = sqrt(8/pi) = {math.sqrt(8 / math.pi):.4f}")
try:
    from scipy.special import zeta
    z = float(zeta(0.5))
except Exception:  # pragma: no cover
    z = -1.4603545088095868
L.append(f"zeta(1/2) = {z:.10f}; beta = -zeta(1/2)/sqrt(2 pi) = {-z / math.sqrt(2 * math.pi):.4f}")
L.append(f"48^0.05 = {48 ** 0.05:.4f} (5m -> 4h with b 0.55 vs 0.50)")
L.append(f"Wilder ATR14 half-life = ln 0.5 / ln(13/14) = {math.log(0.5) / math.log(13 / 14):.2f} bars")
x = 0.05 * 0.25
L.append(f"Carry linearisation error at |r-q| 5%, T 0.25 y: e^x - 1 - x = {(math.exp(x) - 1 - x) * 1e4:.2f} bp of S")
for L_ in (2, 3, -1):
    L.append(f"LETF drag coefficient (L^2-L)/2 for L {L_:+d}: {(L_ * L_ - L_) / 2:.0f} x sum r^2")
L.append(f"  implied SPX annual variance from drag 0.026 at L=2: sum r^2 0.026 -> vol {math.sqrt(0.026) * 100:.1f}%")
L.append(f"SI step +128 bp: annualised carry if months 2 apart {0.0128 * 6 * 100:.1f}%, 3 apart (Sep->Dec) "
         f"{0.0128 * 4 * 100:.1f}%; CL -228 bp over 1 month: {-0.0228 * 12 * 100:.1f}% (only if the jump were a pure roll)")
for P_, atr_bp in ((10, 300), (50, 200), (500, 150)):
    G_d = P_ * atr_bp / 1e4 / 0.01
    L.append(f"Stock ${P_} daily ATR {atr_bp} bp: daily G {G_d:.0f} ticks; 5m G (b 0.55) {G_d * (5 / 390) ** 0.55:.1f}")
for days, label in ((32.7, "week 8"), (2.3, "week 13")):
    L.append(f"MBT basis model 0.53 bp + 5.52% x tau at {days} d ({label}): {0.53 + 552 * days / 365:.1f} bp")
L.append(f"ES carry 3.5% x 0.25 y = {3.5 * 0.25 * 100:.1f} bp per quarterly roll (measured steps +75 to +94 bp)")
L.append(f"EURUSD 1h ATR 141 pipettes at 1.17 = {0.00141 / 1.17 * 1e4:.1f} bp; 6E 31.3 ticks x 0.00005 = "
         f"{31.3 * 0.00005 / 1e-4:.2f} pips = {31.3 * 0.00005 / 1.16 * 1e4:.1f} bp")
L.append(f"ES notional 6,850 x 50 = {6850 * 50:,} USD; MES {6850 * 5:,} USD")
L.append(f"Gold contango per month at 3-5%: {3 / 12 * 100:.0f}-{5 / 12 * 100:.0f} bp; 311 bp = "
         f"{311 / (5 / 12 * 100):.1f}-{311 / (3 / 12 * 100):.1f} months; 391 bp = {391 / (5 / 12 * 100):.1f}-{391 / 25:.1f} months")
L.append(f"MGC notional share: 3.97 / 10 = {3.97 / 10:.2f}; SIL 3.48 / 5 = {3.48 / 5:.2f} (micro 1,000 oz vs 5,000 oz)")

# ------------------------------------------------------------------------------------------------ H
sec("H  Discrete monitoring: E[range of an n-step Gaussian walk] vs 2 sigma (sqrt(2n/pi) - 0.5826)")
for n in (10, 40, 200):
    reps = 100_000 if n <= 40 else 20_000
    z_ = RNG.standard_normal((reps, n))
    w = np.concatenate([np.zeros((reps, 1)), np.cumsum(z_, axis=1)], axis=1)
    rng_ = (w.max(axis=1) - w.min(axis=1)).mean()
    pred = 2 * (math.sqrt(2 * n / math.pi) - 0.5826)
    L.append(f"n {n:3d}: simulated E[range] {rng_:.4f}, formula {pred:.4f}, ratio {rng_ / pred:.4f}; "
             f"continuous sqrt(8n/pi) {math.sqrt(8 * n / math.pi):.4f}")

k.write  # noqa: B018 (keep import used)
p = os.path.join(OUT, "r10_checks.txt")
with open(p, "w") as fh:
    fh.write("\n".join(L) + "\n")
print("\n".join(L))
