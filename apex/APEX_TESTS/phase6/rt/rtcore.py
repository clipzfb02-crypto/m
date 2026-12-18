"""rtcore: shared building blocks of the Phase 6 research-test runners (gap G10, VALIDATION_PLAN §3.6).

Everything here is pure numpy/pandas on arrays. No function opens a data file except `read_ohlc`, and that refuses
any path inside `apex/validation/data/` (the data lab, VP §2.2) unless the caller passes `allow_data_lab=True`.
The CLI (`rt.py`) passes it only with `--data-lab`, which is for the Phase 6 run itself.

Contents:
  1. paths, the data-touch guard, the OHLC reader and the `Series` record;
  2. bar maths: Wilder RMA, true range, ATR, forward extremes, fractal pivots (DOL §3.1 T1), day/week ids,
     session buckets (MATH F-23 templates);
  3. the rt pool model: chart-swing pools with the engine's merge at creation (DOL §3.3), the lineage count
     (DEV-68 V-3), strict trade-through, the 40-candidate budget trim (DOL §3.4), optional PD/PW levels, chart FVG
     zones (DOL §3.1 T9) and M05 regions (DOL §4.2);
  4. statistics: logistic regression with an offset and week-cluster (sandwich) SEs, restricted cubic splines,
     Holm (apexstats), Wilson (apexstats), Cohen's kappa, group-block bootstrap, the NONE prior p0.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import math
import os
import sys
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
P6 = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(P6, "..", "..", ".."))
DATA_LAB = os.path.join(ROOT, "apex", "validation", "data")
PYLIB = os.path.join(ROOT, "apex", "validation", "python")
if PYLIB not in sys.path:
    sys.path.insert(0, PYLIB)
import apexstats as AS  # noqa: E402

RTCORE_VERSION = "1.0.0"
NaN = float("nan")
D11_CUT_MS = int(_dt.datetime(2026, 12, 17, tzinfo=_dt.timezone.utc).timestamp() * 1000)   # DEV-70 (as vpd)
SIG1 = 0.625                     # per-bar sd in ATR of the NONE prior (ARCH §8.2; E4 R4)
K_HALF = 0.42156                 # p0 = 0.5 at d = K_HALF * sqrt(H) (LD1 Part A)
DAY_MS = 86_400_000


# =====================================================================================================================
# 1. Paths, the data-touch guard, reading
# =====================================================================================================================
class DataTouchError(RuntimeError):
    """A path inside the data lab was given without the Phase 6 acknowledgement (VP §2.2)."""


def in_data_lab(path: str) -> bool:
    rp = os.path.realpath(path)
    lab = os.path.realpath(DATA_LAB)
    return rp == lab or rp.startswith(lab + os.sep)


def guard_path(path: str, allow_data_lab: bool = False) -> None:
    if in_data_lab(path) and not allow_data_lab:
        raise DataTouchError(f"{path} is inside apex/validation/data/ (the data lab). VP §2.2: research tests read it "
                             f"only in the Phase 6 run itself; pass --data-lab for that run.")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "60": 60, "4h": 240, "1d": 1440, "D": 1440,
          "5": 5, "15": 15, "1": 1}


def tf_minutes(tf: str) -> int:
    if tf in TF_MIN:
        return TF_MIN[tf]
    s = str(tf).strip().lower()
    if s.endswith("m") and s[:-1].isdigit():
        return int(s[:-1])
    if s.endswith("h") and s[:-1].isdigit():
        return 60 * int(s[:-1])
    if s.isdigit():
        return int(s)
    raise ValueError(f"unknown timeframe {tf!r}")


def tf_label(tf: str) -> str:
    m = tf_minutes(tf)
    return f"{m // 60}h" if m % 60 == 0 and m < 1440 else ("1d" if m == 1440 else f"{m}m")


ASSET_CLASS = {"ES": "EQIDX", "NQ": "EQIDX", "YM": "EQIDX", "RTY": "EQIDX", "MES": "EQIDX", "MNQ": "EQIDX",
               "MYM": "EQIDX", "M2K": "EQIDX", "NQL": "EQIDX", "CL": "ENERGY", "MCL": "ENERGY", "NG": "ENERGY",
               "GC": "METAL", "MGC": "METAL", "SI": "METAL", "SIL": "METAL", "HG": "METAL",
               "BTC": "CRYPTO", "ETH": "CRYPTO", "EURUSD": "FX"}
CME_ROOTS = {k for k, v in ASSET_CLASS.items() if v in ("EQIDX", "ENERGY", "METAL")}


def root_of(symbol: str) -> str:
    s = symbol.upper().split(":")[-1]           # 'CME_MINI:NQ1!' -> 'NQ1!'
    if s.endswith("!") and len(s) > 2 and s[-2].isdigit():
        s = s[:-2]                              # continuous-contract suffix '1!', '2!'
    for suf in ("_SK", "_1H", "_15M", "_5M", "_1M"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return s


@dataclass
class Series:
    """One OHLC series. `time` is the bar open in epoch ms (UTC). `ds` is the plan dataset id (D1..D11) the caller
    states; `fresh_from` (epoch ms) marks the first bar of a window classed FRESH (DATA_TOUCH) or D11."""
    symbol: str
    tf: str
    time: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    ds: str = ""
    path: str = ""
    sha256: str = ""
    fresh_from: Optional[int] = None
    fresh_reason: str = ""

    def __post_init__(self) -> None:
        self.time = np.asarray(self.time, dtype=np.int64)
        for k in ("o", "h", "l", "c"):
            setattr(self, k, np.asarray(getattr(self, k), dtype=np.float64))
        n = len(self.time)
        if not all(len(getattr(self, k)) == n for k in ("o", "h", "l", "c")):
            raise ValueError("OHLC arrays differ in length")
        if n > 1 and np.any(np.diff(self.time) <= 0):
            raise ValueError(f"{self.symbol} {self.tf}: bar times must increase strictly")
        if self.fresh_from is None and n and self.time[-1] >= D11_CUT_MS:
            self.fresh_from, self.fresh_reason = D11_CUT_MS, "D11 (DEV-70, bars >= 2026-12-17 00:00 UTC)"

    @property
    def n(self) -> int:
        return len(self.time)

    @property
    def root(self) -> str:
        return root_of(self.symbol)

    @property
    def tfm(self) -> int:
        return tf_minutes(self.tf)

    @property
    def label(self) -> str:
        return f"{self.symbol} {tf_label(self.tf)}" + (f" [{self.ds}]" if self.ds else "")

    def fresh_mask(self) -> np.ndarray:
        if self.fresh_from is None:
            return np.zeros(self.n, dtype=bool)
        return self.time >= self.fresh_from

    def describe(self) -> dict:
        return {"symbol": self.symbol, "tf": tf_label(self.tf), "ds": self.ds, "bars": int(self.n),
                "first": _iso(self.time[0]) if self.n else None, "last": _iso(self.time[-1]) if self.n else None,
                "path": self.path, "sha256": self.sha256,
                "fresh_from": _iso(self.fresh_from) if self.fresh_from is not None else None,
                "fresh_bars": int(self.fresh_mask().sum()), "fresh_reason": self.fresh_reason}


def _iso(ms: Optional[int]) -> Optional[str]:
    if ms is None:
        return None
    return _dt.datetime.fromtimestamp(int(ms) / 1000, tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def parse_time_ms(v) -> int:
    """'2026-12-17', '2026-12-17T00:00Z' or epoch ms -> epoch ms (UTC)."""
    if isinstance(v, (int, np.integer)):
        return int(v)
    s = str(v).strip()
    if s.isdigit():
        return int(s)
    ts = pd.Timestamp(s)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return int((ts - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(milliseconds=1))


def read_ohlc(path: str, symbol: str, tf: str, ds: str = "", allow_data_lab: bool = False) -> Series:
    """CSV (optionally .gz) or parquet with a time column (time/ts/timestamp/datetime: epoch s or ms, or ISO text)
    and open/high/low/close. Refuses data-lab paths unless allow_data_lab (VP §2.2)."""
    guard_path(path, allow_data_lab)
    df = pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    tcol = next((cols[k] for k in ("time", "ts", "timestamp", "datetime", "date") if k in cols), None)
    if tcol is None:
        raise ValueError(f"{path}: no time column")
    t = df[tcol]
    if np.issubdtype(t.dtype, np.number):
        tv = t.to_numpy(np.int64)
        ms = tv * 1000 if np.nanmax(tv) < 10**11 else tv
    else:
        ms = np.asarray((pd.to_datetime(t, utc=True) - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(milliseconds=1),
                        dtype=np.int64)
    return Series(symbol=symbol, tf=tf, time=ms, o=df[cols["open"]].to_numpy(float),
                  h=df[cols["high"]].to_numpy(float), l=df[cols["low"]].to_numpy(float),
                  c=df[cols["close"]].to_numpy(float), ds=ds, path=path, sha256=sha256_file(path))


# =====================================================================================================================
# 2. Bar maths
# =====================================================================================================================
def wilder(x: np.ndarray, n: int) -> np.ndarray:
    """Pine ta.rma seeded with the mean of the first n values (LD1's `wilder`)."""
    x = np.asarray(x, dtype=np.float64)
    out = np.full(len(x), NaN)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def true_range(h: np.ndarray, l: np.ndarray, c: np.ndarray) -> np.ndarray:
    pc = np.r_[NaN, c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    if len(tr):
        tr[0] = h[0] - l[0]
    return tr


def atr(s: Series, n: int = 14) -> np.ndarray:
    return wilder(true_range(s.h, s.l, s.c), n)


def fwd_ext(x: np.ndarray, k: int, fn: str) -> np.ndarray:
    """y[t] = max/min(x[t+1..t+k]); NaN where the window runs past the end."""
    s = pd.Series(np.asarray(x, dtype=np.float64)[::-1]).rolling(k, min_periods=k)
    r = (s.max() if fn == "max" else s.min()).to_numpy()[::-1]
    y = np.full(len(x), NaN)
    y[:-1] = r[1:]
    return y


def pivots(h: np.ndarray, l: np.ndarray, p: int = 5) -> Tuple[np.ndarray, np.ndarray]:
    """DOL §3.1 T1, leftmost wins: high pivot at q if H[q] > max H[q-p..q-1] and H[q] >= max H[q+1..q+p]."""
    n = len(h)
    ph = np.zeros(n, bool)
    pl = np.zeros(n, bool)
    lmax = pd.Series(h).shift(1).rolling(p, min_periods=p).max().to_numpy()
    lmin = pd.Series(l).shift(1).rolling(p, min_periods=p).min().to_numpy()
    rmax = fwd_ext(h, p, "max")
    rmin = fwd_ext(l, p, "min")
    ok = np.isfinite(lmax) & np.isfinite(rmax)
    ph[ok] = (h[ok] > lmax[ok]) & (h[ok] >= rmax[ok])
    ok = np.isfinite(lmin) & np.isfinite(rmin)
    pl[ok] = (l[ok] < lmin[ok]) & (l[ok] <= rmin[ok])
    return ph, pl


def day_id(ms: np.ndarray) -> np.ndarray:
    return np.asarray(ms, dtype=np.int64) // DAY_MS


def week_id(ms: np.ndarray) -> np.ndarray:
    """Monday-start calendar weeks (UTC): epoch day 0 was a Thursday, so (day + 3) // 7."""
    return (day_id(ms) + 3) // 7


def trading_day_id(ms: np.ndarray, roll: str = "cme") -> np.ndarray:
    """Trading-day id. 'cme': the day rolls at 17:00 America/Chicago (CME Globex), so a bar at or after 17:00 CT
    belongs to the next day. 'utc': UTC midnight."""
    ms = np.asarray(ms, dtype=np.int64)
    if roll == "utc":
        return day_id(ms)
    t = pd.to_datetime(ms, unit="ms", utc=True).tz_convert("America/Chicago")
    loc = t.tz_localize(None)
    shifted = loc + pd.to_timedelta((t.hour >= 17).astype(int), unit="D")
    return np.asarray((shifted.normalize() - pd.Timestamp(0)) // pd.Timedelta(days=1), dtype=np.int64)


SESSIONS = (("Asia", "Asia/Tokyo", ((9, 0), (13, 0))), ("London", "Europe/London", ((7, 0), (10, 0))),
            ("NY", "America/New_York", ((9, 30), (12, 0))), ("NY", "America/New_York", ((13, 30), (16, 0))))
SESSION_BUCKETS = ("Asia", "London", "NY", "other")


def session_bucket(ms: np.ndarray) -> np.ndarray:
    """MATH F-45 session bucket of a bar's open time against the F-23 templates (NY AM and PM pooled as NY);
    0 Asia, 1 London, 2 NY, 3 other. DST-correct through the IANA zones."""
    ms = np.asarray(ms, dtype=np.int64)
    out = np.full(len(ms), 3, dtype=np.int64)
    tu = pd.to_datetime(ms, unit="ms", utc=True)
    for name, tz, ((h0, m0), (h1, m1)) in SESSIONS:
        loc = tu.tz_convert(tz)
        mins = (loc.hour * 60 + loc.minute).to_numpy()
        inside = (mins >= h0 * 60 + m0) & (mins < h1 * 60 + m1)
        out[inside & (out == 3)] = SESSION_BUCKETS.index(name)
    return out


def p0(d, H: int) -> np.ndarray:
    """NONE-cell prior 2*Phi(-d/(0.625*sqrt(H))) (ARCH §8.2)."""
    from scipy.special import ndtr
    return 2.0 * ndtr(-np.asarray(d, dtype=np.float64) / (SIG1 * math.sqrt(H)))


# =====================================================================================================================
# 3. The rt pool model
# =====================================================================================================================
@dataclass
class Pool:
    key: int                  # creation order (unique)
    side: int                 # +1 buy side (above), -1 sell side (below)
    price: float
    src: str                  # 'swing' | 'pd' | 'pw'
    conf: int                 # bar at which it became knowable (inserted)
    form: int                 # formation bar (pivot bar; first bar of the period for PD/PW)
    eq: int = 0               # engine eqCount (DOL §3.3: EXACT and INSIDE merges)
    eq_lin: int = 0           # lineage count (DEV-68 V-3: BEYOND pairs inherit the swept pool's cluster)
    dead: int = -1            # bar of the first strict trade-through, -1 while live
    gone: int = -1            # bar it left the live set for any reason (trade-through, ejection, trim)


@dataclass
class Zone:
    side: int                 # +1: bearish FVG above price (KD_FVG_DN); -1: bullish FVG below price (KD_FVG_UP)
    top: float
    bot: float
    conf: int
    dead: int = -1


@dataclass
class PoolStats:
    point_inserts: int = 0    # chart-swing prints offered to the merge path
    merged: int = 0           # prints merged into a live pool (EXACT or INSIDE, DOL §3.3)
    pairs_exact: int = 0
    pairs_inside: int = 0
    pairs_beyond: int = 0
    trims: int = 0
    pdpw_inserts: int = 0
    pdpw_rejected: int = 0
    insert_bars: List[int] = field(default_factory=list)   # bar of every chart-swing print offered
    merge_bars: List[int] = field(default_factory=list)    # bar of every print merged (DOL §3.3)


@dataclass
class PoolConfig:
    p: int = 5                # chart swing pivot length (DOL §3.1 T1)
    tol: float = 0.10         # merge tolerance in ATR (DOL §3.3)
    cap: int = 40             # live candidates (DOL §3.4 lqPool)
    pdpw: bool = False        # insert prior-day / prior-week high and low (DOL §3.1 T3; registry simplified)
    day_roll: str = "cme"
    fvg: bool = False         # track chart FVG zones (DOL §3.1 T9 size rule; no quality filter)
    fvg_min: float = 0.15
    eject: float = 15.0       # DOL §3.4: a live candidate farther than 15 ATR is ejected


def walk_pools(s: Series, A: np.ndarray, cfg: PoolConfig,
               on_bar: Optional[Callable[[int, List[Pool], List[Zone]], None]] = None) -> PoolStats:
    """Run the rt pool model over the series. Per bar t, in DOL §3.5 order:
      1. price events on pools and zones as they stood at the end of t-1 (strict trade-through: high > P for a buy
         side pool, low < P for a sell side pool; a zone dies on the first bar that trades into it);
      2. chart swings confirmed at t (pivot bar q = t - p): the lineage pairing against pools live at the start of
         bar q (LD2's EXACT / INSIDE / BEYOND), then the engine merge at t: the live same-side pool with the smallest
         gap <= tol*A_t (ties: the earliest created) takes the print (eq += 1); otherwise a new pool;
      3. PD/PW levels at the first bar of a new trading day / week (no merge, eq never counted: registry sources
         pass countEq = false, DOL §3.3); inserted only while untraded on the insertion bar;
      4. chart FVGs formed at t (third candle), gap >= fvg_min*A_t;
      5. ejection beyond `eject` ATR and the budget trim (while > cap, drop the largest distance; ties: larger key);
      6. on_bar(t, live pools, live zones).
    """
    n = s.n
    st = PoolStats()
    ph, pl = pivots(s.h, s.l, cfg.p)
    live: List[Pool] = []
    hist: List[Pool] = []           # every pool ever created (for the lineage pairing)
    zones: List[Zone] = []
    key = 0
    if cfg.pdpw:
        td = trading_day_id(s.time, cfg.day_roll)
        ids_of = {"pd": td, "pw": (td + 3) // 7}
        run = {tag: [NaN, NaN] for tag in ids_of}          # running high/low of the open period
    for t in range(n):
        ht, lt, ct, at = s.h[t], s.l[t], s.c[t], A[t]
        # 1. price events
        if live:
            keep = []
            for pz in live:
                if (pz.side == 1 and ht > pz.price) or (pz.side == -1 and lt < pz.price):
                    pz.dead = pz.gone = t
                else:
                    keep.append(pz)
            live = keep
        if zones:
            zones = [z for z in zones if not ((z.side == 1 and ht >= z.bot) or (z.side == -1 and lt <= z.top))]
        okA = np.isfinite(at) and at > 0
        # 2. chart swings confirmed at t
        q = t - cfg.p
        if q >= 0 and okA:
            for side, isp, x in ((1, ph[q], s.h[q]), (-1, pl[q], s.l[q])):
                if not isp:
                    continue
                st.point_inserts += 1
                st.insert_bars.append(t)
                tol = cfg.tol * at
                # lineage pairing: pools live at the start of bar q (created before q, not dead before q)
                lin_from = None
                best = None
                hist = [pz for pz in hist if pz.gone == -1 or pz.gone >= q]
                for pz in hist:
                    if pz.src != "swing" or pz.side != side or pz.conf >= q or (pz.gone != -1 and pz.gone < q):
                        continue
                    g = abs(pz.price - x)
                    if g <= tol and (best is None or g < best[0] or (g == best[0] and pz.key < best[1].key)):
                        best = (g, pz)
                if best is not None:
                    pj = best[1]
                    if abs(x - pj.price) <= 1e-9 * max(1.0, abs(x)):
                        st.pairs_exact += 1
                    elif (x < pj.price) if side == 1 else (x > pj.price):
                        st.pairs_inside += 1
                    else:
                        st.pairs_beyond += 1
                        lin_from = pj
                # engine merge at t
                m = None
                for pz in live:
                    if pz.side != side or pz.src != "swing":
                        continue
                    g = abs(pz.price - x)
                    if g <= tol and (m is None or g < m[0] or (g == m[0] and pz.key < m[1].key)):
                        m = (g, pz)
                if m is not None:
                    m[1].eq += 1
                    m[1].eq_lin += 1
                    st.merged += 1
                    st.merge_bars.append(t)
                    continue
                pz = Pool(key=key, side=side, price=float(x), src="swing", conf=t, form=q,
                          eq_lin=(lin_from.eq_lin + 1) if lin_from is not None else 0)
                key += 1
                live.append(pz)
                hist.append(pz)
        # 3. PD / PW
        if cfg.pdpw:
            for tag, ids in ids_of.items():
                r = run[tag]
                if t > 0 and ids[t] != ids[t - 1] and r[0] == r[0]:
                    if r[2] > 0:          # whole periods only: the data's first, partial period is skipped
                        hi, lo = float(r[0]), float(r[1])
                        for side, px, bad in ((1, hi, ht > hi), (-1, lo, lt < lo)):
                            if bad:
                                st.pdpw_rejected += 1
                                continue
                            pz = Pool(key=key, side=side, price=px, src=tag, conf=t, form=int(r[2]))
                            key += 1
                            live.append(pz)
                            st.pdpw_inserts += 1
                    run[tag] = [NaN, NaN]
                if run[tag][0] != run[tag][0]:
                    run[tag] = [ht, lt, t]
                else:
                    r = run[tag]
                    run[tag] = [max(r[0], ht), min(r[1], lt), r[2]]
        # 4. FVGs (third candle at t)
        if cfg.fvg and t >= 2 and okA:
            if s.l[t] > s.h[t - 2] and s.l[t] - s.h[t - 2] >= cfg.fvg_min * at:
                zones.append(Zone(side=-1, top=float(s.l[t]), bot=float(s.h[t - 2]), conf=t))
            if s.h[t] < s.l[t - 2] and s.l[t - 2] - s.h[t] >= cfg.fvg_min * at:
                zones.append(Zone(side=1, top=float(s.l[t - 2]), bot=float(s.h[t]), conf=t))
        # 5. ejection and budget trim
        if okA and live:
            keep = []
            for pz in live:
                if abs(pz.price - ct) / at <= cfg.eject:
                    keep.append(pz)
                else:
                    pz.gone = t
            live = keep
            while len(live) > cfg.cap:
                far = max(live, key=lambda z: (abs(z.price - ct), z.key))
                live.remove(far)
                far.gone = t
                st.trims += 1
        if on_bar is not None:
            on_bar(t, live, zones)
    return st


def regions(live: Sequence[Pool], side: int, c: float, A: float, span: float = 0.75) -> Dict[int, int]:
    """DOL §4.2 per side: sort by distance from C ascending; a region opens at its nearest member and takes every
    later candidate within span*A of its FIRST member (bounded span). Returns {pool key: region id = first member's
    key}."""
    ps = sorted((pz for pz in live if pz.side == side), key=lambda z: (abs(z.price - c), z.key))
    out: Dict[int, int] = {}
    first = None
    for pz in ps:
        if first is None or abs(pz.price - first.price) > span * A:
            first = pz
        out[pz.key] = first.key
    return out


# =====================================================================================================================
# 4. Statistics
# =====================================================================================================================
def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40, 40)))


def logit(p, eps: float = 1e-6):
    p = np.clip(np.asarray(p, dtype=np.float64), eps, 1 - eps)
    return np.log(p / (1 - p))


def rcs_basis(x: np.ndarray, knots: Sequence[float]) -> np.ndarray:
    """Restricted (natural) cubic spline basis, Harrell's form: columns x, then k-2 non-linear terms."""
    x = np.asarray(x, dtype=np.float64)
    k = np.asarray(knots, dtype=np.float64)
    K = len(k)
    cols = [x]
    norm = (k[-1] - k[0]) ** 2
    for j in range(K - 2):
        t = (np.maximum(x - k[j], 0) ** 3
             - np.maximum(x - k[K - 2], 0) ** 3 * (k[K - 1] - k[j]) / (k[K - 1] - k[K - 2])
             + np.maximum(x - k[K - 1], 0) ** 3 * (k[K - 2] - k[j]) / (k[K - 1] - k[K - 2]))
        cols.append(t / norm)
    return np.column_stack(cols)


def rcs_knots(x: np.ndarray, n_knots: int = 5) -> np.ndarray:
    """Harrell's default quantiles for 5 knots (4 df): 5, 27.5, 50, 72.5, 95 %."""
    qs = {3: (10, 50, 90), 4: (5, 35, 65, 95), 5: (5, 27.5, 50, 72.5, 95)}[n_knots]
    k = np.percentile(np.asarray(x, dtype=np.float64), qs)
    return np.maximum.accumulate(k + np.arange(len(k)) * 1e-9)


@dataclass
class LogitFit:
    beta: np.ndarray
    se: np.ndarray            # cluster-robust (sandwich) when groups are given, else model-based
    se_model: np.ndarray
    n: int
    n_groups: int
    converged: bool
    ll: float

    def z(self, j: int) -> float:
        return float(self.beta[j] / self.se[j]) if self.se[j] > 0 else NaN

    def p(self, j: int) -> float:
        from scipy.special import ndtr
        z = self.z(j)
        return float(2 * ndtr(-abs(z))) if z == z else NaN

    def ci(self, j: int) -> Tuple[float, float]:
        return float(self.beta[j] - 1.96 * self.se[j]), float(self.beta[j] + 1.96 * self.se[j])


def fit_logit(X: np.ndarray, y: np.ndarray, offset: Optional[np.ndarray] = None,
              groups: Optional[np.ndarray] = None, ridge: float = 1e-8, max_iter: int = 100) -> LogitFit:
    """Newton-Raphson logistic regression (X must carry its own intercept column). Cluster-robust SEs by `groups`
    (the CR1 small-sample factor G/(G-1)·(n-1)/(n-k))."""
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    n, k = X.shape
    off = np.zeros(n) if offset is None else np.asarray(offset, dtype=np.float64)
    b = np.zeros(k)
    conv = False
    for _ in range(max_iter):
        eta = X @ b + off
        p = sigmoid(eta)
        w = p * (1 - p)
        g = X.T @ (y - p) - ridge * b
        Hm = (X * w[:, None]).T @ X + ridge * np.eye(k)
        try:
            step = np.linalg.solve(Hm, g)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(Hm, g, rcond=None)[0]
        b = b + step
        if np.max(np.abs(step)) < 1e-10:
            conv = True
            break
    eta = X @ b + off
    p = sigmoid(eta)
    w = p * (1 - p)
    Hm = (X * w[:, None]).T @ X + ridge * np.eye(k)
    Hinv = np.linalg.pinv(Hm)
    se_m = np.sqrt(np.maximum(np.diag(Hinv), 0))
    ng = 0
    if groups is not None:
        sc = X * (y - p)[:, None]
        gid = pd.factorize(np.asarray(groups))[0]
        ng = int(gid.max()) + 1 if len(gid) else 0
        S = np.zeros((ng, k))
        np.add.at(S, gid, sc)
        meat = S.T @ S
        fac = (ng / max(ng - 1, 1)) * ((n - 1) / max(n - k, 1))
        V = fac * Hinv @ meat @ Hinv
        se = np.sqrt(np.maximum(np.diag(V), 0))
    else:
        se = se_m
    pc = np.clip(p, 1e-15, 1 - 1e-15)
    ll = float(np.sum(y * np.log(pc) + (1 - y) * np.log(1 - pc)))
    return LogitFit(beta=b, se=se, se_model=se_m, n=n, n_groups=ng, converged=conv, ll=ll)


def predict_logit(fit: LogitFit, X: np.ndarray, offset: Optional[np.ndarray] = None) -> np.ndarray:
    off = 0.0 if offset is None else offset
    return sigmoid(np.asarray(X, dtype=np.float64) @ fit.beta + off)


def log_loss(p: np.ndarray, y: np.ndarray, eps: float = 1e-15) -> float:
    p = np.clip(np.asarray(p, dtype=np.float64), eps, 1 - eps)
    y = np.asarray(y, dtype=np.float64)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def ll_terms(p: np.ndarray, y: np.ndarray, eps: float = 1e-15) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=np.float64), eps, 1 - eps)
    y = np.asarray(y, dtype=np.float64)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def holm(pvals: Sequence[float], alpha: float = 0.05) -> Tuple[np.ndarray, np.ndarray]:
    return AS.holm(np.asarray(pvals, dtype=float), alpha)


def wilson(k: int, n: int, deff: float = 1.0) -> Tuple[float, float]:
    if n <= 0:
        return NaN, NaN
    lo, hi = AS.wilson_ci(k, n, 0.05, deff)
    return float(lo), float(hi)


def rate(y: np.ndarray) -> dict:
    y = np.asarray(y, dtype=np.float64)
    y = y[np.isfinite(y)]
    n = int(y.size)
    k = int(y.sum())
    lo, hi = wilson(k, n)
    return {"n": n, "k": k, "rate": (k / n) if n else NaN, "ci": [lo, hi]}


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float:
    """Cohen's kappa between two label vectors (NaN/negative labels dropped pairwise)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    m = np.isfinite(a) & np.isfinite(b) & (a >= 0) & (b >= 0)
    a, b = a[m].astype(int), b[m].astype(int)
    if a.size == 0:
        return NaN
    labs = np.union1d(a, b)
    po = float(np.mean(a == b))
    pe = float(sum(np.mean(a == v) * np.mean(b == v) for v in labs))
    return (po - pe) / (1 - pe) if pe < 1 else NaN


def group_bootstrap(groups: np.ndarray, stat: Callable[[np.ndarray], float], n_boot: int = 2000,
                    seed: int = 20261218) -> Tuple[float, float, float]:
    """Resample whole groups (calendar weeks or days) with replacement; `stat(idx)` gets row indices. Returns
    (se, ci_lo, ci_hi) from the percentile interval."""
    groups = np.asarray(groups)
    codes, uniq = pd.factorize(groups)
    G = len(uniq)
    if G < 2:
        return NaN, NaN, NaN
    rows = [np.flatnonzero(codes == g) for g in range(G)]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        pick = rng.integers(0, G, G)
        idx = np.concatenate([rows[g] for g in pick])
        v = stat(idx)
        if v == v:
            vals.append(v)
    if len(vals) < 10:
        return NaN, NaN, NaN
    v = np.asarray(vals)
    return float(np.std(v, ddof=1)), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def clean(x):
    """JSON-safe: numpy scalars to Python, NaN to None."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return [clean(v) for v in x.tolist()]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return None if not math.isfinite(v) else v
    if isinstance(x, np.bool_):
        return bool(x)
    return x
