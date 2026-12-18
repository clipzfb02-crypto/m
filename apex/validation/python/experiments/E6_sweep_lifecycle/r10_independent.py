# R10 red-team (E6): a from-scratch re-implementation of the E6 pipeline core on one dataset x TF.
# It does NOT import e6lib / build / analyze. Own CSV loaders (UTC -> ET, NQL bar-end -1 min), own ATR, own pivots,
# own HTF / session / prior-day levels, own sequential lifecycle with the 0.10-ATR merge, own event features, own
# classification (N, p, K, M as calibrated by the pipeline) and own race (fresh opposite-level search, AS-OF prices).
# It then compares, event by event, with the pipeline's obj_<SYM>_<TF>.pkl / E_<TF>.pkl.
# Usage: python r10_independent.py SYM TF        -> out/r10/indep_<SYM>_<TF>.txt
import glob, os, pickle, sys
import numpy as np, pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
ST = SP + "/brief/study/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE + "/out/r10/"
os.makedirs(OUT, exist_ok=True)
TIER = {0: 0.25, 1: 0.45, 2: 0.65, 3: 0.55, 4: 0.60, 5: 0.60, 6: 0.80, 7: 0.92}


def load(sym, tf):
    if sym == "BTC":
        d = pd.read_csv(ST + "classic_tools/btc_1h.csv")
        tu = pd.to_datetime(d["datetime"])
        d["tu"] = tu
        d["t"] = tu.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    elif tf == "1h" and sym != "NQL":
        d = pd.read_csv(glob.glob(ST + f"amt_data/cme/{sym}/{sym}_1h_*.csv")[0])
        d["t"] = pd.to_datetime(d["datetime"]).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    else:
        if sym == "NQL":
            d = pd.read_csv(SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv")
            d["t"] = pd.to_datetime(d["timestamp ET"], format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
        else:
            base = ST + ("smt_data/cme/" if sym in ("6E", "6B") else "amt_data/cme/")
            d = pd.read_csv(glob.glob(base + f"{sym}/{sym}_1min_*.csv")[0])
            d["t"] = pd.to_datetime(d["datetime"]).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
        d = d.sort_values("t").drop_duplicates("t")
        rule = {"1h": "60min", "15m": "15min", "5m": "5min"}[tf]
        d = (d.set_index("t")[["open", "high", "low", "close"]]
             .resample(rule, label="left", closed="left")
             .agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().reset_index())
    # R10 (2026-12-03): order / de-duplicate BTC on UTC; its naive-ET fall-back hour is duplicated (see e6lib._finish)
    key = "tu" if sym == "BTC" else "t"
    d = d.sort_values(key, kind="stable").drop_duplicates(key).reset_index(drop=True)
    gap_h = 3.0 if sym == "BTC" else 80.0
    d["seg"] = (d[key].diff().dt.total_seconds().fillna(0) > gap_h * 3600).cumsum()
    if sym == "BTC":
        base = d["tu"]
    else:
        base = d.t + pd.Timedelta(hours=6)          # Globex day starts 18:00 ET
    d["dkey"] = base.dt.floor("D")
    d["wkey"] = d["dkey"] - pd.to_timedelta(d["dkey"].dt.weekday, unit="D")
    d["h4key"] = base.dt.floor("4h")
    # Wilder ATR14
    pc = d.close.shift(1).fillna(d.close.iloc[0])
    tr = np.maximum(d.high - d.low, np.maximum((d.high - pc).abs(), (d.low - pc).abs())).values
    atr = np.full(len(d), np.nan)
    atr[13] = tr[:14].mean()
    for i in range(14, len(d)):
        atr[i] = atr[i - 1] + (tr[i] - atr[i - 1]) / 14.0
    d["atr"] = atr
    return d


def is_pivot_high(h, i, L, R):
    return all(h[i] > h[i - k] for k in range(1, L + 1)) and all(h[i] >= h[i + k] for k in range(1, R + 1))


def is_pivot_low(l, i, L, R):
    return all(l[i] < l[i - k] for k in range(1, L + 1)) and all(l[i] <= l[i + k] for k in range(1, R + 1))


def candidates(d):
    h, l, seg = d.high.values, d.low.values, d.seg.values
    n = len(d)
    rows = []
    for i in range(5, n - 5):
        if seg[i - 5] != seg[i + 5]:
            continue
        if is_pivot_high(h, i, 5, 5):
            rows.append((i + 5, 1, h[i], 0))
        if is_pivot_low(l, i, 5, 5):
            rows.append((i + 5, -1, l[i], 0))
    # HTF bars (4H, D): list of (first, last) chart bars
    for src, key in ((1, d.h4key.values), (2, d.dkey.values)):
        starts = [0] + [i for i in range(1, n) if key[i] != key[i - 1]]
        ends = starts[1:]
        bars = [(a, b - 1) for a, b in zip(starts, ends + [n])]
        HH = [h[a:b + 1].max() for a, b in bars]
        LL = [l[a:b + 1].min() for a, b in bars]
        for j in range(3, len(bars) - 3):
            a0, b0 = bars[j - 3][0], bars[j + 3][1]
            if seg[a0] != seg[b0] or b0 >= n - 1:
                continue
            if is_pivot_high(HH, j, 3, 3):
                rows.append((bars[j + 3][1], 1, HH[j], src))
            if is_pivot_low(LL, j, 3, 3):
                rows.append((bars[j + 3][1], -1, LL[j], src))
    # prior day / prior week (available at the last bar of the period), sessions
    for src, key in ((6, d.dkey.values), (7, d.wkey.values)):
        starts = [0] + [i for i in range(1, n) if key[i] != key[i - 1]]
        for gi, a in enumerate(starts):
            b = (starts[gi + 1] - 1) if gi + 1 < len(starts) else n - 1
            if gi == 0 or b >= n - 1 or seg[a] != seg[b] or seg[b + 1] != seg[b]:
                continue
            rows.append((b, 1, h[a:b + 1].max(), src))
            rows.append((b, -1, l[a:b + 1].min(), src))
    hr = (d.t.dt.hour + d.t.dt.minute / 60.0).values
    win = np.full(n, -1)
    win[(hr >= 20) & (hr < 24)] = 3
    win[(hr >= 2) & (hr < 5)] = 4
    win[(hr >= 9.5) & (hr < 12)] = 5
    dk = d.dkey.values
    i = 0
    while i < n:
        if win[i] < 0:
            i += 1; continue
        a = i
        while i + 1 < n and win[i + 1] == win[a] and dk[i + 1] == dk[a]:
            i += 1
        b = i
        i += 1
        if a == 0 or b >= n - 1 or seg[a - 1] != seg[a] or seg[b + 1] != seg[b] or seg[a] != seg[b]:
            continue
        rows.append((b, 1, h[a:b + 1].max(), int(win[a])))
        rows.append((b, -1, l[a:b + 1].min(), int(win[a])))
    c = pd.DataFrame(rows, columns=["avail", "side", "price", "src"])
    c["tier"] = c.src.map(TIER)
    return c.sort_values(["avail", "tier"], ascending=[True, False], kind="stable").reset_index(drop=True)


def lifecycle(d, c):
    """Sequential life: live from avail+1; first strict trade-through ends it; merge at creation (<= 0.10 ATR,
    outer price, max tier); chart swings ejected beyond 15 ATR at a close; 2000-bar cap; segment break.
    Records the price history of every level (for as-of lookups)."""
    h, l, cl, atr, seg = d.high.values, d.low.values, d.close.values, d.atr.values, d.seg.values
    n = len(d)
    price = c.price.values.astype(float).copy(); tier = c.tier.values.copy(); src = c.src.values.copy()
    side = c.side.values; av = c.avail.values
    end = np.full(len(c), -1); reason = np.zeros(len(c), int)
    hist = {}                      # level -> list of (t_from, price)
    live = []
    ci = 0
    for t in range(n):
        keep = []
        for j in live:
            if seg[t] != seg[av[j]]:
                end[j] = t; reason[j] = 4; continue
            if t - av[j] > 2000:
                end[j] = t; reason[j] = 3; continue
            if (side[j] == 1 and h[t] > price[j]) or (side[j] == -1 and l[t] < price[j]):
                end[j] = t; reason[j] = 1; continue
            if src[j] == 0 and atr[t] > 0 and side[j] * (price[j] - cl[t]) / atr[t] > 15.0:
                end[j] = t; reason[j] = 2; continue
            keep.append(j)
        live = keep
        while ci < len(c) and av[ci] <= t:
            if av[ci] == t and atr[t] > 0:
                best, bd = -1, 1e300
                for j in live:
                    if side[j] == side[ci]:
                        dd = abs(price[j] - c.price.values[ci])
                        if dd <= 0.10 * atr[t] and dd < bd:
                            best, bd = j, dd
                if best >= 0:
                    reason[ci] = 5; end[ci] = t
                    if side[ci] * (c.price.values[ci] - price[best]) > 0:
                        price[best] = c.price.values[ci]
                        hist.setdefault(best, []).append((t, price[best]))
                    if c.tier.values[ci] > tier[best]:
                        tier[best] = c.tier.values[ci]; src[best] = c.src.values[ci]
                else:
                    live.append(ci)
                    hist.setdefault(ci, []).insert(0, (t, price[ci]))
            else:
                reason[ci] = 7; end[ci] = av[ci]
            ci += 1
    lv = c.copy()
    lv["price"] = price; lv["tier"] = tier; lv["src"] = src; lv["end"] = end; lv["reason"] = reason
    return lv, hist


def price_asof(hist, j, t, final):
    p = final
    hh = hist.get(j)
    if not hh:
        return final
    p = hh[0][1]
    for tt, pp in hh:
        if tt <= t:
            p = pp
    return p


def split(d):
    day = pd.factorize(d.dkey)[0]
    nd = day.max() + 1
    d0 = int(np.floor(0.6 * nd))
    lab = np.where(day < d0, 0, 1)
    lab[(day >= d0) & (day < d0 + 2)] = -1
    oos_first = int(np.flatnonzero(day >= d0)[0])
    return lab, oos_first, day


def events(d, lv):
    o, h, l, cl, atr, seg = d.open.values, d.high.values, d.low.values, d.close.values, d.atr.values, d.seg.values
    n = len(d)
    ev = lv[lv.reason == 1].copy()
    ev["ts"] = ev.end
    ev = ev[ev.ts >= 1]
    ev["A"] = atr[ev.ts.values - 1]
    ev = ev[np.isfinite(ev.A) & (ev.A > 0)].copy()
    rows = []
    for r in ev.itertuples():
        ts, P, s, A = r.ts, r.price, r.side, r.A
        gap = s * (o[ts] - P) > 0
        na = 0
        while na < 80 and ts + na < n and seg[ts + na] == seg[ts]:
            na += 1
        c0 = 0
        while c0 < na and s * (cl[ts + c0] - P) > 0:
            c0 += 1
        fi = c0 if c0 < na else -1
        pens = [s * ((h[ts + k] if s == 1 else l[ts + k]) - P) / A for k in range(na)]
        mp = max(pens[:fi + 1]) if fi >= 0 else np.nan
        z20 = float(s * (cl[ts + 20] - P) > 0) if na > 20 else np.nan
        rows.append((gap, pens[0], c0, c0 == na, fi, mp, z20, na))
    f = pd.DataFrame(rows, columns=["gap", "pen0", "c0", "cens", "first_in", "mp_rec", "z20", "navail"], index=ev.index)
    return pd.concat([ev, f], axis=1)


def classify_race(d, lv, hist, ev, N, p, K, M, asof=True):
    """K > N branch as in the report (UR -> LR / BA -> FB / AH), race from the first classification bar (C1)."""
    h, l, cl, seg = d.high.values, d.low.values, d.close.values, d.seg.values
    n = len(d)
    keep = lv[~lv.reason.isin([5, 7])]
    kav, ken, ksd, kpx, kid = keep.avail.values, keep.end.values, keep.side.values, keep.price.values, keep.index.values
    sub, td1, code, g = [], [], [], []
    for r in ev.itertuples():
        ts, P, s, A = r.ts, r.price, r.side, r.A
        if r.gap:
            sub.append("GAP"); td1.append(-1); code.append(-9); g.append(np.nan); continue
        if r.first_in >= 0 and r.first_in < N:
            sub.append("WP" if r.mp_rec < p else "SR"); td = ts + r.first_in
        elif r.c0 >= N and r.navail >= N:
            sub.append("UR"); td = ts + N - 1
        else:
            sub.append("CENS"); td1.append(-1); code.append(-9); g.append(np.nan); continue
        td1.append(td)
        c = cl[td]
        m = (ksd == -s) & (kav <= td) & ((ken < 0) | (ken > td))
        best, bd = np.nan, 1e300
        for j in np.flatnonzero(m):
            px = price_asof(hist, kid[j], td, kpx[j]) if asof else kpx[j]
            dd = s * (c - px)
            if dd >= 0.25 * A and dd < bd:
                bd, best = dd, px
        O = best if bd <= 6 * A else P - s * 3 * A
        U = P + s * A
        if s * (c - U) >= 0:
            code.append(1); g.append(1.0); continue
        if s * (c - O) <= 0:
            code.append(-1); g.append(0.0); continue
        g.append(s * (c - O) / (s * (U - O)))
        cd = 2
        for k in range(1, 61):
            j = td + k
            if j >= n or seg[j] != seg[td]:
                cd = 3; break
            up = (h[j] >= U) if s == 1 else (l[j] <= U)
            dn = (l[j] <= O) if s == 1 else (h[j] >= O)
            if up and dn:
                cd = 0; break
            if up:
                cd = 1; break
            if dn:
                cd = -1; break
        code.append(cd)
    ev = ev.copy()
    ev["sub"] = sub; ev["td1"] = td1; ev["code"] = code; ev["g"] = g
    return ev


def main(sym, tf):
    lines = []
    P_ = lambda *a: lines.append(" ".join(str(x) for x in a))
    d = load(sym, tf)
    c = candidates(d)
    lv, hist = lifecycle(d, c)
    ev = events(d, lv)
    lab, oos_first, day = split(d)
    ev["split"] = lab[ev.ts.values]
    ev.loc[(ev.split == 0) & (ev.ts + 140 >= oos_first), "split"] = -2
    o = pickle.load(open(HERE + f"/out/obj_{sym}_{tf}.pkl", "rb"))
    b = o["bars"]
    P_(f"== {sym} {tf}: bars mine {len(d)} pipeline {o['n']}; max|close diff| "
       f"{np.nanmax(np.abs(d.close.values - b['close'])) if len(d) == o['n'] else 'n/a'}; "
       f"max|ATR diff| {np.nanmax(np.abs(d.atr.values - b['atr'])) if len(d) == o['n'] else 'n/a'}; "
       f"segments {d.seg.nunique()} vs {len(np.unique(b['seg']))}; oos_first {oos_first} vs {o['oos_first']}")
    P_(f"candidates mine {len(c)} pipeline {len(o['lv'])}; by src mine {c.src.value_counts().sort_index().to_dict()} "
       f"pipeline {o['lv'].src0.value_counts().sort_index().to_dict()}")
    P_(f"reasons mine {lv.reason.value_counts().sort_index().to_dict()} pipeline {o['lv'].reason.value_counts().sort_index().to_dict()}")
    pe = o["ev"]
    km = set(zip(ev.ts, ev.side, np.round(ev.price, 6)))
    kp = set(zip(pe.ts, pe.side, np.round(pe.price, 6)))
    P_(f"events mine {len(ev)} pipeline {len(pe)}; identical (ts, side, price) {len(km & kp)}; only mine {len(km - kp)}; only pipeline {len(kp - km)}")
    # calibration on IS with my own code
    R = json.load(open(HERE + f"/out/res_{tf}.json"))
    N, p, K, M = (R["params"][k] for k in ("N", "p", "K", "M"))
    ei = ev[(ev.split == 0) & (~ev.gap)]
    q = ei[(ei.navail >= 20) & (ei.first_in >= 0) & (ei.first_in <= 19)].first_in
    P_(f"IS (this dataset): N = q80(first_in)+1 = {int(np.quantile(q, 0.8, method='inverted_cdf')) + 1}; "
       f"pipeline per-ds {R['cal_ds'].get(sym, {}).get('N')}")
    rec = ei[(ei.navail >= N) & (ei.first_in >= 0) & (ei.first_in < N)]
    P_(f"IS p = median max-pen of reclaims within N = {rec.mp_rec.median():.4f}; pipeline per-ds {R['cal_ds'].get(sym, {}).get('p')}")
    z = ei[np.isfinite(ei.z20)]
    J = []
    for k in range(1, 7):
        r = z.c0 >= k
        J.append(r[z.z20 == 1].mean() - r[z.z20 == 0].mean())
    P_(f"IS Youden J c0>=1..6: {[round(x, 3) for x in J]} -> K = {int(np.argmax(J)) + 1}; pipeline per-ds K {R['cal_ds'].get(sym, {}).get('K')}")
    acc = ei[(ei.c0 >= K) & (ei.navail >= K + 20)]
    ttf = acc.c0 - K + 1
    fl = (~acc.cens) & (ttf <= 20)
    qm = int(np.quantile(ttf[fl], 0.8, method="inverted_cdf"))
    P_(f"IS failure after acceptance (K={K}): q80 ttf {qm} -> M = q80+1 = {qm + 1}; pipeline per-ds M {R['cal_ds'].get(sym, {}).get('M')}")
    # classification and race, own code, with as-of and final prices for the opposite level
    for asof in (True, False):
        ec = classify_race(d, lv, hist, ev, N, p, K, M, asof=asof)
        ec.to_pickle(OUT + f"indep_ev_{sym}_{tf}_{'asof' if asof else 'final'}.pkl")
        fr = ec["sub"].value_counts(normalize=True).round(4).to_dict()
        P_(f"[{'as-of' if asof else 'final'} O] subtype shares (all splits) {fr}")
        for spl in (0, 1):
            for s_ in ("WP", "SR", "UR"):
                x = ec[(ec.split == spl) & (ec["sub"] == s_) & ec.code.isin([1, -1])]
                if len(x):
                    P_(f"   split {spl} {s_}: n_dec {len(x)} P(CONT) {100 * (x.code == 1).mean():.2f} g {100 * x.g.mean():.2f} "
                       f"excess {100 * ((x.code == 1).mean() - x.g.mean()):+.2f}")
    a = pd.read_pickle(OUT + f"indep_ev_{sym}_{tf}_asof.pkl"); f_ = pd.read_pickle(OUT + f"indep_ev_{sym}_{tf}_final.pkl")
    P_(f"race code differs as-of vs final O: {int((a.code != f_.code).sum())} of {int((a.code != -9).sum())}; "
       f"g differs: {int((np.abs(a.g - f_.g) > 1e-12).sum())}")
    # pipeline comparison of subtype and race code (pipeline uses final prices)
    E = pd.read_pickle(HERE + f"/out/E_{tf}.pkl")
    E = E[E.ds == sym]
    asof_pipe = "lv_shift" in o      # pipeline built after the R10 fix prices O as of the decision bar
    mine = a if asof_pipe else f_
    mk = pd.merge(mine[["ts", "side", "price", "sub", "code", "g"]].assign(price=lambda x: x.price.round(6)),
                  E[["ts", "side", "price", "sub", "code_C1_1.0", "g_C1_1.0"]].assign(price=lambda x: x.price.round(6)),
                  on=["ts", "side", "price"], suffixes=("_mine", "_pipe"))
    gd = np.abs(mk.g - mk["g_C1_1.0"]); gd = gd[np.isfinite(gd)]
    P_(f"matched events {len(mk)}: subtype mismatches {int((mk.sub_mine != mk.sub_pipe).sum())}; "
       f"race code mismatches ({'as-of' if asof_pipe else 'final'} O both) {int((mk.code != mk['code_C1_1.0']).sum())}; "
       f"max |g diff| {gd.max() if len(gd) else float('nan'):.2e}")
    txt = "\n".join(lines)
    open(OUT + f"indep_{sym}_{tf}.txt", "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    import json
    main(sys.argv[1], sys.argv[2])
