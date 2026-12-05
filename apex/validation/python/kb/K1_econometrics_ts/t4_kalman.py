"""T4: Kalman local-linear-trend vs rolling OLS slope (synthetic truth + real OOS), steady-state equivalences."""
import sys
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
import kbdata as K

warnings.filterwarnings("ignore")
MODE = sys.argv[1] if len(sys.argv) > 1 else "all"
out = open(f"{K.OUT}/t4_kalman_{MODE}.txt", "w")
rng = np.random.default_rng(7)


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def kf_llt(y, se2, sh2, sz2, m0=None):
    """Causal Kalman filter for the local linear trend. Returns filtered level, slope, and prior gain history."""
    n = len(y)
    T = np.array([[1.0, 1.0], [0.0, 1.0]])
    Q = np.diag([sh2, sz2])
    a = np.array([y[0], 0.0]) if m0 is None else m0
    Pm = np.diag([1e6, 1e6])
    lev, slo, gains = np.empty(n), np.empty(n), np.empty((n, 2))
    for t in range(n):
        F = Pm[0, 0] + se2
        Kg = Pm[:, 0] / F
        v = y[t] - a[0]
        a = a + Kg * v
        Pm = Pm - np.outer(Kg, Pm[0, :])
        lev[t], slo[t] = a
        gains[t] = Kg
        a = T @ a
        Pm = T @ Pm @ T.T + Q
    return lev, slo, gains


def holt(y, alpha, beta_star, l0, b0):
    n = len(y)
    lev, slo = np.empty(n), np.empty(n)
    l, b = l0, b0
    for t in range(n):
        lp = l + b
        l = alpha * y[t] + (1 - alpha) * lp
        b = beta_star * (l - (lp - b)) + (1 - beta_star) * b
        lev[t], slo[t] = l, b
    return lev, slo


def roll_ols(y, L):
    """Rolling OLS of y on 0..L-1 ending at t: slope b and line end value."""
    n = len(y)
    t_ = np.arange(L, dtype=float)
    tb = t_.mean()
    Stt = np.sum((t_ - tb) ** 2)
    b = np.full(n, np.nan)
    end = np.full(n, np.nan)
    # convolution form: b = sum (t - tb) y / Stt
    w = (t_ - tb) / Stt
    bb = np.convolve(y, w[::-1], mode="valid")
    mm = np.convolve(y, np.ones(L) / L, mode="valid")
    b[L - 1:] = bb
    end[L - 1:] = mm + bb * (L - 1 - tb)
    return b, end


def synthetic():
    P("=== A. Synthetic local linear trend: RMSE of causal slope estimate vs true slope ===")
    settings = {"S1 (se=1, sh=0.5, sz=0.02)": (1.0, 0.5, 0.02), "S2 (se=1, sh=0.1, sz=0.01)": (1.0, 0.1, 0.01),
                "S3 price-like (se=0.2, sh=1, sz=0.05)": (0.2, 1.0, 0.05), "S4 random walk (se=0, sh=1, sz=0)": (0.0, 1.0, 0.0)}
    n, burn, reps, mle_reps = 3000, 500, 100, 20
    rows = []
    for name, (se, sh, sz) in settings.items():
        acc = {}
        for rep in range(reps):
            nu = np.cumsum(np.r_[0.0, rng.standard_normal(n - 1) * sz])
            mu = np.cumsum(np.r_[0.0, nu[:-1]] + rng.standard_normal(n) * sh)
            y = mu + rng.standard_normal(n) * se
            ests = {}
            _, s_true, g = kf_llt(y, max(se ** 2, 1e-8), sh ** 2, max(sz ** 2, 1e-12))
            ests["Kalman(true params)"] = s_true
            k1, k2 = g[-1]
            lh, sh_ = holt(y, k1, k2 / k1, y[0], 0.0)
            ests["Holt(steady-state gains)"] = sh_
            for L in (10, 20, 50, 100):
                ests[f"rollOLS L={L}"] = roll_ols(y, L)[0]
            if rep < mle_reps:
                # MLE on an independent training path from the same process
                nu2 = np.cumsum(np.r_[0.0, rng.standard_normal(n - 1) * sz])
                mu2 = np.cumsum(np.r_[0.0, nu2[:-1]] + rng.standard_normal(n) * sh)
                y2 = mu2 + rng.standard_normal(n) * se
                m = sm.tsa.UnobservedComponents(y2, level="lltrend").fit(disp=False)
                pe, ph, pz = m.params
                ests["Kalman(MLE params)"] = kf_llt(y, max(pe, 1e-8), ph, max(pz, 1e-12))[1]
                if rep == 0:
                    # cross-check own filter vs statsmodels filtered slope with the same params
                    ms = sm.tsa.UnobservedComponents(y, level="lltrend").filter(m.params)
                    own = kf_llt(y, max(pe, 1e-8), ph, max(pz, 1e-12))[1]
                    diff = np.max(np.abs(ms.filtered_state[1][burn:] - own[burn:]))
                    P(f"  [{name}] own KF vs statsmodels filtered slope max |diff| after burn-in = {diff:.2e}; "
                      f"MLE params (var) = {np.round(m.params, 5)} vs true {np.round([se**2, sh**2, sz**2], 5)}")
                    hd = np.max(np.abs(sh_[burn:] - s_true[burn:]))
                    P(f"  [{name}] Holt(steady gains alpha={k1:.4f}, beta*={k2 / k1:.4f}) vs KF slope max |diff| = {hd:.2e}")
            for k_, e in ests.items():
                acc.setdefault(k_, []).append(np.sqrt(np.mean((e[burn:] - nu[burn:]) ** 2)))
        best = np.mean(acc["Kalman(true params)"])
        for k_, v in acc.items():
            rows.append(dict(setting=name, estimator=k_, rmse=np.mean(v), rel=np.mean(v) / best if best > 0 else np.nan,
                             reps=len(v)))
    df = pd.DataFrame(rows)
    P(df.round(5).to_string(index=False))
    df.to_csv(f"{K.OUT}/t4_synth.csv", index=False)
    # local level steady-state gain closed form check
    P("\n  Local-level steady-state gain: closed form K=(-q+sqrt(q^2+4q))/2 vs iterated Riccati")
    for q in (0.01, 0.1, 1.0, 10.0):
        Kc = (-q + np.sqrt(q * q + 4 * q)) / 2
        Pp = 1.0
        for _ in range(10000):
            Kp = Pp / (Pp + 1.0)
            Pp = Pp * (1 - Kp) + q
        P(f"   q={q}: closed {Kc:.6f} iterated {Pp / (Pp + 1):.6f} -> EMA length 2/K-1 = {2 / Kc - 1:.2f}")


def real():
    P("\n=== B. Real data OOS: trend estimators (y = 100 ln close) ===")
    rows, prm = [], []
    sets = [(s, "1h", K.load_1h(s)) for s in K.SYM_1H] + [(s, "5m", K.load_5m(s, with_rv=False)) for s in K.SYM_5M]
    for s, tf, d in sets:
        y = 100 * np.log(d["close"].values)
        n = len(y)
        t0 = n // 2
        m_ll = sm.tsa.UnobservedComponents(y[:t0], level="lltrend").fit(disp=False, maxiter=200)
        m_lv = sm.tsa.UnobservedComponents(y[:t0], level="llevel").fit(disp=False, maxiter=200)
        f_ll = sm.tsa.UnobservedComponents(y, level="lltrend").filter(m_ll.params)
        f_lv = sm.tsa.UnobservedComponents(y, level="llevel").filter(m_lv.params)
        lev, slo = f_ll.filtered_state[0], f_ll.filtered_state[1]
        lvl = f_lv.filtered_state[0]
        pe, ph, pz = m_ll.params
        prm.append(dict(set=s, tf=tf, llt_s2eps=pe, llt_s2eta=ph, llt_s2zeta=pz, ll_s2eps=m_lv.params[0],
                        ll_s2eta=m_lv.params[1], signal_noise_q=m_lv.params[1] / max(m_lv.params[0], 1e-12),
                        mean_dy_train=np.mean(np.diff(y[:t0])), slope_sd_oos=np.std(slo[t0:])))
        dy = np.diff(y, prepend=np.nan)
        potmu = 0.5 * pd.Series(dy).rolling(50).mean().values      # baseline engine drift (driftW = 0.5)
        ols = {L: roll_ols(y, L) for L in (20, 50, 100)}
        # (a) 1-step
        org = np.arange(max(t0, 120), n - 61)
        tgt1 = y[org + 1]
        rw = (tgt1 - y[org]) ** 2
        cand = {"KF-LLT": lev[org] + slo[org], "KF-level": lvl[org]}
        for L, (b, e) in ols.items():
            cand[f"OLS{L} line-end+b"] = e[org] + b[org]
            cand[f"OLS{L} anchored y+b"] = y[org] + b[org]
        cand["potMu (0.5*mean50)"] = y[org] + potmu[org]
        for k_, f in cand.items():
            l = (tgt1 - f) ** 2
            dm = K.dm_test(l, rw, 1)
            rows.append(dict(set=s, tf=tf, H=1, est=k_, mse_ratio=l.mean() / rw.mean(),
                             mae_ratio=np.mean(np.sqrt(l)) / np.mean(np.sqrt(rw)), dm_t=dm[1], n=len(l), corr=np.nan))
        # (b) H-step change and (c) slope persistence
        for H in (12, 60):
            ch = y[org + H] - y[org]
            z = ch ** 2
            fut_slope = np.array([roll_ols(y[t + 1:t + H + 1], H)[0][-1] for t in org[::H]])
            cand = {"KF-LLT slope*H": slo[org] * H, "KF-LLT (lev-y)+slope*H": lev[org] - y[org] + slo[org] * H,
                    "potMu*H": potmu[org] * H}
            sl_now = {"KF-LLT slope*H": slo, "KF-LLT (lev-y)+slope*H": slo, "potMu*H": potmu}
            for L, (b, e) in ols.items():
                cand[f"OLS{L} slope*H"] = b[org] * H
                sl_now[f"OLS{L} slope*H"] = b
            for k_, f in cand.items():
                l = (ch - f) ** 2
                dm = K.dm_test(l, z, H)
                cc = np.corrcoef(sl_now[k_][org[::H]], fut_slope)[0, 1]
                rows.append(dict(set=s, tf=tf, H=H, est=k_, mse_ratio=l.mean() / z.mean(),
                                 mae_ratio=np.mean(np.abs(ch - f)) / np.mean(np.abs(ch)), dm_t=dm[1], n=len(l), corr=cc))
        P(f"  {s} {tf} done; LLT params (var) {np.round(m_ll.params, 6)}; LL params {np.round(m_lv.params, 6)}")
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 1000)
    P(pd.DataFrame(prm).to_string(index=False))
    P(df.round(4).to_string(index=False))
    df.to_csv(f"{K.OUT}/t4_real.csv", index=False)
    pd.DataFrame(prm).to_csv(f"{K.OUT}/t4_params.csv", index=False)
    # prediction scoring
    P("\nP14 scoring")
    for H in (1, 12, 60):
        g = df[df.H == H]
        for k_ in g.est.unique():
            gg = g[g.est == k_]
            P(f"  H={H} {k_:28s} series with MSE ratio <= 0.99: {(gg.mse_ratio <= 0.99).sum():2d}/{len(gg)}; "
              f"median ratio {gg.mse_ratio.median():.4f}; median corr(slope_t, future slope) {gg["corr"].median():.3f}")
    g = df[(df.H == 60) & (df.est == "potMu*H")]
    P(f"  potMu MSE ratio > 1 at H=60: {(g.mse_ratio > 1).sum()}/{len(g)}")


if __name__ == "__main__":
    if MODE in ("all", "synth"):
        synthetic()
    if MODE in ("all", "real"):
        real()
    out.close()
