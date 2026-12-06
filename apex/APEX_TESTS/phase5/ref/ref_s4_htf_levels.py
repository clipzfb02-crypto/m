#!/usr/bin/env python3
"""ref_s4_htf_levels: Python reference for BUILD_PLAN S4 (M13 HTF requests): session-aggregated D/W/M (and intraday
HTF) bars as `run_pinets.mjs --agg session|grid` builds them, and the prior-period levels PDH/PDL, PWH/PWL, PMH/PML
plus the new-period flags as a chart bar sees them through `request.security(tf, [high[1], low[1], time[1]],
lookahead = barmerge.lookahead_on)` (ARCH §16.1 R4-R6; MATH F-26; ARCH §15 rules 2-3).

    $SP/apexvenv/bin/python -I ref_s4_htf_levels.py --data NQ_1h [--tf 60] [--symbol NQ] [--bars N] [--skip K]
           [--agg session|grid|pinets] [--params JSON] [--out out/ref_s4_htf_levels_NQ_1h.csv.gz] [--dump-htf]

INDEPENDENCE. Written from ARCH (§3.1 row 13, §15 rules 2-3, §16.1 incl. RT_pine P-11, §17.2), MATH F-26, DOL
spec T3 / AI-18, OFFLINE_TOOLCHAIN (R-1, R-12, R-13, H-9), the harness apex/validation/pine/run_pinets.mjs (read
in full) and the PineTS 0.13.1 sources it calls (npm source map: marketData/aggregation.ts, timeframe.ts,
marketData/types.ts localTimeToUTC, namespaces/request/methods/security.ts, request/utils/findSecContextIdx.ts).
apex/APEX_ULTIMATE.pine, its snapshots and indicators/dol_engine.pine were not read.

WHAT A CHART BAR SEES (the semantics this module reproduces)
1. HTF bars (`HtfProvider.full(tf)`, mirror of run_pinets.mjs LocalProvider._full). The only native series is the
   chart's own (--data at --tf). HTFs are aggregated from the finest native series that divides them; calendar TFs
   (W, M, nW, nM, nD) from the D bars:
   - agg "session" (default when syminfo.session is not 24x7; CME presets '1700-1600' America/Chicago): grouped by
     the exchange TRADING DATE: a bar whose local open time is >= the session start (17:00 CT) belongs to the next
     calendar date (Sunday 17:00 CT -> Monday). D = one trading date; W = the ISO week (Monday-based) of the trading
     date; M = its calendar month; nD = n consecutive trading dates counted from the first in the data; intraday
     (e.g. 240) = fixed buckets anchored at that trading date's session open (localTimeToUTC, mirrored with its
     offset-at-the-naive-instant rule). HTF openTime = first sub-bar's open; closeTime = last sub-bar's close.
   - agg "grid" (default for 24x7, e.g. BTC): PineTS's UTC calendar grid (timeframe.ts timeframeBarStart/End):
     intraday every N minutes from 00:00 UTC; D every N days from January 1; W every N weeks from the first Monday of
     the year (W = Monday 00:00 UTC); M every N months from January. openTime/closeTime are STAMPED with the grid
     start/end (a day with a late first bar still opens at 00:00 UTC). A day with no data has no D bar at all.
   - agg "pinets" (triage only; OFFLINE_TOOLCHAIN R-1): PineTS's own count/gap rule; W/M on the UTC grid unstamped.
   - Run-end rule (OFFLINE_TOOLCHAIN H-9 / R-12): the last HTF bar is partial when the data stops inside its period
     (end of file, or --bars); its closeTime is clamped to the last sub-bar's close in every mode, as on a realtime
     chart. With `[1]` + lookahead_on the partial bar's own values never reach a chart bar, but its `time[1]` does,
     so the new-period flag fires on the first chart bar of the partial period, and every value on bars < N equals
     the full run's (prefix invariance; tested).
   - --skip K: the chart starts at file row K but the HTFs are aggregated from rows [0, end) (run_pinets.mjs
     buildSeries `history`), so a level is defined from chart bar 0 when the history holds the previous period.
     A negative skip has no history (HTFs from the chart rows only), as in the harness.
2. The request (`security_shift1`, mirror of security.ts + findSecContextIdx with lookahead = true): chart bar j
   (open o_j) maps to the FIRST HTF bar i with openTime[i] <= o_j < closeTime[i]; the tuple is that bar's
   expression `[high[1], low[1], time[1]]` = HTF bar i-1's high, low, openTime; na when i <= 0 or no bar contains
   o_j. Docs: other_timeframes_and_data.md:245 ("lookahead_on ... new historical data at the START of each period")
   and :426 ("[1] + lookahead_on ... the only recommended method to avoid repainting"); MATH F-26 (KA = the first
   chart bar of HTF bar j+1). Same TF as the chart: PineTS's same-timeframe shortcut returns the chart's own
   high[1], low[1], time[1] (na on chart bar 0, also after --skip).
3. ARCH §16.1 validity rule (RT_pine P-11): R4-R6 are used only when the TF is strictly ABOVE the chart TF
   (timeframe.in_seconds, docs: M = 2628003 s; decided in seconds, so a chart TF spelled '1440' is EQUAL to 'D');
   EQUAL -> the chart's own high[1]/low[1] and time[1] (= the same-TF request);
   BELOW -> off: level na, flag 0, xOK = 0 (no candidate). Intraday charts (the S4 datasets) are always "above" for
   D/W/M.
4. New-period flag (ARCH §15 rule 3, MATH F-26): newX on chart bar j <=> t1X[j] != t1X[j-1] with Pine's comparison
   rule (type_system.md:907: any comparison with na is false), i.e. both non-na and different; chart bar 0 is never
   new. So the first chart bar of the data's second HTF period (where t1 goes na -> value) is NOT flagged
   (rule "docs", default). PineTS 0.13.1 agrees for `t1 != t1[1]`, `ta.change(t1) != 0` and the explicit
   `not na(t1) and not na(t1[1]) and t1 != t1[1]` (tests/fixtures/s4_htf_probe.pine). Alternatives for triage:
   "first" (na -> value counts as new) and "js" (raw JavaScript !=, na on either side counts).

WHERE ARCH AND THE EXPERIMENT CODE DIFFER (ARCH wins; implemented as ARCH)
- E3 (experiments/E3_dol_hypotheses/e3lib.py build_levels) makes a PD/PW level available at the CLOSE of the
  period's last bar (`avail` = b). ARCH §16.1 / DOL AI-18: the level appears on the FIRST chart bar of the next
  period (one bar later), so a trade-through on that first bar is never a recorded sweep. E3 also drops the first
  (partial) and the last (incomplete) period and any period spanning a > 80 h data hole; the request does not: the
  partial first period is a valid HTF bar (so PDH after the first data day is that partial day's high), and a
  period after a hole reads the last period that has data. E3's day key (ET wall clock + 6 h, i.e. 18:00 ET =
  17:00 CT) and its Monday week equal the session clock here (the test suite checks the high/low values on every
  complete period). E3 has no monthly level; E14 P6 checked new-period detection by consistency, not with a
  Python reference.
- R-1 (OFFLINE_TOOLCHAIN): PineTS's own aggregation mis-groups CME W/M; "session" is the harness default and the
  reference default. TradingView's own CME bar alignment (D at 17:00 CT, intraday buckets anchored at the session
  open) is UNVERIFIED offline; this reference reproduces the harness, which is what S4's behavioural gate compares.

OUTPUT (one row per chart bar; `time` = bar open, epoch ms UTC; na = NaN = empty cell)
  pdH pdL pdT newD pdOK idxD | pwH pwL pwT newW pwOK idxW | pmH pmL pmT newM pmOK idxM
  and for every extra TF X (default "240", plus "60" on charts below 60): h1_X l1_X t1_X new_X ok_X idx_X
  pdH/pdL = high[1]/low[1] of the D request (PDH/PDL), pdT = its time[1] (open of the prior D bar, epoch ms);
  newD = new-period flag (0/1); pdOK = ARCH validity flag (1 above or equal, 0 below); idxD = HTF bar index i the
  chart bar maps to (-1 none; diagnostic only, not a Pine output).

API (pure functions; Phase 6 SUT-R imports them)
  SYMBOL_PRESETS, symbol_info(sym), norm_tf, tf_seconds, tf_in_seconds, is_calendar_tf, parse_session,
  SessionClock(timezone, session).trading_date(ms) / .session_open(ms), local_time_to_utc,
  timeframe_bar_start / timeframe_bar_end (PineTS grid), Bars, bars_from_df,
  aggregate_session / aggregate_grid / aggregate_ratio, HtfProvider(chart, chart_tf, info, agg, history).full(tf),
  find_sec_context_idx, security_shift1(chart, chart_tf, provider, tf), tf_relation, new_period(t1, rule),
  htf_levels(chart_df, chart_tf, info, ...) -> (DataFrame, summary), compute(src, ...) (load + htf_levels).
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import json
import math
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore

__all__ = [
    "SYMBOL_PRESETS", "symbol_info", "norm_tf", "tf_seconds", "tf_in_seconds", "is_calendar_tf", "parse_session",
    "Session", "SessionClock", "local_time_to_utc", "timeframe_bar_start", "timeframe_bar_end", "Bars", "bars_from_df",
    "aggregate_session", "aggregate_grid", "aggregate_ratio", "HtfProvider", "find_sec_context_idx", "security_shift1",
    "tf_relation", "new_period", "htf_levels", "compute", "LEVEL_PREFIX", "main",
]

DAY_MS = 86_400_000
WEEK_MS = 7 * DAY_MS
REFERENCE = "ref_s4_htf_levels"
LEVEL_PREFIX = {"D": "pd", "W": "pw", "M": "pm"}          # ARCH §16.1 interface names pdH/pdL, pwH/pwL, pmH/pmL
LEVEL_FLAG = {"D": "newD", "W": "newW", "M": "newM"}       # ARCH S4 interfaces newD, newW, newM

# ---------------------------------------------------------------------------------------------------------------
# Symbol presets: the session/timezone/type fields of run_pinets.mjs SYMBOL_PRESETS (the harness's own caveat
# applies: they approximate TradingView and are NOT verified against it).
# ---------------------------------------------------------------------------------------------------------------
_CME = {"type": "futures", "timezone": "America/Chicago", "session": "1700-1600"}
SYMBOL_PRESETS: Dict[str, Dict[str, str]] = {
    "NQ": {**_CME, "tickerid": "CME_MINI:NQ1!"},
    "MNQ": {**_CME, "tickerid": "CME_MINI:MNQ1!"},
    "ES": {**_CME, "tickerid": "CME_MINI:ES1!"},
    "MES": {**_CME, "tickerid": "CME_MINI:MES1!"},
    "YM": {**_CME, "tickerid": "CBOT_MINI:YM1!"},
    "RTY": {**_CME, "tickerid": "CME_MINI:RTY1!"},
    "GC": {"type": "futures", "timezone": "America/New_York", "session": "1800-1700", "tickerid": "COMEX:GC1!"},
    "CL": {"type": "futures", "timezone": "America/New_York", "session": "1800-1700", "tickerid": "NYMEX:CL1!"},
    "BTC": {"type": "crypto", "timezone": "Etc/UTC", "session": "24x7", "tickerid": "BINANCE:BTCUSDT"},
    "EURUSD": {"type": "forex", "timezone": "America/New_York", "session": "1700-1700", "tickerid": "FX:EURUSD"},
}


def symbol_info(sym: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The run_pinets.mjs preset for --symbol `sym` (upper-cased), with optional field overrides (--symbol-info)."""
    k = str(sym).upper()
    if k not in SYMBOL_PRESETS:
        raise ValueError(f"unknown symbol {sym}; presets: {', '.join(SYMBOL_PRESETS)}")
    return {**SYMBOL_PRESETS[k], **(overrides or {})}


# ---------------------------------------------------------------------------------------------------------------
# Timeframes (run_pinets.mjs normTf / tfSeconds / isCalendarTf; Pine timeframe.in_seconds)
# ---------------------------------------------------------------------------------------------------------------
_HARNESS_SECONDS = {"1S": 1, "5S": 5, "10S": 10, "15S": 15, "30S": 30, "1": 60, "3": 180, "5": 300, "15": 900,
                    "30": 1800, "45": 2700, "60": 3600, "120": 7200, "180": 10800, "240": 14400,
                    "D": 86400, "W": 604800, "M": 2592000}     # pinets marketData/types.ts TIMEFRAME_SECONDS


def norm_tf(tf: Any) -> str:
    """run_pinets.mjs normTf: '60', '1h' -> '60'; '5m' -> '5' (lower-case m = minutes); 'D'/'1D' -> 'D'; '2W' -> '2W';
    'M' = months."""
    raw = str(tf).strip()
    if re.fullmatch(r"\d+", raw):
        return str(int(raw))
    m = re.fullmatch(r"(\d+)h", raw, re.I)
    if m:
        return str(int(m.group(1)) * 60)
    m = re.fullmatch(r"(\d+)m", raw)
    if m:
        return str(int(m.group(1)))
    m = re.fullmatch(r"(\d*)([SDWM])", raw, re.I)
    if m:
        n = 1 if m.group(1) == "" else int(m.group(1))
        u = m.group(2).upper()
        if u == "S":
            return f"{n}S"
        return u if n == 1 else f"{n}{u}"
    raise ValueError(f"unknown timeframe {tf}")


def tf_seconds(tf: Any) -> int:
    """run_pinets.mjs tfSeconds (the harness's duration: chart closeTime = open + tf_seconds*1000; sub-TF choice).
    Months are 30 days here (pinets TIMEFRAME_SECONDS), unlike Pine's timeframe.in_seconds."""
    s = norm_tf(tf)
    if s in _HARNESS_SECONDS:
        return _HARNESS_SECONDS[s]
    for pat, mul in ((r"(\d+)", 60), (r"(\d+)S", 1), (r"(\d+)D", 86400), (r"(\d+)W", 7 * 86400), (r"(\d+)M", 30 * 86400)):
        m = re.fullmatch(pat, s)
        if m:
            return int(m.group(1)) * mul
    raise ValueError(f"unknown timeframe {tf}")


def tf_in_seconds(tf: Any) -> int:
    """Pine `timeframe.in_seconds(tf)` (docs reference/timeframe.md:183: '1M' or more uses 2628003 s per month).
    Used for ARCH §16.1's above/equal/below relation (f_tfSafe compares TFs in seconds)."""
    s = norm_tf(tf)
    m = re.fullmatch(r"(\d*)([SDWM]?)", s)
    n = int(m.group(1)) if m.group(1) else 1
    return {"": 60, "S": 1, "D": 86400, "W": 604800, "M": 2628003}[m.group(2)] * n


def is_calendar_tf(tf: Any) -> bool:
    """run_pinets.mjs isCalendarTf: W, M, nW, nM and nD (digits required: plain 'D' is NOT calendar here)."""
    s = norm_tf(tf)
    return bool(re.search(r"[WM]$", s) or re.fullmatch(r"\d+D", s))


def tf_relation(tf: Any, chart_tf: Any) -> str:
    """ARCH §16.1 validity rule: 'above' (requested), 'equal' (the chart's own [1] values), 'below' (off)."""
    a, b = tf_in_seconds(tf), tf_in_seconds(chart_tf)
    return "above" if a > b else ("equal" if a == b else "below")


# ---------------------------------------------------------------------------------------------------------------
# Civil-date helpers (vectorised JavaScript Date UTC arithmetic)
# ---------------------------------------------------------------------------------------------------------------
def _days_from_civil(y: np.ndarray, m: np.ndarray, d: np.ndarray) -> np.ndarray:
    """Days since 1970-01-01 for proleptic Gregorian y-m-d (m may overflow 1..12, as JavaScript Date.UTC allows)."""
    y = np.asarray(y, dtype=np.int64)
    m = np.asarray(m, dtype=np.int64)
    d = np.asarray(d, dtype=np.int64)
    y = y + np.floor_divide(m - 1, 12)
    m = np.mod(m - 1, 12) + 1
    y = y - (m <= 2)
    era = np.floor_divide(y, 400)
    yoe = y - era * 400
    doy = (153 * (m + np.where(m > 2, -3, 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def _civil_from_days(z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    z = np.asarray(z, dtype=np.int64) + 719468
    era = np.floor_divide(z, 146097)
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + np.where(mp < 10, 3, -9)
    return y + (m <= 2), m, d


def _date_utc(y, m, d) -> np.ndarray:
    """JavaScript Date.UTC(y, m - 1, d) in ms (m is 1-based here)."""
    return _days_from_civil(y, m, d) * DAY_MS


def _utc_parts(ms: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(year, month 1-12, day, weekday 0=Sunday as getUTCDay) of epoch ms."""
    days = np.floor_divide(np.asarray(ms, dtype=np.int64), DAY_MS)
    y, m, d = _civil_from_days(days)
    return y, m, d, np.mod(days + 4, 7)


# ---------------------------------------------------------------------------------------------------------------
# Session clock (run_pinets.mjs parseSession / makeSessionClock)
# ---------------------------------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Session:
    start: int        # minutes after local midnight
    end: int
    overnight: bool   # start >= end ('1700-1600' and '1700-1700' are overnight)
    start_str: str    # 'HH:MM'


def parse_session(session: Optional[str]) -> Optional[Session]:
    """First range of a syminfo.session string ('1700-1600', '0930-1600:23456'); None for '' or '24x7'."""
    s = str(session or "").strip()
    if s in ("", "24x7"):
        return None
    m = re.match(r"(\d{2})(\d{2})-(\d{2})(\d{2})", s)
    if not m:
        return None
    start = int(m.group(1)) * 60 + int(m.group(2))
    end = int(m.group(3)) * 60 + int(m.group(4))
    return Session(start, end, start >= end, f"{m.group(1)}:{m.group(2)}")


def _local_fields(ms: np.ndarray, tz: str) -> Tuple[np.ndarray, ...]:
    """Local wall-clock (y, m, d, hh, mm) of epoch ms in IANA zone tz (the Intl.DateTimeFormat parts the harness uses)."""
    idx = pd.to_datetime(np.asarray(ms, dtype=np.int64), unit="ms", utc=True).tz_convert(tz)
    return (idx.year.to_numpy(np.int64), idx.month.to_numpy(np.int64), idx.day.to_numpy(np.int64),
            idx.hour.to_numpy(np.int64), idx.minute.to_numpy(np.int64))


def local_time_to_utc(y: int, m: int, d: int, hh: int, mm: int, tz: str) -> int:
    """pinets marketData/types.ts localTimeToUTC, mirrored: naive = Date.UTC(y, m-1, d, hh, mm); offset = the zone's
    wall clock at the instant `naive` (to the minute) minus naive; result = naive - offset. (The offset is taken at the
    naive instant, not at the result; exact for CME's 17:00/18:00 opens, which are far from the 02:00 DST switches.)"""
    naive = int(_days_from_civil(np.int64(y), np.int64(m), np.int64(d))) * DAY_MS + (hh * 60 + mm) * 60_000
    if ZoneInfo is None:  # pragma: no cover
        raise RuntimeError("zoneinfo is required")
    loc = _dt.datetime.fromtimestamp(naive / 1000, tz=ZoneInfo(tz))
    as_utc = int(_days_from_civil(np.int64(loc.year), np.int64(loc.month), np.int64(loc.day))) * DAY_MS \
        + (loc.hour * 60 + loc.minute) * 60_000
    return naive - (as_utc - naive)


class SessionClock:
    """run_pinets.mjs makeSessionClock: trading date (UTC-midnight ms of the exchange date) and session open."""

    def __init__(self, timezone: str, session: str):
        sess = parse_session(session)
        if sess is None:
            raise ValueError(f"no session clock for session {session!r} (24x7 uses the grid)")
        self.tz = timezone or "UTC"
        self.sess = sess
        self._open_cache: Dict[int, int] = {}

    @classmethod
    def for_symbol(cls, info: Dict[str, Any]) -> Optional["SessionClock"]:
        return cls(info.get("timezone") or "UTC", info["session"]) if parse_session(info.get("session")) else None

    def trading_date(self, ms: Any) -> np.ndarray:
        """Date.UTC(local y, m, d) + 1 day when the session is overnight and local hh:mm >= the session start."""
        y, m, d, hh, mi = _local_fields(np.atleast_1d(ms), self.tz)
        td = _date_utc(y, m, d)
        if self.sess.overnight:
            td = td + np.where(hh * 60 + mi >= self.sess.start, DAY_MS, 0)
        return td.astype(np.int64)

    def session_open(self, ms: Any) -> np.ndarray:
        """localTimeToUTC(date of (td - 1 day if overnight else td), session start, tz), cached per trading date."""
        td = self.trading_date(ms)
        out = np.empty(len(td), dtype=np.int64)
        uniq, inv = np.unique(td, return_inverse=True)
        vals = np.empty(len(uniq), dtype=np.int64)
        hh, mm = (int(x) for x in self.sess.start_str.split(":"))
        for k, t in enumerate(uniq):
            t = int(t)
            o = self._open_cache.get(t)
            if o is None:
                base = t - DAY_MS if self.sess.overnight else t
                y, mo, d = (int(v) for v in _civil_from_days(np.int64(base // DAY_MS)))
                o = local_time_to_utc(y, mo, d, hh, mm, self.tz)
                self._open_cache[t] = o
            vals[k] = o
        out[:] = vals[inv]
        return out


# ---------------------------------------------------------------------------------------------------------------
# PineTS grid (timeframe.ts timeframeBarStart / timeframeBarEnd)
# ---------------------------------------------------------------------------------------------------------------
def _parse_pinets_tf(tf: str) -> Tuple[str, int]:
    s = norm_tf(tf)
    m = re.fullmatch(r"(\d*)([SDWM]?)", s)
    return m.group(2), (int(m.group(1)) if m.group(1) else 1)


def _first_monday_of_year(year: np.ndarray) -> np.ndarray:
    jan1 = _date_utc(year, 1, 1)
    wd = np.mod(jan1 // DAY_MS + 4, 7)
    return jan1 + np.mod(8 - wd, 7) * DAY_MS


def _pinets_tf_seconds(unit: str, n: int) -> int:
    return n * {"S": 1, "": 60, "D": 86400, "W": 604800, "M": 2628003}[unit]


def timeframe_bar_start(ms: Any, tf: str) -> np.ndarray:
    """PineTS timeframeBarStart: open of the `tf` bar containing ms on the UTC calendar grid."""
    unit, n = _parse_pinets_tf(tf)
    t = np.asarray(ms, dtype=np.int64)
    y, mo, _, wd = _utc_parts(t)
    if unit in ("", "S"):
        step = _pinets_tf_seconds(unit, n) * 1000
        day0 = np.floor_divide(t, DAY_MS) * DAY_MS
        return day0 + np.floor_divide(t - day0, step) * step
    if unit == "D":
        y0 = _date_utc(y, 1, 1)
        day = np.floor_divide(t - y0, DAY_MS)
        return y0 + np.floor_divide(day, n) * n * DAY_MS
    if unit == "W":
        day0 = np.floor_divide(t, DAY_MS) * DAY_MS
        monday = day0 - np.mod(wd + 6, 7) * DAY_MS
        my, _, _, _ = _utc_parts(monday)
        fm = _first_monday_of_year(my)
        week = np.floor((monday - fm) / WEEK_MS + 0.5).astype(np.int64)   # Math.round (exact integers here)
        return fm + np.floor_divide(week, n) * n * WEEK_MS
    if unit == "M":
        return _date_utc(y, np.floor_divide(mo - 1, n) * n + 1, 1)
    raise ValueError(tf)


def timeframe_bar_end(start: Any, tf: str) -> np.ndarray:
    """PineTS timeframeBarEnd: close of the grid bar opening at `start` (bars before a calendar restart are shorter)."""
    unit, n = _parse_pinets_tf(tf)
    s = np.asarray(start, dtype=np.int64)
    y, mo, _, _ = _utc_parts(s)
    if unit in ("", "S"):
        day_end = (np.floor_divide(s, DAY_MS) + 1) * DAY_MS
        return np.minimum(s + _pinets_tf_seconds(unit, n) * 1000, day_end)
    if unit == "D":
        return np.minimum(s + n * DAY_MS, _date_utc(y + 1, 1, 1))
    if unit == "W":
        return np.minimum(s + n * WEEK_MS, _first_monday_of_year(y + 1))
    if unit == "M":
        return np.minimum(_date_utc(y, mo + n, 1), _date_utc(y + 1, 1, 1))
    raise ValueError(tf)


# ---------------------------------------------------------------------------------------------------------------
# Bars and aggregation
# ---------------------------------------------------------------------------------------------------------------
@dataclasses.dataclass
class Bars:
    """A candle series as the harness holds it (Kline): epoch-ms open/close times and float64 OHLCV."""
    open_time: np.ndarray
    close_time: np.ndarray
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray

    def __len__(self) -> int:
        return len(self.open_time)

    def take(self, sl: slice) -> "Bars":
        return Bars(*(getattr(self, f.name)[sl] for f in dataclasses.fields(self)))

    @staticmethod
    def empty() -> "Bars":
        z = np.zeros(0, dtype=np.float64)
        return Bars(np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), z, z, z, z, z)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame({"open_time": self.open_time, "close_time": self.close_time, "open": self.open,
                             "high": self.high, "low": self.low, "close": self.close, "volume": self.volume})


def bars_from_df(df: pd.DataFrame, tf: Any) -> Bars:
    """Chart candles from a refcommon.load() frame: closeTime = openTime + tf_seconds*1000 (run_pinets.mjs loadCandles
    for CSV files; a JSON file's explicit closeTime is not mirrored)."""
    t = df["time"].to_numpy(np.int64)
    dur = tf_seconds(tf) * 1000
    f = lambda c: np.ascontiguousarray(df[c].to_numpy(np.float64))  # noqa: E731
    return Bars(t.copy(), t + dur, f("open"), f("high"), f("low"), f("close"), f("volume"))


def _run_starts(keys: np.ndarray) -> np.ndarray:
    """Start index of every run of equal consecutive keys (the harness groups CONSECUTIVE candles: `kk !== key`)."""
    k = np.asarray(keys)
    if len(k) == 0:
        return np.zeros(0, dtype=np.int64)
    return np.r_[0, np.nonzero(k[1:] != k[:-1])[0] + 1].astype(np.int64)


def _merge(sub: Bars, starts: np.ndarray, volume_rule: str) -> Bars:
    """mergeGroup: open = first open, close = last close, openTime/closeTime of the first/last sub-bar,
    high = first.high then `c.high > high` (JavaScript: a NaN high never wins and a NaN first high stays NaN), same
    for low. volume_rule 'session' = sum of finite volumes, NaN if none (run_pinets.mjs mergeGroup); 'pinets' = plain
    sum, NaN propagates (aggregation.ts _mergeGroup)."""
    if len(sub) == 0:
        return Bars.empty()
    ends = np.r_[starts[1:] - 1, len(sub) - 1]
    hi = np.fmax.reduceat(sub.high, starts)
    lo = np.fmin.reduceat(sub.low, starts)
    hi = np.where(np.isnan(sub.high[starts]), np.nan, hi)
    lo = np.where(np.isnan(sub.low[starts]), np.nan, lo)
    if volume_rule == "session":
        fin = np.isfinite(sub.volume)
        vs = np.add.reduceat(np.where(fin, sub.volume, 0.0), starts)
        anyv = np.add.reduceat(fin.astype(np.int64), starts) > 0
        vol = np.where(anyv, vs, np.nan)
    else:
        vol = np.add.reduceat(sub.volume, starts)
    return Bars(sub.open_time[starts].copy(), sub.close_time[ends].copy(), sub.open[starts].copy(), hi, lo,
                sub.close[ends].copy(), vol)


def aggregate_session(sub: Bars, tf: Any, clock: SessionClock) -> Optional[Bars]:
    """run_pinets.mjs aggregateBySession: group by the session clock; None for TFs it does not handle (seconds)."""
    k = norm_tf(tf)
    if len(sub) == 0:
        return Bars.empty()
    ot = sub.open_time
    if k == "D":
        keys = clock.trading_date(ot)
    elif re.fullmatch(r"\d+D", k):
        n = int(k[:-1])
        td = clock.trading_date(ot)
        idx = np.cumsum(np.r_[True, td[1:] != td[:-1]]) - 1        # trading-date counter from the first in the data
        keys = np.floor_divide(idx, n)
    elif k == "W" or re.fullmatch(r"\d+W", k):
        n = 1 if k == "W" else int(k[:-1])
        td = clock.trading_date(ot)
        monday = td - np.mod(np.floor_divide(td, DAY_MS) + 4 + 6, 7) * DAY_MS   # isoWeekMonday
        keys = np.floor_divide(monday, WEEK_MS * n)
    elif k == "M" or re.fullmatch(r"\d+M", k):
        n = 1 if k == "M" else int(k[:-1])
        y, m, _, _ = _utc_parts(clock.trading_date(ot))
        keys = np.floor_divide(y * 12 + (m - 1), n)
    elif re.fullmatch(r"\d+", k):
        step = int(k) * 60_000
        so = clock.session_open(ot)
        keys = so + np.floor_divide(ot - so, step) * step
    else:
        return None
    return _merge(sub, _run_starts(keys), "session")


def aggregate_grid(sub: Bars, tf: Any, stamp: bool = True) -> Bars:
    """PineTS aggregation.ts _aggregateByGrid: group by timeframeBarStart(openTime); with `stamp` (calendarGrid) the
    bar's openTime/closeTime become the grid start/end."""
    if len(sub) == 0:
        return Bars.empty()
    start = timeframe_bar_start(sub.open_time, norm_tf(tf))
    starts = _run_starts(start)
    out = _merge(sub, starts, "pinets")
    if stamp:
        out.open_time = start[starts].astype(np.int64)
        out.close_time = timeframe_bar_end(out.open_time, norm_tf(tf)).astype(np.int64)
    return out


def aggregate_ratio(sub: Bars, ratio: float) -> Bars:
    """PineTS aggregation.ts _aggregateByRatio ('pinets' mode, R-1; triage only): a new group when the current one
    holds `ratio` bars or the gap to the next open exceeds 1.5x the smallest positive gap among the first 20 pairs."""
    n = len(sub)
    if n == 0:
        return Bars.empty()
    ot = sub.open_time
    gaps = np.diff(ot[: min(n, 21)])
    pos = gaps[gaps > 0]
    expected = int(pos.min()) if len(pos) else 0
    max_gap = expected * 1.5 if expected > 0 else 0
    starts = [0]
    size = 1
    for i in range(1, n):
        brk = max_gap > 0 and (ot[i] - ot[i - 1]) > max_gap
        if brk or size >= ratio:
            starts.append(i)
            size = 0
        size += 1
    return _merge(sub, np.asarray(starts, dtype=np.int64), "pinets")


def _pinets_aggregate(sub: Bars, tf: str, sub_tf: str, calendar_grid: bool) -> Bars:
    """PineTS aggregateCandles: grid when calendarGrid or the target is W/M/nD (grid-only), else ratio."""
    unit, n = _parse_pinets_tf(tf)
    grid_only = unit in ("W", "M") or (unit == "D" and n != 1)
    if calendar_grid or grid_only:
        return aggregate_grid(sub, tf, stamp=calendar_grid)
    su, sn = _parse_pinets_tf(sub_tf)
    return aggregate_ratio(sub, _pinets_tf_seconds(unit, n) / _pinets_tf_seconds(su, sn))


class HtfProvider:
    """run_pinets.mjs LocalProvider for one native series (the chart) plus its uncut-at-start history.

    chart    the chart candles (rows [skip, end) of the file)
    history  rows [0, end) when --skip > 0 (buildSeries), else None; used ONLY to aggregate HTFs
    agg      'session' | 'grid' | 'pinets'; default 'session' when the symbol has a session clock, else 'grid'
             ('session' without a clock falls back to 'grid', as the harness does)
    """

    def __init__(self, chart: Bars, chart_tf: Any, info: Dict[str, Any], agg: Optional[str] = None,
                 history: Optional[Bars] = None):
        self.chart_tf = norm_tf(chart_tf)
        self.series: Dict[str, Bars] = {self.chart_tf: chart}
        self.history: Dict[str, Bars] = {self.chart_tf: history} if history is not None else {}
        self.info = dict(info)
        self.clock = SessionClock.for_symbol(info)
        a = agg or ("session" if self.clock else "grid")
        if a not in ("session", "grid", "pinets"):
            raise ValueError(f"agg must be session, grid or pinets (got {a})")
        if a == "session" and self.clock is None:
            a = "grid"
        self.agg = a
        self.missing: List[str] = []
        self.clamped: Dict[str, bool] = {}
        self._cache: Dict[str, Bars] = {}

    def pick_sub(self, tf: str) -> Optional[str]:
        """LocalProvider._pickSub: calendar TFs from 'D' (native) or 'D*' (aggregate D first); else the largest
        native TF that divides the target."""
        t = tf_seconds(tf)
        natives = [(k, tf_seconds(k)) for k in self.series if tf_seconds(k) < t]
        if is_calendar_tf(tf):
            return "D" if any(k == "D" for k, _ in natives) else "D*"
        div = sorted([(k, s) for k, s in natives if t % s == 0], key=lambda ks: -ks[1])
        return div[0][0] if div else None

    def full(self, tf: Any) -> Bars:
        """LocalProvider._full: the native series, else the cached aggregate, with the H-9 run-end clamp."""
        k = norm_tf(tf)
        if k in self.series:
            return self.series[k]
        if k in self._cache:
            return self._cache[k]
        sub = self.pick_sub(k)
        sub_data = None
        if sub == "D*":
            sub_data = self.full("D")
            sub = "D" if len(sub_data) else None
        elif sub is not None:
            sub_data = self.history[sub] if sub in self.history else self.full(sub)
        if sub is None:
            self.missing.append(k)
            self._cache[k] = Bars.empty()
            return self._cache[k]
        out = None
        if self.agg == "session":
            out = aggregate_session(sub_data, k, self.clock)
        if out is None:
            out = _pinets_aggregate(sub_data, k, sub, calendar_grid=self.agg == "grid")
        clamped = False
        if len(out) and len(sub_data):
            last_close, last_open = int(sub_data.close_time[-1]), int(sub_data.open_time[-1])
            if out.close_time[-1] > last_close and out.open_time[-1] <= last_open:      # H-9
                out.close_time = out.close_time.copy()
                out.close_time[-1] = last_close
                clamped = True
        self.clamped[k] = clamped
        self._cache[k] = out
        return out


# ---------------------------------------------------------------------------------------------------------------
# The request
# ---------------------------------------------------------------------------------------------------------------
def find_sec_context_idx(my_open: Any, my_close: Any, open_t: np.ndarray, close_t: np.ndarray,
                         lookahead: bool = True, is_realtime: bool = False) -> np.ndarray:
    """PineTS findSecContextIdx, vectorised: the FIRST HTF bar i with open[i] <= my_open < close[i]; -1 if none.
    lookahead_off (lookahead False) returns i when my_close >= close[i] (the HTF bar is complete), else i-1; on a
    realtime bar i. Exact when open/close are non-decreasing (always true for the harness's aggregates); otherwise
    an exact scalar loop is used."""
    mo = np.atleast_1d(np.asarray(my_open, dtype=np.int64))
    mc = np.atleast_1d(np.asarray(my_close, dtype=np.int64))
    o = np.asarray(open_t, dtype=np.int64)
    c = np.asarray(close_t, dtype=np.int64)
    if len(o) == 0:
        return np.full(len(mo), -1, dtype=np.int64)
    if np.all(np.diff(o) >= 0) and np.all(np.diff(c) >= 0):
        k = np.searchsorted(o, mo, side="right")        # bars with open <= my_open are [0, k)
        i = np.searchsorted(c, mo, side="right")        # first bar with close > my_open
        idx = np.where(i < k, i, -1).astype(np.int64)
    else:  # pragma: no cover - defensive exact path
        idx = np.full(len(mo), -1, dtype=np.int64)
        for j, t in enumerate(mo):
            hit = np.nonzero((o <= t) & (t < c))[0]
            idx[j] = hit[0] if len(hit) else -1
    if not lookahead and not is_realtime:
        ok = idx >= 0
        safe = np.where(ok, idx, 0)
        idx = np.where(ok, np.where(mc >= c[safe], idx, idx - 1), -1)
    return idx


def security_shift1(chart: Bars, chart_tf: Any, provider: HtfProvider, tf: Any) -> Dict[str, np.ndarray]:
    """`request.security(sym, tf, [high[1], low[1], time[1]], lookahead = barmerge.lookahead_on)` per chart bar:
    {'h1', 'l1', 't1' (float64, na = NaN; t1 = epoch ms), 'idx' (int64 HTF bar index, -1 none)}.
    Same TF (formatTimeframe equality) -> the chart's own high[1], low[1], time[1] (security.ts shortcut).
    A TF below the chart is not modelled (ARCH turns it off; see tf_relation)."""
    k, ck = norm_tf(tf), norm_tf(chart_tf)
    n = len(chart)
    if k == ck:
        return {"h1": rc.shift(chart.high), "l1": rc.shift(chart.low), "t1": rc.shift(chart.open_time.astype(np.float64)),
                "idx": np.arange(n, dtype=np.int64)}
    if tf_in_seconds(k) < tf_in_seconds(ck):
        raise ValueError("lower-timeframe requests are not modelled (ARCH §16.1: a TF below the chart is off)")
    htf = provider.full(k)
    idx = find_sec_context_idx(chart.open_time, chart.close_time, htf.open_time, htf.close_time, lookahead=True)
    prev = idx - 1
    ok = prev >= 0                                       # idx <= 0 or -1: the expression's [1] is na
    p = np.where(ok, prev, 0)
    pick = (lambda a: np.where(ok, a[p], np.nan)) if len(htf) else (lambda a: np.full(n, np.nan))
    return {"h1": pick(htf.high), "l1": pick(htf.low), "t1": pick(htf.open_time.astype(np.float64)), "idx": idx}


def new_period(t1: Any, rule: str = "docs") -> np.ndarray:
    """New HTF period flag from the request's own time[1] (ARCH §15 rule 3; MATH F-26), as bool per chart bar.
    'docs'  (default) Pine: t1 != t1[1] is false when either side is na (type_system.md:907); bar 0 is never new.
            Equal to `ta.change(t1) != 0` and to `not na(t1) and not na(t1[1]) and t1 != t1[1]`.
    'first' na -> value also counts (the data's first HTF transition is flagged).
    'js'    raw JavaScript != (NaN on either side counts as different), for triage of a runtime that ignores the
            docs rule (PineTS 0.13.1 does NOT do this; see the probe test)."""
    t = np.asarray(t1, dtype=np.float64)
    prev = rc.shift(t)
    if rule == "docs":
        return rc.cmp9(t, "!=", prev)
    if rule == "first":
        return (~np.isnan(t)) & (np.isnan(prev) | (t != prev)) & (np.arange(len(t)) > 0)
    if rule == "js":
        with np.errstate(invalid="ignore"):
            return np.asarray(t != prev, dtype=bool)
    raise ValueError(f"unknown new-period rule {rule!r}")


def _col_names(tf: str) -> Dict[str, str]:
    k = norm_tf(tf)
    if k in LEVEL_PREFIX:
        p = LEVEL_PREFIX[k]
        return {"h": p + "H", "l": p + "L", "t": p + "T", "new": LEVEL_FLAG[k], "ok": p + "OK", "idx": "idx" + k}
    return {"h": f"h1_{k}", "l": f"l1_{k}", "t": f"t1_{k}", "new": f"new_{k}", "ok": f"ok_{k}", "idx": f"idx_{k}"}


def default_extra_tfs(chart_tf: Any) -> List[str]:
    """'240' always (the S4 card's intraday new-period check); '60' too on charts below 60 (the EXE row of Day
    Trading on 5m)."""
    out = ["240"]
    if tf_in_seconds(chart_tf) < 3600:
        out.append("60")
    return out


def htf_levels(chart_df: pd.DataFrame, chart_tf: Any, info: Dict[str, Any], *, agg: Optional[str] = None,
               history_df: Optional[pd.DataFrame] = None, level_tfs: Sequence[str] = ("D", "W", "M"),
               extra_tfs: Optional[Sequence[str]] = None, new_rule: str = "docs") -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Per-chart-bar prior-period levels and flags (see the module docstring for the semantics and columns).

    chart_df    refcommon.load() frame of the chart bars (rows [skip, end))
    history_df  rows [0, end) when skip > 0 (else None): the HTF aggregation input, as run_pinets.mjs buildSeries
    Returns (DataFrame with `time` + the columns, summary dict)."""
    ck = norm_tf(chart_tf)
    chart = bars_from_df(chart_df, ck)
    hist = bars_from_df(history_df, ck) if history_df is not None else None
    prov = HtfProvider(chart, ck, info, agg=agg, history=hist)
    tfs = [norm_tf(t) for t in level_tfs] + [norm_tf(t) for t in (default_extra_tfs(ck) if extra_tfs is None else extra_tfs)]
    seen: List[str] = []
    for t in tfs:
        if t not in seen:
            seen.append(t)
    out = pd.DataFrame({"time": chart.open_time.copy()})
    n = len(chart)
    summary: Dict[str, Any] = {"chart_tf": ck, "agg": prov.agg, "rows": n, "new_rule": new_rule,
                               "first_time_iso": _iso(chart.open_time[0]), "last_time_iso": _iso(chart.open_time[-1]),
                               "tfs": {}}
    for t in seen:
        names = _col_names(t)
        rel = tf_relation(t, ck)
        if rel == "below":
            r = {"h1": np.full(n, np.nan), "l1": np.full(n, np.nan), "t1": np.full(n, np.nan),
                 "idx": np.full(n, -1, dtype=np.int64)}
            flag = np.zeros(n, dtype=bool)
        elif rel == "equal":
            # ARCH §16.1: EQUAL -> the chart's own high[1]/low[1] (+ time[1] for the flag), decided in seconds as the
            # Pine validity flag is, so a spelling such as '1440' vs 'D' cannot reach the provider (verifier fix;
            # identical to security_shift1's same-TF shortcut whenever the spellings agree)
            r = {"h1": rc.shift(chart.high), "l1": rc.shift(chart.low),
                 "t1": rc.shift(chart.open_time.astype(np.float64)), "idx": np.arange(n, dtype=np.int64)}
            flag = new_period(r["t1"], new_rule)
        else:
            r = security_shift1(chart, ck, prov, t)
            flag = new_period(r["t1"], new_rule)
        out[names["h"]] = r["h1"]
        out[names["l"]] = r["l1"]
        out[names["t"]] = r["t1"]
        out[names["new"]] = flag.astype(np.int8)
        out[names["ok"]] = np.int8(0 if rel == "below" else 1)
        out[names["idx"]] = r["idx"]
        nn = ~np.isnan(r["h1"])
        s: Dict[str, Any] = {"relation": rel, "columns": names}
        if rel == "above":
            htf = prov.full(t)
            s.update({"htf_bars": int(len(htf)), "missing": t in prov.missing, "last_bar_clamped": prov.clamped.get(t),
                      "first_htf_open_iso": _iso(htf.open_time[0]) if len(htf) else None,
                      "last_htf_open_iso": _iso(htf.open_time[-1]) if len(htf) else None})
        first = int(np.argmax(nn)) if nn.any() else None
        s.update({"non_na": int(nn.sum()), "first_non_na_bar": first,
                  # na bars after the first defined one: 0 means a "last valid tuple" hold changes nothing
                  "na_after_first": int((~nn[first:]).sum()) if first is not None else 0,
                  "new_periods": int(flag.sum()),
                  "distinct_levels": int(len(np.unique(r["t1"][~np.isnan(r["t1"])]))),
                  "high_min": _num(np.nanmin(r["h1"])) if nn.any() else None,
                  "high_max": _num(np.nanmax(r["h1"])) if nn.any() else None,
                  "low_min": _num(np.nanmin(r["l1"])) if nn.any() else None,
                  "low_max": _num(np.nanmax(r["l1"])) if nn.any() else None,
                  "unmapped_bars": int((r["idx"] < 0).sum()) if rel == "above" else 0})
        summary["tfs"][t] = s
    summary["missing_timeframes"] = list(prov.missing)
    summary["warmup_note"] = ("no warm-up: na where the request is na (before the second HTF period of the aggregation "
                              "input); compare every bar")
    return out, summary


def _num(x: float) -> float:
    return float(x)


def _iso(ms: Any) -> str:
    return _dt.datetime.fromtimestamp(int(ms) / 1000, tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------------------------------------------
# Load + compute (the CLI's library form)
# ---------------------------------------------------------------------------------------------------------------
_DATA_ID = re.compile(r"^([A-Za-z0-9]+?)_(\d+[mhDWM]|\d+|[DWM])(?:\.csv(?:\.gz)?)?$")


def infer_symbol_tf(src: Any) -> Tuple[Optional[str], Optional[str]]:
    """'NQ_1h' / '.../NQ_1h.csv.gz' -> ('NQ', '60'); unknown forms -> (None, None)."""
    if isinstance(src, (tuple, list)):
        return str(src[0]).upper(), norm_tf(src[1])
    m = _DATA_ID.match(os.path.basename(str(src)))
    if not m:
        return None, None
    try:
        return m.group(1).upper(), norm_tf(m.group(2))
    except ValueError:
        return m.group(1).upper(), None


def compute(src: Any, chart_tf: Optional[Any] = None, symbol: Optional[str] = None, bars: Optional[int] = None,
            skip: Optional[int] = None, *, agg: Optional[str] = None, level_tfs: Sequence[str] = ("D", "W", "M"),
            extra_tfs: Optional[Sequence[str]] = None, new_rule: str = "docs", info_overrides: Optional[Dict] = None,
            data_dir: Optional[str] = None) -> Tuple[pd.DataFrame, Dict[str, Any], pd.DataFrame]:
    """Load the bars run_pinets.mjs feeds for (--data src --bars --skip) and compute htf_levels.
    Returns (output frame, summary, chart frame with attrs['input'])."""
    s_sym, s_tf = infer_symbol_tf(src)
    ck = norm_tf(chart_tf) if chart_tf is not None else s_tf
    sym = (symbol or s_sym or "NQ").upper()
    if ck is None:
        raise ValueError("--tf is required when it cannot be inferred from the data id")
    info = symbol_info(sym, info_overrides)
    chart_df = rc.load(src, bars=bars, skip=skip, data_dir=data_dir)
    k = 0 if skip is None else int(skip)
    history_df = rc.load(src, bars=bars, skip=None, data_dir=data_dir) if k > 0 else None
    out, summary = htf_levels(chart_df, ck, info, agg=agg, history_df=history_df, level_tfs=level_tfs,
                              extra_tfs=extra_tfs, new_rule=new_rule)
    summary.update({"symbol": sym, "tickerid": info.get("tickerid"), "session": info.get("session"),
                    "timezone": info.get("timezone"),
                    "history_rows": int(len(history_df)) if history_df is not None else int(len(chart_df)),
                    "input_sha256": chart_df.attrs["input"]["sha256"]})
    return out, summary, chart_df


def _default_out(src: Any, sym: str, tf: str, bars: Optional[int], skip: Optional[int]) -> str:
    """out/ref_s4_htf_levels_<data id>[_bN][_sK].csv.gz (data id = 'NQ_1h' for NQ_1h / .../NQ_1h.csv.gz, else
    <SYM>_<TF>), the naming of the other Phase 5 references."""
    base = os.path.basename(str(src)) if not isinstance(src, (tuple, list)) else f"{src[0]}_{src[1]}"
    base = re.sub(r"\.csv(\.gz)?$", "", base)
    stem = base if _DATA_ID.match(base) else f"{sym}_{tf}"
    name = f"{REFERENCE}_{stem}"
    if bars:
        name += f"_b{bars}"
    if skip:
        name += f"_s{skip}"
    return os.path.join(HERE, "out", name + ".csv.gz")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path, as run_pinets.mjs --data")
    ap.add_argument("--tf", help="chart timeframe as run_pinets.mjs --tf (default: from the data id)")
    ap.add_argument("--symbol", help="run_pinets.mjs preset (default: from the data id)")
    ap.add_argument("--bars", type=int, help="END row index, as run_pinets.mjs --bars (0 = all)")
    ap.add_argument("--skip", type=int, help="drop the first K rows, as run_pinets.mjs --skip")
    ap.add_argument("--agg", choices=["session", "grid", "pinets"], help="as run_pinets.mjs --agg (default by session)")
    ap.add_argument("--params", default="{}",
                    help='JSON: {"level_tfs": ["D","W","M"], "extra_tfs": ["240"], "new_rule": "docs|first|js", '
                         '"agg": ..., "symbol_info": {...}}')
    ap.add_argument("--out", help="output .csv.gz (default out/ref_s4_htf_levels_<data id>[_bN][_sK].csv.gz)")
    ap.add_argument("--dump-htf", action="store_true", help="also write the HTF bars (<out stem>.htf_<TF>.csv.gz)")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    params = json.loads(open(a.params).read() if os.path.isfile(a.params) else a.params)
    unknown = set(params) - {"level_tfs", "extra_tfs", "new_rule", "agg", "symbol_info"}
    if unknown:
        ap.error(f"unknown --params keys: {sorted(unknown)}")
    agg = a.agg or params.get("agg")
    out, summary, chart_df = compute(a.data, a.tf, a.symbol, a.bars, a.skip, agg=agg,
                                     level_tfs=params.get("level_tfs", ("D", "W", "M")),
                                     extra_tfs=params.get("extra_tfs"), new_rule=params.get("new_rule", "docs"),
                                     info_overrides=params.get("symbol_info"))
    path = a.out or _default_out(a.data, summary["symbol"], summary["chart_tf"], a.bars, a.skip)
    exact = [c for c in out.columns if c != "time"]
    meta = {
        "input": chart_df.attrs["input"],
        "reference": REFERENCE,
        "step": "S4",
        "params": {"chart_tf": summary["chart_tf"], "symbol": summary["symbol"], "agg": summary["agg"],
                   "level_tfs": list(params.get("level_tfs", ("D", "W", "M"))),
                   "extra_tfs": params.get("extra_tfs"), "new_rule": params.get("new_rule", "docs"),
                   "bars": a.bars, "skip": a.skip, "symbol_info": symbol_info(summary["symbol"], params.get("symbol_info"))},
        "formulas": ["ARCH §16.1 R4-R6 [high[1], low[1], time[1]] lookahead_on + validity flag (RT_pine P-11)",
                     "ARCH §15 rules 2-3; MATH F-26 (KA = first chart bar of the next HTF bar)",
                     "run_pinets.mjs --agg session|grid (aggregateBySession / PineTS _aggregateByGrid) + H-9 clamp",
                     "PineTS findSecContextIdx(lookahead=true)"],
        "exact_columns": exact,
        "warmup": {c: 0 for c in exact},
        "summary": summary,
    }
    if a.dump_htf:   # written before the sidecar so that meta["htf_dumps"] is recorded in it (verifier fix)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        prov_out = {}
        ck = summary["chart_tf"]
        chart = bars_from_df(chart_df, ck)
        k = 0 if a.skip is None else int(a.skip)
        hist = bars_from_df(rc.load(a.data, bars=a.bars, skip=None), ck) if k > 0 else None
        prov = HtfProvider(chart, ck, symbol_info(summary["symbol"], params.get("symbol_info")), agg=summary["agg"],
                           history=hist)
        for t, s in summary["tfs"].items():
            if s["relation"] == "above":
                f = prov.full(t).to_frame()
                p = path.replace(".csv.gz", f".htf_{t}.csv.gz")
                f.to_csv(p, index=False, compression={"method": "gzip", "mtime": 0}, lineterminator="\n", na_rep="")
                prov_out[t] = p
        meta["htf_dumps"] = prov_out
    rc.write_outputs(out, path, meta)
    if not a.quiet:
        print(f"wrote {path} ({len(out)} rows; input sha256 {summary['input_sha256'][:16]}...; agg {summary['agg']})")
        for t, s in summary["tfs"].items():
            print(f"  {t:>4} {s['relation']:5} htf_bars={s.get('htf_bars', '-')} non_na={s['non_na']} "
                  f"first_non_na_bar={s['first_non_na_bar']} na_after_first={s['na_after_first']} new_periods={s['new_periods']} "
                  f"distinct={s['distinct_levels']} unmapped={s['unmapped_bars']}")
        if summary["missing_timeframes"]:
            print(f"  MISSING timeframes: {summary['missing_timeframes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
