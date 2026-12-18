"""R10 red-team: independent re-implementation of the E2 signal states and the primary onset engine, written
from the pre-registration text (A2-A5), not from e2features/e2engine. Shares only the data loader.
Compares states, trade lists and the OOS headline metrics (n, mean net R, mean net bp) with the stored results.
Also measures the effect of the one ambiguous spec reading found (DOL swing-level buffer, see notes)."""
import json
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
E2 = os.path.dirname(HERE)
sys.path.insert(0, E2)
import e2data as D  # noqa: E402
import e2features as FE  # noqa: E402  (only used for the comparison, never for computing)


def rma_atr(h, l, c, n=14):
    tr = np.empty(len(c)); tr[0] = h[0] - l[0]
    pc = c[:-1]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - pc), np.abs(l[1:] - pc)])
    a = np.full(len(c), np.nan); a[n - 1] = tr[:n].mean()
    for i in range(n, len(c)):
        a[i] = a[i - 1] + (tr[i] - a[i - 1]) / n
    return a


def ema_rec(x, n):
    a = 2.0 / (n + 1); out = np.empty(len(x)); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def pivots_vec(h, l, p=3):
    """vectorised: swing-high flag at pivot bar i, value placed at confirmation bar i+p."""
    s = pd.Series(h); sl = pd.Series(l)
    left_max = s.shift(1).rolling(p).max()            # max H[i-p..i-1]
    right_max = s[::-1].shift(1).rolling(p).max()[::-1]  # max H[i+1..i+p]
    left_min = sl.shift(1).rolling(p).min()
    right_min = sl[::-1].shift(1).rolling(p).min()[::-1]
    isph = (s > left_max) & (s >= right_max)
    ispl = (sl < left_min) & (sl <= right_min)
    ph = np.full(len(h), np.nan); pl = np.full(len(h), np.nan)
    i = np.flatnonzero(isph.values); ph[i + p] = h[i]
    j = np.flatnonzero(ispl.values); pl[j + p] = l[j]
    return ph, pl


def features(df, dol_buffer="fifo"):
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    n = len(c)
    atr = rma_atr(h, l, c)
    cl = pd.Series(c)
    mom = np.tanh(((cl - cl.shift(20)) / (pd.Series(atr) * np.sqrt(20))).values)
    e80 = ema_rec(c, 80)
    htf = np.r_[np.zeros(4), np.sign(e80[4:] - e80[:-4])]
    # prior session-day / ISO-week high/low: aggregate, then shift by one period in chronological order
    sess = pd.to_datetime(df.sess.values)
    def prior(key):
        g = pd.DataFrame({"k": key, "h": h, "l": l}).groupby("k").agg(h=("h", "max"), l=("l", "min")).sort_index()
        ph_, pl_ = g.h.shift(), g.l.shift()
        return pd.Series(key).map(ph_).values, pd.Series(key).map(pl_).values
    pdh, pdl = prior(sess.values)
    iso = sess.isocalendar()
    wkey = (iso.year.values.astype(int) * 100 + iso.week.values.astype(int))
    pwh, pwl = prior(wkey)
    ph, pl = pivots_vec(h, l)
    struct = np.zeros(n, int); ubrk = np.zeros(n, bool); dbrk = np.zeros(n, bool)
    swb = np.zeros(n, bool); sws = np.zeros(n, bool); dol = np.full(n, np.nan)
    cur_h = None; cur_l = None; st = 0
    allh = []; alll = []  # (level) lists of unswept confirmed swings in confirmation order
    newday = np.r_[True, sess.values[1:] != sess.values[:-1]]
    ds = 0; done_b = done_s = False
    for t in range(n):
        if newday[t]:
            ds = t; done_b = done_s = False
        if ph[t] == ph[t]:
            cur_h = ph[t]; allh.append(ph[t])
            if dol_buffer == "fifo" and len(allh) > 5:
                allh.pop(0)
        if pl[t] == pl[t]:
            cur_l = pl[t]; alll.append(pl[t])
            if dol_buffer == "fifo" and len(alll) > 5:
                alll.pop(0)
        up = cur_h is not None and c[t] > cur_h
        dn = cur_l is not None and c[t] < cur_l
        if up:
            ubrk[t] = True; cur_h = None
        if dn:
            dbrk[t] = True; cur_l = None
        if up != dn:
            st = 1 if up else -1
        struct[t] = st
        allh = [x for x in allh if h[t] <= x]
        alll = [x for x in alll if l[t] >= x]
        lo3 = l[max(ds, t - 2):t + 1].min(); hi3 = h[max(ds, t - 2):t + 1].max()
        if not done_b and pdl[t] == pdl[t] and lo3 < pdl[t] < c[t]:
            swb[t] = True; done_b = True
        if not done_s and pdh[t] == pdh[t] and hi3 > pdh[t] > c[t]:
            sws[t] = True; done_s = True
        if atr[t] == atr[t] and atr[t] > 0:
            hs = allh if dol_buffer == "fifo" else allh[-5:]
            ls = alll if dol_buffer == "fifo" else alll[-5:]
            up_c = [x for x in hs + [pdh[t], pwh[t]] if x == x and x > c[t]]
            dn_c = [x for x in ls + [pdl[t], pwl[t]] if x == x and x < c[t]]
            du = min(10.0, (min(up_c) - c[t]) / atr[t]) if up_c else 10.0
            dd = min(10.0, (c[t] - max(dn_c)) / atr[t]) if dn_c else 10.0
            dol[t] = (dd - du) / (dd + du) if dd + du > 0 else 0.0
    return dict(o=o, c=c, atr=atr, mom=mom, htf=htf, struct=struct, ubrk=ubrk, dbrk=dbrk, swb=swb, sws=sws, dol=dol)


def lev(S, b, s, strict=False):
    r = np.zeros(len(S), int); v = np.nan_to_num(S, nan=0.0)
    r[(v > b) if strict else (v >= b)] = 1; r[(v < -b) if strict else (v <= -b)] = -1
    r[v >= s] = 2; r[v <= -s] = -2; r[np.isnan(S)] = 0
    return r


def states(F):
    n = len(F["c"]); m = F["mom"]; st = F["struct"].astype(float)
    R = {"C1_STRUCT_MOM": lev(0.5 * st + 0.5 * m, 0.5, 0.75, strict=True)}
    r2 = np.zeros(n, int)
    evb = np.flatnonzero(F["swb"]); evs = np.flatnonzero(F["sws"])
    ub = np.flatnonzero(F["ubrk"]); dbk = np.flatnonzero(F["dbrk"])
    for t in range(n):
        def active(ev, brk, sgn):
            k = np.searchsorted(ev, t, side="right") - 1
            if k < 0 or t - ev[k] > 11:
                return False
            j = np.searchsorted(brk, t, side="right") - 1
            return j >= 0 and brk[j] >= ev[k] and F["struct"][t] == sgn
        bu = active(evb, ub, 1); be = active(evs, dbk, -1)
        mm = 0.0 if np.isnan(m[t]) else m[t]
        if bu and not be:
            r2[t] = 2 if mm >= 0.5 else 1
        elif be and not bu:
            r2[t] = -2 if mm <= -0.5 else -1
    R["C2_SWEEP_RECLAIM"] = r2
    R["C3_DOL_DIR"] = lev(F["dol"], 0.33, 0.6)
    R["C4_COMPOSITE"] = lev((st + m + F["dol"]) / 3.0, 0.4, 0.7)
    out = {}
    for k, r in R.items():
        out[k + "|FAST"] = r
        sg = np.sign(r); b = np.zeros(n, int)
        same3 = np.r_[np.zeros(2, bool), (sg[2:] == sg[1:-1]) & (sg[1:-1] == sg[:-2])]
        ok = same3 & (sg != 0) & (F["htf"] == sg)
        b[ok] = r[ok]
        out[k + "|BALANCED"] = b
    return out


def onset(state, F, df, meta, lo, hi, H, start):
    o = F["o"]; atr = F["atr"]; sgn = np.sign(state)
    bad = df.guard.values.astype(bool) | (df.gap_days.values > 4.0)
    res = []; t = max(start, 1)
    while t < hi:
        if sgn[t] != 0 and sgn[t] != sgn[t - 1]:
            e, x = t + 1, t + 1 + H
            if x >= hi:
                break
            if not bad[e + 1:x + 1].any() and atr[t] == atr[t] and atr[t] > 0:
                ep, xp = o[e], o[x]
                cost = meta["cost_side"] * (ep + xp) if meta["pct"] else 2 * meta["cost_side"]
                pnl = sgn[t] * (xp - ep) - cost
                res.append((t, sgn[t], pnl / atr[t], pnl / ep))
                t = x
                continue
        t += 1
    return np.array(res) if res else np.zeros((0, 4))


if __name__ == "__main__":
    todo = sys.argv[1:] or ["NQ_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQ_15m"]
    OUT = os.path.join(E2, "out")
    for name in todo:
        df, meta = D.load(name)
        F = features(df)
        S = states(F)
        Sref = FE.all_states(FE.compute_features(df))
        n = len(df); i60 = int(0.6 * n); H = 12
        ref = json.load(open(os.path.join(OUT, f"res_{name}.json")))["variants"]
        line = []
        for v in S:
            mism = int((S[v] != Sref[v]).sum())
            tr = onset(S[v], F, df, meta, i60, n, H, i60 + H)
            m = ref[f"{v}|H12|onset"]["OOS"]
            okn = len(tr) == m["n"]
            okR = len(tr) == 0 or abs(tr[:, 2].mean() - m["avg_R"]) < 1e-9
            okb = len(tr) == 0 or abs(tr[:, 3].mean() * 1e4 - m["avg_bp"]) < 1e-6
            line.append(f"{v}: state-mismatch {mism}, OOS n {len(tr)} vs {m['n']}, R {tr[:,2].mean() if len(tr) else float('nan'):.4f} vs {m['avg_R']:.4f} {'OK' if okn and okR and okb else 'DIFF'}")
        print(name, "\n  " + "\n  ".join(line), flush=True)
        # ambiguity: 'the 5 most recent confirmed swing highs not yet traded through' read as all-unswept-then-last-5
        F2 = features(df, dol_buffer="all")
        S2 = states(F2)
        for v in ["C3_DOL_DIR|FAST", "C3_DOL_DIR|BALANCED", "C4_COMPOSITE|FAST", "C4_COMPOSITE|BALANCED"]:
            tr = onset(S2[v], F2, df, meta, i60, n, H, i60 + H)
            print(f"  alt DOL buffer {v}: states differ on {int((S2[v] != S[v]).sum())} bars ({100*(S2[v] != S[v]).mean():.2f}%), "
                  f"OOS n {len(tr)}, mean net R {tr[:,2].mean():.4f}, mean net bp {tr[:,3].mean()*1e4:.2f}", flush=True)
