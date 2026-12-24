"""T3: GARCH / GJR / EGARCH in-sample fits and the OOS volatility-forecast horse race
(GARCH vs EWMA vs rolling-50 SD vs ATR14 vs historical vs EWMA x clock vs GARCH x clock)."""
import sys
import warnings
import numpy as np
import pandas as pd
from arch import arch_model
from statsmodels.stats.diagnostic import acorr_ljungbox
import kbdata as K

warnings.filterwarnings("ignore")
MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
out = open(f"{K.OUT}/t3_garch_{MODE}.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


LAMS = [0.80, 0.85, 0.90, 0.92, 0.94, 0.95, 0.96, 0.97, 0.98, 0.985, 0.99, 0.995]


def ewma(x2, lam, init):
    s = np.empty(len(x2))
    v = init
    for i, x in enumerate(x2):
        v = lam * v + (1 - lam) * x   # variance forecast for i+1 made at close i
        s[i] = v
    return s


def qlike(F, RV):
    return np.log(F) + RV / F


def qlike_norm(F, RV):
    m = RV > 0
    z = RV[m] / F[m]
    return np.mean(z - np.log(z) - 1)


def fwd_sum(x, H):
    """S[t] = x[t+1] + ... + x[t+H] (nan where unavailable)."""
    c = np.concatenate([[0.0], np.cumsum(x)])
    n = len(x)
    S = np.full(n, np.nan)
    idx = np.arange(n - H)
    S[idx] = c[idx + H + 1] - c[idx + 1]
    return S


def insample(name, y, extra=""):
    res = {}
    for vol, o in [("GARCH", 0), ("GJR", 1), ("EGARCH", 1)]:
        v = "EGARCH" if vol == "EGARCH" else "GARCH"
        am = arch_model(y, mean="Constant", vol=v, p=1, o=o, q=1, dist="t")
        r = am.fit(disp="off", options={"maxiter": 500})
        p, t = r.params, r.tvalues
        if vol == "GARCH":
            pers = p["alpha[1]"] + p["beta[1]"]
        elif vol == "GJR":
            pers = p["alpha[1]"] + p["beta[1]"] + 0.5 * p["gamma[1]"]
        else:
            pers = p["beta[1]"]
        hl = np.log(0.5) / np.log(pers) if 0 < pers < 1 else np.inf
        z = r.std_resid[np.isfinite(r.std_resid)]
        lb = acorr_ljungbox(z ** 2, lags=[10])["lb_pvalue"].iloc[0]
        lbraw = acorr_ljungbox((y - y.mean()) ** 2, lags=[10])["lb_pvalue"].iloc[0]
        g = p.get("gamma[1]", np.nan)
        gt = t.get("gamma[1]", np.nan)
        P(f"  {name}{extra} {vol:6s} omega={p['omega']:.4f} alpha={p['alpha[1]']:.4f} (t {t['alpha[1]']:.1f}) "
          f"beta={p['beta[1]']:.4f} (t {t['beta[1]']:.1f}) gamma={g:.4f} (t {gt:.1f}) nu={p['nu']:.2f} "
          f"pers={pers:.4f} half-life={hl:.1f} bars AIC={r.aic:.1f} BIC={r.bic:.1f} "
          f"LB10(z^2) p={lb:.3g} [raw y^2 p={lbraw:.3g}]")
        res[vol] = dict(pers=pers, hl=hl, aic=r.aic, bic=r.bic, gamma=g, gamma_t=gt, alpha=p["alpha[1]"],
                        beta=p["beta[1]"], nu=p["nu"], lb=lb, res=r)
    # normal-innovation GARCH for AIC comparison
    rn = arch_model(y, mean="Constant", vol="GARCH", p=1, q=1, dist="normal").fit(disp="off")
    P(f"  {name}{extra} GARCH-normal pers={rn.params['alpha[1]'] + rn.params['beta[1]']:.4f} AIC={rn.aic:.1f} "
      f"(t-dist AIC {res['GARCH']['aic']:.1f})")
    return res


def verify_recursion(y, r):
    """Check my numpy GARCH(1,1) recursion against arch's conditional variance (math check)."""
    p = r.params
    mu, w, a, b = p["mu"], p["omega"], p["alpha[1]"], p["beta[1]"]
    e = y - mu
    s2 = np.empty(len(y))
    s2[0] = r.conditional_volatility[0] ** 2
    for t in range(1, len(y)):
        s2[t] = w + a * e[t - 1] ** 2 + b * s2[t - 1]
    cv = r.conditional_volatility ** 2
    return np.max(np.abs(s2[1:] - cv[1:]) / cv[1:])


def horse_race(name, d, tf, Hs, refit, rv_col=None, clock_min=None):
    r = d["r"].values
    n = len(r)
    t0 = n // 2
    sd = r[:t0].std()
    y = r / sd
    y2 = y ** 2
    targets = {"r2": y2}
    if rv_col is not None:
        targets = {"rv1m": d[rv_col].values / sd ** 2, "r2": y2}
    Hmax = max(Hs)
    org = np.arange(t0, n - Hmax)            # OOS origins (identical for every H and method)
    trn = np.arange(200, t0 - Hmax)          # training origins (for calibration / lambda fit)
    F1 = {H: np.full(n, np.nan) for H in Hs}   # GARCH
    F2 = {H: np.full(n, np.nan) for H in Hs}   # GJR
    F3 = np.full(n, np.nan)                    # EGARCH 1-step
    F10 = {H: np.full(n, np.nan) for H in Hs}  # GARCH on deseasonalised x clock
    # clock profile from training half
    if clock_min is not None:
        b = np.asarray(K.tod_bucket(d.index, clock_min))
        prof = pd.Series(y2[:t0]).groupby(b[:t0]).mean() / y2[:t0].mean()
        s = pd.Series(b).map(prof).fillna(1.0).clip(lower=0.05).values
        cs = np.concatenate([[0.0], np.cumsum(s)])
    # GARCH-family expanding refits
    for k, T in enumerate(range(t0, n - Hmax, refit)):
        end = min(T + refit, n - Hmax)
        for vol, o, store in [("GARCH", 0, F1), ("GJR", 1, F2)]:
            am = arch_model(y, mean="Constant", vol="GARCH", p=1, o=o, q=1, dist="t")
            rr = am.fit(last_obs=T, disp="off", options={"maxiter": 300})
            fc = rr.forecast(horizon=Hmax, start=T, reindex=False).variance.values[: end - T]
            cum = np.cumsum(fc, axis=1)
            for H in Hs:
                store[H][T:end] = cum[:, H - 1]
        am = arch_model(y, mean="Constant", vol="EGARCH", p=1, o=1, q=1, dist="t")
        rr = am.fit(last_obs=T, disp="off", options={"maxiter": 300})
        F3[T:end] = rr.forecast(horizon=1, start=T, reindex=False).variance.values[: end - T, 0]
        if clock_min is not None:
            z = y / np.sqrt(s)
            am = arch_model(z, mean="Constant", vol="GARCH", p=1, q=1, dist="t")
            rr = am.fit(last_obs=T, disp="off", options={"maxiter": 300})
            fc = rr.forecast(horizon=Hmax, start=T, reindex=False).variance.values[: end - T]
            tt = np.arange(T, end)
            sf = np.stack([s[np.minimum(tt + j, n - 1)] for j in range(1, Hmax + 1)], axis=1)
            cum = np.cumsum(fc * sf, axis=1)
            for H in Hs:
                F10[H][T:end] = cum[:, H - 1]
    # GARCH training-origin forecasts (for calibration): fit on training, in-sample filter
    am = arch_model(y, mean="Constant", vol="GARCH", p=1, q=1, dist="t")
    rr = am.fit(last_obs=t0, disp="off")
    fc = rr.forecast(horizon=Hmax, start=200, reindex=False).variance.values[: t0 - Hmax - 200]
    cumtr = np.cumsum(fc, axis=1)
    for H in Hs:
        F1[H][200:t0 - Hmax] = cumtr[:, H - 1]
    # EWMA family, rolling, ATR, historical, clock
    init = y2[:200].mean()
    tgt1 = fwd_sum(y2, 1)
    ql = {lam: np.mean(qlike(ewma(y2, lam, init)[trn], tgt1[trn])) for lam in LAMS}
    lam_fit = min(ql, key=ql.get)
    e94 = ewma(y2, 0.94, init)
    efit = ewma(y2, lam_fit, init)
    roll = pd.Series(y).rolling(50).var(ddof=0).values
    atr = K.wilder_atr(d, 14).values
    g_atr = (atr / d["close"].values) ** 2 / sd ** 2
    hist = np.cumsum(y2) / np.arange(1, n + 1)
    flat = {"F4_EWMA94": e94, "F5_EWMAfit": efit, "F6_roll50": roll, "F7_ATR14": g_atr, "F8_hist": hist}
    lamc = None
    if clock_min is not None:
        u = y2 / s
        qlc = {}
        for lam in LAMS:
            L = ewma(u, lam, u[:200].mean())
            qlc[lam] = np.mean(qlike(L[trn] * s[np.minimum(trn + 1, n - 1)], tgt1[trn]))
        lamc = min(qlc, key=qlc.get)
        Lc = ewma(u, lamc, u[:200].mean())
    results = []
    for tname, tgt in targets.items():
        for H in Hs:
            RV = fwd_sum(tgt, H)
            fc = {}
            for k_, v in flat.items():
                fc[k_ + "_raw"] = H * v
            if clock_min is not None:
                idx = np.arange(n)
                sumS = np.full(n, np.nan)
                ok = idx + H < n
                sumS[ok] = cs[idx[ok] + H + 1] - cs[idx[ok] + 1]
                fc["F9_EWMAxClock_raw"] = Lc * sumS
                fc["F10_GARCHxClock"] = F10[H]
            fc["F1_GARCH"] = F1[H]
            fc["F2_GJR"] = F2[H]
            if H == 1:
                fc["F3_EGARCH"] = F3
            # calibrated versions: c^2 = mean(RV/F) over training origins (closed-form QLIKE optimum)
            for k_ in list(fc.keys()):
                F = fc[k_]
                if k_ in ("F2_GJR", "F3_EGARCH", "F10_GARCHxClock"):
                    continue   # no training-origin forecasts stored for these; reported raw only
                m = np.isfinite(F[trn]) & np.isfinite(RV[trn]) & (F[trn] > 0)
                c2 = np.mean(RV[trn][m] / F[trn][m])
                base = k_.replace("_raw", "")
                fc[base + ("_cal" if k_ == "F1_GARCH" else "")] = F * c2
            L = {}
            for k_, F in fc.items():
                Fo, Ro = F[org], RV[org]
                if not np.all(np.isfinite(Fo)) or np.any(Fo <= 0):
                    continue
                L[k_] = qlike(Fo, Ro)
            for k_, l in L.items():
                Fo, Ro = fc[k_][org], RV[org]
                mz = np.corrcoef(Fo, Ro)[0, 1] ** 2
                mse = np.mean((Fo - Ro) ** 2)
                dm4 = K.dm_test(l, L["F4_EWMA94"], H)
                dm6 = K.dm_test(l, L["F6_roll50"], H)
                results.append(dict(set=name, tf=tf, target=tname, H=H, model=k_, n=len(l), QLIKE=l.mean(),
                                    QLn=qlike_norm(Fo, Ro), MSE=mse, MZR2=mz, d_vs_F4=dm4[0], t_vs_F4=dm4[1],
                                    d_vs_F6=dm6[0], t_vs_F6=dm6[1]))
    return pd.DataFrame(results), lam_fit, lamc


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 2000)
    if MODE in ("all", "insample", "insample2"):
        # "insample2" resumes the interrupted in-sample block (the first run stopped after NQ, ES, CL 1h)
        P("=== In-sample fits (Student-t, constant mean, y = r / sd(first half)) ===")
        ins = []
        for s in (["BTC", "YM", "RTY"] if MODE == "insample2" else ["NQ", "ES", "CL", "BTC", "YM", "RTY"]):
            d = K.add_returns(K.load_1h(s))
            r = d["r"].values
            y = r / r[: len(r) // 2].std()
            res = insample(s, y, " 1h")
            for k, v in res.items():
                ins.append(dict(set=s, tf="1h", model=k, **{a: b for a, b in v.items() if a != "res"}))
            if s == "NQ":
                P("  recursion check: max rel diff numpy GARCH vs arch cond. variance =",
                  f"{verify_recursion(y, res['GARCH']['res']):.2e}")
        for s in ["NQ", "ES", "CL", "YM", "RTY", "GC"]:
            d = K.add_returns(K.load_5m(s, with_rv=False))
            r = d["r"].values
            n = len(r)
            y = r / r[: n // 2].std()
            res = insample(s, y, " 5m raw")
            for k, v in res.items():
                ins.append(dict(set=s, tf="5m_raw", model=k, **{a: b for a, b in v.items() if a != "res"}))
            b = np.asarray(K.tod_bucket(d.index, 30))
            prof = pd.Series(y[: n // 2] ** 2).groupby(b[: n // 2]).mean() / np.mean(y[: n // 2] ** 2)
            sfac = pd.Series(b).map(prof).fillna(1.0).clip(lower=0.05).values
            res = insample(s, y / np.sqrt(sfac), " 5m deseas")
            for k, v in res.items():
                ins.append(dict(set=s, tf="5m_ds", model=k, **{a: b for a, b in v.items() if a != "res"}))
        pd.DataFrame(ins).to_csv(f"{K.OUT}/t3_{MODE}.csv", index=False)
    if MODE in ("all", "race1h"):
        P("\n=== OOS horse race 1h ===")
        allr = []
        for s in ["NQ", "ES", "CL", "BTC", "YM", "RTY"]:
            d = K.add_returns(K.load_1h(s))
            refit = 2000 if s == "BTC" else 250
            clk = None if s == "BTC" else 60
            df, lf, lc = horse_race(s, d, "1h", [1, 6, 30], refit, clock_min=clk)
            P(f"{s}: lambda_fit={lf} lambda_clock={lc}")
            allr.append(df)
            P(df[df.target == "r2"][["H", "model", "n", "QLIKE", "QLn", "MZR2", "d_vs_F4", "t_vs_F4", "d_vs_F6",
                                     "t_vs_F6"]].round(4).to_string(index=False))
        pd.concat(allr).to_csv(f"{K.OUT}/t3_race_1h.csv", index=False)
    if MODE in ("all", "race5m"):
        P("\n=== OOS horse race 5m ===")
        allr = []
        for s in ["NQ", "ES", "CL", "YM", "RTY", "GC"]:
            d = K.add_returns(K.load_5m(s, with_rv=True))
            df, lf, lc = horse_race(s, d, "5m", [1, 12, 30], 1000, rv_col="rv1m", clock_min=30)
            P(f"{s}: lambda_fit={lf} lambda_clock={lc}")
            allr.append(df)
            P(df[df.target == "rv1m"][["H", "model", "n", "QLIKE", "QLn", "MZR2", "d_vs_F4", "t_vs_F4", "d_vs_F6",
                                       "t_vs_F6"]].round(4).to_string(index=False))
        pd.concat(allr).to_csv(f"{K.OUT}/t3_race_5m.csv", index=False)
    out.close()
