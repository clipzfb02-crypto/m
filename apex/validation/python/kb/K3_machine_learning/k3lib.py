"""K3 machine learning: shared data loading, causal features, targets, metrics (see PREREG.md T1)."""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))  # apex/validation/python
import apexdata  # noqa: E402

H = 20
WARM = 600
DATASETS = {
    "NQL_1h": dict(sym="NQL", tf="1h", adjust=None, start=None),
    "ES_1h": dict(sym="ES", tf="1h", adjust="panama", start=None),
    "CL_1h": dict(sym="CL", tf="1h", adjust="panama", start=None),
    "BTC_1h": dict(sym="BTC", tf="1h", adjust=None, start="2017-01-01"),
    "NQL_5m": dict(sym="NQL", tf="5m", adjust=None, start="2024-06-01"),
}
BASE = ["ret1", "ret5", "ret20", "ema20d", "ema100d", "rsi", "lvr", "rng", "hi50d", "lo50d", "ser20", "rvol", "hs", "hc"]


def load(name):
    s = DATASETS[name]
    d = apexdata.load(s["sym"], s["tf"], clean=True, adjust=s["adjust"], start=s["start"])
    d = d.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)
    d["volume"] = d["volume"].fillna(0.0)
    ts = pd.to_datetime(d["time"], unit="ms", utc=True)
    if s["sym"] == "BTC":
        day = ts.dt.floor("D")
    else:
        et = ts.dt.tz_convert("America/New_York")
        day = (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.floor("D")
    d["day"] = pd.factorize(day)[0]
    d["hour"] = ts.dt.hour
    return d


def rma(x, n):
    out = np.full(len(x), np.nan)
    a = 1.0 / n
    s = np.nan
    for i, v in enumerate(x):
        if np.isnan(v):
            out[i] = s
            continue
        if np.isnan(s):
            s = v
        else:
            s = a * v + (1 - a) * s
        out[i] = s
    return out


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def features(d):
    o, h, l, c, v = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    A = rma(tr, 14)
    A100 = rma(tr, 100)
    f = pd.DataFrame(index=d.index)
    cs = pd.Series(c)
    f["ret1"] = (c - pc) / A
    f["ret5"] = (c - cs.shift(5).to_numpy()) / A
    f["ret20"] = (c - cs.shift(20).to_numpy()) / A
    f["ema20d"] = (c - ema(c, 20)) / A
    f["ema100d"] = (c - ema(c, 100)) / A
    dc = np.r_[0.0, np.diff(c)]
    up = rma(np.maximum(dc, 0), 14)
    dn = rma(np.maximum(-dc, 0), 14)
    f["rsi"] = 100 - 100 / (1 + up / np.where(dn == 0, np.nan, dn)) - 50
    f["rsi"] = f["rsi"].fillna(50.0)
    f["lvr"] = np.log(A / A100)
    f["rng"] = (h - l) / A
    f["hi50d"] = (pd.Series(h).rolling(50).max().to_numpy() - c) / A
    f["lo50d"] = (c - pd.Series(l).rolling(50).min().to_numpy()) / A
    path = pd.Series(np.abs(dc)).rolling(20).sum().to_numpy()
    f["ser20"] = (c - cs.shift(20).to_numpy()) / np.where(path == 0, np.nan, path)
    f["rvol"] = np.log((v + 1) / (pd.Series(v).rolling(100).mean().to_numpy() + 1))
    hr = d["hour"].to_numpy()
    f["hs"] = np.sin(2 * np.pi * hr / 24)
    f["hc"] = np.cos(2 * np.pi * hr / 24)
    aux = dict(o=o, h=h, l=l, c=c, A=A)
    return f, aux


def targets(aux):
    c, o = aux["c"], aux["o"]
    n = len(c)
    fut = np.full(n, np.nan)
    fut[: n - H] = c[H:]
    yD = np.where(fut > c, 1.0, np.where(fut < c, 0.0, np.nan))
    yD[np.isnan(fut)] = np.nan
    yO = np.where(fut > o, 1.0, np.where(fut < o, 0.0, np.nan))  # L9 leaky (entry at the open of t)
    yO[np.isnan(fut)] = np.nan
    o1 = np.r_[o[1:], np.nan]
    yN = np.where(fut > o1, 1.0, np.where(fut < o1, 0.0, np.nan))  # L9 clean (entry at the next open)
    yN[np.isnan(fut) | np.isnan(o1)] = np.nan
    r = np.r_[np.nan, np.diff(np.log(c))]
    r2 = np.nan_to_num(r ** 2)
    cs = np.cumsum(r2)
    back = np.full(n, np.nan)
    back[H:] = cs[H:] - cs[:-H]  # sum r^2 over t-19..t
    fwd = np.full(n, np.nan)
    fwd[: n - H] = cs[H:] - cs[: n - H]  # sum over t+1..t+H
    thr = pd.Series(back).rolling(500).median().to_numpy()
    yV = np.where(np.isnan(fwd) | np.isnan(thr), np.nan, (fwd > thr).astype(float))
    return dict(D=yD, O=yO, N=yN, V=yV, r=r)


def clipp(p):
    return np.clip(p, 0.005, 0.995)


def logloss(y, p):
    p = clipp(p)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def auc(y, p):
    """Mann-Whitney AUC with average ranks for ties (identical to sklearn roc_auc_score; faster in bootstraps)."""
    y = np.asarray(y)
    n1 = int(np.sum(y == 1))
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(p)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def block_ids(day, bpd):
    """day-block ids for the bootstrap: block = ceil(H / bars-per-day) + 1 days."""
    bdays = int(np.ceil(H / max(bpd, 1))) + 1
    u, inv = np.unique(day, return_inverse=True)
    return inv // bdays


def paired_boot(y, pa, pb, blocks, stat="auc", reps=1000, seed=0):
    """Bootstrap CI of stat(pb) - stat(pa) by resampling blocks. Returns (diff, lo, hi, p_two_sided)."""
    rng = np.random.default_rng(seed)
    ub, inv = np.unique(blocks, return_inverse=True)
    idx_by = [np.flatnonzero(inv == k) for k in range(len(ub))]
    f = auc if stat == "auc" else (lambda yy, pp: -logloss(yy, pp))
    d0 = f(y, pb) - f(y, pa)
    ds = []
    for _ in range(reps):
        pick = rng.integers(0, len(ub), len(ub))
        ii = np.concatenate([idx_by[k] for k in pick])
        if len(np.unique(y[ii])) < 2:
            continue
        ds.append(f(y[ii], pb[ii]) - f(y[ii], pa[ii]))
    ds = np.array(ds)
    p = 2 * min(np.mean(ds <= 0), np.mean(ds >= 0))
    return d0, float(np.quantile(ds, 0.025)), float(np.quantile(ds, 0.975)), float(min(1.0, p))
