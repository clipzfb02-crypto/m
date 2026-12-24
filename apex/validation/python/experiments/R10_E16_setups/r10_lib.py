"""R10 helpers: an independently written circular moving-block bootstrap over trading days."""
import numpy as np


def boot(x, days, B=2000, block=5, seed=12345):
    """Independent circular moving-block bootstrap over the sorted unique days (different seed / B than E16)."""
    x = np.asarray(x, float); d = np.asarray(days).astype("datetime64[D]")
    m = np.isfinite(x); x = x[m]; d = d[m]
    u, inv = np.unique(d, return_inverse=True)
    nd = len(u)
    s = np.zeros(nd); c = np.zeros(nd)
    np.add.at(s, inv, x); np.add.at(c, inv, 1)
    rng = np.random.default_rng(seed)
    nb = -(-nd // block)
    st = rng.integers(0, nd, size=(B, nb))
    idx = ((st[:, :, None] + np.arange(block)) % nd).reshape(B, -1)[:, :nd]
    bs = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(mean=float(x.mean()), lo=float(lo), hi=float(hi), p_le0=float((bs <= 0).mean()), n=int(len(x)))
