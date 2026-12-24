"""sutr_lifecycle: M06 Liquidity Lifecycle of SUT-R (ARCH §6.2; DOL §5, §6; BUILD_PLAN S8a).

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §6.2, §3.1 row 06, §3.3 edge E-5 and §4.2 step E3, and from
APEX_DOL_SPECIFICATION.md ("DOL") §3.3-§3.5, §5 and §6, never from the Pine sources (VALIDATION_PLAN §1.1). There is
no Phase 5 Python reference for S8.

Engine functions (sutr_engine.PROVIDERS["M06"])
    init_m06(ctx) -> M06StateX                      Pine `var` initialisation (lqWatch, deadKeys + debug counters)
    step_m06(ctx, es, bar, bo) -> M06OutX           engine step E3 of a confirmed engine bar
    live_m06(ctx, es, bar) -> M06LiveX              state 7a on the unconfirmed bar (provisional sweep input ON)
Read API for other modules
    push_dead(m06, key) / is_dead(m06, key)         the dead-keys ring (M04's arrival guards push to it, edge E-5)
Analysis helpers (never called by the engine)
    lifecycle_shares(events), compare_e6(shares, tf), E6_SHARES   the S8 behavioural acceptance (VP-D6)

What step_m06 does at E3 of bar t (DOL §3.5 item 1; ARCH §4.2 E3), in this order
    0. checks on the collections as they stood at the end of t-1 (invariant counters 2, 5, 6; snapshot for 4);
    1. segment break: if M01 flags a HOLE on t, every object of lqPool, imPark and lqWatch goes to 13 Invalidated
       (one event each) and lqReg is emptied; nothing else happens on this bar, so a trade-through inside a data hole
       is never recorded as a sweep (DOL §3.4 and AI-19; ARCH §4.2 E3; BUILD_PLAN S8);
    2. price events on lqPool (descending loop), then imPark (descending), as of t-1:
       Z2 maxAway (zones), then L6/L7 (points) or Z3/Z4 (zones) on a trade-through, else L4 touch / L5 un-touch;
    3. the lqWatch entries of t-1 (descending): L8 reclaim, L9 acceptance, L10 failed breakout, L11 accepted-held;
    4. the watches created in step 2 are appended (the 7b objects of this bar), then the 32-entry FIFO cap;
    5. registry raid-drop (descending): an lqReg entry traded through on t is removed (DOL §3.4, v2 step 4);
       then DOL invariant 6 (no live 4-6 candidate left traded through since the last engine bar);
    6. the per-side aggregate (one event per side per bar), the interface flags and tradedBest.
    Every price test of steps 2-5 (L4, L5, L6-L7 and pen0, the watch penetration, Z2-Z4, the raid-drop) reads
    high_t / low_t as the max high / min low over the bars since the last engine bar, this bar included, history
    reads <= 500 (ARCH §20.2 R-7, R-56); open, close, TR and the displacement candle are this bar's own.
    Candidates M04 inserts at E6 of t are not in the collections yet: they enter the lifecycle at t + 1 (edge E-5).

State numbers are ARCH's (LiqState). Transition rules (side +1 shown; side -1 mirrored with `low` and the reversed
comparisons; P = `price`, the level price or the zone's near edge; tick = syminfo.mintick; A' = ATR14 of the previous
bar = bar.s("atr14", 1), ARCH §6.2 "A = ATR14 at the previous close"; high/low = the skipped-bar window, R-56):
    touch          high >= P - tick and high <= P            (ARCH §6.2 row 4/5 -> 6; DOL §2)
    trade-through  high > P (equality is no hit)             (DOL §2; ARCH §10.1 O1)
    L4  4/5 -> 6   touch; touches += 1 if the bar is > 3 bars after lastTouch; lastTouch = t; RC_TOUCHED
    L5  6 -> 4     neither touch nor trade-through (high < P - tick); M17 re-derives 5 at E10
    L6  3/4/5/6 -> 8   trade-through and close <= P; label WP if pen0 = (high - P)/A' < 0.33 else SR; GAP if open > P
    L7  3/4/5/6 -> 7b  trade-through and close > P; Watch {ts = t, A_w = A', pen = pen0, gap = open > P}
    L8  7b -> 9    close <= P at k = 1 or 2 (N = 3 closes incl. ts); label WP/SR by pen = max(high_ts..t - P)/A_w
    L9  7b -> 10   close > P at k = 0, 1, 2 (K = 3); accBar = t (= ts + 2)
    L10 10 -> 9 FB close <= P at j = 1..11 (M = 11) after accBar
    L11 10 -> 12 AH  j = 11 without such a close
    Z2  each bar   maxAway = max(maxAway, (P - low)/A')     (zones only, before the events; R-1)
    Z3  3/4/5/6/11 -> 12  trade-through and fill >= 0.5 (CE), fill = max(fill, min(1, (high - oBot)/(oTop - oBot))),
                          fill = 1 if oTop <= oBot
    Z4  3/4/5/6/11 -> 11  trade-through and fill < 0.5: crop bottom = max(bottom, high), P = bottom; top <= bottom -> 12
    HOLE any -> 13 (segment break, step 1)

Readings of ARCH ambiguities (README "Open items" AI-L1 ... AI-L25; each is the reading most consistent with the
rest of ARCH, never a silent choice)
    AI-L1  dead-key push scope. ARCH §6.2 says the terminal states 8, 9, 12, 13, 14 push the key; DOL §3.3/§5.2 says
           first trade-throughs (7b, 8) and zone delivery (12) push. SUT-R pushes at 7b, 8 and zone 12 (Z3, and Z4
           cropped to empty). 9 and the watch's 12 (AH) carry a key already pushed at 7b. 13 by HOLE does not push:
           the level's status is unknown (DOL §3.4), and ARCH's purpose for the ring is "a raided level"; M04's 13
           (ejection) and 14 (trim) keep registry re-entry (DOL §3.4), which a push would forbid.
    AI-L2  registry raid-drop (and the HOLE clearing of lqReg) do not push to the ring (unspecified; DOL lists only
           7b/8/12). The dropped keys are reported in M06OutX.regDropped / regInvalidated.
    AI-L3  "one event per side per bar". README AI-R3 proposed "the side's best target of t-1, else a priority list";
           DOL §5.4 fixes "the object with the lowest rank at t-1 (ties: smaller key)". SUT-R follows DOL §5.4:
           candidates are the events with destination 7, 8, 9, 10, 11, 12 or 13 (the touch 6 and the revert 4 are
           per-object records only, they carry no alert or reason code); unranked objects (rank None: watches,
           state 3, out of band) sort after ranked ones; "smaller key" is the lexicographic (kind, keyTk, formT).
           evCode[sigma] = the selected event's destination; the interface flags evSweep/evReject/evReclaim/
           evAccept/evConsume/evZonePartial are those of the selected event, so each side carries one event; the
           "any object" view is M06OutX.evAny[sigma] (sorted destinations of every candidate event of that side).
           Parked zones are unranked whatever `rank` they still hold from their last E10 in lqPool (DOL §5.4).
    AI-L4  zone partial consumption. ARCH §6.2 row "zone 4/5 -> 11: touched but fill < the delivery setting" has no
           row for zone delivery; DOL Z3/Z4 (trade-through, from 3/4/5/6/11, 12 when fill >= 0.5) is used.
    AI-L5  touch on states 3 and 11 is undefined. L4 moves only 4/5 -> 6 (6 stays 6); touches/lastTouch/RC_TOUCHED
           are updated on touch bars of objects in 4/5/6 only. Parked zones take Z2-Z4 only (DOL Z6).
    AI-L6  KD_GAP is a zone for merging (sutr_types.ZONE_KINDS, DOL §3.3) but DOL §5.3 lists the opening-gap fill
           level among the point levels: the lifecycle treats KD_GAP with L4-L11. Lifecycle zones = FVG and OB kinds.
    AI-L7  ARCH §3.1 row 06 lists "M01 GAP" as an input, while the GAP flag of ARCH §6.2 / DOL §6.1 is "open beyond P"
           at ts. The event flag uses open vs P; M01's gapBar is copied to M06OutX.gapBar and never changes a
           transition.
    AI-L8  k and j. ARCH's Watch field says "k: closes since ts" and "accBar = ts + 2"; DOL writes k = t - ts and
           j = t - accBar in bar_index. They differ only after bars where the engine did not run (dataOK false); with
           bar differences a watch could jump over k = 2 and never resolve. SUT-R counts engine closes (k, j);
           accBar is stored as a bar index.
    AI-L9  maxAway uses A' (DOL Z2; ARCH §6.2 "A = ATR14 at the previous close"). Ruled by ARCH §20.2 R-1 / R-56:
           kept on lifecycle zones only (KD 2-5, FVG and OB); point levels (KD_GAP and range edges included) keep
           their initial value.
    AI-L10 ARCH §6.2 and §4.2 E3 name lqPool and lqWatch only; DOL adds imPark (price events Z2-Z4, AI-16b) and the
           registry (raid-drop; HOLE). SUT-R processes all four.
    AI-L11 a parked zone's state: ARCH §6.2 "any -> 13 ... terminal, or parked" (13 while parked) vs DOL §5.2
           (parked zones keep a pool state). Parked objects take Z2-Z4 whatever `st` M04 left; Z4 sets 11, Z3 12. A
           non-zone in imPark (Liq.isZone false) is a contract violation (DOL §3.4: HTF zones only) and raises
           ValueError; a parked KD_GAP (a zone for merging, a point for the lifecycle, AI-L6) takes L6/L7.
    AI-L12 the 32-entry Watch FIFO has no transition for an evicted entry. The oldest entries are evicted after this
           bar's resolutions and appends, without an event (counter M06StateX.watchEvicted); the episode stays
           unresolved.
    AI-L13 order inside E3 beyond "descending loops" is unspecified: pool, park, watches of t-1, append, registry.
           Events and new watches follow the descending pool index.
    AI-L14 duplicates in the dead-keys ring are unspecified: a key already in the ring is not pushed again.
    AI-L15 A' na or <= 0 (MATH §0.3): pen and pen0 are na, the WP/SR label is NONE, maxAway is not updated; the
           transitions themselves do not depend on A.
    AI-L16 event-level codes (DOL §6.2, §12.3): shock = TR >= 3·A' (ARCH §3.1 row 09 "A[1]"); displacement =
           body >= 1.2·A and body/range >= 0.6 with A unspecified -> A'; MSS (E7 S10, within 8 bars) is post hoc and
           is not computed here.
    AI-L17 the ARCH §6.2 table gives the segment break to M04 ("any -> 13", E6); ARCH §4.2 E3, RT_pine P-20 and DOL
           AI-19 move it to the start of M06's E3, which SUT-R follows. "Levels whose window it cuts" (ARCH E3) and
           "every object confirmed before the hole" (DOL §3.4) select the same set at E3: every object present.
    AI-L18 comparisons: TradingView rounds float comparison operands to 9 fractional digits, PineTS (SUT-P) does
           not. Ruled by ARCH §20.2 R-72: default "tv9" (TradingView's rule, refcommon.round9); scenario key
           "m06_compare": "raw" is the PineTS diagnostic (identical to Liq.touched / Liq.tradedThrough). Every float
           operator of M06 goes through Cmp: touch, trade-through, close inside, GAP, WP/SR, shock, displacement
           (body, range > 0, body/range), A' > 0 (AI-L15: pen, pen0, maxAway, A_w, the invariant-2 tolerance), zone
           fill and crop, invariants 2 (b) and 6, the registry raid-drop and live 7a (live_m06 falls back to the
           scenario key, default tv9, when es.m06 is not an M06StateX). Left raw: the running maxima / minima
           (_nmax, math.min/max of fill and the Z4 crop: built-ins), the skipped-bar window (nanmax/nanmin:
           ta.highest/lowest-like built-ins), the change tests of invariant 2 (b) (_moved: a stored price against
           its own earlier copy, so an assignment either changed the double or not) and invariant 4 (_same, the
           same identity test), int / bool / key comparisons, and the analysis helpers lifecycle_shares /
           compare_e6 (never called by the engine).
    AI-L19 invariant 2 ("merge at creation") is checkable at E3 only as (a) two live objects with one key and (b) a
           point candidate created on the previous engine bar within 0.10·A_conf of a live candidate (POOL_STATES)
           of its merge class. Both are counted (inv2_dupKey, inv2_mergeTol). (b) counts a pair only when neither
           price moved on the creation bar (ARCH §20.2 R-8, DEV-44: a creation-time check; an outward merge, DOL
           §3.3, that brings two candidates within tolerance later on the bar is reported, not counted; the
           AI-D10 rule of sutr_debug): the new candidate is unmoved when its price equals its insertion price
           (LiqX.insPrice; na for stand-ins = unmoved), an older one when its price equals the one M06 saw at the
           end of the previous E3 (M06StateX.prevPx).
    AI-L20 the S8 acceptance's "E6's reported ranges": E6 reports one value per TF (DOL §6.1), with GAP as its own
           row inside the denominator (the rows sum to 100). compare_e6 reports the per-TF value and the cross-TF
           min-max for each share.
    AI-L21 VALIDATION_PLAN §4 test 6 says "levels jumped over are terminal next bar"; ARCH/DOL make a gap-through 8
           (terminal) or 7b (non-terminal, watched) on the gap bar itself. SUT-R follows ARCH (plan not edited).
    AI-L22 ruled by ARCH §20.2 R-7 / R-56: a trade-through on a bar where the engine did not run (dataOK false) is
           tested on the next engine bar against the max high / min low since the last engine bar and stamped on that
           bar, with its own open and close. inv6_untradedSince (DOL inv 6) is checked at the end of E3 bar by bar;
           it can fire only when more than 500 bars were skipped.
    AI-L23 Z4 lists 11 as a source state, so a repeated partial crop is an event 11 -> 11; it takes part in the
           aggregate like any other 11.
    AI-L24 tradedBest[sigma] = the side's best target of t-1 (es.m17, compared by key) had any trade-through on t:
           L6, L7, Z3 or Z4 (ARCH §14 alert 9 "leading target traded through"; DOL §5.4).
    AI-L25 the dead-keys ring is M06's state, but M04's arrival guards (edge E-5) must push to it at E6: a
           cross-module write. push_dead() is the one write path.

Comparisons with na are False (Pine). No transition writes pPrior, rank, dAtr, dTk or any direction (invariant 4,
checked by snapshot).

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_lifecycle.py -v
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from sutr_types import (  # noqa: E402
    CAP, KD_FVG_DN, KD_FVG_UP, KD_OB_DN, KD_OB_UP, LIFE_K, LIFE_M, LIFE_N, MERGE_CLASS, MERGE_TOL_ATR, NaN,
    RC_TOUCHED, SHOCK_TR_ATR, WP_SR_ATR, BarOutputs, BarView, EngineState, Key, LifeEvent, LifeLabel, Liq, LiqState,
    M06Live, M06Out, M06State, POOL_STATES, RunContext, Watch, isna, set_bit,
)

# =====================================================================================================================
# Constants
# =====================================================================================================================

#: kinds the lifecycle treats as zones (Z1-Z6); KD_GAP is a point level here (AI-L6)
LIFE_ZONE_KINDS = frozenset({KD_FVG_UP, KD_FVG_DN, KD_OB_UP, KD_OB_DN})
#: zone delivery setting, fixed at CE (DOL §5.3, AI-16)
DELIVERY = 0.5
#: displacement reason code (DOL §6.2, v2 rule): body >= 1.2 A and body / range >= 0.6
DISP_BODY_ATR, DISP_BODY_RANGE = 1.2, 0.6
#: touch episode separation: a touch counts if bar_index - lastTouch > 3 (DOL §5.2)
TOUCH_EPISODE_BARS = 3
#: history reads of the skipped-bar window (ARCH §20.2 R-7: "history reads <= 500")
WINDOW_MAX_BACK = 500

ST3, ST4, ST5, ST6, ST7, ST8, ST9, ST10, ST11, ST12, ST13 = (int(s) for s in (
    LiqState.CONFIRMED, LiqState.ACTIVE, LiqState.APPROACHING, LiqState.TOUCHED, LiqState.SWEPT, LiqState.REJECTED,
    LiqState.RECLAIMED, LiqState.ACCEPTED, LiqState.PARTIAL, LiqState.CONSUMED, LiqState.INVALIDATED))
#: states a pool object may hold at E3 (DOL §5.2: 3-6 and 11)
LIVE_POOL = frozenset({ST3, ST4, ST5, ST6, ST11})
#: states that can take the L4 touch transition (ARCH §6.2 row 4/5 -> 6)
TOUCH_FROM = frozenset({ST4, ST5})
#: states whose touch updates the touch attributes (AI-L5)
TOUCH_ATTR = frozenset({ST4, ST5, ST6})
#: destinations that take part in the per-side aggregate (AI-L3)
AGG_STATES = frozenset({ST7, ST8, ST9, ST10, ST11, ST12, ST13})
#: invariant counter names (ARCH §6.2 invariants 1-4; DOL §5.5 adds 5-6; AI-L19, AI-L22)
INV_NAMES = ("inv1_sweepTwice", "inv2_dupKey", "inv2_mergeTol", "inv3_multiAgg", "inv4_wroteScore",
             "inv5_deadReentry", "inv6_untradedSince", "badState")
COMPARE_MODES = ("raw", "tv9")
_R9_LIMIT = 2.0 ** 53 / 1e9

# =====================================================================================================================
# Types (extensions by subclassing, README rule 2)
# =====================================================================================================================


@dataclass(eq=False)
class WatchX(Watch):
    """Watch with the counters SUT-R keeps (AI-L8): j = engine closes since accBar."""
    j: int = 0
    src: int = -1
    tfSec: int = 0
    liqId: Optional[int] = None


@dataclass
class LifeEventX(LifeEvent):
    """A LifeEvent with what the per-object record (DOL §5.4) and the shares need."""
    bar: int = -1
    obj: str = "pool"            # pool / park / watch
    kind: int = -1
    rule: str = ""               # L4 L5 L6 L7 L8 L9 L10 L11 Z3 Z4 Z4c HOLE
    price: float = NaN           # P at the event (after a Z4 crop: the new near edge)
    k: Optional[int] = None      # watch: engine closes since ts
    j: Optional[int] = None      # watch: engine closes since accBar
    pen: float = NaN             # penetration in A' (pool) or A_w (watch) [ATR]
    fill: float = NaN            # zones
    tradeThrough: bool = False   # L6, L7, Z3, Z4: the object was traded through on this bar
    shock: Optional[bool] = None    # TR >= 3 A' (DOL §6.2), None when A' or TR is na
    disp: Optional[bool] = None     # displacement (DOL §6.2), None when A' is na


@dataclass
class M06StateX(M06State):
    """M06State plus the Debug counters (ARCH §6.2 invariants; BUILD_PLAN S8) and bookkeeping for the checks."""
    inv: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in INV_NAMES})
    watchEvicted: int = 0
    lastSweepBar: Dict[int, Optional[int]] = field(default_factory=lambda: {1: None, -1: None})   # RC_PRIOR_SWEEP
    lastEngineBar: Optional[int] = None
    seenIds: Set[int] = field(default_factory=set)       # pool/park ids at the end of the previous E3
    prevPx: Dict[Key, float] = field(default_factory=dict)   # pool/park prices at the end of the previous E3 (AI-L19)
    sweptKeys: Set[Key] = field(default_factory=set)     # every key that had a first trade-through (invariant 1)
    compare: str = "tv9"                                 # R-72 default; init_m06 reads "m06_compare"
    eventLog: Optional[List[LifeEventX]] = None          # every event of the run (scenario "m06_event_log")
    holeBars: int = 0


@dataclass
class M06OutX(M06Out):
    selected: Dict[int, Optional[LifeEventX]] = field(default_factory=lambda: {1: None, -1: None})
    evAny: Dict[int, Tuple[int, ...]] = field(default_factory=lambda: {1: (), -1: ()})
    regDropped: List[Key] = field(default_factory=list)
    regInvalidated: List[Key] = field(default_factory=list)
    deadPushed: List[Key] = field(default_factory=list)
    watchEvicted: int = 0
    hole: bool = False
    gapBar: bool = False


@dataclass
class M06LiveX(M06Live):
    """7a plus the live penetration in A' (DOL §6.4 tooltip)."""
    pen: Dict[int, float] = field(default_factory=lambda: {1: NaN, -1: NaN})

# =====================================================================================================================
# Comparisons (AI-L18) and small helpers
# =====================================================================================================================


def _r9(x: float) -> float:
    """refcommon.round9 for one float: nine fractional digits, half-even, unchanged beyond 2^53/1e9."""
    if x != x or not abs(x) < _R9_LIMIT:
        return x
    return round(x * 1e9) / 1e9


class Cmp:
    """Pine float comparisons: False when either side is na; "tv9" rounds both operands to 9 digits first."""

    def __init__(self, mode: str = "raw") -> None:
        if mode not in COMPARE_MODES:
            raise ValueError(f"m06_compare must be one of {COMPARE_MODES}, got {mode!r}")
        self.mode = mode
        self._f = _r9 if mode == "tv9" else (lambda v: v)

    def gt(self, a: float, b: float) -> bool:
        return self._f(a) > self._f(b)

    def ge(self, a: float, b: float) -> bool:
        return self._f(a) >= self._f(b)

    def lt(self, a: float, b: float) -> bool:
        return self._f(a) < self._f(b)

    def le(self, a: float, b: float) -> bool:
        return self._f(a) <= self._f(b)

    # level rules, side +1 shown, side -1 mirrored (DOL §2)
    def traded(self, side: int, p: float, high: float, low: float) -> bool:
        return self.gt(high, p) if side > 0 else self.lt(low, p)

    def touched(self, side: int, p: float, high: float, low: float, tick: float) -> bool:
        if side > 0:
            return self.ge(high, p - tick) and self.le(high, p)
        return self.le(low, p + tick) and self.ge(low, p)

    def inside(self, side: int, p: float, close: float) -> bool:
        """close back on the near side: close <= P (side +1), close >= P (side -1)."""
        return self.le(close, p) if side > 0 else self.ge(close, p)

    def beyond_open(self, side: int, p: float, open_: float) -> bool:
        """GAP: open beyond P (no sweep evidence)."""
        return self.gt(open_, p) if side > 0 else self.lt(open_, p)


def _valid_a(a: float, c: Cmp) -> bool:
    """A > 0 (AI-L15; MATH §0.3): an R-72 operator, so under "tv9" an A' below 5e-10 counts as 0 (na results)."""
    return not isna(a) and c.gt(a, 0.0)


def _pen(side: int, p: float, high: float, low: float, a: float, c: Cmp) -> float:
    """Penetration beyond P in units of a: (high - P)/a (side +1), (P - low)/a (side -1); na when a is na or <= 0."""
    if not _valid_a(a, c):
        return NaN
    return (high - p) / a if side > 0 else (p - low) / a


def _away(side: int, p: float, high: float, low: float, a: float, c: Cmp) -> float:
    """Distance price moved away from P on the near side (Z2): (P - low)/a (side +1), (high - P)/a (side -1)."""
    if not _valid_a(a, c):
        return NaN
    return (p - low) / a if side > 0 else (high - p) / a


def _nmax(a: float, b: float) -> float:
    """max that ignores an na operand (the running maxima start from a value, never from na)."""
    if isna(a):
        return b
    if isna(b):
        return a
    return a if a >= b else b


def _wpsr(c: Cmp, pen: float) -> int:
    if isna(pen):
        return int(LifeLabel.NONE)
    return int(LifeLabel.WP) if c.lt(pen, WP_SR_ATR) else int(LifeLabel.SR)


def _flag(x: Any) -> bool:
    return (not isna(x)) and bool(x)


def _series(bar: BarView, name: str, k: int = 0) -> float:
    """A Phase A series value, na when the series is absent (informational inputs only: tr, gapBar)."""
    if name not in bar.ctx.series:
        return NaN
    return bar.s(name, k)


def is_lifecycle_zone(obj: Any) -> bool:
    return obj.kind in LIFE_ZONE_KINDS


def is_dead(m06: M06State, key: Key) -> bool:
    return key in m06.deadKeys


def push_dead(m06: M06State, key: Key) -> bool:
    """Push `key` into the 64-entry dead-keys ring unless it is already there (AI-L14, AI-L25). True if pushed."""
    if key in m06.deadKeys:
        return False
    m06.deadKeys.append(key)
    return True


def _state(es: EngineState) -> M06StateX:
    """es.m06 as an M06StateX (a plain M06State from another initialiser is upgraded in place of es.m06)."""
    s = es.m06
    if isinstance(s, M06StateX):
        return s
    base = s if s is not None else M06State()
    x = M06StateX(lqWatch=list(base.lqWatch), deadKeys=base.deadKeys)
    es.m06 = x
    return x


def _key_or_none(liq: Any) -> Optional[Key]:
    return None if liq is None else liq.key()

# =====================================================================================================================
# Engine functions
# =====================================================================================================================


def init_m06(ctx: RunContext) -> M06StateX:
    """Pine `var` initialisation, before bar 0. Scenario keys: "m06_compare" ("tv9" default, R-72 / "raw", AI-L18),
    "m06_event_log" (True: keep every LifeEventX of the run in eventLog)."""
    sc = ctx.scenario or {}
    st = M06StateX(compare=str(sc.get("m06_compare", "tv9")))
    Cmp(st.compare)   # validates the mode
    if sc.get("m06_event_log"):
        st.eventLog = []
    if st.deadKeys.maxlen != CAP["deadKeys"]:
        raise AssertionError("dead-keys ring must hold 64 keys (ARCH §6.4)")
    return st


def step_m06(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M06OutX:
    """Engine step E3 of a confirmed engine bar (ARCH §4.2 E3; DOL §3.5 item 1). See the module docstring."""
    st = _state(es)
    c = Cmp(st.compare)
    i = bar.i
    tick = ctx.sym.mintick
    o, h, l, cl = bar.open, bar.high, bar.low, bar.close
    # R-7 / R-56: the max high / min low over the bars since the last engine bar replace high_t / low_t in every E3
    # price test; open, close, TR and the displacement candle stay this bar's own
    hw, lw = _window_extremes(ctx, i, st.lastEngineBar)
    a1 = bar.s("atr14", 1)                       # A' = ATR14 at the previous close
    a_ok = _valid_a(a1, c)
    m04 = es.m04
    pool: List[Liq] = m04.lqPool if m04 is not None else []
    park: List[Liq] = m04.imPark if m04 is not None else []
    reg: list = m04.lqReg if m04 is not None else []
    m17 = es.m17
    best_key = {1: _key_or_none(m17.bestUp) if m17 is not None else None,
                -1: _key_or_none(m17.bestDn) if m17 is not None else None}
    out = M06OutX(gapBar=_flag(_series(bar, "gapBar")))
    hits = {k: 0 for k in INV_NAMES}
    events: List[LifeEventX] = []

    for obj in park:
        if not obj.isZone:
            raise ValueError(f"imPark holds a non-zone candidate {obj.key()} (DOL §3.4: HTF zones only; AI-L11)")

    # ---- 0. checks on the collections as of t-1 ---------------------------------------------------------------------
    _check_before(ctx, st, c, i, pool, park, hits)
    snap = [(x, x.pPrior, x.rank, x.dAtr, x.dTk) for x in list(pool) + list(park)]

    # event-level codes of this bar (DOL §6.2; AI-L16)
    tr = _series(bar, "tr")
    shock = None if (not a_ok or isna(tr)) else c.ge(tr, SHOCK_TR_ATR * a1)
    rng, body = h - l, abs(cl - o)
    disp = None if not a_ok else (c.ge(body, DISP_BODY_ATR * a1) and c.gt(rng, 0.0)
                                  and c.ge(body / rng, DISP_BODY_RANGE))

    def ev(obj: Any, where: str, from_st: int, to_st: int, rule: str, **kw: Any) -> LifeEventX:
        is_watch = where == "watch"
        # DOL §5.4 / ARCH §20.2 R-5: watches and parked zones are unranked (a parked zone may still hold the stale
        # rank of its last E10 in lqPool; M17 ranks lqPool only)
        e = LifeEventX(key=obj.key(), side=obj.side, fromSt=from_st, toSt=to_st, bar=i, obj=where, kind=obj.kind,
                       rule=rule, price=obj.price, shock=shock, disp=disp,
                       wasBest=(not is_watch) and obj.key() == best_key.get(obj.side),
                       rankPrev=None if where != "pool" else obj.rank, **kw)
        events.append(e)
        return e

    def dead(key: Key) -> None:
        if push_dead(st, key):
            out.deadPushed.append(key)

    # ---- 1. segment break (HOLE) ------------------------------------------------------------------------------------
    if _flag(bar.s("holeBar")):
        out.hole = True
        st.holeBars += 1
        for coll, where in ((pool, "pool"), (park, "park")):
            for idx in range(len(coll) - 1, -1, -1):
                obj = coll[idx]
                ev(obj, where, obj.st, ST13, "HOLE")
                obj.st, obj.stBar = ST13, i
                del coll[idx]
        for idx in range(len(st.lqWatch) - 1, -1, -1):
            w = st.lqWatch[idx]
            ev(w, "watch", w.st, ST13, "HOLE", gap=w.gap, k=w.k, j=getattr(w, "j", None), pen=w.pen)
            w.st = ST13
            del st.lqWatch[idx]
        out.regInvalidated = [e.key() for e in reversed(reg)]
        del reg[:]
    else:
        new_watches: List[WatchX] = []
        # ---- 2. price events on lqPool, then imPark, as of t-1 (descending) ----------------------------------------
        for coll, where in ((pool, "pool"), (park, "park")):
            for idx in range(len(coll) - 1, -1, -1):
                obj = coll[idx]
                if where == "pool" and obj.st not in LIVE_POOL:
                    hits["badState"] += 1
                    continue
                remove = _step_object(ctx, st, c, i, obj, where, o, hw, lw, cl, a1, tick, ev, dead, new_watches, hits)
                if remove:
                    del coll[idx]
        # ---- 3. the watches of t-1 (descending) ---------------------------------------------------------------------
        for idx in range(len(st.lqWatch) - 1, -1, -1):
            w = st.lqWatch[idx]
            if _step_watch(c, i, w, hw, lw, cl, ev, hits):
                del st.lqWatch[idx]
        # ---- 4. append this bar's 7b watches, then the FIFO cap ----------------------------------------------------
        st.lqWatch.extend(new_watches)
        while len(st.lqWatch) > CAP["lqWatch"]:
            st.lqWatch.pop(0)
            out.watchEvicted += 1
        st.watchEvicted += out.watchEvicted
        # ---- 5. registry raid-drop (descending) ---------------------------------------------------------------------
        for idx in range(len(reg) - 1, -1, -1):
            e = reg[idx]
            if c.traded(e.side, e.price, hw, lw):
                out.regDropped.append(e.key())
                del reg[idx]
        # DOL invariant 6 (AI-L22, R-7): no live candidate in 4-6 is left traded through on any bar since the last
        # engine bar (after the window above this can only fire beyond the 500-bar history cap)
        _check_untraded(ctx, st, c, i, pool, park, hits)

    # ---- 6. aggregate, flags, tradedBest -------------------------------------------------------------------------
    out.events = list(events)
    _aggregate(out, events, hits)
    for e in events:
        if e.tradeThrough and best_key.get(e.side) is not None and e.key == best_key[e.side]:
            out.tradedBest[e.side] = True

    # invariant 4: no transition writes a score, rank, direction or probability
    for x, pp, rk, da, dt in snap:
        if not (_same(x.pPrior, pp) and x.rank == rk and _same(x.dAtr, da) and x.dTk == dt):
            hits["inv4_wroteScore"] += 1

    for k, v in hits.items():
        st.inv[k] = st.inv.get(k, 0) + v
    out.invariantHits = hits
    st.lastEngineBar = i
    st.seenIds = {x.id for x in pool} | {x.id for x in park}
    st.prevPx = {x.key(): x.price for x in list(pool) + list(park)}
    if st.eventLog is not None:
        st.eventLog.extend(events)
    return out


def live_m06(ctx: RunContext, es: EngineState, bar: BarView) -> M06LiveX:
    """State 7a (ARCH §6.2; DOL §6.4): on the unconfirmed bar, `high > P` against the displayed targets of the last
    confirmed bar (es.m17.bestUp / bestDn, on the shown side es.m17.hold.target; committed on an earlier bar). Opt-in input; never writes state."""
    out = M06LiveX()
    if not ctx.inputs.provSweep or es.m17 is None:
        return out
    c = Cmp(es.m06.compare if isinstance(es.m06, M06StateX) else str((ctx.scenario or {}).get("m06_compare", "tv9")))
    a1 = bar.s("atr14", 1) if "atr14" in ctx.series else NaN
    shown = {1: es.m17.bestUp, -1: es.m17.bestDn}
    hold = getattr(es.m17, "hold", None)
    if hold is not None and hold.target is not None:     # ARCH §20.2 R-142: dolLv may not be T of its side
        shown[int(hold.side)] = hold.target
    for side, liq in shown.items():
        if liq is None or liq.st not in LIVE_POOL:
            continue
        hit = c.traded(liq.side, liq.price, bar.high, bar.low)
        out.provSweepLive[side] = hit
        if hit:
            out.pen[side] = _pen(liq.side, liq.price, bar.high, bar.low, a1, c)
    return out

# =====================================================================================================================
# Per-object steps
# =====================================================================================================================


def _step_object(ctx: RunContext, st: M06StateX, c: Cmp, i: int, obj: Liq, where: str, o: float, h: float, l: float,
                 cl: float, a1: float, tick: float, ev: Any, dead: Any, new_watches: List[WatchX],
                 hits: Dict[str, int]) -> bool:
    """One pool or park object at E3 (one transition at most). Returns True when the object leaves its collection."""
    side, p, from_st = obj.side, obj.price, obj.st
    zone = is_lifecycle_zone(obj)
    # Z2 before the events; maxAway is kept on lifecycle zones only (ARCH §20.2 R-1, R-56; AI-L9)
    if zone:
        away = _away(side, p, h, l, a1, c)
        if not isna(away):
            obj.maxAway = _nmax(obj.maxAway, away)
    traded = c.traded(side, p, h, l)

    if traded and zone:
        return _zone_trade(c, i, obj, where, h, l, ev, dead)
    if traded:
        # L6 / L7: first trade-through of a point level (ts = t)
        key = obj.key()
        if key in st.sweptKeys or key in st.deadKeys:
            hits["inv1_sweepTwice"] += 1
        st.sweptKeys.add(key)
        st.lastSweepBar[side] = i
        pen0 = _pen(side, p, h, l, a1, c)
        gap = c.beyond_open(side, p, o)
        if c.inside(side, p, cl):
            ev(obj, where, from_st, ST8, "L6", label=_wpsr(c, pen0), gap=gap, pen=pen0, tradeThrough=True, k=0)
            obj.st, obj.stBar = ST8, i
        else:
            ev(obj, where, from_st, ST7, "L7", gap=gap, pen=pen0, tradeThrough=True, k=0)
            obj.st, obj.stBar = ST7, i
            new_watches.append(WatchX(kind=obj.kind, keyTk=obj.keyTk, formT=obj.formT, side=side, price=p, ts=i,
                                      Aw=a1 if _valid_a(a1, c) else NaN, pen=pen0, k=0, st=ST7, accBar=None, gap=gap,
                                      src=obj.src, tfSec=obj.tfSec, liqId=obj.id))
        dead(key)
        return True
    if where == "park":
        return False                       # parked zones take Z2-Z4 only (DOL Z6; AI-L5)
    if c.touched(side, p, h, l, tick):
        if from_st in TOUCH_FROM:
            ev(obj, where, from_st, ST6, "L4")
            obj.st, obj.stBar = ST6, i
        if from_st in TOUCH_ATTR:
            if obj.lastTouch is None or i - obj.lastTouch > TOUCH_EPISODE_BARS:
                obj.touches += 1
            obj.lastTouch = i
            obj.rc = set_bit(obj.rc, RC_TOUCHED)
        return False
    if from_st == ST6:
        ev(obj, where, ST6, ST4, "L5")
        obj.st, obj.stBar = ST4, i
    return False


def _zone_trade(c: Cmp, i: int, obj: Liq, where: str, h: float, l: float, ev: Any, dead: Any) -> bool:
    """Z3 / Z4 on a zone traded through on this bar. True when the zone is delivered (12)."""
    side, from_st = obj.side, obj.st
    o_top, o_bot = obj.oTop, obj.oBot
    if isna(o_top) or isna(o_bot) or c.le(o_top, o_bot):
        f = 1.0                                          # degenerate original range (DOL Z3: fill = 1)
    else:
        f = ((h - o_bot) if side > 0 else (o_top - l)) / (o_top - o_bot)
        f = min(1.0, f)
    obj.fill = _nmax(obj.fill, f)
    if c.ge(obj.fill, DELIVERY):
        ev(obj, where, from_st, ST12, "Z3", fill=obj.fill, tradeThrough=True)
        obj.st, obj.stBar = ST12, i
        dead(obj.key())
        return True
    # Z4: crop to the new near edge; the key is unchanged
    if side > 0:
        obj.bottom = max(obj.bottom, h)
        obj.price = obj.bottom
    else:
        obj.top = min(obj.top, l)
        obj.price = obj.top
    if c.le(obj.top, obj.bottom):
        ev(obj, where, from_st, ST12, "Z4c", fill=obj.fill, tradeThrough=True)
        obj.st, obj.stBar = ST12, i
        dead(obj.key())
        return True
    ev(obj, where, from_st, ST11, "Z4", fill=obj.fill, tradeThrough=True)
    if from_st != ST11:
        obj.st, obj.stBar = ST11, i
    return False


def _step_watch(c: Cmp, i: int, w: Watch, h: float, l: float, cl: float, ev: Any, hits: Dict[str, int]) -> bool:
    """One Watch of t-1 (L8-L11). Returns True when it resolves (terminal)."""
    side, p = w.side, w.price
    pw = _pen(side, p, h, l, w.Aw, c)
    if not isna(pw):
        w.pen = _nmax(w.pen, pw)
    inside = c.inside(side, p, cl)
    j_now = getattr(w, "j", None)
    if w.st == ST7:
        w.k += 1
        if inside and w.k <= LIFE_N - 1:
            ev(w, "watch", ST7, ST9, "L8", label=_wpsr(c, w.pen), gap=w.gap, k=w.k, pen=w.pen)
            w.st = ST9
            return True
        if w.k >= LIFE_K - 1:
            ev(w, "watch", ST7, ST10, "L9", gap=w.gap, k=w.k, pen=w.pen)
            w.st, w.accBar = ST10, i
            if isinstance(w, WatchX):
                w.j = 0
        return False
    if w.st == ST10:
        j = (j_now or 0) + 1
        if isinstance(w, WatchX):
            w.j = j
        if inside:
            ev(w, "watch", ST10, ST9, "L10", label=int(LifeLabel.FB), gap=w.gap, k=w.k, j=j, pen=w.pen)
            w.st = ST9
            return True
        if j >= LIFE_M:
            ev(w, "watch", ST10, ST12, "L11", label=int(LifeLabel.AH), gap=w.gap, k=w.k, j=j, pen=w.pen)
            w.st = ST12
            return True
        return False
    hits["badState"] += 1
    return False

# =====================================================================================================================
# Aggregate (AI-L3) and checks
# =====================================================================================================================


def _agg_key(e: LifeEvent) -> Tuple[int, int, Key]:
    return (1, 0, e.key) if e.rankPrev is None else (0, int(e.rankPrev), e.key)


def select_event(events: Sequence[LifeEvent], side: int) -> Optional[LifeEvent]:
    """DOL §5.4: of the side's aggregate events (destinations 7-13), the one with the lowest rank at t-1, ties and
    unranked objects by the smaller key (AI-L3). None when the side has no such event."""
    cands = [e for e in events if e.side == side and e.toSt in AGG_STATES]
    return min(cands, key=_agg_key) if cands else None


def _aggregate(out: M06OutX, events: List[LifeEventX], hits: Dict[str, int]) -> None:
    for side in (1, -1):
        out.evAny[side] = tuple(sorted({e.toSt for e in events if e.side == side and e.toSt in AGG_STATES}))
        sel = select_event(events, side)
        out.selected[side] = sel
        if sel is None:
            continue
        t = sel.toSt
        out.evCode[side] = t
        out.evSweep[side] = t in (ST7, ST8)
        out.evReject[side] = t == ST8
        out.evReclaim[side] = t == ST9
        out.evAccept[side] = t == ST10
        out.evConsume[side] = t == ST12
        out.evZonePartial[side] = t == ST11
    # invariant 3 (structural): one aggregate per side, and its flags agree with evCode
    for side in (1, -1):
        n_flags = sum(bool(d[side]) for d in (out.evReject, out.evReclaim, out.evAccept, out.evConsume,
                                              out.evZonePartial))
        n_flags += int(out.evSweep[side] and not out.evReject[side])
        if n_flags > 1 or (out.evCode[side] == 0 and n_flags) or (out.evCode[side] not in (0, ST13) and not n_flags):
            hits["inv3_multiAgg"] += 1


def _same(a: Any, b: Any) -> bool:
    if isna(a) and isna(b):
        return True
    return a == b


def _check_before(ctx: RunContext, st: M06StateX, c: Cmp, i: int, pool: List[Liq], park: List[Liq],
                  hits: Dict[str, int]) -> None:
    """Invariant counters on the collections as they stood at the end of t-1 (DOL §5.5 2 and 5; 6 is
    _check_untraded, after the price events)."""
    live = list(pool) + list(park)
    keys = [x.key() for x in live] + [w.key() for w in st.lqWatch]
    hits["inv2_dupKey"] += len(keys) - len(set(keys))
    dead = set(st.deadKeys)
    hits["inv5_deadReentry"] += sum(1 for x in live if x.key() in dead)
    last = st.lastEngineBar
    if last is None:
        return
    # (b) of AI-L19: a point candidate created on the previous engine bar within 0.10 A_conf of its merge class
    a_conf = ctx.hist("atr14", last)
    if _valid_a(a_conf, c):
        tol = MERGE_TOL_ATR * a_conf
        for x in pool:
            if x.id in st.seenIds or x.kind not in MERGE_CLASS or _moved(st, x):
                continue
            cls = MERGE_CLASS[x.kind]
            for y in pool:
                if y is x or y.kind not in MERGE_CLASS or MERGE_CLASS[y.kind] != cls:
                    continue
                if y.st not in POOL_STATES or _moved(st, y):
                    continue
                if c.le(abs(x.price - y.price), tol):
                    hits["inv2_mergeTol"] += 1
                    break


def _moved(st: M06StateX, x: Liq) -> bool:
    """AI-L19 (b): True when x's price changed on the previous engine bar (an outward merge, DOL §3.3). A candidate
    inserted on that bar is compared with its insertion price (LiqX.insPrice, na = unknown = unmoved), an older one
    with the price M06 saw at the end of the E3 before (prevPx)."""
    if x.id not in st.seenIds:
        ip = getattr(x, "insPrice", NaN)
        return ip is not None and not isna(ip) and x.price != ip
    p = st.prevPx.get(x.key())
    return p is not None and x.price != p


def _window_extremes(ctx: RunContext, i: int, last: Optional[int]) -> Tuple[float, float]:
    """(max high, min low) over the bars since the last engine bar, this bar included (ARCH §20.2 R-7, R-56; DOL §5.3
    "Counting and bookkeeping"); history reads <= 500 bars. On the first engine bar, or with no skipped bar, the
    bar's own high and low. na highs/lows of skipped bars are ignored (this bar's are valid: dataOK)."""
    if last is None or i - last <= 1:
        return float(ctx.high[i]), float(ctx.low[i])
    lo = max(last + 1, i - WINDOW_MAX_BACK)
    hs, ls = ctx.high[lo:i + 1], ctx.low[lo:i + 1]
    hw, lw = float(np.nanmax(hs)), float(np.nanmin(ls))
    return hw, lw


def _check_untraded(ctx: RunContext, st: M06StateX, c: Cmp, i: int, pool: List[Liq], park: List[Liq],
                    hits: Dict[str, int]) -> None:
    """DOL §5.5 invariant 6 at the end of E3: no live candidate in states 4-6 was traded through on a bar since the
    last engine bar (this bar included), bar by bar and without the 500-bar cap of _window_extremes."""
    last = st.lastEngineBar
    lo = i if last is None else last + 1
    for x in list(pool) + list(park):
        if x.st not in (ST4, ST5, ST6):
            continue
        for u in range(lo, i + 1):
            if c.traded(x.side, x.price, float(ctx.high[u]), float(ctx.low[u])):
                hits["inv6_untradedSince"] += 1
                break

# =====================================================================================================================
# S8 behavioural acceptance helpers (VP-D6). Never called by the engine; preparation runs them on fixtures only.
# =====================================================================================================================

#: E6 shares of all first trade-throughs of point pools, percent, per TF (DOL §6.1; E6 Part D.2). GAP is its own row;
#: rejected + reclaimed k1 + k2 + accepted + GAP = 100 (15m: 100.1, one-decimal rounding); failed breakout +
#: accepted-held = accepted.
E6_SHARES: Dict[str, Dict[str, float]] = {
    "1h": {"gap": 1.2, "rejected": 50.9, "reclaimedK1": 13.9, "reclaimedK2": 5.7, "accepted": 28.3,
           "failedBreakout": 12.9, "acceptedHeld": 15.4},
    "15m": {"gap": 1.3, "rejected": 48.9, "reclaimedK1": 14.6, "reclaimedK2": 5.9, "accepted": 29.4,
            "failedBreakout": 14.8, "acceptedHeld": 14.6},
    "5m": {"gap": 1.1, "rejected": 48.5, "reclaimedK1": 14.7, "reclaimedK2": 6.3, "accepted": 29.4,
           "failedBreakout": 15.1, "acceptedHeld": 14.3},
}
for _v in E6_SHARES.values():
    _v["reclaimedAll"] = round(_v["reclaimedK1"] + _v["reclaimedK2"] + _v["failedBreakout"], 1)   # state 9 total
    _v["consumed"] = _v["acceptedHeld"]                                                           # state 12 (AH)
_TF_LABEL = {"60": "1h", "1h": "1h", "15": "15m", "15m": "15m", "5": "5m", "5m": "5m"}
SHARE_KEYS = ("gap", "rejected", "reclaimedK1", "reclaimedK2", "accepted", "failedBreakout", "acceptedHeld",
              "reclaimedAll", "consumed")


def lifecycle_shares(events: Iterable[LifeEvent], point_only: bool = True) -> Dict[str, Any]:
    """Shares of the first trade-through episodes of point pools (DOL §6.1 rows), from LifeEventX records in time
    order (M06StateX.eventLog, or the concatenated M06OutX.events).

    An episode starts at an L6/L7 event and is followed by key through L8-L11 (and HOLE). Categories: gap (GAP-
    flagged first trade-through: no sweep evidence, its own row), rejected (L6), reclaimedK1/K2 (L8 at k = 1/2),
    accepted (L9; any outcome), failedBreakout (L10), acceptedHeld (L11), and the unresolved ones: pending7b,
    pending10, invalidated (HOLE while watched); an episode whose watch was evicted (AI-L12) stays pending.
    Returns counts, `pct` over all episodes (E6's denominator, AI-L20) and `pctResolved` over the resolved ones
    (gap included), plus reclaimedAll = K1 + K2 + FB and consumed = AH."""
    eps: Dict[Key, Dict[str, Any]] = {}
    order: List[Dict[str, Any]] = []
    dup = 0
    for e in events:
        rule = getattr(e, "rule", "")
        if point_only and getattr(e, "obj", "pool") != "watch" and getattr(e, "kind", -1) in LIFE_ZONE_KINDS:
            continue
        if rule in ("L6", "L7"):
            if e.key in eps:
                dup += 1
            ep = {"gap": bool(e.gap), "state": "rejected" if rule == "L6" else "pending7b", "accepted": False}
            eps[e.key] = ep
            order.append(ep)
            continue
        ep = eps.get(e.key)
        if ep is None:
            continue
        if rule == "L8":
            ep["state"] = "reclaimedK1" if e.k == 1 else "reclaimedK2"
        elif rule == "L9":
            ep["state"], ep["accepted"] = "pending10", True
        elif rule == "L10":
            ep["state"] = "failedBreakout"
        elif rule == "L11":
            ep["state"] = "acceptedHeld"
        elif rule == "HOLE" and ep["state"] in ("pending7b", "pending10"):
            ep["state"] = "invalidated"
    cnt = {k: 0 for k in ("gap", "rejected", "reclaimedK1", "reclaimedK2", "accepted", "failedBreakout",
                          "acceptedHeld", "pending7b", "pending10", "invalidated")}
    for ep in order:
        if ep["gap"]:
            cnt["gap"] += 1
            continue
        cnt[ep["state"]] += 1
        if ep["accepted"]:
            cnt["accepted"] += 1
    cnt["reclaimedAll"] = cnt["reclaimedK1"] + cnt["reclaimedK2"] + cnt["failedBreakout"]
    cnt["consumed"] = cnt["acceptedHeld"]
    n = len(order)
    unresolved = cnt["pending7b"] + cnt["pending10"] + cnt["invalidated"]
    n_res = n - unresolved
    pct = {k: (100.0 * cnt[k] / n if n else NaN) for k in SHARE_KEYS}
    # resolved denominator: every non-gap resolved episode; "accepted" counts only resolved acceptances there
    res = dict(cnt)
    res["accepted"] = cnt["failedBreakout"] + cnt["acceptedHeld"]
    pct_res = {k: (100.0 * res[k] / n_res if n_res else NaN) for k in SHARE_KEYS}
    return {"n": n, "nResolved": n_res, "unresolved": unresolved, "dupSweep": dup, "counts": cnt, "pct": pct,
            "pctResolved": pct_res}


def compare_e6(shares: Mapping[str, Any], tf: str, which: str = "pct") -> Dict[str, Dict[str, Any]]:
    """Each share of `lifecycle_shares(...)[which]` against E6 at chart TF `tf` ("60"/"1h", "15"/"15m", "5"/"5m"):
    the E6 value, the cross-TF min-max of E6 (AI-L20), whether the SUT-R value lies inside it, and the difference in
    percentage points. The S8 report explains differences by the candidate set (BUILD_PLAN S8)."""
    lab = _TF_LABEL.get(str(tf))
    if lab is None:
        raise KeyError(f"E6 reports 1h, 15m and 5m only; got tf {tf!r}")
    vals = shares[which]
    out: Dict[str, Dict[str, Any]] = {}
    for k in SHARE_KEYS:
        col = [E6_SHARES[t][k] for t in E6_SHARES]
        lo, hi = min(col), max(col)
        x = vals[k]
        out[k] = {"sutr": x, "e6": E6_SHARES[lab][k], "e6Min": lo, "e6Max": hi,
                  "insideCrossTf": (not isna(x)) and lo <= x <= hi,
                  "diffPP": NaN if isna(x) else x - E6_SHARES[lab][k]}
    return out


__all__ = ["init_m06", "step_m06", "live_m06", "push_dead", "is_dead", "select_event", "lifecycle_shares",
           "compare_e6", "E6_SHARES", "SHARE_KEYS", "LIFE_ZONE_KINDS", "DELIVERY", "AGG_STATES", "INV_NAMES", "Cmp",
           "WatchX", "LifeEventX", "M06StateX", "M06OutX", "M06LiveX"]
