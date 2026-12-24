"""R10 R2: re-derive the deployment-rule inputs and several report claims from analysis.pkl / run pkls."""
import pickle, json, sys
import numpy as np, pandas as pd
E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"; OUT = E15 + "/out"
A = pickle.load(open(f"{OUT}/analysis.pkl", "rb"))
MET = pd.DataFrame(A["metrics"]); WF = pd.DataFrame(A["wf_skill"]); TR = pd.DataFrame(A["trade"])
DSS = A["datasets"]
# 1. LR15 (a) sign stability recomputed from stored coefficients, plus margins
print("== LR15 a20 sign stability (recomputed)")
k = 0
for ds in DSS:
    cf = A["lr15"][ds]["a20"]; folds = [f for f in ("wf2", "wf3", "wf4", "wf5", "test") if f in cf]
    C = np.array([cf[f]["coef"] for f in folds]); fin = C[-1]; big = np.abs(fin) >= 0.05
    agree = (np.sign(C) == np.sign(fin)).sum(0); need = int(np.ceil(0.8 * len(folds)))
    ok = bool(np.all(agree[big] >= need)); k += ok
    # would it pass with the 0.05 threshold applied to a 0.10 cut-off, or with wf2 dropped?
    C2 = C[1:] if len(folds) == 5 else C; agree2 = (np.sign(C2) == np.sign(fin)).sum(0)
    ok_nowf2 = bool(np.all(agree2[big] >= int(np.ceil(0.8 * len(C2)))))
    big10 = np.abs(fin) >= 0.10; ok10 = bool(np.all(agree[big10] >= need))
    sl = MET[(MET.ds == ds) & (MET.run == "a20") & (MET.fold == "test") & (MET.model == "LR15")].cal_slope.iloc[0]
    unst = [cf["test"]["cols"][j] + f"({fin[j]:+.3f})" for j in np.flatnonzero(big & (agree < need))]
    print(f"{ds:8s} fits {len(folds)} stable {ok} | if |coef|>=0.10: {ok10} | without wf2: {ok_nowf2} | slope {sl:.4f} | unstable {unst}")
print("stable datasets:", k, "need", int(np.ceil(2 / 3 * len(DSS))))
# 2. WF medians a20 LR15 vs HEUR2
g = WF[(WF.run == "a20") & (WF.bench == "HEUR2") & (WF.model == "LR15")]
print("== WF a20 LR15 vs HEUR2: folds", len(g), "median pct %.3f" % g.pct.median(), "share>0 %.3f" % (g.dll > 0).mean())
g = WF[(WF.run == "a20") & (WF.bench == "HEUR1") & (WF.model == "HEUR2")]
print("== WF a20 HEUR2 vs HEUR1: folds", len(g), "median %.3f" % g.pct.median(), "share>0 %.3f" % (g.dll > 0).mean())
# per-dataset WF LR15 vs HEUR2 medians (long sets vs short)
print(g.groupby("ds").pct.median().round(2).to_dict())
g = WF[(WF.run == "a20") & (WF.bench == "HEUR2") & (WF.model == "LR15")]
print("LR15 vs HEUR2 WF per ds median:", g.groupby("ds").pct.median().round(2).to_dict())
# 3. (c) ML filter variants on Test: CI lo>0, DSR
t = TR[(TR.fold == "test")]
ml = t[t.variant.str.contains(">")]
print("== (c) ML filter test variants:", len(ml), "net>0:", int((ml.net > 0).sum()), "CI lo>0:", int((ml.net_lo > 0).sum()),
      "rand_p<0.05:", int((ml.rand_p < 0.05).sum()))
print(ml[ml.net_lo > 0][["ds", "variant", "n", "net", "net_lo", "net_hi"]].to_string())
dsr = [(ds, v, d["dsr"], d["n"]) for ds, x in A["dsr"].items() for v, d in x["per_variant"].items()]
dsr = sorted(dsr, key=lambda z: -z[2])
print("top DSR:", dsr[:5])
print("DSR N per ds:", {ds: x["N"] for ds, x in A["dsr"].items()})
print("PBO:", {ds: (round(x.get("pbo", np.nan), 2), round(x.get("slope", np.nan), 3)) for ds, x in A["pbo"].items()})
# 4. calibration ES_1h LR15 slope exact, HEUR1 slopes
for m in ("HEUR0", "HEUR1", "HEUR2", "LR15"):
    s = MET[(MET.run == "a20") & (MET.fold == "test") & (MET.model == m)].set_index("ds")
    print(m, "slope med %.3f in-range %d ece med %.4f citl>0 %d" % (s.cal_slope.median(), ((s.cal_slope >= .8) & (s.cal_slope <= 1.25)).sum(), s.ece.median(), (s.citl > 0).sum()))
# 5. UNI a20 vs HEUR1 passing datasets and instruments
U = A["uni"]["a20"]
print("UNI a20 per-ds vs HEUR1 raw p:", {d: round(v["vs_HEUR1"]["p"], 4) for d, v in U["per_ds"].items()})
