#!/usr/bin/env python3
"""ref_s16_alerts: the independent Python reference for BUILD_PLAN step S16 (M24 DOL alerts, classes 8-15, the
scope rules R1/R2, the data-quality subsystems of ARCH §20.2 R-106 item 12, R-111's non-standard-chart gating).

What the S16 card's behavioural acceptance checks (BUILD_PLAN "### S16 · M24 DOL alerts", "Acceptance") and what
this module supplies:
  * "from the alert records, no (class, side, key) fires again on the next 10 engine bars, and no class fires on 4 of
    5 consecutive engine bars (X-ALERT; DEV-58)"                       -> check_records();
  * "class 8 fires exactly on the engine bars where X-DOL's rules (a)-(c) hold ... including a key change at an
    unchanged price and a held-back change announced later, and class 9 exactly where the previous bar's shown target
    is traded through by one tick with the probe's trade-through destination 7, 8 or 12, less the bars its held mask
    lists"                                                            -> simulate() (incremental) and
                                                                         class8_bruteforce() (a second code path);
  * "classes 10, 11 and 12 fire exactly on the sides whose selected destination is 8 (with a rank at t-1), 9 and 10,
    less the bars the held mask lists"                                -> simulate();
  * "the data-quality suffix of every message equals the words of the worst subsystem decoded from the probe's
    dqCode on that bar ... and is absent when every subsystem is OK" -> decode_dq(), worst_subsystem(), dq_words(),
                                                                         check_message(expected_suffix=...);
  * "a 1h fixture with a tier-A event at 14:45 alerts class 13 on the bar closing 14:00 (R-85)"
                                                                      -> scenario "class13_1h";
  * "class 14 fires exactly on the engine bars where the probe's dqCode shows a subsystem moving from OK or WARMING to
    DEGRADED or BLOCKED, less the bars the held mask lists: once on a run with the default EMPTY event list, never on a
    run with a current list ... and again after a recovery"           -> simulate(); scenarios "class14_*";
  * "a string scan finds "not a trade signal" and a type tag in every message, and the formation date in every
    message that names a target ... no "edge", "win rate", "accuracy", "BUY" or "SELL", and no "," inside a printed
    price (R-51, R-69)"; every line matches its class's exact text (ARCH §20.2 R-122, R-138, R-139)
                                                                      -> check_message(), check_template(),
                                                                         check_condition_message(), scan_harness();
  * "parity with the pre-built reference" (the card's Acceptance, R-132's probe titles)
                                                                      -> the `probe --preset s16 --require-pass`
                                                                         command (usage card §7);
  * "rate report (reported, no threshold; DEV-58): per class ... fires per 1,000 engine bars, held events, deferred
    class 8 announcements, and the longest run of engine bars on which the shown (side, key) differs from the last
    announced one"                                                    -> rates() (and the `probe` command, which
                                                                         reproduces DEV-58's simulator numbers on the
                                                                         S10 T5 probe runs).

Sources (written from these only; INDEPENDENCE: never from apex/APEX_ULTIMATE.pine or its snapshots):
  CARD = apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md "### S16 · M24 DOL alerts" (class table,
         "Bundled alert()", "Where", "Data-quality subsystem states", R-111 note, "Display toggles", "Scope rules",
         "Toggles", "Acceptance");
  ARCH = apex/APEX_ARCHITECTURE.md header "Binding user decision (2026-12-17 ...)" (class 8 OFF), §14 with its R-106
         note, §15 rules 8, 10, 14, §7.2 (type tags), §20.2 R-5, R-7, R-19, R-51, R-69, R-73, R-74, R-85, R-92,
         R-106 items 6 and 12 (with the 2026-12-17 amendment), R-111, R-116, and the S16 alert rulings R-122…R-141
         (2026-12-18), which settle every open question of the usage card's §8;
  VP   = apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md §1.2 X-ALERT, DEV-57 (class 14, VP-H3 (d)), DEV-58
         (R1, R2, keys, X-DOL (a)-(c), simulator numbers), DEV-59 (g) (R-111 strings), DEV-71 (class 8 OFF);
  DOL  = apex/APEX_DOL_SPECIFICATION.md §5.4 (destinations 7-13; live states 4, 5, 6, 11);
  REG  = apex/APEX_FEATURE_REGISTRY.md INT-01 (event list lines "YYYY-MM-DD HH:MM T", New York; list states);
         BUILD_PLAN S6 card ("STALE = every listed event lies in the past", instant per R-131); lint_apex.sh L-WORDS
         (the banned-word list, read only);
  v2   = indicators/dol_engine.pine L2296, L2305 (class 15 "New iFVG", the card's "v2 L2296, L2305 kept").

Former DESIGN-SILENT choices, each now ruled in ARCH §20.2 (2026-12-18); the reference follows the ruling:
  D1  message texts (R-122): one exact line per class (TEMPLATES); check_template() matches each line exactly and
      checks side, liquidity word, detail words and price decimals; check_message() adds the property scan.
  D2  the data-quality suffix ends every line of the bar (R-123); lines are joined with "\n" (BUNDLE_SEP).
  D3  order (R-124): classes 8-15; inside a class ▲ (side +1) before ▼; class 13 by event time; class 14 by j.
  D4  the warming counters print n = bar_index (R-126): "○ warming <n>/513 [L1]" while bar_index < 513;
      counter_base stays 0 (a non-zero base is a diagnostic only).
  D5  R-111's AND comes after the scope rules (R-127): R1 keys, R2 history and class 8's announced key run on the
      engine flags; only the output flags (and the alert mask) of classes 8-12 and 15 are ANDed with std_chart; the
      held mask is not.
  D6  class 13 (R-128): an event is used up on its FIRST in-window engine bar, fired or held; never retried.
      Tiers A and A-FOMC count, B never (R-141).
  D7  the probe's masks use bit (class - 8): class 8 -> 1, 9 -> 2, ..., 15 -> 128; both are 0 on a bar that is not
      an engine bar (R-129).
  D8  events list state when derived (synthetic inputs only; probe runs decode dqCode): EMPTY with no event; STALE
      when every listed event time < the bar's OPEN `time` (R-131, the built S6 rule); else OK.
  D9  class 8 deferral is counted per episode (R-136): a maximal run of engine bars with one shown (side, key) that
      began with (a) true; a target that changes and comes back starts a new episode.
  D10 class 9 reads the destination of the side shown at t-1 (to_up / to_dn); the probe exports both sides
      ("s16 bestToUp", "s16 bestToDn"), R-125.
  D11 keys (R-132): classes 10-12 (class, side, selKind, selTk, selFt); class 15 (15, side, the inverted FVG's formT);
      class 9 (9, σ(t-1), the key of T_σ(t-1)).
  D12 rounding (R-137): prices half up to the mintick and the ATR distance half up to 0.1 on the shortest repr; a
      Pine line one step off on an exact tie is a "rounding tie", reported, not failed; the scan checks format only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import gzip
import hashlib
import io
import json
import math
import os
import random
import re
import subprocess
import sys
from collections import deque
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover - tzdata missing
    NY = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))

# --------------------------------------------------------------------------------------------------------------------
# Constants (each with its source)
# --------------------------------------------------------------------------------------------------------------------
CLASSES = (8, 9, 10, 11, 12, 13, 14, 15)          # CARD class table; ARCH §14 R-106 note
CLASS_NAMES = {8: "New DOL target", 9: "DOL target reached", 10: "Liquidity sweep", 11: "Reclaim",
               12: "Accepted beyond", 13: "Tier-A event ahead", 14: "Data quality warning", 15: "New iFVG"}
# Defaults: class 8 OFF (ARCH header, user decision 2026-12-17 EP-5; R-106 amendment; VP DEV-71); class 9 ON; 10-15 OFF.
DEFAULT_TOGGLES = {8: False, 9: True, 10: False, 11: False, 12: False, 13: False, 14: False, 15: False}
STD_GATED = frozenset({8, 9, 10, 11, 12, 15})     # R-111: classes 8-12 and 15 ANDed with stdChart; 13, 14 unchanged
R1_SCOPE = 10        # VP DEV-58 (R1): a fired (class, side, key) does not fire on the next 10 engine bars
R2_LOOKBACK = 4      # VP DEV-58 (R2): a class that fired on 3 of the previous 4 engine bars does not fire
R2_LIMIT = 3
REACHED_DEST = frozenset({7, 8, 12})              # R-106 item 6: L7 (->7), L6 (->8), Z3 (->12); Z4 (->11) is not
LIVE_STATES = frozenset({4, 5, 6, 11})            # R-106 item 6 / DOL §5.4
SEL_DEST = {10: 8, 11: 9, 12: 10}                 # CARD: evReject (->8, ranked at t-1), evReclaim (->9), evAccept (->10)
TIER_A = frozenset({"A", "A-FOMC"})               # REG INT-01 tiers; R-85 class 13 reads tier-A events
C13_MIN_MS = 30 * 60 * 1000                       # R-85: 0 <= e - time_close <= max(30 min, chart TF)
BUNDLE_SEP = "\n"                                 # D2
SIDES = (1, -1)                                   # D3: ▲ before ▼

# Data quality (R-106 item 12; R-73 codes; built constants DQ_OK 10, DQ_DEGRADED 11, DQ_BLOCKED 13, DQ_WARMING 12)
OK, DEGRADED, BLOCKED, WARMING = 0, 1, 2, 3
STATE_NAMES = {OK: "OK", DEGRADED: "DEGRADED", BLOCKED: "BLOCKED", WARMING: "WARMING"}
SEVERITY = {OK: 10, DEGRADED: 11, WARMING: 12, BLOCKED: 13}   # "the largest built constant": BLOCKED > WARMING > DEGRADED
SUBSYS = ("price", "volatility", "chart type", "events", "volume", "feed")   # R-73 slot order j = 0..5 (R-106 item 12)
J_PRICE, J_VOL, J_CHART, J_EVENTS, J_VOLUME, J_FEED = range(6)
C14_SUBSYS = (J_VOL, J_CHART, J_EVENTS, J_VOLUME)  # R-106 item 6: price and feed never raise class 14
WARM_BARS = 513      # R-106 item 12: `warm` = bar_index >= WARM_BARS
WV_FROM = 99         # R-106 item 12: `vWarm` = bar_index >= WV_FROM
SLOT_WARM = 5        # R-106 item 12: k = s09.slotMin, "<k>/5 sessions"

WORDS_CHART = "● non-standard chart: DOL off [L1]"                     # R-111; VP DEV-59 (g)
WORDS_EVENTS = "◐ event risk unknown [L1]"                             # R-106 item 12
WORDS_VOLUME_DEG = "◐ volume unavailable [L1]"
WORDS_FEED = "◐ no new candle: market closed or data late [L1]"   # live bar only; never in the suffix
NOT_SIGNAL = "not a trade signal"                                      # R-106 item 6; R-108

# Message parts (R-122). {g} = ▲/▼, {liq} = BSL/SSL (R-134), {px} = price via format.mintick, {date} = formation
# date (NY). PHRASES are the decisive words of each class's first segment.
PHRASES = {8: "new target", 9: "target reached", 10: "liquidity sweep", 11: "reclaim", 12: "accepted beyond",
           13: "tier-A event ahead", 14: "data quality warning", 15: "new iFVG"}
DETAIL = {10: {1: "traded above and closed back below", -1: "traded below and closed back above"},   # R-122 (DOL L6)
          11: {1: "closed back below after closing above", -1: "closed back above after closing below"},  # L8, L10
          12: {1: "3 closes above", -1: "3 closes below"}}                                             # L9
C14_WHAT = {(J_CHART, BLOCKED): "non-standard chart type", (J_EVENTS, DEGRADED): "no current event list",
            (J_VOLUME, DEGRADED): "no volume data"}                    # R-122, R-130: the only moves item 12 allows
# R-139: the eight alertcondition titles (final at S20) and constant messages, exactly.
COND_MESSAGES = {
    8: ("APEX DOL new target", 'APEX DOL new target · {{ticker}} {{interval}} · side {{plot("DOL side −1/0/+1 '
        '[K2·L4]")}} (1 above, -1 below) · price {{plot("DOL price [L1]")}} [L1] · not a trade signal'),
    9: ("APEX DOL target reached", "APEX DOL target reached · {{ticker}} {{interval}} · the target shown on the "
        "previous bar was traded through (a zone: entered) by one tick [L3] · not a trade signal"),
    10: ("APEX liquidity sweep", "APEX liquidity sweep · {{ticker}} {{interval}} · a nearby level was traded through "
         "and the bar closed back [L3] · not a trade signal"),
    11: ("APEX reclaim", "APEX reclaim · {{ticker}} {{interval}} · price closed back across a level it had closed "
         "beyond [L3] · not a trade signal"),
    12: ("APEX accepted beyond", "APEX accepted beyond · {{ticker}} {{interval}} · 3 closes beyond a level [L3] · "
         "not a trade signal"),
    13: ("APEX tier-A event ahead", "APEX tier-A event ahead · {{ticker}} {{interval}} · a tier-A event from your "
         "list is due soon [L1] · not a trade signal"),
    14: ("APEX data quality warning", "APEX data quality warning · {{ticker}} {{interval}} · a data source became "
         "unavailable [L1] · not a trade signal"),
    15: ("APEX new iFVG", "APEX new iFVG · {{ticker}} {{interval}} · a gap was closed through and flipped [L3] · "
         "not a trade signal"),
}
COND_BY_MSG = {m: c for c, (_t, m) in COND_MESSAGES.items()}


# --------------------------------------------------------------------------------------------------------------------
# Formatting (R-51: format.mintick with no thousands separator, U+2212 minus, ATR to 1 decimal, New York clock)
# --------------------------------------------------------------------------------------------------------------------
def _dec(x: Any) -> Decimal:
    return Decimal(repr(float(x))) if not isinstance(x, Decimal) else x


def mintick_places(mintick: float) -> int:
    e = _dec(mintick).normalize().as_tuple().exponent
    return max(0, -int(e))


def fmt_price(x: Optional[float], mintick: float = 0.25) -> str:
    """str.tostring(x, format.mintick): rounded to the nearest mintick (ties up, as math.round_to_mintick), printed with
    the mintick's decimals, no thousands separator; a negative value carries U+2212 (R-51)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    mt = _dec(mintick)
    q = (_dec(x) / mt).to_integral_value(rounding=ROUND_HALF_UP) * mt
    places = mintick_places(mintick)
    q = q.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    s = format(q, "f")
    if q == 0:
        s = s.lstrip("-")
    return s.replace("-", "\u2212")


def fmt_1dp(x: float) -> str:
    """One decimal, half up on the shortest repr (DOCS-SILENT: Pine's "0.0" rounding mode); U+2212 minus."""
    q = _dec(x).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    s = format(q, "f")
    if q == 0:
        s = s.lstrip("-")
    return s.replace("-", "\u2212")


#: R-169: hours added to a formation time before its date is formatted in New York, per session template of the run, so
#: the printed date is the trading date (the CME day opens at 18:00 NY, the FX day at 17:00 NY). The keys are every value
#: the template can take; an unknown one is an error, never "no shift". Crypto dates are UTC dates. The script also gives
#: +6 h to a symbol of type index (pass "CME" for one) and uses the exchange's own date elsewhere (EQUITY here = a US stock).
DATE_SHIFT_H = {"CME": 6, "FX": 7, "CRYPTO": 0, "EQUITY": 0, "NONE": 0}


def ny_date(ms: Optional[int], sess_tpl: str) -> str:
    """R-122 <date> with R-169's shift: the trading date of a formation time under the run's session template."""
    if ms is None:
        return "n/a"
    return _dt.datetime.fromtimestamp(ms / 1000.0 + DATE_SHIFT_H[sess_tpl] * 3600, _dt.timezone.utc if sess_tpl == "CRYPTO" else NY).strftime("%Y-%m-%d")


def ny_clock(ms: int) -> str:
    return _dt.datetime.fromtimestamp(ms / 1000.0, NY).strftime("%H:%M")


def ny_datetime(ms: int) -> str:
    """R-122 <clock>: str.format_time(e, "yyyy-MM-dd HH:mm", "America/New_York")."""
    return _dt.datetime.fromtimestamp(ms / 1000.0, NY).strftime("%Y-%m-%d %H:%M")


def tf_label(tf_minutes: Optional[float]) -> str:
    """R-122 <tf>: seconds "<m>s"; minutes "<m/60>h" when m % 60 = 0, else "<m>m"; then "<m>D", "<m>W" (a monthly chart
    passes params["tf_label"] = "<m>M")."""
    if not tf_minutes:
        return ""
    x = float(tf_minutes)
    if x < 1:
        return f"{int(round(x * 60))}s"
    m = int(round(x))
    if m % 10080 == 0:
        return f"{m // 10080}W"
    if m % 1440 == 0:
        return f"{m // 1440}D"
    if m % 60 == 0:
        return f"{m // 60}h"
    return f"{m}m"


# --------------------------------------------------------------------------------------------------------------------
# Data-quality subsystems (R-106 item 12)
# --------------------------------------------------------------------------------------------------------------------
def encode_dq(states: Sequence[int]) -> int:
    """dqCode = sum_j c_j * 4^j (R-73 codes OK 0, DEGRADED 1, BLOCKED 2, WARMING 3); the feed slot is always 0."""
    code = 0
    for j, c in enumerate(states[:6]):
        if j == J_FEED:
            continue
        code += int(c) * (4 ** j)
    return code


def decode_dq(code: int) -> List[int]:
    return [(int(code) >> (2 * j)) & 3 for j in range(6)]


def worst_subsystem(states: Sequence[int], include_feed: bool = False) -> Tuple[int, int]:
    """(j, state) of the worst subsystem: the largest built constant (BLOCKED > WARMING > DEGRADED > OK). Ties go to the
    lowest j, except among DEGRADED subsystems, where the highest j wins (R-106 item 12 as corrected 2026-12-17,
    round 2). All OK -> (-1, OK). The alert suffix never considers the feed."""
    js = range(6) if include_feed else range(5)
    best_j, best_s = -1, OK
    for j in js:
        s = states[j]
        if s == OK:
            continue
        if best_j < 0 or SEVERITY[s] > SEVERITY[best_s]:
            best_j, best_s = j, s
        elif SEVERITY[s] == SEVERITY[best_s] and s == DEGRADED:
            best_j = j                                   # DEGRADED: the highest j wins
        # other ties: keep the lower j
    return best_j, best_s


def dq_words(j: int, state: int, *, bar_index: Optional[int] = None, warm: Optional[bool] = None,
             slot_min: Optional[int] = None, counter_base: int = 0) -> Optional[str]:
    """The chip's words for subsystem j in `state` (R-106 item 12; R-111). None when the state is OK. A combination the
    documents give no words for returns "UNSPECIFIED: ..." so a check can flag it."""
    if state == OK or j < 0:
        return None
    n = None if bar_index is None else int(bar_index) + counter_base
    if j == J_VOL and state == WARMING:
        if warm is None and bar_index is not None:
            warm = bar_index >= WARM_BARS
        if not warm:
            return f"○ warming {n}/{WARM_BARS} [L1]"
        if slot_min is not None and not (isinstance(slot_min, float) and math.isnan(slot_min)) and int(slot_min) < SLOT_WARM:
            return f"○ volatility slots {int(slot_min)}/{SLOT_WARM} sessions [L1]"
        return "○ volatility warming [L1]"
    if j == J_CHART and state == BLOCKED:
        return WORDS_CHART
    if j == J_EVENTS and state == DEGRADED:
        return WORDS_EVENTS
    if j == J_VOLUME and state == DEGRADED:
        return WORDS_VOLUME_DEG
    if j == J_VOLUME and state == WARMING:
        return f"○ volume warming {n}/{WV_FROM} [L1]"
    if j == J_FEED and state == DEGRADED:
        return WORDS_FEED
    return f"UNSPECIFIED: {SUBSYS[j]} {STATE_NAMES[state]}"


def _truthy(v: Any, default: bool) -> bool:
    if v is None:
        return default
    if isinstance(v, str):
        t = v.strip().lower()
        if t in ("", "na", "nan", "none", "null"):
            return default
        return t in ("1", "true", "yes", "y", "t")
    if isinstance(v, float) and math.isnan(v):
        return default
    return bool(v)


def events_state(events: Sequence[Mapping[str, Any]], t_open: Optional[int]) -> str:
    """D8 / R-131: EMPTY with no event; STALE when every listed event time is before the bar's open `time` (the built S6
    rule `evT.last() < time`); else OK. An event inside the bar keeps the list OK on that bar."""
    if not events:
        return "EMPTY"
    if t_open is not None and all(int(e["t"]) < t_open for e in events):
        return "STALE"
    return "OK"


_EVENT_LINE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}) (A-FOMC|A|B)")


def parse_event_lines(text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """REG INT-01 lines "YYYY-MM-DD HH:MM T" (America/New_York; tiers A-FOMC / A / B), separated by newlines or ";".
    Returns (events, rejected lines); a rejected line is never given a default tier (INT-01)."""
    evs: List[Dict[str, Any]] = []
    bad: List[str] = []
    for raw in re.split(r"[;\n]", text or ""):
        t = raw.strip()
        if not t:
            continue
        m = _EVENT_LINE_RE.fullmatch(t)
        if not m:
            bad.append(t)
            continue
        try:
            d = _dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)),
                             tzinfo=NY)
        except ValueError:
            bad.append(t)
            continue
        evs.append({"t": int(d.timestamp() * 1000), "tier": m.group(6)})
    return evs, bad


def dq_states_from_row(row: Mapping[str, Any], params: Mapping[str, Any]) -> List[int]:
    """The six subsystem states on an engine bar. A row with `dq_code` is decoded (the probe path); otherwise the
    states are derived from the raw flags (R-106 item 12)."""
    if row.get("dq_code") is not None:
        return decode_dq(int(row["dq_code"]))
    bi = row.get("bar_index")
    st = [OK] * 6
    # volatility: WARMING while `warm` is false or vState = WARMUP (-1)
    warm = row.get("warm")
    warm = (bi >= WARM_BARS if bi is not None else True) if warm is None else _truthy(warm, True)
    vwu = row.get("vstate_warmup")
    if vwu is None and row.get("vstate") is not None:
        vwu = int(row["vstate"]) == -1
    st[J_VOL] = WARMING if (not warm or _truthy(vwu, False)) else OK
    # chart type: BLOCKED on a non-standard chart (R-111 words); offline runs are standard
    st[J_CHART] = OK if _truthy(row.get("std_chart"), True) else BLOCKED
    # events: DEGRADED when the list is EMPTY or STALE
    evs = row.get("ev_state")
    if evs is None:
        t_open = row.get("time")
        if t_open is None and row.get("time_close") is not None and params.get("tf_minutes"):
            t_open = int(row["time_close"]) - int(round(float(params["tf_minutes"]) * 60000))
        evs = events_state(params.get("events") or [], t_open)
    st[J_EVENTS] = OK if str(evs).upper() == "OK" else DEGRADED
    # volume: DEGRADED when unavailable (feed weight 0, na(volume), or 50-bar sum of nz(volume) = 0); else WARMING while
    # vWarm is false; else OK
    avail = row.get("vol_avail")
    if avail is None:
        avail = True
        if row.get("wfeed") is not None and float(row["wfeed"]) == 0.0:
            avail = False
        if "volume" in row and (row["volume"] is None or (isinstance(row["volume"], float) and math.isnan(row["volume"]))):
            avail = False
        if _truthy(row.get("novol"), False):
            avail = False
    avail = _truthy(avail, True)
    vwarm = row.get("vwarm")
    vwarm = (bi >= WV_FROM if bi is not None else True) if vwarm is None else _truthy(vwarm, True)
    st[J_VOLUME] = DEGRADED if not avail else (WARMING if not vwarm else OK)
    # price OK on every engine bar; feed OK in engine state
    return st


# --------------------------------------------------------------------------------------------------------------------
# Row normalisation (CSV strings, JSON values, probe plots)
# --------------------------------------------------------------------------------------------------------------------
INT_FIELDS = {"time", "time_close", "bar_index", "t_side", "t_kind", "t_keytk", "t_formt", "to_up", "to_dn",
              "best_to", "dq_code", "slot_min", "vstate"} | {f"{p}_{s}" for p in ("sel_to", "sel_kind", "sel_keytk",
              "sel_formt", "ifvg_kind", "ifvg_keytk", "ifvg_formt") for s in ("up", "dn")}
FLOAT_FIELDS = {"t_price", "t_dist_atr", "t_top", "t_bot", "wfeed", "volume"} | {
    f"{p}_{s}" for p in ("sel_price", "ifvg_top", "ifvg_bot") for s in ("up", "dn")}
BOOL_FIELDS = {"engine", "std_chart", "warm", "vwarm", "vstate_warmup", "vol_avail", "novol", "sel_rank_up",
               "sel_rank_dn", "ifvg_up", "ifvg_dn"}


def _num(v: Any, kind: str) -> Any:
    if v is None:
        return None
    if isinstance(v, str):
        t = v.strip()
        if t == "" or t.lower() in ("na", "nan", "none", "null"):
            return None
        v = float(t)
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, float) and math.isnan(v):
        return None
    if kind == "int":
        return int(round(float(v)))
    return float(v)


def normalise_row(raw: Mapping[str, Any], i: int) -> Dict[str, Any]:
    r: Dict[str, Any] = {}
    for k, v in raw.items():
        if k in INT_FIELDS:
            r[k] = _num(v, "int")
        elif k in FLOAT_FIELDS:
            r[k] = _num(v, "float")
        elif k in BOOL_FIELDS:
            r[k] = None if v is None or (isinstance(v, str) and v.strip() == "") else _truthy(v, False)
        else:
            r[k] = None if (isinstance(v, str) and v.strip() == "") else v
    r.setdefault("bar_index", i)
    return r


def _key_of(row: Mapping[str, Any], pre: str, suf: str = "") -> Optional[Tuple]:
    """A level key (kind, keyTk, formT) (R-106 item 6: never the object id); falls back to an opaque key/hid."""
    k, t, f = row.get(f"{pre}kind{suf}"), row.get(f"{pre}keytk{suf}"), row.get(f"{pre}formt{suf}")
    if k is not None and t is not None and f is not None:
        return (int(k), int(t), int(f))
    for alt in (f"{pre}key{suf}", f"{pre}hid{suf}"):
        if row.get(alt) is not None:
            return ("id", str(row[alt]))
    return None


def key_str(key: Any) -> str:
    if key is None:
        return "-"
    if isinstance(key, tuple) and key and key[0] == "id":
        return f"id:{key[1]}"
    if isinstance(key, tuple):
        return ":".join(str(x) for x in key)
    return str(key)


def shown_target(row: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    side = row.get("t_side")
    if side not in (1, -1):
        return None
    key = _key_of(row, "t_")
    if key is None:
        return None
    return {"side": side, "key": key, "price": row.get("t_price"), "name": row.get("t_name"),
            "formt": row.get("t_formt"), "dist": row.get("t_dist_atr"), "top": row.get("t_top"), "bot": row.get("t_bot")}


# --------------------------------------------------------------------------------------------------------------------
# Messages (R-106 item 6; R-51; R-69; R-92; ARCH §7.2 type tags)
# --------------------------------------------------------------------------------------------------------------------
def _glyph(side: int) -> str:
    return "▲" if side == 1 else "▼"


def _liq(side: int) -> str:
    return "BSL" if side == 1 else "SSL"


def _head(params: Mapping[str, Any]) -> str:
    sym = params.get("symbol", "MNQ1!")
    tf = params.get("tf_label") or tf_label(params.get("tf_minutes"))
    return f"{sym} {tf}".strip()


def _level_part(side: int, price: Optional[float], name: Optional[str], formt: Optional[int],
                params: Mapping[str, Any]) -> str:
    mt = params.get("mintick", 0.25)
    nm = f"{name} " if name else ""
    return f"{_liq(side)} {fmt_price(price, mt)} · {nm}formed {ny_date(formt, params['sess_tpl'])}"


def _hit(t: Mapping[str, Any]) -> str:
    """R-153: one tick into a zone (KD_FVG_UP … KD_OB_DN, 2-5) enters it; one tick past a point level trades through it."""
    k = t.get("key")
    kind = k[0] if isinstance(k, tuple) and len(k) == 3 and not isinstance(k[0], str) else t.get("kind")
    return "zone entered" if kind is not None and 2 <= int(kind) <= 5 else "traded through"


def _c14_what(j: int, state: int) -> str:
    return C14_WHAT.get((j, state)) or f"UNSPECIFIED: {SUBSYS[j]} {STATE_NAMES[state]}"


def message(cls: int, cand: Mapping[str, Any], params: Mapping[str, Any], suffix: Optional[str]) -> str:
    """One class line, exactly as ARCH §20.2 R-122 fixes it (class 8 = R-106 item 6's worked example), then R-123's
    suffix. `suffix` is the worst subsystem's words or None."""
    h = _head(params)
    mt = params.get("mintick", 0.25)
    if cls == 8:
        t = cand["target"]
        s = f"APEX DOL {_glyph(t['side'])} new target · {h} · {_level_part(t['side'], t['price'], t['name'], t['formt'], params)}"
        s += f" · {fmt_1dp(abs(t['dist']))} ATR [L2]" if t.get("dist") is not None else " [L1]"
    elif cls == 9:
        t = cand["target"]
        how = f"{_hit(t)} [L3]"
        s = f"APEX DOL {_glyph(t['side'])} target reached · {h} · {_level_part(t['side'], t['price'], t['name'], t['formt'], params)} · {how}"
    elif cls in (10, 11, 12):
        o = cand["obj"]
        px = o.get("price")
        k = o.get("key")
        if px is None and isinstance(k, tuple) and len(k) == 3 and not isinstance(k[0], str):
            px = int(k[1]) * float(mt)                    # keyTk * mintick when the probe has no selPx
        s = (f"APEX {_glyph(cand['side'])} {PHRASES[cls]} · {h} · "
             f"{_level_part(cand['side'], px, o.get('name'), o.get('formt'), params)} · {DETAIL[cls][cand['side']]} [L3]")
    elif cls == 13:
        e = cand["event"]
        tier = str(e.get("tier") or "A").upper()
        s = f"APEX tier-A event ahead · {h} · tier {tier} at {ny_datetime(int(e['t']))} NY [L1]"
    elif cls == 14:
        s = f"APEX data quality warning · {h} · {_c14_what(cand['j'], cand['state'])} [L1]"
    elif cls == 15:
        o = cand["obj"]
        if o.get("bot") is not None and o.get("top") is not None:
            rng = f"{fmt_price(o['bot'], mt)}–{fmt_price(o['top'], mt)}"
        else:
            rng = fmt_price(o.get("price"), mt)
        s = f"APEX {_glyph(cand['side'])} new iFVG · {h} · {rng} · gap formed {ny_date(o.get('formt'), params['sess_tpl'])} · closed through [L3]"
    else:
        raise ValueError(cls)
    s += f" · {NOT_SIGNAL}"
    if suffix:
        s += f" · {suffix}"
    return s


def provisional_message(target: Mapping[str, Any], params: Mapping[str, Any]) -> str:
    """R-138: the opt-in provisional sweep's line on the displayed target (no data-quality suffix)."""
    h = _head(params)
    return (f"{PROV_PREFIX} APEX DOL {_glyph(target['side'])} target {_hit(target)} · {h} · "
            f"{_level_part(target['side'], target.get('price'), target.get('name'), target.get('formt'), params)} · "
            f"bar not closed · live · provisional [L1] · {NOT_SIGNAL}")


_TAG_RE = re.compile(r"\[(?:R|L[1-5]|K[1-4]·L[1-5]|L[1-5] · K[1-4])\]")
_DATE_RE = re.compile(r"formed \d{4}-\d{2}-\d{2}")
_COMMA_PRICE_RE = re.compile(r"\d,\d")
_ASCII_NEG_RE = re.compile(r"(^|[\s(·])-\d")
# "edge" in any form fails an alert message (verifier fix V1): the card's scan "finds no "edge"" and R-106 item 6 says
# "never "edge" wording"; R-51's "(not an edge)" was replaced by "not a trade signal". lint_apex.sh's allowed
# negations ("not an edge", "no edge", ...) govern source strings only, never a message.
_EDGE_RE = re.compile(r"(^|[^a-z])edge")
PROV_PREFIX = "PROVISIONAL"                       # card "Opt-in provisional sweep"; ARCH §14 table; X-ALERT
COND_TITLES = frozenset({"DOL side −1/0/+1 [K2·L4]", "DOL price [L1]"})   # the titles R-139 item 8 reads
_PLOT_RE = re.compile(r"\{\{plot\(\"([^\"]*)\"\)\}\}")
_PX = r"−?\d+(?:\.\d+)?"
_HEAD = r"(?P<sym>[^\s·]+)(?: (?P<tf>\d+[smhDWM]))?"
_DATE = r"\d{4}-\d{2}-\d{2}"
_NAME = r"(?:(?P<name>[^·\[\]]*?[^\s·\[\]]) )?"
_LEVEL = rf"(?P<liq>BSL|SSL) (?P<px>{_PX}) · {_NAME}formed (?P<date>{_DATE})"
_ENDT = r" · not a trade signal"
# R-122 (classes 8-15) and R-138 (provisional): the exact line of each class, before R-123's suffix.
TEMPLATES = {
    8: rf"APEX DOL (?P<g>[▲▼]) new target · {_HEAD} · {_LEVEL}(?: · (?P<d>\d+\.\d) ATR \[L2\]| \[L1\]){_ENDT}",
    9: rf"APEX DOL (?P<g>[▲▼]) target reached · {_HEAD} · {_LEVEL} · (?P<how>traded through|zone entered) "
       rf"\[L3\]{_ENDT}",
    10: rf"APEX (?P<g>[▲▼]) liquidity sweep · {_HEAD} · {_LEVEL} · (?P<how>[a-z ]+) \[L3\]{_ENDT}",
    11: rf"APEX (?P<g>[▲▼]) reclaim · {_HEAD} · {_LEVEL} · (?P<how>[a-z ]+) \[L3\]{_ENDT}",
    12: rf"APEX (?P<g>[▲▼]) accepted beyond · {_HEAD} · {_LEVEL} · (?P<how>3 closes (?:above|below)) \[L3\]{_ENDT}",
    13: rf"APEX tier-A event ahead · {_HEAD} · tier (?P<tier>A|A-FOMC) at (?P<date>{_DATE}) \d{{2}}:\d{{2}} NY "
        rf"\[L1\]{_ENDT}",
    14: rf"APEX data quality warning · {_HEAD} · (?P<what>non-standard chart type|no current event list|"
        rf"no volume data) \[L1\]{_ENDT}",
    15: rf"APEX (?P<g>[▲▼]) new iFVG · {_HEAD} · (?P<bot>{_PX})–(?P<top>{_PX}) · gap formed (?P<date>{_DATE}) · "
        rf"closed through \[L3\]{_ENDT}",
}
PROV_TEMPLATE = (rf"PROVISIONAL APEX DOL (?P<g>[▲▼]) target (?:traded through|zone entered) · {_HEAD} · {_LEVEL} · bar not closed · "
                 rf"live · provisional \[L1\]{_ENDT}")
_TPL_RE = {c: re.compile(t + r"(?: · (?P<sfx>.+))?") for c, t in TEMPLATES.items()}
_PROV_RE = re.compile(PROV_TEMPLATE)
ALL_WORDS_RE = re.compile("|".join(re.escape(w) for w in (WORDS_CHART, WORDS_EVENTS, WORDS_VOLUME_DEG)) +
                          r"|○ warming \d+/513 \[L1\]|○ volatility slots \d+/5 sessions \[L1\]|○ volatility warming \[L1\]"
                          r"|○ volume warming \d+/99 \[L1\]")


def _px_ok(txt: str, mintick: Optional[float]) -> bool:
    if mintick is None:
        return True
    places = mintick_places(mintick)
    frac = txt.split(".", 1)[1] if "." in txt else ""
    return len(frac) == places


def check_template(line: str, cls: Optional[int], *, provisional: bool = False, require_name: bool = False,
                   mintick: Optional[float] = None) -> List[str]:
    """R-122 / R-138: the line must be its class's exact text (then, for classes 8-15, R-123's suffix and nothing
    else). Checks the side glyph against BSL/SSL (R-134) and the detail words of classes 10-12, the decimals of every
    printed price when `mintick` is given (format only, R-137), a valid date, bot <= top for class 15, and a level
    name when `require_name` (the Pine always prints f_levelName)."""
    p: List[str] = []
    if provisional:
        m = _PROV_RE.fullmatch(line)
        if not m:
            return ["not R-138's provisional text (no suffix allowed)"]
        sfx = None
    else:
        if cls not in _TPL_RE:
            return ["unknown class: no R-122 template"]
        m = _TPL_RE[cls].fullmatch(line)
        if not m:
            return [f"not R-122's class {cls} text"]
        sfx = m.group("sfx")
        if sfx is not None and not ALL_WORDS_RE.fullmatch(sfx):
            p.append(f"text after 'not a trade signal' is not a data-quality suffix: {sfx!r}")
    gd = m.groupdict()
    g = gd.get("g")
    side = 1 if g == "▲" else (-1 if g == "▼" else 0)
    if gd.get("liq") is not None and gd["liq"] != ("BSL" if side == 1 else "SSL"):
        p.append(f"{g} with {gd['liq']} (R-134: BSL for ▲, SSL for ▼)")
    if cls in DETAIL and not provisional and gd.get("how") != DETAIL[cls][side]:
        p.append(f"class {cls} {g} detail {gd.get('how')!r}, R-122: {DETAIL[cls][side]!r}")
    if require_name and "name" in gd and not gd.get("name"):
        p.append("no level name before 'formed' (R-122 <name>)")
    for k in ("px", "bot", "top"):
        if gd.get(k) is not None and not _px_ok(gd[k], mintick):
            p.append(f"{k} {gd[k]!r} not printed to the mintick's decimals")
    if gd.get("date"):
        try:
            _dt.date.fromisoformat(gd["date"])
        except ValueError:
            p.append(f"invalid date {gd['date']!r}")
    if gd.get("bot") is not None and gd.get("top") is not None:
        if float(gd["bot"].replace("−", "-")) > float(gd["top"].replace("−", "-")):
            p.append("class 15 range printed top first")
    return p


def check_message(msg: str, cls: Optional[int] = None, *, names_target: Optional[bool] = None,
                  expected_suffix: Any = "skip", provisional: bool = False, template: bool = True,
                  require_name: bool = False, mintick: Optional[float] = None) -> List[str]:
    """The card's string scan on one message. Returns a list of problems (empty = pass).
    expected_suffix: "skip" (not checked), None (the worst subsystem is OK: no dq words may end the message), or the
    exact words the message must end with (VP-H3 (d), exact match).
    provisional=True: the opt-in provisional sweep's message (card "Opt-in provisional sweep"): it must start with
    "PROVISIONAL" instead of "APEX"; every other rule of the scan applies ("every message"; R-138).
    template=True (default) also requires the exact R-122 / R-138 text when the class is known (check_template)."""
    p: List[str] = []
    if provisional:
        if not msg.startswith(PROV_PREFIX):
            p.append("provisional message does not start with PROVISIONAL")
    elif not msg.startswith("APEX"):
        p.append("does not start with APEX (decisive words first)")
    if cls is not None and cls in PHRASES:
        first = msg.split(" · ")[0]
        if PHRASES[cls] not in first:
            p.append(f"class {cls} phrase {PHRASES[cls]!r} not in the first segment (decisive words first)")
    if NOT_SIGNAL not in msg:
        p.append("missing 'not a trade signal'")
    if not _TAG_RE.search(msg):
        p.append("missing a type tag")
    if names_target is None and cls is not None:
        names_target = cls in (8, 9, 10, 11, 12, 15)
    if names_target and not _DATE_RE.search(msg):
        p.append("names a level but carries no formation date (R-69)")
    w = msg.lower()
    if _EDGE_RE.search(w):
        p.append("'edge' wording (none allowed in a message, not even a negation)")
    if re.search(r"accuracy|win rate|winrate|win-rate", w):
        p.append("'accuracy'/'win rate' wording")
    if re.search(r"smart money|institutional|manipulat|stop hunt|stop-hunt|inducement|absorption|accumulation", w):
        p.append("L5 word")
    if re.search(r"high probability|high-probability|(^|[^a-z])strong([^a-z]|$)", w):
        p.append("'high probability'/'strong'")
    if re.search(r"(^|[^A-Za-z])(BUY|SELL)([^A-Za-z]|$)", msg):
        p.append("BUY/SELL")
    if "%" in msg:
        p.append("'%' in a message")
    if _COMMA_PRICE_RE.search(msg):
        p.append("',' inside a printed number")
    if _ASCII_NEG_RE.search(msg):
        p.append("ASCII '-' minus (U+2212 required)")
    if WORDS_FEED in msg or "no new candle" in msg:
        p.append("the feed's words in a confirmed-bar message")
    if expected_suffix != "skip":
        if expected_suffix is None:
            tail = msg.rsplit(" · ", 1)[-1] if " · " in msg else msg
            if ALL_WORDS_RE.fullmatch(tail) or tail.startswith("UNSPECIFIED"):
                p.append(f"dq suffix {tail!r} present while every subsystem is OK")
        elif not msg.endswith(" · " + expected_suffix):
            p.append(f"does not end with the dq words {expected_suffix!r}")
    if template and (provisional or cls in TEMPLATES):
        p += check_template(msg, cls, provisional=provisional, require_name=require_name, mintick=mintick)
    return p


# --------------------------------------------------------------------------------------------------------------------
# The engine (E16): class candidates, scope rules, gating, messages, bundle
# --------------------------------------------------------------------------------------------------------------------
DEFAULT_PARAMS: Dict[str, Any] = {
    "symbol": "MNQ1!", "sess_tpl": "CME", "tf_minutes": 5, "tf_label": None, "mintick": 0.25,
    "toggles": dict(DEFAULT_TOGGLES), "events": [], "rules": "R1R2", "counter_base": 0,
}


def _merge_params(params: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    p = dict(DEFAULT_PARAMS)
    p["toggles"] = dict(DEFAULT_TOGGLES)
    if params:
        for k, v in params.items():
            if k == "toggles" and v is not None:
                for c, on in v.items():
                    p["toggles"][int(c)] = bool(on)
            else:
                p[k] = v
    if params and params.get("symbol", DEFAULT_PARAMS["symbol"]) != DEFAULT_PARAMS["symbol"] and not params.get("sess_tpl"):
        raise ValueError(f"symbol {params['symbol']!r}: give its session template (sess_tpl), the dates depend on it (R-169)")
    if p["sess_tpl"] not in DATE_SHIFT_H:
        raise ValueError("sess_tpl must be " + ", ".join(DATE_SHIFT_H))
    if p["rules"] not in ("R1R2", "R1", "R2", "none"):
        raise ValueError("rules must be R1R2, R1, R2 or none")
    return p


def _sel_obj(row: Mapping[str, Any], s: str) -> Dict[str, Any]:
    return {"key": _key_of(row, "sel_", "_" + s), "price": row.get(f"sel_price_{s}"), "name": row.get(f"sel_name_{s}"),
            "formt": row.get(f"sel_formt_{s}")}


def simulate(rows: Sequence[Mapping[str, Any]], params: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Run M24 over per-bar rows (dicts; see the usage card for the fields). Returns {"bars": [...], "rates": {...},
    "params": {...}}. Each bar record: i, engine, n (engine-bar count, m17.nEng), time, flags (output flags per class,
    after the scope rules and R-111), mask, held (classes held by R1/R2), held_mask, fires (one per fired key), bundle
    (toggle-gated, None when nothing enters), ann8, dq_code, dq_states, worst (j, state), suffix, c8_pending."""
    p = _merge_params(params)
    use_r1 = p["rules"] in ("R1R2", "R1")
    use_r2 = p["rules"] in ("R1R2", "R2")
    tf_ms = int(round(float(p.get("tf_minutes") or 0) * 60000))
    ev_all = sorted((e for e in (p.get("events") or [])), key=lambda e: int(e["t"]))
    ev_a = [e for e in ev_all if str(e.get("tier", "A")).upper() in TIER_A]
    ev_seen: set = set()

    ann8: Optional[Tuple[int, Any]] = None
    key_last: Dict[Tuple, int] = {}                       # (class, side, key) -> engine bar it last fired
    hist = {c: deque(maxlen=R2_LOOKBACK) for c in CLASSES}  # fires on the previous 4 engine bars
    prev_t: Optional[Dict[str, Any]] = None
    prev_dq = [OK] * 6                                    # every subsystem counts as OK before the first engine bar
    n = -1
    out: List[Dict[str, Any]] = []
    # class 8 episode bookkeeping (D9)
    ep_key: Optional[Tuple[int, Any]] = None
    ep_start = -1
    ep_candidate = False
    ep_len = 0
    ep_announced = False
    ep_late = False
    episodes: List[Dict[str, Any]] = []
    run_unann = 0
    longest_unann = 0
    deferred = 0
    unknown_keys = {c: 0 for c in CLASSES}

    def close_episode() -> None:
        if ep_key is not None and ep_candidate:
            episodes.append({"start": ep_start, "len": ep_len, "announced": ep_announced, "late": ep_late})

    for i, raw in enumerate(rows):
        row = normalise_row(raw, i)
        engine = _truthy(row.get("engine"), True)
        rec: Dict[str, Any] = {"i": i, "time": row.get("time"), "engine": engine}
        if not engine:
            out.append(rec)
            continue
        n += 1
        rec["n"] = n
        tclose = row.get("time_close")
        if tclose is None and row.get("time") is not None and tf_ms:
            tclose = int(row["time"]) + tf_ms
        row = dict(row)
        row["time_close"] = tclose
        std = _truthy(row.get("std_chart"), True)
        # ---- data quality (R-106 item 12)
        dq = dq_states_from_row(row, p)
        dq_code = encode_dq(dq)
        wj, ws = worst_subsystem(dq)
        warm = row.get("warm")
        if warm is None and row.get("bar_index") is not None:
            warm = row["bar_index"] >= WARM_BARS
        suffix = dq_words(wj, ws, bar_index=row.get("bar_index"), warm=warm, slot_min=row.get("slot_min"),
                          counter_base=p["counter_base"])
        # ---- shown target and class 8's reset
        S = shown_target(row)
        sk = (S["side"], S["key"]) if S else None
        if sk is None:
            ann8 = None                                   # resets on an engine bar with no shown target
        # ---- candidates per class: list of dicts with "side", "key" (the R1 key without the class), payload
        cands: Dict[int, List[Dict[str, Any]]] = {c: [] for c in CLASSES}
        if sk is not None and sk != ann8:
            cands[8].append({"side": S["side"], "key": S["key"], "target": S})
        if prev_t is not None:
            sig = prev_t["side"]
            dest = row.get("to_up") if sig == 1 else row.get("to_dn")
            if dest is None and row.get("best_to") is not None:
                dest = row["best_to"]
            if dest is not None and int(dest) in REACHED_DEST:
                cands[9].append({"side": sig, "key": prev_t["key"], "target": prev_t, "dest": int(dest)})
        for side in SIDES:
            s = "up" if side == 1 else "dn"
            st = row.get(f"sel_to_{s}")
            if st is None:
                continue
            for cls, dest in SEL_DEST.items():
                if int(st) != dest:
                    continue
                if cls == 10 and not _truthy(row.get(f"sel_rank_{s}"), False):
                    continue                              # class 10 needs a rank at t-1 (R-51, R-92)
                o = _sel_obj(row, s)
                cands[cls].append({"side": side, "key": o["key"], "obj": o})
        if tclose is not None:
            win = max(C13_MIN_MS, tf_ms)
            for e in ev_a:
                et = int(e["t"])
                if et in ev_seen:
                    continue
                if 0 <= et - int(tclose) <= win:
                    ev_seen.add(et)                       # "the first engine bar ... once per event" (D6)
                    cands[13].append({"side": 0, "key": ("e", et), "event": e})
        for j in C14_SUBSYS:
            if prev_dq[j] in (OK, WARMING) and dq[j] in (DEGRADED, BLOCKED):
                cands[14].append({"side": 0, "key": ("j", j, row.get("time")), "j": j, "state": dq[j]})
        for side in SIDES:
            s = "up" if side == 1 else "dn"
            if _truthy(row.get(f"ifvg_{s}"), False):
                ft = row.get(f"ifvg_formt_{s}")
                # R-132: the class 15 key is (15, side, the inverted FVG's formT); without formT the key is unknown
                o = {"key": None if ft is None else ("ft", int(ft)), "top": row.get(f"ifvg_top_{s}"),
                     "bot": row.get(f"ifvg_bot_{s}"), "formt": ft, "price": row.get(f"ifvg_top_{s}")}
                cands[15].append({"side": side, "key": o["key"], "obj": o})
        # a candidate whose level key the input lacks gets a key unique to this bar (R1 cannot apply; counted)
        for c in CLASSES:
            for cd in cands[c]:
                if cd["key"] is None:
                    cd["key"] = ("bar", n)
                    unknown_keys[c] += 1
        # ---- scope rules (R1, R2), engine flags, held mask
        flags: Dict[int, bool] = {}
        held: Dict[int, int] = {}
        fired: Dict[int, List[Dict[str, Any]]] = {}
        for c in CLASSES:
            lst = cands[c]
            fired[c] = []
            if not lst:
                flags[c] = False
                continue
            r2_block = use_r2 and sum(hist[c]) >= R2_LIMIT
            nh = 0
            for cd in lst:
                k = (c, cd["side"], cd["key"])
                r1_block = use_r1 and k in key_last and n - key_last[k] <= R1_SCOPE
                if r2_block or r1_block:
                    nh += 1
                    cd["held_by"] = ("R2" if r2_block else "") + ("R1" if r1_block else "")
                else:
                    fired[c].append(cd)
            flags[c] = bool(fired[c])
            if nh:
                held[c] = nh
        # ---- bookkeeping on the engine flags
        for c in CLASSES:
            for cd in fired[c]:
                key_last[(c, cd["side"], cd["key"])] = n
            hist[c].append(1 if flags[c] else 0)
        if flags[8]:
            ann8 = sk
        # class 8 episodes (D9) and the unannounced run
        if sk != ep_key:
            close_episode()
            ep_key, ep_start, ep_len, ep_announced, ep_late = sk, n, 0, False, False
            ep_candidate = bool(cands[8])
        if sk is not None:
            ep_len += 1
            if flags[8]:
                if n > ep_start:
                    deferred += 1
                    ep_late = True
                ep_announced = True
        if sk is not None and sk != ann8:
            run_unann += 1
            longest_unann = max(longest_unann, run_unann)
        else:
            run_unann = 0
        # ---- output flags (R-111) and messages
        oflags = {c: (flags[c] and (std or c not in STD_GATED)) for c in CLASSES}
        fires = []
        for c in CLASSES:
            if not oflags[c]:
                continue
            for cd in fired[c]:
                fires.append({"cls": c, "side": cd["side"], "key": key_str(cd["key"]),
                              "text": message(c, cd, p, suffix)})
        bundle_lines = [f["text"] for f in fires if p["toggles"].get(f["cls"], False)]
        rec.update({
            "flags": [c for c in CLASSES if oflags[c]],
            "mask": sum(1 << (c - 8) for c in CLASSES if oflags[c]),
            "cand_mask": sum(1 << (c - 8) for c in CLASSES if cands[c]), "std": std,
            "held": sorted(held), "held_n": {c: held[c] for c in sorted(held)},
            "held_mask": sum(1 << (c - 8) for c in held),
            "fires": fires,
            "bundle": BUNDLE_SEP.join(bundle_lines) if bundle_lines else None,
            "ann8": None if ann8 is None else f"{ann8[0]}|{key_str(ann8[1])}",
            "shown": None if sk is None else f"{sk[0]}|{key_str(sk[1])}",
            "c8_pending": bool(sk is not None and sk != ann8),
            "dq_code": dq_code, "dq_states": dq, "worst": [wj, ws], "suffix": suffix,
        })
        out.append(rec)
        prev_t = S
        prev_dq = dq
    close_episode()
    res = {"bars": out, "params": _jsonable_params(p)}
    res["rates"] = rates(out, episodes=episodes, deferred=deferred, longest_unann=longest_unann, toggles=p["toggles"])
    for c in CLASSES:
        res["rates"]["classes"][str(c)]["unknown_keys"] = unknown_keys[c]
    return res


def _jsonable_params(p: Mapping[str, Any]) -> Dict[str, Any]:
    q = dict(p)
    q["toggles"] = {str(k): v for k, v in p["toggles"].items()}
    q["events"] = len(p.get("events") or [])
    return q


# --------------------------------------------------------------------------------------------------------------------
# Rates and X-ALERT checks
# --------------------------------------------------------------------------------------------------------------------
def fire_records(bars: Sequence[Mapping[str, Any]], *, output: bool = True) -> List[Tuple[int, int, int, str]]:
    """(n, class, side, key) for every fired key on an engine bar (output flags)."""
    recs = []
    for b in bars:
        if not b.get("engine", True) or "n" not in b:
            continue
        for f in b.get("fires", []):
            recs.append((b["n"], f["cls"], f["side"], f["key"]))
    return recs


def check_records(records: Iterable[Sequence[Any]], n_engine: Optional[int] = None) -> Dict[str, Any]:
    """X-ALERT on alert records (n = engine-bar count, class, side, key): R1 re-fires within 10 engine bars and R2
    windows (5 consecutive engine bars holding >= 4 fire bars of one class). Independent of simulate()."""
    recs = sorted((int(r[0]), int(r[1]), int(r[2]) if r[2] is not None else 0, str(r[3])) for r in records)
    last: Dict[Tuple[int, int, str], int] = {}
    refires = []
    bars_by_class: Dict[int, set] = {}
    for n, c, s, k in recs:
        kk = (c, s, k)
        if kk in last and n - last[kk] <= R1_SCOPE:
            refires.append({"n": n, "cls": c, "side": s, "key": k, "prev_n": last[kk]})
        last[kk] = n
        bars_by_class.setdefault(c, set()).add(n)
    windows = []
    for c, ns in sorted(bars_by_class.items()):
        for n0 in sorted(ns):
            for start in range(n0 - 4, n0 + 1):
                cnt = sum(1 for m in range(start, start + 5) if m in ns)
                if cnt >= 4:
                    windows.append({"cls": c, "start": start})
    # de-duplicate windows
    uniq = sorted({(w["cls"], w["start"]) for w in windows})
    return {"refires": refires, "windows_4of5": [{"cls": c, "start": s} for c, s in uniq],
            "pass": not refires and not uniq}


def compare_masks(res: Mapping[str, Any], pine_mask: Sequence[Any], pine_held: Optional[Sequence[Any]] = None,
                  limit: int = 20) -> Dict[str, Any]:
    """Compare the Pine's per-bar alert class bitmask (and held mask) with this reference, indexed by row.
    Two readings per class:
      exact   - the reference's output flag equals the Pine's bit (needs every key the scope rules read);
      literal - the card's acceptance wording for classes 9-15: the Pine fires exactly on the bars with a candidate
                (the trigger holds) less the bars the Pine's held mask lists, and holds only where a candidate
                exists. Class 8 is always read exactly (X-DOL (a)-(c) needs only the shown-target fields).
    Non-engine rows must carry 0 in both masks."""
    def bit(v: Any, c: int) -> bool:
        return v is not None and not (isinstance(v, float) and math.isnan(v)) and (int(v) >> (c - 8)) & 1 == 1
    out: Dict[str, Any] = {}
    for c in CLASSES:
        ex, lit, hwc, ne, hne = [], [], [], [], []
        pine_ns: set = set()
        for b in res["bars"]:
            i = b["i"]
            pm = pine_mask[i] if i < len(pine_mask) else None
            ph = pine_held[i] if pine_held is not None and i < len(pine_held) else None
            pf = bit(pm, c)
            if not b.get("engine", True):
                if pf:
                    ne.append(i)
                if bit(ph, c):
                    hne.append(i)                        # R-129: both masks are 0 off engine bars
                continue
            if pf:
                pine_ns.add(b["n"])
            rf = c in b["flags"]
            if pf != rf:
                ex.append({"i": i, "time": b["time"], "pine": pf, "ref": rf})
            if pine_held is not None and c != 8:
                cand = bool((b["cand_mask"] >> (c - 8)) & 1)
                want = cand and not bit(ph, c) and (c not in STD_GATED or b.get("std", True))   # R-111 gating
                if pf != want:
                    lit.append({"i": i, "time": b["time"], "pine": pf, "candidate": cand, "pine_held": bit(ph, c)})
                if bit(ph, c) and not cand:
                    hwc.append(i)
        # R2 on the Pine's own fires: windows of 5 consecutive engine bars holding >= 4 fire bars of this class
        win = sorted({st for n0 in pine_ns for st in range(n0 - 4, n0 + 1)
                      if sum(1 for m in range(st, st + 5) if m in pine_ns) >= 4})
        out[str(c)] = {"exact_mismatches": len(ex), "exact_first": ex[:limit],
                       "literal_mismatches": None if pine_held is None or c == 8 else len(lit),
                       "literal_first": lit[:limit], "held_without_candidate": len(hwc),
                       "fires_on_non_engine_rows": len(ne), "held_on_non_engine_rows": len(hne),
                       "pine_windows_4of5": len(win), "pine_windows_first": win[:limit]}
    out["pass_exact"] = all(out[str(c)]["exact_mismatches"] == 0 for c in CLASSES)
    out["pass_literal"] = None if pine_held is None else (
        out["8"]["exact_mismatches"] == 0 and all(out[str(c)]["literal_mismatches"] == 0
                                                  and out[str(c)]["held_without_candidate"] == 0 for c in CLASSES if c != 8))
    out["non_engine_bits"] = sum(out[str(c)]["fires_on_non_engine_rows"] + out[str(c)]["held_on_non_engine_rows"]
                                 for c in CLASSES)
    out["pine_windows_4of5"] = sum(out[str(c)]["pine_windows_4of5"] for c in CLASSES)
    return out


def compare_ann8(res: Mapping[str, Any], side: Sequence[Any], kind: Sequence[Any], keytk: Sequence[Any],
                 formt: Sequence[Any], limit: int = 20) -> Dict[str, Any]:
    """Class 8's announced (side, key) per engine bar: the probe's "s16 ann8 side/kind/keyTk/formT" (na when none)
    against this reference's ann8."""
    def v(a: Sequence[Any], i: int) -> Optional[int]:
        x = a[i] if i < len(a) else None
        return None if x is None or (isinstance(x, float) and math.isnan(x)) else int(round(float(x)))
    bad = []
    for b in res["bars"]:
        if not b.get("engine", True):
            continue
        i = b["i"]
        sd, kd, kt, ft = v(side, i), v(kind, i), v(keytk, i), v(formt, i)
        pine = None if sd in (None, 0) or None in (kd, kt, ft) else f"{sd}|{kd}:{kt}:{ft}"
        if pine != b.get("ann8"):
            bad.append({"i": i, "time": b["time"], "pine": pine, "ref": b.get("ann8")})
    return {"mismatches": len(bad), "first": bad[:limit]}


def rates(bars: Sequence[Mapping[str, Any]], *, episodes: Optional[List[Dict[str, Any]]] = None,
          deferred: int = 0, longest_unann: int = 0, toggles: Optional[Mapping[int, bool]] = None) -> Dict[str, Any]:
    eng = [b for b in bars if b.get("engine", True) and "n" in b]
    ne = len(eng)
    per: Dict[str, Any] = {}
    recs = fire_records(bars)
    chk = check_records(recs)
    for c in CLASSES:
        fire_bars = sum(1 for b in eng if c in b.get("flags", []))
        fire_keys = sum(1 for r in recs if r[1] == c)
        held_bars = sum(1 for b in eng if c in b.get("held", []))
        held_events = sum(b.get("held_n", {}).get(c, 0) for b in eng)
        per[str(c)] = {
            "name": CLASS_NAMES[c], "fire_bars": fire_bars, "fires": fire_keys,
            "per_1000_engine_bars": round(1000.0 * fire_bars / ne, 3) if ne else None,
            "per_bar": round(fire_bars / ne, 4) if ne else None,
            "held_bars": held_bars, "held_events": held_events,
            "windows_4of5": sum(1 for w in chk["windows_4of5"] if w["cls"] == c),
            "refires_10": sum(1 for r in chk["refires"] if r["cls"] == c),
            "in_bundle_bars": fire_bars if (toggles or DEFAULT_TOGGLES).get(c, False) else 0,
        }
    ep = episodes or []
    per["8"].update({
        "deferred": deferred,
        "episodes_candidate": len(ep),
        "announced_late": sum(1 for e in ep if e["announced"] and e.get("late")),
        "never_announced": sum(1 for e in ep if not e["announced"]),
        "never_announced_ge3": sum(1 for e in ep if not e["announced"] and e["len"] >= 3),
        "longest_unannounced_run": longest_unann,
    })
    bundles = sum(1 for b in eng if b.get("bundle"))
    return {"engine_bars": ne, "rows": len(bars), "bundled_alert_bars": bundles, "classes": per,
            "x_alert_pass": chk["pass"]}


# --------------------------------------------------------------------------------------------------------------------
# Second code path for class 8: X-DOL (a)-(c) read literally over the fire history (DEV-58)
# --------------------------------------------------------------------------------------------------------------------
def class8_bruteforce(shown: Sequence[Optional[Tuple[int, Any]]]) -> List[bool]:
    """shown[n] = the shown (side, key) on engine bar n or None. Class 8 fires on n exactly when (a) shown[n] differs
    from the last (side, key) class 8 announced (reset to none on a bar with no shown target), (b) that (side, key)
    did not fire class 8 on the previous 10 engine bars, (c) class 8 fired on at most 2 of the previous 4."""
    fires: List[bool] = []
    for n, s in enumerate(shown):
        # last announced: scan back to the latest fire, unless a no-target bar lies after it
        last = None
        for m in range(n - 1, -1, -1):
            if shown[m] is None:
                break
            if fires[m]:
                last = shown[m]
                break
        a = s is not None and s != last
        b = not any(fires[m] and shown[m] == s for m in range(max(0, n - R1_SCOPE), n))
        c = sum(1 for m in range(max(0, n - R2_LOOKBACK), n) if fires[m]) <= R2_LIMIT - 1
        fires.append(bool(a and b and c))
    return fires


# --------------------------------------------------------------------------------------------------------------------
# Input readers (CSV / JSON / JSONL / harness probe JSON)
# --------------------------------------------------------------------------------------------------------------------
def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _open_text(path: str) -> io.TextIOBase:
    if path.endswith(".gz"):
        return io.TextIOWrapper(gzip.open(path, "rb"), encoding="utf-8")
    return open(path, "r", encoding="utf-8")


def read_rows(path: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """CSV (header = field names), JSON (a list of rows, or {"rows": [...], "params": {...}}) or JSONL."""
    with _open_text(path) as fh:
        text = fh.read()
    base = path[:-3] if path.endswith(".gz") else path
    if base.endswith(".csv"):
        return [dict(r) for r in csv.DictReader(io.StringIO(text))], {}
    if base.endswith(".jsonl"):
        return [json.loads(l) for l in text.splitlines() if l.strip()], {}
    obj = json.loads(text)
    if isinstance(obj, list):
        return obj, {}
    return obj.get("rows", []), obj.get("params", {}) or {}


# Default plot titles of the S10 T5 probe (apex/APEX_TESTS/phase5/probes/S10_t5_probe.pine); the S16b probe adds
# fields whose titles are not fixed yet: pass them with --map field=title.
S10_PROBE_MAP = {"t_side": "t5 T side", "t_kind": "t5 T kind", "t_keytk": "t5 T keyTk", "t_formt": "t5 T formT",
                 "t_price": "t5 T price", "t_hid": "t5 T hid", "t_dist_atr": "DOL Dist ATR [L2]"}


# R-132 / R-140: the S16 alert probe's titles (apex/APEX_TESTS/phase5/probes/S16_alert_probe.pine), with the T5 probe's
# shown-target titles. `probe --preset s16` uses this map and compares "s16 alMask", "s16 alHeld" and "s16 ann8 …".
S16_PROBE_MAP = {**S10_PROBE_MAP,
                 "engine": "s16 engine", "n_eng": "s16 nEng", "to_up": "s16 bestToUp", "to_dn": "s16 bestToDn",
                 "sel_to_up": "s16 selTo up", "sel_to_dn": "s16 selTo dn",
                 "sel_rank_up": "s16 selRanked up", "sel_rank_dn": "s16 selRanked dn",
                 "sel_kind_up": "s16 selKind up", "sel_keytk_up": "s16 selTk up", "sel_formt_up": "s16 selFt up",
                 "sel_kind_dn": "s16 selKind dn", "sel_keytk_dn": "s16 selTk dn", "sel_formt_dn": "s16 selFt dn",
                 "ifvg_up": "s16 ifvg up", "ifvg_dn": "s16 ifvg dn",
                 "ifvg_formt_up": "s16 ifvgFt up", "ifvg_formt_dn": "s16 ifvgFt dn",
                 "dq_code": "s16 dqCode", "slot_min": "s16 slotMin"}
S16_COMPARE_TITLES = {"mask": "s16 alMask", "held": "s16 alHeld", "ann8_side": "s16 ann8 side",
                      "ann8_kind": "s16 ann8 kind", "ann8_keytk": "s16 ann8 keyTk", "ann8_formt": "s16 ann8 formT"}
S16_TITLES = tuple(sorted(set(v for k, v in S16_PROBE_MAP.items() if k not in S10_PROBE_MAP) |
                          set(S16_COMPARE_TITLES.values())))     # the 26 titles R-132 fixes


def rows_from_harness(path: str, field_map: Optional[Mapping[str, str]] = None,
                      use_hid: bool = False, base_map: Optional[Mapping[str, str]] = None
                      ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Per-bar rows from a run_pinets.mjs JSON (plots by title; one row per chart bar). Fields whose title is missing
    are left out. use_hid=True keys targets by "t5 T hid" alone (drops kind/keyTk/formT)."""
    with _open_text(path) as fh:
        d = json.load(fh)
    plots = d.get("plots", {})
    times = d.get("times", [])
    fmap = dict(S10_PROBE_MAP if base_map is None else base_map)
    if field_map:
        fmap.update(field_map)
    if use_hid:
        for f in ("t_kind", "t_keytk", "t_formt"):
            fmap.pop(f, None)
    cols = {f: plots[t] for f, t in fmap.items() if t in plots}
    missing = sorted(f for f, t in fmap.items() if t not in plots)
    rows = []
    prev_ne = None
    eng_vs_neng = 0
    for i, t in enumerate(times):
        r: Dict[str, Any] = {"time": t, "bar_index": i}
        for f, vals in cols.items():
            v = vals[i] if i < len(vals) else None
            r[f] = v
        if "n_eng" in cols:
            ne = r.pop("n_eng")                       # m17.nEng: an engine bar is a row where it advanced
            adv = ne is not None and ne != prev_ne
            prev_ne = ne if ne is not None else prev_ne
            if "engine" not in cols:
                r["engine"] = adv
            elif _truthy(r.get("engine"), False) != adv:
                eng_vs_neng += 1                      # R-140: "s16 engine" must agree with nEng advancing
        rows.append(r)
    meta = {"harness_meta": {k: d.get("meta", {}).get(k) for k in ("script", "script_sha256", "data", "data_sha256",
                                                                   "chart_tf", "symbol", "bars", "skip")},
            "fields": sorted(cols), "missing_titles": missing, "alerts": d.get("alerts", []),
            "engine_vs_neng_mismatches": eng_vs_neng if ("n_eng" in cols and "engine" in cols) else None}
    return rows, meta


def classify_message(line: str) -> Optional[int]:
    """The class of one message line, by its decisive words (the first segment); None when unknown."""
    first = line.split(" · ")[0]
    for c in (9, 8, 10, 11, 12, 13, 14, 15):          # "target reached" before "new target"
        if PHRASES[c] in first:
            return c
    return None


def check_condition_message(msg: str, title: Optional[str] = None) -> List[str]:
    """An `alertcondition`'s constant message (card "Eight alertconditions"): it must be one of R-139's eight messages
    exactly (and, when the harness records it, carry that class's title); its {{plot("…")}} placeholders name
    surviving titles only (COND_TITLES), and the scan's wording rules apply ("not a trade signal", a type tag, no
    banned word). A constant message carries no formation date and no dq suffix (R-133, R-139)."""
    c = COND_BY_MSG.get(msg)
    # R-139 item 8 as reworded by R-169 explains {{plot("DOL side …")}}'s values as "(1 above, -1 below)" with an ASCII
    # minus. Only in that exact message is the legend left out of the scan; every other ASCII minus still fails.
    scan = msg.replace(" (1 above, -1 below)", "", 1) if c == 8 else msg
    p = [x for x in check_message(scan, None, names_target=False)
         if not x.startswith("does not start with APEX")]
    if c is None:
        p.append("not one of R-139's eight alertcondition messages")
    elif title is not None and title != COND_MESSAGES[c][0]:
        p.append(f"title {title!r}, R-139: {COND_MESSAGES[c][0]!r}")
    for t in _PLOT_RE.findall(msg):
        if t not in COND_TITLES:
            p.append(f"placeholder names a title that does not survive: {t!r}")
    return p


def _line_rank(line: str, c: Optional[int]) -> Tuple[int, int]:
    first = line.split(" · ")[0]
    return (c if c is not None else 99, 1 if "▼" in first else 0)


def scan_harness(path: str, *, only_types: Sequence[str] = ("alert",), dq_title: Optional[str] = None,
                 slot_title: Optional[str] = None, check_conditions: bool = True, require_name: bool = True,
                 mintick: Optional[float] = None) -> Dict[str, Any]:
    """The card's string scan over every alert message of a harness JSON. Each bundle line is classified by its
    decisive words and checked with check_message(); with dq_title (the probe's dqCode plot) the dq suffix is checked
    exactly against the worst subsystem decoded on the alert's bar, its counters read from the alert's bar_index and
    the slotMin plot (slot_title).
    Verifier fixes (V2, V3): a record whose message starts with "PROVISIONAL" is the opt-in provisional sweep; it is
    scanned like every other message (check_message(provisional=True); its dq suffix is not checked, §8 Q17), its
    `freq` must be once_per_bar and no bundle line may start with "PROVISIONAL". X-ALERT's "≤ 1 bundled alert() per
    bar": two non-provisional `alert` records on one bar_index fail, and a bundle's `freq` must be once_per_bar_close.
    With check_conditions, every distinct `alertcondition` message is checked by check_condition_message().
    R-122 / R-138 / R-139 (2026-12-18): every line must be its class's exact text (check_template; a level name is
    required, the Pine always prints one; with `mintick`, every price's decimals), the provisional line R-138's text
    with no suffix, and the bundle's lines in R-124's order (classes 8-15, ▲ before ▼ inside a class)."""
    with _open_text(path) as fh:
        d = json.load(fh)
    plots = d.get("plots", {})
    dqv = plots.get(dq_title) if dq_title else None
    slv = plots.get(slot_title) if slot_title else None
    bad = []
    n = 0
    n_prov = 0
    per_class: Dict[str, int] = {}
    bundles_on_bar: Dict[Any, int] = {}
    for a in d.get("alerts", []):
        if a.get("type") not in only_types:
            continue
        msg = a.get("message", "")
        bi = a.get("bar_index")
        freq = a.get("freq")
        if msg.startswith(PROV_PREFIX):
            n += 1
            n_prov += 1
            probs = check_message(msg, None, names_target=True, provisional=True, require_name=require_name,
                                  mintick=mintick)
            if BUNDLE_SEP in msg:
                probs.append("a provisional alert() carries more than one line")
            if freq is not None and freq != "once_per_bar":
                probs.append(f"provisional alert() freq {freq!r} (card: alert.freq_once_per_bar)")
            if probs:
                bad.append({"bar_index": bi, "message": msg, "problems": probs})
            continue
        bundles_on_bar[bi] = bundles_on_bar.get(bi, 0) + 1
        if bundles_on_bar[bi] == 2:
            bad.append({"bar_index": bi, "message": msg,
                        "problems": ["more than one bundled alert() on this bar (X-ALERT)"]})
        if freq is not None and freq != "once_per_bar_close":
            bad.append({"bar_index": bi, "message": msg,
                        "problems": [f"bundled alert() freq {freq!r} (card: alert.freq_once_per_bar_close)"]})
        exp: Any = "skip"
        if dqv is not None and bi is not None and bi < len(dqv) and dqv[bi] is not None:
            wj, ws = worst_subsystem(decode_dq(int(dqv[bi])))
            sm = slv[bi] if slv is not None and bi < len(slv) else None
            exp = dq_words(wj, ws, bar_index=bi, slot_min=sm)
        prev_rank = None
        for line in msg.split(BUNDLE_SEP):
            n += 1
            if line.startswith(PROV_PREFIX):
                bad.append({"bar_index": bi, "message": line,
                            "problems": ["a PROVISIONAL line inside the bundled alert()"]})
                continue
            c = classify_message(line)
            per_class[str(c)] = per_class.get(str(c), 0) + 1
            probs = check_message(line, c, expected_suffix=exp, require_name=require_name, mintick=mintick)
            rk = _line_rank(line, c)
            if prev_rank is not None and rk < prev_rank:
                probs.append("line out of R-124's order (classes 8-15, ▲ before ▼)")
            prev_rank = rk
            if c is None:
                probs.append("unknown class (no class phrase in the first segment)")
            if probs:
                bad.append({"bar_index": bi, "message": line, "problems": probs})
    cond_bad = []
    cond_msgs = set()
    if check_conditions:
        for a in d.get("alerts", []):
            if a.get("type") == "alertcondition":
                cond_msgs.add((a.get("message", ""), a.get("title")))
        for m, ttl in sorted(cond_msgs, key=lambda x: (x[0], x[1] or "")):
            probs = check_condition_message(m, ttl)
            if probs:
                cond_bad.append({"message": m, "title": ttl, "problems": probs})
    return {"messages": n, "provisional": n_prov, "per_class": per_class, "failing": len(bad), "examples": bad[:20],
            "dq_checked": dqv is not None, "max_bundles_per_bar": max(bundles_on_bar.values(), default=0),
            "conditions": len(cond_msgs), "conditions_failing": len(cond_bad), "conditions_examples": cond_bad[:20],
            "pass": not bad and not cond_bad}


# --------------------------------------------------------------------------------------------------------------------
# Synthetic scenarios
# --------------------------------------------------------------------------------------------------------------------
T0 = 1768906800000            # 2026-01-20 11:00 UTC (06:00 NY), a bar open on a 5m and a 1h grid


def _tgt(side: int, kt: int, price: float, name: str = "NY PM low", kind: int = 1, formt: int = 1768989600000,
         dist: float = 1.8) -> Dict[str, Any]:
    return {"t_side": side, "t_kind": kind, "t_keytk": kt, "t_formt": formt, "t_price": price, "t_name": name,
            "t_dist_atr": dist}


def scenario(name: str, **kw: Any) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Named synthetic scenarios (rows, params). `list_scenarios()` names them."""
    tf = 5 * 60000
    if name == "class8_example":
        # R-106 item 6's worked example: SSL 6853.50, NY PM low formed 2026-01-21, 1.8 ATR, MNQ1! 5m
        rows = [dict(time=T0, bar_index=600, ev_state="OK", **_tgt(-1, 27414, 6853.5))]
        return rows, {"symbol": "MNQ1!", "tf_minutes": 5, "toggles": {8: True}}
    if name == "class8_flap":
        # the shown side flips every bar between two keys: R2 holds, R1 defers, announcements land later
        rows = []
        for i in range(30):
            t = _tgt(1, 100, 101.0) if i % 2 == 0 else _tgt(-1, 90, 99.0)
            rows.append(dict(time=T0 + i * tf, bar_index=600 + i, ev_state="OK", **t))
        return rows, {"toggles": {8: True}}
    if name == "class9_reach":
        # point L6 (->8), point L7 (->7), zone Z4 crop (->11, not reached), zone Z3 (->12)
        rows = []
        seq = [(1, 1, None), (1, 1, 8), (1, 2, None), (1, 2, 7), (-1, 3, None), (-1, 3, 11), (-1, 3, None),
               (-1, 3, 12), (1, 4, None)]
        for i, (side, kt, dest) in enumerate(seq):
            r = dict(time=T0 + i * tf, bar_index=600 + i, ev_state="OK", **_tgt(side, kt, 100.0 + kt))
            if dest is not None:
                prev_side = seq[i - 1][0]
                r["to_up" if prev_side == 1 else "to_dn"] = dest
            rows.append(r)
        return rows, {}
    if name == "class10_12":
        rows = []
        specs = [{"sel_to_up": 8, "sel_rank_up": 1}, {"sel_to_up": 8, "sel_rank_up": 0}, {"sel_to_dn": 9},
                 {"sel_to_up": 10, "sel_to_dn": 8, "sel_rank_dn": 1}, {}]
        for i, sp in enumerate(specs):
            r = dict(time=T0 + i * tf, bar_index=600 + i, ev_state="OK", **_tgt(1, 1, 101.0))
            for s in ("up", "dn"):
                r.update({f"sel_kind_{s}": 2, f"sel_keytk_{s}": 500 + i, f"sel_formt_{s}": 1768900000000,
                          f"sel_price_{s}": 125.0 + i, f"sel_name_{s}": "PDH" if s == "up" else "PDL"})
            r.update(sp)
            rows.append(r)
        return rows, {"toggles": {c: True for c in CLASSES}}
    if name == "class13_1h":
        # BUILD_PLAN S16: a 1h fixture with a tier-A event at 14:45 alerts class 13 on the bar closing 14:00 (R-85).
        # 2026-01-21 is EST (UTC-5): 14:45 NY = 19:45 UTC; bars open 09:00..17:00 NY.
        day0 = 1768982400000          # 2026-01-21 08:00 UTC = 03:00 NY
        rows = []
        for h in range(6, 15):        # bar opens 09:00 .. 17:00 NY
            t = day0 + h * 3600000
            rows.append(dict(time=t, bar_index=700 + h, **_tgt(1, 1, 101.0)))
        ev, _bad = parse_event_lines("2026-01-21 14:45 A\n2026-01-21 16:30 B")    # REG INT-01 lines (R-122: no name)
        return rows, {"tf_minutes": 60, "events": ev, "toggles": {13: True}}
    if name == "class14_volume":
        # volume drops out, returns, drops out again (a current event list, so only volume moves)
        vol = [1, 1, 0, 0, 1, 1, 1, 0, 1]
        rows = [dict(time=T0 + i * tf, bar_index=600 + i, ev_state="OK", vol_avail=v, **_tgt(1, 1, 101.0))
                for i, v in enumerate(vol)]
        return rows, {"toggles": {14: True}}
    if name == "class14_empty":
        # the default EMPTY event list: events DEGRADED from the first engine bar; class 14 fires once
        rows = [dict(time=T0 + i * tf, bar_index=600 + i, **_tgt(1, 1, 101.0)) for i in range(20)]
        return rows, {"toggles": {14: True}}
    if name == "warmup":
        # bars 0..120: volatility WARMING (bar < 513) and volume WARMING (bar < 99), empty events
        rows = [dict(time=T0 + i * tf, bar_index=i, **_tgt(1, 1 + i // 40, 101.0)) for i in range(121)]
        return rows, {"toggles": {8: True, 14: True}}
    if name == "nonstd":
        rows = []
        for i in range(6):
            r = dict(time=T0 + i * tf, bar_index=600 + i, ev_state="OK", std_chart=False,
                     **_tgt(1 if i < 3 else -1, 1 + (i >= 3), 101.0))
            if i == 2:
                r.update(ifvg_up=1, ifvg_top_up=100.5, ifvg_bot_up=99.75, ifvg_formt_up=T0)
            rows.append(r)
        return rows, {"toggles": {c: True for c in CLASSES}}
    if name == "stress":
        return stress_rows(**kw)
    raise KeyError(f"unknown scenario {name!r}; known: {', '.join(list_scenarios())}")


def list_scenarios() -> List[str]:
    return ["class8_example", "class8_flap", "class9_reach", "class10_12", "class13_1h", "class14_volume",
            "class14_empty", "warmup", "nonstd", "stress"]


def stress_rows(n: int = 20000, seed: int = 16, tf_minutes: int = 5) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """A synthetic stress stream: a shown target that changes often, flips side and returns to recent keys; reach
    events with destinations 7/8/11/12; per-side selected events; iFVGs; tier-A events; volume outages; rare
    non-engine bars. Its rates exercise the scope rules; they say nothing about real charts."""
    rng = random.Random(seed)
    tf = tf_minutes * 60000
    rows: List[Dict[str, Any]] = []
    next_kt = 1000
    dead: set = set()
    recent: deque = deque(maxlen=6)
    side, kt = 1, next_kt
    vol_out = 0
    events = []
    t = T0
    for i in range(n):
        r: Dict[str, Any] = {"time": t, "bar_index": i, "ev_state": "OK"}
        # reach of the target shown on the previous row (destination of T_sigma(t-1))
        if i > 0 and rows[-1].get("t_side") in (1, -1) and rng.random() < 0.03:
            dest = rng.choice([7, 8, 8, 12, 11])
            r["to_up" if rows[-1]["t_side"] == 1 else "to_dn"] = dest
            if dest in REACHED_DEST:
                dead.add((rows[-1]["t_side"], rows[-1]["t_keytk"]))
                next_kt += 1
                side, kt = rng.choice((1, -1)), next_kt
        u = rng.random()
        if u < 0.10:                                       # change within side or flip
            if rng.random() < 0.4 and recent:
                cand = rng.choice(list(recent))
                if cand not in dead:
                    side, kt = cand
            else:
                next_kt += 1
                side, kt = (side if rng.random() < 0.5 else -side), next_kt
        if (side, kt) in dead:
            next_kt += 1
            kt = next_kt
        recent.append((side, kt))
        if rng.random() < 0.01:
            r["t_side"] = 0
        else:
            r.update(_tgt(side, kt, 100.0 + (kt % 97) * 0.25, name="swing low" if side < 0 else "swing high",
                          formt=T0 - 3600000 * (kt % 50)))
        for s in ("up", "dn"):
            v = rng.random()
            if v < 0.02:
                r[f"sel_to_{s}"] = 8
                r[f"sel_rank_{s}"] = int(rng.random() < 0.7)
            elif v < 0.035:
                r[f"sel_to_{s}"] = 9
            elif v < 0.05:
                r[f"sel_to_{s}"] = 10
            if f"sel_to_{s}" in r:
                r.update({f"sel_kind_{s}": 1, f"sel_keytk_{s}": rng.randrange(40), f"sel_formt_{s}": T0,
                          f"sel_price_{s}": 100.0 + rng.randrange(40) * 0.25,
                          f"sel_name_{s}": "PDH" if s == "up" else "PDL"})
            if rng.random() < 0.01:
                r[f"ifvg_{s}"] = 1
                r[f"ifvg_top_{s}"] = 100.0 + rng.randrange(40) * 0.25
                r[f"ifvg_bot_{s}"] = r[f"ifvg_top_{s}"] - 1.0
                r[f"ifvg_keytk_{s}"], r[f"ifvg_kind_{s}"], r[f"ifvg_formt_{s}"] = i, 7, t
        if vol_out > 0:
            vol_out -= 1
            r["vol_avail"] = 0
        elif rng.random() < 0.002:
            vol_out = rng.randrange(1, 30)
            r["vol_avail"] = 0
        if rng.random() < 0.002:
            r["engine"] = 0
        if i % 288 == 100:
            events.append({"t": t + rng.randrange(0, 4 * 3600000), "tier": rng.choice(["A", "A-FOMC", "B"]),
                           "name": "event"})
        rows.append(r)
        t += tf
    return rows, {"tf_minutes": tf_minutes, "events": events, "toggles": {c: True for c in CLASSES}}


# --------------------------------------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------------------------------------
def _git_head() -> Optional[str]:
    try:
        return subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip() or None
    except Exception:
        return None


def _parse_toggles(items: Optional[Sequence[str]]) -> Dict[int, bool]:
    t: Dict[int, bool] = {}
    for it in items or []:
        if it == "all":
            t.update({c: True for c in CLASSES})
        elif it == "none":
            t.update({c: False for c in CLASSES})
        else:
            c, _, v = it.partition("=")
            t[int(c)] = _truthy(v or "1", True)
    return t


def _write(obj: Any, path: Optional[str]) -> None:
    txt = json.dumps(obj, ensure_ascii=False, indent=1, default=str)
    if path:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(txt + "\n")
    else:
        sys.stdout.write(txt + "\n")


def _summary_line(r: Mapping[str, Any]) -> str:
    parts = [f"engine bars {r['engine_bars']}"]
    for c in CLASSES:
        x = r["classes"][str(c)]
        parts.append(f"c{c} {x['fire_bars']} ({x['per_1000_engine_bars']}/1k, held {x['held_events']})")
    x8 = r["classes"]["8"]
    parts.append(f"c8 deferred {x8['deferred']}, never {x8['never_announced']} (>=3 bars {x8['never_announced_ge3']}),"
                 f" longest unannounced {x8['longest_unannounced_run']}")
    parts.append(f"X-ALERT {'pass' if r['x_alert_pass'] else 'FAIL'}")
    return " · ".join(parts)


def cmd_run(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s16_alerts.py run", description="M24 on per-bar rows or a scenario")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--input", help="CSV / JSON / JSONL of per-bar rows (see the usage card)")
    g.add_argument("--scenario", choices=list_scenarios())
    ap.add_argument("--n", type=int, default=20000, help="stress: rows")
    ap.add_argument("--seed", type=int, default=16, help="stress: seed")
    ap.add_argument("--params", help="JSON file of parameters (merged over the input's own params)")
    ap.add_argument("--toggle", action="append", help="class=0/1, 'all' or 'none' (repeatable)")
    ap.add_argument("--rules", choices=["R1R2", "R1", "R2", "none"])
    ap.add_argument("--symbol")
    ap.add_argument("--sess-tpl", choices=list(DATE_SHIFT_H), help="session template of the symbol (R-169: \"formed\" dates)")
    ap.add_argument("--tf-minutes", type=float)
    ap.add_argument("--mintick", type=float)
    ap.add_argument("--all-bars", action="store_true", help="emit every bar (default: only bars with fires/holds)")
    ap.add_argument("--out", help="output JSON (default stdout)")
    a = ap.parse_args(argv)
    if a.input:
        rows, params = read_rows(a.input)
        inp = {"path": os.path.relpath(a.input, REPO), "sha256": sha256_file(a.input)}
    else:
        kw = {"n": a.n, "seed": a.seed} if a.scenario == "stress" else {}
        rows, params = scenario(a.scenario, **kw)
        inp = {"scenario": a.scenario, **kw}
    if a.params:
        with open(a.params, "r", encoding="utf-8") as fh:
            params = {**params, **json.load(fh)}
    tg = dict(params.get("toggles") or {})
    tg.update(_parse_toggles(a.toggle))
    params["toggles"] = tg
    for k, v in (("rules", a.rules), ("symbol", a.symbol), ("sess_tpl", a.sess_tpl), ("tf_minutes", a.tf_minutes), ("mintick", a.mintick)):
        if v is not None:
            params[k] = v
    res = simulate(rows, params)
    bars = res["bars"] if a.all_bars else [b for b in res["bars"] if b.get("fires") or b.get("held")]
    out = {"meta": {"step": "S16", "input": inp, "command": "ref_s16_alerts.py run " + " ".join(argv),
                    "git_head": _git_head(), "python": sys.version.split()[0]},
           "params": res["params"], "rates": res["rates"], "bars": bars}
    _write(out, a.out)
    sys.stderr.write(_summary_line(res["rates"]) + "\n")
    return 0


def cmd_probe(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s16_alerts.py probe", description="M24 on a harness probe JSON (one row per "
                                 "chart bar; S10 T5 probe titles by default, more with --map)")
    ap.add_argument("--harness", required=True)
    ap.add_argument("--preset", choices=["s10", "s16"], default="s10",
                    help="s16: R-132's S16 alert probe titles, and --compare-mask/--compare-held/ann8 by default")
    ap.add_argument("--events", action="append", default=[],
                    help="REG INT-01 lines 'YYYY-MM-DD HH:MM T' (New York), ';' or newline separated (repeatable)")
    ap.add_argument("--require-pass", action="store_true",
                    help="exit 1 unless the S16 parity verdict passes (usage card §7)")
    ap.add_argument("--map", action="append", default=[], help="field=plot title (repeatable)")
    ap.add_argument("--use-hid", action="store_true", help="key targets by 't5 T hid' alone")
    ap.add_argument("--rules", default="R1R2", choices=["R1R2", "R1", "R2", "none"])
    ap.add_argument("--toggle", action="append")
    ap.add_argument("--tf-minutes", type=float)
    ap.add_argument("--symbol")
    ap.add_argument("--sess-tpl", required=True, choices=list(DATE_SHIFT_H),
                    help="session template of the run's symbol (R-169: the \"formed\" dates are trading dates)")
    ap.add_argument("--mintick", type=float, default=0.25)
    ap.add_argument("--compare-mask", help="plot title of the Pine's alert class bitmask: report per-bar mismatches")
    ap.add_argument("--compare-held", help="plot title of the Pine's held mask")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    fmap = dict(x.split("=", 1) for x in a.map)
    s16 = a.preset == "s16"
    if s16:
        a.compare_mask = a.compare_mask or S16_COMPARE_TITLES["mask"]
        a.compare_held = a.compare_held or S16_COMPARE_TITLES["held"]
    rows, meta = rows_from_harness(a.harness, fmap, use_hid=a.use_hid, base_map=S16_PROBE_MAP if s16 else None)
    hm = meta["harness_meta"]
    tfm = a.tf_minutes if a.tf_minutes is not None else (float(hm["chart_tf"]) if str(hm.get("chart_tf") or "").isdigit() else 5)
    evs: List[Dict[str, Any]] = []
    ev_bad: List[str] = []
    for txt in a.events:
        e, b = parse_event_lines(txt)
        evs += e
        ev_bad += b
    params = {"rules": a.rules, "tf_minutes": tfm, "mintick": a.mintick, "events": evs,
              "symbol": a.symbol or str(hm.get("symbol") or "").split(":")[-1], "sess_tpl": a.sess_tpl,
              "toggles": _parse_toggles(a.toggle)}
    res = simulate(rows, params)
    out: Dict[str, Any] = {"meta": {"step": "S16", "harness": os.path.relpath(a.harness, REPO),
                                    "harness_sha256": sha256_file(a.harness), **{k: v for k, v in meta.items() if k != "alerts"},
                                    "command": "ref_s16_alerts.py probe " + " ".join(argv), "git_head": _git_head()},
                           "params": res["params"], "rates": res["rates"]}
    out["meta"]["events_read"] = len(evs)
    out["meta"]["events_rejected"] = ev_bad
    with _open_text(a.harness) as fh:
        all_plots = json.load(fh)["plots"]
    if a.compare_mask:
        plots = all_plots
        pm = plots.get(a.compare_mask)
        ph = plots.get(a.compare_held) if a.compare_held else None
        if pm is None or (a.compare_held and ph is None):
            out["compare"] = {"error": "plot missing: " + ", ".join(t for t, v in ((a.compare_mask, pm), (a.compare_held, ph))
                                                                    if t and v is None)}
        else:
            out["compare"] = compare_masks(res, pm, ph)
    a8 = [all_plots.get(S16_COMPARE_TITLES[k]) for k in ("ann8_side", "ann8_kind", "ann8_keytk", "ann8_formt")]
    if s16 and all(x is not None for x in a8):
        out["compare_ann8"] = compare_ann8(res, *a8)
    if s16:
        out["verdict"] = s16_verdict(out, meta, all_plots)
        sys.stderr.write(("S16 parity PASS" if out["verdict"]["pass"] else
                          "S16 parity FAIL: " + "; ".join(out["verdict"]["reasons"][:6])) + "\n")
    _write(out, a.out)
    sys.stderr.write(_summary_line(res["rates"]) + "\n")
    if a.require_pass:
        v = out.get("verdict") or s16_verdict(out, meta, all_plots)
        return 0 if v["pass"] else 1
    return 0


def s16_verdict(out: Mapping[str, Any], meta: Mapping[str, Any], plots: Mapping[str, Any]) -> Dict[str, Any]:
    """The card's parity verdict (usage card §7): every R-132 title present; pass_exact and pass_literal; no mask bit
    off engine bars; no Pine window with a class on 4 of 5 engine bars; class 8's announced (side, key) equal; no
    unknown key for classes 9-12; "s16 engine" agrees with "s16 nEng"; no rejected event line."""
    r: List[str] = []
    miss = [t for t in S16_TITLES if t not in plots]
    if miss:
        r.append("missing probe titles: " + ", ".join(miss))
    cmp_ = out.get("compare") or {}
    if "error" in cmp_ or not cmp_:
        r.append("no mask comparison: " + str(cmp_.get("error", "masks missing")))
    else:
        if not cmp_.get("pass_exact"):
            r.append("pass_exact false: " + ", ".join(f"c{c} {cmp_[str(c)]['exact_mismatches']}" for c in CLASSES
                                                     if cmp_[str(c)]["exact_mismatches"]))
        if cmp_.get("pass_literal") is not True:
            r.append("pass_literal not true")
        if cmp_.get("non_engine_bits"):
            r.append(f"{cmp_['non_engine_bits']} mask bits on non-engine rows (R-129)")
        if cmp_.get("pine_windows_4of5"):
            r.append(f"{cmp_['pine_windows_4of5']} Pine windows with a class on 4 of 5 engine bars (R2)")
    a8 = out.get("compare_ann8")
    if a8 is None:
        r.append("no ann8 comparison")
    elif a8["mismatches"]:
        r.append(f"class 8 announced (side, key) differs on {a8['mismatches']} engine bars")
    for c in (9, 10, 11, 12):
        k = out["rates"]["classes"][str(c)].get("unknown_keys", 0)
        if k:
            r.append(f"class {c}: {k} candidates without a level key (R-132)")
    if meta.get("engine_vs_neng_mismatches"):
        r.append(f"'s16 engine' disagrees with 's16 nEng' on {meta['engine_vs_neng_mismatches']} rows (R-140)")
    if out["meta"].get("events_rejected"):
        r.append("rejected event lines: " + "; ".join(out["meta"]["events_rejected"]))
    return {"pass": not r, "reasons": r}


def cmd_check(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s16_alerts.py check-records",
                                 description="X-ALERT R1/R2 on alert records: JSON list of [n, class, side, key]")
    ap.add_argument("--records", required=True)
    a = ap.parse_args(argv)
    with _open_text(a.records) as fh:
        recs = json.load(fh)
    res = check_records(recs)
    _write(res, None)
    return 0 if res["pass"] else 1


def cmd_scan(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s16_alerts.py scan", description="string scan of a harness JSON's alerts")
    ap.add_argument("--harness", required=True)
    ap.add_argument("--dq-title", help="plot title of the probe's dqCode (checks the suffix exactly)")
    ap.add_argument("--slot-title", help="plot title of the probe's slotMin (volatility words counter)")
    ap.add_argument("--mintick", type=float, help="check every printed price's decimals (format only, R-137)")
    a = ap.parse_args(argv)
    res = scan_harness(a.harness, dq_title=a.dq_title, slot_title=a.slot_title, mintick=a.mintick)
    _write(res, None)
    return 0 if res["pass"] else 1


def cmd_scenarios(argv: Sequence[str]) -> int:
    for s in list_scenarios():
        print(s)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmds = {"run": cmd_run, "probe": cmd_probe, "check-records": cmd_check, "scan": cmd_scan,
            "scenarios": cmd_scenarios}
    if argv and argv[0] in cmds:
        return cmds[argv[0]](argv[1:])
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        print("commands: " + ", ".join(cmds) + " (default: run)")
        return 0
    return cmd_run(argv)


if __name__ == "__main__":
    sys.exit(main())
