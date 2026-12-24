"""T3b (POST-HOC, exploratory; written after seeing T3 5m results): does a range-based EWMA x clock
(Garman-Klass + gap, deseasonalised) beat calibrated ATR14 and returns-EWMA x clock?  Same origins/targets as T3."""
import warnings
import numpy as np
import pandas as pd
import kbdata as K
from t3_garch import ewma, qlike, qlike_norm, fwd_sum, LAMS

warnings.filterwarnings("ignore")
out = open(f"{K.OUT}/t3b_range_clock.txt", "w")


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.write(s + "\n")
    out.flush()


def run(name, d, tf, Hs, clock_min, rv_col=None):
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
    b = np.asarray(K.tod_bucket(d.index, clock_min))
    Hmax = max(Hs)
    org = np.arange(t0, n - Hmax)
    trn = np.arange(200, t0 - Hmax)
    res = []
    prof_r = pd.Series(y2[:t0]).groupby(b[:t0]).mean() / y2[:t0].mean()
    prof_g = pd.Series(gk[:t0]).groupby(b[:t0]).mean() / gk[:t0].mean()
    s_r = pd.Series(b).map(prof_r).fillna(1.0).clip(lower=0.05).values
    s_g = pd.Series(b).map(prof_g).fillna(1.0).clip(lower=0.05).values
    t1 = fwd_sum(tgt, 1)
    fc_all = {}
    for nm, x, s in [("GK_EWMA", gk, None), ("GK_EWMAxClock", gk, s_g), ("Ret_EWMAxClock", y2, s_r)]:
        u = x / s if s is not None else x
        best = None
        for lam in LAMS:
            L = ewma(u, lam, u[:200].mean())
            f1 = L * (s[np.minimum(np.arange(n) + 1, n - 1)] if s is not None else 1.0)
            m = np.isfinite(t1[trn])
            c2 = np.mean(t1[trn][m] / f1[trn][m])
            q = np.mean(qlike(c2 * f1[trn][m], t1[trn][m]))
            if best is None or q < best[0]:
                best = (q, lam, L)
        fc_all[nm] = (best[1], best[2], s)
    atr = K.wilder_atr(d, 14).values
    g_atr = (atr / d["close"].values) ** 2 / sd ** 2
    for H in Hs:
        RV = fwd_sum(tgt, H)
        fcs = {}
        for nm, (lam, L, s) in fc_all.items():
            if s is None:
                F = H * L
            else:
                cs = np.concatenate([[0.0], np.cumsum(s)])
                idx = np.arange(n)
                F = np.full(n, np.nan)
                ok = idx + H < n
                F[ok] = L[ok] * (cs[idx[ok] + H + 1] - cs[idx[ok] + 1])
            fcs[f"{nm}(lam={lam})"] = F
        fcs["F7_ATR14"] = H * g_atr
        L_ = {}
        for k, F in fcs.items():
            m = np.isfinite(F[trn]) & np.isfinite(RV[trn])
            c2 = np.mean(RV[trn][m] / F[trn][m])
            Fo = c2 * F[org]
            L_[k] = (qlike(Fo, RV[org]), qlike_norm(Fo, RV[org]))
        base = L_["F7_ATR14"][0]
        for k, (l, qn) in L_.items():
            dm = K.dm_test(l, base, H)
            res.append(dict(set=name, tf=tf, H=H, model=k, QLn=qn, d_vs_ATR=dm[0], t_vs_ATR=dm[1]))
    return pd.DataFrame(res)


allr = []
for s in ["NQ", "ES", "CL", "YM", "RTY", "GC"]:
    d = K.add_returns(K.load_5m(s, with_rv=True))
    allr.append(run(s, d, "5m", [1, 12, 30], 30, rv_col="rv1m"))
for s in ["NQ", "ES", "CL", "YM", "RTY"]:
    d = K.add_returns(K.load_1h(s))
    allr.append(run(s, d, "1h", [1, 6, 30], 60))
df = pd.concat(allr)
df.to_csv(f"{K.OUT}/t3b_range_clock.csv", index=False)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)
P(df.round(4).to_string(index=False))
out.close()
