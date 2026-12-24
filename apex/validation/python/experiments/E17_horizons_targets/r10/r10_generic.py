"""R10 check 6 (red-team diagnostic, NOT part of the E17 pre-registration): is the E17 'liquidity' touch skill a
property of the selected pool, or of distance alone?

Stated before running (R10, 2026-12-04):
  Question. E17's L2 surface (touch rate of the selected pool vs its ATR distance) has BSS 0.08-0.26 against
  climatology. Every E17 touch / first-passage model (L1-L3, F1-F3) uses only distances (a, b), H and lvr, so that
  skill is geometric by construction. The open question is whether the *selected pool* is touched more (a magnet) or
  less (a barrier) often than an ARBITRARY price level at the same ATR distance.
  Benchmarks (spec 28.2 'randomized benchmark' analogue for the liquidity target), fitted per dataset, per split, per
  H on the same training origins as E17 (orig + 121 <= first evaluation origin):
    GEN_both: P(an arbitrary level at distance a is touched within H) = share of training-origin maximum excursions
              (up and down pooled, all valid origins) that are >= a;
    GEN_bias: the same, but side- and state-matched: for a scenario with s = +1 the up-excursions of training origins
              whose structure bias is +1, for s = -1 the down-excursions of origins with bias -1.
  Population / outcome / horizon: the E17 scenario origins and y_liq (high >= T or low <= T within H), all 8 H.
  Statistics: pooled per family on TEST (and WF-dev), BSS vs the E17 climatology L0, CITL, ECE; the paired
  difference BSS(L2) - BSS(GEN_bias) with the E17 day-block bootstrap (B = 1000, same block lengths and seed).
  Decision (descriptive): if |BSS(L2) - BSS(GEN_bias)| < 0.01 and |CITL(GEN_bias)| < 0.03 in a family, the touch skill
  there is generic distance geometry (the pool identity adds nothing); CITL(GEN) < -0.03 = pools touched more than
  arbitrary levels (magnet), > +0.03 = less (barrier).
  Variants: 2 benchmarks x 8 H x 4 families = 64 descriptive comparisons (no Holm; not a confirmatory test).
Usage: r10_generic.py -> out/r10/generic_<name>.npz per dataset, out/r10/generic.txt (family tables)"""
import os
import sys

import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(EXP, "..", ".."))
import e17core as K  # noqa: E402
import e17data  # noqa: E402
import e17eval as EV  # noqa: E402
import e17feat  # noqa: E402

HS = np.array([5, 10, 20, 40, 60, 80, 100, 120])
SPLITS = [("wf1", 0.3, 0.4), ("wf2", 0.4, 0.5), ("wf3", 0.5, 0.6), ("wf4", 0.6, 0.7), ("test", 0.7, 1.0)]
PURGE = 121
EPS = 1e-4
OUTD = os.path.join(EXP, "out", "r10")


@njit(cache=True)
def excursions(h, l, c, atr, orig, validk, hs):
    N = len(orig)
    XU = np.full((N, len(hs)), np.nan)
    XD = np.full((N, len(hs)), np.nan)
    for i in range(N):
        t = orig[i]
        mx = -1e300
        mn = 1e300
        j = 0
        for k in range(1, validk[i] + 1):
            if h[t + k] > mx:
                mx = h[t + k]
            if l[t + k] < mn:
                mn = l[t + k]
            if j < len(hs) and k == hs[j]:
                XU[i, j] = (mx - c[t]) / atr[t]
                XD[i, j] = (c[t] - mn) / atr[t]
                j += 1
    return XU, XD


def surv(E, a):
    E = np.sort(E[np.isfinite(E)])
    return np.clip(1.0 - np.searchsorted(E, a, side="left") / len(E), EPS, 1 - EPS)


def build(name):
    df, meta = e17data.load(name)
    f = e17feat.compute(df)
    n = len(df)
    h, l, c = (df[k].values.astype(float) for k in ("high", "low", "close"))
    bad = df.bad.values.astype(bool)
    seg = df.seg.values.astype(np.int64)
    atr = f["atr14"]
    nb = K.next_break(bad, seg)
    tt = np.arange(n)
    vk_all = np.minimum(120, np.minimum(nb - tt - 1, n - 1 - tt))
    ok = (tt >= 600) & (tt % meta["stride"] == 0) & ~bad & np.isfinite(atr) & np.isfinite(f["pct"]) & \
        np.isfinite(f["atr100"]) & (vk_all >= 1) & (atr > 0)
    orig = tt[ok]
    validk = vk_all[ok].astype(np.int64)
    N = len(orig)
    bias = f["bias"][orig]
    XU, XD = excursions(h, l, c, atr, orig, validk, HS.astype(np.int64))
    z = dict(np.load(os.path.join(EXP, "out", f"{name}.npz")))
    assert np.array_equal(orig[z["pos"]], z["t"]), "origin set differs from e17run"
    pg = np.full((len(z["t"]), 8), np.nan)
    pb = np.full((len(z["t"]), 8), np.nan)
    row = 0
    for si, (_, p0, p1) in enumerate(SPLITS):
        e0, e1 = int(p0 * N), (N if p1 >= 1.0 else int(p1 * N))
        tr = np.flatnonzero(orig + PURGE <= orig[e0])
        rows = np.flatnonzero(z["split"] == si)
        assert np.array_equal(z["pos"][rows], np.arange(e0, e1))
        a = z["a"][rows]
        s = z["s"][rows]
        for hi in range(8):
            pg[rows, hi] = surv(np.r_[XU[tr, hi], XD[tr, hi]], a)
            up = surv(XU[tr[bias[tr] == 1], hi], a)
            dn = surv(XD[tr[bias[tr] == -1], hi], a)
            pb[rows, hi] = np.where(s == 1, up, np.where(s == -1, dn, np.nan))
        row += len(rows)
    # sanity: the label y_liq must equal 1{own-side excursion >= a} on scenario rows
    pos = z["pos"]
    own = np.where(z["s"][:, None] == 1, XU[pos], XD[pos])
    yl = z["yliq"]
    m = np.isfinite(yl)
    lab_ok = bool(np.array_equal(yl[m], (own[m] >= z["a"][:, None].repeat(8, 1)[m]).astype(float)))
    np.savez_compressed(os.path.join(OUTD, f"generic_{name}.npz"), pg=pg, pb=pb)
    return lab_ok


def fam_eval(fam, grp):
    rows = []
    for nm in e17data.FAMILIES[fam]:
        z = np.load(os.path.join(EXP, "out", f"{nm}.npz"))
        g = np.load(os.path.join(OUTD, f"generic_{nm}.npz"))
        rows.append(dict(split=z["split"], day=z["day"], yliq=z["yliq"], pliq=z["pliq"], pg=g["pg"], pb=g["pb"]))
    cat = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
    sel = (cat["split"] == 4) if grp == "test" else (cat["split"] < 4)
    out = []
    for hi, H in enumerate(HS):
        y = cat["yliq"][:, hi]
        m = sel & np.isfinite(y) & np.isfinite(cat["pliq"][:, hi, 2]) & np.isfinite(cat["pb"][:, hi])
        yy, p0, p2 = y[m], cat["pliq"][m, hi, 0], cat["pliq"][m, hi, 2]
        pg, pb = cat["pg"][m, hi], cat["pb"][m, hi]
        L = EV.blk_len(fam, int(H))
        X = np.column_stack([(p2 - yy) ** 2, (pg - yy) ** 2, (pb - yy) ** 2, (p0 - yy) ** 2])
        bt = EV.Boot(cat["day"][m], L)
        pt, bb = bt.run(X)
        bss = lambda s, j: 1 - s[..., j] / s[..., 3]  # noqa: E731
        d_b = bss(bb, 0) - bss(bb, 2)

        def ece(p):
            bins = np.clip((p * 10).astype(int), 0, 9)
            return sum(abs(p[bins == b].sum() - yy[bins == b].sum()) for b in range(10)) / len(yy)
        out.append(dict(H=int(H), n=int(m.sum()), base=float(yy.mean()), bss_L2=float(bss(pt, 0)),
                        bss_gen=float(bss(pt, 1)), bss_bias=float(bss(pt, 2)),
                        d=float(bss(pt, 0) - bss(pt, 2)), d_ci=EV.ci(d_b),
                        citl_L2=float(p2.mean() - yy.mean()), citl_gen=float(pg.mean() - yy.mean()),
                        citl_bias=float(pb.mean() - yy.mean()), ece_bias=float(ece(pb)), ece_L2=float(ece(p2))))
    return out


if __name__ == "__main__":
    lines = []
    names = [nm for f in ("1m", "5m", "15m", "1h") for nm in e17data.FAMILIES[f]]
    for nm in (sys.argv[1:] or names):
        if not os.path.exists(os.path.join(OUTD, f"generic_{nm}.npz")):
            ok = build(nm)
            print(f"{nm}: built; y_liq == 1{{own-side excursion >= a}} on every scenario row: {ok}", flush=True)
            lines.append(f"{nm}: label identity check {ok}")
    if not sys.argv[1:]:
        for grp in ("test", "dev"):
            for fam in ("1m", "5m", "15m", "1h"):
                lines.append(f"\n[{grp}] {fam}: H | n | base | BSS L2 / GEN_both / GEN_bias | L2-GEN_bias [95% CI] | "
                             f"CITL L2 / GEN_both / GEN_bias | ECE L2 / GEN_bias")
                for r in fam_eval(fam, grp):
                    lines.append(f"  {r['H']:>3} | {r['n']} | {r['base']:.3f} | {r['bss_L2']:.4f} / {r['bss_gen']:.4f} / "
                                 f"{r['bss_bias']:.4f} | {r['d']:+.4f} [{r['d_ci'][0]:+.4f}, {r['d_ci'][1]:+.4f}] | "
                                 f"{r['citl_L2']:+.4f} / {r['citl_gen']:+.4f} / {r['citl_bias']:+.4f} | "
                                 f"{r['ece_L2']:.4f} / {r['ece_bias']:.4f}")
        print("\n".join(lines), flush=True)
        with open(os.path.join(OUTD, "generic.txt"), "w") as fh:
            fh.write("\n".join(lines) + "\n")
