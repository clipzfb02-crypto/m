"""T0b: numeric verification of regression formulas stated in 16_ECONOMETRICS/ECONOMETRICS.md (synthetic data only)."""
import warnings
import numpy as np
import statsmodels.api as sm
from scipy import stats
from sklearn.linear_model import Ridge, Lasso, LogisticRegression
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.stattools import durbin_watson
from statsmodels.regression.quantile_regression import QuantReg
import kbdata as K

warnings.filterwarnings("ignore")
rng = np.random.default_rng(16)
out = open(f"{K.OUT}/t0b_econ_checks.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")


n, p = 2000, 5
X = rng.standard_normal((n, p))
beta = np.array([0.5, -0.3, 0.0, 0.0, 0.2])
y = X @ beta + rng.standard_normal(n)
Xc = X - X.mean(0)
yc = y - y.mean()

# 1. OLS normal equations vs statsmodels
b_ne = np.linalg.solve(Xc.T @ Xc, Xc.T @ yc)
b_sm = sm.OLS(y, sm.add_constant(X)).fit().params[1:]
P(f"1. OLS normal equations vs statsmodels: max |diff| = {np.max(np.abs(b_ne - b_sm)):.2e}")

# 2. Ridge closed form (X'X + lam I)^-1 X'y vs sklearn (centred, no penalty on intercept)
lam = 50.0
b_r = np.linalg.solve(Xc.T @ Xc + lam * np.eye(p), Xc.T @ yc)
b_sk = Ridge(alpha=lam).fit(X, y).coef_
P(f"2. Ridge closed form vs sklearn Ridge(alpha={lam}): max |diff| = {np.max(np.abs(b_r - b_sk)):.2e}")
# shrinkage factors d^2/(d^2+lam) along principal axes
U, d, Vt = np.linalg.svd(Xc, full_matrices=False)
b_svd = Vt.T @ (d / (d ** 2 + lam) * (U.T @ yc))
P(f"   SVD form sum_j v_j d_j/(d_j^2+lam) u_j'y matches: max |diff| = {np.max(np.abs(b_svd - b_r)):.2e}; "
  f"shrink factors d^2/(d^2+lam) = {np.round(d ** 2 / (d ** 2 + lam), 4)}")

# 3. Lasso on an orthonormal design = soft thresholding of OLS (sklearn objective 1/(2n)||y-Xb||^2 + a||b||_1)
Q, _ = np.linalg.qr(rng.standard_normal((n, p)))
Xo = Q * np.sqrt(n)                       # X'X = n I
yo = Xo @ beta + rng.standard_normal(n)
yo = yo - yo.mean()
b_ols = Xo.T @ yo / n
a = 0.1
soft = np.sign(b_ols) * np.maximum(np.abs(b_ols) - a, 0)
b_l = Lasso(alpha=a, fit_intercept=False, tol=1e-12, max_iter=100000).fit(Xo, yo).coef_
P(f"3. Lasso (orthonormal, alpha={a}) vs soft-threshold(OLS, alpha): max |diff| = {np.max(np.abs(b_l - soft)):.2e}; "
  f"zeroed coefficients: {int(np.sum(b_l == 0))} of {p}")

# 4. VIF = 1/(1-R2_j); for two regressors with correlation rho, VIF = 1/(1-rho^2)
rho = 0.95
z1 = rng.standard_normal(20000)
z2 = rho * z1 + np.sqrt(1 - rho ** 2) * rng.standard_normal(20000)
Z = sm.add_constant(np.c_[z1, z2])
vif = variance_inflation_factor(Z, 1)
r = np.corrcoef(z1, z2)[0, 1]
P(f"4. VIF two regressors, sample rho={r:.4f}: statsmodels VIF = {vif:.3f}; 1/(1-rho^2) = {1 / (1 - r ** 2):.3f}; "
  f"SE inflation sqrt(VIF) = {np.sqrt(vif):.2f}")

# 5. Durbin-Watson ~ 2(1 - rho1) for AR(1) residuals
for ph in (0.0, 0.5, 0.9):
    e = np.empty(50000)
    e[0] = 0
    eps = rng.standard_normal(50000)
    for t in range(1, 50000):
        e[t] = ph * e[t - 1] + eps[t]
    r1 = np.corrcoef(e[1:], e[:-1])[0, 1]
    P(f"5. AR(1) phi={ph}: DW = {durbin_watson(e):.4f}; 2(1 - rho1) = {2 * (1 - r1):.4f}")

# 6. Breusch-Pagan LM = n R^2 of e^2 on X (Koenker studentised form, statsmodels default)
sig = np.exp(0.5 * X[:, 0])
yh = X @ beta + sig * rng.standard_normal(n)
m = sm.OLS(yh, sm.add_constant(X)).fit()
lm, lmp, _, _ = het_breuschpagan(m.resid, sm.add_constant(X))
aux = sm.OLS(m.resid ** 2, sm.add_constant(X)).fit()
P(f"6. Breusch-Pagan LM statsmodels = {lm:.3f} (p={lmp:.2e}); n*R2(aux) = {n * aux.rsquared:.3f}")

# 7. HAC (Newey-West Bartlett) SE of a mean vs statsmodels HAC on a constant-only regression
u = np.empty(5000)
u[0] = 0
for t in range(1, 5000):
    u[t] = 0.6 * u[t - 1] + rng.standard_normal()
se_mine = K.nw_se_mean(u, 10)
se_sm = sm.OLS(u, np.ones(len(u))).fit(cov_type="HAC", cov_kwds={"maxlags": 10, "use_correction": False}).bse[0]
P(f"7. Newey-West SE of mean (lag 10): mine {se_mine:.6f} vs statsmodels {se_sm:.6f}; iid SE {u.std() / np.sqrt(len(u)):.6f};"
  f" theory long-run SE for AR(1) 0.6: {np.sqrt(1 / (1 - 0.6) ** 2 / len(u)):.6f}")

# 8. Base-rate log loss and AUC of a useless model
for pb in (0.5, 0.52):
    P(f"8. base-rate log loss at p={pb}: {-(pb * np.log(pb) + (1 - pb) * np.log(1 - pb)):.5f} nats")
P("   IC -> R^2: corr 0.03 explains R^2 = 0.0009 (0.09%); corr 0.10 -> 1.0%")

# 9. HLN small-sample correction factor for DM with horizon h
for nn, h in ((3000, 1), (3000, 12), (500, 30)):
    f = np.sqrt((nn + 1 - 2 * h + h * (h - 1) / nn) / nn)
    P(f"9. HLN factor n={nn}, h={h}: {f:.4f}")

# 10. Quantile regression recovers mu + sigma*z_tau under heteroskedastic Gaussian noise; OLS cannot
x = rng.uniform(0.5, 2.0, 20000)
yq = 0.0 + x * rng.standard_normal(20000)          # sigma = x, mean 0
for tau in (0.1, 0.5, 0.9):
    q = QuantReg(yq, sm.add_constant(x)).fit(q=tau)
    P(f"10. tau={tau}: QR slope {q.params[1]:+.3f} vs theory z_tau = {stats.norm.ppf(tau):+.3f}; intercept {q.params[0]:+.3f}")

# 11. Granger-Newbold divergence: |t| grows with sqrt(T) for independent random walks
for T in (100, 1000, 10000):
    tt = []
    for _ in range(300):
        a_, b_ = np.cumsum(rng.standard_normal(T)), np.cumsum(rng.standard_normal(T))
        tt.append(abs(sm.OLS(a_, sm.add_constant(b_)).fit().tvalues[1]))
    P(f"11. spurious regression T={T}: median |t| = {np.median(tt):.2f}; median |t|/sqrt(T) = {np.median(tt) / np.sqrt(T):.3f}")
out.close()
