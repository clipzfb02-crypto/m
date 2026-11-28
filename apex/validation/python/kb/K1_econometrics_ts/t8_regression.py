"""T8: predictive regression suite with diagnostics (OLS/WLS/Huber/ridge/lasso/EN/logistic/quantile)."""
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan, het_white, acorr_ljungbox
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson
from statsmodels.regression.quantile_regression import QuantReg
from sklearn.linear_model import RidgeCV, LassoCV, ElasticNetCV, HuberRegressor, LogisticRegression
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, log_loss
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t8_regression.txt", "w")
H = 12


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def features(d):
    c = d["close"]
    lc = np.log(c)
    r = lc.diff()
    sig = np.sqrt((r ** 2).ewm(alpha=0.06, adjust=False).mean())     # EWMA sigma, lambda = 0.94
    atr14 = K.wilder_atr(d, 14)
    atr100 = K.wilder_atr(d, 100)
    f = pd.DataFrame(index=d.index)
    f["ret1"] = r / sig
    f["ret6"] = (lc - lc.shift(6)) / (sig * np.sqrt(6))
    f["ret24"] = (lc - lc.shift(24)) / (sig * np.sqrt(24))
    L = 20
    t_ = np.arange(L) - (L - 1) / 2
    w = t_ / np.sum(t_ ** 2)
    # rolling OLS slope of log close on time, window L (exact; convolution form of the rolling dot product)
    sl = np.full(len(lc), np.nan)
    sl[L - 1:] = np.convolve(lc.values, w[::-1], mode="valid")
    f["slope20"] = pd.Series(sl, index=lc.index) / sig
    f["roc20"] = (lc - lc.shift(20)) / sig / 20
    ema = lc.ewm(span=20, adjust=False).mean()
    f["emaslope20"] = (ema - ema.shift(1)) / sig
    path = r.abs().rolling(20).sum()
    f["er20"] = (lc - lc.shift(20)).abs() / path
    f["dist_hi20"] = (d["high"].rolling(20).max() - c) / atr14
    f["dist_lo20"] = (c - d["low"].rolling(20).min()) / atr14
    f["log_atr_ratio"] = np.log(atr14 / atr100)
    f["log_sig"] = np.log(sig)
    hr = K.ny_time(d.index).hour if True else None
    f["hr_sin"] = np.sin(2 * np.pi * hr / 24)
    f["hr_cos"] = np.cos(2 * np.pi * hr / 24)
    fwd = lc.shift(-H) - lc
    return f, fwd, fwd / sig, sig, r


rows, qrows, drows = [], [], []
for s in K.SYM_1H:
    d = K.load_1h(s)
    f, fwd, y, sig, r = features(d)
    df = pd.concat([f, fwd.rename("fwd"), y.rename("y"), sig.rename("sig")], axis=1).dropna()
    n = len(df)
    ntr = int(0.6 * n)
    tr = df.iloc[: ntr - H]          # purge H bars between train and test
    te = df.iloc[ntr:]
    cols = list(f.columns)
    Xtr, Xte = tr[cols].values, te[cols].values
    ytr, yte = tr["y"].values, te["y"].values
    # in-sample OLS diagnostics
    Xc = sm.add_constant(Xtr)
    ols = sm.OLS(ytr, Xc).fit()
    hac = sm.OLS(ytr, Xc).fit(cov_type="HAC", cov_kwds={"maxlags": H})
    bp = het_breuschpagan(ols.resid, Xc)
    try:
        wh = het_white(ols.resid, Xc)
        wh_p = wh[1]
    except Exception:
        wh_p = np.nan
    vif = {c: variance_inflation_factor(Xc, i + 1) for i, c in enumerate(cols)}
    dw = durbin_watson(ols.resid)
    lb = acorr_ljungbox(ols.resid, lags=[H])["lb_pvalue"].iloc[0]
    # exploratory (not pre-registered): coefficient stability of the collinear trend trio across training halves
    h_ = len(tr) // 2
    o1 = sm.OLS(ytr[:h_], Xc[:h_]).fit()
    o2 = sm.OLS(ytr[h_:], Xc[h_:]).fit()
    trio = [cols.index(c) + 1 for c in ("slope20", "roc20", "emaslope20")]
    flips = int(np.sum(np.sign(o1.params[trio]) != np.sign(o2.params[trio])))
    allflips = int(np.sum(np.sign(o1.params[1:]) != np.sign(o2.params[1:])))
    trio_b = ";".join(f"{o1.params[i]:+.3f}/{o2.params[i]:+.3f}" for i in trio)
    nsig_cls = int(np.sum(np.abs(ols.tvalues[1:]) > 2))
    nsig_hac = int(np.sum(np.abs(hac.tvalues[1:]) > 2))
    drows.append(dict(sym=s, n_train=len(tr), R2=ols.rsquared, adjR2=ols.rsquared_adj, F_p=ols.f_pvalue, BP_p=bp[1],
                      White_p=wh_p, DW=dw, LB12_p=lb, nsig_classical=nsig_cls, nsig_HAC=nsig_hac,
                      vif_slope20=vif["slope20"], vif_roc20=vif["roc20"], vif_emaslope20=vif["emaslope20"],
                      vif_max=max(vif.values()), trio_sign_flips=flips, all_sign_flips=allflips,
                      trio_coef_h1_h2=trio_b))
    # OOS mean models
    sc = StandardScaler().fit(Xtr)
    Ztr, Zte = sc.transform(Xtr), sc.transform(Xte)
    tscv = TimeSeriesSplit(n_splits=5, gap=H)
    preds = {"zero": np.zeros(len(yte)), "train_mean": np.full(len(yte), ytr.mean())}
    preds["OLS"] = sm.OLS(ytr, sm.add_constant(Ztr)).fit().predict(sm.add_constant(Zte))
    hub = HuberRegressor(max_iter=500).fit(Ztr, ytr)
    preds["Huber"] = hub.predict(Zte)
    rid = RidgeCV(alphas=np.logspace(-2, 5, 30), cv=tscv).fit(Ztr, ytr)
    preds["Ridge"] = rid.predict(Zte)
    las = LassoCV(cv=tscv, alphas=50, max_iter=5000).fit(Ztr, ytr)
    preds["Lasso"] = las.predict(Zte)
    en = ElasticNetCV(l1_ratio=[0.1, 0.5, 0.9], cv=tscv, alphas=50, max_iter=5000).fit(Ztr, ytr)
    preds["ElasticNet"] = en.predict(Zte)
    # raw-target OLS (unscaled returns; WLS comparison): predict fwd, convert to sigma units for scoring
    fr_tr, fr_te = tr["fwd"].values, te["fwd"].values
    raw = sm.OLS(fr_tr, sm.add_constant(Ztr)).fit().predict(sm.add_constant(Zte))
    preds["OLS_rawtarget"] = raw / te["sig"].values
    wls = sm.WLS(fr_tr, sm.add_constant(Ztr), weights=1 / tr["sig"].values ** 2).fit()
    preds["WLS_rawtarget(w=1/sig^2)"] = wls.predict(sm.add_constant(Zte)) / te["sig"].values
    den = np.sum(yte ** 2)
    for k, p in preds.items():
        r2 = 1 - np.sum((yte - p) ** 2) / den
        dm = K.dm_test((yte - p) ** 2, yte ** 2, H)
        rows.append(dict(sym=s, model=k, oosR2=r2, dm_t=dm[1],
                         n_nonzero=(int(np.sum(las.coef_ != 0)) if k == "Lasso" else
                                    int(np.sum(en.coef_ != 0)) if k == "ElasticNet" else np.nan)))
    # logistic
    ybin_tr, ybin_te = (ytr > 0).astype(int), (yte > 0).astype(int)
    lg = LogisticRegression(C=1.0, max_iter=2000).fit(Ztr, ybin_tr)
    pp = lg.predict_proba(Zte)[:, 1]
    base = np.full(len(yte), ybin_tr.mean())
    ll_m, ll_b = log_loss(ybin_te, pp), log_loss(ybin_te, base)
    auc = roc_auc_score(ybin_te, pp)
    rows.append(dict(sym=s, model="Logistic", oosR2=np.nan, dm_t=np.nan, n_nonzero=np.nan, ll_model=ll_m, ll_base=ll_b,
                     ll_gain=ll_b - ll_m, auc=auc))
    # quantile regression on raw forward return (percent)
    qcols = ["log_sig", "log_atr_ratio", "ret1", "hr_sin", "hr_cos"]
    Qtr = tr[qcols].copy()
    Qte = te[qcols].copy()
    Qtr["ret1"] = Qtr["ret1"].abs()
    Qte["ret1"] = Qte["ret1"].abs()
    yq_tr, yq_te = 100 * fr_tr, 100 * fr_te
    for tau in (0.1, 0.5, 0.9):
        m = QuantReg(yq_tr, sm.add_constant(Qtr.values)).fit(q=tau, max_iter=5000)
        pq = m.predict(sm.add_constant(Qte.values))
        uq = np.quantile(yq_tr, tau)
        pin = lambda e_: np.mean(np.maximum(tau * e_, (tau - 1) * e_))
        lm, lu = pin(yq_te - pq), pin(yq_te - uq)
        cov = np.mean(yq_te <= pq)
        qrows.append(dict(sym=s, tau=tau, pinball_model=lm, pinball_uncond=lu, gain_pct=100 * (1 - lm / lu),
                          coverage_model=cov, coverage_uncond=np.mean(yq_te <= uq)))
    P(f"{s} done: n={n}")
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)
D = pd.DataFrame(drows)
R = pd.DataFrame(rows)
Q = pd.DataFrame(qrows)
P("\n-- in-sample OLS diagnostics (train) --")
P(D.round(4).to_string(index=False))
P("\n-- OOS mean models (R2 vs zero; DM t vs zero, HAC lag 12) --")
P(R[R.model != "Logistic"][["sym", "model", "oosR2", "dm_t", "n_nonzero"]].round(4).to_string(index=False))
P("\n-- logistic --")
P(R[R.model == "Logistic"][["sym", "ll_model", "ll_base", "ll_gain", "auc"]].round(5).to_string(index=False))
P("\n-- quantile regression --")
P(Q.round(4).to_string(index=False))
D.to_csv(f"{K.OUT}/t8_diag.csv", index=False)
R.to_csv(f"{K.OUT}/t8_oos.csv", index=False)
Q.to_csv(f"{K.OUT}/t8_quant.csv", index=False)
mm = R[~R.model.isin(["Logistic", "zero"])]
ok = mm.groupby("sym").oosR2.max() <= 0.005
P("\nP19 all mean models OOS R2 <= 0.5%:", int(ok.sum()), "of", len(ok))
lgr = R[R.model == "Logistic"]
P("P20 logistic gain < 0.002:", int((lgr.ll_gain < 0.002).sum()), "of", len(lgr), "; AUC in [0.47,0.54]:",
  int(((lgr.auc >= 0.47) & (lgr.auc <= 0.54)).sum()))
q_tail = Q[Q.tau != 0.5].groupby("sym").gain_pct.min() >= 5
q_mid = Q[Q.tau == 0.5].set_index("sym").gain_pct < 1
P("P21 QR tails >=5% gain:", int(q_tail.sum()), "of", len(q_tail), "; median <1% gain:", int(q_mid.sum()))
P("P22 classical > HAC significance count:", int((D.nsig_classical > D.nsig_HAC).sum()), "of", len(D),
  "; max VIF trend trio > 10:", int((D[["vif_slope20", "vif_roc20", "vif_emaslope20"]].max(axis=1) > 10).sum()))
out.close()
