"""E10 Q1: relative volume / volume percentile at breakouts (HOLD) and sweeps (REJECT) of PDH/PDL and p=5 swings.
Implements pre-registration A3 exactly (see apex/research/experiments/E10_volume_vwap.md). Outcome = continuation
excess e = 1[continuation barrier first] - g over a race from bar t+1 (barriers P +/- 1 ATR[t-1], horizon H bars).
"""
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L  # noqa: E402
import common as C  # noqa: E402

P = 5
OUT = L.OUT + "q1_volume_events.txt"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def swings(h, l, seg):
    n = len(h)
    sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    for i in range(P, n - P):
        if seg[i - P] != seg[i + P]:
            continue
        if h[i] > h[i - P:i].max() and h[i] >= h[i + 1:i + P + 1].max():
            sh[i] = True
        if l[i] < l[i - P:i].min() and l[i] <= l[i + 1:i + P + 1].min():
            sl[i] = True
    return sh, sl


def events(d, H):
    o, h, l, c, v = (d[k].values.astype(float) for k in ["open", "high", "low", "close", "volume"])
    seg = d.seg.values
    A = L.atr(d)
    n = len(d)
    sh, sl = swings(h, l, seg)
    ev = []  # (t, side, P, kind)
    # --- swings: most recent confirmed, not yet traded through
    curH = np.nan; curL = np.nan
    for j in range(n):
        if j > 0 and seg[j] != seg[j - 1]:
            curH = np.nan; curL = np.nan
        if not np.isnan(curH) and h[j] > curH:
            ev.append((j, 1, curH, "swing")); curH = np.nan
        if not np.isnan(curL) and l[j] < curL:
            ev.append((j, -1, curL, "swing")); curL = np.nan
        i = j - P
        if i >= 0 and seg[i] == seg[j]:
            if sh[i]:
                curH = h[i]
            if sl[i]:
                curL = l[i]
    # --- PDH / PDL: first trade-through per session
    sess = d.sess.values
    su, first_idx = np.unique(sess, return_index=True)
    bounds = list(first_idx) + [n]
    for k in range(1, len(su)):
        a0, a1 = bounds[k - 1], bounds[k]
        b0, b1 = bounds[k], bounds[k + 1]
        if seg[a0] != seg[b1 - 1]:
            continue
        pdh = h[a0:a1].max(); pdl = l[a0:a1].min()
        hh = np.nonzero(h[b0:b1] > pdh)[0]
        ll = np.nonzero(l[b0:b1] < pdl)[0]
        if len(hh):
            ev.append((b0 + hh[0], 1, pdh, "pdhl"))
        if len(ll):
            ev.append((b0 + ll[0], -1, pdl, "pdhl"))
    rows = []
    for t, side, lvl, kind in ev:
        if t < 1 or np.isnan(A[t - 1]) or t + H >= n or seg[t + H] != seg[t]:
            continue
        a = A[t - 1]
        U = lvl + side * a; D = lvl - side * a
        ct = c[t]
        if side == 1:
            if not (D < ct < U):
                continue
            g = (ct - D) / (U - D)
            hu = h[t + 1:t + H + 1] >= U; hd = l[t + 1:t + H + 1] <= D
        else:
            if not (U < ct < D):
                continue
            g = (D - ct) / (D - U)
            hu = l[t + 1:t + H + 1] <= U; hd = h[t + 1:t + H + 1] >= D
        any_ = hu | hd
        if not any_.any():
            res = "none"; y = np.nan
        else:
            k = np.argmax(any_)
            if hu[k] and hd[k]:
                res = "tie"; y = np.nan
            else:
                res = "U" if hu[k] else "D"; y = (1.0 if hu[k] else 0.0) - g
        cls = "HOLD" if side * (ct - lvl) > 0 else "REJECT"
        rows.append(dict(t=t, side=side, kind=kind, cls=cls, g=g, res=res, e=y, rng=(h[t] - l[t]) / a,
                         rvol=d.rvol.values[t], vpct=d.vpct.values[t], blk=d.blk.values[t], split=d.split.values[t],
                         ts=d.ts.values[t]))
    return pd.DataFrame(rows)


def add_vol_feats(d, hourly):
    d["slot"] = C.slot_col(d, True, hourly)
    d["rvol"] = L.tod_rvol(d, "slot", 20, 10)
    d["vpct"] = L.rolling_pct(d.volume.values.astype(float), 100, 50)
    return d


def analyse(name, E, split_for_pass, cuts=None, verbose=True):
    """Returns dict of results per hypothesis (stratified diff) for the given split."""
    out = {}
    res = E[E.res.isin(["U", "D"])]
    for cls in ["HOLD", "REJECT"]:
        Ecl = res[res.cls == cls]
        if cuts is None or cls not in cuts:
            continue
        q1, q2 = cuts[cls]
        for feat, hi_thr, lo_thr in [("rvol", 1.5, 0.8), ("vpct", 0.8, 0.4)]:
            for sp in ([split_for_pass] if isinstance(split_for_pass, str) else split_for_pass):
                X = Ecl[Ecl.split == sp] if sp != "ALL" else Ecl
                x = X[feat].values
                if feat == "rvol":
                    grp = np.where(x >= hi_thr, 1, np.where(x < lo_thr, 0, -1))
                else:
                    grp = np.where(x >= hi_thr, 1, np.where(x <= lo_thr, 0, -1))
                m = (grp >= 0) & ~np.isnan(x)
                if m.sum() < 20:
                    out[(cls, feat, sp)] = None
                    continue
                st = np.digitize(X.rng.values[m], [q1, q2])
                est, lo, hi, p, nh, nl = C.strat_boot(X.e.values[m], grp[m], st, X.blk.values[m])
                raw = X.e.values[m][grp[m] == 1].mean() - X.e.values[m][grp[m] == 0].mean()
                out[(cls, feat, sp)] = (est, lo, hi, p, nh, nl, raw)
                if verbose:
                    say(f"  {name:12s} {cls:6s} {feat:4s} {sp:3s} strat diff {est*100:+.1f} pp [{lo*100:+.1f}, {hi*100:+.1f}] "
                        f"p={p:.3f} n_hi={nh} n_lo={nl} raw {raw*100:+.1f}")
    return out


def base_rates(name, E):
    for sp in sorted(E.split.unique()):
        X = E[E.split == sp]
        for cls in ["HOLD", "REJECT"]:
            Y = X[X.cls == cls]
            r = Y[Y.res.isin(["U", "D"])]
            if len(r) == 0:
                continue
            est, lo, hi, _, p = L.block_boot_mean(r.e.values, r.blk.values, 1000)
            say(f"  {name:12s} {sp:3s} {cls:6s} n_all={len(Y)} resolved={len(r)} ties={int((Y.res=='tie').sum())} "
                f"none={int((Y.res=='none').sum())} P(cont first)={(r.res=='U').mean():.3f} geometry={r.g.mean():.3f} "
                f"excess e={est*100:+.1f} pp [{lo*100:+.1f}, {hi*100:+.1f}]")


def main():
    say("E10 Q1 volume at breakouts (HOLD) and sweeps (REJECT); outcome = continuation excess e (pp)")
    # ---------------- primary
    for name, d, fut in C.datasets("primary"):
        d = add_vol_feats(d, False)
        E = events(d, 24)
        say(f"\n== {name}: bars {len(d)} events {len(E)} (swing {int((E.kind=='swing').sum())}, pdhl {int((E.kind=='pdhl').sum())})")
        base_rates(name, E)
        cuts = {}
        for cls in ["HOLD", "REJECT"]:
            r = E[(E.split == "IS") & (E.cls == cls) & E.res.isin(["U", "D"])]
            cuts[cls] = tuple(np.nanpercentile(r.rng.values, [100 / 3, 200 / 3]))
        say("  range/ATR tercile cuts (IS):", {k: tuple(round(x, 3) for x in v) for k, v in cuts.items()})
        res = analyse(name, E, ["IS", "OOS"], cuts)
        # primary family on OOS
        fam = [("HOLD", "rvol", +1), ("REJECT", "rvol", -1), ("HOLD", "vpct", +1), ("REJECT", "vpct", -1)]
        ps = [res[(c, f, "OOS")][3] for c, f, _ in fam]
        adj = L.holm(ps)
        say("\n  PRIMARY FAMILY (N1 5m OOS, Holm over 4):")
        for (c, f, sgn), pa in zip(fam, adj):
            est, lo, hi, p, nh, nl, raw = res[(c, f, "OOS")]
            isest = res[(c, f, "IS")][0]
            ok = (sgn * est >= 0.03) and (lo > 0 or hi < 0) and pa < 0.05 and np.sign(isest) == np.sign(est)
            say(f"   H1 {c:6s} {f:4s}: OOS {est*100:+.1f} pp [{lo*100:+.1f}, {hi*100:+.1f}] p_holm={pa:.3f}; IS {isest*100:+.1f} pp"
                f" -> {'PASS' if ok else 'FAIL'}")
        # descriptive by level kind (OOS)
        for kind in ["swing", "pdhl"]:
            say(f"  [descriptive] kind={kind}")
            analyse(name + ":" + kind, E[E.kind == kind], ["OOS"], cuts)
        prim_E = E
    # ---------------- replications
    say("\n== REPLICATIONS (BH over all replication cells; sign agreement with the hypothesis direction)")
    rep_cells = []
    for name, d, fut in C.datasets("rep"):
        hourly = name.endswith("1h")
        d = add_vol_feats(d, hourly)
        E = events(d, 24)
        say(f"\n-- {name}: bars {len(d)} events {len(E)}")
        base_rates(name, E)
        sp = "REP" if name.startswith("C1") else "OOS"
        cuts = {}
        for cls in ["HOLD", "REJECT"]:
            src = "REP" if sp == "REP" else "IS"
            r = E[(E.split == src) & (E.cls == cls) & E.res.isin(["U", "D"])]
            cuts[cls] = tuple(np.nanpercentile(r.rng.values, [100 / 3, 200 / 3])) if len(r) > 30 else (0.8, 1.2)
        res = analyse(name, E, [sp], cuts)
        for k, v in res.items():
            if v is not None:
                rep_cells.append((name, k, v))
    ps = [v[3] for _, _, v in rep_cells]
    adj = L.bh(ps) if ps else []
    say("\n  replication summary (stratified diff, BH-adjusted p):")
    agree = {}
    for (name, k, v), pa in zip(rep_cells, adj):
        cls, feat, sp = k
        sgn = 1 if cls == "HOLD" else -1
        agree.setdefault((cls, feat), []).append(np.sign(v[0]) == sgn)
        say(f"   {name:12s} {cls:6s} {feat:4s} {v[0]*100:+.1f} pp [{v[1]*100:+.1f}, {v[2]*100:+.1f}] p_BH={pa:.3f}")
    for k, a in agree.items():
        say(f"   sign agrees with hypothesis in {sum(a)}/{len(a)} replications: {k}")
    open(OUT, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
