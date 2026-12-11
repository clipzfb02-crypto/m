"""T3 summary: compact tables from t3_race_1h.csv / t3_race_5m.csv and scoring of P11, P12, P12b (PREREG.md).
Reads only the saved race outputs; no refitting. Conventions:
- calibrated (training c^2) versions of F4-F9 are the primary forecasts ("F4_EWMA94" etc.); F1_GARCH (model scale) and
  F1_GARCH_cal are both shown; F2/F3/F10 exist only in model scale.
- dQ = mean QLIKE difference vs a reference (negative = better); it is scale invariant.
"""
import numpy as np
import pandas as pd
import kbdata as K

out = open(f"{K.OUT}/t3_summary.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.write(s + "\n")


pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)
SHOW = ["F1_GARCH", "F1_GARCH_cal", "F2_GJR", "F4_EWMA94", "F5_EWMAfit", "F6_roll50", "F7_ATR14", "F8_hist",
        "F9_EWMAxClock", "F10_GARCHxClock"]
NONCLOCK = ["F1_GARCH", "F1_GARCH_cal", "F2_GJR", "F3_EGARCH", "F4_EWMA94", "F5_EWMAfit", "F6_roll50", "F7_ATR14",
            "F8_hist"]
CLOCK = ["F9_EWMAxClock", "F10_GARCHxClock"]

for tf, fn, tgt in [("1h", "t3_race_1h.csv", "r2"), ("5m", "t3_race_5m.csv", "rv1m"), ("5m", "t3_race_5m.csv", "r2")]:
    d = pd.read_csv(f"{K.OUT}/{fn}")
    d = d[d.target == tgt]
    P(f"\n=== {tf} target={tgt}: normalised QLIKE (QLn, lower better) ===")
    piv = d[d.model.isin(SHOW)].pivot_table(index=["set", "H"], columns="model", values="QLn")
    P(piv[[c for c in SHOW if c in piv.columns]].round(3).to_string())
    P(f"\n--- {tf} {tgt}: best model, best non-clock, clock gain (dQ = QLIKE clock - QLIKE best non-clock) ---")
    for (s, H), g in d.groupby(["set", "H"]):
        g = g.set_index("model")
        best = g.QLIKE.idxmin()
        nc = g.loc[[m for m in NONCLOCK if m in g.index]]
        bnc = nc.QLIKE.idxmin()
        line = f"{s:4s} H={H:2d} n={int(g.n.iloc[0])} best={best:16s} best-nonclock={bnc:14s}"
        cl = [m for m in CLOCK if m in g.index]
        if cl:
            bc = g.loc[cl].QLIKE.idxmin()
            dq = g.loc[bc, "QLIKE"] - g.loc[bnc, "QLIKE"]
            # relative to the excess loss above the noise floor is not identifiable; report dQ and QLn ratio
            P(line + f" best-clock={bc:15s} dQ={dq:+.4f} QLn ratio={g.loc[bc, 'QLn'] / g.loc[bnc, 'QLn']:.3f}"
              f"  roll50 rank={int(g.QLIKE.rank().loc['F6_roll50'])}/{len(g)}")
        else:
            P(line + f"  roll50 rank={int(g.QLIKE.rank().loc['F6_roll50'])}/{len(g)}")

# DM t-statistics of the clock model vs best non-clock are not in the csv (only vs F4 and F6). Report vs F4 and F6.
P("\n=== DM t (HAC lag H) of selected forecasts vs F4 (EWMA 0.94 cal) and vs F6 (rolling-50 cal); negative = better ===")
for tf, fn, tgt in [("1h", "t3_race_1h.csv", "r2"), ("5m", "t3_race_5m.csv", "rv1m")]:
    d = pd.read_csv(f"{K.OUT}/{fn}")
    d = d[(d.target == tgt) & d.model.isin(["F1_GARCH", "F5_EWMAfit", "F7_ATR14", "F9_EWMAxClock", "F10_GARCHxClock"])]
    P(f"-- {tf} {tgt}")
    P(d.pivot_table(index=["set", "H"], columns="model", values="t_vs_F6").round(1).to_string())

# ---- scoring of pre-registered predictions ----
d1 = pd.read_csv(f"{K.OUT}/t3_race_1h.csv")
d1 = d1[d1.target == "r2"]
P("\n=== P11 (1h, H=1): |QLIKE_GARCH - QLIKE_EWMAfit| < 0.02 in >= 3 of 4 primary; both beat F6, F7, F8 ===")
ok_close, ok_beat = 0, 0
for s in ["NQ", "ES", "CL", "BTC"]:
    g = d1[(d1.set == s) & (d1.H == 1)].set_index("model").QLIKE
    for gname in ["F1_GARCH", "F1_GARCH_cal"]:
        diff = g[gname] - g["F5_EWMAfit"]
        beat = all(g[gname] < g[m] and g["F5_EWMAfit"] < g[m] for m in ["F6_roll50", "F7_ATR14", "F8_hist"])
        P(f"  {s} {gname}: diff vs EWMAfit = {diff:+.4f}; GARCH & EWMAfit both beat F6,F7,F8: {beat}"
          f" (F7 cal QLIKE {g['F7_ATR14']:.4f}, F5 {g['F5_EWMAfit']:.4f}, GARCH {g[gname]:.4f})")
        if gname == "F1_GARCH":
            ok_close += abs(diff) < 0.02
            ok_beat += beat
P(f"  P11 closeness (model-scale GARCH): {ok_close}/4; both-beat: {ok_beat}/4")

P("\n=== P12b (1h, H=30): GARCH term structure beats flat fitted EWMA in >= 3 of 4 primary ===")
w = 0
for s in ["NQ", "ES", "CL", "BTC"]:
    g = d1[(d1.set == s) & (d1.H == 30)].set_index("model").QLIKE
    P(f"  {s}: GARCH {g['F1_GARCH']:.4f} GARCH_cal {g['F1_GARCH_cal']:.4f} EWMAfit {g['F5_EWMAfit']:.4f}"
      f" -> GARCH better: {g['F1_GARCH'] < g['F5_EWMAfit']}, GARCH_cal better: {g['F1_GARCH_cal'] < g['F5_EWMAfit']}")
    w += g["F1_GARCH"] < g["F5_EWMAfit"]
P(f"  P12b (model-scale GARCH): {w}/4")

d5 = pd.read_csv(f"{K.OUT}/t3_race_5m.csv")
d5 = d5[d5.target == "rv1m"]
P("\n=== P12 (5m, rv1m): F9 or F10 beats every non-clock forecast at H=12 and H=30 in >= 5 of 6 ===")
cnt = 0
for s in sorted(d5.set.unique()):
    okall = True
    for H in (12, 30):
        g = d5[(d5.set == s) & (d5.H == H)].set_index("model").QLIKE
        nc = g[[m for m in NONCLOCK if m in g.index]].min()
        c = g[[m for m in CLOCK if m in g.index]].min()
        okall &= c < nc
        P(f"  {s} H={H}: best clock {c:.4f} best non-clock {nc:.4f} -> {c < nc}")
    cnt += okall
P(f"  P12: {cnt}/6")
out.close()

# ---- rank of the baseline engine's unit (F6 rolling-50 SD, calibrated) among the calibrated / model-scale forecasts ----
out = open(f"{K.OUT}/t3_summary.txt", "a")
CLEAN = ["F1_GARCH", "F2_GJR", "F3_EGARCH", "F4_EWMA94", "F5_EWMAfit", "F6_roll50", "F7_ATR14", "F8_hist",
         "F9_EWMAxClock", "F10_GARCHxClock"]
P("\n=== rank of F6_roll50 among the clean set (model-scale GARCH family + calibrated F4-F9), 1 = best ===")
for tf, fn, tgt in [("1h", "t3_race_1h.csv", "r2"), ("5m", "t3_race_5m.csv", "rv1m")]:
    d = pd.read_csv(f"{K.OUT}/{fn}")
    d = d[(d.target == tgt) & d.model.isin(CLEAN)]
    for H, g0 in d.groupby("H"):
        ranks, beats = [], []
        for s, g in g0.groupby("set"):
            g = g.set_index("model").QLIKE
            ranks.append(f"{s}:{int(g.rank().loc['F6_roll50'])}/{len(g)}")
            beats.append(int((g < g.loc["F6_roll50"]).sum()))
        P(f"  {tf} H={H:2d}: " + ", ".join(ranks) + f"  (models better than roll50: {beats})")
out.close()
