"""K3 T0: mathematical / numerical fidelity checks of the Pine inference forms (PREREG.md T0)."""
import itertools
import json
import os
import sys
import time

import numpy as np
from hmmlearn.hmm import GaussianHMM
from scipy.special import expit, logsumexp
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.mixture import GaussianMixture
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k3lib as K  # noqa: E402

R = {}
rng = np.random.default_rng(42)

# ---------- 1. logistic: gradient / Hessian / Pine scalar evaluation ---------------------------------------------
n, p = 5000, 6
X = rng.standard_normal((n, p))
wt = np.array([0.8, -0.5, 0.3, 0.0, 0.2, -0.1])
y = (rng.random(n) < expit(0.2 + X @ wt)).astype(float)
Xb = np.column_stack([np.ones(n), X])


def L(w):
    z = Xb @ w
    return np.mean(np.logaddexp(0, z) - y * z)


w0 = rng.standard_normal(p + 1) * 0.3
pz = expit(Xb @ w0)
g = Xb.T @ (pz - y) / n
Hs = (Xb * (pz * (1 - pz))[:, None]).T @ Xb / n
eps = 1e-5
gfd = np.array([(L(w0 + eps * e) - L(w0 - eps * e)) / (2 * eps) for e in np.eye(p + 1)])
Hfd = np.array([[(L(w0 + eps * (ei + ej)) - L(w0 + eps * (ei - ej)) - L(w0 - eps * (ei - ej)) + L(w0 - eps * (ei + ej)))
                 / (4 * eps * eps) for ej in np.eye(p + 1)] for ei in np.eye(p + 1)])
m = LogisticRegression(C=1.0, max_iter=2000).fit(X, y)
coef, b0 = m.coef_[0], m.intercept_[0]
pine = []
for i in range(n):  # Pine-style scalar loop: z := b0; for j: z += w_j * x_j; p = 1/(1+exp(-z))
    z = b0
    for j in range(p):
        z += coef[j] * X[i, j]
    pine.append(1.0 / (1.0 + np.exp(-z)))
R["logistic"] = dict(grad_rel_err=float(np.max(np.abs(g - gfd)) / np.max(np.abs(g))),
                     hess_rel_err=float(np.max(np.abs(Hs - Hfd)) / np.max(np.abs(Hs))),
                     pine_vs_sklearn_maxabs=float(np.max(np.abs(np.array(pine) - m.predict_proba(X)[:, 1]))),
                     hess_min_eig=float(np.linalg.eigvalsh(Hs).min()))

# ---------- 2. tree export -----------------------------------------------------------------------------------------


def tree_to_code(tree, names, lang="py"):
    t = tree.tree_
    lines = []

    def rec(node, depth):
        ind = "    " * depth
        if t.children_left[node] == -1:
            v = t.value[node][0]
            pr = float(v[1] / v.sum())
            lines.append(f"{ind}{'return ' if lang == 'py' else ''}{pr!r}")
            return
        nm, thr = names[t.feature[node]], float(t.threshold[node])
        if lang == "py":
            lines.append(f"{ind}if {nm} <= {thr!r}:")
            rec(t.children_left[node], depth + 1)
            lines.append(f"{ind}else:")
            rec(t.children_right[node], depth + 1)
        else:
            lines.append(f"{ind}if {nm} <= {thr!r}")
            rec(t.children_left[node], depth + 1)
            lines.append(f"{ind}else")
            rec(t.children_right[node], depth + 1)
    rec(0, 1)
    return lines


names = [f"x{j}" for j in range(p)]
R["tree"] = {}
for depth in (3, 6):
    tr = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=50, random_state=0).fit(X, y)
    body = tree_to_code(tr, names, "py")
    src = f"def f({', '.join(names)}):\n" + "\n".join(body)
    ns = {}
    exec(src, ns)
    pr = np.array([ns["f"](*row) for row in X])
    mism = int(np.sum(np.abs(pr - tr.predict_proba(X)[:, 1]) > 0))
    pine_lines = tree_to_code(tr, names, "pine")
    R["tree"][f"depth{depth}"] = dict(mismatches=mism, leaves=int(tr.get_n_leaves()), py_lines=len(body),
                                      pine_lines=len(pine_lines))
    if depth == 3:
        open(os.path.join(K.OUT, "t0_tree_depth3.pine.txt"), "w").write(
            "f_tree(" + ", ".join(f"float {nm}" for nm in names) + ") =>\n" + "\n".join(pine_lines) + "\n")

# ---------- 3. HMM forward filter ---------------------------------------------------------------------------------


def emis_ll(Xo, mu, var):
    return -0.5 * (np.sum(np.log(2 * np.pi * var), axis=1)[None, :] +
                   np.sum((Xo[:, None, :] - mu[None]) ** 2 / var[None], axis=2))


def forward_scaled(pi, A, ll):
    T, Kk = ll.shape
    out = np.empty((T, Kk))
    loglik = 0.0
    a = pi * np.exp(ll[0])
    c = a.sum()
    loglik += np.log(c)
    out[0] = a / c
    for t in range(1, T):
        a = (out[t - 1] @ A) * np.exp(ll[t])
        c = a.sum()
        loglik += np.log(c)
        out[t] = a / c
    return out, loglik


R["hmm"] = {}
for Kk in (2, 3):
    T = 8
    pi = rng.dirichlet(np.ones(Kk))
    A = rng.dirichlet(np.ones(Kk) * 3, size=Kk)
    mu = rng.standard_normal((Kk, 2))
    var = rng.uniform(0.5, 2.0, (Kk, 2))
    Xo = rng.standard_normal((T, 2))
    ll = emis_ll(Xo, mu, var)
    filt, logL = forward_scaled(pi, A, ll)
    # brute force: P(s_t = k | x_1..t) by enumerating all paths of length t+1
    bf = np.zeros((T, Kk))
    for tt in range(T):
        tot = np.zeros(Kk)
        for path in itertools.product(range(Kk), repeat=tt + 1):
            lp = np.log(pi[path[0]]) + ll[0, path[0]]
            for u in range(1, tt + 1):
                lp += np.log(A[path[u - 1], path[u]]) + ll[u, path[u]]
            tot[path[-1]] += np.exp(lp)
        bf[tt] = tot / tot.sum()
    # likelihood vs hmmlearn
    hm = GaussianHMM(n_components=Kk, covariance_type="diag", init_params="", params="")
    hm.startprob_, hm.transmat_, hm.means_, hm.covars_ = pi, A, mu, var
    R["hmm"][f"K{Kk}"] = dict(filter_vs_bruteforce=float(np.max(np.abs(filt - bf))),
                              loglik_rel_err=float(abs(logL - hm.score(Xo)) / abs(hm.score(Xo))))
# underflow of the unscaled recursion on real NQ 1h-like data: use the T1 HMM inputs of NQL 1h
d = K.load("NQL_1h")
_, aux = K.features(d)
c, h_, l_ = aux["c"], aux["h"], aux["l"]
r = np.r_[0.0, np.diff(np.log(c))]
obs = np.column_stack([r, np.log(np.maximum(h_ - l_, 1e-12) / c)])[600:]
Z = (obs - obs[:5000].mean(0)) / obs[:5000].std(0)
hm = GaussianHMM(n_components=2, covariance_type="diag", n_iter=100, random_state=0).fit(Z[:5000])
cv = np.asarray(hm.covars_)
varr = np.array([np.diag(m_) for m_ in cv])
ll = emis_ll(Z, hm.means_, varr)
a = hm.startprob_ * np.exp(ll[0])
under = None
for t in range(1, len(Z)):
    a = (a @ hm.transmat_) * np.exp(ll[t])
    if np.all(a == 0):
        under = t
        break
filt, logL = forward_scaled(hm.startprob_, hm.transmat_, ll)
smooth = hm.predict_proba(Z)
R["hmm"]["real_NQL_1h"] = dict(unscaled_underflow_at_T=under, loglik_rel_err=float(abs(logL - hm.score(Z)) / abs(hm.score(Z))),
                               filtered_vs_smoothed_maxabs=float(np.max(np.abs(filt - smooth))),
                               filtered_vs_smoothed_meanabs=float(np.mean(np.abs(filt - smooth))),
                               share_rows_absdiff_gt_0_2=float(np.mean(np.abs(filt[:, 0] - smooth[:, 0]) > 0.2)),
                               hard_label_disagreement=float(np.mean(filt.argmax(1) != smooth.argmax(1))),
                               n=len(Z))

# ---------- 4. GMM responsibilities and PCA projection ------------------------------------------------------------
Xg = np.vstack([rng.multivariate_normal([0, 0, 0], np.eye(3), 1500),
                rng.multivariate_normal([2, -1, 0.5], np.diag([0.5, 2, 1]), 1500)])
gm = GaussianMixture(3, covariance_type="full", random_state=0).fit(Xg)
lp = []
for k in range(3):
    S = gm.covariances_[k]
    Si = np.linalg.inv(S)
    dlt = Xg - gm.means_[k]
    lp.append(np.log(gm.weights_[k]) - 0.5 * (3 * np.log(2 * np.pi) + np.linalg.slogdet(S)[1] +
                                                np.einsum("ij,jk,ik->i", dlt, Si, dlt)))
lp = np.array(lp).T
resp = np.exp(lp - logsumexp(lp, axis=1, keepdims=True))
pc = PCA(3).fit(Xg)
proj = (Xg - pc.mean_) @ pc.components_.T
R["gmm_pca"] = dict(gmm_resp_maxabs=float(np.max(np.abs(resp - gm.predict_proba(Xg)))),
                    pca_proj_maxabs=float(np.max(np.abs(proj - pc.transform(Xg)))))

# ---------- 5. naive Bayes double counting -------------------------------------------------------------------------
nn = 200000
x = rng.standard_normal(nn)
yy = (rng.random(nn) < expit(1.0 * x)).astype(int)
half = nn // 2


def calib_slope(yv, pv):
    zz = np.log(K.clipp(pv) / (1 - K.clipp(pv)))
    mm = LogisticRegression(C=1e6).fit(zz[:, None], yv)
    return float(mm.coef_[0, 0])


nb1 = GaussianNB().fit(x[:half, None], yy[:half])
nb2 = GaussianNB().fit(np.column_stack([x, x])[:half], yy[:half])
p1 = nb1.predict_proba(x[half:, None])[:, 1]
p2 = nb2.predict_proba(np.column_stack([x, x])[half:])[:, 1]
lo1 = np.log(p1 / (1 - p1))
lo2 = np.log(p2 / (1 - p2))
sl = np.polyfit(lo1, lo2, 1)[0]
R["naive_bayes"] = dict(logodds_ratio_dup_vs_single=float(sl), calib_slope_single=calib_slope(yy[half:], p1),
                        calib_slope_dup=calib_slope(yy[half:], p2),
                        ll_single=K.logloss(yy[half:], p1), ll_dup=K.logloss(yy[half:], p2))

# ---------- 6. online SGD logistic with a delayed-label FIFO: Pine form vs numpy ----------------------------------
T_, F_, Hd = 3000, 5, 20
Xs = rng.standard_normal((T_, F_))
ys = (rng.random(T_) < expit(Xs @ np.array([0.5, -0.3, 0.2, 0, 0.1]))).astype(float)
eta0, lam = 0.05, 1e-4
# Pine form: scalar arrays, queue of pending rows, AdaGrad
w = [0.0] * (F_ + 1)
G = [1.0] * (F_ + 1)
qx, qy = [], []
pp = []
for t in range(T_):
    # resolve the row decided H bars ago (its label became known at the close of bar t)
    if len(qx) == Hd:
        xo = qx.pop(0)
        yo = qy.pop(0)
        z = w[0]
        for j in range(F_):
            z += w[j + 1] * xo[j]
        e = 1.0 / (1.0 + np.exp(-z)) - yo
        for j in range(F_ + 1):
            gj = e * (1.0 if j == 0 else xo[j - 1]) + lam * w[j]
            G[j] += gj * gj
            w[j] -= eta0 / np.sqrt(G[j]) * gj
    z = w[0]
    for j in range(F_):
        z += w[j + 1] * Xs[t, j]
    pp.append(1.0 / (1.0 + np.exp(-z)))
    qx.append(list(Xs[t]))
    qy.append(ys[t])
# vectorised reference
wv = np.zeros(F_ + 1)
Gv = np.ones(F_ + 1)
pv = np.empty(T_)
Xbv = np.column_stack([np.ones(T_), Xs])
for t in range(T_):
    if t >= Hd:
        xo = Xbv[t - Hd]
        e = expit(xo @ wv) - ys[t - Hd]
        gv = e * xo + lam * wv
        Gv += gv * gv
        wv -= eta0 / np.sqrt(Gv) * gv
    pv[t] = expit(Xbv[t] @ wv)
R["sgd_delayed"] = dict(pine_vs_numpy_maxabs=float(np.max(np.abs(np.array(pp) - pv))))

# ---------- 7. power: minimum detectable effects for validation --------------------------------------------------


def auc_se(a, n1, n0):  # Hanley & McNeil 1982
    q1, q2 = a / (2 - a), 2 * a * a / (1 + a)
    return np.sqrt((a * (1 - a) + (n1 - 1) * (q1 - a * a) + (n0 - 1) * (q2 - a * a)) / (n1 * n0))


pw = {}
for neff in (250, 1000, 4000, 16000):
    se = auc_se(0.5, neff / 2, neff / 2)
    pw[str(neff)] = dict(auc_se_at_0p5=float(se), mde_auc_80pct_power=float(0.5 + 2.8 * se))
# simulation check of the AUC SE under iid at n = 1000
sims = []
for _ in range(2000):
    yv = rng.integers(0, 2, 1000)
    sims.append(K.auc(yv, rng.random(1000)))
pw["sim_sd_auc_null_n1000"] = float(np.std(sims))
pw["hanley_mcneil_se_n1000"] = float(auc_se(0.5, 500, 500))
R["power"] = pw

json.dump(R, open(os.path.join(K.OUT, "t0_math.json"), "w"), indent=1)
print(json.dumps(R, indent=1))
