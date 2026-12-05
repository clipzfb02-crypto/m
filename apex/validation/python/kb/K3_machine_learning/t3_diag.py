"""K3 T3 diagnostic (declared after verification run 1; see the report's deviations section).
Attributes the SGD and HMM parity residuals. Runs the unmodified prototypes with debug plots of their inputs appended,
then re-runs the Python reference recursion on the *Pine-computed* inputs. If parity then drops to ~1e-15, the residual
comes from input arithmetic (rolling-sum SMA, log/exp evaluation), not from the learner or filter logic.
Usage: python -I t3_diag.py (after t3_build.py and t3_verify.py)."""
import json
import os
import subprocess

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PINE = os.path.join(HERE, "pine")
OUT = os.path.join(HERE, "out")
WORK = os.path.join(OUT, "t3_work")
HARN = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/pine_harness"
P = json.load(open(os.path.join(OUT, "t3_params.json")))
ref = pd.read_csv(os.path.join(OUT, "t3_reference.csv"))
full = os.path.join(WORK, "candles_full.json")
cd = json.load(open(full))
c = np.array([q["close"] for q in cd])
h = np.array([q["high"] for q in cd])
lo = np.array([q["low"] for q in cd])
n = len(c)


def run(src, tag):
    sp = os.path.join(WORK, f"diag_{tag}.pine")
    open(sp, "w").write(src)
    op = os.path.join(WORK, f"diag_{tag}.out.json")
    subprocess.run(["node", os.path.join(HARN, "run_pinets.mjs"), sp, full, op], check=True, capture_output=True,
                   cwd=HARN)
    o = json.load(open(op))
    return {k: np.array([np.nan if v is None else v for v in vals], float) for k, vals in o.items()
            if not k.startswith("__")}


res = {}
# ---- features: Pine vs numpy ------------------------------------------------------------------------------------
src = open(os.path.join(PINE, "k3_sgd.pine")).read() + '\nplot(f1, "d_f1")\nplot(f2, "d_f2")\nplot(f3, "d_f3")\nplot(f4, "d_f4")\n'
o = run(src, "sgd")
H = P["H"]
hh = pd.Series(h).rolling(20).max().to_numpy()
ll = pd.Series(lo).rolling(20).min().to_numpy()
rng = hh - ll
Fnp = np.column_stack([(c - pd.Series(c).shift(20).to_numpy()) / rng,
                       (c - pd.Series(c).rolling(50).mean().to_numpy()) / rng, (h - lo) / rng, (c - ll) / rng - 0.5])
Fpi = np.column_stack([o[f"d_f{j}"] for j in range(1, 5)])
m = np.isfinite(Fnp).all(1) & np.isfinite(Fpi).all(1)
res["feature_maxabs_by_col"] = np.nanmax(np.abs(Fnp[m] - Fpi[m]), 0).tolist()
# re-run the reference AdaGrad recursion on the Pine features
mu, sd = np.array(P["mu"]), np.array(P["sd"])
valid = np.isfinite(Fpi).all(1)
wv, Gv = np.zeros(5), np.ones(5)
ps = np.full(n, np.nan)
for t in range(n):
    if t >= H and valid[t - H]:
        xo = np.r_[1.0, (Fpi[t - H] - mu) / sd]
        yv = 1.0 if c[t] > c[t - H] else 0.0
        e = 1.0 / (1.0 + np.exp(-(xo @ wv))) - yv
        gv = e * xo + 1e-4 * wv
        Gv += gv * gv
        wv -= 0.05 / np.sqrt(Gv) * gv
    if valid[t]:
        ps[t] = 1.0 / (1.0 + np.exp(-(np.r_[1.0, (Fpi[t] - mu) / sd] @ wv)))
mm = np.isfinite(ps) & np.isfinite(o["p_sgd"])
res["sgd_on_pine_features_maxabs"] = float(np.max(np.abs(ps[mm] - o["p_sgd"][mm])))
res["sgd_on_numpy_features_maxabs"] = float(np.nanmax(np.abs(ref["p_sgd"].to_numpy() - o["p_sgd"])))
# ---- HMM: inputs and recursion --------------------------------------------------------------------------------------
src = open(os.path.join(PINE, "k3_hmm.pine")).read() + '\nplot(o1, "d_o1")\nplot(o2, "d_o2")\n'
o = run(src, "hmm")
hp = P["hmm"]
r = np.r_[np.nan, np.log(c[1:] / c[:-1])]
g = np.log(np.maximum(h - lo, 0.25) / c)
Znp = np.column_stack([(r - hp["mr"]) / hp["sr"], (g - hp["mg"]) / hp["sg"]])
Zpi = np.column_stack([o["d_o1"], o["d_o2"]])
k = np.isfinite(Znp).all(1) & np.isfinite(Zpi).all(1)
res["hmm_input_maxabs"] = np.max(np.abs(Znp[k] - Zpi[k]), 0).tolist()
mean, var, A, pi = np.array(hp["means"]), np.array(hp["var"]), np.array(hp["A"]), np.array(hp["pi"])


def fwd(Z):
    a = None
    out = np.full(n, np.nan)
    for t in range(n):
        if not np.all(np.isfinite(Z[t])):
            continue
        l_ = [-0.5 * (np.log(2 * np.pi * var[s, 0]) + np.log(2 * np.pi * var[s, 1]) + (Z[t, 0] - mean[s, 0]) ** 2 / var[s, 0]
                      + (Z[t, 1] - mean[s, 1]) ** 2 / var[s, 1]) for s in (0, 1)]
        mx = max(l_)
        e0, e1 = np.exp(l_[0] - mx), np.exp(l_[1] - mx)
        q0 = pi[0] if a is None else a[0] * A[0, 0] + a[1] * A[1, 0]
        q1 = pi[1] if a is None else a[0] * A[0, 1] + a[1] * A[1, 1]
        s_ = q0 * e0 + q1 * e1
        a = (q0 * e0 / s_, q1 * e1 / s_)
        out[t] = a[hp["hi"]]
    return out


ph_pine_in = fwd(Zpi)
mm = np.isfinite(ph_pine_in) & np.isfinite(o["p_highvol"])
res["hmm_on_pine_inputs_maxabs"] = float(np.max(np.abs(ph_pine_in[mm] - o["p_highvol"][mm])))
res["hmm_on_numpy_inputs_maxabs"] = float(np.nanmax(np.abs(ref["p_highvol"].to_numpy() - o["p_highvol"])))
pr = ref["p_highvol"].to_numpy()
res["hmm_ref_min_value"] = float(np.nanmin(pr))
res["hmm_share_ref_below_1e-3"] = float(np.nanmean(pr < 1e-3))
json.dump(res, open(os.path.join(OUT, "t3_diag.json"), "w"), indent=1)
print(json.dumps(res, indent=1))

# ---- emulate PineTS 0.13.1 semantics: floats written by ':=', '+=', array.set() and user-function returns are rounded
# to 10 decimals (probe out/t3_work/probe_round.pine: a declaration keeps full precision, := and += round). The exact
# set of rounding points was identified by an exhaustive on/off search over the candidate write sites (scratchpad
# k3_emul_probe*.py); the combination below is the one that reproduces PineTS exactly. -----------------------------------
R10 = lambda x: float(np.round(x, 10))  # noqa: E731
o = run(open(os.path.join(PINE, "k3_sgd.pine")).read(), "sgd_plain")
wv, Gv = np.zeros(5), np.ones(5)
ps = np.full(n, np.nan)
for t in range(n):
    if t >= H and valid[t - H]:
        xo = np.r_[1.0, (Fpi[t - H] - mu) / sd]
        yv = 1.0 if c[t] > c[t - H] else 0.0
        zo = 0.0
        for j in range(5):
            zo = R10(zo + wv[j] * xo[j])
        e = 1.0 / (1.0 + np.exp(-zo)) - yv
        for j in range(5):
            gj = e * xo[j] + 1e-4 * wv[j]
            Gv[j] = R10(Gv[j] + gj * gj)  # array.set rounds
            wv[j] = R10(wv[j] - 0.05 / np.sqrt(Gv[j]) * gj)  # array.set rounds
    if valid[t]:
        xc = np.r_[1.0, (Fpi[t] - mu) / sd]
        z = 0.0
        for j in range(5):
            z = R10(z + wv[j] * xc[j])
        ps[t] = R10(1.0 / (1.0 + np.exp(-z)))
mm = np.isfinite(ps) & np.isfinite(o["p_sgd"])
res["sgd_emulated_rounding_maxabs"] = float(np.max(np.abs(ps[mm] - o["p_sgd"][mm])))


def fwd_r(Z):
    a = None
    out = np.full(n, np.nan)
    for t in range(n):
        if not np.all(np.isfinite(Z[t])):
            continue
        l_ = [R10(-0.5 * (np.log(2 * np.pi * var[s, 0]) + np.log(2 * np.pi * var[s, 1]) + (Z[t, 0] - mean[s, 0]) *
                          (Z[t, 0] - mean[s, 0]) / var[s, 0] + (Z[t, 1] - mean[s, 1]) * (Z[t, 1] - mean[s, 1]) / var[s, 1]))
              for s in (0, 1)]  # f_ll() return value rounds
        mx = max(l_)
        e0, e1 = np.exp(l_[0] - mx), np.exp(l_[1] - mx)
        q0 = pi[0] if a is None else a[0] * A[0, 0] + a[1] * A[1, 0]
        q1 = pi[1] if a is None else a[0] * A[0, 1] + a[1] * A[1, 1]
        s_ = q0 * e0 + q1 * e1
        a = (R10(q0 * e0 / s_), R10(q1 * e1 / s_))  # a0 := / a1 := round
        out[t] = a[hp["hi"]]
    return out


o = run(open(os.path.join(PINE, "k3_hmm.pine")).read(), "hmm_plain")
phr = fwd_r(Zpi)
mm = np.isfinite(phr) & np.isfinite(o["p_highvol"])
res["hmm_emulated_rounding_maxabs"] = float(np.max(np.abs(phr[mm] - o["p_highvol"][mm])))
res["hmm_emulated_vs_fullprecision_maxabs"] = float(np.nanmax(np.abs(phr - ref["p_highvol"].to_numpy())))
json.dump(res, open(os.path.join(OUT, "t3_diag.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if "emulated" in k}, indent=1))
