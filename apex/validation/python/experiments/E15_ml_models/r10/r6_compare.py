"""R10 R6: compare a fresh re-run of the frozen runner with the stored run pkl (predictions, coefficients,
permutation importances, shuffled-label nulls, HMM parameters)."""
import pickle, sys
import numpy as np
ds = sys.argv[1]
a = pickle.load(open(f"/home/user/m/apex/validation/python/experiments/E15_ml_models/out/run_{ds}.pkl", "rb"))
b = pickle.load(open(sys.argv[2] if len(sys.argv) > 2 else f"/home/user/m/apex/validation/python/experiments/E15_ml_models/out/r10/rerun/run_{ds}.pkl", "rb"))
worst = {}
def upd(k, v):
    worst[k] = max(worst.get(k, 0.0), float(v))
for rk in a["runs"]:
    ra, rb = a["runs"][rk], b["runs"][rk]
    assert ra["n_rows"] == rb["n_rows"], rk
    for fd, ea in ra["folds"].items():
        eb = rb["folds"][fd]
        if ea is None:
            assert eb is None; continue
        assert np.array_equal(ea["t"], eb["t"]) and np.array_equal(ea["y"], eb["y"]), (rk, fd)
        assert set(ea["P"]) == set(eb["P"]), (rk, fd)
        for m in ea["P"]:
            fam = m.split("|")[0]
            upd(f"P:{fam}", np.max(np.abs(ea["P"][m] - eb["P"][m])))
    for m, cf in ra["coefs"].items():
        for fd, c in cf.items():
            upd(f"coef:{m}", np.max(np.abs(np.array(c["coef"]) - np.array(rb["coefs"][m][fd]["coef"]))))
    for m, pf in ra["perm"].items():
        for fd, (fi, gi) in pf.items():
            fi2, gi2 = rb["perm"][m][fd]
            upd(f"perm:{m}", max(abs(fi[k] - fi2[k]) for k in fi))
    for m, pl in ra["shuffle"].items():
        upd(f"shuffle:{m}", max(np.max(np.abs(x - y)) for x, y in zip(pl, rb["shuffle"][m])))
for k in a["hmm"]:
    upd("hmm:transmat", np.max(np.abs(np.array(a["hmm"][k]["transmat"]) - np.array(b["hmm"][k]["transmat"]))))
for k, v in sorted(worst.items()):
    print(f"{k:16s} max |stored - rerun| = {v:.3g}")
