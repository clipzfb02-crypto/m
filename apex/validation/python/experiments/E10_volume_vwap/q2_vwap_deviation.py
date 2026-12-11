"""E10 Q2: session VWAP deviation -> forward return (pre-registration A4).
y = sign(z) * (C[t+H] - C[t]) / ATR[t]; negative = reversion toward VWAP.
Deviation D1 (documented in section D): for H2.2 the regression uses the unsigned forward return
r = (C[t+H] - C[t]) / ATR[t] on the signed distances (a_vwap, a_twap, a_ema); regressing y = sign(z)*r on signed
distances is degenerate (a symmetric reversion r = b*a gives y = b*|a|, uncorrelated with signed a).
"""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402

OUT = L.OUT + "q2_vwap_deviation.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def feats(d, H):
    d = d.copy()
    tp = (d.high + d.low + d.close) / 3.0
    v = d.volume.astype(float)
    g = d.sess
    cv = v.groupby(g).cumsum(); cpv = (tp * v).groupby(g).cumsum(); cp2v = (tp * tp * v).groupby(g).cumsum()
    d["vwap"] = cpv / cv
    var = cp2v / cv - d.vwap ** 2
    d["sig"] = np.sqrt(np.clip(var, 0, None))
    d["nb"] = d.groupby(g).cumcount() + 1
    d["twap"] = tp.groupby(g).cumsum() / d.nb
    d["ema"] = d.close.ewm(span=20, adjust=False).mean()
    d["A"] = L.atr(d)
    d["A100"] = L.atr(d, 100)
    d["z"] = (d.close - d.vwap) / d.sig
    for k in ["vwap", "twap", "ema"]:
        d["a_" + k] = ((d.close - d[k]) / d.A).clip(-10, 10)
    c = d.close.values; seg = d.seg.values; n = len(d)
    fwd = np.full(n, np.nan)
    idx = np.arange(n - H)
    ok = seg[idx + H] == seg[idx]
    fwd[idx[ok]] = (c[idx[ok] + H] - c[idx[ok]])
    d["r"] = fwd / d.A
    d["y"] = np.sign(d.z) * d.r
    valid = (d.nb >= 6) & (d.sig > 0) & d.A.notna() & d.A100.notna() & d.r.notna() & cv.gt(0)
    return d[valid].copy()


def ols_boot(X, y, blocks, n_boot=2000, seed=11):
    rng = np.random.default_rng(seed)
    ub, inv = np.unique(blocks, return_inverse=True); nb = len(ub); k = X.shape[1]
    XtX = np.zeros((nb, k, k)); Xty = np.zeros((nb, k))
    for j in range(k):
        Xty[:, j] = np.bincount(inv, weights=X[:, j] * y, minlength=nb)
        for m in range(j, k):
            s = np.bincount(inv, weights=X[:, j] * X[:, m], minlength=nb)
            XtX[:, j, m] = s; XtX[:, m, j] = s
    beta = np.linalg.solve(XtX.sum(0), Xty.sum(0))
    bs = np.empty((n_boot, k))
    for b in range(n_boot):
        w = np.bincount(rng.integers(0, nb, nb), minlength=nb).astype(float)
        bs[b] = np.linalg.solve((w[:, None, None] * XtX).sum(0), (w[:, None] * Xty).sum(0))
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    p = 2 * np.minimum((bs <= 0).mean(0), (bs >= 0).mean(0))
    return beta, lo, hi, np.maximum(p, 1.0 / n_boot)


def run(name, d, H, cuts_vol=None, primary=False, splits=("IS", "OOS")):
    F = feats(d, H)
    F["vr"] = F.A / F.A100
    if cuts_vol is None:
        src = F[F.split == "IS"] if (F.split == "IS").any() else F
        cuts_vol = tuple(np.nanpercentile(src.vr.values, [100 / 3, 200 / 3]))
    res = {}
    for sp in splits:
        X = F[F.split == sp] if sp != "ALL" else F
        if len(X) == 0:
            continue
        ext = X[X.z.abs() >= 2]
        e1 = L.block_boot_mean(ext.y.values, ext.blk.values, 2000)
        # H2.2
        Xm = np.c_[np.ones(len(X)), X.a_vwap.values, X.a_twap.values, X.a_ema.values]
        beta, lo, hi, p = ols_boot(Xm, X.r.values, X.blk.values)
        # H2.3
        lowv = (ext.vr <= cuts_vol[0]).values; highv = (ext.vr > cuts_vol[1]).values
        m = lowv | highv
        e3 = L.block_boot_diff(ext.y.values[m], highv[m], ext.blk.values[m], 2000)
        res[sp] = (e1, (beta, lo, hi, p), e3, len(X), len(ext), int(highv.sum()), int(lowv.sum()))
        say(f"  {name:12s} {sp:3s} H={H}: bars {len(X)}, |z|>=2 n={len(ext)} ({len(ext)/len(X)*100:.1f}%)")
        say(f"     H2.1 mean y(|z|>=2) = {e1[0]:+.4f} ATR [{e1[1]:+.4f}, {e1[2]:+.4f}] p={e1[4]:.3f}")
        say(f"     H2.2 r ~ a_vwap + a_twap + a_ema: b_vwap {beta[1]:+.4f} [{lo[1]:+.4f}, {hi[1]:+.4f}] p={p[1]:.3f}; "
            f"b_twap {beta[2]:+.4f} [{lo[2]:+.4f}, {hi[2]:+.4f}]; b_ema {beta[3]:+.4f} [{lo[3]:+.4f}, {hi[3]:+.4f}]")
        say(f"     H2.3 y(|z|>=2) high-vol minus low-vol tercile = {e3[0]:+.4f} ATR [{e3[1]:+.4f}, {e3[2]:+.4f}] p={e3[4]:.3f}"
            f" (n_high {int(highv.sum())}, n_low {int(lowv.sum())})")
        if primary or sp in ("OOS", "REP"):
            # |z| buckets
            for lo_z, hi_z in [(0, 1), (1, 2), (2, 3), (3, 99)]:
                b = X[(X.z.abs() >= lo_z) & (X.z.abs() < hi_z)]
                if len(b) > 50:
                    eb = L.block_boot_mean(b.y.values, b.blk.values, 500)
                    say(f"       |z| in [{lo_z},{hi_z}): n={len(b)} mean y {eb[0]:+.4f} [{eb[1]:+.4f}, {eb[2]:+.4f}]")
            # a_vwap (ATR) buckets for comparison with price-only
            for k in ["a_vwap", "a_twap", "a_ema"]:
                b = X[X[k].abs() >= 2]
                if len(b) > 50:
                    yy = np.sign(b[k].values) * b.r.values
                    eb = L.block_boot_mean(yy, b.blk.values, 500)
                    say(f"       |{k}|>=2 ATR: n={len(b)} mean sign*r {eb[0]:+.4f} [{eb[1]:+.4f}, {eb[2]:+.4f}]")
    return res, cuts_vol, F


def tod_table(F, sp):
    X = F[(F.split == sp) & (F.z.abs() >= 2)]
    hr = X.ts.dt.hour + X.ts.dt.minute / 60.0
    buckets = {"Asia 18-03": (hr >= 18) | (hr < 3), "London 03-09:30": (hr >= 3) & (hr < 9.5),
               "RTH open 09:30-11": (hr >= 9.5) & (hr < 11), "RTH mid 11-14": (hr >= 11) & (hr < 14),
               "RTH late 14-16": (hr >= 14) & (hr < 16), "post 16-17": (hr >= 16) & (hr < 17)}
    ps = []; rows = []
    for k, m in buckets.items():
        b = X[m.values]
        if len(b) < 50:
            continue
        eb = L.block_boot_mean(b.y.values, b.blk.values, 1000)
        rows.append((k, len(b), eb)); ps.append(eb[4])
    adj = L.bh(ps)
    for (k, nn, eb), pa in zip(rows, adj):
        say(f"     {k:18s} n={nn:6d} mean y {eb[0]:+.4f} [{eb[1]:+.4f}, {eb[2]:+.4f}] p_BH={pa:.3f}")


def main():
    say("E10 Q2 session VWAP deviation; y = sign(z)*(C[t+H]-C[t])/ATR (negative = reversion)")
    for name, d, fut in C.datasets("primary"):
        say(f"\n== {name} PRIMARY")
        res, cv, F = run(name, d, 12, primary=True)
        fam = []
        e1o, rego, e3o = res["OOS"][0], res["OOS"][1], res["OOS"][2]
        e1i, regi, e3i = res["IS"][0], res["IS"][1], res["IS"][2]
        ps = [e1o[4], rego[3][1], e3o[4]]
        adj = L.holm(ps)
        p21 = (e1o[1] > 0 or e1o[2] < 0) and np.sign(e1o[0]) == np.sign(e1i[0]) and abs(e1o[0]) >= 0.05 and adj[0] < 0.05
        p22 = (rego[1][1] > 0 or rego[2][1] < 0) and np.sign(rego[0][1]) == np.sign(regi[0][1]) and adj[1] < 0.05
        p23 = (e3o[1] > 0 or e3o[2] < 0) and np.sign(e3o[0]) == np.sign(e3i[0]) and adj[2] < 0.05
        say("\n  PRIMARY FAMILY (N1 5m OOS, H=12, Holm over 3):")
        say(f"   H2.1 mean y(|z|>=2): OOS {e1o[0]:+.4f} ATR, IS {e1i[0]:+.4f}; p_holm={adj[0]:.3f} -> {'PASS' if p21 else 'FAIL'}")
        say(f"   H2.2 b_vwap beyond TWAP+EMA: OOS {rego[0][1]:+.4f}, IS {regi[0][1]:+.4f}; p_holm={adj[1]:.3f} -> {'PASS' if p22 else 'FAIL'}")
        say(f"   H2.3 high-vs-low vol regime: OOS {e3o[0]:+.4f}, IS {e3i[0]:+.4f}; p_holm={adj[2]:.3f} -> {'PASS' if p23 else 'FAIL'}")
        say("\n  [descriptive] time of day, |z|>=2, OOS (BH):")
        tod_table(F, "OOS")
        say("\n== N1 NQ 5m secondary horizon H=6")
        run(name, d, 6, cuts_vol=cv, splits=("OOS",))
    say("\n== REPLICATIONS")
    for name, d, fut in C.datasets("rep"):
        H = 6 if name.endswith("1h") else 12
        sp = ("REP",) if name.startswith("C1") else ("IS", "OOS")
        say(f"\n-- {name} (H={H})")
        run(name, d, H, splits=sp)
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
