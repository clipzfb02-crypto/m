#!/usr/bin/env python3
"""ref_s6_sessions: Python reference for BUILD_PLAN S6 (M12 Sessions, M14 Events): home-zone session highs and lows
with their EXACT/APPROX flag and finalisation bar, the bar-open session membership (the DST check), the 30-minute
slot index, THIN_WINDOW, the scheduled-break calendar with the bar offsets k_j of the breaks in (t, t + H], the
observed-gap check of that calendar, and the manual event list with evDecision / evEntry1 / evEntry2 / evInH and the
list state.

    $SP/apexvenv/bin/python -I ref_s6_sessions.py --data NQ_1h [--tf 60] [--symbol NQ] [--bars N] [--skip K]
           [--ltf NQ_5m] [--truth NQ_1m] [--events FILE] [--params JSON] [--out out/ref_s6_sessions_NQ_1h.csv.gz]
           [--check-pinets PINETS_OUT.json [--k1-title brkK1]]      (usage card: ref_s6_sessions.md)

INDEPENDENCE. Written from ARCH §3.1 rows 12 and 14, §4.2 E1, §5 (§08/§09), §11.2-§11.3, §15 rules 6, 7 and 9,
§16.1 R7, §17.2-§17.5 and the red-team sections; MATH F-17 (slots), F-23 (exactness), F-24 (breaks, THIN_WINDOW),
F-25 (event windows), F-58 (k_j use), AI-13; BUILD_PLAN S6; E8 (report B.2, B.4, D.2, D.4 and
experiments/E8_session_time/e8_p2_membership.py), E12 C3-C5 and its R10 sketch m22_tradeability_sketch.pine, E4
e4lib.tod_bucket; run_pinets.mjs and the PineTS 0.13.1 sources it calls (Core.ts timestamp, Time.ts,
security_lower_tf.ts); the docs mirror. apex/APEX_ULTIMATE.pine, its snapshots and indicators/dol_engine.pine were
not read.

WHAT THIS MODULE COMPUTES (all causal; every output on bar t uses bars <= t, the fixed template calendar and the
event list parsed once)
1. Sessions (ARCH §3.1 row 12, MATH F-23, E8 D.2). Four home-zone sessions, each [S, E) per LOCAL date of its own zone:
   Asia 09:00-13:00 Asia/Tokyo, London 07:00-10:00 Europe/London, NY AM 09:30-12:00 and NY PM 13:30-16:00
   America/New_York. S and E are `timestamp(tz, y, m, d, hh, mm)` of that date (zoneinfo, DST-correct; the instance
   of a bar is the local date of its open in the session zone).
   - A chart bar [time, time_close) OVERLAPS the instance iff time < E and time_close > S; it STRADDLES boundary b iff
     time < b < time_close (F-23); it is a bar-open (A1) member iff S <= time < E (E8 A1 = Pine `time()` membership).
   - Value: bars without a straddle contribute their high/low. A straddling bar contributes, when R7 intrabars exist
     for it (--ltf), the max/min of its intrabars whose OPEN lies in [S, E) (ARCH §15 rule 7: only intrabars inside
     the session); without intrabars it falls back to A1 (contributes iff it is an A1 member).
   - Method code per instance: 2 = EXACT on the chart grid (no bar straddles S or E: E8 H2a), 1 = EXACT via R7
     intrabars (every straddling bar had intrabars), 0 = APPROX (A1 fallback on at least one straddling bar).
   - Final at the close of the chart bar that contains the session end: the first bar with time_close >= E (the bar
     with time < E <= time_close when it exists; after a data hole, the first bar after E). ARCH §15 rule 6.
   - An instance exists only if some chart bar of the run overlaps it (weekends and closed days have none). An
     instance whose S is before the run's first bar is PARTIAL (a --skip run started inside it); its finalisation
     bar is excluded by the sidecar warm-up. An instance with no value (no bar-open member and no intrabar in
     [S, E), e.g. an early close) finalises nothing by default (ARCH §20.2 R-30; `empty_instances`="na" emits na).
   Two instances finalising on one bar both finalise (R-30: each session's held level takes its own instance).
2. Slot index (MATH F-17, E4 tod_bucket): floor(local minutes after midnight in the template's home zone / m),
   m = 30 on charts below 1h, 60 on 1h charts, na above 1h (pct_raw there) and na with no template (ARCH §20.2 R-28:
   no home zone; REG SES-01). Home zone: CME/FX/equity America/New_York, crypto Etc/UTC.
3. THIN_WINDOW (MATH F-24, E12 C3): CME template only, 16:00 <= hour(time, "America/New_York") < 18.
4. Break calendar (MATH F-24, ARCH §11.2, BUILD_PLAN S6). Template intervals [B_s, B_e) in the home zone:
   CME: daily halt Mon-Thu 17:00-18:00 ET (type 1 HALT), weekend Fri 17:00 -> Sun 18:00 ET (type 2 WEEKEND);
   FX: weekend Fri 17:00 -> Sun 17:00 ET (type 2); equity RTH-only: Mon-Thu 16:00 -> next day 09:30 ET (type 3
   OVERNIGHT), Fri 16:00 -> Mon 09:30 (type 2); crypto: none; unknown template: na (gap risk INCOMPLETE, F-24).
   Holidays and early closes are NOT predicted (BUILD_PLAN S6); the observed-gap check lists them.
   For bar t (origin T0 = time_close_t, the FAST entry bar's nominal open, ARCH §11.3) a break j is AHEAD iff
   B_e >= T0 (ARCH §20.2 R-26; ARCH §11.2 "Break boundary", MATH F-24, REG SES-04: a break belongs to the plan iff
   B_e >= time_close and B_s < the horizon end; inclusive, so the bar that closes at 17:00 ET counts that day's halt
   with k = 0; a break already in progress at T0 (B_s < T0 <= B_e: a print inside the halt, a CME 4h bar whose close
   falls in the halt) belongs with k = 0, N = 1), and k_j = ceil(max(0, TT(B_s) - TT(T0)) / dt) with TT = trading
   time (calendar time minus the template breaks before it; ARCH §20.2 R-27: k_b = max(0, ceil((T_b - T_e - D_b)/dt)),
   D_b = the template breaks inside [T_e, T_b)) and dt = the chart TF: bar t + k_j is the last bar before break j,
   i.e. "bars held before the break" (F-24's words; ARCH §11.2 "bars from entry to break j"). Break j is IN
   (t, t + H] iff its reopen bar t + k_j + 1 <= t + H, i.e. 0 <= k_j <= H - 1. Outputs brkN (count), brkK1..3,
   brkT1..3 (first three, nearest first).
4b. HOLE (MATH F-06, REG DQ-02, ARCH §20.2 R-25; S6 narrows M01's flag): HOLE_t iff the gap [time_close_{t-1},
   time_t) minus its overlap with the template's scheduled breaks exceeds 4 h (strict); holidays and early closes
   are not predicted, so they are HOLEs; no template (and crypto, which has no breaks): every > 4 h gap. Bar 0 is
   never a HOLE. Output `hole` (0/1).
5. Events (ARCH §11.3, MATH F-25, E12 C5). `input.text_area` text, one line "YYYY-MM-DD HH:MM T" in America/New_York,
   T in {A-FOMC, A, B} (case-insensitive); each line trimmed and its inner runs of spaces collapsed to one (ARCH §20.2
   R-30); parsed once into <= 200 (time, tier) pairs (first 200 valid lines). evParsed = the number
   kept (n read), evRejected = the number rejected (m; format, date, time or tier, and every valid line beyond 200,
   "over the 200 cap", ARCH §20.2 R-30); both constant per run (ARCH §11.3 "events: n read, m rejected"; the summary
   also counts the over-cap lines in dropped_over_cap; `over_cap`="drop" restores the first version, which counted
   them in neither). Windows [e - pre,
   e + post): A-FOMC 5/120, A 5/45, B 2/15 min; POOR part of tier A and A-FOMC: [e - pre, e + 15 min). An interval
   [a, b) is in a window iff a < e + post and b > e - pre (F-25); code 2 = POOR, 1 = MARGINAL (rest of a tier-A
   window, any tier-B window), 0 = none; the max over events. evDecision = bar [time, time_close); evEntry1 =
   [time_close, time_close + dt); evEntry2 = [time_close + dt, time_close + 2 dt) (the next two bars' nominal
   intervals, ARCH §11.3); evInH = 1 iff some e in (time_close, time_close + H dt] (F-25). evList: 0 OK, 1 EMPTY
   (no valid line), 2 STALE (every listed event e < the bar's open time, ARCH §20.2 R-30; E12 C4 rule 6).

WHERE ARCH AND THE EXPERIMENT CODE DIFFER (ARCH wins; implemented as ARCH, the alternative is a --params switch)
- E8 truth uses 1-minute bars with a coverage filter (>= 60% of the session's minutes) and Panama-adjusted prices
  (e8data._finish_1m); ARCH has no coverage filter and Pine sees raw prices. Here every overlapping bar counts and the
  1m "truth" (--truth) is the data lab's unadjusted clean 1m file. E8 A1/A5 are reproduced exactly (A1 = method 0,
  A5 = the R7 value); E8's A2-A4 (overlap, contained, midpoint) are not ARCH rules and are not implemented.
- E8 B.2 item 2 states exactness as a grid test ("(start - t0) and (end - t0) multiples of the bar length"); ARCH/MATH
  F-23 states it per bar ("no bar straddles either boundary"). They agree except when the straddling bar is missing
  from the data; the F-23 rule is implemented (`exact_rule`="straddle"; "grid" switches to E8's test).
- E12's sketch counts a halt when T_b in [time_close, time_close + H dt) in CALENDAR time and only the next halt;
  ARCH needs k_j for up to 3 breaks: k_j counts bars (trading time). F-24's literal k_b = ceil((T_b - T_e)/dt)
  equals this for the first break only; later breaks would be over-counted by the earlier breaks' durations
  (`k_rule`="calendar" reproduces F-24 literally).
- Break boundary (design ruling ARCH §20.2 R-26, 2026-12-06; governs): a break belongs to the plan iff
  B_e >= time_close and B_s < the horizon end, so a break in progress at the decision bar's close counts with k = 0
  (`ahead_rule`="end", the default). The verifier fix of 2026-12-06 had implemented the then ARCH §11.2 / F-24 /
  BUILD_PLAN S6 / E12 sketch reading B_s >= time_close (`ahead_rule`="start", kept for triage), which skipped the
  break in progress on bars that straddle a break start (a CME 4h bar 14:00-18:00 ET, the 15:30 bar of a 1h RTH
  equity chart) or lie inside it (NQ 1h 2026-03-18 17:00 ET, a print inside the halt: k1 23 under "start", 0 under
  "end"), although the reopen gap acts on that plan's frozen I and T (F-58).
- Template: ARCH §17.5 and A-42 (MATH F-24, E12 C4 rule 7): futures get the CME template only on a CME, CBOT, COMEX
  or NYMEX prefix; other futures get none (no halts, thin multiplier off, gap risk INCOMPLETE). Default
  `cme_requires_prefix`=true since the verifier fix (the first version defaulted to false, giving a EUREX symbol the
  CME halts and thin window).
- E12's sketch accepts tier "F" for FOMC and reads an unknown tier as A; ARCH names the tier "A-FOMC" and the
  reference rejects (and counts) any other token (`accept_f_alias`/`unknown_tier_as_a` switch the sketch rules on).
- E12's sketch tests an event in the horizon as e in [time_close, time_close + H dt); F-25 states (time_close,
  time_close + H dt]: F-25 is implemented.

HARNESS NOTES (PineTS 0.13.1 under run_pinets.mjs; checked with tests/fixtures/s6_probe.pine)
- The tuple form `[h, l, t] = request.security_lower_tf(..., [high, low, time])` aborts the run on a chart bar with no
  intrabars (security_lower_tf.ts returns one empty array, not a tuple); three scalar calls work.
- --inputs keys are the Pine variable name of the input; time_close = time + the chart TF on every bar; the R7 30m
  intrabars built from --lower NQ_5m@5 sit on the UTC 30-minute grid (CME open 17:00 America/Chicago).

OUTPUT (one row per chart bar; time = bar open, epoch ms UTC; na = NaN = empty cell)
  sessIn       bit (id - 1) set iff the bar opens inside session id's window of its local date (A1 membership;
               id 1 Asia, 2 London, 3 NY AM, 4 NY PM): the DST check
  sessFinH/L   high/low of the instance finalised on this bar, else na (if two finalise on one bar, the one with the
               later E; the summary counts such bars)
  sessFinCode  10 * id + method of that instance (method 2 grid, 1 R7, 0 APPROX), else na
  sessFinHx/Lx sessFinH/L when the instance is EXACT (method >= 1), else na: the acceptance columns ("exact-flagged
               session highs and lows")
  sessFinEA    10 * id + (1 EXACT, 0 APPROX): sessFinCode for a Pine that keeps only the two-state flag
  sessH_<k> sessL_<k> sessX_<k>  held level of session k (asia, london, nyam, nypm): the latest finalised instance,
               from its finalisation bar on (na before; na for an empty instance); sessX = its method code
  sessS_<k> sessE_<k>  (diagnostic) S and E (epoch ms) of the instance of the bar's local date in session k's zone
  slotIdx thinWin brkN brkK1 brkK2 brkK3 brkT1 brkT2 brkT3 brkT (= 100 T1 + 10 T2 + T3)
  evDecision evEntry1 evEntry2 evInH ev (= 1000 evDecision + 100 evEntry1 + 10 evEntry2 + evInH) evList
  evParsed evRejected  the parse count "n read, m rejected" (constant per run)
  hole         HOLE_t (0/1; item 4b): the gap before this bar, net of the template's scheduled breaks, > 4 h
  gapObs gapPred (diagnostic: observed gap > 30 min before this bar; predicted break type between the previous bar and
               this one, 0 none)

API (pure functions; Phase 6 SUT-R imports them)
  SESSIONS, SessionDef, TEMPLATES, Template, template_for, SYMBOL_PRESETS, symbol_info, tf_minutes, default_horizon,
  local_to_utc_ms, local_fields, session_bounds_for_bars, aggregate_ltf, session_levels, slot_index, thin_window,
  break_calendar, trading_time, break_offsets, hole_flags, gap_check, parse_events, event_codes, event_state, e8_truth,
  gap_check_bars (the S6 gap acceptance on any brkK1 series, also the Pine's: --check-pinets), check_pinets_gaps,
  compute (load + all), main.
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
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402

from zoneinfo import ZoneInfo  # noqa: E402

__all__ = [
    "SESSIONS", "SessionDef", "TEMPLATES", "Template", "template_for", "SYMBOL_PRESETS", "symbol_info", "tf_minutes",
    "default_horizon", "local_to_utc_ms", "local_fields", "session_bounds_for_bars", "aggregate_ltf",
    "session_levels", "slot_index", "thin_window", "break_calendar", "trading_time", "break_offsets", "hole_flags",
    "gap_check",
    "parse_events", "event_codes", "event_state", "e8_truth", "compute", "main", "REFERENCE", "gap_check_bars",
    "check_pinets_gaps", "EXACT_COLUMNS",
    "METHOD_APPROX", "METHOD_LTF", "METHOD_GRID", "BRK_HALT", "BRK_WEEKEND", "BRK_OVERNIGHT",
    "EV_LIST_OK", "EV_LIST_EMPTY", "EV_LIST_STALE", "TIERS",
]

REFERENCE = "ref_s6_sessions"
MIN = 60_000
HOUR = 3_600_000
DAY = 86_400_000

METHOD_APPROX, METHOD_LTF, METHOD_GRID = 0, 1, 2
METHOD_NAME = {METHOD_APPROX: "APPROX", METHOD_LTF: "EXACT_R7", METHOD_GRID: "EXACT_GRID"}
BRK_HALT, BRK_WEEKEND, BRK_OVERNIGHT = 1, 2, 3
BRK_NAME = {BRK_HALT: "HALT", BRK_WEEKEND: "WEEKEND", BRK_OVERNIGHT: "OVERNIGHT"}
EV_LIST_OK, EV_LIST_EMPTY, EV_LIST_STALE = 0, 1, 2
EV_NONE, EV_MARGINAL, EV_POOR = 0, 1, 2


# ---------------------------------------------------------------------------------------------------------------
# Sessions (ARCH §17.5 group 5; E8 D.2.1; MATH F-23)
# ---------------------------------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class SessionDef:
    key: str        # column suffix
    sid: int        # 1..4: sessIn bit (sid - 1), sessFinCode tens digit
    tz: str         # home IANA zone
    start: int      # minutes after local midnight
    end: int        # minutes after local midnight (end > start: no session crosses local midnight)
    label: str


SESSIONS: Tuple[SessionDef, ...] = (
    SessionDef("asia", 1, "Asia/Tokyo", 9 * 60, 13 * 60, "Asia 0900-1300 Asia/Tokyo"),
    SessionDef("london", 2, "Europe/London", 7 * 60, 10 * 60, "London 0700-1000 Europe/London"),
    SessionDef("nyam", 3, "America/New_York", 9 * 60 + 30, 12 * 60, "NY AM 0930-1200 America/New_York"),
    SessionDef("nypm", 4, "America/New_York", 13 * 60 + 30, 16 * 60, "NY PM 1330-1600 America/New_York"),
)


# ---------------------------------------------------------------------------------------------------------------
# Templates (ARCH §17.5 "Auto from syminfo.type: CME / FX / crypto / equity"; E8 B.4; E12 C3-C5)
# ---------------------------------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Template:
    name: str
    tz: str                       # home zone: slots, trading day, break calendar
    thin: Optional[Tuple[int, int]]  # THIN_WINDOW [start, end) minutes in tz (CME only)
    day_shift_min: int            # trading day = local date of (t + shift): CME 6 h (18:00 ET), FX 7 h (17:00 NY)
    rho: float                    # share of calendar time with bars (ARCH §10.4; informational)


TEMPLATES: Dict[str, Template] = {
    "CME": Template("CME", "America/New_York", (16 * 60, 18 * 60), 6 * 60, 0.68),
    "FX": Template("FX", "America/New_York", None, 7 * 60, 0.71),
    "CRYPTO": Template("CRYPTO", "Etc/UTC", None, 0, 1.0),
    "EQUITY": Template("EQUITY", "America/New_York", None, 0, 0.19),
}
# ARCH §20.2 R-30 (was DESIGN-SILENT): syminfo.type -> template; any other type -> none.
TYPE_TO_TEMPLATE = {"futures": "CME", "forex": "FX", "crypto": "CRYPTO", "stock": "EQUITY", "fund": "EQUITY",
                    "dr": "EQUITY", "index": "EQUITY"}
CME_PREFIXES = ("CME", "CBOT", "COMEX", "NYMEX")

# run_pinets.mjs SYMBOL_PRESETS (type / prefix / timezone / session fields only; the harness's caveat applies).
_CME_INFO = {"type": "futures", "timezone": "America/Chicago", "session": "1700-1600"}
SYMBOL_PRESETS: Dict[str, Dict[str, str]] = {
    "NQ": {**_CME_INFO, "prefix": "CME_MINI", "tickerid": "CME_MINI:NQ1!"},
    "MNQ": {**_CME_INFO, "prefix": "CME_MINI", "tickerid": "CME_MINI:MNQ1!"},
    "ES": {**_CME_INFO, "prefix": "CME_MINI", "tickerid": "CME_MINI:ES1!"},
    "MES": {**_CME_INFO, "prefix": "CME_MINI", "tickerid": "CME_MINI:MES1!"},
    "YM": {**_CME_INFO, "prefix": "CBOT_MINI", "tickerid": "CBOT_MINI:YM1!"},
    "RTY": {**_CME_INFO, "prefix": "CME_MINI", "tickerid": "CME_MINI:RTY1!"},
    "GC": {"type": "futures", "prefix": "COMEX", "timezone": "America/New_York", "session": "1800-1700",
           "tickerid": "COMEX:GC1!"},
    "CL": {"type": "futures", "prefix": "NYMEX", "timezone": "America/New_York", "session": "1800-1700",
           "tickerid": "NYMEX:CL1!"},
    "BTC": {"type": "crypto", "prefix": "BINANCE", "timezone": "Etc/UTC", "session": "24x7",
            "tickerid": "BINANCE:BTCUSDT"},
    "EURUSD": {"type": "forex", "prefix": "FX", "timezone": "America/New_York", "session": "1700-1700",
               "tickerid": "FX:EURUSD"},
}


def symbol_info(sym: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The harness preset for `sym` (run_pinets.mjs --symbol) with optional field overrides."""
    k = str(sym).upper()
    if k not in SYMBOL_PRESETS and not overrides:
        raise KeyError(f"unknown symbol {sym}; presets: {sorted(SYMBOL_PRESETS)}")
    info = dict(SYMBOL_PRESETS.get(k, {}))
    info.update(overrides or {})
    return info


def template_for(info: Dict[str, Any], cme_requires_prefix: bool = True) -> Optional[str]:
    """Template name from syminfo.type and syminfo.prefix (ARCH §17.5, A-42; MATH F-24; E12 C4 rule 7): a futures
    symbol gets CME only for a CME/CBOT/COMEX/NYMEX prefix (cme_requires_prefix=True, the ARCH default; False is
    E12's pre-R10 rule, kept for triage). None = unknown template (F-24: gap risk INCOMPLETE, thin multiplier off)."""
    name = TYPE_TO_TEMPLATE.get(str(info.get("type", "")).lower())
    if name == "CME" and cme_requires_prefix and not str(info.get("prefix", "")).upper().startswith(CME_PREFIXES):
        return None
    return name


# ---------------------------------------------------------------------------------------------------------------
# Timeframes and horizon
# ---------------------------------------------------------------------------------------------------------------
_DATA_ID = re.compile(r"^([A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(1m|5m|15m|1h|4h|1D)(?:_vendor)?$")


def tf_minutes(tf: Any) -> int:
    """Chart TF in minutes from a run_pinets.mjs --tf string ('5', '60', '5m', '1h', '4h', 'D')."""
    s = str(tf).strip()
    if re.fullmatch(r"\d+", s):
        return int(s)
    m = re.fullmatch(r"(\d+)m", s)
    if m:
        return int(m.group(1))
    m = re.fullmatch(r"(\d+)h", s)
    if m:
        return int(m.group(1)) * 60
    m = re.fullmatch(r"(\d*)D", s)
    if m:
        return (int(m.group(1)) if m.group(1) else 1) * 1440
    raise ValueError(f"unsupported chart TF {tf!r} (intraday minutes, Nh, or D)")


def infer_symbol_tf(src: Any) -> Tuple[Optional[str], Optional[int]]:
    if isinstance(src, (tuple, list)):
        return str(src[0]), tf_minutes(src[1])
    base = re.sub(r"\.csv(\.gz)?$", "", os.path.basename(str(src)))
    m = _DATA_ID.match(base)
    if not m:
        return None, None
    return m.group(1), tf_minutes(m.group(2))


def default_horizon(tf_min: int) -> int:
    """ARCH §17.2/§17.3, style Day Trading (default), Horizon Auto: 60 bars; 20 on 15m-30m."""
    return 20 if 15 <= tf_min <= 30 else 60


# ---------------------------------------------------------------------------------------------------------------
# Time-zone helpers
# ---------------------------------------------------------------------------------------------------------------
def local_to_utc_ms(tz: str, y: int, mo: int, d: int, hh: int = 0, mm: int = 0, rule: str = "zoneinfo") -> int:
    """Pine `timestamp(tz, y, m, d, hh, mm)` in epoch ms.

    rule "zoneinfo" (default): the IANA rules (docs concepts/time.md: IANA zones "adjust automatically for ... DST");
         a nonexistent local time (spring-forward hour) uses the offset before the switch (PEP 495 fold = 0), an
         ambiguous one the first occurrence. DOCS-SILENT for those two cases; no session, halt or default-hours
         event falls in them.
    rule "pinets": PineTS 0.13.1 Core._timestampFromIANA: the offset at the NAIVE instant (the components read as
         UTC). It differs from zoneinfo only for local times between the switch hour and the UTC offset after it
         on DST Sundays (e.g. America/New_York 03:00-06:59 on the March switch day): never a session, halt or
         08:30/10:00/14:00 event.
    """
    if rule == "zoneinfo":
        return int(_dt.datetime(y, mo, d, hh, mm, tzinfo=ZoneInfo(tz)).timestamp() * 1000)
    if rule == "pinets":
        naive = _dt.datetime(y, mo, d, hh, mm, tzinfo=_dt.timezone.utc)
        loc = naive.astimezone(ZoneInfo(tz))
        off = _dt.datetime(loc.year, loc.month, loc.day, loc.hour, loc.minute, loc.second,
                           tzinfo=_dt.timezone.utc) - naive
        return int((naive - off).timestamp() * 1000)
    raise ValueError("rule must be 'zoneinfo' or 'pinets'")


def local_fields(t_ms: np.ndarray, tz: str) -> Dict[str, np.ndarray]:
    """Calendar fields of epoch-ms instants in `tz` (Pine year/month/dayofmonth/hour/minute/dayofweek(t, tz);
    dayofweek here is Python's Monday = 0)."""
    idx = pd.to_datetime(np.asarray(t_ms, dtype=np.int64), unit="ms", utc=True).tz_convert(tz)
    y = idx.year.to_numpy()
    mo = idx.month.to_numpy()
    d = idx.day.to_numpy()
    return {"year": y, "month": mo, "day": d, "hour": idx.hour.to_numpy(), "minute": idx.minute.to_numpy(),
            "dow": idx.day_of_week.to_numpy(), "datekey": (y * 10000 + mo * 100 + d).astype(np.int64)}


def _datekey_parts(k: int) -> Tuple[int, int, int]:
    return int(k // 10000), int((k // 100) % 100), int(k % 100)


def _iso(ms: Any) -> Optional[str]:
    if ms is None or (isinstance(ms, float) and not np.isfinite(ms)):
        return None
    return _dt.datetime.fromtimestamp(int(ms) / 1000, tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def _local_iso(ms: Any, tz: str) -> Optional[str]:
    if ms is None or (isinstance(ms, float) and not np.isfinite(ms)):
        return None
    return _dt.datetime.fromtimestamp(int(ms) / 1000, tz=ZoneInfo(tz)).strftime("%Y-%m-%d %H:%M %Z")


# ---------------------------------------------------------------------------------------------------------------
# Session bounds, LTF intrabars, session levels
# ---------------------------------------------------------------------------------------------------------------
def session_bounds_for_bars(t_ms: np.ndarray, sess: SessionDef, tz_rule: str = "zoneinfo"
                            ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per bar: (datekey, S, E) of the session instance of the bar's local date (its OPEN in sess.tz)."""
    f = local_fields(t_ms, sess.tz)
    keys = f["datekey"]
    uk = np.unique(keys)
    s_map, e_map = {}, {}
    for k in uk:
        y, mo, d = _datekey_parts(int(k))
        s_map[k] = local_to_utc_ms(sess.tz, y, mo, d, sess.start // 60, sess.start % 60, tz_rule)
        e_map[k] = local_to_utc_ms(sess.tz, y, mo, d, sess.end // 60, sess.end % 60, tz_rule)
    S = np.array([s_map[k] for k in keys], dtype=np.int64)
    E = np.array([e_map[k] for k in keys], dtype=np.int64)
    return keys, S, E


def aggregate_ltf(lower: pd.DataFrame, ltf_min: int, lower_tf_min: int) -> pd.DataFrame:
    """R7 intrabars as the harness serves `request.security_lower_tf(..., str(ltf_min), ...)` from a finer native
    series (run_pinets.mjs LocalProvider._full -> aggregateBySession, intraday branch): buckets of ltf_min minutes
    anchored at the session open; openTime = first sub-bar's open, high = max, low = min. For CME (session open
    17:00 America/Chicago, always a whole UTC hour) and 24x7 the anchored buckets coincide with the UTC grid used
    here (checked in the tests). ltf_min == lower_tf_min returns the lower series unchanged."""
    if ltf_min % lower_tf_min:
        raise ValueError("the lower series must divide the LTF timeframe")
    t = lower["time"].to_numpy(np.int64)
    if ltf_min == lower_tf_min:
        return pd.DataFrame({"time": t, "high": lower["high"].to_numpy(float), "low": lower["low"].to_numpy(float)})
    step = ltf_min * MIN
    key = (t // step) * step
    g = pd.DataFrame({"key": key, "time": t, "high": lower["high"].to_numpy(float),
                      "low": lower["low"].to_numpy(float)})
    agg = g.groupby("key", sort=True).agg(time=("time", "first"), high=("high", "max"), low=("low", "min"))
    return agg.reset_index(drop=True)


def session_levels(chart: pd.DataFrame, tf_min: int, sessions: Sequence[SessionDef] = SESSIONS, *,
                   intrabars: Optional[pd.DataFrame] = None, exact_rule: str = "straddle",
                   tz_rule: str = "zoneinfo", empty_instances: str = "skip") -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Per-bar session outputs and the instance table (see the module docstring, item 1).

    chart      run bars (time, high, low); row i = bar_index i of the run.
    intrabars  R7 intrabars (time = intrabar open, high, low) or None (no R7 data: straddled instances are APPROX).
    exact_rule "straddle" (F-23, default) or "grid" (E8 B.2 item 2: boundary offsets from the day's first bar are
               multiples of the TF).
    empty_instances  an instance that some bar overlaps but that gets no value (APPROX with no bar-open member, or
               R7 with no intrabar inside [S, E): early closes): "skip" (default; DESIGN-SILENT) = it finalises nothing
               (no sessFin* row, the held level keeps the previous instance); "na" = it finalises na values.
    """
    if empty_instances not in ("skip", "na"):
        raise ValueError("empty_instances must be 'skip' or 'na'")
    t = chart["time"].to_numpy(np.int64)
    hi = chart["high"].to_numpy(float)
    lo = chart["low"].to_numpy(float)
    n = len(t)
    dt = int(tf_min) * MIN
    if tf_min < 1440 and dt > 7 * HOUR:
        # a bar longer than 7 h could overlap the previous local date's instance (London starts 07:00 local)
        raise NotImplementedError("intraday chart TFs above 7 h are not supported (instances are keyed by open date)")
    tc = t + dt
    out: Dict[str, np.ndarray] = {}
    sess_in = np.zeros(n, dtype=np.int64)
    fin_h = np.full(n, np.nan)
    fin_l = np.full(n, np.nan)
    fin_code = np.full(n, np.nan)
    fin_e = np.full(n, -1, dtype=np.int64)
    multi_fin = np.zeros(n, dtype=np.int64)
    rows: List[Dict[str, Any]] = []
    it = ib_h = ib_l = None
    if intrabars is not None and len(intrabars):
        it = intrabars["time"].to_numpy(np.int64)
        ib_h = intrabars["high"].to_numpy(float)
        ib_l = intrabars["low"].to_numpy(float)
    intraday = tf_min < 1440
    for sess in sessions:
        keys, S, E = session_bounds_for_bars(t, sess, tz_rule)
        out[f"sessS_{sess.key}"] = S.astype(float)
        out[f"sessE_{sess.key}"] = E.astype(float)
        member = (t >= S) & (t < E)
        sess_in |= member.astype(np.int64) << (sess.sid - 1)
        held_h = np.full(n, np.nan)
        held_l = np.full(n, np.nan)
        held_x = np.full(n, np.nan)
        if not intraday:
            out[f"sessH_{sess.key}"], out[f"sessL_{sess.key}"], out[f"sessX_{sess.key}"] = held_h, held_l, held_x
            continue
        # every instance a bar overlaps: the bar's own local date (sessions never cross local midnight and the
        # chart TF is below 1 day, so a bar cannot overlap another date's instance unless it spans >= 7 h past
        # local midnight; checked below).
        overlap = (t < E) & (tc > S)
        inst_keys = np.unique(keys[overlap])
        fin_events: List[Tuple[int, int, float, float, int]] = []
        for k in inst_keys:
            idx = np.flatnonzero((keys == k) & overlap)
            s_k, e_k = int(S[idx[0]]), int(E[idx[0]])
            strad_s = (t[idx] < s_k) & (s_k < tc[idx])
            strad_e = (t[idx] < e_k) & (e_k < tc[idx])
            strad = strad_s | strad_e
            if exact_rule == "grid":
                # E8 B.2 item 2: exact iff (S - t0) and (E - t0) are multiples of dt, t0 = the first bar of the day
                t0 = int(t[idx[0]])
                grid_exact = ((s_k - t0) % dt == 0) and ((e_k - t0) % dt == 0)
                if grid_exact:
                    strad = np.zeros_like(strad)
            vals_h: List[float] = []
            vals_l: List[float] = []
            method = METHOD_GRID
            a1_h: List[float] = []
            a1_l: List[float] = []
            for j, i in enumerate(idx):
                is_a1 = s_k <= t[i] < e_k
                if is_a1:
                    a1_h.append(hi[i])
                    a1_l.append(lo[i])
                if not strad[j]:
                    vals_h.append(hi[i])
                    vals_l.append(lo[i])
                    continue
                used_ltf = False
                if it is not None:
                    a = np.searchsorted(it, t[i], "left")
                    b = np.searchsorted(it, tc[i], "left")
                    if b > a:  # the chart bar has R7 intrabars (open in [time, time_close))
                        used_ltf = True
                        lo_i = np.searchsorted(it, max(s_k, int(t[i])), "left")
                        hi_i = np.searchsorted(it, min(e_k, int(tc[i])), "left")
                        if hi_i > lo_i:
                            vals_h.append(float(np.max(ib_h[lo_i:hi_i])))
                            vals_l.append(float(np.min(ib_l[lo_i:hi_i])))
                if used_ltf:
                    method = min(method, METHOD_LTF)
                else:
                    method = METHOD_APPROX
                    if is_a1:
                        vals_h.append(hi[i])
                        vals_l.append(lo[i])
            H = max(vals_h) if vals_h else np.nan
            L = min(vals_l) if vals_l else np.nan
            f = int(np.searchsorted(tc, e_k, "left"))  # first bar with time_close >= E
            partial = bool(t[0] > s_k)
            rows.append({
                "session": sess.key, "sid": sess.sid, "datekey": int(k), "S": s_k, "E": e_k,
                "S_utc": _iso(s_k), "E_utc": _iso(e_k), "S_et": _local_iso(s_k, "America/New_York"),
                "E_et": _local_iso(e_k, "America/New_York"), "first_bar": int(idx[0]), "last_bar": int(idx[-1]),
                "n_bars": int(len(idx)), "straddle_start": bool(strad_s.any()), "straddle_end": bool(strad_e.any()),
                "method": method, "high": H, "low": L,
                "a1_high": max(a1_h) if a1_h else np.nan, "a1_low": min(a1_l) if a1_l else np.nan,
                "fin_bar": f if f < n else -1, "fin_time": int(t[f]) if f < n else None,
                "fin_lag_min": (int(tc[f]) - e_k) // MIN if f < n else None, "partial": partial,
                "no_value": bool(not np.isfinite(H)),
            })
            if f < n and (np.isfinite(H) or empty_instances == "na"):
                fin_events.append((f, e_k, H, L, method))
        fin_events.sort()
        for (f, e_k, H, L, method) in fin_events:
            held_h[f:] = H
            held_l[f:] = L
            held_x[f:] = method
            if fin_e[f] >= 0:
                multi_fin[f] += 1
            if e_k >= fin_e[f]:
                fin_e[f] = e_k
                fin_h[f] = H
                fin_l[f] = L
                fin_code[f] = 10 * sess.sid + method
        out[f"sessH_{sess.key}"], out[f"sessL_{sess.key}"], out[f"sessX_{sess.key}"] = held_h, held_l, held_x
    exact = np.isfinite(fin_code) & (np.nan_to_num(fin_code) % 10 >= METHOD_LTF)
    res = pd.DataFrame({"time": t, "sessIn": sess_in, "sessFinH": fin_h, "sessFinL": fin_l, "sessFinCode": fin_code,
                        "sessFinHx": np.where(exact, fin_h, np.nan), "sessFinLx": np.where(exact, fin_l, np.nan),
                        "sessFinEA": np.where(np.isfinite(fin_code),
                                              10 * np.floor(np.nan_to_num(fin_code) / 10) + exact, np.nan)})
    for sess in sessions:
        for c in ("sessH_", "sessL_", "sessX_"):
            res[c + sess.key] = out[c + sess.key]
    for sess in sessions:
        res["sessS_" + sess.key] = out["sessS_" + sess.key]
        res["sessE_" + sess.key] = out["sessE_" + sess.key]
    inst = pd.DataFrame(rows)
    res.attrs["multi_fin_bars"] = int((multi_fin > 0).sum())
    return res, inst


# ---------------------------------------------------------------------------------------------------------------
# Slot index and THIN_WINDOW
# ---------------------------------------------------------------------------------------------------------------
def slot_index(t_ms: np.ndarray, tf_min: int, template: Optional[str]) -> np.ndarray:
    """MATH F-17 / E4 tod_bucket: floor(local minutes after midnight / m) in the template's home zone; m = 30 below
    1h, 60 on 1h; na above 1h or for an unknown template (ARCH §20.2 R-28: no home zone, so pi = pct_raw, no slot
    tables, RVOL and THIN na; crypto keeps its UTC template)."""
    n = len(t_ms)
    if template is None or tf_min > 60:
        return np.full(n, np.nan)
    m = 60 if tf_min == 60 else 30
    f = local_fields(t_ms, TEMPLATES[template].tz)
    return ((f["hour"] * 60 + f["minute"]) // m).astype(float)


def thin_window(t_ms: np.ndarray, template: Optional[str]) -> np.ndarray:
    """MATH F-24 / E12 C3: CME only, the bar's open hour in America/New_York in [16, 18)."""
    n = len(t_ms)
    if template is None or TEMPLATES[template].thin is None:
        return np.zeros(n, dtype=np.int64)
    a, b = TEMPLATES[template].thin
    f = local_fields(t_ms, TEMPLATES[template].tz)
    mins = f["hour"] * 60 + f["minute"]
    return ((mins >= a) & (mins < b)).astype(np.int64)


# ---------------------------------------------------------------------------------------------------------------
# Break calendar (MATH F-24; ARCH §11.2; E12 C5)
# ---------------------------------------------------------------------------------------------------------------
def break_calendar(template: Optional[str], t_from: int, t_to: int, tz_rule: str = "zoneinfo") -> pd.DataFrame:
    """Scheduled breaks [bs, be) of the template that end after t_from and start before t_to (epoch ms), sorted.
    Columns bs, be, type (1 HALT, 2 WEEKEND, 3 OVERNIGHT). Holidays are not predicted."""
    cols = {"bs": np.zeros(0, np.int64), "be": np.zeros(0, np.int64), "type": np.zeros(0, np.int64)}
    if template is None or template == "CRYPTO":
        return pd.DataFrame(cols)
    tz = TEMPLATES[template].tz
    z = ZoneInfo(tz)
    d0 = (_dt.datetime.fromtimestamp(t_from / 1000, tz=z) - _dt.timedelta(days=4)).date()
    d1 = (_dt.datetime.fromtimestamp(t_to / 1000, tz=z) + _dt.timedelta(days=4)).date()
    L = lambda d, hh, mm: local_to_utc_ms(tz, d.year, d.month, d.day, hh, mm, tz_rule)  # noqa: E731
    bs, be, ty = [], [], []
    d = d0
    while d <= d1:
        wd = d.weekday()  # Monday = 0
        if template == "CME":
            if wd <= 3:
                bs.append(L(d, 17, 0)); be.append(L(d, 18, 0)); ty.append(BRK_HALT)
            elif wd == 4:
                bs.append(L(d, 17, 0)); be.append(L(d + _dt.timedelta(days=2), 18, 0)); ty.append(BRK_WEEKEND)
        elif template == "FX":
            if wd == 4:
                bs.append(L(d, 17, 0)); be.append(L(d + _dt.timedelta(days=2), 17, 0)); ty.append(BRK_WEEKEND)
        elif template == "EQUITY":
            if wd <= 3:
                bs.append(L(d, 16, 0)); be.append(L(d + _dt.timedelta(days=1), 9, 30)); ty.append(BRK_OVERNIGHT)
            elif wd == 4:
                bs.append(L(d, 16, 0)); be.append(L(d + _dt.timedelta(days=3), 9, 30)); ty.append(BRK_WEEKEND)
        d += _dt.timedelta(days=1)
    df = pd.DataFrame({"bs": np.array(bs, np.int64), "be": np.array(be, np.int64), "type": np.array(ty, np.int64)})
    df = df[(df.be > t_from) & (df.bs < t_to)].sort_values("bs").reset_index(drop=True)
    if len(df) > 1 and np.any(df.bs.to_numpy()[1:] < df.be.to_numpy()[:-1]):
        raise AssertionError("template breaks overlap")
    return df


def trading_time(x: np.ndarray, bs: np.ndarray, be: np.ndarray) -> np.ndarray:
    """TT(x) = x minus the total break time in [-inf, x) (sorted, non-overlapping breaks); flat inside a break."""
    x = np.asarray(x, dtype=np.int64)
    dur = be - bs
    cum = np.concatenate([[0], np.cumsum(dur)]).astype(np.int64)
    j = np.searchsorted(be, x, side="right")              # breaks with be <= x are fully passed
    full = cum[j]
    nb = len(bs)
    jj = np.minimum(j, max(nb - 1, 0))
    partial = np.where((j < nb) & (nb > 0) & (bs[jj] <= x), x - bs[jj], 0) if nb else np.zeros_like(x)
    return x - full - partial


def break_offsets(t_ms: np.ndarray, tf_min: int, H: int, template: Optional[str], *, k_rule: str = "trading",
                  max_list: int = 3, tz_rule: str = "zoneinfo", ahead_rule: str = "end") -> Dict[str, np.ndarray]:
    """Per bar: brkN and the first `max_list` (k_j, type_j) of the breaks in (t, t + H] (module docstring item 4).
    k_rule "trading" (bars held before the break, ARCH §20.2 R-27; default) or "calendar" (MATH F-24's old literal
    ceil((B_s - T0)/dt)).
    ahead_rule "end" (ARCH §20.2 R-26, default: B_e >= time_close, so a break in progress at the bar's close
    belongs with k = 0) or "start" (B_s >= time_close: the pre-ruling ARCH §11.2 / F-24 text, the 2026-12-06
    verifier-fix default; triage only)."""
    t = np.asarray(t_ms, dtype=np.int64)
    n = len(t)
    dt = int(tf_min) * MIN
    res: Dict[str, np.ndarray] = {"brkN": np.full(n, np.nan)}
    for m in range(1, max_list + 1):
        res[f"brkK{m}"] = np.full(n, np.nan)
        res[f"brkT{m}"] = np.full(n, np.nan)
    if template is None:
        res["brkT"] = np.full(n, np.nan)
        return res
    res["brkN"] = np.zeros(n)
    tc = t + dt
    if template == "CRYPTO" or n == 0:
        res["brkT"] = np.zeros(n)
        return res
    # the horizon reaches at most H bars of trading time past the last bar: pad generously in calendar time
    cal = break_calendar(template, int(t[0]) - 7 * DAY, int(tc[-1]) + int(H) * dt * 4 + 21 * DAY, tz_rule)
    bs = cal.bs.to_numpy(np.int64)
    be = cal.be.to_numpy(np.int64)
    ty = cal.type.to_numpy(np.int64)
    nb = len(bs)
    TT0 = trading_time(tc, bs, be)
    TTb = trading_time(bs, bs, be)
    if ahead_rule == "start":
        j0 = np.searchsorted(bs, tc, side="left")         # first break with bs >= time_close (pre-R-26 reading)
    elif ahead_rule == "end":
        j0 = np.searchsorted(be, tc, side="left")         # first break with be >= time_close (ARCH §20.2 R-26)
    else:
        raise ValueError("ahead_rule must be 'start' or 'end'")
    count = np.zeros(n, dtype=np.int64)
    m = 0
    active = j0 < nb
    while active.any():
        j = np.where(active, j0 + m, 0)
        valid = active & (j0 + m < nb)
        jv = np.minimum(j, nb - 1)
        if k_rule == "trading":
            num = np.maximum(0, TTb[jv] - TT0)
        elif k_rule == "calendar":
            num = np.maximum(0, bs[jv] - tc)
        else:
            raise ValueError("k_rule must be 'trading' or 'calendar'")
        k = -(-num // dt)
        inside = valid & (k <= H - 1)
        if m < max_list:
            res[f"brkK{m + 1}"] = np.where(inside, k.astype(float), np.nan)
            res[f"brkT{m + 1}"] = np.where(inside, ty[jv].astype(float), np.nan)
        count += inside
        active = inside
        m += 1
    res["brkN"] = count.astype(float)
    t1 = np.nan_to_num(res["brkT1"]) if max_list >= 1 else 0
    t2 = np.nan_to_num(res["brkT2"]) if max_list >= 2 else 0
    t3 = np.nan_to_num(res["brkT3"]) if max_list >= 3 else 0
    res["brkT"] = 100 * t1 + 10 * t2 + t3
    return res


HOLE_MIN = 240   # MATH F-06 "exceeds 4 h"


def hole_flags(t_ms: np.ndarray, tf_min: int, template: Optional[str], *, rule: str = "template",
               minutes: float = HOLE_MIN, tz_rule: str = "zoneinfo") -> np.ndarray:
    """HOLE_t (MATH F-06, REG DQ-02, ARCH §20.2 R-25): the gap [time_close_{t-1}, time_t) minus its overlap with the
    template's scheduled breaks (trading_time over break_calendar) exceeds `minutes` (strict). No template and crypto
    have no scheduled breaks: every gap > `minutes` is a HOLE. rule "dt" ignores the calendar (the M01 flag before
    S6 narrows it). Bar 0 is never a HOLE. Returns int64 0/1."""
    t = np.asarray(t_ms, dtype=np.int64)
    n = len(t)
    out = np.zeros(n, dtype=np.int64)
    if rule not in ("template", "dt"):
        raise ValueError("hole rule must be 'template' or 'dt'")
    if n < 2:
        return out
    dt = int(tf_min) * MIN
    prev_close = t[:-1] + dt
    cur_open = t[1:]
    if rule == "template" and template not in (None, "CRYPTO"):
        cal = break_calendar(template, int(t[0]), int(t[-1]) + dt, tz_rule)
        bs = cal.bs.to_numpy(np.int64)
        be = cal.be.to_numpy(np.int64)
        gap = trading_time(cur_open, bs, be) - trading_time(prev_close, bs, be)
    else:
        gap = cur_open - prev_close
    out[1:] = (gap > float(minutes) * MIN).astype(np.int64)
    return out


def gap_check(t_ms: np.ndarray, tf_min: int, template: Optional[str], *, min_gap_min: int = 30,
              tol_min: int = 30, tz_rule: str = "zoneinfo") -> Tuple[Dict[str, Any], Dict[str, np.ndarray]]:
    """Predicted template breaks vs observed gaps > min_gap_min between consecutive bars (BUILD_PLAN S6
    acceptance). A gap [time_close_{i-1}, time_i) and a predicted break [bs, be) MATCH iff they overlap and both
    ends agree within tol_min. Trading day = local date of (x + day_shift) in the template zone, attributed by the
    last instant before the gap/break. A day matches iff each of its predicted breaks and each of its observed gaps
    is matched. Returns (summary, per-bar diagnostic columns gapObs, gapPred)."""
    t = np.asarray(t_ms, dtype=np.int64)
    n = len(t)
    dt = int(tf_min) * MIN
    tc = t + dt
    gap_obs = np.zeros(n, dtype=np.int64)
    gap_pred = np.zeros(n, dtype=np.int64)
    if template is None or n < 2:
        return {"template": template, "evaluated": False}, {"gapObs": gap_obs, "gapPred": gap_pred}
    tpl = TEMPLATES[template]
    gs, ge = tc[:-1], t[1:]
    dur = ge - gs
    obs_i = np.flatnonzero(dur > min_gap_min * MIN) + 1          # bar index after the gap
    gap_obs[obs_i] = 1
    cal = break_calendar(template, int(t[0]), int(tc[-1]), tz_rule)
    cal = cal[(cal.bs >= t[0]) & (cal.be <= t[-1])].reset_index(drop=True)   # fully inside the data span
    # predicted break between bars i-1 and i: the first bar at or after the break's end
    for _, r in cal.iterrows():
        i = int(np.searchsorted(t, int(r.be), "left"))
        if 0 < i < n:
            gap_pred[i] = int(r.type)
    tol = tol_min * MIN
    G = [(int(gs[i - 1]), int(ge[i - 1]), int(i)) for i in obs_i]
    g_start = np.array([g[0] for g in G], dtype=np.int64)
    matched_gap = np.zeros(len(G), dtype=bool)
    pred_rows = []
    for _, r in cal.iterrows():
        bs_, be_ = int(r.bs), int(r.be)
        a = int(np.searchsorted(g_start, bs_ - tol, "left"))
        ok = False
        for gi in range(a, len(G)):
            s, e, _ = G[gi]
            if s > bs_ + tol:
                break
            if s < be_ and e > bs_ and abs(s - bs_) <= tol and abs(e - be_) <= tol:
                ok = True
                matched_gap[gi] = True
                break
        pred_rows.append({"bs": bs_, "be": be_, "type": int(r.type), "matched": ok})

    def tday(x: int) -> str:
        return (_dt.datetime.fromtimestamp((x - 1) / 1000, tz=ZoneInfo(tpl.tz))
                + _dt.timedelta(minutes=tpl.day_shift_min)).date().isoformat()

    bar_days = sorted({(_dt.datetime.fromtimestamp(int(x) / 1000, tz=ZoneInfo(tpl.tz))
                        + _dt.timedelta(minutes=tpl.day_shift_min)).date().isoformat() for x in t})
    day_bad: Dict[str, List[str]] = {}
    unpred: List[Dict[str, Any]] = []
    for gi, (s, e, i) in enumerate(G):
        if matched_gap[gi]:
            continue
        contains = [p for p in pred_rows if p["bs"] >= s and p["be"] <= e]
        overl = [p for p in pred_rows if p["bs"] < e and p["be"] > s]
        rec = {"trading_day": tday(s), "gap_start_et": _local_iso(s, "America/New_York"),
               "gap_end_et": _local_iso(e, "America/New_York"), "hours": round((e - s) / HOUR, 2), "bar": int(i),
               "kind": ("extended (contains a predicted " + "/".join(BRK_NAME[p["type"]] for p in contains) + ")")
               if contains else ("overlaps a predicted break" if overl else "unpredicted (no break predicted)")}
        unpred.append(rec)
        day_bad.setdefault(rec["trading_day"], []).append("unpredicted gap")
    unobs = []
    for p in pred_rows:
        if not p["matched"]:
            # a predicted break inside an observed extended gap is "covered" (the market was closed)
            covered = any(s <= p["bs"] and e >= p["be"] for (s, e, _) in G)
            rec = {"trading_day": tday(p["bs"]), "type": BRK_NAME[p["type"]],
                   "bs_et": _local_iso(p["bs"], "America/New_York"), "be_et": _local_iso(p["be"], "America/New_York"),
                   "covered_by_longer_gap": covered}
            unobs.append(rec)
            day_bad.setdefault(rec["trading_day"], []).append("predicted break not matched")
    n_days = len(bar_days)
    bad_days = sorted(d for d in day_bad if d in set(bar_days))
    listed = sorted({u["trading_day"] for u in unpred} & set(bar_days))
    n_bad = len(bad_days)
    unlisted_bad = [d for d in bad_days if d not in listed]
    summary = {
        "template": template, "evaluated": True, "min_gap_min": min_gap_min, "tol_min": tol_min,
        "trading_days": n_days, "days_matched": n_days - n_bad, "share_days_matched": (n_days - n_bad) / n_days,
        "days_listed_unpredicted": len(listed),
        "share_days_matched_excl_listed": (n_days - n_bad) / max(1, n_days - len(listed)),
        "days_failing_not_listed": unlisted_bad,
        "predicted_breaks": len(pred_rows), "predicted_matched": int(sum(p["matched"] for p in pred_rows)),
        "predicted_by_type": {BRK_NAME[k]: int(sum(1 for p in pred_rows if p["type"] == k))
                              for k in (BRK_HALT, BRK_WEEKEND, BRK_OVERNIGHT)},
        "observed_gaps": len(G), "observed_matched": int(matched_gap.sum()),
        "unpredicted_gaps": unpred, "unobserved_predicted": unobs,
    }
    return summary, {"gapObs": gap_obs, "gapPred": gap_pred}


def gap_check_bars(t_ms: np.ndarray, tf_min: int, k1: np.ndarray, template: Optional[str], *,
                   min_gap_min: int = 30, share_required: float = 0.99,
                   listed_days: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """The S6 acceptance check on a brkK1 series (the reference's OR the Pine's plot): bar i PREDICTS a break right
    after it iff k1[i] == 0 (a break starts at or before its time_close and has not ended before it, R-26); bar i is
    OBSERVED to be followed by
    a gap iff time[i+1] - time_close[i] > min_gap_min. The last bar is not judged. A trading day (template
    day_shift, attributed by time_close[i]) MATCHES iff predicted == observed on all its bars.

    A day with an observed but unpredicted gap is LISTED (holidays and early closes are not predicted, BUILD_PLAN
    S6); PASS iff (matched days) / (days that are not listed) >= share_required. Predicted-but-unobserved bars (a
    print inside a halt, a missing halt) are never excused: they count against the share.
    listed_days: the excused days. None = derive them from `k1` itself (valid for the template reference only);
    a Pine series is checked with the REFERENCE's listed days, so a series that predicts nothing cannot excuse
    every gap day (check_pinets_gaps does this)."""
    t = np.asarray(t_ms, dtype=np.int64)
    n = len(t)
    if template is None or n < 2:
        return {"template": template, "evaluated": False}
    tpl = TEMPLATES[template]
    dt = int(tf_min) * MIN
    tc = t + dt
    k = np.asarray(k1, dtype=float)[: n - 1]
    pred = np.isfinite(k) & (k == 0)
    obs = (t[1:] - tc[:-1]) > min_gap_min * MIN
    shifted = tc[:-1] - 1 + tpl.day_shift_min * MIN
    days = pd.to_datetime(shifted, unit="ms", utc=True).tz_convert(tpl.tz).strftime("%Y-%m-%d").to_numpy()
    bad = pred != obs
    unpred_i = np.flatnonzero(obs & ~pred)
    unobs_i = np.flatnonzero(pred & ~obs)
    all_days = sorted(set(days))
    bad_days = sorted(set(days[bad]))
    listed = sorted(set(days[unpred_i]) if listed_days is None else set(listed_days) & set(all_days))
    matched = len(all_days) - len(bad_days)
    denom = len(all_days) - len(listed)
    matched_unlisted = len([d for d in all_days if d not in set(listed) and d not in set(bad_days)])
    share = matched_unlisted / denom if denom > 0 else float("nan")

    def rec(i: int, kind: str) -> Dict[str, Any]:
        return {"trading_day": days[i], "bar": int(i), "bar_open_et": _local_iso(int(t[i]), "America/New_York"),
                "next_open_et": _local_iso(int(t[i + 1]), "America/New_York"),
                "gap_hours": round((int(t[i + 1]) - int(tc[i])) / HOUR, 2), "k1": None if not np.isfinite(k[i])
                else float(k[i]), "kind": kind}

    return {
        "template": template, "evaluated": True, "rule": "pred: brkK1 == 0; obs: next open - time_close > "
        f"{min_gap_min} min; day = {tpl.tz} date of (time_close - 1 ms + {tpl.day_shift_min} min)",
        "trading_days": len(all_days), "days_matched": matched, "share_all_days": matched / len(all_days),
        "days_listed": len(listed), "listed_days": listed, "listed_from": "self" if listed_days is None else "given",
        "days_matched_unlisted": matched_unlisted, "share_unlisted_days": share,
        "share_required": share_required, "pass": bool(denom > 0 and share >= share_required),
        "bars_predicted": int(pred.sum()), "bars_observed": int(obs.sum()), "bars_both": int((pred & obs).sum()),
        "unpredicted_gaps": [rec(int(i), "observed gap, no break predicted (holiday / early close / data hole)")
                             for i in unpred_i],
        "unobserved_breaks": [rec(int(i), "break predicted, no gap observed (bar inside a scheduled break)")
                              for i in unobs_i],
        "failing_unlisted_days": [d for d in bad_days if d not in set(listed)],
    }


# ---------------------------------------------------------------------------------------------------------------
# Events (ARCH §11.3; MATH F-25; E12 C5)
# ---------------------------------------------------------------------------------------------------------------
TIERS: Dict[str, Tuple[int, int, bool]] = {   # tier -> (pre min, post min, has a POOR part)
    "A-FOMC": (5, 120, True),
    "A": (5, 45, True),
    "B": (2, 15, False),
}
POOR_UNTIL_MIN = 15
MAX_EVENTS = 200
_EV_LINE = re.compile(r"^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}) (\S+)$")
_EV_SPACES = re.compile(r" +")   # R-30 "collapses inner spaces" (spaces only: a tab is no separator)


def parse_events(text: Optional[str], *, max_events: int = MAX_EVENTS, accept_f_alias: bool = False,
                 unknown_tier_as_a: bool = False, tz: str = "America/New_York", tz_rule: str = "zoneinfo",
                 over_cap: str = "reject") -> Tuple[List[Tuple[int, str]], Dict[str, Any]]:
    """Parse the event list once (ARCH §11.3; BUILD_PLAN S6; ARCH §20.2 R-30): split on '\\n', trim each line and
    collapse its inner runs of spaces to one space (a tab is not a separator), skip empty lines; a line is valid iff
    it then matches 'YYYY-MM-DD HH:MM T', the date exists, HH <= 23, MM <= 59, and T (case-insensitive) is A-FOMC, A or B. The first
    `max_events` valid lines are kept, in text order. over_cap "reject" (R-30, default): every valid line beyond
    `max_events` is rejected and counted (why "cap", "over the 200 cap"); "drop": counted in neither (the first
    version; triage). Both count them in report["dropped_over_cap"]. Returns ([(epoch ms, tier)], report)."""
    if over_cap not in ("reject", "drop"):
        raise ValueError("over_cap must be 'reject' or 'drop'")
    events: List[Tuple[int, str]] = []
    rep = {"lines": 0, "valid": 0, "kept": 0, "rejected": [], "dropped_over_cap": 0}
    if not text:
        return events, rep
    for raw in str(text).split("\n"):
        s = _EV_SPACES.sub(" ", raw.strip())
        if not s:
            continue
        rep["lines"] += 1
        m = _EV_LINE.match(s)
        if not m:
            rep["rejected"].append({"line": s, "why": "format"})
            continue
        y, mo, d, hh, mi = (int(m.group(i)) for i in range(1, 6))
        tier = m.group(6).upper()
        if accept_f_alias and tier == "F":
            tier = "A-FOMC"
        if tier not in TIERS:
            if unknown_tier_as_a:
                tier = "A"
            else:
                rep["rejected"].append({"line": s, "why": "tier"})
                continue
        try:
            _dt.date(y, mo, d)
        except ValueError:
            rep["rejected"].append({"line": s, "why": "date"})
            continue
        if hh > 23 or mi > 59:
            rep["rejected"].append({"line": s, "why": "time"})
            continue
        rep["valid"] += 1
        if len(events) >= max_events:
            rep["dropped_over_cap"] += 1
            if over_cap == "reject":
                rep["rejected"].append({"line": s, "why": "cap"})
            continue
        events.append((local_to_utc_ms(tz, y, mo, d, hh, mi, tz_rule), tier))
    rep["kept"] = len(events)
    return events, rep


def event_codes(a: np.ndarray, b: np.ndarray, events: Sequence[Tuple[int, str]]) -> np.ndarray:
    """Worst event code of each interval [a, b): 2 POOR, 1 MARGINAL, 0 none (F-25 overlap rule)."""
    a = np.asarray(a, dtype=np.int64)
    b = np.asarray(b, dtype=np.int64)
    code = np.zeros(len(a), dtype=np.int64)
    for e, tier in events:
        pre, post, poor = TIERS[tier]
        w0 = e - pre * MIN
        inwin = (a < e + post * MIN) & (b > w0)
        c = np.where(inwin, EV_MARGINAL, EV_NONE)
        if poor:
            c = np.where((a < e + POOR_UNTIL_MIN * MIN) & (b > w0), EV_POOR, c)
        code = np.maximum(code, c)
    return code


def event_state(t_ms: np.ndarray, tf_min: int, H: int, events: Sequence[Tuple[int, str]]) -> Dict[str, np.ndarray]:
    """evDecision, evEntry1, evEntry2, evInH, ev (packed), evList per bar (module docstring item 5)."""
    t = np.asarray(t_ms, dtype=np.int64)
    dt = int(tf_min) * MIN
    tc = t + dt
    dec = event_codes(t, tc, events)
    en1 = event_codes(tc, tc + dt, events)
    en2 = event_codes(tc + dt, tc + 2 * dt, events)
    inh = np.zeros(len(t), dtype=np.int64)
    for e, _ in events:
        inh |= ((e > tc) & (e <= tc + int(H) * dt)).astype(np.int64)
    if not events:
        lst = np.full(len(t), EV_LIST_EMPTY, dtype=np.int64)
    else:
        emax = max(e for e, _ in events)
        lst = np.where(emax < t, EV_LIST_STALE, EV_LIST_OK).astype(np.int64)
    return {"evDecision": dec, "evEntry1": en1, "evEntry2": en2, "evInH": inh,
            "ev": 1000 * dec + 100 * en1 + 10 * en2 + inh, "evList": lst}


# ---------------------------------------------------------------------------------------------------------------
# E8 truth (port of e8_p2_membership.session_instances; see the differences in the module docstring)
# ---------------------------------------------------------------------------------------------------------------
def e8_truth(m1: pd.DataFrame, sess: SessionDef, coverage: float = 0.0, tz_rule: str = "zoneinfo") -> pd.DataFrame:
    """Per local date: H/L of the 1-minute bars whose OPEN is in [S, E) (E8's truth, its A5), the minute count and
    coverage n / (E - S in minutes). coverage = 0.6 reproduces E8's sample filter; 0 (default) keeps every date."""
    t = m1["time"].to_numpy(np.int64)
    keys, S, E = session_bounds_for_bars(t, sess, tz_rule)
    inn = (t >= S) & (t < E)
    g = pd.DataFrame({"datekey": keys[inn], "high": m1["high"].to_numpy(float)[inn],
                      "low": m1["low"].to_numpy(float)[inn], "S": S[inn], "E": E[inn]})
    r = g.groupby("datekey").agg(t_high=("high", "max"), t_low=("low", "min"), n=("high", "size"),
                                 S=("S", "first"), E=("E", "first")).reset_index()
    r["coverage"] = r.n / ((r.E - r.S) / MIN)
    return r[r.coverage >= coverage].reset_index(drop=True)


# ---------------------------------------------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------------------------------------------
def _dst_switch_dates(t0: int, t1: int) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for tz in ("America/New_York", "Europe/London"):
        z = ZoneInfo(tz)
        d = _dt.datetime.fromtimestamp(t0 / 1000, tz=_dt.timezone.utc).date()
        end = _dt.datetime.fromtimestamp(t1 / 1000, tz=_dt.timezone.utc).date()
        prev = None
        lst = []
        while d <= end:
            off = _dt.datetime(d.year, d.month, d.day, 12, tzinfo=z).utcoffset()
            if prev is not None and off != prev:
                lst.append(d.isoformat())
            prev = off
            d += _dt.timedelta(days=1)
        out[tz] = lst
    return out


def compute(src: Any, chart_tf: Optional[Any] = None, symbol: Optional[str] = None, bars: Optional[int] = None,
            skip: Optional[int] = None, *, ltf: Optional[Any] = None, ltf_tf: int = 30, truth: Optional[Any] = None,
            events_text: Optional[str] = None, params: Optional[Dict[str, Any]] = None,
            data_dir: Optional[str] = None) -> Tuple[pd.DataFrame, Dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Load the bars run_pinets.mjs feeds (--data src --bars --skip) and compute every S6 output.
    Returns (output frame, summary, chart frame with attrs['input'], instance table)."""
    p = dict(params or {})
    s_sym, s_tf = infer_symbol_tf(src)
    tfm = tf_minutes(chart_tf) if chart_tf is not None else s_tf
    if tfm is None:
        raise ValueError("--tf is required when it cannot be inferred from the data id")
    sym = (symbol or s_sym or "NQ").upper()
    info = symbol_info(sym if sym in SYMBOL_PRESETS else "NQ", p.get("symbol_info"))
    tpl = p["template"] if "template" in p else template_for(info, bool(p.get("cme_requires_prefix", True)))
    if tpl is not None and tpl not in TEMPLATES:
        raise ValueError(f"template must be one of {sorted(TEMPLATES)} or null")
    H = int(p.get("H", default_horizon(tfm)))
    tz_rule = p.get("tz_rule", "zoneinfo")
    chart = rc.load(src, bars=bars, skip=skip, data_dir=data_dir)
    t = chart["time"].to_numpy(np.int64)
    dt = tfm * MIN
    inputs = [chart.attrs["input"]]
    intrabars = None
    ltf_info = None
    if ltf is not None:
        low = rc.load(ltf, data_dir=data_dir)
        _, low_tf = infer_symbol_tf(ltf)
        low_tf = int(p.get("ltf_native_tf", low_tf or 1))
        cut = int(t[-1]) + dt                               # run_pinets.mjs buildSeries: lower openTime < cut
        low = low[low["time"].to_numpy(np.int64) < cut].reset_index(drop=True)
        intrabars = aggregate_ltf(low, int(ltf_tf), low_tf)
        rec = dict(low.attrs.get("input", {}) or rc.load(ltf, data_dir=data_dir).attrs["input"])
        rec["role"] = f"R7 lower series (run_pinets --lower ...@{low_tf}), aggregated to {ltf_tf}"
        inputs.append(rec)
        ltf_info = {"source": rec.get("path"), "native_tf": low_tf, "ltf_tf": int(ltf_tf), "rows": int(len(low)),
                    "intrabars": int(len(intrabars)), "first": _iso(int(low["time"].iat[0])) if len(low) else None}
    ses, inst = session_levels(chart, tfm, SESSIONS, intrabars=intrabars,
                               exact_rule=p.get("exact_rule", "straddle"), tz_rule=tz_rule,
                               empty_instances=p.get("empty_instances", "skip"))
    out = ses[["time", "sessIn", "sessFinH", "sessFinL", "sessFinCode", "sessFinHx", "sessFinLx", "sessFinEA"]
              + [c for c in ses.columns if c.startswith(("sessH_", "sessL_", "sessX_"))]].copy()
    out["slotIdx"] = slot_index(t, tfm, tpl)
    out["thinWin"] = thin_window(t, tpl)
    brk = break_offsets(t, tfm, H, tpl, k_rule=p.get("k_rule", "trading"), tz_rule=tz_rule,
                        ahead_rule=p.get("ahead_rule", "end"))
    for c in ("brkN", "brkK1", "brkK2", "brkK3", "brkT1", "brkT2", "brkT3", "brkT"):
        out[c] = brk[c]
    events, ev_rep = parse_events(events_text, accept_f_alias=bool(p.get("accept_f_alias", False)),
                                  unknown_tier_as_a=bool(p.get("unknown_tier_as_a", False)), tz_rule=tz_rule,
                                  over_cap=p.get("over_cap", "reject"))
    ev = event_state(t, tfm, H, events)
    for c in ("evDecision", "evEntry1", "evEntry2", "evInH", "ev", "evList"):
        out[c] = ev[c]
    out["evParsed"] = np.full(len(t), int(ev_rep["kept"]), dtype=np.int64)          # "n read" (ARCH §11.3)
    out["evRejected"] = np.full(len(t), len(ev_rep["rejected"]), dtype=np.int64)    # "m rejected"
    out["hole"] = hole_flags(t, tfm, tpl, rule=p.get("hole_rule", "template"), tz_rule=tz_rule)   # R-25
    gsum, gcols = gap_check(t, tfm, tpl, min_gap_min=int(p.get("gap_min", 30)), tol_min=int(p.get("gap_tol", 30)),
                            tz_rule=tz_rule)
    gsum["bar_check"] = gap_check_bars(t, tfm, out["brkK1"].to_numpy(float), tpl,
                                       min_gap_min=int(p.get("gap_min", 30)))
    out["gapObs"] = gcols["gapObs"]
    out["gapPred"] = gcols["gapPred"]
    for c in ses.columns:
        if c.startswith(("sessS_", "sessE_")):
            out[c] = ses[c]
    # warm-up: bars up to the finalisation of any PARTIAL instance (a --skip run that starts inside a session)
    warm = 0
    if len(inst):
        part = inst[(inst.partial) & (inst.fin_bar >= 0)]
        if len(part):
            warm = int(part.fin_bar.max()) + 1
    # truth (E8 port) on the 1m file of the data lab
    truth_rep = None
    if truth is not None:
        truth_rep = _truth_compare(inst, truth, tz_rule, bool(p.get("truth_clean", True)), data_dir)
        inputs.append(truth_rep.pop("_input"))
    summary = _summary(out, inst, ses, tfm, H, tpl, info, sym, ev_rep, events, gsum, ltf_info, truth_rep, warm, t)
    summary["input_sha256"] = chart.attrs["input"]["sha256"]
    summary["_inputs"] = inputs
    return out, summary, chart, inst


def _truth_compare(inst: pd.DataFrame, truth: Any, tz_rule: str, clean: bool, data_dir: Optional[str]
                   ) -> Dict[str, Any]:
    sym, tf = infer_symbol_tf(truth)
    path = rc.data_path(truth, data_dir)
    if clean and sym is not None:
        apexdata_dir = os.path.join(rc.REPO, "apex", "validation", "python")
        if apexdata_dir not in sys.path:
            sys.path.insert(0, apexdata_dir)
        import apexdata as ad  # noqa: E402
        m1 = ad.load(sym, "1m", clean=True, data_dir=data_dir)[["time", "high", "low"]]
        how = "apexdata.load(clean=True) (off-contract, excluded and stale bars dropped)"
    else:
        m1 = rc.load(truth, data_dir=data_dir)[["time", "high", "low"]]
        how = "refcommon.load (raw file)"
    rep: Dict[str, Any] = {"source": os.path.relpath(path, rc.REPO), "loader": how, "per_session": {}}
    rep["_input"] = {"path": os.path.relpath(path, rc.REPO), "sha256": rc.sha256_file(path),
                     "role": f"E8 truth: 1m bars, open in [S, E); {how}"}
    t0, t1 = int(m1["time"].iat[0]), int(m1["time"].iat[-1])
    for sess in SESSIONS:
        tr = e8_truth(m1, sess, 0.0, tz_rule).rename(columns={"S": "tS", "E": "tE"})
        # finalised, complete instances only (a run that ends or starts inside a session has a partial value)
        ii = inst[(inst.session == sess.key) & (inst.fin_bar >= 0) & (~inst.partial)] if len(inst) else inst
        if not len(ii):
            continue
        j = ii.merge(tr, on="datekey", how="inner")
        assert (j.S == j.tS).all() and (j.E == j.tE).all()
        j = j[(j.S >= t0) & (j.E <= t1 + MIN)]
        j = j[j.coverage >= 0.6]  # E8's sample filter for the comparison only
        cell: Dict[str, Any] = {}
        for lab, sel in (("exact", j.method >= METHOD_LTF), ("grid", j.method == METHOD_GRID),
                         ("r7", j.method == METHOD_LTF), ("approx", j.method == METHOD_APPROX)):
            q = j[sel]
            eq = (q.high == q.t_high) & (q.low == q.t_low)
            cell[lab] = {"n": int(len(q)), "equal": int(eq.sum()),
                         "differ": [{"date": int(r.datekey), "high": r.high, "t_high": r.t_high, "low": r.low,
                                     "t_low": r.t_low} for r in q[~eq].head(10).itertuples()]}
        q = j[j.method == METHOD_APPROX]
        a1eq = (q.a1_high == q.t_high) & (q.a1_low == q.t_low)
        cell["approx_a1_equal_truth"] = int(a1eq.sum())
        rep["per_session"][sess.key] = cell
    return rep


def _summary(out, inst, ses, tfm, H, tpl, info, sym, ev_rep, events, gsum, ltf_info, truth_rep, warm, t):
    s: Dict[str, Any] = {"reference": REFERENCE, "symbol": sym, "chart_tf_min": tfm, "H": H, "template": tpl,
                         "syminfo_type": info.get("type"), "syminfo_prefix": info.get("prefix"),
                         "rows": int(len(out)),
                         "first_bar": _iso(int(t[0])), "last_bar": _iso(int(t[-1])), "ltf": ltf_info,
                         "sessions_warmup_bars": warm, "multi_finalisation_bars": int(ses.attrs.get("multi_fin_bars", 0))}
    per = {}
    for sess in SESSIONS:
        ii = inst[inst.session == sess.key] if len(inst) else inst
        fin = ii[ii.fin_bar >= 0] if len(ii) else ii
        per[sess.key] = {
            "label": sess.label, "instances": int(len(ii)), "finalised": int(len(fin)),
            "grid": int((fin.method == METHOD_GRID).sum()) if len(fin) else 0,
            "r7": int((fin.method == METHOD_LTF).sum()) if len(fin) else 0,
            "approx": int((fin.method == METHOD_APPROX).sum()) if len(fin) else 0,
            "empty_value": int(fin.high.isna().sum()) if len(fin) else 0,
            "partial": int(ii.partial.sum()) if len(ii) else 0,
            "fin_lag_min": sorted(set(int(x) for x in fin.fin_lag_min.dropna())) if len(fin) else [],
            "bars_in_session": int(((out.sessIn.to_numpy() >> (sess.sid - 1)) & 1).sum()),
        }
    s["sessions"] = per
    s["finalisation_bars"] = int(out.sessFinCode.notna().sum())
    s["slotIdx"] = {"min": float(np.nanmin(out.slotIdx)) if out.slotIdx.notna().any() else None,
                    "max": float(np.nanmax(out.slotIdx)) if out.slotIdx.notna().any() else None,
                    "distinct": int(out.slotIdx.nunique())}
    s["thinWin_bars"] = int(out.thinWin.sum())
    bn = out.brkN
    s["breaks"] = {"bars_with_break_in_H": int((bn > 0).sum()), "brkN_max": float(np.nanmax(bn)) if bn.notna().any()
                   else None, "brkN_hist": {str(int(k)): int(v) for k, v in bn.value_counts().sort_index().items()},
                   "brkK1_halt_bars": int((out.brkT1 == BRK_HALT).sum()),
                   "brkK1_weekend_bars": int((out.brkT1 == BRK_WEEKEND).sum())}
    s["events"] = {"parse": ev_rep, "events": [{"time_utc": _iso(e), "time_et": _local_iso(e, "America/New_York"),
                                                "tier": tier} for e, tier in events],
                   "bars": {c: {str(int(k)): int(v) for k, v in out[c].value_counts().sort_index().items()}
                            for c in ("evDecision", "evEntry1", "evEntry2", "evInH", "evList")}}
    hb = np.flatnonzero(out.hole.to_numpy() == 1)
    s["hole"] = {"bars": int(len(hb)), "first_bars_et": [_local_iso(int(t[i]), "America/New_York") for i in hb[:40]]}
    s["gap_check"] = gsum
    s["dst_switch_dates"] = _dst_switch_dates(int(t[0]), int(t[-1]))
    s["truth"] = truth_rep
    # DST weeks: London and Asia instance bounds in ET around each switch date in the data
    dst_rows = []
    if len(inst):
        sw = sorted(set(s["dst_switch_dates"]["America/New_York"] + s["dst_switch_dates"]["Europe/London"]))
        for d in sw:
            dd = _dt.date.fromisoformat(d)
            for sess in SESSIONS:
                ii = inst[inst.session == sess.key]
                for off in (-3, -1, 1, 3):
                    k = int((dd + _dt.timedelta(days=off)).strftime("%Y%m%d"))
                    r = ii[ii.datekey == k]
                    if len(r):
                        r = r.iloc[0]
                        dst_rows.append({"switch": d, "session": sess.key, "local_date": k, "S_et": r.S_et,
                                         "E_et": r.E_et, "S_utc": r.S_utc, "method": METHOD_NAME[int(r.method)],
                                         "fin_bar": int(r.fin_bar)})
    s["dst_weeks"] = dst_rows
    return s


def _default_out(src: Any, sym: str, tfm: int, bars: Optional[int], skip: Optional[int], tag: str = "") -> str:
    base = os.path.basename(str(src)) if not isinstance(src, (tuple, list)) else f"{src[0]}_{src[1]}"
    base = re.sub(r"\.csv(\.gz)?$", "", base)
    stem = base if _DATA_ID.match(base) else f"{sym}_{tfm}"
    name = f"{REFERENCE}_{stem}"
    if bars:
        name += f"_b{bars}"
    if skip:
        name += f"_s{skip}"
    if tag:
        name += f"_{tag}"
    return os.path.join(HERE, "out", name + ".csv.gz")


EXACT_COLUMNS = ["sessIn", "sessFinH", "sessFinL", "sessFinCode", "sessFinHx", "sessFinLx", "sessFinEA"] + \
    [f"{c}_{s.key}" for s in SESSIONS for c in ("sessH", "sessL", "sessX")] + \
    ["slotIdx", "thinWin", "brkN", "brkK1", "brkK2", "brkK3", "brkT1", "brkT2", "brkT3", "brkT",
     "evDecision", "evEntry1", "evEntry2", "evInH", "ev", "evList", "evParsed", "evRejected", "hole"]


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path, as run_pinets.mjs --data")
    ap.add_argument("--tf", help="chart timeframe as run_pinets.mjs --tf (default: from the data id)")
    ap.add_argument("--symbol", help="run_pinets.mjs preset (default: from the data id)")
    ap.add_argument("--symbol-info", metavar="FILE.json",
                    help="as run_pinets.mjs --symbol-info: override syminfo fields (type, prefix, ...); without "
                         "--symbol the base is the harness's generic futures info with an empty prefix")
    ap.add_argument("--bars", type=int, help="END row index, as run_pinets.mjs --bars (0 = all)")
    ap.add_argument("--skip", type=int, help="drop the first K rows, as run_pinets.mjs --skip")
    ap.add_argument("--ltf", help="the series the PineTS run gets as --lower FILE@TF (data id or path), e.g. NQ_5m; "
                                  "omit when the run has no --lower (straddled instances are then APPROX)")
    ap.add_argument("--ltf-tf", type=int, default=30, help="R7 ltfTf in minutes (ARCH §16.1: 30 for :30 boundaries)")
    ap.add_argument("--truth", help="1m data id for the E8 truth cross-check (e.g. NQ_1m); summary only")
    ap.add_argument("--events", help="event-list text file (the input.text_area value); default: empty list")
    ap.add_argument("--params", default="{}",
                    help='JSON: {"H": 60, "template": "CME|FX|CRYPTO|EQUITY|null", "k_rule": "trading|calendar", '
                         '"exact_rule": "straddle|grid", "empty_instances": "skip|na", "tz_rule": "zoneinfo|pinets", '
                         '"accept_f_alias": false, '
                         '"unknown_tier_as_a": false, "cme_requires_prefix": true, "ahead_rule": "end|start", '
                         '"over_cap": "reject|drop", "hole_rule": "template|dt", '
                         '"gap_min": 30, "gap_tol": 30, '
                         '"truth_clean": true, "ltf_native_tf": 5, "symbol_info": {...}}')
    ap.add_argument("--out", help="output .csv.gz (default out/ref_s6_sessions_<data id>[_bN][_sK][_tag].csv.gz)")
    ap.add_argument("--tag", default="", help="suffix for the default output name (e.g. ltf, ev3)")
    ap.add_argument("--check-pinets", metavar="OUT.json",
                    help="S6 gap acceptance on a run_pinets.mjs output: run gap_check_bars on its brkK1 plot (same "
                         "--data/--bars/--skip as that run); exit 0 PASS, 1 FAIL, 2 cannot check")
    ap.add_argument("--k1-title", default="brkK1", help="Pine plot title of k_1 for --check-pinets (default brkK1)")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    params = json.loads(open(a.params).read() if os.path.isfile(a.params) else a.params)
    known = {"H", "template", "k_rule", "exact_rule", "tz_rule", "accept_f_alias", "unknown_tier_as_a", "empty_instances",
             "cme_requires_prefix", "ahead_rule", "over_cap", "hole_rule", "gap_min", "gap_tol", "truth_clean",
             "ltf_native_tf", "symbol_info"}
    unknown = set(params) - known
    if unknown:
        ap.error(f"unknown --params keys: {sorted(unknown)}")
    if a.symbol_info:
        with open(a.symbol_info, "r", encoding="utf-8") as fh:
            file_info = json.load(fh)
        # run_pinets.mjs loadSymbolInfo: --symbol preset (or, without --symbol, the generic base: futures, no prefix)
        base = {} if a.symbol else {"type": "futures", "prefix": "", "timezone": "America/Chicago",
                                    "session": "1700-1600"}
        params["symbol_info"] = {**base, **dict(params.get("symbol_info") or {}), **file_info}
    ev_text = None
    if a.events:
        with open(a.events, "r", encoding="utf-8") as fh:
            ev_text = fh.read()
    out, summary, chart, inst = compute(a.data, a.tf, a.symbol, a.bars, a.skip, ltf=a.ltf, ltf_tf=a.ltf_tf,
                                        truth=a.truth, events_text=ev_text, params=params)
    path = a.out or _default_out(a.data, summary["symbol"], summary["chart_tf_min"], a.bars, a.skip, a.tag)
    inputs = summary.pop("_inputs")
    if a.events:
        inputs.append({"path": os.path.relpath(os.path.abspath(a.events), rc.REPO),
                       "sha256": rc.sha256_file(a.events), "role": "event list (input.text_area value)"})
    sess_cols = [c for c in EXACT_COLUMNS if c.startswith("sess")]
    warmup = {c: (summary["sessions_warmup_bars"] if c in sess_cols and c != "sessIn" else 0) for c in EXACT_COLUMNS}
    meta = {
        "inputs": inputs,
        "reference": REFERENCE,
        "step": "S6",
        "params": {"chart_tf_min": summary["chart_tf_min"], "symbol": summary["symbol"], "template": summary["template"],
                   "H": summary["H"], "ltf": a.ltf, "ltf_tf": a.ltf_tf, "events": a.events, "bars": a.bars,
                   "skip": a.skip, **params},
        "formulas": ["ARCH §3.1 rows 12/14, §11.2-§11.3, §15 rules 6-7, §16.1 R7; MATH F-06, F-17, F-23, F-24, F-25",
                     "ARCH §20.2 rulings R-25 (HOLE), R-26 (ahead_rule end), R-27 (trading k), R-28, R-30",
                     "E8 B.2/B.4/D.2 (A1 bar-open, A5 intrabars); E12 C3/C5 (+R10 sketch); E4 tod_bucket"],
        "exact_columns": EXACT_COLUMNS,
        "warmup": warmup,
        "summary": summary,
    }
    rc.write_outputs(out, path, meta)
    stem = path[:-len(".csv.gz")] if path.endswith(".csv.gz") else path
    with open(stem + ".summary.json", "w") as fh:
        json.dump(rc._jsonable(summary), fh, indent=1, sort_keys=False, default=str)
    if len(inst):
        inst.to_csv(stem + ".instances.csv.gz", index=False, compression={"method": "gzip", "mtime": 0},
                    lineterminator="\n", na_rep="")
    if not a.quiet:
        print(f"wrote {path} ({len(out)} rows; input sha256 {summary['input_sha256'][:16]}...; template "
              f"{summary['template']}; H {summary['H']})")
        for k, v in summary["sessions"].items():
            print(f"  {k:7} inst={v['instances']:4} fin={v['finalised']:4} grid={v['grid']:4} r7={v['r7']:4} "
                  f"approx={v['approx']:4} empty={v['empty_value']} partial={v['partial']} lag={v['fin_lag_min']}")
        g = summary["gap_check"]
        b = g.get("bar_check", {})
        if b.get("evaluated"):
            print(f"  gap acceptance (bars): days {b['trading_days']}, matched {b['days_matched']} "
                  f"({b['share_all_days']:.4f}); listed {b['days_listed']}; share of unlisted days "
                  f"{b['share_unlisted_days']:.4f} -> {'PASS' if b['pass'] else 'FAIL'}; failing unlisted "
                  f"{b['failing_unlisted_days']}")
        if g.get("evaluated"):
            print(f"  gaps: days {g['trading_days']} matched {g['days_matched']} ({g['share_days_matched']:.4f}); "
                  f"excl. {g['days_listed_unpredicted']} listed days {g['share_days_matched_excl_listed']:.4f}; "
                  f"predicted {g['predicted_matched']}/{g['predicted_breaks']}, observed {g['observed_matched']}/"
                  f"{g['observed_gaps']}")
        print(f"  events kept {summary['events']['parse']['kept']}, rejected {len(summary['events']['parse']['rejected'])}")
        print(f"  HOLE bars {summary['hole']['bars']}")
        if summary.get("truth"):
            for k, v in summary["truth"]["per_session"].items():
                print(f"  truth {k:7} exact {v['exact']['equal']}/{v['exact']['n']}  approx {v['approx']['equal']}/"
                      f"{v['approx']['n']}")
    if a.check_pinets:
        return check_pinets_gaps(a.check_pinets, out, summary, a.k1_title, int(params.get("gap_min", 30)))
    return 0


def check_pinets_gaps(path: str, ref_out: pd.DataFrame, summary: Dict[str, Any], k1_title: str = "brkK1",
                      min_gap_min: int = 30) -> int:
    """BUILD_PLAN S6 acceptance 3 on the Pine output: gap_check_bars on the PineTS brkK1 plot, bars aligned by time
    with the reference run of the same data. Prints the verdict; returns 0 PASS, 1 FAIL, 2 cannot check."""
    try:
        with open(path) as fh:
            js = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"check-pinets: cannot read {path}: {e}")
        return 2
    plots = js.get("plots", {})
    if k1_title not in plots:
        print(f"check-pinets: no plot titled {k1_title!r}; plots: {sorted(plots)[:40]}")
        return 2
    sha = (js.get("meta") or {}).get("data_sha256")
    if sha and sha != summary["input_sha256"]:
        print(f"check-pinets: data sha256 differs (pinets {sha[:16]}..., reference {summary['input_sha256'][:16]}...)")
        return 2
    tp = np.asarray(js["times"], dtype=np.int64)
    k1 = np.array([np.nan if v is None else float(v) for v in plots[k1_title]], dtype=float)
    ref_t = ref_out["time"].to_numpy(np.int64)
    if not np.array_equal(tp, ref_t):
        print(f"check-pinets: bar times differ from the reference run ({len(tp)} vs {len(ref_t)} bars); use the "
              "same --data/--bars/--skip")
        return 2
    ref = summary["gap_check"].get("bar_check", {})
    res = gap_check_bars(tp, summary["chart_tf_min"], k1, summary["template"], min_gap_min=min_gap_min,
                         listed_days=ref.get("listed_days", []))
    if not res.get("evaluated"):
        print("check-pinets: not evaluated (no template)")
        return 2
    print(f"check-pinets {os.path.basename(path)} [{k1_title}]: days {res['trading_days']}, matched "
          f"{res['days_matched']}, listed {res['days_listed']}, share of unlisted days {res['share_unlisted_days']:.4f}"
          f" (required {res['share_required']}) -> {'PASS' if res['pass'] else 'FAIL'}")
    print(f"  reference: share {ref.get('share_unlisted_days')}, listed {ref.get('listed_days')}")
    print(f"  excused (reference-listed) days: {res['listed_days']}")
    print(f"  pine failing unlisted days: {res['failing_unlisted_days']}")
    diff = np.flatnonzero((np.isfinite(k1) & (k1 == 0)) != (np.isfinite(ref_out['brkK1'].to_numpy(float))
                                                          & (ref_out['brkK1'].to_numpy(float) == 0)))
    print(f"  bars where Pine and reference disagree on 'break right after this bar': {len(diff)}"
          + (f" (first: {[ _local_iso(int(tp[i]), 'America/New_York') for i in diff[:5]]})" if len(diff) else ""))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
