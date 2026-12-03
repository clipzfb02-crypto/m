# E6_sweep_lifecycle shared library (R2 liquidity engineer).
# Pre-registration: apex/research/experiments/E6_sweep_lifecycle.md, Part A (hash in out/prereg.sha256).
#
# No lookahead:
# - every level has `avail` = the bar at whose CLOSE it is first known (pivot confirmation bar, last bar of the
#   completed HTF bar / day / week / session window); it is live from avail+1;
# - event features at the first trade-through bar ts normalise by A = ATR[ts-1];
# - sampled-level features at bar t use bars <= t and ATR[t] (decision at the close of t);
# - outcomes use bars strictly after the decision bar.
# Loaders follow E3 (apex/validation/python/experiments/E3_dol_hypotheses/e3lib.py): UTC -> ET for the CME clone,
# NQL 1-minute stamps are ET bar-END times (shifted -1 min), BTC is UTC. Verified again in qc.py.
import glob, math, os, sys
import numpy as np, pandas as pd
from numba import njit

sys.path.insert(0, "/home/user/m/apex/validation/python")
import apexstats as AS  # noqa: E402

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
ST = SP + "/brief/study/"
CME = ST + "amt_data/cme/"
SMT = ST + "smt_data/cme/"
NQL_FILE = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
BTC_FILE = ST + "classic_tools/btc_1h.csv"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE + "/out/"
os.makedirs(OUT, exist_ok=True)

DATASETS = {"1h": ["ES", "NQ", "YM", "RTY", "CL", "NQL", "BTC"],
            "15m": ["NQL", "ES", "NQ", "YM", "RTY", "CL"],
            "5m": ["NQL", "ES", "NQ", "YM", "RTY", "CL", "6E", "6B"]}
TFS = ["1h", "15m", "5m"]

# engine constants (DOL v2 / overhauled core: f_tierW, eqTol, zoneATR, ejectD, liqHL, D weights)
TIER = {0: 0.25, 1: 0.45, 2: 0.65, 3: 0.55, 4: 0.60, 5: 0.60, 6: 0.80, 7: 0.92}
SRCNAME = {0: "chart", 1: "STF4H", 2: "HTF_D", 3: "Asia", 4: "London", 5: "NYAM", 6: "PD", 7: "PW"}
MERGE_TOL = 0.10
ZONE_ATR = 0.20
EJECT_ATR = 15.0
MAX_AGE = 2000
LIQ_HL = 24
W_S, W_M, W_L = 0.50, 0.20, 0.30
KMAX = 80          # path bars stored after ts (k = 0..KMAX-1)
HR = 60            # race horizon
PURGE = 140        # IS events with ts + PURGE >= first OOS bar are purged (path 80 + race 60)
EMBARGO_DAYS = 2


# ============================================================================ loading
def _finish(df, btc=False, gap_hours=80.0):
    """df: t (naive ET bar-open), open, high, low, close[, volume][, tu]. Adds seg, day/week keys, session buckets."""
    # R10 fix (2026-12-03): BTC trades 24/7, so the US fall-back hour (01:00 ET) occurs twice and is duplicated in
    # naive ET. Sorting / de-duplicating on naive ET dropped one of the two real hourly bars on each fall-back day
    # (9 bars, 2016-2024; the unstable sort kept an arbitrary copy). BTC is now ordered and de-duplicated on its UTC
    # stamp `tu`. CME / NQL have no duplicate naive-ET stamps (DST switches while the exchange is closed).
    key = "tu" if btc else "t"
    df = df.sort_values(key, kind="stable").drop_duplicates(key).reset_index(drop=True)
    step = df[key].diff().dt.total_seconds().fillna(0) / 3600.0
    df["seg"] = (step > gap_hours).cumsum().astype(np.int64)
    if btc:
        tu = df["tu"]
        df["dayk"] = tu.dt.floor("D")
        df["weekk"] = tu.dt.floor("D") - pd.to_timedelta(tu.dt.weekday, unit="D")
        df["h4k"] = ((tu - pd.Timestamp("1970-01-01")) // pd.Timedelta(hours=4)).astype(np.int64)
    else:
        g = df.t + pd.Timedelta(hours=6)  # Globex trading day starts 18:00 ET
        df["dayk"] = g.dt.floor("D")
        df["weekk"] = g.dt.floor("D") - pd.to_timedelta(g.dt.weekday, unit="D")
        df["h4k"] = ((g - pd.Timestamp("1970-01-01")) // pd.Timedelta(hours=4)).astype(np.int64)  # 4H bars anchored 18:00 ET
    df["day"] = pd.factorize(df["dayk"])[0].astype(np.int64)
    df["week"] = pd.factorize(df["weekk"])[0].astype(np.int64)
    hr = (df.t.dt.hour + df.t.dt.minute / 60.0).values
    # engine session windows (ET, bar-open time): Asia [20,24), London [02,05), NY AM [09:30,12:00)
    win = np.full(len(df), -1, np.int64)
    win[(hr >= 20) & (hr < 24)] = 3
    win[(hr >= 2) & (hr < 5)] = 4
    win[(hr >= 9.5) & (hr < 12)] = 5
    df["win"] = win
    # placebo session bucket: 0 Asia, 1 London, 2 NY AM, 3 other; BTC: 8-hour UTC buckets
    if btc:
        df["sbk"] = (df["tu"].dt.hour // 8).astype(np.int64)
    else:
        sb = np.full(len(df), 3, np.int64)
        sb[win == 3] = 0; sb[win == 4] = 1; sb[win == 5] = 2
        df["sbk"] = sb
    return df


def _resample(d, rule):
    d = d.set_index("t")
    r = d.resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    return r.reset_index()


def load_1min(name):
    fn = OUT + f"raw1m_{name}.pkl"
    if os.path.exists(fn):
        return pd.read_pickle(fn)
    if name == "NQL":
        d = pd.read_csv(NQL_FILE)
        d["t"] = pd.to_datetime(d["timestamp ET"], format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    else:
        base = SMT if name in ("6E", "6B") else CME
        f = glob.glob(base + f"{name}/{name}_1min_*.csv")[0]
        d = pd.read_csv(f)
        d["t"] = pd.to_datetime(d.datetime).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d[["t", "open", "high", "low", "close", "volume"]].sort_values("t").drop_duplicates("t").reset_index(drop=True)
    d.to_pickle(fn)
    return d


def load(name, tf):
    if tf == "1h" and name == "BTC":
        d = pd.read_csv(BTC_FILE)
        tu = pd.to_datetime(d.datetime)
        d["tu"] = tu
        d["t"] = tu.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
        df = _finish(d[["t", "tu", "open", "high", "low", "close", "volume"]], btc=True, gap_hours=3.0)
    elif tf == "1h" and name != "NQL":
        f = glob.glob(CME + f"{name}/{name}_1h_*.csv")[0]
        d = pd.read_csv(f)
        d["t"] = pd.to_datetime(d.datetime).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
        df = _finish(d[["t", "open", "high", "low", "close", "volume"]])
    else:
        rule = {"1h": "1h", "15m": "15min", "5m": "5min"}[tf]
        df = _finish(_resample(load_1min(name), rule))
    tr = true_range(df.high.values, df.low.values, df.close.values)
    df["atr"] = rma(tr, 14)
    return df


# ============================================================================ indicators
def rma(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def true_range(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    return np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))


def fwd_ext(h, l, seg, H):
    """max(high[t+1..t+H]), min(low[t+1..t+H]); NaN when the window leaves the segment or the data."""
    n = len(h)
    mx = pd.Series(h[::-1]).rolling(H, min_periods=H).max().values[::-1]
    mn = pd.Series(l[::-1]).rolling(H, min_periods=H).min().values[::-1]
    fmx = np.full(n, np.nan); fmn = np.full(n, np.nan)
    fmx[:-1] = mx[1:]; fmn[:-1] = mn[1:]
    idx = np.arange(n); j = idx + H
    ok = np.zeros(n, bool); v = j < n
    ok[v] = seg[j[v]] == seg[idx[v]]
    fmx[~ok] = np.nan; fmn[~ok] = np.nan
    return fmx, fmn


# ============================================================================ splits
def split_labels(df):
    """Chronological 60/40 on trading days. Returns (lab, oos_first_bar): lab 0 IS, 1 OOS, -1 embargo."""
    day = df.day.values
    nd = day.max() + 1
    d0 = int(math.floor(0.6 * nd))
    lab = np.where(day < d0, 0, 1).astype(np.int64)
    lab[(day >= d0) & (day < d0 + EMBARGO_DAYS)] = -1
    oos_first = int(np.flatnonzero(day >= d0)[0])
    return lab, oos_first


# ============================================================================ levels
def _pivots(hi, lo, L, R):
    """Left strict, right >= (engine ta.pivothigh semantics as used by DOL v2). Returns idx arrays."""
    n = len(hi)
    hs, ls = pd.Series(hi), pd.Series(lo)
    w = L + R + 1
    cmx = hs.rolling(w).max().shift(-R).values
    cmn = ls.rolling(w).min().shift(-R).values
    lmx = hs.shift(1).rolling(L).max().values
    lmn = ls.shift(1).rolling(L).min().values
    i = np.arange(n)
    okr = (i >= L) & (i < n - R)
    ph = okr & (hi == cmx) & (hi > lmx)
    pl = okr & (lo == cmn) & (lo < lmn)
    return np.flatnonzero(ph), np.flatnonzero(pl)


def _groups(key):
    """Contiguous runs of equal key: (first, last) index arrays."""
    k = np.asarray(key)
    br = np.flatnonzero(k[1:] != k[:-1]) + 1
    first = np.r_[0, br]
    last = np.r_[br - 1, len(k) - 1]
    return first, last


def build_candidates(df):
    """Engine-faithful (Day-Trading mode) liquidity candidates. Columns: avail, side, price, src, tier, origin."""
    h, l = df.high.values, df.low.values
    seg = df.seg.values
    n = len(df)
    rows = []
    # chart swings: pivot 5/5, available at the confirmation bar
    ph, pl = _pivots(h, l, 5, 5)
    for idx, side, arr in ((ph, 1, h), (pl, -1, l)):
        for i in idx:
            if seg[i - 5] == seg[i + 5]:
                rows.append((i + 5, side, arr[i], 0, i))
    # HTF swings from completed HTF bars: STF = 4H (3/3), HTF = D (3/3)
    for src, key in ((1, df.h4k.values), (2, df.day.values)):
        fi, la = _groups(key)
        gh = np.array([h[a:b + 1].max() for a, b in zip(fi, la)])
        gl = np.array([l[a:b + 1].min() for a, b in zip(fi, la)])
        ah = np.array([a + int(np.argmax(h[a:b + 1])) for a, b in zip(fi, la)])
        al = np.array([a + int(np.argmin(l[a:b + 1])) for a, b in zip(fi, la)])
        gseg = seg[fi]
        gok = seg[fi] == seg[la]
        php, plp = _pivots(gh, gl, 3, 3)
        for idx, side, px, org in ((php, 1, gh, ah), (plp, -1, gl, al)):
            for j in idx:
                if not (gok[j - 3:j + 4].all() and (gseg[j - 3:j + 4] == gseg[j]).all()):
                    continue
                if la[j + 3] >= n - 1:
                    continue  # confirming HTF bar not known complete
                rows.append((la[j + 3], side, px[j], src, org[j]))
    # prior day / prior week extremes (src 6 / 7), session windows (src 3 Asia, 4 London, 5 NY AM)
    for src, key in ((6, df.day.values), (7, df.week.values)):
        fi, la = _groups(key)
        for gi, (a, b) in enumerate(zip(fi, la)):
            if gi == 0 or b >= n - 1:
                continue
            if seg[a] != seg[b] or seg[b + 1] != seg[b]:
                continue
            rows.append((b, 1, h[a:b + 1].max(), src, a + int(np.argmax(h[a:b + 1]))))
            rows.append((b, -1, l[a:b + 1].min(), src, a + int(np.argmin(l[a:b + 1]))))
    win = df.win.values
    wk = np.where(win >= 0, win * 10**7 + df.day.values, -1)
    fi, la = _groups(wk)
    for a, b in zip(fi, la):
        if wk[a] < 0 or a == 0 or b >= n - 1:
            continue
        if seg[a - 1] != seg[a] or seg[b + 1] != seg[b] or seg[a] != seg[b]:
            continue
        src = int(win[a])
        rows.append((b, 1, h[a:b + 1].max(), src, a + int(np.argmax(h[a:b + 1]))))
        rows.append((b, -1, l[a:b + 1].min(), src, a + int(np.argmin(l[a:b + 1]))))
    c = pd.DataFrame(rows, columns=["avail", "side", "price", "src", "origin"])
    c["tier"] = c.src.map(TIER).astype(float)
    # order: by avail; within a bar, higher tier first (so a weaker same-bar duplicate merges into the stronger)
    c = c.sort_values(["avail", "tier"], ascending=[True, False]).reset_index(drop=True)
    return c


@njit(cache=True)
def simulate(high, low, close, atr, seg, c_avail, c_side, c_price, c_src, c_tier,
             merge_tol, eject_atr, max_age, samp_every, samp_maxd, cap, samp_off=0):
    """Sequential level lifecycle. Live levels are sampled on bars with t % samp_every == samp_off (R10: samp_off
    added 2026-12-03 for the sampling-phase sensitivity in r10_phase.py; the pipeline uses the default 0). reason: 0 alive at data end, 1 HIT (first strict trade-through), 2 EJECT,
    3 AGE, 4 SEG (data hole), 5 MERGED into an existing live level at creation, 7 skipped (no ATR)."""
    nc = len(c_avail); n = len(high)
    price = c_price.copy(); tier = c_tier.copy(); src = c_src.copy()
    end = np.full(nc, -1, np.int64); reason = np.zeros(nc, np.int8)
    merged_into = np.full(nc, -1, np.int64); nshift = np.zeros(nc, np.int64); nmerge = np.zeros(nc, np.int64)
    live = np.empty(nc, np.int64); nlive = 0
    s_lv = np.empty(cap, np.int64); s_t = np.empty(cap, np.int64); s_px = np.empty(cap); s_d = np.empty(cap)
    s_src = np.empty(cap, np.int64)   # source AT SAMPLE TIME (the final src would leak later merges)
    ns = 0
    # R10 fix (2026-11-30): log of merge-driven price shifts (level, bar, new price) so that later consumers can use
    # the price a level had AS OF a decision bar; `price` returned below is the FINAL price (look-ahead for any
    # decision taken before a later shift).
    sh_lv = np.empty(nc, np.int64); sh_t = np.empty(nc, np.int64); sh_px = np.empty(nc); nsh = 0
    ci = 0
    for t in range(n):
        k = 0
        for q in range(nlive):
            j = live[q]
            keep = True
            if seg[t] != seg[c_avail[j]]:
                end[j] = t; reason[j] = 4; keep = False
            elif t - c_avail[j] > max_age:
                end[j] = t; reason[j] = 3; keep = False
            else:
                if c_side[j] == 1:
                    hit = high[t] > price[j]
                else:
                    hit = low[t] < price[j]
                if hit:
                    end[j] = t; reason[j] = 1; keep = False
                elif src[j] == 0 and atr[t] > 0:
                    if c_side[j] == 1:
                        d = price[j] - close[t]
                    else:
                        d = close[t] - price[j]
                    if d / atr[t] > eject_atr:
                        end[j] = t; reason[j] = 2; keep = False
            if keep:
                live[k] = j; k += 1
        nlive = k
        while ci < nc and c_avail[ci] <= t:
            if c_avail[ci] == t and atr[t] > 0:
                best = -1; bd = 1e300
                for q in range(nlive):
                    j = live[q]
                    if c_side[j] == c_side[ci]:
                        dd = abs(price[j] - c_price[ci])
                        if dd <= merge_tol * atr[t] and dd < bd:
                            best = j; bd = dd
                if best >= 0:
                    merged_into[ci] = best; reason[ci] = 5; end[ci] = t
                    nmerge[best] += 1
                    if c_side[ci] == 1:
                        outer = c_price[ci] > price[best]
                    else:
                        outer = c_price[ci] < price[best]
                    if outer:
                        price[best] = c_price[ci]; nshift[best] += 1
                        sh_lv[nsh] = best; sh_t[nsh] = t; sh_px[nsh] = c_price[ci]; nsh += 1
                    if c_tier[ci] > tier[best]:
                        tier[best] = c_tier[ci]; src[best] = c_src[ci]
                else:
                    live[nlive] = ci; nlive += 1
            else:
                reason[ci] = 7; end[ci] = c_avail[ci]
            ci += 1
        if samp_every > 0 and t % samp_every == samp_off and atr[t] > 0:
            for q in range(nlive):
                j = live[q]
                if c_side[j] == 1:
                    d = (price[j] - close[t]) / atr[t]
                else:
                    d = (close[t] - price[j]) / atr[t]
                if d <= samp_maxd:
                    if ns < cap:
                        s_lv[ns] = j; s_t[ns] = t; s_px[ns] = price[j]; s_d[ns] = d; s_src[ns] = src[j]
                    ns += 1
    return (price, tier, src, end, reason, merged_into, nshift, nmerge, s_lv, s_t, s_px, s_d, s_src, ns,
            sh_lv[:nsh], sh_t[:nsh], sh_px[:nsh])


@njit(cache=True)
def event_paths(open_, high, low, close, seg, ts_a, P_a, s_a, A_a, kmax):
    """Per first trade-through: gap flag, first-bar penetration, run of closes beyond, first close inside, etc."""
    m = len(ts_a); n = len(high)
    gap = np.zeros(m, np.bool_); pen0 = np.full(m, np.nan); c0 = np.zeros(m, np.int64)
    cens = np.zeros(m, np.bool_); first_in = np.full(m, -1, np.int64); mp_rec = np.full(m, np.nan)
    z20 = np.full(m, np.nan); dmax2 = np.full(m, np.nan); ba2 = np.zeros(m, np.bool_)
    navail = np.zeros(m, np.int64); mp20 = np.full(m, np.nan); wick = np.full(m, np.nan)
    for e in range(m):
        ts = ts_a[e]; P = P_a[e]; s = s_a[e]; A = A_a[e]
        if s == 1:
            gap[e] = open_[ts] > P; pen0[e] = (high[ts] - P) / A
        else:
            gap[e] = open_[ts] < P; pen0[e] = (P - low[ts]) / A
        rng = high[ts] - low[ts]
        if rng > 0:  # share of the bar range beyond the level (wick-to-range geometry)
            wick[e] = (high[ts] - max(P, max(open_[ts], close[ts]))) / rng if s == 1 else (min(P, min(open_[ts], close[ts])) - low[ts]) / rng
        na = 0
        while na < kmax and ts + na < n and seg[ts + na] == seg[ts]:
            na += 1
        navail[e] = na
        r = 0
        while r < na and ((close[ts + r] > P) if s == 1 else (close[ts + r] < P)):
            r += 1
        c0[e] = r
        cens[e] = r == na
        mp = -1e300
        for k in range(na):
            pk = ((high[ts + k] - P) if s == 1 else (P - low[ts + k])) / A
            if pk > mp:
                mp = pk
            if k == 19:
                mp20[e] = mp
            if k == r:
                mp_rec[e] = mp
                first_in[e] = r
        if na < 20:
            mp20[e] = np.nan
        if na > 20:
            z20[e] = 1.0 if ((close[ts + 20] > P) if s == 1 else (close[ts + 20] < P)) else 0.0
        dm = -1e300
        for j in range(min(3, na)):
            v = s * (close[ts + j] - P) / A
            if v > dm:
                dm = v
        dmax2[e] = dm
        if na > 1 and r >= 1:
            ba2[e] = (low[ts + 1] > P) if s == 1 else (high[ts + 1] < P)
    return gap, pen0, c0, cens, first_in, mp_rec, z20, dmax2, ba2, navail, mp20, wick


@njit(cache=True)
def opp_level(close, td_a, P_a, s_a, A_a, lv_avail, lv_end, lv_side, lv_price, lo_a, hi_a,
              sh_start, sh_cnt, sh_t, sh_px):
    """Nearest live opposite-side level >= 0.25 A beyond close[td]; fallback P - 3A (BSL; mirrored).
    lv_price is the level's price at creation; merge-driven shifts (sh_*: per level, sorted by bar) are applied only
    when they happened at or before td (R10 fix: the final price leaked later merges into the decision at td)."""
    m = len(td_a)
    O = np.full(m, np.nan); found = np.zeros(m, np.bool_)
    for e in range(m):
        td = td_a[e]
        if td < 0:
            continue
        s = s_a[e]; A = A_a[e]; c = close[td]
        best = np.nan; bd = 1e300
        for j in range(lo_a[e], hi_a[e]):
            if lv_side[j] != -s or lv_avail[j] > td:
                continue
            if lv_end[j] >= 0 and lv_end[j] <= td:
                continue
            px = lv_price[j]
            for q in range(sh_start[j], sh_start[j] + sh_cnt[j]):
                if sh_t[q] <= td:
                    px = sh_px[q]
                else:
                    break
            d = (c - px) if s == 1 else (px - c)
            if d >= 0.25 * A and d < bd:
                bd = d; best = px
        if bd <= 6.0 * A:
            O[e] = best; found[e] = True
        else:
            O[e] = P_a[e] - s * 3.0 * A
    return O, found


@njit(cache=True)
def race(high, low, close, seg, td_a, P_a, s_a, A_a, O_a, X, hr):
    """code: 1 CONT (U = P + sX*A first), -1 REV (O first), 0 tie (both on one bar), 2 undecided in hr bars,
    3 censored (segment/data end), -9 not applicable. Also returns the bars to resolution and the geometry g."""
    m = len(td_a); n = len(high)
    code = np.full(m, -9, np.int64); tt = np.full(m, -1, np.int64); g = np.full(m, np.nan)
    for e in range(m):
        td = td_a[e]
        if td < 0:
            continue
        s = s_a[e]; U = P_a[e] + s * X * A_a[e]; O = O_a[e]; c = close[td]
        if s * (c - U) >= 0:      # already beyond U at the classification close: CONT at time 0, g = 1
            code[e] = 1; tt[e] = 0; g[e] = 1.0; continue
        if s * (c - O) <= 0:      # already at/through O: REV at time 0, g = 0
            code[e] = -1; tt[e] = 0; g[e] = 0.0; continue
        g[e] = s * (c - O) / (s * (U - O))   # O < c < U (mirrored): driftless first-passage probability
        code[e] = 2
        for k in range(1, hr + 1):
            j = td + k
            if j >= n or seg[j] != seg[td]:
                code[e] = 3; tt[e] = k; break
            if s == 1:
                up = high[j] >= U; dn = low[j] <= O
            else:
                up = low[j] <= U; dn = high[j] >= O
            if up and dn:
                code[e] = 0; tt[e] = k; break
            if up:
                code[e] = 1; tt[e] = k; break
            if dn:
                code[e] = -1; tt[e] = k; break
    return code, tt, g


PEN_EDGES = np.r_[np.arange(0.0, 1.0, 0.05), np.arange(1.0, 2.0, 0.25), 2.0]  # 20 + 4 + open bin = 25 bins


@njit(cache=True)
def pen_bin(x):
    if x < 1.0:
        return int(x / 0.05)
    if x < 2.0:
        return 20 + int((x - 1.0) / 0.25)
    return 24


@njit(cache=True)
def match_placebo(ev_a, ev_pbin, ev_s, ev_grp, ev_ts, grp_start, grp_len, grp_bars,
                  uh10, uh, uo, dl10, dl, do_, nwant, maxscan, seed):
    """For each real event draw up to nwant phantom bars t' in its (split, session, side-agnostic) group with
    P' = close[t'-1] + s a A', untouched 10 bars (strict), open[t'] not beyond P', same penetration bin."""
    np.random.seed(seed)
    m = len(ev_a)
    out = np.full((m, nwant), -1, np.int64)
    for e in range(m):
        gi = ev_grp[e]
        if gi < 0:
            continue
        L = grp_len[gi]
        if L == 0:
            continue
        a = ev_a[e]; b = ev_pbin[e]; s = ev_s[e]
        st = np.random.randint(0, L)
        got = 0
        for q in range(min(L, maxscan)):
            t = grp_bars[grp_start[gi] + (st + q) % L]
            if abs(t - ev_ts[e]) <= 10:
                continue
            if s == 1:
                ok = uh10[t] < a and uo[t] <= a and pen_bin(uh[t] - a) == b and uh[t] - a > 0
            else:
                ok = dl10[t] < a and do_[t] <= a and pen_bin(dl[t] - a) == b and dl[t] - a > 0
            if ok:
                out[e, got] = t; got += 1
                if got == nwant:
                    break
    return out


# ============================================================================ statistics helpers
def wilson(k, n):
    lo, hi = AS.wilson_ci(k, n)
    return float(lo), float(hi)


def block_mult(dates, block, nrep=1000, seed=0):
    """Moving-block bootstrap over sorted unique calendar dates. Returns (udates, inv, M) with M[r, d] the
    multiplicity of date d in replicate r."""
    ud, inv = np.unique(dates, return_inverse=True)
    nd = len(ud)
    idx = AS.moving_block_bootstrap_indices(nd, block, nrep, rng=seed)
    M = np.zeros((nrep, nd), np.float64)
    for r in range(nrep):
        M[r] = np.bincount(idx[r], minlength=nd)
    return ud, inv, M


def agg(inv, nd, vals):
    return np.bincount(inv, weights=vals, minlength=nd)


def boot_ratio(inv, M, num, den):
    """Bootstrap distribution of sum(num)/sum(den) under date multiplicities."""
    nd = M.shape[1]
    a = agg(inv, nd, num); b = agg(inv, nd, den)
    return (M @ a) / np.maximum(M @ b, 1e-12)


def pci(x, alpha=0.05):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) == 0:
        return (np.nan, np.nan)
    return (float(np.percentile(x, 100 * alpha / 2)), float(np.percentile(x, 100 * (1 - alpha / 2))))


def p_from_boot(est, dist):
    """Two-sided normal p from a bootstrap SE (dist = bootstrap replicates of the estimate)."""
    from scipy.stats import norm
    se = np.nanstd(dist)
    if not np.isfinite(se) or se == 0:
        return np.nan
    return float(2 * norm.sf(abs(est) / se))


def pava_dec(y, w):
    """Weighted isotonic (non-increasing) regression by pool-adjacent-violators."""
    y = np.asarray(y, float); w = np.asarray(w, float)
    ok = w > 0
    yy = list(-y[ok]); ww = list(w[ok]); cnt = [1] * len(yy)
    i = 0
    vals, wts, cts = [], [], []
    for v, wt in zip(yy, ww):
        vals.append(v); wts.append(wt); cts.append(1)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            v2, w2, c2 = vals.pop(), wts.pop(), cts.pop()
            v1, w1, c1 = vals.pop(), wts.pop(), cts.pop()
            vals.append((v1 * w1 + v2 * w2) / (w1 + w2)); wts.append(w1 + w2); cts.append(c1 + c2)
    fit = np.concatenate([np.full(c, -v) for v, c in zip(vals, cts)]) if vals else np.array([])
    out = np.full(len(y), np.nan); out[ok] = fit
    return out


def crossing(xgrid, fit, level):
    """First x where a non-increasing fit drops to <= level (linear interpolation between bin centres)."""
    ok = np.isfinite(fit)
    x = xgrid[ok]; f = fit[ok]
    if len(f) == 0 or f[0] <= level:
        return float(x[0]) if len(f) else np.nan
    w = np.flatnonzero(f <= level)
    if not len(w):
        return np.nan
    j = w[0]
    x0, x1, f0, f1 = x[j - 1], x[j], f[j - 1], f[j]
    return float(x0 + (f0 - level) * (x1 - x0) / (f0 - f1)) if f0 != f1 else float(x1)


def disc_quantile(hist, q):
    """Smallest k with CDF >= q for a histogram over k = 0..len-1 (rows = replicates allowed)."""
    hist = np.atleast_2d(hist)
    cdf = np.cumsum(hist, 1) / np.maximum(hist.sum(1, keepdims=True), 1e-12)
    return np.argmax(cdf >= q - 1e-12, axis=1)


def hist_quantile(hist, edges, q):
    """Quantile from a fine histogram (rows = replicates), linear within the bin."""
    hist = np.atleast_2d(hist)
    tot = hist.sum(1, keepdims=True)
    cdf = np.cumsum(hist, 1) / np.maximum(tot, 1e-12)
    j = np.argmax(cdf >= q, axis=1)
    prev = np.where(j > 0, cdf[np.arange(len(j)), np.maximum(j - 1, 0)], 0.0)
    cur = cdf[np.arange(len(j)), j]
    frac = np.where(cur > prev, (q - prev) / np.maximum(cur - prev, 1e-12), 0.5)
    return edges[j] + frac * (edges[j + 1] - edges[j])
