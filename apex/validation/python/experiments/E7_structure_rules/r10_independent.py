"""R10 red-team: independent re-implementation of the E7 headline statistics.

Shares ONLY the raw loader (E2_signals/e2data.py) with E7. ATR, eligibility/split, fractal pivots, the close-rule
structure machine, the NR7 range box, the P/D range, first-touch labels, excess outcomes and the circular day-block
bootstrap are all re-written here from the text of the pre-registration (report section A / A11), not from e7lib.

The Q1 distance-matched random-level baseline is computed EXACTLY (the empirical survival function of the forward
N-bar excursion over all eligible bars of the split) instead of with 20 random bars per pivot, so it is the
expectation of the registered Monte-Carlo baseline.

Run:  python r10_independent.py        -> out/r10_independent.json, out/r10_independent.md
"""
import os
import sys
import json
import math
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "E2_signals"))
import e2data  # noqa: E402  (raw loader only)

OUT = os.environ.get("E7_OUT", os.path.join(HERE, "out"))
os.makedirs(OUT, exist_ok=True)
FAM = ["NQ_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"]
WARM, HMAX = 600, 60


def atr_wilder(h, l, c, n=14):
    prev = np.r_[c[0], c[:-1]]
    tr = np.max(np.vstack([h - l, np.abs(h - prev), np.abs(l - prev)]), axis=0)
    out = np.full(len(c), np.nan)
    out[n - 1] = tr[:n].mean()
    for i in range(n, len(c)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


class D:
    def __init__(self, name):
        d, _ = e2data.load(name)
        self.name = name
        self.ts = pd.to_datetime(d.ts).values
        self.o, self.h, self.l, self.c = (d[k].values.astype(float) for k in ("open", "high", "low", "close"))
        self.day = pd.to_datetime(d.sess).values.astype("datetime64[D]").astype(np.int64)
        g = d.guard.values.astype(bool)
        n = self.n = len(self.c)
        self.atr = atr_wilder(self.h, self.l, self.c)
        split = WARM + int(0.6 * (n - WARM))
        t = np.arange(n)
        gw = np.array([g[i:i + HMAX + 1].any() for i in range(n)])
        ok = (t >= WARM) & (t + HMAX < n) & ~gw & np.isfinite(self.atr) & (self.atr > 0)
        self.sp = np.full(n, -1)
        self.sp[ok & (t + HMAX < split)] = 0
        self.sp[ok & (t >= split)] = 1
        self.R = {}
        for H in (20,):
            r = np.full(n, np.nan)
            r[:-H] = (self.c[H:] - self.c[:-H]) / self.atr[:-H]
            self.R[H] = r
        self.mu = {s: np.mean(self.R[20][self.sp == s]) for s in (0, 1)}
        self.pup = {s: np.mean(self.R[20][self.sp == s] > 0) for s in (0, 1)}


def fractals(h, l, p):
    """leftmost-wins: H_i > max(H_{i-p..i-1}) and H_i >= max(H_{i+1..i+p}); confirmed at i+p."""
    n = len(h)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    i = np.arange(p, n - p)
    Lh = sw(h, p)[i - p].max(1)          # h[i-p..i-1]
    Rh = sw(h, p)[i + 1].max(1)          # h[i+1..i+p]
    Ll = sw(l, p)[i - p].min(1)
    Rl = sw(l, p)[i + 1].min(1)
    hi = i[(h[i] > Lh) & (h[i] >= Rh)]
    lo = i[(l[i] < Ll) & (l[i] <= Rl)]
    return hi, lo


def fwd_ext(x, N, fn):
    n = len(x)
    out = np.full(n, np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    w = fn(sw(x, N), axis=1)  # w[j] = fn(x[j..j+N-1])
    out[: n - N] = w[1: n - N + 1]  # x[t+1..t+N]
    return out


def close_machine(D_, hi, lo, p):
    """A4 close rule. reference = latest swing confirmed at bar <= t-1, consumed by a break."""
    h, l, c = D_.h, D_.l, D_.c
    n = D_.n
    hconf = {}
    for i in hi:
        hconf.setdefault(i + p, []).append(h[i])
    lconf = {}
    for i in lo:
        lconf.setdefault(i + p, []).append(l[i])
    refH = refL = None
    state = 0
    st = np.zeros(n, int)
    ev = np.zeros(n, int)
    lev = np.full(n, np.nan)
    for t in range(n):
        if t - 1 in hconf:
            refH = hconf[t - 1][-1]
        if t - 1 in lconf:
            refL = lconf[t - 1][-1]
        up = refH is not None and c[t] > refH
        dn = refL is not None and c[t] < refL
        if up and not dn:
            ev[t], lev[t] = 1, refH
            state, refH = 1, None
        elif dn and not up:
            ev[t], lev[t] = -1, refL
            state, refL = -1, None
        st[t] = state
    return ev, lev, st


def nr7_boxes(D_):
    h, l, c = D_.h, D_.l, D_.c
    n = D_.n
    rg = h - l
    nr = np.zeros(n, bool)
    for t in range(6, n):
        nr[t] = rg[t] <= rg[t - 6:t].min()
    last = -10 ** 9  # latest NR7 bar <= t
    out = []  # (t0, tb, dir)
    active = False
    for t in range(n):
        if nr[t]:
            last = t
        if active:
            if c[t] > top:
                out.append((t0, t, 1)); active = False; continue
            if c[t] < bot:
                out.append((t0, t, -1)); active = False; continue
            if growing and (t - last) <= 7:
                top, bot = max(top, h[t]), min(bot, l[t])
            else:
                growing = False
            if t - t0 >= 100:
                active = False
            continue
        if nr[t] and t >= 10:
            t0 = t; top = h[t - 9:t + 1].max(); bot = l[t - 9:t + 1].min(); active = True; growing = True
    return out


def first_touch(D_, k=1.5, W=30):
    h, l, c, a = D_.h, D_.l, D_.c, D_.atr
    n = D_.n
    out = np.zeros(n, int)
    for t in range(n - 1):
        if not np.isfinite(a[t]):
            continue
        up, dn = c[t] + k * a[t], c[t] - k * a[t]
        hh = h[t + 1:t + 1 + W]; ll = l[t + 1:t + 1 + W]
        iu = np.flatnonzero(hh >= up); idn = np.flatnonzero(ll <= dn)
        fu = iu[0] if len(iu) else 10 ** 9
        fd = idn[0] if len(idn) else 10 ** 9
        if fu == fd:
            out[t] = -2 if fu < 10 ** 9 else 0
        else:
            out[t] = 1 if fu < fd else -1
    return out


# ---------------------------------------------------------------------- bootstrap (own)
def cbb(days, num, den=None, kind="mean", L=4, B=2000, seed=2024, x=None):
    days = np.asarray(days)
    ud, inv = np.unique(days, return_inverse=True)
    nd = len(ud)
    rng = np.random.default_rng(seed)
    nb = math.ceil(nd / L)
    st = rng.integers(0, nd, (B, nb))
    ix = ((st[:, :, None] + np.arange(L)) % nd).reshape(B, -1)[:, :nd]
    if kind == "mean":
        S = np.bincount(inv, weights=num, minlength=nd)
        N = np.bincount(inv, minlength=nd).astype(float)
        est = S.sum() / N.sum()
        bs = S[ix].sum(1) / N[ix].sum(1)
    else:  # slope of num on x
        y = num
        comps = [np.ones_like(x), x, y, x * x, x * y]
        A = np.vstack([np.bincount(inv, weights=v, minlength=nd) for v in comps]).T

        def sl(T):
            nn, sx, sy, sxx, sxy = (T[..., j] for j in range(5))
            return (sxy - sx * sy / nn) / (sxx - sx * sx / nn)
        est = float(sl(A.sum(0)))
        bs = sl(A[ix].sum(1))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(est=float(est), lo=float(lo), hi=float(hi), se=float(bs.std(ddof=1)), n=int(len(days)))


def main():
    rows = {k: [] for k in ("Q1_F3", "Q1_F3_type", "Q2_F3_close", "Q3_DB2.0", "Q4a_NR7", "Q5_PD_F3", "Q6_F3",
                            "Q6R_F3")}
    per = {}
    for name in FAM:
        X = D(name)
        n, c, h, l, a, sp = X.n, X.c, X.h, X.l, X.atr, X.sp
        hi, lo = fractals(h, l, 3)
        fmax10 = fwd_ext(h, 10, np.max)
        fmin10 = fwd_ext(l, 10, np.min)
        uu = (fmax10 - c) / a   # forward up-excursion in ATR, every bar
        ud = (c - fmin10) / a
        surv = {}
        for s in (0, 1):
            m = sp == s
            surv[s] = (np.sort(uu[m]), np.sort(ud[m]))
        # ---- Q1 F3 D10, exact baseline
        for typ, piv in ((1, hi), (-1, lo)):
            cf = piv + 3
            cf = cf[cf < n]
            pv = (h if typ > 0 else l)[cf - 3]
            k = sp[cf] >= 0
            cf, pv = cf[k], pv[k]
            if typ > 0:
                d = (pv - c[cf]) / a[cf]
                S = (fmax10[cf] > pv).astype(float)
            else:
                d = (c[cf] - pv) / a[cf]
                S = (fmin10[cf] < pv).astype(float)
            B = np.empty(len(cf))
            for s in (0, 1):
                m = sp[cf] == s
                arr = surv[s][0 if typ > 0 else 1]
                B[m] = 1.0 - np.searchsorted(arr, d[m], side="right") / len(arr)  # P(excursion > d)
            rows["Q1_F3"].append(pd.DataFrame(dict(ds=name, day=X.day[cf], sp=sp[cf], v=S - B, S=S, B=B, typ=typ,
                                                   hour=pd.DatetimeIndex(X.ts[cf]).hour, t=cf, d=d)))
        # ---- Q2 F3 close + Q6 state
        ev, lev, st = close_machine(X, hi, lo, 3)
        idx = np.flatnonzero((ev != 0) & (sp >= 0))
        dr = ev[idx]
        y = dr * X.R[20][idx] - dr * np.array([X.mu[s] for s in sp[idx]])
        rows["Q2_F3_close"].append(pd.DataFrame(dict(ds=name, day=X.day[idx], sp=sp[idx], v=y)))
        idx = np.flatnonzero((st != 0) & (sp >= 0))
        dr = st[idx]
        y = dr * X.R[20][idx] - dr * np.array([X.mu[s] for s in sp[idx]])
        hit = (dr * X.R[20][idx] > 0).astype(float) - np.where(dr > 0, [X.pup[s] for s in sp[idx]],
                                                               [1 - X.pup[s] for s in sp[idx]])
        rows["Q6_F3"].append(pd.DataFrame(dict(ds=name, day=X.day[idx], sp=sp[idx], v=y, hit=hit,
                                               r0=(X.R[20][idx] == 0).astype(float))))
        ft = first_touch(X)
        okft = (ft == 1) | (ft == -1)
        p1 = {s: np.mean(ft[(sp == s) & okft] == 1) for s in (0, 1)}
        idx = np.flatnonzero((st != 0) & (sp >= 0) & okft)
        base = np.where(st[idx] > 0, [p1[s] for s in sp[idx]], [1 - p1[s] for s in sp[idx]])
        rows["Q6R_F3"].append(pd.DataFrame(dict(ds=name, day=X.day[idx], sp=sp[idx],
                                                v=(ft[idx] == st[idx]).astype(float) - base)))
        # ---- Q3 DB2.0
        body = np.abs(c - X.o)
        rng_ = h - l
        ratio = np.divide(body, rng_, out=np.zeros(n), where=rng_ > 0)
        atr1 = np.r_[np.nan, a[:-1]]
        dirc = np.sign(c - X.o).astype(int)
        with np.errstate(invalid="ignore"):
            m = (body >= 2.0 * atr1) & (ratio >= 0.6) & (dirc != 0) & (sp >= 0)
        idx = np.flatnonzero(m)
        dr = dirc[idx]
        y = dr * X.R[20][idx] - dr * np.array([X.mu[s] for s in sp[idx]])
        rows["Q3_DB2.0"].append(pd.DataFrame(dict(ds=name, day=X.day[idx], sp=sp[idx], v=y)))
        # ---- Q4a NR7
        bx = nr7_boxes(X)
        t0 = np.array([b[0] for b in bx]); tb = np.array([b[1] for b in bx]); drb = np.array([b[2] for b in bx])
        k = (t0 >= 20) & (sp[tb] >= 0)
        t0, tb, drb = t0[k], tb[k], drb[k]
        tr = np.sign(c[t0] - c[t0 - 20])
        k = tr != 0
        rows["Q4a_NR7"].append(pd.DataFrame(dict(ds=name, day=X.day[tb[k]], sp=sp[tb[k]],
                                                 v=(drb[k] == tr[k]).astype(float) - 0.5)))
        # ---- Q5 PD_F3
        tmpH = np.full(n, np.nan); tmpL = np.full(n, np.nan)
        for i in hi:
            if i + 3 < n:
                tmpH[i + 3] = h[i]
        for i in lo:
            if i + 3 < n:
                tmpL[i + 3] = l[i]
        LH = pd.Series(tmpH).ffill().values; LL = pd.Series(tmpL).ffill().values
        with np.errstate(invalid="ignore", divide="ignore"):
            pos = (c - LL) / (LH - LL)
            ok = (sp >= 0) & np.isfinite(pos) & (LH > LL) & (pos >= 0) & (pos <= 1)
        idx = np.flatnonzero(ok)
        yv = X.R[20][idx] - np.array([X.mu[s] for s in sp[idx]])
        rows["Q5_PD_F3"].append(pd.DataFrame(dict(ds=name, day=X.day[idx], sp=sp[idx], v=yv, x=pos[idx] - 0.5)))
        print("done", name, flush=True)

    res = {}
    for key, lst in rows.items():
        if key == "Q1_F3_type":
            continue
        df = pd.concat(lst, ignore_index=True)
        for s in (0, 1):
            d = df[df.sp == s]
            if key == "Q5_PD_F3":
                r = cbb(d.day.values, d.v.values, kind="slope", x=d.x.values)
            else:
                r = cbb(d.day.values, d.v.values)
            res[f"{key}|{'IS' if s == 0 else 'OOS'}"] = r
        if key == "Q6_F3":
            d = df[df.sp == 1]
            res["Q6_F3_hit|OOS"] = cbb(d.day.values, d.hit.values)
            res["Q6_F3_R20eq0_share|OOS"] = dict(est=float(d.r0.mean()))
        if key == "Q3_DB2.0":
            d = df[(df.sp == 1) & (df.ds == "BTC_1h")]
            res["Q3_DB2.0_BTC|OOS"] = cbb(d.day.values, d.v.values)
            d = df[(df.sp == 1) & (df.ds != "BTC_1h")]
            res["Q3_DB2.0_noBTC|OOS"] = cbb(d.day.values, d.v.values)
        if key == "Q1_F3":
            d = df[df.sp == 1]
            res["Q1_F3_S10|OOS"] = dict(est=float(d.S.mean()))
            res["Q1_F3_B10|OOS"] = dict(est=float(d.B.mean()))
            for typ in (1, -1):
                dd = d[d.typ == typ]
                res[f"Q1_F3_{'highs' if typ > 0 else 'lows'}|OOS"] = cbb(dd.day.values, dd.v.values)
            df.to_pickle(os.path.join(OUT, "r10_q1f3_frame.pkl"))
    json.dump(res, open(os.path.join(OUT, "r10_independent.json"), "w"), indent=1)
    lines = ["| statistic | split | n | estimate [95% CI] |", "|---|---|---|---|"]
    for k, r in res.items():
        nm, s = k.split("|")
        if "lo" in r:
            lines.append(f"| {nm} | {s} | {r['n']} | {r['est']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] |")
        else:
            lines.append(f"| {nm} | {s} | | {r['est']:+.4f} |")
    open(os.path.join(OUT, "r10_independent.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
