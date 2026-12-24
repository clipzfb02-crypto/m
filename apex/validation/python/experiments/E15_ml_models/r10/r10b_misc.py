"""R10 (2026-12-03) small checks: (1) Test mean cost per trade (B.14 'costs run from 0.012 to 0.207 ATR');
(2) own pooled HEUR2 surface (spline knots at pooled-Dev quantiles of ln(d/ATR) + lvr + side; Dev rows of all 12
datasets) scored on each Test vs the stored per-dataset HEUR2 and HEUR1 (D3.1); (3) share of positive point estimates."""
import pickle, sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import e15models as M
OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
def ll(y, p):
    p = np.clip(p, .005, .995); return float(-np.mean(y*np.log(p)+(1-y)*np.log(1-p)))
R = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"] for d in DSS}
print("(1) Test TAKE-ALL mean cost per trade (ATR):", {d: round(float(R[d]["c12"]["folds"]["test"]["cost"].mean()), 4) for d in DSS})
r15 = {d: pickle.load(open(f"{OUT}/rows15_{d}.pkl", "rb"))["a20"] for d in DSS}
dev = np.concatenate([r15[d][r15[d].dev].index.values*0 + i for i, d in enumerate(DSS)])
D = __import__("pandas").concat([r15[d][r15[d].dev] for d in DSS], ignore_index=True)
kn = np.quantile(D.log_d.values, [0.05, 0.275, 0.5, 0.725, 0.95])
Xd = M.heur2_design(D.log_d.values, D.lvr.values, D.side.values, kn)
pr = M.Prep().fit(Xd); mdl = M.make("HEUR2", len(Xd)).fit(pr.transform(Xd), D.y.values.astype(int))
r2, r1, pos2, pos15 = [], [], 0, 0
for d in DSS:
    e = R[d]["a20"]["folds"]["test"]; te = r15[d][r15[d].test]
    assert np.array_equal(te.t.values, e["t"])
    p = M.clipp(mdl.predict_proba(pr.transform(M.heur2_design(te.log_d.values, te.lvr.values, te.side.values, kn)))[:, 1])
    y = e["y"].astype(float); L1, L2 = ll(y, e["P"]["HEUR1"]), ll(y, e["P"]["HEUR2"])
    r2.append(100*(L2-ll(y, p))/L2); r1.append(100*(L1-ll(y, p))/L1)
    pos2 += L2 < L1; pos15 += ll(y, e["P"]["LR15"]) < L1
print(f"(2) pooled HEUR2 (n_dev {len(D)}) vs per-dataset HEUR2: median {np.median(r2):+.2f} % [{min(r2):+.2f}, {max(r2):+.2f}]; "
      f"vs HEUR1: median {np.median(r1):+.2f} %, positive on {sum(x > 0 for x in r1)}/12")
print(f"(3) point estimates better than HEUR1 on Test: HEUR2 {pos2}/12, LR15 {pos15}/12")
# (4) calibration slope of the pooled HEUR2 surface on each Test: logit P(y) = a + b * logit(p), unpenalised
from sklearn.linear_model import LogisticRegression as _LR
sl = {}
for d in DSS:
    e = R[d]["a20"]["folds"]["test"]; te = r15[d][r15[d].test]
    p = M.clipp(mdl.predict_proba(pr.transform(M.heur2_design(te.log_d.values, te.lvr.values, te.side.values, kn)))[:, 1])
    lg = np.log(p / (1 - p)).reshape(-1, 1)
    sl[d] = round(float(_LR(C=1e9, max_iter=1000).fit(lg, e["y"].astype(int)).coef_[0][0]), 3)
print(f"(4) pooled HEUR2 Test calibration slope: median {np.median(list(sl.values())):.2f}, in [0.8, 1.25] on "
      f"{sum(0.8 <= v <= 1.25 for v in sl.values())}/12: {sl}")
