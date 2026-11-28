"""T3c (POST-HOC, exploratory; written 2026-11-28 ~20:50 UTC after T3/T3b results were seen).
Question: which Pine-feasible volatility unit should APEX ship? Tests the atlas-09 "GARCH-lite" clock form directly,
plus horizon-matched decay, on the SAME origins / targets / training split as T3:
  A  ATR14 (Wilder), flat, training-calibrated scale                          [baseline]
  B  ATR14 x ATR100 (geometric-mean unit of E3/E4), flat, calibrated
  C  GK+gap EWMA x clock, lambda chosen on training at H=1 (= T3b)
  D  GK+gap EWMA x clock, lambda chosen on training separately for each H
  E  GK+gap fast/slow x clock (atlas 09 form): V(H) = sum_k s(t+k) [Ls + phi^k (Lf - Ls)], phi = 0.5^(1/30),
     Lf = EWMA span 20, Ls = EWMA half-life 5 days; deseasonalised proxy x/s
  F  as E with Lf span 50 (the baseline engine's potLen)
  G  returns-squared EWMA x clock, lambda per H
Clock s(.) = training-half mean of the proxy by time bucket / overall training mean (CME: New York 30-min buckets on
5m, 60-min on 1h; BTC: UTC 60-min buckets). All scales c^2 = mean(RV/F) on training origins (QLIKE-optimal).
No parameter or scale uses OOS data. Loss: QLIKE; DM (HAC lag H) vs A.
"""
import warnings
import numpy as np
import pandas as pd
from scipy.signal import lfilter
import kbdata as K

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t3c_vol_unit.txt", "w")
LAMS = [0.80, 0.85, 0.90, 0.92, 0.94, 0.95, 0.96, 0.97, 0.98, 0.985, 0.99, 0.995]


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def ewma(x, lam, init):
    """v_t = lam v_{t-1} + (1-lam) x_t, v_{-1} = init (exact recursion via lfilter)."""
    y, _ = lfilter([1 - lam], [1, -lam], x, zi=[lam * init])
    return y


def fwd_sum(x, H):
    c = np.concatenate([[0.0], np.cumsum(x)])
    n = len(x)
    S = np.full(n, np.nan)
    idx = np.arange(n - H)
    S[idx] = c[idx + H + 1] - c[idx + 1]
    return S


def qlike(F, RV):
    return np.log(F) + RV / F


def qln(F, RV):
    m = RV > 0
    z = RV[m] / F[m]
    return np.mean(z - np.log(z) - 1)


def run(name, d, tf, Hs, bucket, rv_col=None, bars_day=276):
    r = d["r"].values
    n = len(r)
    t0 = n // 2
    sd = r[:t0].std()
    y2 = (r / sd) ** 2
    tgt = d[rv_col].values / sd ** 2 if rv_col else y2
    o, h, l, c = (np.log(d[k].values) for k in ("open", "high", "low", "close"))
    pc = np.r_[c[0], c[:-1]]
    gk = 0.5 * (h - l) ** 2 - (2 * np.log(2) - 1) * (c - o) ** 2 + (o - pc) ** 2
    gk = np.maximum(gk, 1e-12) / sd ** 2
    Hmax = max(Hs)
    org = np.arange(t0, n - Hmax)
    trn = np.arange(200, t0 - Hmax)
    b = bucket
    s_g = pd.Series(b).map(pd.Series(gk[:t0]).groupby(b[:t0]).mean() / gk[:t0].mean()).fillna(1.0).clip(lower=0.05).values
    s_r = pd.Series(b).map(pd.Series(y2[:t0]).groupby(b[:t0]).mean() / y2[:t0].mean()).fillna(1.0).clip(lower=0.05).values
    idx = np.arange(n)

    def clock_sum(s, H):
        cs = np.concatenate([[0.0], np.cumsum(s)])
        F = np.full(n, np.nan)
        ok = idx + H < n
        F[ok] = cs[idx[ok] + H + 1] - cs[idx[ok] + 1]
        return F

    def cal(F, RV):
        m = np.isfinite(F[trn]) & np.isfinite(RV[trn]) & (F[trn] > 0)
        return F * np.mean(RV[trn][m] / F[trn][m])

    atr14 = K.wilder_atr(d, 14).values
    atr100 = K.wilder_atr(d, 100).values
    a14 = (atr14 / d["close"].values) ** 2 / sd ** 2
    a14100 = (atr14 * atr100 / d["close"].values ** 2) / sd ** 2
    ug, ur = gk / s_g, y2 / s_r
    Lg = {lam: ewma(ug, lam, ug[:200].mean()) for lam in LAMS}
    Lr = {lam: ewma(ur, lam, ur[:200].mean()) for lam in LAMS}
    phi = 0.5 ** (1 / 30)
    lam_s = 0.5 ** (1 / (5 * bars_day))
    Ls = ewma(ug, lam_s, ug[:200].mean())
    Lf20 = ewma(ug, 1 - 2 / 21, ug[:200].mean())
    Lf50 = ewma(ug, 1 - 2 / 51, ug[:200].mean())

    def fastslow(Lf, H):
        # sum_k s(t+k) [Ls + phi^k (Lf - Ls)], k = 1..H
        F = np.zeros(n)
        for k in range(1, H + 1):
            sk = s_g[np.minimum(idx + k, n - 1)]
            F += sk * (Ls + phi ** k * (Lf - Ls))
        F[idx + H >= n] = np.nan
        return F

    # lambda for C: H=1 training QLIKE (scale-calibrated per lambda)
    RV1 = fwd_sum(tgt, 1)

    def pick(Ld, s, RV, H):
        best = None
        S = clock_sum(s, H)
        for lam, L in Ld.items():
            F = cal(L * S, RV)
            q = np.nanmean(qlike(F[trn], RV[trn]))
            if best is None or q < best[0]:
                best = (q, lam)
        return best[1]
    lamC = pick(Lg, s_g, RV1, 1)
    rows = []
    for H in Hs:
        RV = fwd_sum(tgt, H)
        lamD = pick(Lg, s_g, RV, H)
        lamG = pick(Lr, s_r, RV, H)
        fc = {"A_ATR14": cal(H * a14, RV), "B_ATR14xATR100": cal(H * a14100, RV),
              f"C_GKxClock(l={lamC})": cal(Lg[lamC] * clock_sum(s_g, H), RV),
              f"D_GKxClock_perH(l={lamD})": cal(Lg[lamD] * clock_sum(s_g, H), RV),
              "E_GKfastslow20xClock": cal(fastslow(Lf20, H), RV),
              "F_GKfastslow50xClock": cal(fastslow(Lf50, H), RV),
              f"G_RetxClock_perH(l={lamG})": cal(Lr[lamG] * clock_sum(s_r, H), RV)}
        Lq = {k: qlike(F[org], RV[org]) for k, F in fc.items()}
        base = Lq["A_ATR14"]
        for k, F in fc.items():
            dm = K.dm_test(Lq[k], base, H)
            rows.append(dict(set=name, tf=tf, H=H, model=k, n=len(org), QLIKE=Lq[k].mean(), QLn=qln(F[org], RV[org]),
                             dQ_vs_A=dm[0], t_vs_A=dm[1]))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 1000)
    allr = []
    for s in ["NQ", "ES", "CL", "YM", "RTY", "GC"]:
        d = K.add_returns(K.load_5m(s, with_rv=True))
        b = np.asarray(K.tod_bucket(d.index, 30))
        allr.append(run(s, d, "5m", [1, 12, 30], b, rv_col="rv1m", bars_day=276))
        P(allr[-1].round(4).to_string(index=False))
    for s in ["NQ", "ES", "CL", "YM", "RTY", "BTC"]:
        d = K.add_returns(K.load_1h(s))
        if s == "BTC":
            b = np.asarray(d.index.hour)
            bd = 24
        else:
            b = np.asarray(K.tod_bucket(d.index, 60))
            bd = 23
        allr.append(run(s, d, "1h", [1, 6, 30], b, bars_day=bd))
        P(allr[-1].round(4).to_string(index=False))
    df = pd.concat(allr)
    df.to_csv(f"{K.OUT}/t3c_vol_unit.csv", index=False)
    df["fam"] = df.model.str.split("(").str[0]
    P("\n=== QLn by set/H (lower better) ===")
    P(df.pivot_table(index=["tf", "set", "H"], columns="fam", values="QLn").round(3).to_string())
    P("\n=== wins vs ATR14 (dQ<0) and significant wins (t<-2) / losses (t>2), by family and tf/H ===")
    for (tf, H), g in df.groupby(["tf", "H"]):
        for fam, gg in g.groupby("fam"):
            if fam == "A_ATR14":
                continue
            P(f"  {tf} H={H:2d} {fam:22s} better than ATR14 in {(gg.dQ_vs_A < 0).sum()}/{len(gg)}; "
              f"sig better {(gg.t_vs_A < -2).sum()}, sig worse {(gg.t_vs_A > 2).sum()}; median dQ {gg.dQ_vs_A.median():+.4f}")
    P("\n=== best family per set/H ===")
    for (tf, s, H), g in df.groupby(["tf", "set", "H"]):
        P(f"  {tf} {s:4s} H={H:2d} best={g.loc[g.QLIKE.idxmin(), 'model']}")
    out.close()
