"""R10 red-team check 3: independent re-implementation (raw CSV -> features -> TC_RETEST triggers -> trades -> matched
random baseline) for BTC_1h and NQL_1h, which carry 82% of the TC_RETEST 1h trades behind E16's only non-DROP decision.

Written from the pre-registration text (E16 Part A), not by copying E16 code. Plain numpy / Python loops.
Outputs (out/independent_*.json):
  1. trigger agreement with E16 (t, dir, I, T2R) on the non-purged events;
  2. trade agreement: my simulator on E16's own (t, dir, I, T) for the primary variant and the 2R variant;
  3. the gross edge vs a matched random baseline drawn by MY code (design A = E16's matching keys: split, direction,
     session bucket, vol regime; design B = A + the p=3 structure state in the trade direction, EXPLORATORY), with an
     independent day-block bootstrap.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
NQ1M = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
BTC = SP + "/brief/study/classic_tools/btc_1h.csv"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
OUT16 = os.path.join(HERE, "..", "E16_setups", "out")
H = 24
M = 10
DRAW = 60


# ------------------------------------------------------------------ data
def load_btc():
    d = pd.read_csv(BTC)
    tu = pd.to_datetime(d.datetime)
    et = tu.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    gap = tu.diff().dt.total_seconds().fillna(0).values / 3600
    newseg = gap > 6.0
    newseg[0] = True
    return dict(o=d.open.values.astype(float), h=d.high.values.astype(float), l=d.low.values.astype(float),
                c=d.close.values.astype(float), et=et, sday=tu.dt.normalize().values.astype("datetime64[D]"),
                gap=gap, newseg=newseg, tick=0.01, cost=0.00125, pct=True, name="BTC_1h")


def load_nql():
    d = pd.read_csv(NQ1M, usecols=[0, 1, 2, 3, 4, 5])
    d.columns = ["ts", "o", "h", "l", "c", "v"]
    d["ts"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)   # bar-end -> bar-open
    r = d.set_index("ts").resample("1h", label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna(subset=["o"]).reset_index()
    gap = r.ts.diff().dt.total_seconds().fillna(0).values / 3600
    newseg = gap > 100.0
    newseg[0] = True
    return dict(o=r.o.values.astype(float), h=r.h.values.astype(float), l=r.l.values.astype(float),
                c=r.c.values.astype(float), et=r.ts, sday=(r.ts + pd.Timedelta(hours=6)).dt.normalize().values.astype(
                    "datetime64[D]"), gap=gap, newseg=newseg, tick=0.25, cost=0.913, pct=False, name="NQL_1h")


# ------------------------------------------------------------------ features (per segment, causal)
def features(D):
    o, h, l, c = D["o"], D["h"], D["l"], D["c"]
    n = len(c)
    seg = np.cumsum(D["newseg"]) - 1
    pos = np.zeros(n, int)
    for t in range(1, n):
        pos[t] = 0 if seg[t] != seg[t - 1] else pos[t - 1] + 1
    tr = np.empty(n)
    for t in range(n):
        tr[t] = h[t] - l[t] if pos[t] == 0 else max(h[t] - l[t], abs(h[t] - c[t - 1]), abs(l[t] - c[t - 1]))
    atr = np.full(n, np.nan)
    for t in range(n):
        if pos[t] == 13:
            atr[t] = tr[t - 13:t + 1].mean()
        elif pos[t] > 13:
            atr[t] = (atr[t - 1] * 13 + tr[t]) / 14
    # Pine percentrank of ATR over the previous 500 values (within the segment's non-NaN run)
    pr = np.full(n, np.nan)
    run = 0
    for t in range(n):
        if pos[t] == 0:
            run = 0
        if not np.isfinite(atr[t]):
            run = 0
            continue
        if run >= 500:
            w = atr[t - 500:t]
            pr[t] = 100.0 * np.count_nonzero(w <= atr[t]) / 500
        run += 1
    # vol regime, hysteresis (C<=20 enter, >30 leave; E>=80 enter, <70 leave; dwell 5); -1 unknown
    vr = np.full(n, -1)
    cur, age = -1, 0
    for t in range(n):
        if pos[t] == 0 or not np.isfinite(pr[t]):
            cur, age = -1, 0
            if not np.isfinite(pr[t]):
                continue
        p = pr[t]
        if cur == -1:
            cur = 0 if p <= 20 else (2 if p >= 80 else 1); age = 0
        else:
            age += 1
            if age >= 5:
                nw = cur
                if cur == 0 and p > 30:
                    nw = 2 if p >= 80 else 1
                elif cur == 2 and p < 70:
                    nw = 0 if p <= 20 else 1
                elif cur == 1:
                    nw = 0 if p <= 20 else (2 if p >= 80 else 1)
                if nw != cur:
                    cur, age = nw, 0
        vr[t] = cur
    # p=3 pivots usable at i+3, close-break structure
    st = np.zeros(n, int); brk = np.zeros(n, int); lvl = np.full(n, np.nan)
    SH = SL = np.nan; cs = 0
    for t in range(n):
        if pos[t] == 0:
            SH = SL = np.nan; cs = 0
        i = t - 3
        if i >= 3 and pos[t] >= 6:
            if h[i] > h[i - 3:i].max() and h[i] >= h[i + 1:t + 1].max():
                SH = h[i]
            if l[i] < l[i - 3:i].min() and l[i] <= l[i + 1:t + 1].min():
                SL = l[i]
        if np.isfinite(SH) and c[t] > SH:
            brk[t] = 1; lvl[t] = SH; cs = 1; SH = np.nan
        elif np.isfinite(SL) and c[t] < SL:
            brk[t] = -1; lvl[t] = SL; cs = -1; SL = np.nan
        st[t] = cs
    hr = D["et"].dt.hour.values
    sess = np.where((hr >= 18) | (hr < 2), 0, np.where(hr < 8, 1, np.where(hr < 12, 2, np.where(hr < 16, 3, 4))))
    nxt_gap = np.r_[D["gap"][1:], np.inf]
    nxt_new = np.r_[D["newseg"][1:], True]
    flat = (nxt_gap > 4.0) | nxt_new
    return dict(seg=seg, pos=pos, atr=atr, vr=vr, st=st, brk=brk, lvl=lvl, sess=sess, flat=flat)


def split_of(t, n):
    b1, b2 = int(0.5 * n), int(0.7 * n)
    if t < b1:
        sp, a, b = 0, 0, b1
    elif t < b2:
        sp, a, b = 1, b1, b2
    else:
        sp, a, b = 2, b2, n
    if sp > 0 and t < a + 30:
        return -1
    if sp < 2 and t + 27 >= b:
        return -1
    return sp


# ------------------------------------------------------------------ TC_RETEST triggers (A.3)
def tc_retest(D, F):
    o, h, l, c = D["o"], D["h"], D["l"], D["c"]
    A, n = F["atr"], len(c)
    ev = []
    for j in np.flatnonzero(F["brk"] != 0):
        d = int(F["brk"][j]); Lv = F["lvl"][j]
        for t in range(j + 1, min(j + 13, n)):
            if F["seg"][t] != F["seg"][j] or F["st"][t] != d or not np.isfinite(A[t]):
                break
            if d * (c[t] - Lv) < -0.25 * A[t]:
                break
            near = (l[t] <= Lv + 0.15 * A[t]) if d == 1 else (h[t] >= Lv - 0.15 * A[t])
            if near and d * (c[t] - Lv) > 0 and d * (c[t] - o[t]) > 0:
                if F["pos"][t] >= 100 and A[t] > 0:
                    I = (min(l[t], Lv) - 0.1 * A[t]) if d == 1 else (max(h[t], Lv) + 0.1 * A[t])
                    ev.append((t, d, I))
                break
    ev.sort(key=lambda r: (r[0], -r[1]))
    out, last = [], {1: -10 ** 9, -1: -10 ** 9}
    for t, d, I in ev:
        if t - last[d] <= 6:          # cooldown measured from the last trigger that passed it (E16 implementation)
            continue
        last[d] = t
        S = d * (c[t] - I)
        if S <= 0 or S > 4 * A[t]:
            continue
        if S < 0.25 * A[t]:
            I = c[t] - d * 0.25 * A[t]; S = 0.25 * A[t]
        out.append(dict(t=t, d=d, I=I, S=S, A=A[t], C=c[t], T2R=c[t] + d * 2 * S))
    return out


# ------------------------------------------------------------------ trade simulator (A.4), written independently
def trade(D, F, t, d, I, T):
    o, h, l, c, tick = D["o"], D["h"], D["l"], D["c"], D["tick"]
    n = len(c); e = t + 1
    if e >= n or F["flat"][t]:
        return None
    ent = o[e]
    if not (d * (ent - I) > 0 and d * (T - ent) > 0):
        return None
    for b in range(e, n):
        if b > e:
            if d * (o[b] - I) <= 0:
                return ent, o[b], -1, b
            if d * (o[b] - T) >= 0:
                return ent, o[b], 1, b
        stop = (l[b] <= I) if d == 1 else (h[b] >= I)
        tgt = (h[b] >= T + tick) if d == 1 else (l[b] <= T - tick)
        if stop:
            return ent, I, -1, b
        if tgt:
            return ent, T, 1, b
        if b == e + H - 1 or F["flat"][b]:
            return ent, c[b], 0, b
    return ent, c[n - 1], 0, n - 1


def rpack(D, res, d, S):
    ent, px, oc, x = res
    g = d * (px - ent)
    cost = D["cost"] * ent if D["pct"] else D["cost"]
    return g / S, (g - cost) / S, oc, x


def boot(x, days, B=2000, block=5, seed=99):
    x = np.asarray(x, float); dd = np.asarray(days).astype("datetime64[D]")
    u, inv = np.unique(dd, return_inverse=True); nd = len(u)
    s = np.bincount(inv, weights=x, minlength=nd); cn = np.bincount(inv, minlength=nd).astype(float)
    rng = np.random.default_rng(seed)
    st = rng.integers(0, nd, size=(B, -(-nd // block)))
    idx = ((st[:, :, None] + np.arange(block)) % nd).reshape(B, -1)[:, :nd]
    bs = s[idx].sum(1) / cn[idx].sum(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(mean=round(float(x.mean()), 4), lo=round(float(lo), 4), hi=round(float(hi), 4),
                p_le0=round(float((bs <= 0).mean()), 4), n=int(len(x)))


def run(D):
    F = features(D)
    n = len(D["c"])
    evs = tc_retest(D, F)
    for e in evs:
        e["split"] = split_of(e["t"], n)
    mine = pd.DataFrame(evs)
    mine = mine[mine.split >= 0].reset_index(drop=True)
    # ---- 1. trigger agreement with E16 (TC_RETEST rows of the dev + test pickles)
    e16 = pd.concat([pd.read_pickle(os.path.join(OUT16, f"events_{D['name']}{s}.pkl")) for s in ("", "_TEST")])
    e16 = e16[e16.setup_name == "TC_RETEST"].reset_index(drop=True)
    mg = mine.merge(e16[["t", "dir", "I", "T", "T2R", "split", "st_k0_S_24", "gR_k0_S_24", "nR_k0_S_24",
                         "gR_k0_R2_24", "nR_k0_R2_24", "st_k0_R2_24", "volreg", "sess"]],
                    left_on=["t", "d"], right_on=["t", "dir"], how="outer", indicator=True, suffixes=("", "_e16"))
    both = mg[mg._merge == "both"]
    agree = dict(mine=int(len(mine)), e16=int(len(e16)), both=int(len(both)),
                 only_mine=int((mg._merge == "left_only").sum()), only_e16=int((mg._merge == "right_only").sum()),
                 I_maxabs_diff=float(np.max(np.abs(both.I - both.I_e16))) if len(both) else None,
                 T2R_maxabs_diff=float(np.max(np.abs(both.T2R - both.T2R_e16))) if len(both) else None,
                 split_mismatch=int((both.split != both.split_e16).sum()))
    # ---- 2. trade agreement on E16's own levels (primary T and 2R)
    mism = {"S": 0, "R2": 0}; cnt = {"S": 0, "R2": 0}; maxd = {"S": 0.0, "R2": 0.0}
    for _, r in both.iterrows():
        S = r.d * (r.C - r.I)
        for tg, T, col in (("S", r["T"], "k0_S_24"), ("R2", r.T2R_e16, "k0_R2_24")):
            res = trade(D, F, int(r.t), int(r.d), r.I_e16, T)
            ok16 = r[f"st_{col}"] == 0
            if res is None:
                if ok16:
                    mism[tg] += 1
                continue
            cnt[tg] += 1
            if not ok16:
                mism[tg] += 1; continue
            gR, nR, _, _ = rpack(D, res, int(r.d), r.d * (r.C - r.I_e16))
            dlt = abs(nR - r[f"nR_{col}"])
            maxd[tg] = max(maxd[tg], dlt)
            if dlt > 1e-9:
                mism[tg] += 1
    agree.update(trades_checked=cnt, trade_mismatches=mism, max_abs_nR_diff=maxd)
    # ---- 3. my own matched random baseline (2R target = fully independent levels; primary T = E16's T in ATR units)
    rng = np.random.default_rng(424242)
    allsp = np.array([split_of(t, n) for t in range(n)])
    okbar = (F["pos"] >= 100) & np.isfinite(F["atr"]) & (F["atr"] > 0)
    out = {}
    cache = {}
    tbl = both.copy()
    for design in ("A", "B"):
        rows = []
        for _, r in tbl.iterrows():
            t, d = int(r.t), int(r.d)
            kk = (design, int(r.split), int(F["sess"][t]), int(F["vr"][t]), d if design == "B" else 0)
            if kk not in cache:
                key = okbar & (allsp == r.split) & (F["sess"] == F["sess"][t]) & (F["vr"] == F["vr"][t])
                if design == "B":
                    key = key & (F["st"] == d)
                cache[kk] = np.flatnonzero(key)
            pool = cache[kk]
            if len(pool) == 0:
                continue
            S = d * (r.C - r.I_e16)
            for tg, Dist in (("S", d * (r["T"] - r.C)), ("R2", 2 * S)):
                res = trade(D, F, t, d, r.I_e16, r.C + d * Dist)
                if res is None:
                    continue
                gR, nR, oc, _ = rpack(D, res, d, S)
                sa, da = S / r.A, Dist / r.A
                rg, rn, rh = [], [], []
                for tp in pool[rng.integers(0, len(pool), DRAW)]:
                    Ap, Cp = F["atr"][tp], D["c"][tp]
                    Ip, Tp = Cp - d * sa * Ap, Cp + d * da * Ap
                    rr = trade(D, F, int(tp), d, Ip, Tp)
                    if rr is None:
                        continue
                    a, b_, oc2, _ = rpack(D, rr, d, sa * Ap)
                    rg.append(a); rn.append(b_); rh.append(oc2 == 1)
                    if len(rg) >= M:
                        break
                if not rg:
                    continue
                rows.append(dict(tg=tg, split=int(r.split), day=D["sday"][t], gR=gR, nR=nR, hit=oc == 1,
                                 rgR=np.mean(rg), rnR=np.mean(rn), rhit=np.mean(rh), btc=0))
        R = pd.DataFrame(rows)
        for tg in ("S", "R2"):
            for sp_lab, sps in (("dev", (0, 1)), ("test", (2,))):
                g = R[(R.tg == tg) & R.split.isin(sps)]
                out[f"{design}|{tg}|{sp_lab}"] = dict(
                    n=int(len(g)), gR=round(float(g.gR.mean()), 4), nR=round(float(g.nR.mean()), 4),
                    gedge=boot((g.gR - g.rgR).values, g.day.values), nedge=boot((g.nR - g.rnR).values, g.day.values),
                    hitdiff=round(float((g.hit - g.rhit).mean()), 4))
        R.to_pickle(os.path.join(OUT, f"independent_rows_{D['name']}_{design}.pkl"))
    return agree, out


if __name__ == "__main__":
    allres = {}
    for loader in (load_btc, load_nql):
        D = loader()
        agree, out = run(D)
        allres[D["name"]] = dict(agreement=agree, edges=out)
        print(D["name"], json.dumps(agree, default=str))
        for k, v in out.items():
            print("  ", k, v)
        sys.stdout.flush()
    json.dump(allres, open(os.path.join(OUT, "independent_tc_retest.json"), "w"), indent=1, default=str)
