"""E15 model zoo (pre-registration A6). Fixed hyperparameters, nothing tuned."""
import warnings

import numpy as np
from numba import njit
from scipy.stats import multivariate_normal
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore", category=UserWarning)
PMIN, PMAX = 0.005, 0.995


def clipp(p):
    return np.clip(p, PMIN, PMAX)


class Prep:
    """Median imputation and standardisation with training statistics."""

    def fit(self, X):
        X = np.asarray(X, float)
        self.med = np.nanmedian(X, axis=0)
        self.med = np.where(np.isfinite(self.med), self.med, 0.0)
        Xi = np.where(np.isfinite(X), X, self.med)
        self.mu = Xi.mean(axis=0)
        self.sd = Xi.std(axis=0)
        self.sd = np.where(self.sd > 1e-12, self.sd, 1.0)
        return self

    def transform(self, X):
        X = np.asarray(X, float)
        Xi = np.where(np.isfinite(X), X, self.med)
        return (Xi - self.mu) / self.sd


def make(name, n_train):
    if name in ("LR", "LR15", "HMM", "HEUR1", "TREND"):
        return LogisticRegression(C=1.0, max_iter=2000)
    if name == "HEUR2":
        return LogisticRegression(C=1e4, max_iter=5000)
    if name == "TREE":
        return DecisionTreeClassifier(max_depth=3, min_samples_leaf=max(100, int(0.01 * n_train)), random_state=0)
    if name == "GBM":
        return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
                                              min_samples_leaf=200, l2_regularization=1.0, early_stopping=False,
                                              random_state=0)
    if name == "KNN":
        return KNeighborsClassifier(n_neighbors=200, weights="uniform", algorithm="brute", n_jobs=2)
    raise ValueError(name)


def fit_predict(name, Xtr, ytr, Xev, standardise=True, return_train=False):
    """Returns (p_eval, p_train or None, fitted objects)."""
    Xtr = np.asarray(Xtr, float)
    Xev = np.asarray(Xev, float)
    if len(np.unique(ytr)) < 2:
        p = np.full(len(Xev), float(np.mean(ytr)))
        return clipp(p), (clipp(np.full(len(Xtr), float(np.mean(ytr)))) if return_train else None), None
    pr = Prep().fit(Xtr)
    A = pr.transform(Xtr) if standardise else np.where(np.isfinite(Xtr), Xtr, pr.med)
    B = pr.transform(Xev) if standardise else np.where(np.isfinite(Xev), Xev, pr.med)
    if name == "KNN" and len(A) > 40000:
        A = A[-40000:]
        ytr_k = np.asarray(ytr)[-40000:]
    else:
        ytr_k = np.asarray(ytr)
    m = make(name, len(A))
    m.fit(A, ytr_k)
    p = clipp(m.predict_proba(B)[:, 1])
    pt = None
    if return_train:
        pt = clipp(m.predict_proba(A)[:, 1])
    return p, pt, (pr, m)


# ----------------------------------------------------------------------------------------------- spline (HEUR2)
def rcs_basis(x, knots):
    """Harrell restricted (natural) cubic spline basis: k knots -> k-1 columns (x plus k-2 nonlinear terms)."""
    x = np.asarray(x, float)
    k = len(knots)
    t = np.asarray(knots, float)
    cols = [x]
    norm = (t[-1] - t[0]) ** 2

    def pp(u):
        return np.maximum(u, 0) ** 3

    for j in range(k - 2):
        v = (pp(x - t[j]) - pp(x - t[k - 2]) * (t[k - 1] - t[j]) / (t[k - 1] - t[k - 2])
             + pp(x - t[k - 1]) * (t[k - 2] - t[j]) / (t[k - 1] - t[k - 2]))
        cols.append(v / norm)
    return np.column_stack(cols)


def heur2_design(log_d, lvr, side, knots):
    B = rcs_basis(log_d, knots)
    return np.column_stack([B, np.nan_to_num(lvr), side])


# ----------------------------------------------------------------------------------------------- HMM
def hmm_obs(c, h, l, tick):
    r = np.r_[0.0, np.diff(np.log(c))]
    rg = np.log(np.maximum(h - l, tick) / c)
    return np.column_stack([r, rg])


@njit(cache=True)
def _forward(logB, A, pi0):
    n, K = logB.shape
    out = np.zeros((n, K))
    a = pi0.copy()
    for t in range(n):
        pred = np.zeros(K)
        if t == 0:
            pred[:] = a
        else:
            for j in range(K):
                s = 0.0
                for i in range(K):
                    s += a[i] * A[i, j]
                pred[j] = s
        m = logB[t].max()
        tot = 0.0
        for j in range(K):
            pred[j] = pred[j] * np.exp(logB[t, j] - m)
            tot += pred[j]
        if tot <= 0 or not np.isfinite(tot):
            for j in range(K):
                pred[j] = 1.0 / K
            tot = 1.0
        for j in range(K):
            a[j] = pred[j] / tot
            out[t, j] = a[j]
    return out


def hmm_filtered(obs, train_end, start=1, K=3, seed=0):
    """Fit a K-state Gaussian HMM on obs[start:train_end] (standardised with those rows' statistics) and return the
    forward-FILTERED state probabilities for every bar (no smoothing: pi_t uses obs[0..t] only), states sorted by the
    mean of the standardised log range (low -> high volatility)."""
    from hmmlearn.hmm import GaussianHMM
    Xtr = obs[start:train_end]
    mu = Xtr.mean(axis=0)
    sd = Xtr.std(axis=0)
    sd[sd < 1e-12] = 1.0
    Z = (obs - mu) / sd
    Z = np.clip(Z, -10, 10)
    m = GaussianHMM(n_components=K, covariance_type="full", n_iter=100, tol=1e-3, random_state=seed)
    m.fit(Z[start:train_end])
    order = np.argsort(m.means_[:, 1])
    means = m.means_[order]
    covs = m.covars_[order]
    A = m.transmat_[np.ix_(order, order)]
    pi0 = m.startprob_[order]
    logB = np.column_stack([multivariate_normal(means[k], covs[k], allow_singular=True).logpdf(Z) for k in range(K)])
    P = _forward(logB, A.astype(np.float64), pi0.astype(np.float64))
    params = dict(mu=mu.tolist(), sd=sd.tolist(), means=means.tolist(), covs=covs.tolist(), transmat=A.tolist(),
                  startprob=pi0.tolist())
    return P, params
