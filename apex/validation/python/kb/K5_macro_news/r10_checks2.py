"""R10 INDEPENDENT RED-TEAM CHECKS, part 2 (written 2026-12-10 by R10; POST HOC, descriptive, NOT pre-registered).

The author's scripts are unchanged. This file adds checks that r10_checks.py does not cover. Run from this folder:
    python r10_checks2.py > out/r10_checks2.txt      (not with -I: -I drops this folder from sys.path)
Sections:
  1. H2-EIA with a day-level control bootstrap. t2_events.py concatenates the 48 control days once per event
     (13 copies) and then resamples the 624 values as if independent, which understates control-side noise.
  2. T5a S4 proxy: does the OPEN of the 14:00 bar already contain the statement reaction? Measured on S1 NQ 1m as
     the gap ln(O[14:00] / C[13:59]) on FOMC vs control days.
  3. Forbes-Rigobon: the idiosyncratic-variance growth (1 + gamma) implied by the observed rho_LOW, rho_HIGH and delta,
     under y = beta x + e with beta constant. gamma = 0 is FR's assumption.
  4. Estrella-Mishkin table: are the five quoted (probability, spread) rows consistent with one probit?
  5. Power: T5a minimum detectable drift from its CI; T5b minimum detectable Spearman rho (Fisher-z approximation).
  6. Event-class overlaps in S1 (same-day CPI/NFP and FOMC; minutes on CPI/NFP days).
  7. Pine history needed by the abnormal-move detector vs the plan bar limits in the manual mirror.
  8. Bootstrap/Holm resolution floors quoted in the document.
  9. Independent numeric recomputations: touch probabilities, FR adjustment for ES-MYM, carry, Parkinson bias.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from k5_events import load_events  # noqa: E402
from k5lib import S1, S2_RANGE, load_1m, mod_of  # noqa: E402
from t2_events import mats, win_sum  # noqa: E402

EV = load_events()
B = 4000

# ---------------------------------------------------------------- 1
print("=== 1. H2-EIA (CL, HO, RB, S2): day-level control bootstrap vs the t2 concatenated-control bootstrap")
eia = EV[(EV.kind == "EIA") & (EV.date >= S2_RANGE[0]) & (EV.date <= S2_RANGE[1])]
for s in ["CL", "HO", "RB"]:
    x = load_1m(s, S2_RANGE[0], S2_RANGE[1])
    G, R = mats(x)
    ds = list(G.index)
    ev_days = [(r.date, mod_of(r.time_et)) for r in eia.itertuples() if r.date in set(ds)]
    evd = set(e for e, _ in ev_days)
    ctl = [d for d in ds if d not in evd]
    Gm = G.to_numpy(float)
    R2 = R.to_numpy(float) ** 2
    ic = np.array([G.index.get_loc(c) for c in ctl])
    mins = sorted(set(m for _, m in ev_days))
    w = np.array([sum(1 for _, m in ev_days if m == mm) for mm in mins], float) / len(ev_days)
    ge = np.array([Gm[G.index.get_loc(e), m] for e, m in ev_days])
    se = np.array([win_sum(R2[[G.index.get_loc(e)]], m, 5)[0] for e, m in ev_days])
    gcM = np.column_stack([Gm[ic, mm] for mm in mins])                       # control days x event minutes
    scM = np.column_stack([win_sum(R2[ic], mm, 5) for mm in mins])

    def ratio(ev_vals, ctl_mat, ie, icc):
        num = np.nanmean(ev_vals[ie])
        den = np.nansum(w * np.nanmean(ctl_mat[icc], axis=0))
        return num / den

    rng = np.random.default_rng(11)
    pt = ratio(ge, gcM, np.arange(len(ge)), np.arange(len(ic)))
    bs = np.array([ratio(ge, gcM, rng.integers(0, len(ge), len(ge)), rng.integers(0, len(ic), len(ic))) for _ in range(B)])
    pt5 = ratio(se, scM, np.arange(len(se)), np.arange(len(ic)))
    bs5 = np.array([ratio(se, scM, rng.integers(0, len(se), len(se)), rng.integers(0, len(ic), len(ic))) for _ in range(B)])
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    lo5, hi5 = np.nanpercentile(bs5, [2.5, 97.5])
    p15 = (np.sum(bs <= 1.5) + 1) / (B + 1)
    # control-side only and event-side only CI widths
    bsc = np.array([ratio(ge, gcM, np.arange(len(ge)), rng.integers(0, len(ic), len(ic))) for _ in range(B)])
    bse = np.array([ratio(ge, gcM, rng.integers(0, len(ge), len(ge)), np.arange(len(ic))) for _ in range(B)])
    print(f"  {s}: n_ev={len(ev_days)} n_ctl_days={len(ic)} | R0 {pt:.2f} [{lo:.2f}, {hi:.2f}] one-sided p(R0<=1.5) {p15:.4f}"
          f" | VR(5) {pt5:.2f} [{lo5:.2f}, {hi5:.2f}] | R0 CI from control days only [{np.percentile(bsc, 2.5):.2f}, {np.percentile(bsc, 97.5):.2f}],"
          f" from events only [{np.percentile(bse, 2.5):.2f}, {np.percentile(bse, 97.5):.2f}]")

# ---------------------------------------------------------------- 2
print("\n=== 2. Does the 14:00 bar OPEN contain the FOMC reaction? S1 NQ 1m, gap = ln(O[14:00]/C[13:59])")
d = load_1m(S1[0], S1[1], S1[2])
d = d[d.wd < 5]
O = d.pivot_table(index="date", columns="mod", values="open", aggfunc="first")
C = d.pivot_table(index="date", columns="mod", values="close", aggfunc="first")
m1359, m1400 = mod_of("13:59"), mod_of("14:00")
gap = np.log(O[m1400].astype(float) / C[m1359].astype(float))
mv = np.log(C[m1400].astype(float) / C[m1359].astype(float))   # 13:59 close -> 14:00 close
fomc = set(EV[EV.kind == "FOMC"].date)
isf = gap.index.isin(list(fomc))
for lab, msk in [("FOMC", isf), ("control", ~isf)]:
    g_ = gap[msk].dropna()
    m_ = mv[msk].dropna()
    print(f"  {lab}: n={len(g_)} mean |gap| {g_.abs().mean()*1e4:.2f} bp (median {g_.abs().median()*1e4:.2f}, max {g_.abs().max()*1e4:.1f});"
          f" mean |13:59C->14:00C| {m_.abs().mean()*1e4:.2f} bp; share of the release-minute move already in the open"
          f" (median of |gap|/|move|) {np.nanmedian((g_.abs() / m_.abs().reindex(g_.index)).replace(np.inf, np.nan)):.2f}")

# ---------------------------------------------------------------- 3
print("\n=== 3. Forbes-Rigobon: implied growth of the idiosyncratic variance, (1 + gamma), with beta constant")
t = pd.read_csv(os.path.join(HERE, "out", "t4_corr.csv"))
for _, r in t[t.pair.isin(["ES-NQ", "ES-MYM", "ES-M2K", "ES-BTC", "ES-SI"])].iterrows():
    rl, rh, dl = r.rho_LOW, r.rho_HIGH, r.delta
    Rsn = rl * rl / (1 - rl * rl)                      # beta^2 var_x / var_e in LOW
    g1 = Rsn * (1 + dl) * (1 - rh * rh) / (rh * rh)    # (1 + gamma)
    print(f"  {r.pair}: rho_LOW {rl:.3f}, rho_HIGH {rh:.3f}, source variance x{1 + dl:.1f} -> idiosyncratic variance x{g1:.2f}"
          f" (FR assumes x1.00; x{1 + dl:.1f} would leave rho unchanged)")

# ---------------------------------------------------------------- 4
print("\n=== 4. Estrella-Mishkin table rows (probability %, spread pp) vs one probit P = Phi(a + b*spread)")
rows = [(5, 1.21), (10, 0.76), (15, 0.46), (20, 0.22), (25, 0.02)]
yv = stats.norm.ppf(np.array([p for p, _ in rows]) / 100)
xv = np.array([s for _, s in rows])
b_, a_ = np.polyfit(xv, yv, 1)
fit = stats.norm.cdf(a_ + b_ * xv) * 100
print(f"  least-squares probit: a = {a_:.3f}, b = {b_:.3f}; fitted % " + ", ".join(f"{f:.1f}" for f in fit)
      + f"; max abs error {np.max(np.abs(fit - [p for p, _ in rows])):.2f} pp")

# ---------------------------------------------------------------- 5
print("\n=== 5. Power")
lo_, hi_ = -17.3, 47.1
se_ = (hi_ - lo_) / (2 * 1.96)
print(f"  T5a NQ: CI width {hi_ - lo_:.1f} bp -> SE {se_:.1f} bp; 80%-power MDE two-sided 5%: {(1.96 + 0.8416) * se_:.1f} bp;"
      f" one-sided 5%: {(1.645 + 0.8416) * se_:.1f} bp")
for lab, n in [("CPI", 34), ("NFP", 33), ("FOMC", 24), ("pooled", 91)]:
    zc = (1.96 + 0.8416) / np.sqrt(n - 3)
    print(f"  T5b {lab} (n={n}): minimum detectable |rho| at 80% power, two-sided 5%: {np.tanh(zc):.2f}"
          f" (Holm across 4 tests, alpha 0.0125: {np.tanh((stats.norm.ppf(1 - 0.0125 / 2) + 0.8416) / np.sqrt(n - 3)):.2f})")

# ---------------------------------------------------------------- 6
print("\n=== 6. Event-class overlaps in S1 (2022-12-27..2025-12-11)")
e1 = EV[(EV.date >= S1[1]) & (EV.date <= S1[2])]
cpinfp = set(e1[e1.kind.isin(["CPI", "NFP"])].date)
fo = set(e1[e1.kind == "FOMC"].date)
mi = set(e1[e1.kind == "FOMC_MINUTES"].date)
cpi = set(e1[e1.kind == "CPI"].date)
nfp = set(e1[e1.kind == "NFP"].date)
print(f"  CPI&NFP same day: {sorted(str(x.date()) for x in cpi & nfp)}")
print(f"  CPI/NFP day that is also an FOMC decision day: {sorted(str(x.date()) for x in cpinfp & fo)}")
print(f"  CPI/NFP day that is also a minutes day: {sorted(str(x.date()) for x in cpinfp & mi)}")

# ---------------------------------------------------------------- 7
print("\n=== 7. Abnormal-move detector: history needed vs plan bar limits (manual: concepts/repainting.md:282-286)")
plans = {"other (5,000)": 5000, "Essential/Plus (10,000)": 10000, "Premium (20,000)": 20000,
         "Expert (25,000)": 25000, "Ultimate (40,000)": 40000}
for tf, per in [("1m", 1380), ("5m", 276), ("15m", 92)]:
    need15, need20 = 15 * per, 20 * per
    parts = []
    for nm, cap in plans.items():
        sess = cap / per
        flag_sess = max(0.0, sess - 15)
        parts.append(f"{nm}: {sess:.1f} sessions, flags possible on {flag_sess:.1f}")
    print(f"  {tf} CME ({per} bars/session): first flag needs {need15:,} bars (15 sessions), full baseline {need20:,};"
          f" matrix {per} x 20 = {per * 20:,} cells (limit 100,000). " + "; ".join(parts))

# ---------------------------------------------------------------- 8
print("\n=== 8. Resolution floors")
print(f"  H2 (B=2000, 4 tests): raw floor 1/2001 = {1/2001:.4f}; Holm floor 4/2001 = {4/2001:.4f}")
print(f"  H4a (B=1000, 3 tests): raw floor 1/1001 = {1/1001:.4f}; Holm floor 3/1001 = {3/1001:.4f}")

# ---------------------------------------------------------------- 9
print("\n=== 9. Independent recomputations")
for m in (3.6, 7.29, 4.575):
    print(f"  touch P, d = 1.5 sigma_H(no event), variance x{m}: 2*Phi(-1.5/sqrt(m)) = {2 * stats.norm.sf(1.5 / np.sqrt(m)):.3f}")
r = t[t.pair == "ES-MYM"].iloc[0]
adj = r.rho_HIGH / np.sqrt(1 + r.delta * (1 - r.rho_HIGH ** 2))
print(f"  FR ES-MYM: rho_H {r.rho_HIGH:.4f}, delta {r.delta:.3f} -> rho* {adj:.4f}; minus rho_L {r.rho_LOW:.4f} = {adj - r.rho_LOW:+.4f} (doc -0.002)")
print(f"  carry: 6000*exp((0.043-0.013)*0.25) = {6000 * np.exp(0.03 * 0.25):.2f}")
rng = np.random.default_rng(5)
n, m = 20000, 60
paths = np.cumsum(rng.normal(size=(n, m)) / np.sqrt(m), axis=1)
paths = np.concatenate([np.zeros((n, 1)), paths], axis=1)
g = paths.max(axis=1) - paths.min(axis=1)
print(f"  Parkinson with {m} steps per bar: E[g^2]/(4 ln 2) = {np.mean(g ** 2) / (4 * np.log(2)):.3f} (doc 0.83)")

# ---------------------------------------------------------------- 10
print("\n=== 10. T5a S1 sensitivity: drop the FOMC day that also had a CPI release (2024-06-12; its 24 h window contains the CPI reaction)")
from t5_drift import diff_boot, pairs_from  # noqa: E402
p1359 = d[d["mod"] == mod_of("13:59")].set_index("date").close.astype(float)
p1359 = p1359[~p1359.index.duplicated()]
alld = list(p1359.index)
ev_pairs = pairs_from(p1359, [x for x in alld if x in fomc])
ct_pairs = pairs_from(p1359, [x for x in alld if x not in fomc])
xc = np.array([r for _, _, r in ct_pairs])
for lab, drop in [("all 24 (author)", set()), ("without 2024-06-12", {pd.Timestamp("2024-06-12")})]:
    xe = np.array([r for dd, _, r in ev_pairs if pd.Timestamp(dd) not in drop])
    m_, lo_, hi_, p_ = diff_boot(xe, xc, seed=11)
    print(f"  {lab}: n={len(xe)} excess {m_*1e4:+.1f} bp [{lo_*1e4:+.1f}, {hi_*1e4:+.1f}] one-sided p={p_:.4f}")
r_ov = [r for dd, _, r in ev_pairs if pd.Timestamp(dd) == pd.Timestamp("2024-06-12")]
print(f"  2024-06-12 FOMC-day r_pre = {r_ov[0]*1e4:+.1f} bp" if r_ov else "  2024-06-12 not in pairs")
