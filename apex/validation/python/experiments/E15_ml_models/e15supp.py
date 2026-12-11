"""E15 supplementary DESCRIPTIVE tables (no decision rule depends on them; see report section C9).

Reads out/analysis.pkl and out/verdicts.json. Writes out/supp.md:
  S1  median (over datasets) Test Brier / log loss / AUC / calibration slope / CITL / ECE per model and run;
  S2  per-dataset Test ΔLL (nats, with 95 % day-block CI) of LR15 and LR vs HEUR1 and HEUR2 for (a) H = 20;
  S3  per-dataset Test BSS vs the primary benchmark;
  S4  (c) per dataset: TAKE-ALL gross / cost / net per trade, max drawdown of the cumulative net-R curve (ATR units),
      for TAKE-ALL and every ML filter;
  S5  number of variants actually evaluated per dataset (spec 28.5 bookkeeping).
Usage: python -I e15supp.py
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from e15analyze import ML  # noqa: E402

OUT = os.path.join(HERE, "out")
A = pickle.load(open(os.path.join(OUT, "analysis.pkl"), "rb"))
DSS = A["datasets"]
MET = pd.DataFrame(A["metrics"])
SK = pd.DataFrame(A["skill"])
TR = pd.DataFrame(A["trade"])
L = []


def w(s=""):
    L.append(s)


# ---------------------------------------------------------------------------------------------------- S1
w("### S1 Median over datasets of Test metrics (Brier, log loss, AUC, calibration slope, CITL, ECE)")
w()
order = {"a": ["HEUR0", "HEUR1", "HEUR2"], "b": ["ZERO", "CLIM", "TREND", "MOM"], "c": ["CLIM"]}
for run in ("a20", "a60", "b20", "b60", "c12"):
    tgt = run[0]
    m = MET[(MET.run == run) & (MET.fold == "test")]
    mods = order[tgt] + ML
    w(f"**{run}** (n datasets = {m.ds.nunique()})")
    w()
    w("| Model | Brier | Log loss | AUC | Cal. slope | CITL | ECE | datasets with slope in [0.8, 1.25] |")
    w("|---|---|---|---|---|---|---|---|")
    for md in mods:
        g = m[m.model == md]
        if g.empty:
            continue
        ok = int(((g.cal_slope >= 0.8) & (g.cal_slope <= 1.25)).sum())
        w(f"| {md} | {g.brier.median():.4f} | {g.ll.median():.4f} | {g.auc.median():.3f} | "
          f"{g.cal_slope.median():.2f} | {g.citl.median():+.3f} | {g.ece.median():.3f} | {ok}/{len(g)} |")
    w()

# ---------------------------------------------------------------------------------------------------- S2
w("### S2 Target (a) H = 20, Test ΔLL (nats × 1000, positive = model better) with 95 % day-block CI, raw p")
w()
w("| Dataset | LR15 vs HEUR1 | LR15 vs HEUR2 | LR vs HEUR1 | LR vs HEUR2 | GBM vs HEUR1 | HEUR2 vs HEUR1 |")
w("|---|---|---|---|---|---|---|")
for ds in DSS:
    cells = []
    for md, bk in (("LR15", "HEUR1"), ("LR15", "HEUR2"), ("LR", "HEUR1"), ("LR", "HEUR2"), ("GBM", "HEUR1"),
                   ("HEUR2", "HEUR1")):
        s = SK[(SK.ds == ds) & (SK.run == "a20") & (SK.model == md) & (SK.bench == bk)]
        if s.empty:
            cells.append("n/a")
            continue
        x = s.iloc[0]
        cells.append(f"{1000 * x.dll:+.2f} [{1000 * x.lo:+.2f}, {1000 * x.hi:+.2f}] p {x.p:.3f}")
    w(f"| {ds} | " + " | ".join(cells) + " |")
w()

# ---------------------------------------------------------------------------------------------------- S3
w("### S3 Test Brier skill score (1 − Brier/Brier_bench) vs the primary benchmark, per dataset")
w()
for run, bk in (("a20", "HEUR1"), ("b20", "ZERO"), ("c12", "CLIM")):
    s = SK[(SK.run == run) & (SK.bench == bk) & (~SK.model.str.contains(r"\|"))]
    piv = s.pivot_table(index="ds", columns="model", values="bss").reindex(DSS)
    cols = [c for c in (["HEUR0", "HEUR2"] + ["CLIM", "TREND", "MOM"] + ML) if c in piv.columns]
    w(f"**{run} vs {bk}**")
    w()
    w("| Dataset | " + " | ".join(cols) + " |")
    w("|---|" + "---|" * len(cols))
    for ds in DSS:
        if ds not in piv.index:
            continue
        w(f"| {ds} | " + " | ".join(f"{piv.loc[ds, c]:+.4f}" if np.isfinite(piv.loc[ds, c]) else "n/a"
                                    for c in cols) + " |")
    w(f"| median | " + " | ".join(f"{piv[c].median():+.4f}" for c in cols) + " |")
    w()

# ---------------------------------------------------------------------------------------------------- S4
w("### S4 Target (c), Test: gross vs net per trade (ATR units) and max drawdown of cumulative net R")
w()
runs = {}
for ds in DSS:
    f = os.path.join(OUT, f"run_{ds}.pkl")
    with open(f, "rb") as fh:
        runs[ds] = pickle.load(fh)["runs"]["c12"]
w("| Dataset | Test trades | gross/trade | cost/trade | net/trade | win % | TAKE-ALL maxDD (R) | net-R sum | "
  "ML filters with net > 0 / 12 | best-ML maxDD (R) |")
w("|---|---|---|---|---|---|---|---|---|---|")


def maxdd(x):
    if len(x) == 0:
        return float("nan")
    c = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, c])[1:]
    return float(np.max(peak - c))


for ds in DSS:
    ent = runs[ds]["folds"].get("test")
    if ent is None:
        continue
    order_ = np.argsort(ent["t"], kind="stable")
    net = ent["net"][order_]
    gross = ent["gross"][order_]
    cost = ent["cost"][order_]
    t = TR[(TR.ds == ds) & (TR.fold == "test")].set_index("variant")
    mlv = [v for v in t.index if v.split(">")[0] in ML]
    npos = int((t.loc[mlv].net > 0).sum())
    best = t.loc[mlv].net.idxmax()
    mdl, kind = best.split(">")
    p = ent["P"][mdl][order_]
    q = runs[ds]["train_q"]["test"].get(mdl, np.inf)
    msk = p > 0.5 if kind == "0.5" else p >= q
    w(f"| {ds} | {len(net)} | {gross.mean():+.3f} | {cost.mean():.3f} | {net.mean():+.3f} | "
      f"{100 * (net > 0).mean():.1f} | {maxdd(net):.1f} | {net.sum():+.1f} | {npos} | {best}: {maxdd(net[msk]):.1f} |")
w()

# ---------------------------------------------------------------------------------------------------- S5
w("### S5 Variants evaluated on Test per dataset (bookkeeping for multiple testing)")
w()
cnt = SK.groupby(["ds", "run"]).model.nunique().unstack()
w("Distinct (model or ablation-model) predictors scored on Test, by run: " + "; ".join(
    f"{ds}: " + ", ".join(f"{r} {int(cnt.loc[ds, r])}" for r in cnt.columns if np.isfinite(cnt.loc[ds, r]))
    for ds in cnt.index))
w()
nvar_c = TR[(TR.fold == "test")].groupby("ds").variant.nunique()
w("(c) trading variants on Test per dataset (incl. TAKE-ALL and the 28.2 rule baselines): " +
  ", ".join(f"{d} {int(v)}" for d, v in nvar_c.items()))
w()

with open(os.path.join(OUT, "supp.md"), "w") as fh:
    fh.write("\n".join(L))
print("\n".join(L))
