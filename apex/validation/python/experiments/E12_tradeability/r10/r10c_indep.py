"""R10 (second pass, 2026-12-04): independent re-implementation of E12 A4/A5/A7 and A10 for cells the 2026-12-03 pass did
not cover. Own loaders (incl. the A6 roll guard and the D1 in-out guard), own ATR, pivots, stops, DOL targets, P0 grid,
bracket engine, m_h, TQ terciles, CRR bands and moving-block bootstrap. No e12lib code is imported.

usage: r10c_indep.py CELL  with CELL in {BTC_1h, ES_15m, NQ_1m, A10_NQ_1m, A10_NQ_5m, A10_NQ_15m, CMR, ALT_TARGETS}
Compares with E12's stored trades (out/p3/*.npz) or result files (results/h3e_confirmation.csv, results/p1_cmr.csv).
"""
import sys
import math
import numpy as np
import pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
ST = SP + "/brief/study"
E12 = "/home/user/m/apex/validation/python/experiments/E12_tradeability"
H = 12
ROLLS = pd.to_datetime(["2025-06-08 22:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"])


# ------------------------------------------------------------------ loaders (A1, A6, D1)
def et(s):
    return pd.to_datetime(s).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)


def nql():
    x = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv", usecols=[0, 1, 2, 3, 4])
    x.columns = ["ts", "o", "h", "l", "c"]
    x["ts"] = pd.to_datetime(x.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    x = x.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    x["g"] = False
    return x


def cme1m(sym, inout):
    import glob
    x = pd.read_csv(glob.glob(f"{ST}/amt_data/cme/{sym}/{sym}_1min_*.csv")[0])
    tu = pd.to_datetime(x.datetime)
    x = pd.DataFrame({"ts": et(x.datetime), "o": x.open, "h": x.high, "l": x.low, "c": x.close, "tu": tu})
    x = x.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    g = np.zeros(len(x), bool)
    for r in ROLLS:  # first bar at or after each roll time, if the data starts before it
        if x.tu.iloc[0] < r:
            j = int(np.searchsorted(x.tu.values, r.to_datetime64()))
            if j < len(x):
                g[j] = True
    if inout:  # D1: |O_t - C_t-1| and |O_t+1 - C_t| both > 8 median 1m ranges with opposite signs; mark t and t+1
        o, h, l, c = (x[k].to_numpy(float) for k in "ohlc")
        med = np.median(h - l)
        a = np.full(len(x), np.nan); b = np.full(len(x), np.nan)
        a[1:] = (o[1:] - c[:-1]) / med
        b[:-1] = (o[1:] - c[:-1]) / med
        m = (np.abs(a) > 8) & (np.abs(b) > 8) & (np.sign(a) != np.sign(b))
        m = np.nan_to_num(m).astype(bool)
        g |= m
        g[1:] |= m[:-1]
    x["g"] = g
    return x.drop(columns="tu")


def btc1h():
    x = pd.read_csv(ST + "/classic_tools/btc_1h.csv")
    x = pd.DataFrame({"ts": et(x.datetime), "o": x.open, "h": x.high, "l": x.low, "c": x.close})
    x = x.sort_values("ts").reset_index(drop=True)
    x["g"] = False
    return x


def rs(x, tf):
    if tf == "1m":
        return x
    y = x.set_index("ts").resample({"5m": "5min", "15m": "15min", "1h": "1h"}[tf], label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "g": "max"}).dropna(subset=["o"]).reset_index()
    y["g"] = y.g.astype(bool)
    return y


# ------------------------------------------------------------------ features (A5)
def features(x, tick, futures=True, alt_targets=False):
    ts = x.ts
    o, h, l, c = (x[k].to_numpy(float) for k in "ohlc")
    n = len(c)
    tr = np.empty(n); tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    atr = np.full(n, np.nan); atr[13] = tr[:14].mean()
    for i in range(14, n):
        atr[i] = (atr[i - 1] * 13 + tr[i]) / 14
    p = 3
    ph = np.full(n, np.nan); pl = np.full(n, np.nan)
    hl, ll = h.tolist(), l.tolist()
    for i in range(p, n - p):
        hi = hl[i]
        if hi > max(hl[i - p:i]) and hi >= max(hl[i + 1:i + p + 1]):
            ph[i + p] = hi
        lo = ll[i]
        if lo < min(ll[i - p:i]) and lo <= min(ll[i + 1:i + p + 1]):
            pl[i + p] = lo
    sess = (ts + pd.Timedelta(hours=6 if futures else 0)).dt.normalize()
    iso = sess.dt.isocalendar()
    wk = (iso.year.astype(int) * 100 + iso.week.astype(int)).to_numpy()

    def prev(key):
        df = pd.DataFrame({"k": key, "h": h, "l": l})
        g = df.groupby("k", sort=False).agg(h=("h", "max"), l=("l", "min"))
        return df.k.map(g.h.shift(1)).to_numpy(float), df.k.map(g.l.shift(1)).to_numpy(float)
    pdh, pdl = prev(sess.to_numpy())
    pwh, pwl = prev(wk)
    sl = np.full(n, np.nan); ss = np.full(n, np.nan); up = np.full(n, np.nan); dn = np.full(n, np.nan)
    lows, highs, tH, tL = [], [], [], []
    allH, allL = [], []  # alt reading: every confirmed level, untraded ones kept forever
    cl = c.tolist()
    for t in range(n):
        if pl[t] == pl[t]:
            lows.append(pl[t]); lows = lows[-10:]
            tL.append(pl[t]); tL = tL[-5:]
            allL.append(pl[t])
        if ph[t] == ph[t]:
            highs.append(ph[t]); highs = highs[-10:]
            tH.append(ph[t]); tH = tH[-5:]
            allH.append(ph[t])
        tH = [v for v in tH if not hl[t] > v]
        tL = [v for v in tL if not ll[t] < v]
        if alt_targets:
            allH = [v for v in allH if not hl[t] > v]
            allL = [v for v in allL if not ll[t] < v]
        a = atr[t]
        ct = cl[t]
        if a == a:
            buf = max(2 * tick, 0.10 * a)
            for v in reversed(lows):
                if v < ct:
                    sl[t] = v - buf
                    break
            for v in reversed(highs):
                if v > ct:
                    ss[t] = v + buf
                    break
        cH = allH[-5:] if alt_targets else tH
        cL = allL[-5:] if alt_targets else tL
        u = [v for v in cH + [pdh[t], pwh[t]] if v == v and v > ct]
        d = [v for v in cL + [pdl[t], pwl[t]] if v == v and v < ct]
        up[t] = min(u) if u else np.nan
        dn[t] = max(d) if d else np.nan
    return dict(o=o, h=h, l=l, c=c, atr=atr, sl=sl, ss=ss, up=up, dn=dn, hour=ts.dt.hour.to_numpy())


# ------------------------------------------------------------------ engine (A7)
def engine(F, g, cand_t, dirs, lo, hi, stop_first=False):
    o, h, l, c = F["o"], F["h"], F["l"], F["c"]
    gc = np.r_[0, np.cumsum(g)]
    out = []
    free = lo
    for t in cand_t:
        if t < lo or t >= hi or t < free:
            continue
        d = dirs[t]
        xe = t + H
        if xe >= hi:
            break
        stp = F["sl"][t] if d > 0 else F["ss"][t]
        tg = F["up"][t] if d > 0 else F["dn"][t]
        if stp != stp:
            continue
        if gc[xe + 1] - gc[t + 1] > 0:
            continue
        e = t + 1
        ent = o[e]
        has = tg == tg
        if (d > 0 and (ent <= stp or (has and ent >= tg))) or (d < 0 and (ent >= stp or (has and ent <= tg))):
            continue
        ex = None; xb = xe
        for j in range(e, xe + 1):
            if j > e:
                if (d > 0 and o[j] <= stp) or (d < 0 and o[j] >= stp):
                    ex, xb = o[j], j; break
                if has and ((d > 0 and o[j] >= tg) or (d < 0 and o[j] <= tg)):
                    ex, xb = tg, j; break
            hs = l[j] <= stp if d > 0 else h[j] >= stp
            ht = has and (h[j] >= tg if d > 0 else l[j] <= tg)
            if hs and ht:
                if stop_first:
                    sf = True
                else:
                    bull = c[j] >= o[j]
                    sf = bull if d > 0 else (not bull)
                ex, xb = (stp if sf else tg), j
                break
            if hs:
                ex, xb = stp, j; break
            if ht:
                ex, xb = tg, j; break
        if ex is None:
            ex = c[xe]
        out.append((t, d, ent, ex, stp, tg))
        free = xb
    return np.array(out, float).reshape(-1, 6)


def mbb(x, reps, seed, b=10):
    """own moving-block bootstrap of the mean: uniform block starts in [0, n-b], concatenate, cut to n"""
    x = np.asarray(x, float); n = len(x); b = min(b, n)
    r = np.random.default_rng(seed)
    k = -(-n // b)
    st = r.integers(0, n - b + 1, size=(reps, k))
    idx = (st[:, :, None] + np.arange(b)).reshape(reps, -1)[:, :n]
    return x[idx].mean(1)


def valid_windows(x, n, g):
    gap4 = np.r_[False, np.diff(x.ts.to_numpy()).astype("timedelta64[s]").astype(float) > 4 * 3600]
    bad = np.r_[0, np.cumsum(gap4 | g)]
    t = np.arange(n)
    hi = np.minimum(t + H + 1, n)
    return (t >= 100) & (t + H < n) & (bad[hi] - bad[np.minimum(t + 1, n)] == 0)


def cost(instr, px):
    spec = {"NQ": (1.5, 0.5, 2.88, 5.0, .25), "MNQ": (1.5, 0.5, 0.91, 0.5, .25), "ES": (1.0, 0.5, 2.88, 12.5, .25),
            "MES": (1.0, 0.5, 0.91, 1.25, .25)}
    if instr == "BTC":
        return (0.5 + 2 * 1.0 + 2 * 5.0) * 1e-4 * px
    s, e, f, tv, tk = spec[instr]
    return (s + 2 * e + 2 * f / tv) * tk + 0 * px


def h3a_cell(x, tick, tag, instrs, futures=True):
    F = features(x, tick, futures)
    g = x.g.to_numpy(bool)
    n = len(x)
    atr, c = F["atr"], F["c"]
    elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)
    split = int(0.6 * n)
    dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
    res = {}
    for seg, (lo, hi) in (("IS", (100, split)), ("OOS", (split + H, n))):
        t0 = lo + np.flatnonzero(elig[lo:hi])[0]
        res[seg] = engine(F, g, range(t0, hi, H), dirs, lo, hi)
    Z = np.load(f"{E12}/out/p3/{tag}.npz")
    for seg in ("IS", "OOS"):
        E = Z[f"sp|P0|{seg}|tr"]; T = res[seg]
        same_t = len(T) == len(E) and np.array_equal(T[:, 0], E[:, 0])
        same_x = same_t and np.allclose(T[:, 3], E[:, 3], rtol=0, atol=1e-9) and np.allclose(T[:, 2], E[:, 2], rtol=0, atol=1e-9)
        print(f"  {tag} {seg}: R10c trades {len(T)}, E12 trades {len(E)}, same decision bars {same_t}, same entries/exits {same_x}")
    # m_h from IS windows (fully inside IS)
    ok = valid_windows(x, n, g) & elig
    mx = np.full(n, np.nan); mn = np.full(n, np.nan)
    hh, ll = F["h"], F["l"]
    from numpy.lib.stride_tricks import sliding_window_view as sw
    mx[:n - H] = sw(hh[1:], H).max(1)[:n - H]
    mn[:n - H] = sw(ll[1:], H).min(1)[:n - H]
    isw = ok & (np.arange(n) + H < split)
    up, dn = (mx - c) / atr, (c - mn) / atr
    mall = np.median(np.r_[up[isw], dn[isw]])
    mh = np.full(24, mall)
    for k in range(24):
        s = isw & (F["hour"] == k)
        if s.sum() >= 20:
            mh[k] = np.median(np.r_[up[s], dn[s]])
    print(f"  m_h max |diff| vs E12: {np.max(np.abs(mh - Z['m_h'])):.2e}")
    for instr in instrs:
        out = {}
        for seg in ("IS", "OOS"):
            T = res[seg]
            t = T[:, 0].astype(int); d = T[:, 1]; ent, ex, stp, tg = T[:, 2], T[:, 3], T[:, 4], T[:, 5]
            S = np.abs(c[t] - stp); D = np.abs(tg - c[t]); EM = atr[t] * mh[F["hour"][t]]
            ct = cost(instr, c[t]); ce = cost(instr, ent)
            Rw = np.where(np.isfinite(D), np.minimum(D, EM), EM)
            TQ = (Rw - ct) / (S + ct)
            Se = np.abs(ent - stp)
            Rn = (d * (ex - ent) - ce) / (Se + ce)
            out[seg] = (TQ, Rn, ct / S)
        q1, q2 = np.quantile(out["IS"][0], [1 / 3, 2 / 3])
        TQo, Rno, CRRo = out["OOS"]
        b, tp = TQo < q1, TQo >= q2
        rb = mbb(Rno[b], 5000, 424242); rt = mbb(Rno[tp], 5000, 434343)
        dd = rb - rt
        dnet = Rno[b].mean() - Rno[tp].mean()
        from scipy.stats import spearmanr
        print(f"  {instr}: OOS n {len(Rno)} bot/top {b.sum()}/{tp.sum()} R_net bot {Rno[b].mean():.4f} top {Rno[tp].mean():.4f} "
              f"d_net {dnet:+.4f} [own MBB {np.percentile(dd, 2.5):+.3f}, {np.percentile(dd, 97.5):+.3f}] "
              f"rho(TQ,Rn) {spearmanr(TQo, Rno)[0]:+.3f} rho(-CRR,Rn) {spearmanr(-CRRo, Rno)[0]:+.3f} "
              f"rho(TQ,CRR) {spearmanr(TQo, CRRo)[0]:+.3f}")
    return F, res


def a10(tf):
    x = rs(cme1m("NQ", inout=True), tf)
    F = features(x, 0.25)
    g = x.g.to_numpy(bool)
    n = len(x)
    elig = (np.arange(n) >= 100) & np.isfinite(F["atr"]) & (F["atr"] > 0)
    dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
    t0 = np.flatnonzero(elig)[0]
    T = engine(F, g, range(t0, n, H), dirs, 100, n)
    t = T[:, 0].astype(int); d = T[:, 1]; ent, ex, stp = T[:, 2], T[:, 3], T[:, 4]
    S = np.abs(F["c"][t] - stp); Se = np.abs(ent - stp)
    E = pd.read_csv(f"{E12}/results/h3e_confirmation.csv")
    print(f"  in-out guard bars flagged: {int(g.sum())} (incl. roll guard)")
    for instr in ("NQ", "MNQ"):
        c_ = cost(instr, ent)
        crr = c_ / S
        Rn = (d * (ex - ent) - c_) / (Se + c_)
        ok, mg, po = crr < 0.05, (crr >= 0.05) & (crr < 0.10), crr >= 0.10
        e = E[(E.series == "NQ") & (E.tf == tf) & (E.instr == instr)].iloc[0]
        line = (f"  A10 {instr} {tf}: trades {len(T)} (E12 {e.n_trades}); OK/MARG/POOR {ok.sum()}/{mg.sum()}/{po.sum()} "
                f"(E12 {e.n_ok}/{e.n_marg}/{e.n_poor}); R_net OK {Rn[ok].mean():.4f} (E12 {e.Rn_ok:.4f}) POOR {Rn[po].mean():.4f} "
                f"(E12 {e.Rn_poor:.4f})")
        if ok.sum() >= 30 and po.sum() >= 30:
            dd = mbb(Rn[po], 5000, 99) - mbb(Rn[ok], 5000, 98)
            line += (f"; d POOR-OK {Rn[po].mean() - Rn[ok].mean():+.4f} [own MBB {np.percentile(dd, 2.5):+.3f}, "
                     f"{np.percentile(dd, 97.5):+.3f}] (E12 {e.d_poor_ok:+.4f} [{e.d_lo:+.3f}, {e.d_hi:+.3f}])")
        else:
            line += "; not evaluable (<30 in a band)"
        print(line)


def cmr():
    """Part 1 (A4) CMR_MFE at H = 12, BASE, for three headline cells, own code."""
    from numpy.lib.stride_tricks import sliding_window_view as sw
    P = pd.read_csv(f"{E12}/results/p1_cmr.csv")
    for name, x, instr, tick, unit in (("NQ 1m NQL", nql(), "NQ", 0.25, "tick"), ("ES 1m C1M", cme1m("ES", False), "ES", .25, "tick"),
                                       ("BTC 1h", btc1h(), "BTC", None, "bp")):
        o, h, l, c = (x[k].to_numpy(float) for k in "ohlc")
        n = len(c)
        mx = np.full(n, np.nan); mn = np.full(n, np.nan)
        mx[:n - H] = sw(h[1:], H).max(1)[:n - H]
        mn[:n - H] = sw(l[1:], H).min(1)[:n - H]
        ok = valid_windows(x, n, x.g.to_numpy(bool))
        if unit == "bp":
            mfe = np.r_[(mx - c)[ok] / c[ok], (c - mn)[ok] / c[ok]] * 1e4
            cst = 12.5
        else:
            mfe = np.r_[(mx - c)[ok], (c - mn)[ok]] / tick
            cst = cost(instr, 1.0) / tick
        e = P[(P.instr == instr) & (P.tf == ("1h" if instr == "BTC" else "1m")) & (P.H == 12) & (P.scen == "BASE") &
              (P.src == ("BTC1H" if instr == "BTC" else ("NQL" if instr == "NQ" else "C1M")))].iloc[0]
        print(f"  {name}: windows {ok.sum()} (E12 {e.n}); median MFE_dir {np.median(mfe):.3f} (E12 {e.mfe_med:.3f}); "
              f"cost {cst:.3f}; CMR_MFE {cst / np.median(mfe):.4f} (E12 {e.cmr_mfe:.4f})")


if __name__ == "__main__":
    cell = sys.argv[1]
    if cell == "BTC_1h":
        h3a_cell(btc1h(), 0.01, "BTC_1h_BTC1H", ["BTC"], futures=False)
    elif cell == "ES_15m":
        h3a_cell(rs(cme1m("ES", False), "15m"), 0.25, "ES_15m_C1M", ["ES", "MES"])
    elif cell == "NQ_1m":
        h3a_cell(nql(), 0.25, "NQ_1m_NQL", ["NQ", "MNQ"])
    elif cell.startswith("A10_NQ_"):
        a10(cell.split("_")[-1])
    elif cell == "CMR":
        cmr()
    elif cell == "ALT_TARGETS":  # how often the other reading of "5 most recent untraded swing highs" changes the target
        for nm, x, tick in (("NQ 5m NQL", rs(nql(), "5m"), .25), ("BTC 1h", btc1h(), 0.01)):
            Fa = features(x, tick, nm != "BTC 1h")
            Fb = features(x, tick, nm != "BTC 1h", alt_targets=True)
            for k in ("up", "dn"):
                a, b = Fa[k], Fb[k]
                both = np.isfinite(a) | np.isfinite(b)
                diff = both & ~((a == b) | (np.isnan(a) & np.isnan(b)))
                print(f"  {nm} {k}: target differs on {diff.sum()} of {both.sum()} bars ({diff.mean() * 100 / max(both.mean(), 1e-9):.2f}%)")
