"""R10 (5): independent re-implementation of TC_RETEST (A.2 structure p=3, A.3 rule, A.4 engine, A.5 matched random) on the
1h family, written from the pre-registration text without importing e16feat / e16setups / e16sim / e16run.
Only the data loader e16data.load (guards, segments, flatten flags, costs) is reused.
Also runs two EXPLORATORY controls (labelled as such): COLOUR (random bars with the same bar colour as the trade
direction) and ANCHOR (random same-colour bars whose stop is anchored below their own low with the event's ATR offset)."""
import sys
import numpy as np, pandas as pd
from numba import njit
from r10_common import AS, OUT, R10OUT
import e16data  # data loader only (guards, segments, flatten flags, costs)

@njit(cache=True)
def feats(o, h, l, c, seg):
    n = len(c); atr = np.full(n, np.nan); pos = np.zeros(n, np.int64)
    s0 = 0; acc = 0.0
    for t in range(n):
        if t == 0 or seg[t] != seg[t-1]:
            s0 = t; acc = 0.0
        p = t - s0; pos[t] = p
        tr = h[t] - l[t] if p == 0 else max(h[t] - l[t], abs(h[t] - c[t-1]), abs(l[t] - c[t-1]))
        if p < 14:
            acc += tr
            if p == 13: atr[t] = acc / 14.0
        else:
            atr[t] = atr[t-1] + (tr - atr[t-1]) / 14.0
    # Pine-style percentrank of ATR over the previous 500 values, within the non-NaN run of the segment
    pr = np.full(n, np.nan); run = 0
    for t in range(n):
        if np.isnan(atr[t]):
            run = 0; continue
        if run >= 500:
            k = 0
            for j in range(t - 500, t):
                if atr[j] <= atr[t]: k += 1
            pr[t] = k / 5.0
        run += 1
    # hysteresis C (<=20 in, >30 out), E (>=80 in, <70 out), dwell 5; -1 unknown
    vr = np.full(n, -1, np.int64); cur = -1; age = 0
    for t in range(n):
        if pos[t] == 0: cur = -1; age = 0
        if np.isnan(pr[t]):
            cur = -1; age = 0; continue
        if cur == -1:
            cur = 0 if pr[t] <= 20 else (2 if pr[t] >= 80 else 1); age = 0
        else:
            age += 1
            if age >= 5:
                nw = cur
                if cur == 0 and pr[t] > 30: nw = 2 if pr[t] >= 80 else 1
                elif cur == 2 and pr[t] < 70: nw = 0 if pr[t] <= 20 else 1
                elif cur == 1:
                    if pr[t] <= 20: nw = 0
                    elif pr[t] >= 80: nw = 2
                if nw != cur: cur = nw; age = 0
        vr[t] = cur
    # p=3 pivots confirmed at i+3; close-break structure
    st = np.zeros(n, np.int64); brk = np.zeros(n, np.int64); lvl = np.full(n, np.nan)
    SH = np.nan; SL = np.nan; cs = 0
    for t in range(n):
        if pos[t] == 0: SH = np.nan; SL = np.nan; cs = 0
        i = t - 3
        if i >= 0 and pos[t] >= 6:
            hi = True; lo = True
            for j in range(i - 3, i):
                if not (h[i] > h[j]): hi = False
                if not (l[i] < l[j]): lo = False
            for j in range(i + 1, t + 1):
                if h[j] > h[i]: hi = False
                if l[j] < l[i]: lo = False
            if hi: SH = h[i]
            if lo: SL = l[i]
        if not np.isnan(SH) and c[t] > SH:
            brk[t] = 1; lvl[t] = SH; cs = 1; SH = np.nan
        elif not np.isnan(SL) and c[t] < SL:
            brk[t] = -1; lvl[t] = SL; cs = -1; SL = np.nan
        st[t] = cs
    return atr, pos, vr, st, brk, lvl

def retest_triggers(o, h, l, c, seg, atr, pos, st, brk, lvl):
    n = len(c); out = []
    for j in np.flatnonzero(brk != 0):
        d = int(brk[j]); Lv = lvl[j]
        for t in range(j + 1, min(j + 13, n)):
            if seg[t] != seg[j] or st[t] != d or not np.isfinite(atr[t]): break
            A = atr[t]
            if d * (c[t] - Lv) < -0.25 * A: break                      # close beyond Lv by > 0.25 A against the break
            touch = (l[t] <= Lv + 0.15 * A) if d == 1 else (h[t] >= Lv - 0.15 * A)
            if touch and d * (c[t] - Lv) > 0 and d * (c[t] - o[t]) > 0:
                if pos[t] >= 100 and A > 0:
                    I = (min(l[t], Lv) - 0.1 * A) if d == 1 else (max(h[t], Lv) + 0.1 * A)
                    out.append((t, d, I))
                break
    out.sort(key=lambda r: (r[0], -r[1]))
    ev = []; last = {1: -10**9, -1: -10**9}
    for t, d, I in out:                                           # 6-bar cooldown on raw triggers, then risk bounds
        if t - last[d] <= 6: continue
        last[d] = t
        A = atr[t]; S = d * (c[t] - I)
        if S <= 0 or S > 4 * A: continue
        if S < 0.25 * A: S = 0.25 * A; I = c[t] - d * S
        ev.append((t, d, I, S, A))
    return ev

@njit(cache=True)
def trade(o, h, l, c, flat, t, d, I, T, H, tick):
    """A.4: entry at open t+1; gap exits at later opens; stop first on ties; target needs +1 tick; time / flatten exit.
    Returns (ok, entry, exit)."""
    n = len(c); e = t + 1
    if e >= n or flat[t]: return 0, 0.0, 0.0
    ent = o[e]
    if d * (ent - I) <= 0 or d * (T - ent) <= 0: return 0, 0.0, 0.0
    b = e
    while b < n:
        if b > e:
            if d * (o[b] - I) <= 0: return 1, ent, o[b]
            if d * (o[b] - T) >= 0: return 1, ent, o[b]
        stp = (l[b] <= I) if d == 1 else (h[b] >= I)
        tgt = (h[b] >= T + tick) if d == 1 else (l[b] <= T - tick)
        if stp: return 1, ent, I
        if tgt: return 1, ent, T
        if b == e + H - 1 or flat[b]: return 1, ent, c[b]
        b += 1
    return 1, ent, c[n - 1]

def split_of(t, n):
    b1, b2 = int(0.5 * n), int(0.7 * n)
    sp = 0 if t < b1 else (1 if t < b2 else 2)
    st = [0, b1, b2][sp]; en = [b1, b2, n][sp]
    if sp > 0 and t < st + 30: return -1
    if sp < 2 and t + 27 >= en: return -1
    return sp

def run(name, M=10, R=60, seed=777):
    df, meta = e16data.load(name)
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    seg = df.seg.values.astype(np.int64); flat = df.flat_before.values.astype(np.bool_)
    tick = float(meta["tick"]); n = len(c)
    atr, pos, vr, st, brk, lvl = feats(o, h, l, c, seg)
    hr = df.ts.dt.hour.values
    sess = np.select([(hr >= 18) | (hr < 2), hr < 8, hr < 12, hr < 16], [0, 1, 2, 3], 4)
    ev = retest_triggers(o, h, l, c, seg, atr, pos, st, brk, lvl)
    stored = pd.concat([pd.read_pickle(f"{OUT}/events_{name}.pkl"), pd.read_pickle(f"{OUT}/events_{name}_TEST.pkl")])
    stored = stored[stored.setup_name == "TC_RETEST"].set_index(["t", "dir"])
    sp_all = np.array([split_of(t, n) for t in range(n)])
    okbar = (pos >= 100) & np.isfinite(atr) & (atr > 0)
    colour = np.sign(c - o)
    rng = np.random.default_rng(seed + sum(map(ord, name)))
    rows = []
    for (t, d, I, S, A) in ev:
        sp = split_of(t, n)
        if sp < 0: continue
        Ts = stored["T"].get((t, d), np.nan) if (t, d) in stored.index else np.nan
        Lt = l[t] if d == 1 else h[t]
        off = d * (Lt - I) / A                  # event stop offset beyond its own bar extreme, ATR units
        pool = np.flatnonzero(okbar & (sp_all == sp) & (sess == sess[t]) & (vr == vr[t]))
        pool_col = pool[colour[pool] == d]
        rec = dict(ds=name, t=t, d=d, I=I, S=S, A=A, split=sp, date=df.sday.values[t], in_stored=(t, d) in stored.index,
                   I_stored=stored["I"].get((t, d), np.nan) if (t, d) in stored.index else np.nan)
        for tg, T in (("R2", c[t] + d * 2 * S), ("S", Ts)):
            if not np.isfinite(T): continue
            ok, ent, ex = trade(o, h, l, c, flat, t, d, I, T, 24, tick)
            if not ok: continue
            rec[f"gR_{tg}"] = d * (ex - ent) / S
            Datr = d * (T - c[t]) / A; rr = Datr / (S / A)
            for ctl, pl in (("GEOM", pool), ("COLOUR", pool_col), ("ANCHOR", pool_col)):
                if len(pl) == 0: continue
                draws = pl[rng.integers(0, len(pl), R)]; vals = []
                for tp in draws:
                    Ap = atr[tp]
                    if ctl == "ANCHOR":
                        Ip = (l[tp] if d == 1 else h[tp]) - d * off * Ap
                        Sp = d * (c[tp] - Ip)
                        if Sp <= 0 or Sp > 4 * Ap: continue
                        if Sp < 0.25 * Ap: Sp = 0.25 * Ap; Ip = c[tp] - d * Sp
                        Tp = c[tp] + d * rr * Sp
                    else:
                        Sp = S / A * Ap; Ip = c[tp] - d * Sp; Tp = c[tp] + d * Datr * Ap
                    okp, ep, xp = trade(o, h, l, c, flat, tp, d, Ip, Tp, 24, tick)
                    if not okp: continue
                    vals.append(d * (xp - ep) / Sp)
                    if len(vals) >= M: break
                if vals: rec[f"{ctl}_{tg}"] = np.mean(vals)
        rows.append(rec)
    E = pd.DataFrame(rows)
    # agreement with the stored E16 events (same (t, dir), same stop level)
    st_keys = set(stored.index)
    mine = set(zip(E.t, E.d))
    agree_I = np.nanmax(np.abs(E.I - E.I_stored)) if E.in_stored.any() else np.nan
    print(f"{name}: R10 events {len(E)} | stored {len(st_keys)} | common {len(mine & st_keys)} | max |I diff| on common {agree_I:.3g}", flush=True)
    return E

if __name__ == "__main__":
    names = sys.argv[1:] or ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"]
    E = pd.concat([run(nm) for nm in names], ignore_index=True)
    tag = names[0].split("_")[1]
    E.to_pickle(f"{R10OUT}/r10_retest_{tag}.pkl")
    E["date"] = pd.to_datetime(E.date).values.astype("datetime64[D]")
    def bm(x, dts, seed=5):
        x = np.asarray(x, float); ok = np.isfinite(x); x = x[ok]; dts = np.asarray(dts)[ok]
        u, inv = np.unique(dts, return_inverse=True); s = np.bincount(inv, x); cn = np.bincount(inv).astype(float)
        idx = AS.stationary_bootstrap_indices(len(u), 5, 2000, np.random.default_rng(seed))
        bs = s[idx].sum(1) / cn[idx].sum(1)
        return len(x), x.mean(), *np.percentile(bs, [2.5, 97.5])
    for lab, msk in (("DEV", E.split < 2), ("TEST", E.split == 2)):
        for sub, m2 in (("all", np.ones(len(E), bool)), ("BTC", E.ds.values == "BTC_1h"), ("exBTC", E.ds.values != "BTC_1h")):
            g = E[msk & m2]
            if len(g) == 0: continue
            for tg in ("S", "R2"):
                if f"gR_{tg}" not in g: continue
                line = [f"{lab:4s} {sub:5s} {tg:2s} gross R " + "n=%d %.3f [%.3f, %.3f]" % bm(g[f"gR_{tg}"], g.date)]
                for ctl in ("GEOM", "COLOUR", "ANCHOR"):
                    k = f"{ctl}_{tg}"
                    if k in g:
                        line.append(f"{ctl} {np.nanmean(g[k]):+.3f} edge " + "n=%d %+.3f [%+.3f, %+.3f]" % bm(g[f"gR_{tg}"] - g[k], g.date))
                print(" | ".join(line), flush=True)
