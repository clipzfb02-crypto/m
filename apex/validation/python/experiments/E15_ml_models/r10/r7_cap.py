"""R10 R7: the engine's f_pot caps the PoT at 0.95; HEUR0 clips at 0.995. Share of Test rows affected and the
effect of the cap on HEUR0's log loss / calibration slope (a20, a60)."""
import pickle, sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python"); import apexstats as S
OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
def ll(y, p):
    p = np.clip(p, .005, .995); return float(-(y*np.log(p)+(1-y)*np.log(1-p)).mean())
for rk in ("a20", "a60"):
    sh, d, s0, s1 = [], [], [], []
    for ds in DSS:
        e = pickle.load(open(f"{OUT}/run_{ds}.pkl", "rb"))["runs"][rk]["folds"]["test"]
        y = e["y"].astype(float); p0 = e["P"]["HEUR0"]; pc = np.minimum(p0, 0.95)
        sh.append((p0 > 0.95).mean()); d.append(100*(ll(y, p0) - ll(y, pc))/ll(y, e["P"]["HEUR1"]))
        s0.append(S.calibration_slope(p0, y)["slope"]); s1.append(S.calibration_slope(pc, y)["slope"])
    print(f"{rk}: share of Test rows with HEUR0 > 0.95: median {np.median(sh):.4f} max {max(sh):.4f}; "
          f"capping at 0.95 changes LL by median {np.median(d):+.3f} % of HEUR1 LL (max {max(d):+.3f}); "
          f"cal slope median {np.median(s0):.3f} -> {np.median(s1):.3f}")
