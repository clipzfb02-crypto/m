import pickle, sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import e15data
OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
for ds in e15data.DATASETS:
    R = pickle.load(open(f"{OUT}/run_{ds}.pkl", "rb"))
    e = R["runs"]["a20"]["folds"]["test"]; s = np.unique(e["sess"])
    r15 = pickle.load(open(f"{OUT}/rows15_{ds}.pkl", "rb"))["a20"]
    dv = r15[r15.dev]
    sd = R["runs"]["a20"]["folds"]["test"]
    print(ds, "Test sessions", str(s[0])[:10], "->", str(s[-1])[:10], len(s), "| Dev t range", dv.t.min(), dv.t.max())
for ds in ("ES_1h",):
    e = pickle.load(open(f"{OUT}/run_{ds}.pkl", "rb"))["runs"]["b20"]["folds"]["test"]
    print(ds, "b20 CLIM p", float(e["P"]["CLIM"][0]), "Test up share", e["y"].mean())
