"""R10 third pass (2026-12-04): independent re-implementation of E12 A4/A5/A6/A7 for cells that neither earlier R10 pass
re-implemented (CL 15m C1M, RTY 5m C1M, ES 1h C1H, P0 proxy, primary config), written from the pre-registration text only.
No import of e12lib, e2features or apexstats; plain Python loops; own moving-block bootstrap with different seeds.
Also an independent Part 1 CMR_MFE (H = 12, BASE) for CL 1m, RTY 5m, ES 1h and GC 15m.
usage: r10d_indep.py   (prints a comparison with results/p3_cells.csv and results/p1_cmr.csv)"""
import os
import sys
import glob
import numpy as np
import pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
CME = SP + "/brief/study/amt_data/cme"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = 12
ROLLS = pd.to_datetime(["2025-06-08 22:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"])
# A3 BASE round trip in ticks: spread_RT + 2*slip + 2*comm/tick_value
SPEC = {"CL": (0.01, 10.0, 3.00, 1.0), "RTY": (0.10, 5.0, 2.88, 1.25), "ES": (0.25, 12.5, 2.88, 1.0),
        "GC": (0.10, 10.0, 3.15, 1.5)}


def base_ticks(sym):
    tick, tv, comm, spread = SPEC[sym]
    return spread + 2 * 0.5 + 2 * comm / tv


def read_cme(sym, kind):
    f = sorted(glob.glob(f"{CME}/{sym}/{sym}_{kind}_*.csv"))[0]
    d = pd.read_csv(f)
    u = pd.to_datetime(d["datetime"])
    et = u.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    x = pd.DataFrame({"ts": et, "utc": u, "open": d.open, "high": d.high, "low": d.low, "close": d.close})
    return x.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def guards_1m(sym, x):
    g = np.zeros(len(x), bool)
    if sym in ("ES", "NQ", "YM", "RTY"):  # A6: first 1m bar at or after each roll reopen
        for r in ROLLS:
            if x.utc.iloc[0] < r:
                j = int(np.searchsorted(x.utc.values, np.datetime64(r)))
                if j < len(x):
                    g[j] = True
    elif sym == "CL":  # A6: open gap > 10 robust sigma of 1m open-close log returns, or after a hole > 50 h
        oc = np.log(x.close.values / x.open.values)
        sig = 1.4826 * np.median(np.abs(oc - np.median(oc)))
        gap = np.abs(np.log(x.open.values[1:] / x.close.values[:-1]))
        hole = np.diff(x.ts.values).astype("timedelta64[s]").astype(float) / 3600.0
        g[1:] = (gap > 10 * sig) | (hole > 50)
    return g


def gc_clean(x):
    """A1 GC de-interleave: keep a bar if |open / last kept close - 1| < 0.4%; after 30 rejections accept (guard)."""
    keep = [0]
    guard = [False]
    last = x.close.iloc[0]
    rej = 0
    o, c = x.open.values, x.close.values
    for i in range(1, len(x)):
        if abs(o[i] / last - 1) < 0.004:
            keep.append(i); guard.append(False); last = c[i]; rej = 0
        else:
            rej += 1
            if rej >= 30:
                keep.append(i); guard.append(True); last = c[i]; rej = 0
    y = x.iloc[keep].reset_index(drop=True)
    return y, np.array(guard)


def to_tf(x, g, minutes):
    x = x.copy()
    x["guard"] = g
    if minutes == 1:
        return x[["ts", "open", "high", "low", "close", "guard"]].reset_index(drop=True)
    b = x.ts.dt.floor(f"{minutes}min")
    y = x.groupby(b).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                         guard=("guard", "max")).reset_index().rename(columns={"ts": "ts"})
    return y


def load(cell):
    sym, tf, src = cell
    if src == "C1H":
        x = read_cme(sym, "1h")
        g = x.utc.isin(set(ROLLS)).values if sym in ("ES", "YM", "RTY", "NQ") else np.zeros(len(x), bool)
        y = x[["ts", "open", "high", "low", "close"]].copy()
        y["guard"] = g
    else:
        x = read_cme(sym, "1min")
        if sym == "GC":
            x, g = gc_clean(x)
        else:
            g = guards_1m(sym, x)
        y = to_tf(x, g, {"1m": 1, "5m": 5, "15m": 15, "1h": 60}[tf])
    y = y.reset_index(drop=True)
    y["sess"] = (y.ts + pd.Timedelta(hours=6)).dt.date
    return y


def features(y, tick):
    o, h, l, c = (y[k].values.astype(float) for k in ("open", "high", "low", "close"))
    n = len(c)
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    atr = np.full(n, np.nan)
    atr[13] = tr[:14].mean()
    for i in range(14, n):
        atr[i] = (atr[i - 1] * 13 + tr[i]) / 14
    # pivots p = 3, usable at i + 3
    P = 3
    ph = np.full(n, np.nan); pl = np.full(n, np.nan)
    for i in range(P, n - P):
        if h[i] > h[i - P:i].max() and h[i] >= h[i + 1:i + P + 1].max():
            ph[i + P] = h[i]
        if l[i] < l[i - P:i].min() and l[i] <= l[i + 1:i + P + 1].min():
            pl[i + P] = l[i]
    # prior session-day and prior ISO-week (of the session date) extremes
    sess = pd.Series(y.sess.values)
    dh = y.groupby("sess", sort=False).high.max(); dl = y.groupby("sess", sort=False).low.min()
    pdh = sess.map(dh.shift(1)).values.astype(float); pdl = sess.map(dl.shift(1)).values.astype(float)
    iso = pd.to_datetime(sess).dt.isocalendar()
    wk = (iso.year * 100 + iso.week).values
    tmp = pd.DataFrame({"wk": wk, "h": h, "l": l})
    wh = tmp.groupby("wk", sort=False).h.max(); wl = tmp.groupby("wk", sort=False).l.min()
    pwh = pd.Series(wk).map(wh.shift(1)).values.astype(float); pwl = pd.Series(wk).map(wl.shift(1)).values.astype(float)
    stop_l = np.full(n, np.nan); stop_s = np.full(n, np.nan); up = np.full(n, np.nan); dn = np.full(n, np.nan)
    lows10, highs10, hs5, ls5 = [], [], [], []
    for t in range(n):
        if not np.isnan(pl[t]):
            lows10.append(pl[t]); lows10 = lows10[-10:]
            ls5.append(pl[t])
            if len(ls5) > 5:
                ls5.pop(0)
        if not np.isnan(ph[t]):
            highs10.append(ph[t]); highs10 = highs10[-10:]
            hs5.append(ph[t])
            if len(hs5) > 5:
                hs5.pop(0)
        hs5 = [v for v in hs5 if not h[t] > v]
        ls5 = [v for v in ls5 if not l[t] < v]
        if not np.isnan(atr[t]):
            buf = max(2 * tick, 0.10 * atr[t])
            for v in reversed(lows10):
                if v < c[t]:
                    stop_l[t] = v - buf; break
            for v in reversed(highs10):
                if v > c[t]:
                    stop_s[t] = v + buf; break
        ups = [v for v in hs5 + [pdh[t], pwh[t]] if not np.isnan(v) and v > c[t]]
        dns = [v for v in ls5 + [pdl[t], pwl[t]] if not np.isnan(v) and v < c[t]]
        if ups:
            up[t] = min(ups)
        if dns:
            dn[t] = max(dns)
    gap4 = np.r_[False, np.diff(y.ts.values).astype("timedelta64[s]").astype(float) > 4 * 3600]
    return dict(o=o, h=h, l=l, c=c, atr=atr, stop_l=stop_l, stop_s=stop_s, up=up, dn=dn, gap4=gap4,
                guard=y.guard.values.astype(bool), hour=y.ts.dt.hour.values)


def valid_windows(F):
    n = len(F["c"])
    bad = F["gap4"] | F["guard"]
    ok = np.zeros(n, bool)
    for t in range(100, n - H):
        ok[t] = not bad[t + 1:t + H + 1].any()
    return ok


def fwd(F):
    n = len(F["c"])
    mx = np.full(n, np.nan); mn = np.full(n, np.nan)
    for t in range(n - H):
        mx[t] = F["h"][t + 1:t + H + 1].max(); mn[t] = F["l"][t + 1:t + H + 1].min()
    return mx, mn


def trades(F, cand, lo, hi):
    o, h, l, c, g = F["o"], F["h"], F["l"], F["c"], F["guard"]
    out = []
    t = lo
    busy_until = lo
    while t < hi:
        if t < busy_until or cand[t] == 0:
            t += 1; continue
        d = cand[t]
        if t + H >= hi:
            break
        stp = F["stop_l"][t] if d > 0 else F["stop_s"][t]
        tg = F["up"][t] if d > 0 else F["dn"][t]
        if np.isnan(stp) or g[t + 1:t + H + 1].any():
            t += 1; continue
        ent = o[t + 1]
        if (d > 0 and (ent <= stp or (not np.isnan(tg) and ent >= tg))) or (d < 0 and (ent >= stp or (not np.isnan(tg) and ent <= tg))):
            t += 1; continue
        ex, xb = None, t + H
        for j in range(t + 1, t + H + 1):
            if j > t + 1:
                if d * (o[j] - stp) <= 0:  # opens at or beyond the stop: gap fill at the open
                    ex, xb = o[j], j; break
                if not np.isnan(tg) and d * (o[j] - tg) >= 0:  # opens at or beyond the target: limit fill at the target
                    ex, xb = tg, j; break
            hit_s = l[j] <= stp if d > 0 else h[j] >= stp
            hit_t = (not np.isnan(tg)) and (h[j] >= tg if d > 0 else l[j] <= tg)
            if hit_s and hit_t:
                bull = c[j] >= o[j]  # O-L-H-C if bullish, else O-H-L-C
                low_first = bull
                stop_first = low_first if d > 0 else not low_first
                ex, xb = (stp if stop_first else tg), j; break
            if hit_s:
                ex, xb = stp, j; break
            if hit_t:
                ex, xb = tg, j; break
        if ex is None:
            ex = c[t + H]
        out.append((t, d, ent, ex, stp, tg))
        busy_until = xb
        t += 1
    return np.array(out, float).reshape(-1, 6)


def mbb(x, reps, seed, b=10):
    rng = np.random.default_rng(seed)
    n = len(x)
    k = -(-n // b)
    st = rng.integers(0, n - b + 1, size=(reps, k))
    idx = (st[:, :, None] + np.arange(b)).reshape(reps, -1)[:, :n]
    return x[idx].mean(1)


def p3_cell(cell):
    sym = cell[0]
    tick = SPEC[sym][0]
    cst = base_ticks(sym) * tick
    y = load(cell)
    F = features(y, tick)
    n = len(F["c"])
    atr, c = F["atr"], F["c"]
    elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)
    ok = valid_windows(F) & elig
    mx, mn = fwd(F)
    split = int(0.6 * n)
    isw = ok & (np.arange(n) + H < split)
    up_r, dn_r = (mx - c) / atr, (c - mn) / atr
    m_all = np.median(np.r_[up_r[isw], dn_r[isw]])
    m_h = np.full(24, m_all)
    for hh in range(24):
        s = isw & (F["hour"] == hh)
        if s.sum() >= 20:
            m_h[hh] = np.median(np.r_[up_r[s], dn_r[s]])
    EM = atr * m_h[F["hour"]]
    dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
    res = {}
    for seg, (lo, hi) in {"IS": (100, split), "OOS": (split + H, n)}.items():
        cand = np.zeros(n, int)
        t0 = lo + int(np.flatnonzero(elig[lo:hi])[0])
        gidx = np.arange(t0, hi, H)
        cand[gidx] = dirs[gidx]
        T = trades(F, cand, lo, hi)
        t = T[:, 0].astype(int); d = T[:, 1]
        S = np.abs(c[t] - T[:, 4]); D = np.abs(T[:, 5] - c[t])
        Rw = np.where(np.isfinite(D), np.minimum(D, EM[t]), EM[t])
        TQ = (Rw - cst) / (S + cst)
        Se = np.abs(T[:, 2] - T[:, 4]); mv = d * (T[:, 3] - T[:, 2])
        res[seg] = dict(T=T, TQ=TQ, Rn=(mv - cst) / (Se + cst), Rg=mv / Se, CRR=cst / S)
    I, O = res["IS"], res["OOS"]
    q1, q2 = np.quantile(I["TQ"], [1 / 3, 2 / 3])
    bot, top = O["TQ"] < q1, O["TQ"] >= q2
    out = dict(n_is=len(I["TQ"]), n_oos=len(O["TQ"]), n_bot=int(bot.sum()), n_top=int(top.sum()))
    for nm in ("Rn", "Rg"):
        a, b = O[nm][bot], O[nm][top]
        dd = mbb(a, 5000, 777) - mbb(b, 5000, 778)
        out[f"d_{nm}"] = a.mean() - b.mean()
        out[f"d_{nm}_lo"], out[f"d_{nm}_hi"] = np.percentile(dd, [2.5, 97.5])
    from scipy.stats import spearmanr
    out["rho_TQ_CRR"] = spearmanr(O["TQ"], O["CRR"])[0]
    out["rho_TQ_Rn"] = spearmanr(O["TQ"], O["Rn"])[0]
    out["rho_negCRR_Rn"] = spearmanr(-O["CRR"], O["Rn"])[0]
    return out, res


def p1_cmr(cell):
    sym = cell[0]
    y = load(cell)
    F = features(y, SPEC[sym][0])
    n = len(F["c"])
    ok = valid_windows(F)
    mx, mn = fwd(F)
    c = F["c"]
    mfe = np.r_[(mx - c)[ok], (c - mn)[ok]] / SPEC[sym][0]
    return base_ticks(sym) / np.median(mfe), int(ok.sum())


if __name__ == "__main__":
    P3 = pd.read_csv(os.path.join(HERE, "results/p3_cells.csv"))
    P1 = pd.read_csv(os.path.join(HERE, "results/p1_cmr.csv"))
    print("R10 third pass: independent re-implementation (no e12lib). Primary config BASE|sp|all|g1, proxy P0.")
    for cell in [("CL", "15m", "C1M"), ("RTY", "5m", "C1M"), ("ES", "1h", "C1H")]:
        mine, res = p3_cell(cell)
        e = P3[(P3.dataset == f"{cell[0]}_{cell[1]}_{cell[2]}") & (P3.proxy == "P0") & (P3.cfg == "BASE|sp|all|g1")].iloc[0]
        print(f"\n{cell}: n_is {mine['n_is']} (E12 {int(e.n_is)}), n_oos {mine['n_oos']} (E12 {int(e.n_oos)}), "
              f"n_bot {mine['n_bot']} (E12 {int(e.n_bot)}), n_top {mine['n_top']} (E12 {int(e.n_top)})")
        print(f"  d_net  {mine['d_Rn']:+.4f} [{mine['d_Rn_lo']:+.4f}, {mine['d_Rn_hi']:+.4f}]   E12 {e.d_net:+.4f} [{e.d_net_lo:+.4f}, {e.d_net_hi:+.4f}]")
        print(f"  d_gross {mine['d_Rg']:+.4f} [{mine['d_Rg_lo']:+.4f}, {mine['d_Rg_hi']:+.4f}]   E12 {e.d_gross:+.4f} [{e.d_gross_lo:+.4f}, {e.d_gross_hi:+.4f}]")
        print(f"  rho(TQ,R_net) {mine['rho_TQ_Rn']:+.3f} (E12 {e.rho_TQ:+.3f}); rho(-CRR,R_net) {mine['rho_negCRR_Rn']:+.3f} "
              f"(E12 {e.rho_negCRR:+.3f}); rho(TQ,CRR) {mine['rho_TQ_CRR']:+.3f}")
    print("\nPart 1 CMR_MFE, H = 12, BASE (mine vs results/p1_cmr.csv)")
    for cell in [("CL", "1m", "C1M"), ("RTY", "5m", "C1M"), ("ES", "1h", "C1H"), ("GC", "15m", "C1M")]:
        v, nw = p1_cmr(cell)
        e = P1[(P1.instr == cell[0]) & (P1.tf == cell[1]) & (P1.src == cell[2]) & (P1.H == 12) & (P1.scen == "BASE")].iloc[0]
        print(f"  {cell}: CMR_MFE {v:.4f} (E12 {e.cmr_mfe:.4f}), valid windows {nw} (E12 {int(e.n)})")
