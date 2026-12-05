# R10 red-team: an INDEPENDENT re-implementation of the E3 data path, written without importing e3lib.
# Differences from E3 on purpose (so agreement is evidence, not a copy):
#  - loaders written from scratch (pandas tz handling, groupby-based trading days);
#  - ATR via pandas ewm(alpha=1/14, adjust=False) instead of an SMA-seeded loop;
#  - pivots by an explicit loop, not a centred rolling window;
#  - random-level baseline evaluated at the EXACT decision distances by Monte Carlo over IS random starts
#    (no 90-point grid, no interpolation), with its own seed.
import glob, math
import numpy as np, pandas as pd

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
CME = SP + "/brief/study/amt_data/cme/"
BTC = SP + "/brief/study/classic_tools/btc_1h.csv"
NQL = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
OUT = "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses/out/r10/"
TICK = {"NQ": 0.25, "NQL": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.1, "CL": 0.01, "BTC": 0.01}

# Contract-interleaving ("jump-and-back") days found by R10 in the CME clone (see the R10 section of the report).
# A decision/event is "roll-contaminated" if its calendar date (ET) lies in these windows.
ROLL_BAD = {
    ("YM", "1h"): [("2025-06-06", "2025-06-12"), ("2025-08-29", "2025-09-12")],
    ("RTY", "1h"): [("2025-06-06", "2025-06-12"), ("2025-08-29", "2025-09-12")],
    ("ES", "1h"): [("2025-09-02", "2025-09-04")],
    ("YM", "5m"): [("2026-03-13", "2026-03-19")],
    ("RTY", "5m"): [("2026-03-13", "2026-03-19"), ("2026-04-02", "2026-04-04")],
}


def _frame(t_et, d, btc=False, tu=None, gap_h=80.0):
    df = pd.DataFrame({"t": t_et.values, "open": d.open.values, "high": d.high.values, "low": d.low.values,
                       "close": d.close.values})
    if tu is not None:
        df["tu"] = tu.values
    df = df.sort_values("t").drop_duplicates("t").reset_index(drop=True)
    dt = df.t.diff().dt.total_seconds().fillna(0).values / 3600
    df["seg"] = np.cumsum(dt > gap_h)
    if btc:
        tdate = pd.to_datetime(df.tu).dt.normalize()
    else:
        tdate = (df.t + pd.Timedelta(hours=6)).dt.normalize()
    df["tdate"] = tdate
    df["day"] = pd.factorize(tdate)[0]
    df["cal"] = df.t.dt.normalize()          # ET calendar date of the bar (for roll windows)
    pc = df.close.shift(1).fillna(df.open)
    tr = np.maximum(df.high - df.low, np.maximum((df.high - pc).abs(), (df.low - pc).abs()))
    df["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    df["atr100"] = tr.ewm(alpha=1 / 100, adjust=False).mean()
    df["lvr"] = np.log(df.atr / df.atr100)
    return df


def load(name, tf):
    if name == "BTC":
        d = pd.read_csv(BTC)
        tu = pd.to_datetime(d.datetime)
        t = tu.dt.tz_localize("UTC").dt.tz_convert("US/Eastern").dt.tz_localize(None)
        return _frame(t, d, btc=True, tu=tu, gap_h=3.0)
    if name == "NQL":
        d = pd.read_csv(NQL)
        t = pd.to_datetime(d["timestamp ET"], format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
        d = d.assign(t=t)
    else:
        f = glob.glob(CME + f"{name}/{name}_{'1h' if tf == '1h' else '1min'}_*.csv")[0]
        d = pd.read_csv(f)
        d["t"] = pd.to_datetime(d.datetime, utc=True).dt.tz_convert("US/Eastern").dt.tz_localize(None)
    if tf == "5m":
        d = (d.set_index("t")[["open", "high", "low", "close"]]
             .resample("5min", label="left", closed="left")
             .agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().reset_index())
    return _frame(d.t, d)


def roll_bad_mask(df, name, tf):
    m = np.zeros(len(df), bool)
    for a, b in ROLL_BAD.get((name, tf), []):
        m |= (df.cal.values >= np.datetime64(a)) & (df.cal.values <= np.datetime64(b))
    return m


class MC:
    """Exact-distance random-level Monte Carlo from IS random starts. Strict trade-through in ticks."""

    def __init__(self, df, starts, H, tick):
        h, l, c, atr, seg = df.high.values, df.low.values, df.close.values, df.atr.values, df.seg.values
        n = len(df)
        st = np.array([s for s in starts if s + H < n and seg[s + H] == seg[s] and atr[s] > 0])
        idx = st[:, None] + np.arange(1, H + 1)[None, :]
        self.up = np.round((np.maximum.accumulate(h[idx], axis=1) - c[st][:, None]) / tick).astype(np.int64)
        self.dn = np.round((c[st][:, None] - np.minimum.accumulate(l[idx], axis=1)) / tick).astype(np.int64)
        self.atr_t = atr[st] / tick
        self.H = H
        self.n = len(st)

    def first(self, d, up=True):
        q = np.round(d * self.atr_t).astype(np.int64)
        X = self.up if up else self.dn
        return (X <= q[:, None]).sum(1) + 1          # first bar whose excursion EXCEEDS q; H+1 = never

    def race(self, du, dd):
        """P(up first | resolved, no tie), P(none) for one (du, dd)."""
        tu, td = self.first(du, True), self.first(dd, False)
        upf = (tu < td) & (tu <= self.H); dnf = (td < tu) & (td <= self.H)
        r = upf.sum() + dnf.sum()
        return (upf.sum() / r if r else np.nan), np.mean((tu > self.H) & (td > self.H))

    def reach(self, d, up=True):
        return np.mean(self.first(d, up) <= self.H)


def boot_mean(v, blk, L=3, nrep=2000, seed=99):
    """Moving-block bootstrap of the mean over sorted block ids (independent implementation)."""
    v = np.asarray(v, float); blk = np.asarray(blk)
    ub, inv = np.unique(blk, return_inverse=True)
    s = np.bincount(inv, v); c = np.bincount(inv).astype(float)
    nb = len(ub); rng = np.random.default_rng(seed)
    k = math.ceil(nb / L)
    st = rng.integers(0, max(1, nb - L + 1), size=(nrep, k))
    offs = np.arange(L)
    ids = np.minimum(st[:, :, None] + offs, nb - 1).reshape(nrep, -1)
    bm = s[ids].sum(1) / c[ids].sum(1)
    return v.mean(), np.percentile(bm, 2.5), np.percentile(bm, 97.5), bm.std()


def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n
    cen = (p + z * z / (2 * n)) / den; half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return cen - half, cen + half
