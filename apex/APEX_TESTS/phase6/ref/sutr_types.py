"""sutr_types: the data types of SUT-R, the independent Python implementation of APEX (VALIDATION_PLAN §1.1).

SUT-R is written from apex/APEX_ARCHITECTURE.md ("ARCH") and the mathematics (APEX_MATHEMATICS.md "MATH", the DOL,
FORECASTING and FEATURE_REGISTRY specifications), never from apex/APEX_ULTIMATE.pine, its Phase 5 snapshots or
indicators/dol_engine.pine (VALIDATION_PLAN §1.1 independence rule). Where ARCH's red-team sections (RT_pine, RT_math
and RT_math pass 2, at the end of ARCH) correct an earlier section, the corrected text is used and cited.

What this file holds (and what it does not)
    1. Na and rounding helpers with Pine semantics (MATH §0.3).
    2. The module catalogue M01-M26 (ARCH §3.1).
    3. Enumerations: the 14-state lifecycle (ARCH §6.2) and every other state model of ARCH §6.3, plus the reason
       codes N0-N19 (ARCH §12.3), alert classes 1-15 (ARCH §14), and the reason-code bits RC_* (DOL §12.3).
    4. Constants named in ARCH (§6.4 caps, §17.4 universal parameters, §8-§12 thresholds), each with its source.
    5. Inputs (ARCH §17.5) with their titles, and the horizon-derived constants (ARCH §17.3, §10.4 as corrected by
       RT_pine).
    6. Symbol information mirroring the PineTS harness presets (apex/validation/pine/run_pinets.mjs).
    7. The UDTs of ARCH §6.1 (Liq, Watch, Region, Zone, Ext, Probe, Trade, Scen, Marker, Feat, QBuf) with ARCH's field
       names and units, and the Liq methods of ARCH §5 §05 (nearEdge, distance, touched, tradedThrough, key, sameAs).
    8. Per-module state containers (ARCH §3.1 "Owns"; ARCH §5 "one var UDT object per module") and per-bar module
       outputs (ARCH §3.1 "Outputs"; names from the BUILD_PLAN "Interfaces" lines). The engine and the modules read
       each other only through these.
    9. RunContext and BarView, the run- and bar-level views every module function receives.
No module logic lives here: formulas belong to the module files listed in README.md.

Naming and units
- Field names are ARCH's (camelCase, e.g. formT, keyTk, pPrior), so a reader can grep ARCH and this file together.
- Prices are in instrument price units, distances in ATR14 units ("ATR"), times are epoch milliseconds UTC of the bar
  open (Pine `time`) unless the name says `close` (Pine `time_close`), bar positions are 0-based bar indices of the
  input (Pine `bar_index`; only differences are reload-stable, MATH §0.1), R is the planned risk S = abs(C - I).
- Pine `na`: float fields use NaN, int and object fields use None. `isna()` handles both.
- Numeric values of enums: where ARCH fixes the number (lifecycle states 1-14, N0-N19, alert classes 1-15, RC_* bit
  positions from DOL §12.3, and the KD_* / SRC_* codes of the built S3 constants, ARCH §20.2 R-50), it is used.
  Elsewhere ARCH fixes only the name; the number here is SUT-R's and the parity contract compares such values
  through the probe's mapping (README "Open items", AI-R2).
- Pure helpers of ARCH rules that several modules share (asset_class, session_template, rho_key, default_template,
  atr_e, trading_day_index) live in section 7; they hold no state.

Run with the Phase 5/6 venv in isolated mode and insert this directory into sys.path explicitly:
    $SP/apexvenv/bin/python -I -c "import sys; sys.path.insert(0, 'apex/APEX_TESTS/phase6/ref'); import sutr_types"
"""
from __future__ import annotations

import bisect
import math
from collections import deque
from dataclasses import dataclass, field, fields, replace
from enum import IntEnum
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence, Tuple

import numpy as np

NaN = float("nan")

# =====================================================================================================================
# 1. Na and rounding helpers (MATH §0.3)
# =====================================================================================================================


def isna(x: Any) -> bool:
    """Pine `na(x)`: None, or a float NaN."""
    if x is None:
        return True
    try:
        return isinstance(x, float) and math.isnan(x) or (isinstance(x, (np.floating,)) and bool(np.isnan(x)))
    except TypeError:
        return False


def nz(x: Any, replacement: Any = 0.0) -> Any:
    """Pine `nz(x, r)`. Use only where ARCH allows a replacement; ARCH §7.5 forbids na -> value that creates confidence."""
    return replacement if isna(x) else x


def pine_round(x: float) -> int:
    """Pine `math.round` as MATH §0.3 states it: nearest integer, ties up (= floor(x + 0.5))."""
    return int(math.floor(x + 0.5))


def ceil_int(x: float) -> int:
    """Pine `math.ceil` to int."""
    return int(math.ceil(x))


# =====================================================================================================================
# 2. Module catalogue (ARCH §3.1)
# =====================================================================================================================

MODULE_NAMES: Dict[str, str] = {
    "M01": "Data Integrity", "M02": "Instrument Normalisation", "M03": "Market Structure", "M04": "Liquidity Database",
    "M05": "Liquidity Clustering", "M06": "Liquidity Lifecycle", "M07": "Imbalance Engine", "M08": "Trend Engine",
    "M09": "Volatility Engine", "M10": "Volume Engine", "M11": "Auction Engine (OPTIONAL-OFF)",
    "M12": "Session Engine", "M13": "Higher-Timeframe Engine", "M14": "Intermarket & Events",
    "M15": "Feature Registry", "M16": "Regime Engine", "M17": "DOL Ranking", "M18": "Directional Engine",
    "M19": "Setup Engine", "M20": "Forecast Engine", "M21": "Calibration Engine", "M22": "Risk Assessment",
    "M23": "Signal Engine", "M24": "Alert Engine", "M25": "Visual Engine", "M26": "Debug & Diagnostics",
}

# =====================================================================================================================
# 3. Enumerations
# =====================================================================================================================


class LiqState(IntEnum):
    """The 14-state liquidity lifecycle (ARCH §6.2; spec §7.4; DOL §5). Numbers are ARCH's.

    States 1-2 are never pool objects (M12/M03 running extremes, display only). State 7 is stored for 7b only; 7a
    (unconfirmed intrabar sweep) is a `...Live` display flag and is never written to `Liq.st` (ARCH §6.2).
    """
    DISCOVERED = 1
    PROVISIONAL = 2
    CONFIRMED = 3
    ACTIVE = 4
    APPROACHING = 5
    TOUCHED = 6
    SWEPT = 7            # 7b, confirmed; lives in lqWatch
    REJECTED = 8         # terminal
    RECLAIMED = 9        # terminal
    ACCEPTED = 10        # "accepted beyond"; lives in lqWatch
    PARTIAL = 11         # zones: partially consumed, stays live
    CONSUMED = 12        # terminal
    INVALIDATED = 13     # terminal (or parked: HTF zones -> imPark)
    EXPIRED = 14         # terminal (resource rule)


ST_CONFIRMED = LiqState.CONFIRMED
#: states that live in lqPool / imPark (DOL §5.2)
POOL_STATES = frozenset({LiqState.CONFIRMED, LiqState.ACTIVE, LiqState.APPROACHING, LiqState.TOUCHED, LiqState.PARTIAL})
#: live-target states, eligible for ranking when 0.25 <= d <= 6 (DOL §5.2, §8.1)
LIVE_TARGET_STATES = frozenset({LiqState.ACTIVE, LiqState.APPROACHING, LiqState.TOUCHED, LiqState.PARTIAL})
#: post-sweep bookkeeping states, live in lqWatch (ARCH §6.2)
WATCH_STATES = frozenset({LiqState.SWEPT, LiqState.ACCEPTED})
#: terminal states: the object leaves every collection and appends one event (ARCH §6.2)
TERMINAL_STATES = frozenset({LiqState.REJECTED, LiqState.RECLAIMED, LiqState.CONSUMED, LiqState.INVALIDATED,
                             LiqState.EXPIRED})


class LifeLabel(IntEnum):
    """Labels on lifecycle events (DOL §5.3, §6.1). Event-level codes, not Liq fields. Numbers are SUT-R's."""
    NONE = 0
    WP = 1       # wick penetration < 0.33 A
    SR = 2       # sweep-and-reject / reclaim with penetration >= 0.33 A
    FB = 3       # failed breakout (10 -> 9)
    AH = 4       # accepted and held (10 -> 12)


class Side(IntEnum):
    """Side of a level (sigma) or a marker (s). Fixed by ARCH §6.1 / MATH §0.1."""
    DN = -1      # sell-side liquidity (below price) / SELL
    NONE = 0
    UP = 1       # buy-side liquidity (above price) / BUY


class FeatState(IntEnum):
    """Feature-level data-quality vocabulary (ARCH §6.3; spec §22.3). Numbers are SUT-R's."""
    VALID = 0
    NEUTRAL = 1
    MISSING = 2
    INSUFFICIENT = 3
    INVALID = 4
    UNAVAILABLE = 5


class DQ(IntEnum):
    """Subsystem-level data-quality states for the chip (ARCH §6.3). Numbers are SUT-R's."""
    OK = 0
    DEGRADED = 1
    BLOCKED = 2
    WARMING = 3


#: subsystems ARCH names explicitly (§6.3 mapping; VALIDATION_PLAN X-VOLINV). M01 may add more.
DQ_SUBSYSTEMS: Tuple[str, ...] = ("price", "volatility", "costs", "events", "volume", "feed")


class VState(IntEnum):
    """Volatility regime Hys-B (ARCH §6.3; M09/M16). Internal numbers are SUT-R's; the exported code is
    `vstate_code` (ARCH §20.2 R-73)."""
    WARMUP = 0
    COMPRESSED = 1
    NORMAL = 2
    EXPANDED = 3


def vstate_code(v: int) -> int:
    """The exported `vState` number (ARCH §20.2 R-73, the built S9 constants and ref_s9): WARMUP -1, COMPRESSED 0,
    NORMAL 1, EXPANDED 2, i.e. the VState value - 1."""
    return int(VState(int(v))) - 1


class ConeStatus(IntEnum):
    """Cone status (ARCH §6.3, §9.2): n_eff >= 25 NORMAL, 10-25 PROVISIONAL, < 10 NONE; U0 = pooled band, not
    regime-adjusted (RT_pine P-16). Numbers are SUT-R's."""
    NONE = 0
    U0 = 1
    PROVISIONAL = 2
    NORMAL = 3


class GateState(IntEnum):
    """Calibration gate per (outcome, H) (ARCH §6.3, §10.5)."""
    OFF = 0      # K3
    ON = 1       # K4


class Outcome(IntEnum):
    """Outcome registry (ARCH §10.1): the only events any probability may refer to. Numbers are SUT-R's."""
    O1 = 1       # displayed best target traded through within H
    O2A = 2      # up target touched before down target, given decided within H (K3 only in v1)
    O5 = 5       # every probed candidate traded through within H
    O6 = 6       # close at t + k inside [q10, q90]
    O7 = 7       # the marker as a trade (net R)


class SignalState(IntEnum):
    """Signal machine (ARCH §6.3, §12). EMIT is an event, not a state. Numbers are SUT-R's."""
    NEUTRAL = 0
    PENDING = 1  # BALANCED: qualified at t, waiting for the E16 A.6 confirmation at t + 1
    LIVE = 2     # a scenario is live on some side


class ScenState(IntEnum):
    """Scenario display lifecycle (ARCH §9.5, §12.1 stage 7). Numbers are SUT-R's."""
    LIVE = 0
    TARGET = 1          # one-tick target trade-through
    INVALIDATED = 2     # stop touched (a gap through I counts)
    EXPIRED = 3         # H bars elapsed
    REPLACED = 4        # an opposite marker emitted (display only; the ledger record keeps resolving)


class TradeState(IntEnum):
    """Tradeability per side (ARCH §11.3; worst reason wins). Numbers are SUT-R's."""
    INCOMPLETE = 0
    POOR = 1
    MARGINAL = 2
    OK = 3


class CostState(IntEnum):
    """Cost model status (ARCH §11.1, §3.1 M22). Numbers are SUT-R's."""
    INCOMPLETE = 0
    ESTIMATED = 1   # preset by syminfo.root
    MANUAL = 2


class TradeRole(IntEnum):
    """O7 ledger roles (ARCH §12.8). Numbers are SUT-R's."""
    MARKER = 0
    MIRROR = 1
    PLACEBO = 2


class TradeStatus(IntEnum):
    """O7 record status (ARCH §12.8; E17 T6 fills). Numbers are SUT-R's."""
    WAIT_FILL = 0     # emitted, entry at the next open not yet known
    OPEN = 1
    TARGET = 2        # one-tick trade-through, filled at T (or the open on a gap)
    STOP = 3          # touch, filled at I (or the open on a gap); stop first when both on one bar
    TIME = 4          # time exit at the close of emission + H
    INVALID_FILL = 5  # the entry open was already beyond I or T: skipped and counted


class EventTier(IntEnum):
    """Registered event tiers (ARCH §11.3; M14). Numbers are SUT-R's."""
    NONE = 0
    B = 1
    A = 2
    A_FOMC = 3


class EventListState(IntEnum):
    """Event-list state (BUILD_PLAN S6: STALE = every listed event lies in the past)."""
    OK = 0
    EMPTY = 1
    STALE = 2


class PriorCell(IntEnum):
    """Prior hierarchy cell (ARCH §8.2, C-03). No cell is VALIDATED at launch."""
    NONE = 0          # p0 zero-drift reflection prior
    RESEARCH = 1      # E3 B.7 5m-like curve
    VALIDATED = 2     # future export slot (zero rows at launch)


class AssetClass(IntEnum):
    """Asset class C (ARCH §8.2; MATH F-05). Numbers are SUT-R's."""
    OTHER = 0
    EQIDX = 1
    ENERGY = 2
    METALS = 3
    CRYPTO = 4


class Mode(IntEnum):
    BALANCED = 0
    FAST = 1
    LOCK = 2                       # R-169: N_CH as BALANCED; a rival never replaces the shown target


class Reason(IntEnum):
    """NEUTRAL reason codes N0-N19 in ARCH §12.3 evaluation order (the first failing check for the leading side).
    The number is ARCH's (data-window plot 17 "Reason code N")."""
    N0_WARMUP = 0
    N1_NONSTANDARD = 1
    N2_COSTS_UNKNOWN = 2
    N3_DATA_GAP = 3
    N4_EVENT_A = 4
    N5_VOL_EXPANDED = 5
    N6_SHOCK = 6
    N7_NO_RANGE = 7
    N8_H_TOO_SHORT = 8
    N9_NO_TARGET = 9
    N10_NO_LEAD = 10
    N11_NOT_APPROACHING = 11
    N12_NO_STOP = 12
    N13_COST_POOR = 13
    N14_COST_MARGINAL = 14
    N15_LEVEL_MARKED = 15
    N16_COOLDOWN = 16
    N17_HTF_OPPOSED = 17
    N18_CONFIRMING = 18
    N19_SCENARIO_LIVE = 19


#: check group of each reason code (ARCH §12.3 last column): Q, C, V, D, persistence (P), mode (M)
REASON_CHECK: Dict[Reason, str] = {
    Reason.N0_WARMUP: "Q", Reason.N1_NONSTANDARD: "Q", Reason.N2_COSTS_UNKNOWN: "Q", Reason.N3_DATA_GAP: "Q",
    Reason.N4_EVENT_A: "C", Reason.N5_VOL_EXPANDED: "V", Reason.N6_SHOCK: "V", Reason.N7_NO_RANGE: "V",
    Reason.N8_H_TOO_SHORT: "C", Reason.N9_NO_TARGET: "D", Reason.N10_NO_LEAD: "D",
    Reason.N11_NOT_APPROACHING: "D", Reason.N12_NO_STOP: "D", Reason.N13_COST_POOR: "C",
    Reason.N14_COST_MARGINAL: "C", Reason.N15_LEVEL_MARKED: "P", Reason.N16_COOLDOWN: "P",
    Reason.N17_HTF_OPPOSED: "M", Reason.N18_CONFIRMING: "M", Reason.N19_SCENARIO_LIVE: "P",
}


class AlertClass(IntEnum):
    """Alert classes (ARCH §14 table; numbers are ARCH's). PROVISIONAL_SWEEP is the opt-in `alert()`-only class
    (no number in ARCH; 16 here, one of the 16 toggles of ARCH §17.5 group 9)."""
    QUALIFIED_BUY = 1
    QUALIFIED_SELL = 2
    SCEN_INVALIDATED = 3
    SCEN_TARGET = 4
    SCEN_SIDE_CHANGED = 5
    SCEN_EXPIRED = 6
    BACK_TO_NEUTRAL = 7
    NEW_LEADING_TARGET = 8
    LEADING_TRADED_THROUGH = 9
    SWEEP = 10
    RECLAIM = 11
    ACCEPTED = 12
    EVENT_AHEAD = 13
    DQ_BLOCKED = 14
    NEW_IFVG = 15
    PROVISIONAL_SWEEP = 16


#: default toggles (ARCH §14 "Default" column)
ALERT_DEFAULT_ON: frozenset = frozenset({AlertClass.QUALIFIED_BUY, AlertClass.QUALIFIED_SELL,
                                         AlertClass.SCEN_INVALIDATED, AlertClass.SCEN_TARGET,
                                         AlertClass.SCEN_SIDE_CHANGED})
#: bundled-message priority order, verbatim from ARCH §14. Class 9 (leading target traded through) is absent from
#: ARCH's list; README open item AI-R5.
ALERT_PRIORITY: Tuple[AlertClass, ...] = (
    AlertClass.SCEN_INVALIDATED, AlertClass.SCEN_TARGET, AlertClass.SCEN_SIDE_CHANGED, AlertClass.QUALIFIED_BUY,
    AlertClass.QUALIFIED_SELL, AlertClass.SCEN_EXPIRED, AlertClass.BACK_TO_NEUTRAL, AlertClass.NEW_LEADING_TARGET,
    AlertClass.SWEEP, AlertClass.RECLAIM, AlertClass.ACCEPTED, AlertClass.EVENT_AHEAD, AlertClass.DQ_BLOCKED,
    AlertClass.NEW_IFVG)
#: the order SUT-R uses: ARCH's, with class 9 right after class 8 (README AI-R5)
ALERT_PRIORITY_SUTR: Tuple[AlertClass, ...] = (
    ALERT_PRIORITY[:ALERT_PRIORITY.index(AlertClass.NEW_LEADING_TARGET) + 1] + (AlertClass.LEADING_TRADED_THROUGH,)
    + ALERT_PRIORITY[ALERT_PRIORITY.index(AlertClass.NEW_LEADING_TARGET) + 1:])


# =====================================================================================================================
# 4. Kinds, sources, merge classes, reason-code bits
# =====================================================================================================================

# Kinds (ARCH §6.1 `Liq.kind`). The numbers are the built S3 constants (ARCH §20.2 R-50, which replaced SUT-R's own
# listing-order numbers of AI-R2): BSL 0, SSL 1, FVG_UP 2, FVG_DN 3, OB_UP 4, OB_DN 5, 6-7 reserved, RNG_H 8, RNG_L 9,
# GAP 10. DOL §3.1: KD_FVG_UP = v2 kind 2 "BUFVG" (bullish gap, below price, side -1, near edge = top); KD_FVG_DN =
# v2 kind 3 "BEFVG" (bearish gap, above price, side +1, near edge = bottom). The key (kind, keyTk, formT) compares
# these numbers, so the "larger key goes" ties of R-4 depend on them.
KD_BSL, KD_SSL, KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN = range(6)
KD_RNG_H, KD_RNG_L, KD_GAP = 8, 9, 10
#: the kind part of the one level-name table (ARCH §20.2 R-155). An opening gap (OFF, never built here) prints "LEVEL" (R-156 (c)).
KIND_NAMES = {KD_BSL: "BSL", KD_SSL: "SSL", KD_FVG_UP: "BULL FVG", KD_FVG_DN: "BEAR FVG", KD_OB_UP: "BULL OB",
              KD_OB_DN: "BEAR OB", KD_RNG_H: "RANGE H", KD_RNG_L: "RANGE L", KD_GAP: "LEVEL"}
#: a breaker (RC_BREAKER) by its kind; an inverted OB carries the opposite OB kind (R-155, R-156 (d)). Not built here
BREAKER_NAMES = {KD_OB_UP: "BULL BRK", KD_OB_DN: "BEAR BRK"}
#: the merge class "zone" (DOL §3.3 "Zones (FVG, OB, GAP)"; ARCH §20.2 R-6, R-56): KD 2-5 and 10. Zones never merge
#: with point levels. Never a "kind >= 2" test (R-56: the built S2 isArray() must not be reused once KD 8-10 exist).
ZONE_KINDS = frozenset({KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN, KD_GAP})
#: lifecycle zones (DOL Z1-Z6, the origin lockout and `maxAway`; ARCH §20.2 R-1, R-56): KD 2-5 (FVG, OB) only.
#: Range edges (KD 8, 9) and KD_GAP (10) follow the point rules (L1-L11).
LIFE_ZONE_KINDS = frozenset({KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN})
#: merge classes of point levels (DOL §3.3): {BSL, RNG_H} and {SSL, RNG_L}, whatever the source
MERGE_CLASS = {KD_BSL: 1, KD_RNG_H: 1, KD_SSL: -1, KD_RNG_L: -1}

# Sources (ARCH §6.1 `Liq.src`). The numbers are the built S3 constants (ARCH §20.2 R-50): SWING 0, STF 1, HTF 2,
# ASIA 3, LDN 4, NYAM 5, PD 6, PW 7, PM 8, NYPM 9, CUSTOM 10, OR 11, RANGE 12, IMB 13, SWING_INT 14.
(SRC_SWING, SRC_STF, SRC_HTF, SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_PD, SRC_PW, SRC_PM, SRC_NYPM, SRC_CUSTOM, SRC_OR,
 SRC_RANGE, SRC_IMB, SRC_SWING_INT) = range(15)
#: display naming order of a merged pool (DOL §3.3): PM > PW > PD > session > OR > HTF > STF > range > swing
SRC_DISPLAY_ORDER = (SRC_PM, SRC_PW, SRC_PD, SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_CUSTOM, SRC_OR, SRC_HTF,
                     SRC_STF, SRC_RANGE, SRC_SWING, SRC_SWING_INT, SRC_IMB)

# Reason-code bits on Liq.rc (DOL §12.3; bit positions are DOL's). Test with has_bit(); Pine has no bitwise operators.
RC_SRC_SWING, RC_SRC_STF, RC_SRC_HTF, RC_SRC_PD, RC_SRC_PW, RC_SRC_PM, RC_SRC_SESS, RC_SRC_RANGE, RC_SRC_OR = (
    1 << k for k in range(9))
RC_EQ, RC_APPROX, RC_REENTRY, RC_VOID, RC_BREAKER, RC_TOUCHED = (1 << k for k in range(9, 15))
RC_FRESH, RC_REGION_MULTI, RC_CONFLUENCE, RC_APPROACH, RC_IMMINENT, RC_PRIOR_SWEEP = (1 << k for k in range(15, 21))
RC_ROUTE_FVG, RC_ROUTE_POOL, RC_ROUTE_RANGE, RC_ROUTE_PROT = (1 << k for k in range(21, 25))
#: static bits are written at creation or merge (M04, M06, M07); dynamic bits are cleared and rewritten every bar (M05,
#: M17). Ownership is by bit range (DOL §12.3).
RC_STATIC_MASK = (1 << 15) - 1
RC_DYNAMIC_MASK = ((1 << 25) - 1) & ~RC_STATIC_MASK


def has_bit(rc: int, b: int) -> bool:
    """DOL §2: f_has(rc, b) = floor(rc / b) % 2 == 1, b a power of two <= 2^24."""
    return (rc // b) % 2 == 1


def set_bit(rc: int, b: int) -> int:
    """DOL §2: set with rc += b only when not set."""
    return rc if has_bit(rc, b) else rc + b


def round9(x: float) -> float:
    """Nine fractional digits, half-even, as TradingView's comparison operators round float operands (MATH §0.3,
    ARCH §20.2 R-72; refcommon.round9 for one float); na and |x| >= 2^53/1e9 unchanged."""
    if x != x or not abs(x) < 9007199.254740992:
        return x
    return round(x * 1e9) / 1e9


def bucket_of(d: float, mode: str = "tv9") -> Optional[int]:
    """Calibration bucket b = 1..7 of a distance d [ATR] on BUCKET_EDGES (ARCH §10.2; MATH bucket edges): b covers
    [edge_{b-1}, edge_b), the last bucket includes d = 6. None outside [0.25, 6] or for na. The edge tests are Pine
    operators, so under "tv9" (the default, R-72) d is rounded to nine digits first (the edges have <= 2 decimals);
    "raw" is the PineTS diagnostic."""
    if isna(d):
        return None
    if mode == "tv9":
        d = round9(float(d))
    for b in range(1, 8):
        lo, hi = BUCKET_EDGES[b - 1], BUCKET_EDGES[b]
        if lo <= d < hi or (b == 7 and d == hi):
            return b
    return None


# Session buckets for gate clause (e') (ARCH §10.4: {Asia, London, NY, other}); terciles g in {0, 1, 2} (ARCH §9.2)
SB_ASIA, SB_LONDON, SB_NY, SB_OTHER = range(4)
TERCILES = (0, 1, 2)

# =====================================================================================================================
# 5. Constants named in ARCH (each with its source)
# =====================================================================================================================

SIGMA1 = 0.625                     # per-bar sd in ATR14 units (E4 R4; ARCH §8.2, §8.5; MATH B10)
EM_FALLBACK_K = 0.42156            # EM_H fallback A_t * 0.42156 * sqrt(H) while n_eff < 10 (ARCH §9.3; RT_math)
WARMUP_BARS = 513                  # 500-bar percentile + 14 - 1 (ARCH §4.2 E0; MATH F-07)
ATR_LEN, ATR_SLOW_LEN, ATR_GEOM_LEN = 14, 100, 200   # A, A-bar, ATR200 for atrE (ARCH §3.1 M02; MATH F-02)
PCT_LEN = 500                      # ta.percentrank(., 500) (ARCH §4.1)

# Candidate band and distances (ARCH §8.1, §8.2, §17.4)
BAND_LO, BAND_HI = 0.25, 6.0       # ranking band and d-tilde clamp (ARCH §8.2 as amended by RT_math M-12)
EJECT_ATRE = 15.0                  # ejection beyond 15 * atrE (resource rule)
REENTRY_ATRE = 10.0                # registry / park re-entry within 10 * atrE (ARCH §17.4; RT_pine P-14)
REENTRY_TAU_MOD = 5                # re-entry on tau mod 5 == 0 or on a new registry entry (ARCH §4.2 E6)
MERGE_TOL_ATR = 0.10               # merge at creation within 0.10 * A (ARCH §6.1, §17.4)
ZONE_DEPTH_ATR = 0.20              # zoneATR, display depth only (ARCH §17.4)
FVG_MIN_ATR = 0.15                 # fvgMin (DOL §3.1 T9)
FVG_QMIN = 0.45                    # fvgQMin, clutter filter (ARCH §17.4)
LOCKOUT_BARS, LOCKOUT_ATR = 3, 1.0  # origin lockout (ARCH §6.2; zones only, DOL §5.3 Z1 / AI-3)
IMMINENT_ATR = 0.18                # optional "imminent" reason code (ARCH §6.2)
APPROACH_P = 0.5                   # Approaching: pPrior(T, H) >= 0.5 (ARCH §8.3)

# Lifecycle (ARCH §6.2, §17.4; E6 D.1)
LIFE_N, LIFE_K, LIFE_M = 3, 3, 11  # reclaim window, acceptance closes, failed-breakout window
WP_SR_ATR = 0.33                   # WP/SR boundary (label only)

# Volatility (ARCH §6.3; E4 §6.1)
HYS_B = dict(enter_lo=15.0, leave_lo=35.0, enter_hi=85.0, leave_hi=65.0, dwell=10)
HYS_A = dict(enter_lo=20.0, leave_lo=30.0, enter_hi=80.0, leave_hi=70.0, dwell=5)
SLOTS_PER_DAY, SLOT_SESSIONS, SLOT_WARM_SESSIONS = 48, 20, 5   # 30-minute slots x 20 sessions; warm at >= 5 (RT_pine P-8)
SHOCK_TR_ATR = 3.0                 # shock: TR >= 3 * A[1] (ARCH §3.1 M09)

# Integrity (ARCH §3.1 M01; MATH F-06)
GAP_ATR = 4.0                      # GAP: abs(O - C[1]) > 4 * A[1]
HOLE_MS = 4 * 3600 * 1000          # HOLE: > 4 h break inside a session
INTEG_RING = 120                   # 120-bar integrity ring

# Forecast (ARCH §9.2-§9.3)
CONE_W_PER_H = 33                  # W_g = 33 * H
CONE_NORMAL_NEFF, CONE_PROV_NEFF = 25, 10
COV_HORIZONS = 25                  # coverage ring of ceil(25 * H / S) origins (RT_math M-13)
BAND_TXT = "80% range"             # the one whitelisted band constant (ARCH §7.3 L-PCT; RT_pine P-12)

# Calibration (ARCH §10.2-§10.5)
BUCKET_EDGES = (0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0)   # buckets b = 1..7
OE50_M = 50                        # shift_b = (K_b - E_b) / (50 + n_b)
P_DISP_CLAMP = (0.01, 0.99)
CS_RHO, CS_ALPHA = 10.0, 0.05      # u(v) = sqrt((v + rho) ln((v + rho)/(rho alpha^2)))
GATE_TOL_ON, GATE_TOL_OFF = 0.05, 0.06
GATE_SLOPE_ON, GATE_SLOPE_OFF = (0.8, 1.25), (0.75, 1.33)
GATE_SLOPE_REFRESH = 50            # IRLS refresh every 50 bars
GATE_MIN_PER_CLASS, GATE_MIN_BLOCKS, GATE_MIN_SPAN, GATE_MIN_ISSUE_BARS = 100, 20, 1000, 500   # clause (a)
GATE_SEL_MIN, GATE_BUCKET_MIN = 30, 150   # clauses (f), (g)
K4_HALF_MIN = 0.05                 # interval max(5 pp, 1.96 sqrt(deff p (1-p) / n_b))
BLOCK_STATS, BLOCK_STRIDE = 142, 144   # 142 statistics + first/last issue bar_index (ARCH §6.1, §10.4; RT_pine P-1)
LOGIT_BINS, PROB_BINS = 20, 10
PROBE_LATE_MAX = 400               # late resolution j' - H <= 400, else discard (ARCH §4.2 E2)
ECE_MIN_RECORDS, ECE_MIN_BARS = 2000, 1000
DRIFT_CLEAR = 0.01                 # drift audit clears at abs(S0)/n < 0.01

# Risk (ARCH §11)
STOP_B_MIN, STOP_B_MAX = 0.5, 8.0  # structural stop 0.5 <= b <= 8 ATR
CRR_OK, CRR_POOR = 0.05, 0.10      # OK < 0.05, MARGINAL 0.05-0.10, POOR >= 0.10
CMR_H_MAX = 0.10                   # "H too short for costs" when CMR_H > 0.10
FIXED_STOP_ATR = 1.9               # CRR'_fix denominator 1.9 * A (RT_math M-2)
THIN_MULT = 1.5                    # thin-window cost multiplier (CME 16:00-18:00 ET)
SURVIVAL_DROP = 0.005              # break terms with N < 0.005 dropped; <= 3 terms
MAX_BREAK_TERMS = 3
BREAK_G_R = dict(daily_halt=0.02, weekend_holiday=0.225, rth_overnight=0.33)   # g_j in R (E12 C5 defaults)
COST_PRESET_TICKS = {"ES": 2.46, "MES": 3.46, "NQ": 3.65, "MNQ": 6.14, "YM": 3.15, "RTY": 3.40, "GC": 3.13,
                     "CL": 2.60}   # BASE round trip in ticks, ESTIMATED (ARCH §11.1; E12 C3)
COST_CRYPTO_BP = 12.5              # crypto percent fee, bp (ARCH §11.1)
EVENT_WINDOWS_MIN = {EventTier.A_FOMC: (5, 120), EventTier.A: (5, 45), EventTier.B: (2, 15)}   # (pre, post) minutes
EVENT_AHEAD_MIN = 30               # alert class 13: first confirmed bar within 30 min of a tier-A event
EVENT_LIST_MAX = 200

# Signal (ARCH §12)
COOLDOWN_BARS = 6
MARKED_SET = 200
LEDGER_OPEN_MAX, LEDGER_RING = 64, 300
PLACEBO_DEFAULT_GEOM = (2.0, 1.9)  # (a/A, b/A) until 30 markers exist (E12 medians); excluded from the verdict
PLACEBO_GEOM_N = 30
VERDICT_MARGIN_R = 0.02
VERDICT_MIN_EFF, VERDICT_MIN_BLOCKS = 30, 20
PLACEBO_HASH_P = 67_108_859        # MATH F-65 two-round quadratic hash modulus (BUILD_PLAN S15)
RECORD_MIN = 20                    # "record: collecting (n = k)" below 20 resolved markers (ARCH §12.7)

# Ranking / Draw Score (ARCH §8.3-§8.4)
DS_RING_BARS, DS_MIN_VALUES = 500, 100
CHALLENGER_BARS = {Mode.FAST: 1, Mode.BALANCED: 2, Mode.LOCK: 2}
ETA_GRID = (5, 10, 20, 40, 60, 80, 100, 120)
RESEARCH_COEF = (1.548, -1.053, -0.174, -0.573)   # eta = b0 + b1 ln d + b2 (ln d)^2 + b3 lvr (E3 B.7 5m-like)
EQIDX_ROOTS = frozenset({"ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K"})
ENERGY_ROOTS = frozenset({"CL", "MCL"})
METALS_ROOTS = frozenset({"GC", "MGC", "SI"})

# Collection caps (ARCH §6.4)
CAP = dict(lqPool=40, lqReg=60, imPark=30, lqWatch=32, deadKeys=64, lqRegions=40, imFvg=60, imOb=30, imIfvg=10,
           tfOpenBar=4000, events=200, markers=50, tags=50, logRing=64, setupTags=64)

# Horizon grid (ARCH §17.3)
H_GRID = (20, 40, 60, 80, 100, 120)
H_CUSTOM = (5, 10)

# =====================================================================================================================
# 6. Inputs (ARCH §17.5) and horizon-derived constants (ARCH §17.3, §10.4)
# =====================================================================================================================


#: ② Show (ARCH §17.5; R-106 item 4): the DOL target ON, everything else OFF
SHOW_DEFAULTS: Dict[str, bool] = {"dolTarget": True, "otherTarget": False, "path": False, "cone": False,
                                  "biasTable": False, "sessionLevels": False, "htfLevels": False, "structure": False,
                                  "liquidityMap": False, "imbalances": False, "ghosts": False}


def check_show(show: Any) -> Dict[str, bool]:
    """The ② Show overrides as given; KeyError for a key that is not in SHOW_DEFAULTS, TypeError for a non-bool."""
    if not isinstance(show, dict):
        raise TypeError(f"show must be a dict of ② Show toggles, not {type(show).__name__}")
    for k, v in show.items():
        if k not in SHOW_DEFAULTS:
            raise KeyError(f"unknown ② Show toggle {k!r}: not one of {', '.join(SHOW_DEFAULTS)}")
        if not isinstance(v, bool):
            raise TypeError(f"② Show toggle {k!r} must be true or false, not {v!r}")
    return show


def _alert_defaults() -> Dict[int, bool]:
    return {int(c): (c in ALERT_DEFAULT_ON) for c in AlertClass}


@dataclass
class Inputs:
    """The inputs that change what SUT-R computes (ARCH §17.5; defaults in bold there). Pure display inputs (colours,
    text size, label position) are kept only where they gate a computation (ARCH §8.5: first-touch geometry only in
    Detailed or Debug) or an exported object (`show`, the ② layer toggles). `INPUT_TITLES` maps each field to its ARCH §17.5 wording so contract input
    overrides by title (apex/validation/stress/contracts) can be applied; the integrator aligns the titles with
    contracts/apex.json once Phase 5 S20 fixes them (README open item AI-R6)."""
    # (1) Quick setup
    mode: str = "BALANCED"                 # BALANCED / FAST / LOCK
    style: str = "Day Trading"             # Scalping / Day Trading / Swing / Custom
    display: str = "Clean"                 # Clean / Detailed / Debug
    look: str = "APEX"                     # APEX / Classic DOL look
    horizon: str = "Auto"                  # Auto / 20 / 40 / 60 / 80 / 100 / 120 / 5 / 10 (5 and 10 Custom only)
    markerColours: str = "Green / Red"
    sizing: str = "Risk-based"             # Risk-based / Fixed contracts
    rangeNeeded: str = "Provisional allowed"   # Provisional allowed / Full
    # (3) Costs
    costSource: str = "Auto preset"        # Auto preset / Manual
    costScenario: str = "BASE"             # LOW / BASE / STRESS
    spreadRtTicks: Optional[float] = 0.0   # Manual: spread round trip (ticks); default 0, minval 0 (R-75)
    slipSideTicks: Optional[float] = 0.0   # Manual: slippage per side (ticks); default 0 (R-75)
    feeSideCash: Optional[float] = 0.0     # Manual: fees per side (cash); default 0 (R-75)
    pctFeeBp: Optional[float] = 0.0        # Manual: percent fee (bp per side); default 0 (R-75)
    thinMult: float = THIN_MULT
    # (4) Events
    eventList: str = ""                    # one line per event "YYYY-MM-DD HH:MM T", America/New_York; empty by default
    # (5) Sessions
    sessTemplate: str = "Auto"             # Auto (from syminfo.type) / CME / FX / crypto / equity
    customSession: bool = False
    # (6) Liquidity sources: None = the style default (ARCH §17.2)
    sources: Dict[str, Optional[bool]] = field(default_factory=lambda: {
        k: None for k in ("chartSwings", "htfStfSwings", "pd", "pw", "pm", "sessions", "eqRegions", "rangeEdges",
                          "chartFvg", "htfFvg", "ob", "breakers", "or", "openingGaps")})
    # (7) Custom timeframes (active only in Custom)
    htfTf: str = "240"
    stfTf: str = "60"
    exeTf: str = "15"
    autoFit: bool = True
    # (9) Alerts: one toggle per class (ARCH §14 defaults)
    alerts: Dict[int, bool] = field(default_factory=_alert_defaults)
    # (11) Advanced / research
    provSweep: bool = False                # provisional sweep tag and alert
    levelLearner: str = "Auto"             # Auto / On / Off (V-LEARN = Off)
    volHysteresis: str = "Hys-B"           # Hys-B / Hys-A
    wCal: Optional[int] = None             # legacy: a Custom W_cal input (not None = Custom with this value); 5,000-20,000
    sisterSwept: bool = False              # OFF [P-E11]
    refSymbol: bool = False                # OFF
    auction: bool = False                  # OFF (M11)
    randomBaseline: bool = False           # OFF, Debug
    engineStart: Optional[int] = None      # optional fixed-date engine start (epoch ms), default none (ARCH §15 rule 4)
    # ⑪ calibration window W_cal as amended by ARCH §20.2 R-113 (appended 2026-12-17, G4): an Auto/Custom switch plus
    # an int input active under Custom (BUILD_PLAN S12 "The form is an Auto/Custom switch plus an input.int with
    # minval = 5000, maxval = 20000 and active = Custom"). Effective window: w_cal_setting + derive_constants.
    wCalMode: str = "Auto"                 # Auto / Custom
    wCalIn: int = 10_000                   # the Custom input, 5,000-20,000; raised to 100 H when smaller (R-113)
    # (2) Show: overrides of SHOW_DEFAULTS, by its keys; empty = the defaults (R-106 item 4)
    show: Dict[str, bool] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.show = dict(check_show(self.show))

    def with_overrides(self, overrides: Optional[Dict[str, Any]]) -> "Inputs":
        """Return a copy with overrides applied; keys may be field names or ARCH titles (INPUT_TITLES)."""
        if not overrides:
            return replace(self)
        by_title = {t: f for f, t in INPUT_TITLES.items()}
        names = {f.name for f in fields(self)}
        kw: Dict[str, Any] = {}
        for k, v in overrides.items():
            name = k if k in names else by_title.get(k)
            if name is None:
                raise KeyError(f"unknown input {k!r}: not a field of Inputs nor an ARCH §17.5 title in INPUT_TITLES")
            kw[name] = v
        return replace(self, **kw)


INPUT_TITLES: Dict[str, str] = {
    "mode": "Operating mode", "style": "Trading style", "display": "Display", "look": "Look", "horizon": "Horizon",
    "markerColours": "Marker colours", "sizing": "Sizing basis", "rangeNeeded": "Range needed for markers",
    "costSource": "Cost source", "costScenario": "Cost scenario", "spreadRtTicks": "Spread RT (ticks)",
    "slipSideTicks": "Slippage per side (ticks)", "feeSideCash": "Fees per side (cash)",
    "pctFeeBp": "Percent fee (bp)", "thinMult": "Thin-window multiplier", "eventList": "Event list",
    "sessTemplate": "Session template", "customSession": "Custom session", "htfTf": "HTF", "stfTf": "STF",
    "exeTf": "EXE", "autoFit": "Auto-fit", "provSweep": "Provisional sweep tag and alert",
    "levelLearner": "Level learner", "volHysteresis": "Volatility hysteresis",
    "wCalMode": "Calibration window W_cal", "wCalIn": "Custom calibration window",
    "sisterSwept": "Sister-swept shift", "refSymbol": "Reference symbol", "auction": "Auction context",
    "randomBaseline": "Random-level baseline", "engineStart": "Engine start date",
}


def resolve_horizon(horizon: str, style: str, tf_sec: int) -> Tuple[int, str]:
    """Effective H in chart bars and an amber note ("" when none) (ARCH §17.3; §1.2 item 6; BUILD_PLAN S10).

    Auto = 60, or 20 on 15m-30m charts. 5 and 10 take effect only with Style = Custom; with any other style the chart
    uses 20 and the note says why (RT_pine P-19).
    """
    h = str(horizon).strip()
    if h.lower() == "auto":
        return (20, "") if 900 <= tf_sec <= 1800 else (60, "")
    v = int(h)
    if v in H_CUSTOM:
        if style == "Custom":
            return v, ""
        return 20, f"H {v} needs the Custom style; using 20"
    if v not in H_GRID:
        raise ValueError(f"horizon {horizon!r} is not on the ARCH §17.3 grid {H_GRID} + {H_CUSTOM}")
    return v, ""


@dataclass(frozen=True)
class HorizonConst:
    """Constants derived from H (ARCH §17.3, §9.2, §9.3, §10.2-§10.4 as corrected by RT_pine P-1/P-2 and RT_math M-13).

    Units: bars unless stated; W_blkTau in tau units (tau = floor(time / tf_ms))."""
    H: int
    S_p: int                 # probe stride max(1, round(H/12)); also the coverage origin stride S
    W_g: int                 # cone ring capacity 33 H
    W_cal: int               # calibration window: Auto = max(10,000, 1,300 S_p); else the input
    B_d: int                 # bars per calendar day round(86,400 / tf_sec) (MATH F-48 spec-fill)
    W_blk: float             # max(2H, min(max(4H, B_d), W_cal/25)), floored at ceil(W_cal/250) (RT_pine P-1)
    W_blkTau: int            # ceil(W_blk / rho_tpl) tau units (RT_pine P-2)
    B_max: int               # ceil(W_cal / W_blk) + 3 (<= 253)
    anchors: Tuple[int, ...]  # {1, 3, round(H/6), round(H/3), round(H/2), round(2H/3), round(5H/6), H}, de-duplicated
    d_app: float             # 0.33 H^0.57 ATR (fallback only, MATH AI-7)
    shockWin: int            # ceil(H/4)
    invalWin: int            # ceil(H/6): invalidated display bars, also the Q_reg window H/6
    N_cov: int               # coverage origins ceil(25 H / S)
    pendingMax: int          # 14 (ceil(H / S_p) + 1)
    rhoTpl: float


#: ARCH §20.2 R-113: under Custom the effective calibration window is max(input, 100 H), so W_blk >= 4 H (MATH F-48)
W_CAL_FLOOR_PER_H = 100
W_CAL_MODES = ("Auto", "Custom")
W_CAL_RANGE = (5_000, 20_000)       # ARCH §10.4 "The input range is 5,000-20,000"


def w_cal_setting(inp: "Inputs") -> Tuple[str, Optional[int]]:
    """(mode, Custom input) of the ⑪ calibration-window inputs (ARCH §17.5 ⑪ as amended by R-113). The legacy field
    `wCal` (not None) means Custom with that value, as it did before the switch existed; else `wCalMode` / `wCalIn`.
    A Custom input outside 5,000-20,000 or an unknown mode raises (the inputs' minval / maxval / options)."""
    if inp.wCal is not None:
        mode, val = "Custom", inp.wCal
    else:
        mode, val = str(inp.wCalMode), inp.wCalIn
    if mode not in W_CAL_MODES:
        raise ValueError(f"Calibration window W_cal must be one of {W_CAL_MODES}, got {mode!r}")
    if mode == "Auto":
        return mode, None
    if isinstance(val, bool) or int(val) != val or not W_CAL_RANGE[0] <= int(val) <= W_CAL_RANGE[1]:
        raise ValueError(f"Custom calibration window must be an int in {W_CAL_RANGE} (ARCH §10.4), got {val!r}")
    return mode, int(val)


def derive_constants(H: int, tf_sec: int, rho_tpl: float = 1.0, w_cal_input: Optional[int] = None,
                     w_cal_mode: Optional[str] = None) -> HorizonConst:
    """Derive the per-H constants of ARCH §17.3 / §10.4. `rho_tpl` is the session template's share of calendar time
    that carries bars (ARCH §10.4: crypto 1.0, CME 0.68, FX 0.71, RTH equities 0.19, ...; see RHO_TPL).

    W_cal (ARCH §20.2 R-113, the S16 carried item `CAL_W = wCalMode == "Custom" ? max(wCalIn, 100 H) : H_WCAL`):
      w_cal_mode "Auto"   -> max(10,000, 1,300 S_p) (unchanged; it already meets 100 H at every grid H);
      w_cal_mode "Custom" -> max(w_cal_input, 100 H) (Custom 5,000 at H = 120 -> 12,000, W_blk 480);
      w_cal_mode None     -> w_cal_input taken as the effective window itself (None = Auto): the MATH F-47/F-48
                             formula path for unit tests of W_blk / B_max at a given window. The engine never uses it
                             (build_context passes the mode from w_cal_setting)."""
    if H <= 0:
        raise ValueError("H must be positive")
    S_p = max(1, pine_round(H / 12))
    w_auto = max(10_000, 1_300 * S_p)
    if w_cal_mode is None:
        W_cal = int(w_cal_input) if w_cal_input is not None else w_auto
    elif w_cal_mode == "Auto":
        W_cal = w_auto
    elif w_cal_mode == "Custom":
        if w_cal_input is None:
            raise ValueError("w_cal_mode 'Custom' needs w_cal_input")
        W_cal = max(int(w_cal_input), W_CAL_FLOOR_PER_H * H)
    else:
        raise ValueError(f"w_cal_mode must be None or one of {W_CAL_MODES}, got {w_cal_mode!r}")
    B_d = max(1, pine_round(86_400 / tf_sec))
    W_blk = max(2 * H, min(max(4 * H, B_d), W_cal / 25))
    W_blk = max(W_blk, ceil_int(W_cal / 250))
    anchors = tuple(sorted({1, 3, pine_round(H / 6), pine_round(H / 3), pine_round(H / 2), pine_round(2 * H / 3),
                            pine_round(5 * H / 6), H} - {0}))
    return HorizonConst(
        H=H, S_p=S_p, W_g=CONE_W_PER_H * H, W_cal=W_cal, B_d=B_d, W_blk=W_blk,
        W_blkTau=ceil_int(W_blk / rho_tpl), B_max=ceil_int(W_cal / W_blk) + 3, anchors=anchors,
        d_app=0.33 * H ** 0.57, shockWin=ceil_int(H / 4), invalWin=ceil_int(H / 6),
        N_cov=ceil_int(COV_HORIZONS * H / S_p), pendingMax=14 * (ceil_int(H / S_p) + 1), rhoTpl=rho_tpl)


# =====================================================================================================================
# 7. Symbol information (mirrors the PineTS harness presets, apex/validation/pine/run_pinets.mjs SYMBOL_PRESETS)
# =====================================================================================================================


@dataclass(frozen=True)
class SymbolInfo:
    """The `syminfo.*` fields SUT-R reads. tickVal = mintick * pointvalue (MATH §0.2 TV)."""
    ticker: str
    tickerid: str
    root: str
    prefix: str
    type: str            # futures / crypto / forex / stock ...
    mintick: float
    pointvalue: float
    timezone: str
    session: str
    volumetype: str = "base"

    @property
    def tickVal(self) -> float:
        return self.mintick * self.pointvalue


def _fut(prefix: str, root: str, mintick: float, pointvalue: float, tz: str = "America/Chicago",
         session: str = "1700-1600") -> SymbolInfo:
    return SymbolInfo(ticker=f"{root}1!", tickerid=f"{prefix}:{root}1!", root=root, prefix=prefix, type="futures",
                      mintick=mintick, pointvalue=pointvalue, timezone=tz, session=session)


#: harness presets (run_pinets.mjs SYMBOL_PRESETS; the session and timezone strings are the harness's approximations)
SYMBOL_PRESETS: Dict[str, SymbolInfo] = {
    "NQ": _fut("CME_MINI", "NQ", 0.25, 20), "MNQ": _fut("CME_MINI", "MNQ", 0.25, 2),
    "ES": _fut("CME_MINI", "ES", 0.25, 50), "MES": _fut("CME_MINI", "MES", 0.25, 5),
    "YM": _fut("CBOT_MINI", "YM", 1.0, 5), "RTY": _fut("CME_MINI", "RTY", 0.1, 50),
    "GC": _fut("COMEX", "GC", 0.1, 100, "America/New_York", "1800-1700"),
    "CL": _fut("NYMEX", "CL", 0.01, 1000, "America/New_York", "1800-1700"),
    "BTC": SymbolInfo(ticker="BTCUSDT", tickerid="BINANCE:BTCUSDT", root="BTCUSDT", prefix="BINANCE", type="crypto",
                      mintick=0.01, pointvalue=1.0, timezone="Etc/UTC", session="24x7"),
    "EURUSD": SymbolInfo(ticker="EURUSD", tickerid="FX:EURUSD", root="EURUSD", prefix="FX", type="forex",
                         mintick=0.00001, pointvalue=1.0, timezone="America/New_York", session="1700-1700",
                         volumetype="tick"),
}


def symbol_info_of(scenario: Optional[Dict[str, Any]], default: str = "NQ") -> SymbolInfo:
    """As run_stress.mjs symbolInfoOf(sc): the preset named by scenario['symbol'] overlaid with scenario['symbol_info']."""
    sc = scenario or {}
    key = str(sc.get("symbol") or default).upper()
    if key not in SYMBOL_PRESETS:
        raise KeyError(f"unknown symbol preset {key}; presets: {sorted(SYMBOL_PRESETS)}")
    base = SYMBOL_PRESETS[key]
    over = {k: v for k, v in (sc.get("symbol_info") or {}).items() if k in {f.name for f in fields(SymbolInfo)}}
    return replace(base, **over) if over else base


def tf_seconds(tf: str) -> int:
    """Pine `timeframe.in_seconds` for the harness's TF strings: minutes as digits, 'D', 'W', 'M' (with an optional
    multiplier prefix). 1M = 2,628,003 s (Pine reference: 30.4167 days)."""
    s = str(tf).strip().upper()
    if s.isdigit():
        return int(s) * 60
    mult = int(s[:-1]) if len(s) > 1 and s[:-1].isdigit() else 1
    unit = s[-1]
    if unit == "S":
        return mult
    if unit == "D":
        return mult * 86_400
    if unit == "W":
        return mult * 604_800
    if unit == "M":
        return mult * 2_628_003
    raise ValueError(f"unsupported timeframe string {tf!r}")


def asset_class(sym: SymbolInfo) -> AssetClass:
    """MATH F-05 / ARCH §8.2 (ARCH §20.2 R-22): the root sets apply only when syminfo.type == "futures" (a stock whose
    root is CL or ES is OTHER; E12 R10 pass 2, NYSE:CL); CRYPTO = syminfo.type == "crypto"; OTHER otherwise."""
    if sym.type == "futures":
        if sym.root in EQIDX_ROOTS:
            return AssetClass.EQIDX
        if sym.root in ENERGY_ROOTS:
            return AssetClass.ENERGY
        if sym.root in METALS_ROOTS:
            return AssetClass.METALS
    if sym.type == "crypto":
        return AssetClass.CRYPTO
    return AssetClass.OTHER


#: session-template share of calendar time that carries bars (ARCH §10.4 RT_pine P-2); "none" = no session template,
#: rho 1.0 (ARCH §20.2 R-40, ref_s12 D12; the hard guard of §10.4 protects the ring)
RHO_TPL = {"crypto": 1.0, "cme": 0.68, "fx": 0.71, "equity_rth": 0.19, "daily_5day": 0.71, "weekly_plus": 1.0,
           "none": 1.0}

#: ARCH §20.2 R-30 template map (A-42; ref_s6 TYPE_TO_TEMPLATE): futures with a CME/CBOT/COMEX/NYMEX prefix -> CME,
#: other futures -> none; forex -> FX; crypto -> CRYPTO; stock, fund, dr, index -> EQUITY; any other type -> none.
#: The names are the TD_RULES keys (M12Out.tdTpl).
CME_PREFIXES = ("CME", "CBOT", "COMEX", "NYMEX")
_TYPE_TO_TEMPLATE = {"futures": "CME", "forex": "FX", "crypto": "CRYPTO", "stock": "EQUITY", "fund": "EQUITY",
                     "dr": "EQUITY", "index": "EQUITY"}


def session_template(sym: SymbolInfo) -> Optional[str]:
    """The "Auto" session template of ARCH §17.5 group 5 by the R-30 map: "CME", "FX", "CRYPTO", "EQUITY" or None (no
    template: a non-CME futures prefix, or any unlisted syminfo.type)."""
    name = _TYPE_TO_TEMPLATE.get(str(sym.type).lower())
    if name == "CME" and not str(sym.prefix).upper().startswith(CME_PREFIXES):
        return None
    return name


def rho_key(tpl: Optional[str], tf_sec: int) -> str:
    """The RHO_TPL key of a session template on a chart TF (ARCH §10.4; ref_s12 rho_tpl): weekly and above 1.0; no
    template 1.0 (R-40, ref_s12 D12); crypto 1.0; daily charts of the other templates 0.71; else the template's own."""
    if tf_sec >= 604_800:
        return "weekly_plus"
    if tpl is None:
        return "none"
    if tpl == "CRYPTO":
        return "crypto"
    if tf_sec >= 86_400:
        return "daily_5day"
    return {"CME": "cme", "FX": "fx", "EQUITY": "equity_rth"}[tpl]


def default_template(sym: SymbolInfo, tf_sec: int) -> str:
    """The "Auto" session template (ARCH §17.5 group 5; §20.2 R-30) mapped onto the RHO_TPL keys. M12 owns the
    template; this pure mapping exists so the engine can size W_blkTau before bar 0."""
    return rho_key(session_template(sym), tf_sec)


def atr_e(a: float, atr200: float) -> float:
    """atrE (ARCH §3.1 M02; MATH F-02; ARCH §20.2 R-53): max(A, ATR200), or A while ATR200 is na (bar < 199). A
    strict max would be na until bar 199 and silently disable ejection and re-entry. na when A is na."""
    if isna(a):
        return NaN
    return float(a) if isna(atr200) else max(float(a), float(atr200))


#: trading-day rules (ARCH §20.2 R-14, M12's `tdIdx`), keyed by the session templates of ARCH §17.5 group 5 ("Auto
#: from syminfo.type: CME / FX / crypto / equity"): (home zone, day-roll shift [min], weekday count). The trading day
#: of a time t is the home-zone date of t + shift (CME: the 18:00 ET reopen starts the next day; FX: 17:00 New York;
#: equity: the calendar date; ref_s6_sessions.TEMPLATES.day_shift_min). Templates with a weekly close count weekdays,
#: so Friday is the trading day before Monday; Saturday and Sunday read as the following Monday (no session ends on
#: them). Crypto trades every day and counts UTC dates. Exchange holidays are not predicted (ARCH §20.2 R-60).
TD_RULES: Dict[str, Tuple[str, int, bool]] = {
    "CME": ("America/New_York", 6 * 60, True),
    "FX": ("America/New_York", 7 * 60, True),
    "EQUITY": ("America/New_York", 0, True),
    "CRYPTO": ("Etc/UTC", 0, False),
}
_TD_MONDAY0 = 4          # 1970-01-05, the first Monday after the epoch, is day 4


def trading_day_index(t_ms: int, tpl: Optional[str]) -> int:
    """M12's trading-day index of the instant t_ms [ms] (ARCH §20.2 R-14; DOL §12.3 RC_FRESH). With no template
    (tpl None or not in TD_RULES) it is the UTC date, in days since 1970-01-01. Otherwise the TD_RULES date of t_ms,
    counted in weekdays from Monday 1970-01-05 (weekday rules) or in days (crypto)."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    rule = TD_RULES.get(tpl) if tpl is not None else None
    if rule is None:
        return int(t_ms // 86_400_000)
    tz, shift, weekdays = rule
    d = _dt.datetime.fromtimestamp((int(t_ms) + shift * 60_000) / 1000.0, ZoneInfo(tz)).date()
    days = (d - _dt.date(1970, 1, 1)).days
    if not weekdays:
        return days
    k = days - _TD_MONDAY0
    week, wd = k // 7, k % 7          # wd 0 = Monday ... 6 = Sunday
    if wd >= 5:                       # Saturday, Sunday -> the following Monday
        week, wd = week + 1, 0
    return week * 5 + wd


# =====================================================================================================================
# 8. UDTs (ARCH §6.1)
# =====================================================================================================================

Key = Tuple[int, int, int]   # (kind, keyTk, formT): the identity across runs (ARCH §6.1; atlas 18 F19 (c))


def key_tk(price: float, mintick: float) -> int:
    """keyTk = math.round(P0 / syminfo.mintick), frozen at creation (ARCH §6.1; DOL §3.3)."""
    return pine_round(price / mintick)


@dataclass(eq=False)
class Liq:
    """One liquidity candidate (ARCH §6.1; DOL §3.2). Identity is the frozen key (kind, keyTk, formT), never `id`.
    eq=False: two objects are the same candidate only by `sameAs` (Pine objects are references)."""
    id: int                  # run-local id (dedupe inside one run only)
    kind: int                # KD_*
    src: int                 # SRC_* (display source)
    side: int                # +1 above price (buy-side), -1 below (sell-side), fixed at confirmation
    tfSec: int               # source timeframe in seconds
    price: float             # level price (pool) or near edge (zone), on the tick grid [price]
    top: float               # [price]; point levels: display depth only (DOL §3.2)
    bottom: float            # [price]
    formT: int               # time of the printing candle [ms]
    confT: int               # time_close of the confirming chart bar [ms]
    anchorBar: int           # display anchor only [bar index]
    confBar: int             # age = bar_index - confBar [bar index]
    keyTk: int               # price in ticks at creation, frozen (RT_pine P-13)
    oTop: float = NaN        # original range at formation [price] (DOL AI-8)
    oBot: float = NaN
    touches: int = 0         # attribute, weight 0
    eqCount: int = 0         # attribute, weight 0
    regionId: int = -1       # M05
    st: int = int(LiqState.CONFIRMED)
    stBar: Optional[int] = None
    maxAway: float = 0.0     # origin lockout, in A' [ATR]
    fill: float = 0.0        # zones: consumed share of the original range [0..1]
    rc: int = 0              # reason-code bits (weight 0)
    lastTouch: Optional[int] = None   # bar of the last touch episode (DOL AI-8)
    dAtr: float = NaN        # M17 cache [ATR]
    dTk: Optional[int] = None  # M17 cache [ticks]
    pPrior: float = NaN      # K3 frozen prior at the current H (M17)
    rank: Optional[int] = None  # K2 within side (M17)
    # ARCH §6.1 / §20.2 R-93 (R-67 start-point export; record-only, no output reads them): the formation window
    # [wT0, wT1) of a windowed kind (NR7 range edge, registry, session, prior-period, STF, HTF level, HTF FVG; None
    # for chart swings, chart FVGs, OB, breaker, gap), and the window start wS. All three are set at creation with
    # the key, copied from the registry entry on re-entry, and never changed by a merge, an outer print or a crop.
    wT0: Optional[int] = None   # [ms]
    wT1: Optional[int] = None   # [ms]
    wS: Optional[int] = None    # [ms] open time of the first chart bar the detection reads; None = never P (R-67)

    def key(self) -> Key:
        return (self.kind, self.keyTk, self.formT)

    def sameAs(self, other: "Liq") -> bool:
        return other is not None and self.key() == other.key()

    @property
    def isZone(self) -> bool:
        return self.kind in ZONE_KINDS

    def nearEdge(self) -> float:
        """The level price for a point level, the near edge for a zone. `price` holds it for both (ARCH §6.1); M06's
        zone crop keeps price == near edge (DOL §5.3 Z4)."""
        return self.price

    def distance(self, c: float, a: float) -> float:
        """d = abs(P - C) / A in ATR units (MATH F-04); na when A <= 0 or na (MATH §0.3)."""
        if isna(a) or isna(c) or a <= 0:
            return NaN
        return abs(self.price - c) / a

    def touched(self, high: float, low: float, tick: float) -> bool:
        """Touch without trade-through (ARCH §6.2; DOL §2): side +1 high >= P - tick and high <= P; mirrored."""
        p = self.price
        if self.side > 0:
            return high >= p - tick and high <= p
        return low <= p + tick and low >= p

    def tradedThrough(self, high: float, low: float) -> bool:
        """The one sweep definition (DOL §2; ARCH §10.1 O1): side +1 high > P, side -1 low < P; equality is no hit."""
        return high > self.price if self.side > 0 else low < self.price


def new_liq(id: int, kind: int, src: int, side: int, tfSec: int, price: float, top: float, bottom: float, formT: int,
            confT: int, anchorBar: int, confBar: int, mintick: float, **kw: Any) -> Liq:
    """Create a Liq in state 3 with its frozen key and original range (DOL §3.2-§3.3)."""
    return Liq(id=id, kind=kind, src=src, side=side, tfSec=tfSec, price=price, top=top, bottom=bottom, formT=formT,
               confT=confT, anchorBar=anchorBar, confBar=confBar, keyTk=key_tk(price, mintick),
               oTop=kw.pop("oTop", top), oBot=kw.pop("oBot", bottom), **kw)


@dataclass(eq=False)
class Watch:
    """Post-sweep bookkeeping, states 7b -> 9/10/12, up to 2 + 11 bars (ARCH §6.1; DOL §5.3 L7-L11). 32, FIFO."""
    kind: int
    keyTk: int
    formT: int
    side: int
    price: float             # P [price]
    ts: int                  # sweep bar (first bar with high > P) [bar index]
    Aw: float                # A' frozen at the sweep: A_{ts-1} [price]
    pen: float               # max penetration / A_w [ATR]
    k: int = 0               # closes since ts
    st: int = int(LiqState.SWEPT)
    accBar: Optional[int] = None
    gap: bool = False        # open beyond P at ts: no sweep evidence

    def key(self) -> Key:
        return (self.kind, self.keyTk, self.formT)


@dataclass(eq=False)
class Region:
    """M05 price region, rebuilt each bar, <= 40 (ARCH §6.1; DOL §4.3)."""
    side: int
    lo: float
    hi: float
    centre: float
    nMembers: int
    nIndep: int              # distinct formT
    srcMask: int
    touches: int
    dAtr: float
    primaryKey: Optional[Key] = None
    nFam: int = 0            # source families, counted per member (ARCH §20.2 R-13, R-57); RC_CONFLUENCE at >= 2


@dataclass(eq=False)
class Zone:
    """FVG / OB / iFVG tracker (ARCH §6.1 "v2 fields + ce, formAtr, mitig, nMerged, owned box handle"). The v2 field
    list is not reproduced here (independence rule): the fields below are the ones ARCH and DOL §3.1/§5.3 use."""
    kind: int                # KD_FVG_UP / KD_FVG_DN / KD_OB_UP / KD_OB_DN
    dir: int                 # +1 bullish, -1 bearish
    top: float
    bottom: float
    oTop: float
    oBot: float
    formT: int               # time of the middle candle (FVG) [ms]
    confT: int
    confBar: int
    tfSec: int
    ce: float                # consequent encroachment (mid) [price]
    formAtr: float           # A at formation [price]
    mitig: int = 0           # 0 none / 1 touch / 2 CE / 3 full
    nMerged: int = 1         # void merge of same-direction runs
    qual: float = NaN        # v2 quality, clutter filter only (DOL §3.2)
    isIfvg: bool = False
    liqKey: Optional[Key] = None   # key of the Liq candidate it feeds, if any
    boxId: Optional[int] = None    # owned drawing handle (M25)


@dataclass(eq=False)
class Ext:
    """External registry entry (ARCH §6.1; DOL §3.4): STF/HTF pivots, PD/PW/PM, sessions, OR. <= 60, evict the
    farthest in atrE. Re-entry keeps the entry's key."""
    kind: int
    src: int
    side: int
    price: float
    tfSec: int
    formT: int
    confT: int
    keyTk: int
    anchorT: int             # time the anchor scan starts from (f_anchorScan) [ms]
    wT0: Optional[int] = None   # formation window [wT0, wT1) (ARCH §6.1, §20.2 R-93), copied into the Liq on re-entry
    wT1: Optional[int] = None

    def key(self) -> Key:
        return (self.kind, self.keyTk, self.formT)


@dataclass(eq=False)
class Probe:
    """Calibration probe (ARCH §6.1, §10.2). Resolution counts bars (bar_index - bar0 = H), never tau."""
    side: int
    b: int                   # bucket 1..7 (BUCKET_EDGES)
    key: Key
    P: float                 # level price at issue [price]
    d: float                 # distance at issue [ATR]
    pDisp: float             # frozen displayed value at issue (K3 or K4 number graded by the gate)
    pPrior: float            # frozen prior at issue (K3)
    tau0: int                # issue timestamp index
    bar0: int                # issue bar_index
    issueT: int              # issue time [ms]
    g: Optional[int]         # tercile at issue
    s: int                   # session bucket SB_*
    role: int                # 1 = that side's best target (role-1 subset), else 0


@dataclass(eq=False)
class Trade:
    """O7 ledger record: marker, mirror or placebo (ARCH §6.1, §12.8; E17 T6 fills). open <= 64; closed in rings of
    300 per role. Net R = (s (exit - fill) - c) / S; gross R = net R + CRR, CRR = c / S (RT_math pass 2)."""
    role: int                # TradeRole
    side: int                # +1 long, -1 short
    key: Optional[Key]       # key of T (marker, mirror) or None (placebo)
    emitT: int               # emission bar time [ms]
    emitBar: int             # emission bar_index (time exit at emitBar + H)
    H: int
    T: float                 # target [price]
    I: float                 # stop [price]
    c: float                 # round-trip cost [price], charged once
    S: float                 # R unit abs(C_decision - I) [price]
    status: int = int(TradeStatus.WAIT_FILL)
    entry: float = NaN       # fill at the open of the bar after emission
    entryBar: Optional[int] = None
    exit: float = NaN
    exitBar: Optional[int] = None
    netR: float = NaN        # [R]
    bars: Optional[int] = None
    defaultGeom: bool = False   # placebo with the default 2.0 / 1.9 geometry: shown, excluded from the verdict

    @property
    def crr(self) -> float:
        return self.c / self.S if self.S > 0 else NaN

    @property
    def grossR(self) -> float:
        return self.netR + self.crr if not isna(self.netR) else NaN


@dataclass(eq=False)
class Scen:
    """The live scenario shown on the chart (ARCH §6.1, §12.6). One at a time."""
    side: int
    key: Key                 # key of T
    T: float
    I: float
    C_emit: float            # C at the decision bar (frozen at t) [price]
    emitT: int
    emitBar: int
    H: int
    state: int = int(ScenState.LIVE)
    endBar: Optional[int] = None


@dataclass(eq=False)
class Marker:
    """Drawn marker and its outcome tag (ARCH §6.1, §12.5). 50 FIFO; the label is deleted with its record."""
    side: int
    emitT: int
    emitBar: int
    labelId: Optional[int] = None
    tagId: Optional[int] = None
    tradeId: Optional[int] = None


@dataclass(eq=False)
class Feat:
    """Feature registry row (ARCH §6.1; REGISTRY §0.1). Every directional weight is 0 (ARCH principle 7)."""
    name: str
    group: str
    L: int                   # evidence level 1-4
    dq: int = int(FeatState.VALID)
    value: float = NaN
    wDir: float = 0.0

    def __post_init__(self) -> None:
        if self.wDir != 0.0:
            raise ValueError("Feat.wDir must be 0 (ARCH principle 7: zero directional weight is structural)")


@dataclass(eq=False)
class QBuf:
    """One cone ring with an optional sorted mirror (ARCH §6.1; E14 P2). Grows by push up to `cap`, then overwrites
    cyclically from the oldest value; no na pre-fill (ARCH §9.2). The sorted mirror is kept in step for O(log n)
    quantiles at k = H. Quantile formulas (Hazen, MATH F-38) belong to M20, not here."""
    cap: int
    mirrorOn: bool = False
    ring: List[float] = field(default_factory=list)
    sorted: List[float] = field(default_factory=list)
    head: int = 0            # index of the oldest value once the ring is full

    def push(self, x: float) -> Optional[float]:
        """Append x; return the evicted value (None while growing)."""
        if isna(x):
            raise ValueError("QBuf.push: na values never enter a ring (ARCH §9.2: skipped, not stored)")
        old: Optional[float] = None
        if len(self.ring) < self.cap:
            self.ring.append(x)
        else:
            old = self.ring[self.head]
            self.ring[self.head] = x
            self.head = (self.head + 1) % self.cap
        if self.mirrorOn:
            if old is not None:
                j = bisect.bisect_left(self.sorted, old)
                if j >= len(self.sorted) or self.sorted[j] != old:
                    raise AssertionError("QBuf mirror out of sync")
                del self.sorted[j]
            bisect.insort_right(self.sorted, x)
        return old

    def size(self) -> int:
        return len(self.ring)

    def ordered(self) -> List[float]:
        """Values oldest first."""
        return self.ring[self.head:] + self.ring[:self.head] if len(self.ring) == self.cap else list(self.ring)


# =====================================================================================================================
# 9. Module state containers (ARCH §3.1 "Owns"; ARCH §5: one var UDT per module). Cross-module reads use only the
#    fields declared here; a module may return a subclass with private fields from its init function.
# =====================================================================================================================


@dataclass
class M01State:
    integRing: Deque[bool] = field(default_factory=lambda: deque(maxlen=INTEG_RING))   # GAP or HOLE per bar
    engineBars: int = 0                  # confirmed engine bars so far
    dq: Dict[str, int] = field(default_factory=dict)        # subsystem -> DQ
    dqPrev: Dict[str, int] = field(default_factory=dict)


@dataclass
class M04State:
    lqPool: List[Liq] = field(default_factory=list)          # <= 40 live candidates
    lqReg: List[Ext] = field(default_factory=list)           # <= 60 registry entries
    imPark: List[Liq] = field(default_factory=list)          # <= 30 parked HTF zones
    idCounter: int = 0
    tfOpenBar: Dict[int, int] = field(default_factory=dict)  # HTF open time -> chart bar_index (<= 4,000 pairs)


@dataclass
class M05State:
    lqRegions: List[Region] = field(default_factory=list)   # rebuilt each bar, <= 40


@dataclass
class M06State:
    lqWatch: List[Watch] = field(default_factory=list)      # <= 32, FIFO
    deadKeys: Deque[Key] = field(default_factory=lambda: deque(maxlen=CAP["deadKeys"]))   # 64-entry ring


@dataclass
class M07State:
    imFvg: List[Zone] = field(default_factory=list)          # <= 60
    imOb: List[Zone] = field(default_factory=list)           # <= 30, OFF by default
    imIfvg: List[Zone] = field(default_factory=list)         # <= 10


@dataclass
class M17State:
    bestUp: Optional[Liq] = None          # T+ after the challenger rule
    bestDn: Optional[Liq] = None          # T-
    chalKey: Dict[int, Optional[Key]] = field(default_factory=lambda: {1: None, -1: None})
    chalCount: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})
    classicChalKey: Optional[Key] = None  # Classic zone 2-bar challenger (ARCH §13.2; BUILD_PLAN S10)
    classicChalCount: int = 0
    classicKey: Optional[Key] = None
    dsRing: Deque[Tuple[float, float]] = field(default_factory=lambda: deque(maxlen=DS_RING_BARS))  # (eta+, eta-)
    dsSorted: List[float] = field(default_factory=list)      # sorted mirror of the <= 1,000 ring values
    leadSide: int = 0


@dataclass
class M20State:
    rings: Dict[Tuple[int, int], QBuf] = field(default_factory=dict)   # (anchor k, tercile g) -> ring, cap W_g
    covRing: Deque[Tuple[float, float, float]] = field(default_factory=deque)   # scored origins (cover, below, above)
    covPending: Deque[Any] = field(default_factory=deque)    # origins awaiting t0 + H


@dataclass
class M21State:
    pending: Deque[Probe] = field(default_factory=deque)     # FIFO by issue bar, <= pendingMax
    blocks: List[float] = field(default_factory=list)        # flat ring, stride 144, <= B_max blocks
    blockIndex: List[int] = field(default_factory=list)      # tau block index of each stored block
    acc: List[float] = field(default_factory=lambda: [0.0] * BLOCK_STATS)   # window accumulator
    shift: List[float] = field(default_factory=lambda: [0.0] * 7)          # OE50 shifts after PAV, buckets 1..7
    gate: Dict[int, int] = field(default_factory=lambda: {int(Outcome.O1): 0, int(Outcome.O5): 0})
    discarded: int = 0
    evicted: int = 0


@dataclass
class M23State:
    sm: int = int(SignalState.NEUTRAL)
    pending: Optional[Dict[str, Any]] = None          # BALANCED: side, key, T, I, C_t, bar (frozen at t)
    scen: Optional[Scen] = None
    lastMarkerBar: Dict[int, Optional[int]] = field(default_factory=lambda: {1: None, -1: None})
    marked: Deque[Tuple[int, Key]] = field(default_factory=lambda: deque(maxlen=MARKED_SET))   # (side, key)
    openTrades: List[Trade] = field(default_factory=list)   # <= 64
    closed: Dict[int, Deque[Trade]] = field(default_factory=lambda: {
        int(r): deque(maxlen=LEDGER_RING) for r in TradeRole})
    markerGeom: Deque[Tuple[float, float]] = field(default_factory=lambda: deque(maxlen=PLACEBO_GEOM_N))  # (a/A, b/A)
    placeboSkipped: int = 0
    invalidFills: int = 0


@dataclass
class M24State:
    lastKey: Dict[int, Any] = field(default_factory=dict)    # class -> last (side, key) or scenario id


@dataclass
class M25State:
    markers: Deque[Marker] = field(default_factory=lambda: deque(maxlen=CAP["markers"]))
    tags: Deque[Dict[str, Any]] = field(default_factory=lambda: deque(maxlen=CAP["tags"]))   # outcome-tag records
    nextId: int = 0
    polySig: Optional[Tuple[Any, ...]] = None


@dataclass
class M26State:
    logRing: Deque[str] = field(default_factory=lambda: deque(maxlen=CAP["logRing"]))
    inv: Dict[str, int] = field(default_factory=dict)        # invariant counters (ARCH §6.2; DOL §5.5; X-*)


@dataclass
class EngineState:
    """Every module's `var` state. Modules without state (M02, M05's inputs, M15, M16, M18, M19, M22) have None.
    The integrator's modules (M01, M03, M08-M14, M20, M21, M24-M26) may use any container type; the types above are
    the contract only where another module reads the state (lqPool, lqReg, imPark, lqWatch, deadKeys, bestUp/bestDn,
    the M21 read API, the M23 scenario)."""
    m01: Any = None
    m03: Any = None
    m04: Optional[M04State] = None
    m05: Optional[M05State] = None
    m06: Optional[M06State] = None
    m07: Optional[M07State] = None
    m08: Any = None
    m09: Any = None
    m10: Any = None
    m12: Any = None
    m13: Any = None
    m14: Any = None
    m17: Optional[M17State] = None
    m20: Any = None
    m21: Any = None
    m23: Optional[M23State] = None
    m24: Any = None
    m25: Any = None
    m26: Any = None


# =====================================================================================================================
# 10. Per-bar module outputs (ARCH §3.1 "Outputs"; names from BUILD_PLAN "Interfaces"). Produced on engine bars only;
#     a later module reads an earlier one's output of the same bar through BarOutputs (ARCH §3.2 In(t)); anything
#     from an earlier bar comes from EngineState (In(t-1)). A module may return a subclass with extra fields.
# =====================================================================================================================


@dataclass
class PivotEvent:
    """A confirmed pivot (MATH F-08; ARCH §3.1 M03): knowable at i + p, stamped at the confirmation bar."""
    p: int                   # 3 internal, 5 swing (HTF rows p = 3)
    side: int                # +1 swing high, -1 swing low
    price: float
    formT: int               # time of the pivot bar i
    confT: int               # time_close of the confirmation bar
    pivotBar: int            # i
    tfSec: int               # source TF (chart, STF or HTF)
    row: Optional[str] = None  # M13 pivots: their context row, "HTF" or "STF" (ARCH §20.2 R-11: `src` comes from the
                             # row, never from tfSec); None for M03's chart pivots


@dataclass
class LifeEvent:
    """One lifecycle transition of one object (DOL §5.4 per-object record)."""
    key: Key
    side: int
    fromSt: int
    toSt: int                # destination LiqState (the probe's event code, README AI-R3)
    label: int = int(LifeLabel.NONE)
    gap: bool = False
    wasBest: bool = False    # the object was T_sigma at t-1 (tradedBest)
    rankPrev: Optional[int] = None


@dataclass
class SessionLevel:
    """A session or calendar level that became final this bar (ARCH §3.1 M12; E8 D.2.3)."""
    src: int                 # SRC_ASIA / SRC_LDN / SRC_NYAM / SRC_NYPM / SRC_CUSTOM / SRC_OR / SRC_PD / SRC_PW / SRC_PM
    high: float
    low: float
    startT: int              # window start time = formT of the level [ms]
    endT: int
    exact: bool              # EXACT / APPROX
    tfSec: int
    hiBar: Optional[int] = None   # session levels: the chart bar that printed the high (ARCH §20.2 R-165 (a)); None:
    loBar: Optional[int] = None   # ... the low; not known, M04 scans for it


@dataclass
class M01Out:
    warm: bool                         # bar >= 513 with A-bar and the percentile valid gate (N0); not part of dataOK
    integInH: bool                     # any GAP/HOLE in (t - H, t]
    integShareH: float                 # share of the last H bars with an integrity flag (FQS Q_data)
    dq: Dict[str, int] = field(default_factory=dict)   # subsystem -> DQ
    dqBlockedNow: List[str] = field(default_factory=list)   # subsystems that changed to BLOCKED this bar (alert 14)
    warmText: str = ""                 # N0 binding counter text ("warming up 412/513" or "volatility slots 3/5 ...")
    stdChart: bool = True              # chart.is_standard (ARCH §3.1 row 01; §20.2 R-47; REG DQ-04): False on Heikin
                                       # Ashi, Renko, ... -> N1. The M01 provider reads the harness flag
                                       # scenario["chart_is_standard"] (default True)


@dataclass
class M02Out:
    """M02 has no state; its E0 output binds the Phase A values of this bar (ARCH §3.1 row 02)."""
    tr: float
    atr14: float                       # A [price]
    atr100: float                      # A-bar [price]
    atrE: float                        # max(A, ATR200), A while ATR200 is na (ARCH §20.2 R-53; atr_e()) [price],
                                       # ejection/re-entry only
    lvr: float                         # ln(A / A-bar)
    uBl: float                         # sqrt(A A-bar) [price]
    tickVal: float                     # mintick * pointvalue [cash]
    assetClass: int
    tfGroupLe15: bool                  # TF group: chart TF <= 15 min


@dataclass
class M13Out:
    newD: bool = False
    newW: bool = False
    newM: bool = False
    newHTF: bool = False
    newSTF: bool = False
    newEXE: bool = False
    qH: float = 0.0                    # row quality q_k (0 while warming, HTF <= chart TF, na, or stale)
    qS: float = 0.0
    qE: float = 0.0
    sH: int = 0                        # row structure states s_k
    sS: int = 0
    sE: int = 0
    pdH: float = NaN                   # previous completed D/W/M high/low, validity-flagged (RT_pine P-11)
    pdL: float = NaN
    pwH: float = NaN
    pwL: float = NaN
    pmH: float = NaN
    pmL: float = NaN
    pdValid: bool = False
    pwValid: bool = False
    pmValid: bool = False
    pdT: Optional[int] = None          # formT of the completed D/W/M period = the R4-R6 request's time[1], the period's
    pwT: Optional[int] = None          # open [ms] (ARCH §20.2 R-11; built S4); None while the level is not valid
    pmT: Optional[int] = None
    pivots: List[PivotEvent] = field(default_factory=list)   # HTF/STF pivots delivered this bar
    htfFvg: List[Zone] = field(default_factory=list)         # HTF FVGs delivered this bar


@dataclass
class M12Out:
    slotIdx: Optional[int] = None      # 30-minute home-zone slot (60 on 1h)
    sessBucket: int = SB_OTHER         # gate clause (e') bucket
    inSessMask: int = 0                # bit per session window the bar lies in (probe "session-in flags")
    thinWin: bool = False              # CME 16:00-18:00 ET
    levels: List[SessionLevel] = field(default_factory=list)   # final this bar (sessions, OR, PD/PW/PM via M13)
    brkK: List[int] = field(default_factory=list)              # bar offsets k_j of scheduled breaks in (t, t + H]
    brkType: List[str] = field(default_factory=list)           # "daily_halt" / "weekend_holiday" / "rth_overnight"
    template: str = ""                 # RHO_TPL key
    rhoTpl: float = NaN
    tdIdx: Optional[int] = None        # trading-day index of this bar (ARCH §20.2 R-14): trading_day_index(time,
                                       # tdTpl); M17's RC_FRESH reads it. None = the provider did not compute it
    tdTpl: Optional[str] = None        # the trading-day rule in use (a TD_RULES key: CME / FX / EQUITY / CRYPTO);
                                       # None = no session template (the UTC date, R-14)


@dataclass
class M14Out:
    tierDecision: int = int(EventTier.NONE)   # tier whose window [e - pre, e + post] overlaps the decision bar
    tierEntry1: int = int(EventTier.NONE)     # ... the entry bar t + 1 (FAST)
    tierEntry2: int = int(EventTier.NONE)     # ... the entry bar t + 2 (BALANCED, checked at emission)
    tierARemainder: bool = False              # inside the remainder of a tier-A window (MARGINAL)
    # ARCH §11.3 split (ARCH §20.2 R-47: "M14 exports POOR vs MARGINAL per §11.3"); the decision bar t and the entry
    # bar t + 1 (FAST, and BALANCED checked at t); t + 2 separately (BALANCED, checked at emission)
    evPoor: bool = False                      # rung 2: the POOR part [e - pre, e + 15 min] of a tier-A / A-FOMC window
                                              # overlaps the decision bar or the entry bar t + 1
    evPoorEntry2: bool = False                # rung 2 for the entry bar t + 2
    evMarginal: bool = False                  # rung 5, event clauses: a tier-B window on the decision or entry bar,
                                              # the remainder (e + 15 min, e + post] of a tier-A window on them, or a
                                              # registered event inside (t, t + H]
    evInH: bool = False                       # a registered event inside (t, t + H]
    aheadA30: bool = False                    # first confirmed bar within 30 min of a tier-A event (alert 13)
    listState: int = int(EventListState.EMPTY)


@dataclass
class M21ResolveOut:
    nResolved: int = 0
    nDiscarded: int = 0                       # HOLE windows and late > 400 (counted, MATH F-46)
    k4On: bool = False                        # the gate for the displayed outcome at this H (plot 18)
    gate: Dict[str, Any] = field(default_factory=dict)   # clause states (a)-(g), deff, n, S, V per outcome
    oeShift: List[float] = field(default_factory=lambda: [0.0] * 7)   # after PAV (ARCH §10.3)
    driftFired: bool = False
    calN: int = 0
    calDeff: float = NaN


@dataclass
class M21IssueOut:
    nIssued: int = 0
    issueBar: bool = False                    # tau mod S_p == 0 and warm


@dataclass
class M03Out:
    pivots: List[PivotEvent] = field(default_factory=list)   # chart pivots confirmed this bar (p = 3 and 5)
    protH: float = NaN
    protL: float = NaN
    sStr: int = 0                             # structure state (weight 0)
    bos: int = 0                              # close-rule break this bar: +1 up, -1 down, 0 none
    choch: int = 0
    rangeFreeze: Optional[Tuple[float, float, int]] = None   # (high edge, low edge, formT) when the NR7 box froze
    rcBits: int = 0                           # failed-break / MSS / EQ reason bits (weight 0)


@dataclass
class M06Out:
    events: List[LifeEvent] = field(default_factory=list)    # every per-object transition this bar
    evCode: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})   # aggregate per side: destination state
    evSweep: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})    # L6 or L7
    evReject: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # L6
    evReclaim: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})  # L8, L10
    evAccept: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # L9
    evConsume: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})  # L11, Z3
    evZonePartial: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # Z4
    tradedBest: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})
    invariantHits: Dict[str, int] = field(default_factory=dict)   # increments for M26's counters


@dataclass
class M06Live:
    """State 7a and the provisional sweep (ARCH §6.2, §14): `...Live`, never written to state."""
    provSweepLive: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})


@dataclass
class M07Out:
    newFvg: List[Zone] = field(default_factory=list)
    toInsert: List[Liq] = field(default_factory=list)        # chart FVG candidates handed to M04's insert API (E6)
    toInsertHtf: List[Liq] = field(default_factory=list)     # HTF FVG candidates (pool or imPark)
    newIfvg: bool = False                                    # alert class 15


@dataclass
class M04Out:
    inserted: List[Key] = field(default_factory=list)        # created this bar (probe insert-bar flag)
    merged: List[Key] = field(default_factory=list)
    arrivalRejected: List[Key] = field(default_factory=list)  # edge E-5 guards (X-ARRIVE)
    events: List[LifeEvent] = field(default_factory=list)    # 3 -> 4, 13 (ejection), 14 (trim)
    sizes: Dict[str, int] = field(default_factory=dict)      # lqPool, lqReg, imPark


@dataclass
class M05Out:
    lqRegions: List[Region] = field(default_factory=list)


@dataclass
class M08Out:
    trState: int = 0                          # descriptive, weight 0


@dataclass
class M09Out:
    pct: float = NaN                          # pct_ds (<= 1h) or pct_raw (> 1h): plot 16 "Vol percentile" [0..100]
    pctIsDs: bool = True
    vState: int = int(VState.WARMUP)
    dwell: int = 0
    g: Optional[int] = None                   # cone tercile 0/1/2, None while warming
    shockAge: Optional[int] = None            # bars since the last TR >= 3 A[1]; None if none on record
    slotWarmMin: Optional[int] = None         # min sessions over the slots used in the last 500 bars (N0 counter)


@dataclass
class M10Out:
    wV: float = 0.0                           # volume trust weight [P-E10]
    rvol: float = NaN
    thin: bool = False                        # readout only
    volDq: int = int(DQ.OK)


@dataclass
class M16Out:
    regimeLbl: str = ""
    regimeChange: bool = False
    qReg: float = NaN                         # FQS factor: 1 if the tercile is unchanged >= H/6 bars, else 0.8
    expanded: bool = False                    # the one label-gated permission


@dataclass
class M17Out:
    bestUp: Optional[Liq] = None              # T+ (after the challenger rule)
    bestDn: Optional[Liq] = None              # T-
    leadSide: int = 0                         # +1 / -1 / 0 (equal priors: no leading side)
    dAtrUp: float = NaN                       # plot 5
    dAtrDn: float = NaN                       # plot 6
    pPriorUp: float = NaN                     # K3, frozen prior (never exported as a number)
    pPriorDn: float = NaN
    pDispUp: float = NaN                      # p_prior + OE50 shift (K3 until the gate; plots 9-10 only when K4)
    pDispDn: float = NaN
    approachingUp: bool = False               # derived state 5
    approachingDn: bool = False
    dsUp: Optional[int] = None                # plot 7; None ("DS -") while the ring holds < 100 values
    dsDn: Optional[int] = None                # plot 8
    cell: int = int(PriorCell.NONE)
    ranks: Dict[int, List[Key]] = field(default_factory=lambda: {1: [], -1: []})   # in-band keys, rank order
    probeCands: Dict[Tuple[int, int], Liq] = field(default_factory=dict)   # (side, bucket) -> nearest Active
    tgtChgWhy: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})   # cause code of a T change (X-WHY)
    newLead: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # alert class 8
    geom: Optional["M17Last"] = None          # ETA50 and first-touch geometry; only in Detailed or Debug (ARCH E10)


@dataclass
class M17Last:
    """ETA50 and first-touch geometry (ARCH §4.2 E10, §8.5): computed in the engine only when Display is Detailed or
    Debug; K3, never exported as a number (M17Out.geom)."""
    etaUp: Optional[int] = None
    etaDn: Optional[int] = None
    ftUp: float = NaN                         # Pi(a, b; H)
    ftDn: float = NaN                         # Pi(b, a; H)
    ftNeither: float = NaN


@dataclass
class M18Out:
    sStr: int = 0
    Ac: float = NaN                           # MTF consensus; na when sum q_k = 0


@dataclass
class M20Out:
    q10H: float = NaN                         # Q at k = H for g_t (or pooled under U0) [ATR]
    q50H: float = NaN
    q90H: float = NaN
    rangeQ10: float = NaN                     # plot 13: C_t + A_t q10; na when NONE
    rangeQ90: float = NaN                     # plot 14
    coneStatus: int = int(ConeStatus.NONE)
    nEffH: float = NaN                        # size(R_{H,g_t}) / H
    nEffPooled: float = NaN
    needBarsTercile: Optional[int] = None     # N7: 3 (10 H - size(R_{H,g_t}))
    needBarsPooled: Optional[int] = None      # NONE label: 10 H - sum_g size(R_{H,g})
    EM_H: float = NaN                         # A_t M_{H,g_t} or the labelled fallback [price]
    emFallback: bool = False
    M_Hg: float = NaN
    covHat: float = NaN                       # plot 15; na while n_eff,cov < 25
    covNeff: float = NaN
    fqs: float = NaN                          # K1


@dataclass
class SidePlan:
    """M22 output per side (ARCH §11; BUILD_PLAN S13 names stopUp/stopDn, crr*, crrP*, ...)."""
    side: int
    stop: float = NaN                         # I [price]; na = INCOMPLETE "no structural stop"
    stopKey: Optional[Key] = None
    b: float = NaN                            # abs(C - I) / A [ATR]
    S: float = NaN                            # abs(C - I) [price]
    D: float = NaN                            # abs(T - C) [price]
    c: float = NaN                            # round-trip cost [price] (cPx)
    costState: int = int(CostState.INCOMPLETE)
    crr: float = NaN
    crrP: float = NaN                         # CRR' (plot 12 for the exported side)
    crrPfix: float = NaN
    gapR: float = NaN                         # CRR' - CRR
    cmr: float = NaN
    rrG: float = NaN
    rrN: float = NaN
    be: float = NaN
    drag: float = NaN                         # -CRR (RT_math pass 2)
    lReal: float = NaN
    tradeState: int = int(TradeState.INCOMPLETE)
    tradeReason: str = ""


@dataclass
class M22Out:
    plan: Dict[int, SidePlan] = field(default_factory=lambda: {1: SidePlan(1), -1: SidePlan(-1)})
    cmrH: float = NaN                         # c / EM_H at the selected H
    gapUnknown: bool = False                  # no session template: tradeState INCOMPLETE "gap risk unknown: no
                                              # session template", CRR', CRR'_fix and gap_R na (ARCH §11.3 rung 1,
                                              # §20.2 R-42); N2 second text (sutr_signal AI-S26)


@dataclass
class M23Out:
    sgState: int = 0                          # plot 1: live scenario side -1/0/+1
    markEvt: int = 0                          # plot 2: -1/0/+1 on emission bars only
    reasonCode: Optional[int] = None          # plot 17: first failing check for the leading side (Reason)
    checkBits: Dict[str, bool] = field(default_factory=dict)   # D / V / C / Q / M check results
    scen: Optional[Scen] = None
    scenEnd: Optional[Tuple[int, int]] = None   # (side, ScenState) when a scenario ended this bar
    qualifying: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # Q_s,t
    opened: List[Trade] = field(default_factory=list)          # ledger records opened this bar
    closed: List[Trade] = field(default_factory=list)          # ledger records resolved this bar
    stopShown: float = NaN                    # plot 11 (README AI-R1)
    crrPShown: float = NaN                    # plot 12 (README AI-R1)


@dataclass
class AlertEvent:
    """One bundled alert() call or alertcondition firing (ARCH §14; run_python_ref.py schema)."""
    type: str                                 # "alert" | "alertcondition"
    id: str
    message: str
    freq: Optional[str]                       # "once_per_bar_close" | "once_per_bar" | None
    title: Optional[str] = None
    classes: Tuple[int, ...] = ()             # AlertClass values bundled in this call
    keys: Tuple[Any, ...] = ()                # (class, side, key) dedupe keys
    prices: Tuple[Tuple[float, ...], ...] = ()  # alert(): per line, the unrounded prices it prints, in printed order


@dataclass
class M24Out:
    alerts: List[AlertEvent] = field(default_factory=list)
    classMask: int = 0                        # probe: bit (class - 1) per class fired this bar
    levelKey: Optional[Key] = None            # probe: level key of the bar's highest-priority keyed class


@dataclass
class M26Out:
    inv: Dict[str, int] = field(default_factory=dict)          # invariant counters after this bar


@dataclass
class Drawings:
    """End-of-run object sets (VALIDATION_PLAN §1.2: markers, outcome tags, target lines, path and cone points),
    in run_python_ref.py's schema plus the parity fields (x, text)."""
    lines: List[Dict[str, Any]] = field(default_factory=list)      # {x1, y1, x2, y2, role}
    boxes: List[Dict[str, Any]] = field(default_factory=list)      # {left, top, right, bottom, role}
    labels: List[Dict[str, Any]] = field(default_factory=list)     # {x, y, yloc, text, role}
    polylines: List[Dict[str, Any]] = field(default_factory=list)  # {points: [{index, price}], role}
    tables: int = 0


class Excluded:
    """Marker for a module SUT-R does not reproduce by design (README "Scope"). Reading any attribute raises, so a
    consumer that needs it fails loudly instead of reading an invented value."""

    def __init__(self, module: str, reason: str) -> None:
        object.__setattr__(self, "_module", module)
        object.__setattr__(self, "_reason", reason)

    def __getattr__(self, name: str) -> Any:
        raise AttributeError(f"{object.__getattribute__(self, '_module')} is excluded from SUT-R "
                             f"({object.__getattribute__(self, '_reason')}); nothing may read .{name}")

    def __repr__(self) -> str:
        return f"Excluded({object.__getattribute__(self, '_module')})"


@dataclass
class BarOutputs:
    """The per-bar outputs of every module that ran on this bar (In(t) of ARCH §3.1). None = did not run."""
    i: int
    m01: Optional[M01Out] = None
    m02: Optional[M02Out] = None
    m13: Optional[M13Out] = None
    m12: Optional[M12Out] = None
    m14: Optional[M14Out] = None
    m21r: Optional[M21ResolveOut] = None
    m06: Optional[M06Out] = None
    m03: Optional[M03Out] = None
    m07: Optional[M07Out] = None
    m04: Optional[M04Out] = None
    m05: Optional[M05Out] = None
    m08: Optional[M08Out] = None
    m09: Optional[M09Out] = None
    m10: Optional[M10Out] = None
    m11: Any = None
    m16: Optional[M16Out] = None
    m15: Any = None
    m17: Optional[M17Out] = None
    m18: Optional[M18Out] = None
    m19: Any = None
    m20: Optional[M20Out] = None
    m22: Optional[M22Out] = None
    m23: Optional[M23Out] = None
    m21i: Optional[M21IssueOut] = None
    m24: Optional[M24Out] = None
    m26: Optional[M26Out] = None


# =====================================================================================================================
# 11. Run and bar views
# =====================================================================================================================


@dataclass
class RunContext:
    """Run-level, read-only context (Pine: inputs, syminfo, timeframe, and the global series of Phase A).

    `series` holds every Phase A global as a float64 array of length n (bar i = Pine bar_index i). Each array is
    causal (value i depends on bars 0..i only) and has exactly one owner module (`seriesOwner`, ARCH principle 9).
    History reads inside the engine use `hist(name, i, k)` = series[name][i - k] (Pine `x[k]`), na before bar 0."""
    n: int
    tf: str
    tfSec: int
    tfMs: int
    sym: SymbolInfo
    inputs: Inputs
    mode: int
    H: int
    hNote: str
    hc: HorizonConst
    time: np.ndarray                 # bar open, epoch ms (int64)
    closeTime: np.ndarray            # epoch ms (int64)
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray               # NaN where missing
    confirmed: np.ndarray            # bool; False only for a partial real-time bar
    scenario: Dict[str, Any] = field(default_factory=dict)
    series: Dict[str, np.ndarray] = field(default_factory=dict)
    seriesOwner: Dict[str, str] = field(default_factory=dict)
    lower: Optional[Callable[[str], Optional[List[Dict[str, Any]]]]] = None   # lower-TF candles by TF, if shipped
    providers: Dict[str, Any] = field(default_factory=dict)

    def api(self, module: str, name: str) -> Callable[..., Any]:
        """A read API another module exposes (e.g. M21's f_shift / f_isK4 / k4_half, edge E-1; M17's p_prior).
        Resolved through the engine's provider registry, so a missing provider raises NotImplementedError."""
        return self.providers["_registry"].fn(module, name)

    def hist(self, name: str, i: int, k: int = 0) -> float:
        j = i - k
        if j < 0 or j >= self.n:
            return NaN
        return float(self.series[name][j])

    def tau(self, i: int) -> int:
        """tau = floor(time / tf_ms) (ARCH principle 6; MATH §0.1)."""
        return int(self.time[i]) // self.tfMs


@dataclass
class BarView:
    """Bar-level view (Pine built-ins of the current bar)."""
    ctx: RunContext
    i: int

    @property
    def time(self) -> int:
        return int(self.ctx.time[self.i])

    @property
    def timeClose(self) -> int:
        return int(self.ctx.closeTime[self.i])

    @property
    def open(self) -> float:
        return float(self.ctx.open[self.i])

    @property
    def high(self) -> float:
        return float(self.ctx.high[self.i])

    @property
    def low(self) -> float:
        return float(self.ctx.low[self.i])

    @property
    def close(self) -> float:
        return float(self.ctx.close[self.i])

    @property
    def volume(self) -> float:
        return float(self.ctx.volume[self.i])

    @property
    def confirmed(self) -> bool:
        """barstate.isconfirmed"""
        return bool(self.ctx.confirmed[self.i])

    @property
    def isFirst(self) -> bool:
        return self.i == 0

    @property
    def isLast(self) -> bool:
        """barstate.islast"""
        return self.i == self.ctx.n - 1

    @property
    def isLastConfirmedHistory(self) -> bool:
        """barstate.islastconfirmedhistory: the last bar before a real-time (unconfirmed) last bar."""
        n = self.ctx.n
        return n >= 2 and self.i == n - 2 and not bool(self.ctx.confirmed[n - 1])

    @property
    def tau(self) -> int:
        return self.ctx.tau(self.i)

    def s(self, name: str, k: int = 0) -> float:
        """Phase A global `name` at this bar (k = 0) or k bars back (Pine name[k])."""
        return self.ctx.hist(name, self.i, k)
