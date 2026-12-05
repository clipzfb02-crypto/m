"""E7 checks (addendum A11.4): prefix / no-lookahead test of every structure feature, and toy unit tests.
Run: python test_e7.py   (exits non-zero on failure)."""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e7lib as L  # noqa: E402
import e7run as R  # noqa: E402


def sub(ds, cut):
    t = L.DS(ds.name + "_cut", ds.o[:cut], ds.h[:cut], ds.l[:cut], ds.c[:cut], ds.sess[:cut], ds.guard[:cut])
    return t


def feats(ds, pct):
    n = ds.n
    out = {}
    piv = {}
    for m in R.METH7:
        if m.startswith("ZP"):
            piv[m] = L.pivots(ds, m, pct_cache=pct)
        else:
            piv[m] = L.pivots(ds, m)
    for m in R.METH5:
        for rule in (0, 1):
            ev = L.run_structure(ds, piv[m], rule)
            out[f"st_{m}_{rule}"] = ev[3].astype(float)
            out[f"ev_{m}_{rule}"] = ev[0].astype(float)
            if m == "F3" and rule == 0:
                for j, nm in enumerate(["pL", "pH", "lgH", "lgL"]):
                    out[nm] = ev[4 + j]
    sw = L.run_swing(ds, piv["F3"])
    out["sev"] = sw[0].astype(float)
    out["sb"] = sw[3].astype(float)
    out["slev"] = sw[2]
    out["bwp"] = L.bbw_pct(ds.c)
    out["rpct"] = L.percentrank((ds.h - ds.l).astype(np.float64), 100)
    out["htf"] = R.htf_state(ds).astype(float)
    for m in ("F3", "F5", "ZA3"):
        out[f"lpH_{m}"] = L.last_pivot_series(n, piv[m], 1)
        out[f"lpL_{m}"] = L.last_pivot_series(n, piv[m], -1)
    st = L.bbw_pct(ds.c)
    s0 = np.nan_to_num(st, nan=101.0) <= 20
    s1 = np.nan_to_num(st, nan=101.0) <= 35
    rd = L.range_detector(ds.h, ds.l, ds.c, s0, s1, 10, 100)
    # R10 (2026-12-01): the NR7 detector (the one E7 recommends, S15) is prefix-tested too
    nr = L.nr7(ds.h, ds.l)
    last = pd.Series(np.where(nr, np.arange(n), np.nan)).ffill().values
    onNR = np.nan_to_num(np.arange(n) - last, nan=1e9) <= 7
    out["nr7"] = nr.astype(float)
    out["onNR7"] = onNR.astype(float)
    rd_nr = L.range_detector(ds.h, ds.l, ds.c, nr, onNR, 10, 100)
    return out, piv, (rd, rd_nr)


def prefix_test(name, cuts):
    ds = L.load_real(name)
    pct = {m: float(np.nanmedian(float(m[2:]) * ds.atr / ds.c)) for m in ("ZP1.5", "ZP3")}
    full, pivf, rdf = feats(ds, pct)
    bad = 0
    for cut in cuts:
        tr = sub(ds, cut)
        part, pivp, rdp = feats(tr, pct)
        for k, v in part.items():
            a, b = full[k][:cut], v
            same = (a == b) | (np.isnan(a) & np.isnan(b))
            if not same.all():
                bad += 1
                print("FAIL", name, cut, k, int((~same).sum()), np.flatnonzero(~same)[:5])
        for m in R.METH7:
            kf = pivf[m]["conf"] < cut
            for fld in ("bar", "conf", "price", "typ"):
                if not np.array_equal(pivf[m][fld][kf], pivp[m][fld]):
                    bad += 1
                    print("FAIL pivots", name, cut, m, fld)
                    break
        # ranges resolved (break or expiry) before the cut; BW and (R10) NR7 detectors, incl. box edges
        for det, (rf, rp) in zip(("BW", "NR7"), zip(rdf, rdp)):
            T0f, TBf = rf[0], rf[1]
            T0p, TBp = rp[0], rp[1]
            endf = np.where(TBf >= 0, TBf, T0f + 100)
            kf = endf < cut
            endp = np.where(TBp >= 0, TBp, T0p + 100)
            kp = endp < cut
            same = np.array_equal(T0f[kf], T0p[kp]) and np.array_equal(TBf[kf], TBp[kp])
            if same:
                for j in (3, 4, 5, 6):  # TOP0, BOT0, TOPB, BOTB
                    a, b = rf[j][kf], rp[j][kp]
                    same = same and bool(((a == b) | (np.isnan(a) & np.isnan(b))).all())
            if not same:
                bad += 1
                print("FAIL ranges", det, name, cut)
    return bad


def toy_tests():
    bad = 0
    # leftmost-wins tie: equal highs at bars 3 and 4 -> one pivot at bar 3 (p=2)
    h = np.array([1, 2, 3, 5, 5, 3, 2, 1, 1, 1], float)
    l = h - 0.5
    b, c, p, t = L.fractal_pivots(h, l, 2)
    hi = b[t == 1]
    if list(hi) != [3]:
        bad += 1
        print("FAIL tie", hi)
    # close vs wick: swing high 5 at bar 3 (conf 5); bar 7 wicks to 5.5 closing 4.8 -> wick break only
    h = np.array([1, 2, 3, 5, 4, 3, 3.5, 5.5, 4, 4, 6.0, 5], float)
    l = h - 1.0
    c = np.array([1, 2, 3, 4.5, 3.5, 3, 3.4, 4.8, 3.8, 3.9, 5.8, 4.5], float)
    b, cf, p, t = L.fractal_pivots(h, l, 2)
    o = np.argsort(cf, kind="stable")
    b, cf, p, t = b[o], cf[o], p[o], t[o]
    mh, ml = t == 1, t == -1
    evc = L.structure(h, l, c, cf[mh], p[mh], cf[ml], p[ml], 0)[0]
    evw = L.structure(h, l, c, cf[mh], p[mh], cf[ml], p[ml], 1)[0]
    if not (evw[7] == 1 and evc[7] == 0 and evc[10] == 1):
        bad += 1
        print("FAIL close/wick", evc, evw)
    # range detector: flat box then up break
    n = 40
    h = np.full(n, 10.5); l = np.full(n, 9.5); c = np.full(n, 10.0)
    h[30], c[30] = 12.0, 11.8
    st = np.zeros(n, bool); st[15] = True
    on = np.zeros(n, bool); on[15:20] = True
    T0, TB, DR, TOP0, BOT0, TOPB, BOTB = L.range_detector(h, l, c, st, on, 10, 100)
    if not (len(T0) == 1 and T0[0] == 15 and TB[0] == 30 and DR[0] == 1 and TOPB[0] == 10.5):
        bad += 1
        print("FAIL range", T0, TB, DR, TOPB)
    # percentrank vs pandas brute force
    x = np.random.default_rng(1).normal(size=300)
    pr = L.percentrank(x, 50)
    bf = np.array([np.nan] * 50 + [100.0 * np.mean(x[t - 50:t] <= x[t]) for t in range(50, 300)])
    if not np.allclose(pr[50:], bf[50:]):
        bad += 1
        print("FAIL percentrank")
    # signflip keeps |log move| and positivity
    ds = L.load_real("CL_1h")
    sf = L.signflip(ds, 3)
    a = np.abs(np.diff(np.log(ds.c)))
    b2 = np.abs(np.diff(np.log(sf.c)))
    if not (np.allclose(a, b2) and (sf.l > 0).all() and (sf.h >= sf.l).all()):
        bad += 1
        print("FAIL signflip")
    return bad


if __name__ == "__main__":
    nb = toy_tests()
    print("toy failures:", nb)
    rng = np.random.default_rng(5)
    for nm in ["ES_1h", "NQ_1h", "BTC_1h"]:
        ds = L.load_real(nm)
        cuts = sorted(rng.integers(700, ds.n - 10, 6).tolist())
        b = prefix_test(nm, cuts)
        print("prefix", nm, cuts, "failures:", b)
        nb += b
    sys.exit(1 if nb else 0)
