"""R10 red-team verification of E9 (first pass 2026-11-30, completed 2026-12-03; not part of E9's pre-registration).

Subcommands (outputs go to out/r10_*.csv, git-ignored):
  indep            independent re-implementation (pandas/scipy, no e9lib feature code): BTC and NQ_L loaders, all
                   22+3 features + TREND/MOMCHG/STRETCH, OOS/IS Spearman ICs on an independently built row set,
                   Q4 divergence statistics (own pivots / first passage), T5 |S| >= 8 bucket.
  rerun DIR        fresh end-to-end rerun of E9 into DIR (e9feat.build for all 24 datasets, then e9analyze.main,
                   with e9lib.OUT / e9analyze.OUT pointed at DIR; the stored out/ is untouched).
  compare DIR      compares every stored out/res_* table with the same file from the rerun in DIR.
  data             cross-source data checks: repaired CME 1h vs the same symbol's 1-minute file (2026 overlap),
                   cross-instrument residual outliers and jump-and-back pairs (interleaving signature) by segment,
                   NQ_L1h largest open gaps (back-adjustment check).
  null SHAPE REPS SEED
                   null calibration: GARCH(1,1)-t random walks (no mean predictability, every true IC = 0) of a
                   dataset shape pushed through E9's own code (features, norm, frozen factors, rows, BB bootstrap).
                   Stores IC, bootstrap SE and CI-excludes-0 with B = max(2H, bars/session) (registered) and
                   B = max(4H, bars/session).  Shapes: cme1h, fx5m, btc1d, cme5m26.
  calib            summarises the null runs (size, null sd of the IC, sd / bootstrap-SE ratio) and re-judges the
                   E9 OOS P-ICs, and the as-registered (B9) set, with p from the simulated null sd (CME 1h, CME 5m
                   2026, FX, BTC_1d; E9's own p elsewhere, which is the lenient direction for BH).
  placebo          real-data placebo null for the CME 1h H = 60 ICs: YM/ES/RTY OOS features paired with unrelated
                   NQ_L1h and BTC_1h outcome stretches of the same length (all 38 signals); HAC (Bartlett) SEs of the
                   24 P-ICs; the P-IC rule re-judged under each null-SD variant -> out/r10_pic_sensitivity.csv.
Null runs used in the report: cme1h seeds 21-23 (110 reps each) and fx5m seed 24 (150 reps) come from the first pass
(scratch script r10_nullsize2.py: same generator and the same E9 calls as cmd_null; copied to out/ under the names
calib reads); cme1h 31 (50), fx5m 33 (40), btc1d 34 (150) and cme5m26 35 (40) were run on 2026-12-03 with cmd_null.
Run from this folder:  $PY -I r10_verify.py rerun $SCRATCH/e9_rerun ; $PY -I r10_verify.py compare $SCRATCH/e9_rerun ;
                       $PY -I r10_verify.py indep ; $PY -I r10_verify.py data ;
                       for s in 21 22 23; do $PY -I r10_verify.py null cme1h 110 $s; done ; ... null cme1h 50 31 ;
                       $PY -I r10_verify.py null fx5m 150 24 ; ... null fx5m 40 33 ; ... null btc1d 150 34 ;
                       $PY -I r10_verify.py null cme5m26 40 35 ; $PY -I r10_verify.py calib ; $PY -I r10_verify.py placebo
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm as NORM
from scipy.stats import rankdata, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e9lib as L  # noqa: E402
import e9analyze as A  # noqa: E402

OUT = L.OUT
FD = json.load(open(os.path.join(OUT, "res_factor_defs.json")))
BETA_S = FD["beta_s"]
WARM = 600


# ====================================================================== independent re-implementation
def _ema(s, k):
    return s.ewm(span=k, adjust=False).mean()


def _wilder(s, n):
    v = s.values.astype(float)
    out = np.full(len(v), np.nan)
    ok = np.flatnonzero(np.isfinite(v))
    if len(ok) < n:
        return pd.Series(out, index=s.index)
    st = ok[0]
    out[st + n - 1] = v[st:st + n].mean()
    for i in range(st + n, len(v)):
        out[i] = out[i - 1] + (v[i] - out[i - 1]) / n
    return pd.Series(out, index=s.index)


def _tstat(c, N):
    x = np.arange(N, dtype=float)
    sxx = ((x - x.mean()) ** 2).sum()

    def f(w):
        b, a = np.polyfit(x, w, 1)
        r = w - (a + b * x)
        se = np.sqrt((r @ r) / (N - 2) / sxx)
        return b / se if se > 0 else np.nan
    return c.rolling(N).apply(f, raw=True)


def indep_features(O, H, L_, C, V, anchor):
    O, H, L_, C, V = [pd.Series(np.asarray(a, float)) for a in (O, H, L_, C, V)]
    pc = C.shift(1)
    tr = pd.concat([H - L_, (H - pc).abs(), (L_ - pc).abs()], axis=1).max(axis=1)
    tr.iloc[0] = H.iloc[0] - L_.iloc[0]
    Atr = _wilder(tr, 14)
    E = {k: _ema(C, k) for k in (12, 20, 26, 50, 100, 200)}
    f = {"A": Atr}
    sg = np.sign
    f["stack"] = sg(C - E[20]) + sg(E[20] - E[50]) + sg(E[50] - E[100]) + sg(E[100] - E[200])
    for k in (20, 50, 100, 200):
        f[f"slope{k}"] = (E[k] - E[k].shift(5)) / (5 * Atr)
    f["sep20_50"] = (E[20] - E[50]) / Atr
    f["sep50_200"] = (E[50] - E[200]) / Atr
    f["dist20"] = (C - E[20]) / Atr
    f["dist200"] = (C - E[200]) / Atr
    d = C.diff()
    g = _wilder(d.clip(lower=0), 14)
    lo = _wilder((-d).clip(lower=0), 14)
    rsi = 100 - 100 / (1 + g / lo)
    rsi[lo == 0] = 100.0
    f["rsi_raw"] = rsi
    f["rsi"] = rsi - 50
    macd = E[12] - E[26]
    f["macd"] = macd / Atr
    f["macdh"] = (macd - _ema(macd, 9)) / Atr
    f["roc10"] = (C - C.shift(10)) / Atr
    f["roc40"] = (C - C.shift(40)) / Atr
    up = H.diff().fillna(0.0)
    dn = (-L_.diff()).fillna(0.0)
    pdi = 100 * _wilder(pd.Series(np.where((up > dn) & (up > 0), up, 0.0)), 14) / Atr
    mdi = 100 * _wilder(pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0)), 14) / Atr
    f["didiff"] = pdi - mdi
    f["adx"] = _wilder((100 * (pdi - mdi).abs() / (pdi + mdi)).fillna(0.0), 14)
    f["tstat20"] = _tstat(C, 20)
    f["tstat50"] = _tstat(C, 50)
    hlc3 = (H + L_ + C) / 3
    gv = np.asarray(anchor)
    cpv = (hlc3 * V).groupby(gv).cumsum()
    cv = V.groupby(gv).cumsum()
    cp = hlc3.groupby(gv).cumsum()
    cn = pd.Series(1.0, index=C.index).groupby(gv).cumsum()
    vwap = np.where(cv > 0, cpv / cv.where(cv > 0, 1), cp / cn)
    f["vwapdev"] = (C - vwap) / Atr
    path = C.diff().abs().rolling(20).sum()
    ser = ((C - C.shift(20)) / path).where(path > 0, 0.0)
    ser[C.shift(20).isna()] = np.nan
    f["ser20"] = ser
    f["er20"] = ser.abs()
    f["acc20"] = f["slope20"] - f["slope20"].shift(5)
    f["accroc"] = f["roc10"] - f["roc10"].shift(10)
    f["dmacdh"] = f["macdh"] - f["macdh"].shift(5)
    f["b1"] = sg(E[20] - E[50])

    def n(x):
        return (x / np.sqrt((x * x).rolling(500).mean())).clip(-3, 3)
    tr_ = pd.concat([n(f[k]) for k in ("stack", "sep50_200", "slope50", "tstat50", "roc40")], axis=1).mean(1)
    f["TREND"] = tr_
    f["MOMCHG"] = pd.concat([n(f[k]) for k in ("acc20", "accroc", "dmacdh")], axis=1).mean(1)
    f["STRETCH"] = pd.concat([n(f[k]) for k in ("dist20", "rsi", "vwapdev")], axis=1).mean(1) - BETA_S * tr_
    for h in (20, 60):
        f[f"y{h}"] = (C.shift(-h) - C) / Atr
    return {k: np.asarray(v, float) for k, v in f.items()}


def _volume(nm, z):
    """volume re-read from the raw files: BTC and NQ_L rebuilt; vendor 1h CME / 5m FX mapped by timestamp."""
    if nm.startswith("BTC"):
        b = pd.read_csv(L.BTC)
        b["ts"] = pd.to_datetime(b.datetime)
        b = b.set_index("ts")
        if nm == "BTC_1h":
            return b.volume.values.astype(float)
        rule = {"BTC_4h": "4h", "BTC_1d": "1D"}[nm]
        v = b.volume.resample(rule, label="left", closed="left").sum()
        o = b.open.resample(rule, label="left", closed="left").first()
        return v[o.notna()].values.astype(float)
    if nm.startswith("NQ_L"):
        q = pd.read_csv(L.NQ1M, usecols=[0, 1, 5])
        q.columns = ["ts", "open", "volume"]
        q["ts"] = pd.to_datetime(q.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
        q = q.set_index("ts")
        rule = {"NQ_L5m": "5min", "NQ_L15m": "15min", "NQ_L1h": "1h"}[nm]
        v = q.volume.resample(rule, label="left", closed="left").sum()
        o = q.open.resample(rule, label="left", closed="left").first()
        return v[o.notna()].values.astype(float)
    sym, tf = nm.split("_")
    pat = (L.FX + f"{sym}/{sym}_5min_*.csv") if sym in ("6E", "6B") else (L.CME + f"{sym}/{sym}_1h_*.csv")
    d = pd.read_csv(glob.glob(pat)[0])
    t = pd.to_datetime(d.datetime).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    mp = pd.Series(d.volume.values.astype(float), index=t.values.astype("datetime64[ns]").astype(np.int64))
    return mp[~mp.index.duplicated()].reindex(z["t_ns"]).values


def _anchor(z, nm):
    t = pd.Series(pd.to_datetime(z["t_ns"]))
    if not nm.startswith("BTC"):
        return (t + pd.Timedelta(hours=6)).dt.normalize().values
    if nm == "BTC_1d":
        iso = t.dt.isocalendar()
        return (iso.year.astype(str) + "-" + iso.week.astype(str)).values
    return t.dt.normalize().values


def _piv(X, p, high):
    out = []
    for i in range(p, len(X) - p):
        lft, rgt = X[i - p:i], X[i + 1:i + p + 1]
        if high and X[i] > lft.max() and X[i] >= rgt.max():
            out.append(i)
        if (not high) and X[i] < lft.min() and X[i] <= rgt.min():
            out.append(i)
    return out


def _fpass(Hh, Ll, C, Atr, t, H):
    up, dn = C[t] + Atr[t], C[t] - Atr[t]
    for k in range(t + 1, t + H + 1):
        u, d = Hh[k] >= up, Ll[k] <= dn
        if u and d:
            return 0
        if u:
            return 1
        if d:
            return -1
    return 2


def cmd_indep(names=("BTC_1d", "NQ_L1h", "YM_1h", "ES_1h", "RTY_1h", "6B_5m")):
    t12 = pd.read_csv(os.path.join(OUT, "res_t12_primary.csv"))
    per = pd.read_csv(os.path.join(OUT, "res_q4_per_ds.csv"))
    bk = pd.read_csv(os.path.join(OUT, "res_t5_buckets.csv"), dtype={"absS": str})
    rec, frec, qrec, trec = [], [], [], []
    # loaders
    b = pd.read_csv(L.BTC)
    b["ts"] = pd.to_datetime(b.datetime)
    b = b.set_index("ts")
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    for nm, rule in (("BTC_1h", None), ("BTC_4h", "4h"), ("BTC_1d", "1D")):
        z = np.load(os.path.join(OUT, f"feat_{nm}.npz"))
        x = b[list(agg)] if rule is None else b.resample(rule, label="left", closed="left").agg(agg).dropna(subset=["open"])
        same = len(x) == len(z["px_C"]) and np.allclose(x.close.values, z["px_C"]) and np.allclose(x.high.values, z["px_H"])
        print(f"loader {nm}: rows {len(x)} vs {len(z['px_C'])}, identical={same}")
    q = pd.read_csv(L.NQ1M, usecols=[0, 1, 2, 3, 4, 5])
    q.columns = ["ts", "open", "high", "low", "close", "volume"]
    q["ts"] = pd.to_datetime(q.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    x = q.set_index("ts").resample("1h", label="left", closed="left").agg(agg).dropna(subset=["open"])
    z = np.load(os.path.join(OUT, "feat_NQ_L1h.npz"))
    print(f"loader NQ_L1h: rows {len(x)} vs {len(z['px_C'])}, identical={len(x) == len(z['px_C']) and np.allclose(x.close.values, z['px_C'])}")
    REQ = L.DIR_FEATS + L.UNS_FEATS + ["dol", "b1", "A"]
    V10 = A.V10
    for nm in names:
        z = np.load(os.path.join(OUT, f"feat_{nm}.npz"))
        f = indep_features(z["px_O"], z["px_H"], z["px_L"], z["px_C"], _volume(nm, z), _anchor(z, nm))
        for k in [c for c in f if c in z.files or c in ("TREND", "MOMCHG", "STRETCH")]:
            if k in ("TREND", "MOMCHG", "STRETCH"):
                def m(keys):
                    return np.mean([z["n_" + c] for c in keys], axis=0)
                tr = m(["stack", "sep50_200", "slope50", "tstat50", "roc40"])
                theirs = {"TREND": tr, "MOMCHG": m(["acc20", "accroc", "dmacdh"]),
                          "STRETCH": m(["dist20", "rsi", "vwapdev"]) - BETA_S * tr}[k]
            else:
                theirs = z[k]
            a, bb = f[k][WARM:], theirs[WARM:]
            ok = np.isfinite(a) & np.isfinite(bb)
            frec.append(dict(ds=nm, array=k, nan_mismatch=int((np.isfinite(a) != np.isfinite(bb)).sum()),
                             max_rel_diff=float(np.max(np.abs(a[ok] - bb[ok]) / np.maximum(1, np.abs(bb[ok]))))))
        n = len(z["px_C"])
        for H in (20, 60):
            cut = WARM + int((n - WARM) * 0.6)
            for seg, idx in (("IS", np.arange(WARM, cut - H)), ("OOS", np.arange(cut, n - H))):
                ok = np.isfinite(f[f"y{H}"][idx]) & z[f"ok{H}"][idx] & (f["A"][idx] > 0)
                for k in REQ:
                    ok &= np.isfinite(z[k][idx])
                for k in L.DIR_FEATS + ["dol"]:
                    ok &= np.isfinite(z["n_" + k][idx])
                r = idx[ok]
                for sig in ("TREND", "MOMCHG", "STRETCH", "dist20", "roc40", "tstat50", "b1"):
                    e9 = t12[(t12.ds == nm) & (t12.H == H) & (t12.seg == seg) & (t12.signal == sig)].iloc[0]
                    rec.append(dict(ds=nm, H=H, seg=seg, signal=sig, n_r10=len(r), n_e9=int(e9.n),
                                    ic_r10=spearmanr(f[sig][r], f[f"y{H}"][r]).statistic, ic_e9=float(e9.ic)))
                if seg == "OOS":
                    y = f[f"y{H}"][r]
                    sy = np.sign(y)
                    Vt = np.column_stack([np.sign(f[k][r]) for k in V10])
                    S = Vt.sum(1)
                    acc = np.array([np.mean(Vt[(Vt[:, i] != 0) & (sy != 0), i] == sy[(Vt[:, i] != 0) & (sy != 0)])
                                    for i in range(10)])
                    pn = 1 / (1 + np.exp(-(np.sign(S) * (Vt @ np.log(acc / (1 - acc))))))
                    mm = (np.abs(S) >= 8) & (sy != 0)
                    th = bk[(bk.ds == nm) & (bk.H == H) & (bk.absS == "ge8")].iloc[0]
                    trec.append(dict(ds=nm, H=H, n_r10=int(mm.sum()), n_e9=int(th.n),
                                     hit_r10=float(np.mean(np.sign(S[mm]) == sy[mm])), hit_e9=float(th.hit),
                                     pnaive_r10=float(pn[mm].mean()), pnaive_e9=float(th.p_naive)))
        if nm in ("BTC_1d", "NQ_L1h", "ES_1h", "6B_5m"):
            Hh, Ll, C, Atr, R = z["px_H"], z["px_L"], z["px_C"], z["A"], z["rsi_raw"]
            for p in (3, 5):
                for H in (20, 60):
                    ok = z[f"ok{H}"] & np.isfinite(z[f"y{H}"]) & (Atr > 0)
                    rows = []
                    for side, X, high in ((-1, Hh, True), (1, Ll, False)):
                        P = _piv(X, p, high)
                        for j in range(1, len(P)):
                            i1, i2 = P[j - 1], P[j]
                            t = i2 + p
                            if t < WARM or t + H > n - 1 or not ok[t] or not (5 <= i2 - i1 <= 60):
                                continue
                            if not (np.isfinite(R[i1]) and np.isfinite(R[i2])):
                                continue
                            if not (X[i2] > X[i1] if high else X[i2] < X[i1]):
                                continue
                            div = R[i2] < R[i1] if high else R[i2] > R[i1]
                            fp = _fpass(Hh, Ll, C, Atr, t, H)
                            rows.append((div, side * z[f"y{H}"][t], fp in (1, -1), fp == side))
                    Ev = pd.DataFrame(rows, columns=["div", "yrev", "dec", "r"])
                    dv, nd = Ev[Ev["div"]], Ev[~Ev["div"]]
                    th = per[(per.ds == nm) & (per.p == p) & (per.H == H)].iloc[0]
                    mine = dict(n_pattern=len(Ev), n_div=len(dv), mean_div=dv.yrev.mean(), mean_nodiv=nd.yrev.mean(),
                                prev_div=dv.r[dv.dec].mean(), prev_nodiv=nd.r[nd.dec].mean())
                    qrec.append(dict(ds=nm, p=p, H=H, **{k + "_r10": v for k, v in mine.items()},
                                     max_abs_diff=max(abs(mine[k] - th[k]) for k in mine)))
    F_, I_, Q_, T_ = pd.DataFrame(frec), pd.DataFrame(rec), pd.DataFrame(qrec), pd.DataFrame(trec)
    I_["diff"] = (I_.ic_r10 - I_.ic_e9).abs()
    F_.to_csv(os.path.join(OUT, "r10_indep_features.csv"), index=False)
    I_.to_csv(os.path.join(OUT, "r10_indep_ic.csv"), index=False)
    Q_.to_csv(os.path.join(OUT, "r10_indep_q4.csv"), index=False)
    T_.to_csv(os.path.join(OUT, "r10_indep_t5.csv"), index=False)
    print("features: arrays", len(F_), "max rel diff", F_.max_rel_diff.max(), "NaN-pattern mismatches", F_.nan_mismatch.sum())
    print("IC: tests", len(I_), "max |diff|", I_["diff"].max(), "row sets identical", bool((I_.n_r10 == I_.n_e9).all()))
    print("Q4: cells", len(Q_), "max |diff|", Q_.max_abs_diff.max())
    print("T5: cells", len(T_), "max |hit diff|", (T_.hit_r10 - T_.hit_e9).abs().max(),
          "max |p_naive diff|", (T_.pnaive_r10 - T_.pnaive_e9).abs().max(), "n identical", bool((T_.n_r10 == T_.n_e9).all()))


# ====================================================================== null calibration
SHAPES = {"cme1h": (6120, 23), "fx5m": (7650, 276), "btc1d": (3295, 1), "cme5m26": (16780, 276)}


def synth(n, bps, rng):
    """GARCH(1,1)-t random walk with 8 sub-steps per bar for OHLC; no mean predictability."""
    sub, om, al, be, nu = 8, 0.02, 0.08, 0.90, 5.0
    s2 = om / (1 - al - be)
    eps = rng.standard_t(nu, size=(n, sub)) / np.sqrt(nu / (nu - 2)) / np.sqrt(sub)
    steps = np.empty((n, sub))
    prev = 0.0
    for i in range(n):
        s2 = om + al * prev * prev + be * s2
        steps[i] = np.sqrt(s2) * eps[i]
        prev = steps[i].sum()
    path = np.cumsum(steps.ravel()).reshape(n, sub) + 1000.0
    C = path[:, -1]
    O = np.r_[1000.0, C[:-1]]
    d = pd.DataFrame({"open": O, "high": np.maximum(path.max(1), O), "low": np.minimum(path.min(1), O), "close": C,
                      "volume": rng.integers(50, 500, n).astype(float)})
    d["anchor"] = np.arange(n) // max(1, bps)
    d["rth"] = (np.arange(n) % max(1, bps)) < max(1, bps) // 3
    return d


def cmd_null(shape, reps, seed):
    rng = np.random.default_rng(seed)
    n, bps = SHAPES[shape]
    L.dol_feature = lambda H, Lw, C, A_, p=3: rng.standard_normal(len(C))  # dol is not under test here
    rec = []
    for _ in range(reps):
        d = synth(n, bps, rng)
        f = L.features(d)
        out = {k: np.asarray(v) for k, v in f.items() if isinstance(v, np.ndarray) and len(v) == n}
        for k in L.DIR_FEATS + ["dol"]:
            out["n_" + k] = L.norm(f[k])
        for H in (20, 60):
            out[f"y{H}"] = L.outcome(f, H)
            out[f"ycont{H}"] = f["sgn20"] * out[f"y{H}"]
            out[f"ok{H}"] = np.ones(n, bool)
        A.add_factors(out, FD)
        for H in (20, 60):
            r = A.rows(out, H, "OOS")
            bbs = {2: A.BB(r, A.block_len(bps, H), seed=H), 4: A.BB(r, max(4 * H, bps), seed=H)}
            for sname, (kind, x, y) in A.signals(out, H).items():
                if sname == "dol":
                    continue
                row = dict(shape=shape, H=H, signal=sname, n=len(r))
                for mult, bb in bbs.items():
                    est, dist = bb.ic(x[r], y[r])
                    st = A.stat(est, dist)
                    row["ic"] = est
                    row[f"se{mult}"] = float(np.nanstd(dist, ddof=1))
                    row[f"ex0_{mult}"] = bool(st["lo"] > 0 or st["hi"] < 0)
                    row[f"nb{mult}"] = bb.nb
                rec.append(row)
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(OUT, f"r10_null_{shape}_{seed}.csv"), index=False)
    print(shape, reps, df.groupby("H")[["ex0_2", "ex0_4"]].mean().round(3).to_dict())


def cmd_calib():
    d = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(OUT, "r10_null_*_*.csv"))])
    g = d.groupby(["shape", "H", "signal"]).agg(reps=("ic", "size"), sd_null=("ic", "std"),
                                                se_boot_med=("se2", "median"), size_reg=("ex0_2", "mean"),
                                                size_4H=("ex0_4", "mean"), nb=("nb2", "median")).reset_index()
    g["ratio"] = g.sd_null / g.se_boot_med
    g.to_csv(os.path.join(OUT, "r10_null_calibration.csv"), index=False)
    s = g.groupby(["shape", "H"]).agg(reps=("reps", "first"), nb=("nb", "first"), size_reg=("size_reg", "mean"),
                                      size_4H=("size_4H", "mean"), ratio_med=("ratio", "median"),
                                      ratio_min=("ratio", "min"), ratio_max=("ratio", "max")).round(3)
    print(s.to_string())
    o = pd.read_csv(os.path.join(OUT, "res_t12_oos_judged.csv"))
    shp = {"ES_1h": "cme1h", "YM_1h": "cme1h", "RTY_1h": "cme1h", "6E_5m": "fx5m", "6B_5m": "fx5m", "BTC_1d": "btc1d",
           "NQ_5m26": "cme5m26", "ES_5m": "cme5m26", "YM_5m": "cme5m26", "RTY_5m": "cme5m26"}
    o["shape"] = o.ds.map(shp)
    o = o.merge(g[["shape", "H", "signal", "sd_null"]], on=["shape", "H", "signal"], how="left")
    o["z_null"] = o.ic / o.sd_null
    cal = o.sd_null.notna()
    o["p_cal"] = np.where(cal, 2 * NORM.sf(np.abs(o.z_null)), o.pz)
    o["ex0_cal"] = np.where(cal, np.abs(o.z_null) > 1.96, (o.lo > 0) | (o.hi < 0))
    o["bh_cal"] = False
    for H in (20, 60):
        k = o.H == H
        o.loc[k, "bh_cal"] = L.bh(o.loc[k, "p_cal"].values, 0.10)
    o["pic_cal"] = o.ex0_cal & o.same_sign & o.bh_cal
    o.to_csv(os.path.join(OUT, "r10_rejudged_oos.csv"), index=False)
    print("P-IC E9:", o.groupby("H").pic.sum().to_dict(), " P-IC calibrated:", o.groupby("H").pic_cal.sum().to_dict())
    P = o[o.pic][["ds", "H", "signal", "ic", "lo", "hi", "sd_null", "z_null", "pz", "p_cal", "pic_cal"]]
    print(P.sort_values("z_null").round(4).to_string())
    print("min calibrated p among E9 P-ICs:", P.p_cal.min(), " BH bar for rank 1 at m = 570, q = 0.10:", 0.10 / 570)
    c = o[cal].copy()
    c["z_e9"] = c.ic / ((c.hi - c.lo) / 3.92)
    zs = c.groupby(["H", "shape"]).apply(lambda q: pd.Series(dict(
        tests=len(q), e9_absz_gt196=float(np.mean(np.abs(q.z_e9) > 1.96)),
        cal_absz_gt196=float(np.mean(np.abs(q.z_null) > 1.96)), e9_ci_ex0=float(q.ci_ex0.mean()))), include_groups=False)
    zs.to_csv(os.path.join(OUT, "r10_zrates_calibrated.csv"))
    print(zs.round(3).to_string())
    # as-registered robustness (B9): substitute the @reg OOS rows of the 9 repaired datasets, judge as E9 did and
    # with the calibrated SD
    reg = pd.read_csv(os.path.join(OUT, "res_t12_asregistered.csv"))
    ro = reg[reg.seg == "OOS"].copy()
    ri = reg[reg.seg == "IS"][["ds", "H", "signal", "ic"]].rename(columns={"ic": "ic_is"})
    ro = ro.merge(ri, on=["ds", "H", "signal"], how="left")
    ro["ds"] = ro.ds.str.replace("@reg", "", regex=False)
    keep = o[~o.ds.isin(ro.ds.unique())][ro.columns.intersection(o.columns)]
    J = pd.concat([keep, ro[keep.columns]], ignore_index=True)
    J["shape"] = J.ds.map(shp)
    J = J.merge(g[["shape", "H", "signal", "sd_null"]], on=["shape", "H", "signal"], how="left")
    J["same_sign"] = np.sign(J.ic) == np.sign(J.ic_is)
    J["ci_ex0"] = (J.lo > 0) | (J.hi < 0)
    calj = J.sd_null.notna()
    J["p_cal"] = np.where(calj, 2 * NORM.sf(np.abs(J.ic / J.sd_null)), J.pz)
    J["ex0_cal"] = np.where(calj, np.abs(J.ic / J.sd_null) > 1.96, J.ci_ex0)
    J["bh"] = False
    J["bh_cal"] = False
    for H in (20, 60):
        k = J.H == H
        J.loc[k, "bh"] = L.bh(J.loc[k, "pz"].values, 0.10)
        J.loc[k, "bh_cal"] = L.bh(J.loc[k, "p_cal"].values, 0.10)
    J["pic"] = J.ci_ex0 & J.same_sign & J.bh
    J["pic_cal"] = J.ex0_cal & J.same_sign & J.bh_cal
    J.to_csv(os.path.join(OUT, "r10_rejudged_asregistered.csv"), index=False)
    print("as-registered: P-IC E9 rule:", J.groupby("H").pic.sum().to_dict(), " calibrated:",
          J.groupby("H").pic_cal.sum().to_dict())


def _hac_se(x, y, Lb):
    u, v = rankdata(x), rankdata(y)
    u, v = (u - u.mean()) / u.std(), (v - v.mean()) / v.std()
    r = np.mean(u * v)
    z = u * v - 0.5 * r * (u * u + v * v)
    z = z - z.mean()
    n = len(z)
    lrv = z @ z / n
    for k in range(1, Lb + 1):
        lrv += 2 * (1 - k / (Lb + 1)) * (z[k:] @ z[:-k]) / n
    return r, np.sqrt(max(lrv, 0) / n)


def cmd_placebo():
    o = pd.read_csv(os.path.join(OUT, "res_t12_oos_judged.csv"))
    T = pd.read_csv(os.path.join(OUT, "res_t12_primary.csv"))
    F = A.load_all(["YM_1h", "ES_1h", "RTY_1h", "6B_5m", "NQ_L1h", "BTC_1h"])
    for k in F:
        A.add_factors(F[k], FD)
    hac = []
    for _, row in o[o.pic].iterrows():
        f = F[row.ds]
        H = int(row.H)
        r = A.rows(f, H, "OOS")
        kind, x, y = A.signals(f, H)[row.signal]
        ic, s2 = _hac_se(x[r], y[r], 2 * H)
        _, s4 = _hac_se(x[r], y[r], 4 * H)
        hac.append(dict(ds=row.ds, H=H, signal=row.signal, ic=ic, se_boot=(row.hi - row.lo) / 3.92, se_hac2H=s2,
                        se_hac4H=s4))
    hac = pd.DataFrame(hac)
    hac.to_csv(os.path.join(OUT, "r10_hac.csv"), index=False)
    print("HAC: median se_hac4H / se_boot =", round(float((hac.se_hac4H / hac.se_boot).median()), 3))
    cal = pd.read_csv(os.path.join(OUT, "r10_null_calibration.csv"))

    def pear(a, b):
        a = a - a.mean()
        b = b - b.mean()
        return (a @ b) / np.sqrt((a @ a) * (b @ b))
    rec = []
    H = 60
    for ds in ("YM_1h", "ES_1h", "RTY_1h"):
        f = F[ds]
        r = A.rows(f, H, "OOS")
        m = len(r)
        for sig in ("TREND", "tstat50", "dist20", "slope20", "roc40", "macd", "roc10", "tstat20"):
            rx = rankdata(f[sig][r])
            e = T[(T.ds == ds) & (T.H == H) & (T.seg == "OOS") & (T.signal == sig)].iloc[0]
            c = cal[(cal["shape"] == "cme1h") & (cal.H == H) & (cal.signal == sig)]
            for src in ("NQ_L1h", "BTC_1h"):
                yy = F[src][f"y{H}"]
                ics = np.array([pear(rx, rankdata(yy[s:s + m])) for s in range(WARM, len(yy) - H - m, 10)
                                if np.isfinite(yy[s:s + m]).all()])
                rec.append(dict(ds=ds, signal=sig, placebo_y=src, n=m, windows=len(ics), ic_obs=float(e.ic),
                                se_boot=float((e.hi - e.lo) / 3.92), sd_placebo=float(ics.std()),
                                sd_sim=float(c.sd_null.iloc[0]) if len(c) else np.nan,
                                p_placebo=float(np.mean(np.abs(ics) >= abs(e.ic)))))
    P = pd.DataFrame(rec)
    P.to_csv(os.path.join(OUT, "r10_placebo.csv"), index=False)
    print(P.round(4).to_string())
    # all 38 signals of the three CME 1h datasets at H = 60: placebo SD (vectorised over outcome windows), then the
    # P-IC rule re-judged with p from each test's own real-data placebo SD (the smaller of the two sources, i.e. the
    # lenient choice); other datasets keep the simulated-null p (r10_rejudged_oos.csv).
    rj = pd.read_csv(os.path.join(OUT, "r10_rejudged_oos.csv"))
    full = []
    for ds in ("YM_1h", "ES_1h", "RTY_1h"):
        f = F[ds]
        r = A.rows(f, H, "OOS")
        m = len(r)
        sig = A.signals(f, H)
        for src in ("NQ_L1h", "BTC_1h"):
            for yk in ("y", "ycont"):
                yy = F[src][f"{yk}{H}"]
                starts = [s for s in range(WARM, len(yy) - H - m, 10) if np.isfinite(yy[s:s + m]).all()]
                RY = np.vstack([rankdata(yy[s:s + m]) for s in starts])
                RY -= RY.mean(1, keepdims=True)
                RY /= np.sqrt((RY * RY).sum(1, keepdims=True))
                for sname, (kind, x, _) in sig.items():
                    if (kind == "T1u") != (yk == "ycont"):
                        continue
                    rx = rankdata(x[r])
                    rx = (rx - rx.mean()) / np.sqrt(((rx - rx.mean()) ** 2).sum())
                    ics = RY @ rx
                    full.append(dict(ds=ds, H=H, signal=sname, placebo_y=src, windows=len(starts),
                                     sd_placebo=float(ics.std())))
    FP = pd.DataFrame(full)
    FP.to_csv(os.path.join(OUT, "r10_placebo_all.csv"), index=False)
    w = FP.pivot_table(index=["ds", "H", "signal"], columns="placebo_y", values="sd_placebo").reset_index()
    w["min2"] = w[["NQ_L1h", "BTC_1h"]].min(axis=1)
    w["mean2"] = w[["NQ_L1h", "BTC_1h"]].mean(axis=1)
    rj = rj.merge(w, on=["ds", "H", "signal"], how="left")
    rj.to_csv(os.path.join(OUT, "r10_rejudged_placebo.csv"), index=False)
    sens = []
    for lab, col in (("E9 block bootstrap (as reported)", None), ("simulated GARCH null SD", "sd_null"),
                     ("placebo SD, NQ_L1h outcomes", "NQ_L1h"), ("placebo SD, BTC_1h outcomes", "BTC_1h"),
                     ("placebo SD, mean of the two", "mean2"), ("placebo SD, smaller of the two", "min2")):
        if col is None:
            pic = rj.pic.values
        else:
            sd = np.where(rj[col].notna(), rj[col], np.nan) if col != "sd_null" else rj.sd_null.values
            use = np.isfinite(sd)
            z = rj.ic.values / np.where(use, sd, 1.0)
            p = np.where(use, 2 * NORM.sf(np.abs(z)), rj.p_cal.values)
            ex = np.where(use, np.abs(z) > 1.96, rj.ex0_cal.values)
            bh = np.zeros(len(rj), bool)
            for h in (20, 60):
                k = (rj.H == h).values
                bh[k] = L.bh(p[k], 0.10)
            pic = ex & rj.same_sign.values & bh
        sel = rj[pic]
        sens.append(dict(variant=lab, pic_H20=int((sel.H == 20).sum()), pic_H60=int((sel.H == 60).sum()),
                         by_ds=";".join(f"{k}:{v}" for k, v in sel.groupby("ds").size().items()),
                         useful_rule_met=bool(sel.groupby(["H", "signal"]).apply(
                             lambda g: (g.ds.nunique() >= 3) and (g.group.nunique() >= 2), include_groups=False).any())
                         if len(sel) else False))
    S = pd.DataFrame(sens)
    S.to_csv(os.path.join(OUT, "r10_pic_sensitivity.csv"), index=False)
    print(S.to_string())
    k = rj.sd_null.notna() & rj.BTC_1h.notna()
    print("placebo SD / simulated SD over the 111 CME 1h H = 60 tests: NQ",
          (rj.NQ_L1h[k] / rj.sd_null[k]).quantile([0, .5, 1]).round(3).tolist(), " BTC",
          (rj.BTC_1h[k] / rj.sd_null[k]).quantile([0, .5, 1]).round(3).tolist())
    q = rj[rj.pic & rj.BTC_1h.notna()]
    print("over the 23 CME P-ICs: BTC placebo SD / E9 bootstrap SE",
          (q.BTC_1h / ((q.hi - q.lo) / 3.92)).quantile([0, .5, 1]).round(2).tolist(),
          " |z| E9", (q.ic / ((q.hi - q.lo) / 3.92)).abs().quantile([0, 1]).round(2).tolist(),
          " |z| sim", (q.ic / q.sd_null).abs().quantile([0, 1]).round(2).tolist(),
          " |z| BTC placebo", (q.ic / q.BTC_1h).abs().quantile([0, 1]).round(2).tolist())


# ====================================================================== data cross-checks (R10, second pass)
def _hourly(nm):
    """(t_ns ET, close, open) of a stored E9 dataset; 5m series are bucketed to ET clock hours (last close)."""
    z = np.load(os.path.join(OUT, f"feat_{nm}.npz"))
    s = pd.DataFrame({"t": pd.to_datetime(z["t_ns"]), "c": z["px_C"], "o": z["px_O"], "a": z["A"]})
    if nm.endswith("5m") or nm.endswith("5m26"):
        s["t"] = s.t.dt.floor("1h")
        s = s.groupby("t").agg(c=("c", "last"), o=("o", "first"), a=("a", "last")).reset_index()
    return s.set_index("t")


def _ret(s):
    """close-to-close log return over consecutive clock hours only"""
    r = np.log(s.c).diff()
    gap = s.index.to_series().diff() == pd.Timedelta(hours=1)
    return r[gap.values]


def cmd_data():
    rec = []
    # (a) same symbol, two vendor files: repaired 1h vs 1-minute-derived 5m bucketed to 1h (2026-01-20 .. 04-15)
    for sym, five in (("ES", "ES_5m"), ("YM", "YM_5m"), ("RTY", "RTY_5m")):
        a, b = _ret(_hourly(f"{sym}_1h")), _ret(_hourly(five))
        j = a.index.intersection(b.index)
        j = j[(j < pd.Timestamp("2026-03-15 17:00")) | (j > pd.Timestamp("2026-03-15 20:00"))]  # roll hour
        d = (a[j] - b[j]).abs()
        sc = np.median(np.abs(b[j])) / 0.6745
        rec.append(dict(check="same_symbol_1h_vs_1m", ds=f"{sym}_1h", n=len(j), corr=float(np.corrcoef(a[j], b[j])[0, 1]),
                        n_diff_gt_1sd=int((d > sc).sum()), max_diff_sd=float(d.max() / sc),
                        worst=str(d.idxmax())))
    # (b) cross-instrument residual outliers in the repaired 1h files, by segment (E9 split, H = 60)
    R = {s: _ret(_hourly(f"{s}_1h")) for s in ("ES", "YM", "RTY")}
    for s, ref in (("YM", "ES"), ("RTY", "ES"), ("ES", "YM")):
        z = np.load(os.path.join(OUT, f"feat_{s}_1h.npz"))
        n = len(z["px_C"])
        cut_t = pd.to_datetime(z["t_ns"][WARM + int((n - WARM) * 0.6)])
        j = R[s].index.intersection(R[ref].index)
        x, y = R[ref][j].values, R[s][j].values
        b = np.median(y * x) / np.median(x * x) if np.median(x * x) > 0 else 1.0
        b = np.polyfit(x, y, 1)[0]
        e = y - b * x
        sc = np.median(np.abs(e - np.median(e))) / 0.6745
        big = np.abs(e) > 8 * sc
        # interleaving signature: a residual jump followed at once by an opposite jump (both > 6 sd)
        es = pd.Series(e, index=j)
        nxt = es.shift(-1)
        adj = pd.Series(j, index=j).diff().shift(-1) == pd.Timedelta(hours=1)
        jb = ((es.abs() > 6 * sc) & (nxt.abs() > 6 * sc) & (np.sign(es) != np.sign(nxt)) & adj).values
        for seg, m in (("IS", j < cut_t), ("OOS", j >= cut_t)):
            rec.append(dict(check="cross_instrument_resid_gt8sd", ds=f"{s}_1h~{ref}_1h", seg=seg, n=int(m.sum()),
                            n_jump_back_6sd=int((jb & m).sum()),
                            corr=float(np.corrcoef(x[m], y[m])[0, 1]), n_out=int((big & m).sum()),
                            worst=";".join(str(t)[:16] for t in j[big & m][:6])))
    # (c) NQ_L back-adjustment: largest |open - previous close| / ATR in NQ_L1h, and where they fall
    z = np.load(os.path.join(OUT, "feat_NQ_L1h.npz"))
    g = np.abs(z["px_O"][1:] - z["px_C"][:-1]) / z["A"][:-1]
    t = pd.to_datetime(z["t_ns"][1:])
    o = np.argsort(-np.nan_to_num(g))[:8]
    rec.append(dict(check="NQ_L1h_top_gaps_ATR", ds="NQ_L1h", n=len(g),
                    worst=";".join(f"{str(t[i])[:13]}:{g[i]:.1f}" for i in o)))
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(OUT, "r10_data_checks.csv"), index=False)
    print(df.to_string())


def cmd_rerun(other):
    """fresh end-to-end rerun of E9 (all 24 feature files, then every pre-registered analysis) into <other>;
    the stored out/ is not touched. Then run: r10_verify.py compare <other>"""
    import e9feat
    os.makedirs(other, exist_ok=True)
    L.OUT = other
    A.OUT = other
    for nm in L.DATASETS + [x + "@reg" for x in L.REPAIRED]:
        e9feat.build(nm)
    A.main()


def cmd_compare(other):
    """compare every stored res_*/x*_ table with the same file from a fresh end-to-end rerun in <other>"""
    rec = []
    for p in sorted(glob.glob(os.path.join(OUT, "res_*.csv")) + glob.glob(os.path.join(OUT, "res_*.json"))):
        q = os.path.join(other, os.path.basename(p))
        if not os.path.exists(q):
            rec.append(dict(file=os.path.basename(p), status="missing in rerun"))
            continue
        if p.endswith(".json"):
            a, b = json.load(open(p)), json.load(open(q))
            fa = pd.json_normalize(a).select_dtypes("number").to_numpy(float).ravel()
            fb = pd.json_normalize(b).select_dtypes("number").to_numpy(float).ravel()
            rec.append(dict(file=os.path.basename(p), status="ok", rows=1, max_abs_diff=float(np.max(np.abs(fa - fb))),
                            nonnum_equal=True))
            continue
        a, b = pd.read_csv(p), pd.read_csv(q)
        if a.shape != b.shape:
            rec.append(dict(file=os.path.basename(p), status=f"shape {a.shape} vs {b.shape}"))
            continue
        num = a.select_dtypes("number").columns
        oth = [c for c in a.columns if c not in num]
        d = np.abs(a[num].to_numpy(float) - b[num].to_numpy(float))
        same_nan = (np.isnan(a[num].to_numpy(float)) == np.isnan(b[num].to_numpy(float))).all()
        rec.append(dict(file=os.path.basename(p), status="ok", rows=len(a), max_abs_diff=float(np.nanmax(d)) if d.size else 0.0,
                        nan_pattern_equal=bool(same_nan), nonnum_equal=bool(a[oth].astype(str).equals(b[oth].astype(str)))))
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(OUT, "r10_rerun_compare.csv"), index=False)
    print(df.to_string())


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "rerun":
        cmd_rerun(sys.argv[2])
    elif cmd == "compare":
        cmd_compare(sys.argv[2])
    elif cmd == "data":
        cmd_data()
    elif cmd == "indep":
        cmd_indep()
    elif cmd == "null":
        cmd_null(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "calib":
        cmd_calib()
    elif cmd == "placebo":
        cmd_placebo()
    else:
        raise SystemExit(__doc__)
