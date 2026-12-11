"""K3 T3: fit the prototype parameters on the first 70% of NQ 1h, write the five Pine v6 prototypes from templates
(constants inserted by code, no hand transcription) and the independent Python reference series (PREREG.md T3)."""
import json
import os

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

HERE = os.path.dirname(os.path.abspath(__file__))
PINE = os.path.join(HERE, "pine")
OUT = os.path.join(HERE, "out")
CSV = ("/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/amt_data/cme/NQ/"
       "NQ_1h_20250321_20260415.csv")
H = 10
MINTICK = 0.25

d = pd.read_csv(CSV)
o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
n = len(d)
hh = pd.Series(h).rolling(20).max().to_numpy()
ll = pd.Series(l).rolling(20).min().to_numpy()
rng = hh - ll
c20 = pd.Series(c).shift(20).to_numpy()
sma50 = pd.Series(c).rolling(50).mean().to_numpy()
F = np.column_stack([(c - c20) / rng, (c - sma50) / rng, (h - l) / rng, (c - ll) / rng - 0.5])
valid = np.isfinite(F).all(1)
fut = np.r_[c[H:], np.full(H, np.nan)]
y = (fut > c).astype(float)
T0 = int(np.floor(0.7 * n))
tr = valid & (np.arange(n) + H < T0)
mu, sd = F[tr].mean(0), F[tr].std(0)
lr = LogisticRegression(C=1.0, max_iter=2000).fit((F[tr] - mu) / sd, y[tr])
w, b = lr.coef_[0], lr.intercept_[0]
tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=200, random_state=0).fit(F[tr], y[tr])
# HMM inputs
r = np.r_[np.nan, np.log(c[1:] / c[:-1])]
g = np.log(np.maximum(h - l, MINTICK) / c)
okh = np.isfinite(r)
trh = okh & (np.arange(n) < T0)
mr, sr, mg, sg = r[trh].mean(), r[trh].std(), g[trh].mean(), g[trh].std()
Z = np.column_stack([(r - mr) / sr, (g - mg) / sg])
hm = GaussianHMM(n_components=2, covariance_type="diag", n_iter=200, random_state=0).fit(Z[trh])
cv = np.asarray(hm.covars_)
var = np.array([np.diag(m) for m in cv])
hi = int(np.argmax(var[:, 0]))
P = dict(H=H, T0=T0, mu=mu.tolist(), sd=sd.tolist(), w=w.tolist(), b=float(b),
         hmm=dict(pi=hm.startprob_.tolist(), A=hm.transmat_.tolist(), means=hm.means_.tolist(), var=var.tolist(),
                  hi=hi, mr=mr, sr=sr, mg=mg, sg=sg))
json.dump(P, open(os.path.join(OUT, "t3_params.json"), "w"), indent=1)

R = lambda x: repr(float(x))  # noqa: E731
FEAT = """H = {H}
hh = ta.highest(high, 20)
ll = ta.lowest(low, 20)
rng = hh - ll
f1 = (close - close[20]) / rng
f2 = (close - ta.sma(close, 50)) / rng
f3 = (high - low) / rng
f4 = (close - ll) / rng - 0.5
""".format(H=H)
STD = "\n".join(f"mu{j + 1} = {R(mu[j])}\nsd{j + 1} = {R(sd[j])}" for j in range(4))

# 1. fixed-coefficient logistic ------------------------------------------------------------------------------------
logit = f"""//@version=6
indicator("K3 proto: fixed-coefficient logistic", overlay = false)
// Research prototype (not production). Coefficients fitted offline on the first 70% of NQ 1h and frozen.
{FEAT}{STD}
float p = na
if not na(f1) and not na(f2) and not na(f3) and not na(f4)
    float z = {R(b)}
    z += {R(w[0])} * (f1 - mu1) / sd1
    z += {R(w[1])} * (f2 - mu2) / sd2
    z += {R(w[2])} * (f3 - mu3) / sd3
    z += {R(w[3])} * (f4 - mu4) / sd4
    p := 1.0 / (1.0 + math.exp(-z))
plot(p, "p_logit")
"""
# 2. tree as nested ifs --------------------------------------------------------------------------------------------
t_ = tree.tree_
lines = []


def rec(node, depth):
    ind = "    " * depth
    if t_.children_left[node] == -1:
        v = t_.value[node][0]
        lines.append(f"{ind}p := {R(v[1] / v.sum())}")
        return
    lines.append(f"{ind}if x{t_.feature[node] + 1} <= {R(t_.threshold[node])}")
    rec(t_.children_left[node], depth + 1)
    lines.append(f"{ind}else")
    rec(t_.children_right[node], depth + 1)


rec(0, 1)
treep = f"""//@version=6
indicator("K3 proto: depth-3 tree as nested ifs", overlay = false)
// Research prototype (not production). Generated from a fitted sklearn tree by t3_build.py.
{FEAT}
f_tree(float x1, float x2, float x3, float x4) =>
    float p = na
{chr(10).join(lines)}
    p
float pt = na
if not na(f1) and not na(f2) and not na(f3) and not na(f4)
    pt := f_tree(f1, f2, f3, f4)
plot(pt, "p_tree")
"""
# 3. kNN over a ring buffer with delayed labels ---------------------------------------------------------------------
knn = f"""//@version=6
indicator("K3 proto: kNN over a bounded buffer", overlay = false)
// Research prototype (not production). Rows enter the buffer only when their H-bar label is known.
{FEAT}{STD}
B = input.int(250, "Buffer size B", minval = 20, maxval = 20000)
K = math.round(math.sqrt(B))
f1H = f1[H]
f2H = f2[H]
f3H = f3[H]
f4H = f4[H]
cH = close[H]
var array<float> b1 = array.new<float>()
var array<float> b2 = array.new<float>()
var array<float> b3 = array.new<float>()
var array<float> b4 = array.new<float>()
var array<float> bl = array.new<float>()
if not na(f1H) and not na(f2H) and not na(f3H) and not na(f4H) and not na(cH)
    b1.push(f1H)
    b2.push(f2H)
    b3.push(f3H)
    b4.push(f4H)
    bl.push(close > cH ? 1.0 : 0.0)
    if bl.size() > B
        b1.shift()
        b2.shift()
        b3.shift()
        b4.shift()
        bl.shift()
float p = na
int nb = bl.size()
if not na(f1) and not na(f2) and not na(f3) and not na(f4) and nb >= K and nb > 0
    dist = array.new<float>(nb, 0.0)
    for i = 0 to nb - 1
        float e1 = (b1.get(i) - f1) / sd1
        float e2 = (b2.get(i) - f2) / sd2
        float e3 = (b3.get(i) - f3) / sd3
        float e4 = (b4.get(i) - f4) / sd4
        dist.set(i, e1 * e1 + e2 * e2 + e3 * e3 + e4 * e4)
    idx = dist.sort_indices(order.ascending)
    float s = 0.0
    for j = 0 to K - 1
        s += bl.get(idx.get(j))
    p := (s + 1.0) / (K + 2.0)
plot(p, "p_knn")
"""
# 4. online SGD logistic (AdaGrad) with delayed labels ---------------------------------------------------------------
sgd = f"""//@version=6
indicator("K3 proto: online logistic (AdaGrad) with delayed labels", overlay = false)
// Research prototype (not production). Learns on the chart: each row updates the weights H bars later.
{FEAT}{STD}
ETA = 0.05
LAM = 0.0001
f1H = f1[H]
f2H = f2[H]
f3H = f3[H]
f4H = f4[H]
cH = close[H]
var array<float> w = array.from(0.0, 0.0, 0.0, 0.0, 0.0)
var array<float> G = array.from(1.0, 1.0, 1.0, 1.0, 1.0)
if not na(f1H) and not na(f2H) and not na(f3H) and not na(f4H) and not na(cH)
    float yv = close > cH ? 1.0 : 0.0
    xo = array.from(1.0, (f1H - mu1) / sd1, (f2H - mu2) / sd2, (f3H - mu3) / sd3, (f4H - mu4) / sd4)
    float zo = 0.0
    for j = 0 to 4
        zo += w.get(j) * xo.get(j)
    float e = 1.0 / (1.0 + math.exp(-zo)) - yv
    for j = 0 to 4
        float gj = e * xo.get(j) + LAM * w.get(j)
        G.set(j, G.get(j) + gj * gj)
        w.set(j, w.get(j) - ETA / math.sqrt(G.get(j)) * gj)
float p = na
if not na(f1) and not na(f2) and not na(f3) and not na(f4)
    xc = array.from(1.0, (f1 - mu1) / sd1, (f2 - mu2) / sd2, (f3 - mu3) / sd3, (f4 - mu4) / sd4)
    float z = 0.0
    for j = 0 to 4
        z += w.get(j) * xc.get(j)
    p := 1.0 / (1.0 + math.exp(-z))
plot(p, "p_sgd")
plot(w.get(1), "w1")
"""
# 5. HMM forward filter with fixed parameters ------------------------------------------------------------------------
hp = P["hmm"]
hmm = f"""//@version=6
indicator("K3 proto: 2-state Gaussian HMM forward filter (fixed parameters)", overlay = false)
// Research prototype (not production). Parameters fitted offline (hmmlearn) on the first 70% of NQ 1h.
// Forward (filtered) probabilities only: P(state | bars up to now). No smoothing, so no look-ahead.
PI0 = {R(hp['pi'][0])}
PI1 = {R(hp['pi'][1])}
A00 = {R(hp['A'][0][0])}
A01 = {R(hp['A'][0][1])}
A10 = {R(hp['A'][1][0])}
A11 = {R(hp['A'][1][1])}
M00 = {R(hp['means'][0][0])}
M01 = {R(hp['means'][0][1])}
M10 = {R(hp['means'][1][0])}
M11 = {R(hp['means'][1][1])}
V00 = {R(hp['var'][0][0])}
V01 = {R(hp['var'][0][1])}
V10 = {R(hp['var'][1][0])}
V11 = {R(hp['var'][1][1])}
MR = {R(hp['mr'])}
SR = {R(hp['sr'])}
MG = {R(hp['mg'])}
SG = {R(hp['sg'])}
HI = {hi}
r = math.log(close / close[1])
o1 = (r - MR) / SR
o2 = (math.log(math.max(high - low, syminfo.mintick) / close) - MG) / SG
f_ll(float x1, float x2, float m1, float m2, float v1, float v2) =>
    -0.5 * (math.log(2.0 * math.pi * v1) + math.log(2.0 * math.pi * v2) + (x1 - m1) * (x1 - m1) / v1 + (x2 - m2) * (x2 - m2) / v2)
var float a0 = na
var float a1 = na
if not na(o1) and not na(o2)
    float l0 = f_ll(o1, o2, M00, M01, V00, V01)
    float l1 = f_ll(o1, o2, M10, M11, V10, V11)
    float mx = math.max(l0, l1)
    float e0 = math.exp(l0 - mx)
    float e1 = math.exp(l1 - mx)
    float q0 = na(a0) ? PI0 : a0 * A00 + a1 * A10
    float q1 = na(a0) ? PI1 : a0 * A01 + a1 * A11
    float s = q0 * e0 + q1 * e1
    a0 := q0 * e0 / s
    a1 := q1 * e1 / s
plot(HI == 0 ? a0 : a1, "p_highvol")
"""
os.makedirs(PINE, exist_ok=True)
for nm, src in (("k3_logit", logit), ("k3_tree", treep), ("k3_knn", knn), ("k3_sgd", sgd), ("k3_hmm", hmm)):
    open(os.path.join(PINE, nm + ".pine"), "w").write(src)

# ---------------- independent Python references --------------------------------------------------------------------
ref = {}
ref["p_logit"] = np.where(valid, lr.predict_proba(np.nan_to_num((F - mu) / sd))[:, 1], np.nan)
ref["p_tree"] = np.where(valid, tree.predict_proba(np.nan_to_num(F))[:, 1], np.nan)
yl = np.full(n, np.nan)  # label of row t-H, known at t
yl[H:] = (c[H:] > c[:-H]).astype(float)


def knn_ref(B):
    K = int(np.floor(np.sqrt(B) + 0.5))
    buf = []
    out = np.full(n, np.nan)
    for t in range(n):
        if t >= H and valid[t - H]:
            buf.append((F[t - H], yl[t]))
            if len(buf) > B:
                buf.pop(0)
        if valid[t] and len(buf) >= K and len(buf) > 0:
            X = np.array([q[0] for q in buf])
            Y = np.array([q[1] for q in buf])
            D = (((X - F[t]) / sd) ** 2).sum(1)
            idx = np.argsort(D, kind="stable")[:K]
            out[t] = (Y[idx].sum() + 1.0) / (K + 2.0)
    return out


for B in (250, 1000, 4000):
    ref[f"p_knn_B{B}"] = knn_ref(B)
wv = np.zeros(5)
Gv = np.ones(5)
ps = np.full(n, np.nan)
w1 = np.full(n, np.nan)
for t in range(n):
    if t >= H and valid[t - H]:
        xo = np.r_[1.0, (F[t - H] - mu) / sd]
        e = 1.0 / (1.0 + np.exp(-(xo @ wv))) - yl[t]
        gv = e * xo + 1e-4 * wv
        Gv += gv * gv
        wv -= 0.05 / np.sqrt(Gv) * gv
    if valid[t]:
        xc = np.r_[1.0, (F[t] - mu) / sd]
        ps[t] = 1.0 / (1.0 + np.exp(-(xc @ wv)))
    w1[t] = wv[1]
ref["p_sgd"] = ps
ref["w1"] = w1
# HMM forward (log-space, scipy-free reference)
lls = -0.5 * (np.log(2 * np.pi * var).sum(1)[None, :] + (((Z[:, None, :] - hm.means_[None]) ** 2) / var[None]).sum(2))
a = None
ph = np.full(n, np.nan)
for t in range(n):
    if not np.all(np.isfinite(Z[t])):
        continue
    la = lls[t] - lls[t].max()
    q = hm.startprob_ if a is None else a @ hm.transmat_
    a = q * np.exp(la)
    a = a / a.sum()
    ph[t] = a[hi]
ref["p_highvol"] = ph
ref["p_highvol_smoothed_hmmlearn"] = np.where(okh, hm.predict_proba(np.nan_to_num(Z))[:, hi], np.nan)
pd.DataFrame(ref).to_csv(os.path.join(OUT, "t3_reference.csv"), index=False)
print("written; tree leaves", tree.get_n_leaves(), "T0", T0, "hmm hi", hi, "var", var.tolist())
