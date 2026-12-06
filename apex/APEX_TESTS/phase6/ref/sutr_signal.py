"""sutr_signal: M23 Signal Engine (step E14) and M24 Alert Engine (step E16) of SUT-R.

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §12.1-§12.8, §9.5, §6.3 (signal machine), §11.3, §13.6 plots 1, 2,
11, 12, 17, §14, §15 rules 10, 14-16 and APEX_MATHEMATICS.md F-27, F-60-F-66; research E16 A.4/A.6 and E17 T6 for the
fill conventions ARCH adopts. Never from apex/APEX_ULTIMATE.pine, its snapshots or indicators/dol_engine.pine
(VALIDATION_PLAN §1.1). The Phase 5 O7 reference (phase5/ref/ref_s15_o7.py, written from the same sources) was read
for its fill-rule choices D1-D3; its arithmetic is re-implemented here bar by bar, not imported.

What this file provides (README "Function signatures")
    M23  init_m23(ctx) -> M23StateX; step_m23(ctx, es, bar, bo) -> M23OutX
    M24  init_m24(ctx) -> M24State; step_m24(ctx, es, bar, bo) -> M24Out; live_m24(ctx, es, bar, live) -> [AlertEvent]
The logic itself lives in m23_core(st, SigIn, SigCfg) and m24_core(st, AlertIn): pure functions of plain per-bar
records, so they are testable without the other modules. gather_m23 / gather_m24 build those records from
BarOutputs; every field they read from another module is a plain field of SigIn / AlertIn, so the integrator can
see (and rewire) exactly what M23/M24 consume.

Order inside step E14 (ARCH §4.2 E14; README):
    1. the open O7 ledger records (marker, mirror, placebo) take every bar since their last update;
    2. the live scenario (ARCH §9.5): INVALIDATED / TARGET / EXPIRED;
    3. the BALANCED pending of the previous bar: E16 A.6 confirmation at t + 1 -> emission (EMIT) or failure (N18);
    4. the checks N0-N14 for the leading side, then persistence (N15, N16, N19) and the mode checks (N17, N18);
    5. FAST: emission at t; BALANCED: PENDING armed at t (frozen T, I, C_t, plan snapshot);
    6. the reason code (first failing check for the leading side, ARCH §12.3);
    7. the placebo slot (tau mod H == 0); plots 1, 2, 11, 12, 17.
An emission (step 3 or 5) replaces an opposite live scenario (REPLACED), opens the marker and mirror records,
creates the Scen, joins the marked set (200, FIFO) and stamps the per-side cooldown clock.

Readings where ARCH is silent or self-contradictory (README "Open items" AI-S1 ... AI-S24; each also in archIssues)
    AI-S1  Transition rule. §6.3 draws "Q_s,t and not Q_s,t-1"; §12.1 stage 4, §12.2 and F-61 say "the first confirmed
           bar at which (s, key(T_s)) satisfies Q and every persistence rule". SUT-R: QP(s, key) = Q_s,t and N15/N16/
           N19 pass (and, in BALANCED, N17 passes). FAST emits on every bar where QP holds; the marked set makes that
           the first such bar of the key. BALANCED arms PENDING only when QP(s, key) holds now and did not hold for the
           same (s, key) at the previous engine bar; after a failed confirmation the same (s, key) re-arms only once QP
           has dropped and returned (E16 A.6: "unconfirmed events are not traded").
    AI-S2  BALANCED confirmation at t + 1 (§12.4, F-62): s (C_t+1 - C_t) > 0; neither level touched (BUY: high < T and
           low > I; SELL: low > T and high < I, ARCH's wording, not the O7 one-tick rule); "the Q and V checks" read as
           Q-Data (N0-N3) and V (N5-N7), not the full qualified state (C-Horizon, D and C-Cost are not re-checked);
           "the tier-A test for the entry bar t + 2" = M14Out.tierEntry1 at t + 1 (§11.3: the entry bar's interval
           starts at the preceding bar's time_close), not tierEntry2 of t; tier B at t + 2 is not tested (A.6 names
           tier A only); A_c != -1 at t + 1. The confirming bar must be bar_index t + 1 and an engine bar; if the
           engine skipped it (dataOK false) the pending fails. T, I, C_t, S and the whole plan snapshot stay frozen.
    AI-S3  A_c. M18Out.Ac is read as the raw consensus sum(q s)/sum(q) (+1 = every row up); MATH F-27's side-relative
           value is s * Ac; na (sum q = 0) never abstains. In BALANCED, A_c = -1 is checked at the qualifying bar (N17
           comes before N18 in §12.3, so it blocks arming) and again at t + 1 (F-62).
    AI-S4  Cooldown clock. "At least 6 confirmed bars since the last marker on that side" is evaluated where the
           persistence rules are evaluated (the qualifying bar t) as bar_index t - (last emission bar) >= 6. BALANCED
           markers on one side are therefore >= 7 bars apart, FAST >= 6 (ARCH calls the modes "identical").
    AI-S5  Check readings. N0 = not M01Out.warm or Hys-B WARMUP (§12.2 lists WARMUP under V, but N0's text names the
           slot counter and comes first). N1 reads M01Out.stdChart, which ARCH §3.1 row 01 lists but sutr_types.M01Out
           lacks (interface gap): getattr, else scenario["chart_is_standard"], else True (harness candles are
           standard OHLC). N2 = the cost model of either side INCOMPLETE. N4 = M14Out.tierDecision or tierEntry1 in
           {A, A-FOMC}, read as the POOR window of §11.3 item 2 ([e - pre, e + 15 min]); M14Out's comment says
           [e - pre, e + post] (the integrator must align M14 with §11.3; the remainder is tierARemainder -> N14).
           N5 = M09Out.vState EXPANDED (M16Out.expanded is the same label). N6 = shockAge < ceil(H/4) (shockAge None =
           no shock on record passes). N8: CMR_H na fails (Pine comparison with na is false). N9 for the leading side
           s: T_s None, T_s.st not in LIVE_TARGET_STATES (outside the origin lockout; M17 decides eligibility inside
           that set, README R-L22), dAtr na or outside [0.25, 6]. No leading side: N9 when neither side has a best
           target, else N10. N12: stop na or b outside [0.5, 8]. N13 = tradeState POOR, N14 = MARGINAL; INCOMPLETE
           left after N2 and N12 passed maps to N12. Emission bars carry reason na (README AI-R4).
    AI-S6  "Range needed for markers": Provisional allowed = cone status NORMAL or PROVISIONAL; Full = NORMAL only.
           U0 (pooled, not regime-adjusted) fails N7 in both settings: ARCH names only NORMAL and PROVISIONAL.
    AI-S7  O7 conventions (§12.8 "E17 T6's exactly"; MATH F-63; ref_s15_o7 D1-D3): an entry open AT or beyond I or T
           is an invalid fill (E17 code; ARCH/E17 text say "already beyond"); gap exits are tested only on bars after
           the entry bar; the target gap is an open at or beyond T (E17 code; ARCH: "a one-tick trade-through ... or
           at the open on a gap"); time exit at the close of emission bar + H. Records take every bar from their arrays
           (history reads), so a record whose bars include non-engine bars resolves at the next engine bar with the
           same result. Invalid fills are counted (invalidFills) and not put in the closed rings (§12.8 "skipped and
           counted"). Trade.bars = exitBar - emitBar. "Open <= 64" names no overflow rule: no record is ever dropped;
           an open beyond 64 is counted in capHits.
    AI-S8  Scenario display (§9.5) is resolved separately from the ledger: stop touch (BUY low <= I; a gap counts),
           one-tick target trade-through, stop first when both, EXPIRED at emission bar + H; an invalid ledger fill
           does not end the scenario. REPLACED when the opposite side emits while the scenario is LIVE.
    AI-S9  Placebo (§12.8, F-65): slots exist on warm bars with tau mod H == 0 (ARCH §4.2 E0: warm gates the placebo);
           Q-Data = warm, standard chart, no GAP/HOLE in the horizon, cost model known, Hys-B not WARMUP; the permissions
           are V, C-Horizon, no tier-A/B window on the decision or entry bar, no tier-A remainder, no event in the
           horizon, and CRR' (CRR'_fix under fixed contracts) < 0.05 for the placebo's own side and stop S = b A.
           ARCH declares no API for that CRR'; SUT-R declares the M22 read API
           f_crrP(ctx, es, bar, bo, side, S) -> float (sutr_engine.PROVIDERS), which raises NotImplementedError until
           sutr_risk.py provides it. Levels are not tick-rounded; c = the slot bar's plan cost of that side;
           geometry = the medians (mean of the two middle values) of the last 30 markers' a/A and b/A at their
           decision bars, else 2.0 / 1.9 with defaultGeom = True.
    AI-S10 Mirror (F-64): side -s, target = I, stop = T, same c and C; its R unit is abs(C - T); Trade.key = the
           marker's level key.
    AI-S11 Plots 11-12 (README AI-R1): while a scenario is LIVE, its frozen I and the decision-bar CRR'; else the
           leading side's current plan stop and CRR'; else na.
    AI-S12 The marker message (§14) and Scen describe the decision bar t: C, T, I, a, b, CRR', R:R, break-even, range,
           events and mode are the frozen snapshot of t (T, I and S are frozen by §12.4; the rest is taken with them so
           that "+1.8 ATR" and "(-2.1 ATR)" stay relative to the printed price C_t); "Here" is the ledger at emission.
    AI-S13 Message formatting: prices via a format.mintick emulation (nearest tick multiple, ties up, the tick's
           decimals, trailing zeros, NO thousands separators: the §14 mock-ups print "21,402.25"); minus sign U+2212;
           ATR distances 1 decimal, R, CRR', R:R and break-even 2 decimals, rounded half away from zero; clock times
           HH:MM in America/New_York of the bar's open time ("BUY state from 14:35"); "Here: record: collecting
           (n = k)." below 20 closed markers (§12.7, F-66; the §14 mock-up's "6/14" shows a record below the minimum);
           Events: "unknown (no list)" / "unknown (stale list)" / "none in horizon"; cost word "(est.)" / "(manual)";
           the static E2 sentence carries no "provisional" flag (§14 template) although §12.7 asks for one; only the
           qualified-state message carries "(not an edge)" (§14 templates) although §12.5 says those words lead every
           alert; no evidence tags in alert text (§14 templates) although VALIDATION_PLAN VP-H5 asks for them; a DQ
           suffix " · DQ: <subsystem> <STATE>, ..." (non-OK subsystems) is appended once to the bundled message.
    AI-S14 ARCH gives message templates for classes 1-4 only (1/2 as one) and none for alertcondition() titles and
           messages; SUT-R's own texts are in MSG_* below and ALERTCOND (titles = the §14 table's class names).
    AI-S15 Dedupe (§14): one var key per class; when one class fires on both sides in one bar (8-12) the events are
           taken in side order +1, -1, each compared with and then stored as the class's last key. Keys: (1|2, s,
           level key), (3|4|6|7, s, emitT), (5, old side, old emitT), (8|9|10|11|12, side, level key), and for 13-15
           (class, 0, bar time) because M14Out/M07Out carry no event identity. VALIDATION_PLAN X-ALERT's "10-bar
           scope" for classes 8-12 is a test criterion, not ARCH's mechanism; it is not applied here.
    AI-S16 Class triggers: 7 = a scenario end by TARGET / INVALIDATED / EXPIRED (not REPLACED; "3, 4 and 6 cover it"),
           also when a new marker emits on the same bar; 8 = M17Out.newLead[side] with a new best target (no event
           when the side loses its target); 9 = M06Out.tradedBest[side], keyed by that side's M06 event with wasBest;
           10 / 11 / 12 = M06 events with destination 8 / 9 / 10 (10 needs rankPrev not None: "on a ranked
           candidate"), one per side, lowest rankPrev first, unranked last, ties by key. Classes 9-12 name the level
           from its key (KIND_NAMES, keyTk * mintick): a terminal object has left every collection by E16.
    AI-S17 The toggles (Inputs.alerts) gate only the bundled alert(); the 15 alertconditions fire on the same deduped
           flags whatever the toggles (they are configured in the platform UI); classMask (probe) = every deduped
           class event of the bar; levelKey = the level key of the first such class in ALERT_PRIORITY_SUTR order
           among 1, 2, 8-12. The bundled message joins the events with "\n".
    AI-S18 The provisional sweep alert needs both the "Provisional sweep tag and alert" input and toggle 16; one
           alert() call (freq once_per_bar) carries both sides; it reads M17's displayed targets of the last confirmed
           bar (es.m17) and writes no state.
    AI-S19 Under fixed-contract sizing the qualified-state message prints CRR'_fix (the value §11.3 tests) under the
           label "CRR′".
    AI-S20 M24 is placed in this file (task instruction); ARCH §3.1 and the scaffold had it in the integrator's
           sutr_alerts.py. sutr_engine.PROVIDERS["M24"] now points here.
    AI-S21 Out of scope here (BUILD_PLAN S15b / M25): the three-way verdict (F-67), the "Here" Wilson interval and CS,
           the tooltip (§12.7), outcome tags and labels. The rings and counters they read are kept.
    AI-S22 M23State.sm: PENDING when a pending exists, else LIVE when a scenario is live, else NEUTRAL (one value;
           both can hold at once when the pending side is opposite to the live scenario).
    AI-S23 checkBits for the leading side: "Q" (N0-N3), "V" (N5-N7), "C" (N4, N8, N13, N14; False without a leading
           side), "D" (N9-N12), "P" (N15, N16, N19), "M" (N17, N18), evaluated completely (not only to the first
           failure) as §12.3 asks for the Detailed chip and the Debug dashboard.
    AI-S24 A same-side scenario cannot be live at an emission (N19). A pending confirmation and a new arming can happen
           on one bar (the pending side emits at t + 1, the other side arms if it now leads).

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_signal.py -v
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

import sutr_types as T
from sutr_types import (NaN, AlertClass, AlertEvent, ConeStatus, CostState, EventListState, EventTier, Key, Liq,
                        M23Out, M23State, M24Out, M24State, Mode, Reason, Scen, ScenState, SidePlan, SignalState,
                        Trade, TradeRole, TradeState, TradeStatus, VState, isna)

try:                                    # stdlib; the system tz database is present in the session venv
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:                       # pragma: no cover
    ET = None

# =====================================================================================================================
# 1. Constants (ARCH §12.2, §12.8, §14; MATH F-60-F-65)
# =====================================================================================================================

A_BAND = (0.25, 6.0)                    # target distance a in ATR (D check, N9)
B_BAND = (0.5, 8.0)                     # structural stop distance b in ATR (D check, N12)
CRR_OK = 0.05                           # tradeability OK: CRR' < 0.05 (placebo permission, §11.3 item 6)
TIER_A = frozenset({int(EventTier.A), int(EventTier.A_FOMC)})
RANGE_FULL = "Full"                     # "Range needed for markers" = Full -> cone NORMAL only
SIZING_FIXED = "Fixed contracts"
N = Reason                              # short alias inside this file

#: the static "Tested" sentence of the qualified-state message (ARCH §14 template, verbatim)
TESTED_TEXT = ("Tested: this geometry no positive net R in 32 cells, CI below 0 in 22 (E17); "
               "toward-nearer liquidity −0.09 R/trade (E2).")
#: alertcondition titles = the class names of the ARCH §14 table; constant messages are SUT-R's (AI-S14)
ALERTCOND: Dict[int, Tuple[str, str]] = {
    1: ("Qualified BUY state", 'APEX ▲ QUALIFIED BUY STATE (not an edge) · {{ticker}} {{interval}} · {{close}} · '
                               'stop {{plot("Stop price [L3]")}} · CRR′ {{plot("CRR′ [L2]")}}'),
    2: ("Qualified SELL state", 'APEX ▼ QUALIFIED SELL STATE (not an edge) · {{ticker}} {{interval}} · {{close}} · '
                                'stop {{plot("Stop price [L3]")}} · CRR′ {{plot("CRR′ [L2]")}}'),
    3: ("Scenario invalidated", "APEX ✕ SCENARIO INVALIDATED · {{ticker}} {{interval}} · {{close}}"),
    4: ("Scenario target reached", "APEX ✓ TARGET REACHED · {{ticker}} {{interval}} · {{close}}"),
    5: ("Scenario side changed", 'APEX ↺ SCENARIO SIDE CHANGED · {{ticker}} {{interval}} · '
                                 'now {{plot("APEX state −1/0/+1 [L4]")}}'),
    6: ("Scenario expired", "APEX EXP SCENARIO EXPIRED · {{ticker}} {{interval}} · {{close}}"),
    7: ("Back to NEUTRAL", "APEX · BACK TO NEUTRAL · {{ticker}} {{interval}} · {{close}}"),
    8: ("New leading target ▲ / ▼", 'APEX · NEW LEADING TARGET · {{ticker}} {{interval}} · '
                                    '▲ {{plot("Target ▲ price [L1]")}} · ▼ {{plot("Target ▼ price [L1]")}}'),
    9: ("Leading target traded through", "APEX · LEADING TARGET TRADED THROUGH · {{ticker}} {{interval}} · {{close}}"),
    10: ("Liquidity sweep (confirmed)", "APEX · LIQUIDITY SWEEP (confirmed) · {{ticker}} {{interval}} · {{close}}"),
    11: ("Reclaim", "APEX · RECLAIM · {{ticker}} {{interval}} · {{close}}"),
    12: ("Accepted beyond", "APEX · ACCEPTED BEYOND · {{ticker}} {{interval}} · {{close}}"),
    13: ("Tier-A event ahead", "APEX · TIER-A EVENT AHEAD · {{ticker}} {{interval}} · within 30 min"),
    14: ("Data quality BLOCKED", "APEX · DATA QUALITY BLOCKED · {{ticker}} {{interval}}"),
    15: ("New iFVG", "APEX · NEW iFVG · {{ticker}} {{interval}} · {{close}}"),
}
LEVEL_KEY_CLASSES = frozenset({1, 2, 8, 9, 10, 11, 12})
SCEN_END_CLASS = {int(ScenState.INVALIDATED): 3, int(ScenState.TARGET): 4, int(ScenState.EXPIRED): 6}
END_WORDS = {int(ScenState.INVALIDATED): "invalidated", int(ScenState.TARGET): "target reached",
             int(ScenState.EXPIRED): "expired", int(ScenState.REPLACED): "replaced"}
CLOSED_STATUSES = frozenset({int(TradeStatus.TARGET), int(TradeStatus.STOP), int(TradeStatus.TIME)})


# =====================================================================================================================
# 2. Records: decision snapshot, ledger record, scenario, state and outputs (subclasses of the sutr_types contracts)
# =====================================================================================================================

@dataclass(eq=False)
class Snap:
    """The plan frozen at the qualifying (decision) bar t (ARCH §12.4: T, I and the R unit stay frozen at t; AI-S12).
    Prices in instrument units, a and b in ATR, ratios in R."""
    side: int
    key: Key
    T: float
    I: float
    C: float                 # C_decision
    A: float                 # ATR14 at t
    decBar: int
    decT: int
    name: str
    a: float                 # abs(T - C) / A
    b: float                 # abs(C - I) / A
    c: float                 # round-trip cost [price]
    S: float                 # abs(C - I) [price]
    crrP: float
    crrPfix: float
    costState: int
    rrG: float
    rrN: float
    be: float
    tradeState: int
    rangeQ10: float
    rangeQ90: float
    coneStatus: int
    listState: int
    evInH: bool
    H: int
    mode: int
    fixed: bool = False      # fixed-contract sizing: CRR'_fix governs (AI-S19)
    emitBar: Optional[int] = None
    emitT: Optional[int] = None

    @property
    def crrGov(self) -> float:
        return self.crrPfix if self.fixed else self.crrP


@dataclass(eq=False)
class TradeX(Trade):
    """O7 record with the fields the bar-by-bar engine needs (ARCH §12.8; MATH F-63-F-65)."""
    C: float = NaN           # C_decision (marker, mirror) or the slot close (placebo)
    A: float = NaN           # ATR14 at the decision / slot bar
    upto: int = -1           # last bar index applied (the emission bar at creation)
    tie: bool = False        # stop and target on the exit bar (stop taken)
    gap: bool = False        # exit at the open on a gap
    tau: Optional[int] = None    # placebo slot tau


@dataclass(eq=False)
class ScenX(Scen):
    """The live scenario (ARCH §6.1, §12.6) with its decision snapshot and its marker record."""
    snap: Optional[Snap] = None
    trade: Optional[TradeX] = None
    upto: int = -1


@dataclass
class Pending:
    """BALANCED PENDING(s, T, I, C_t frozen) (ARCH §6.3)."""
    snap: Snap

    @property
    def side(self) -> int:
        return self.snap.side


@dataclass
class M23StateX(M23State):
    prevQP: Optional[Tuple[int, Key]] = None          # (s, key) for which QP held at the previous engine bar
    lastEngineBar: Optional[int] = None
    placeboSlots: int = 0
    placeboOpened: int = 0
    pendArmed: int = 0
    pendFailed: Dict[str, int] = field(default_factory=dict)
    markers: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})
    invalidByRole: Dict[int, int] = field(default_factory=lambda: {int(r): 0 for r in TradeRole})
    capHits: int = 0


@dataclass
class M23OutX(M23Out):
    marker: Optional[Snap] = None                     # the snapshot of the marker emitted this bar
    ended: Optional[ScenX] = None                     # the scenario that ended this bar (state = how)
    armed: bool = False                               # BALANCED: PENDING armed this bar
    pendingFail: Optional[str] = None                 # BALANCED: why the previous bar's pending failed
    n18: Optional[str] = None                         # "confirming" / "failed" when the reason is N18
    leadSide: int = 0
    placeboSlot: bool = False
    placeboOpened: bool = False


# =====================================================================================================================
# 3. The per-bar input record of M23 and its configuration
# =====================================================================================================================

@dataclass
class SigIn:
    """Everything M23 reads on one engine bar, as plain fields (In(t) of ARCH §3.2). Sources in brackets."""
    i: int                                   # bar_index
    time: int                                # bar open [ms]
    tau: int                                 # floor(time / tf_ms)
    open: float
    high: float
    low: float
    close: float
    atr: float                               # A_t = ATR14 [M02]
    # Q - Data [M01, M22]
    warm: bool = True                        # M01Out.warm
    stdChart: bool = True                    # M01 stdChart (AI-S5)
    integInH: bool = False                   # GAP/HOLE in (t - H, t]
    costIncomplete: bool = False             # cost model INCOMPLETE (either side's SidePlan.costState)
    # C - events [M14]
    tierDecision: int = int(EventTier.NONE)
    tierEntry1: int = int(EventTier.NONE)
    tierARemainder: bool = False
    evInH: bool = False
    listState: int = int(EventListState.EMPTY)
    # V [M09, M20]
    vState: int = int(VState.NORMAL)
    shockAge: Optional[int] = None
    coneStatus: int = int(ConeStatus.NORMAL)
    rangeQ10: float = NaN
    rangeQ90: float = NaN
    # C - Horizon [M22]
    cmrH: float = 0.0
    # D [M17, M22]
    leadSide: int = 0
    best: Dict[int, Optional[Liq]] = field(default_factory=lambda: {1: None, -1: None})
    dAtr: Dict[int, float] = field(default_factory=lambda: {1: NaN, -1: NaN})
    approaching: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})
    plan: Dict[int, SidePlan] = field(default_factory=lambda: {1: SidePlan(1), -1: SidePlan(-1)})
    # M [M18]
    Ac: float = NaN                          # raw consensus (AI-S3)


@dataclass
class SigCfg:
    """Run constants and history access for M23 (Pine inputs, syminfo, OHLC history reads)."""
    H: int
    mode: int
    tick: float
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    time: np.ndarray
    fullRange: bool = False                  # "Range needed for markers" = Full
    fixed: bool = False                      # Sizing basis = Fixed contracts
    tfSec: int = 3600
    placeboCrrP: Optional[Callable[[int, float], float]] = None   # M22 read API f_crrP bound to this bar (AI-S9)


# =====================================================================================================================
# 4. Small helpers: hash, median, names, number formats
# =====================================================================================================================

def placebo_side(tau: int) -> int:
    """MATH F-65 [AI-9]: x = tau mod P, h1 = (x^2 + 12,345) mod P, h2 = (h1^2 + 54,321) mod P, side = +1 if
    h2 > floor(P/2) else -1, P = 67,108,859. Exact in int64 and in doubles (every intermediate < 2^53)."""
    P = T.PLACEBO_HASH_P
    x = int(tau) % P
    h1 = (x * x + 12_345) % P
    h2 = (h1 * h1 + 54_321) % P
    return 1 if h2 > P // 2 else -1


def placebo_geometry(geom: Sequence[Tuple[float, float]]) -> Tuple[float, float, bool]:
    """(a, b, defaultGeom): medians of the last 30 markers' (a/A, b/A), or (2.0, 1.9, True) until 30 exist."""
    if len(geom) < T.PLACEBO_GEOM_N:
        a, b = T.PLACEBO_DEFAULT_GEOM
        return a, b, True
    last = list(geom)[-T.PLACEBO_GEOM_N:]
    return float(statistics.median(g[0] for g in last)), float(statistics.median(g[1] for g in last)), False


def tf_text(tf_sec: int) -> str:
    """Chart timeframe in the §14 header ("5m", "1h", "D", "W", "M")."""
    if tf_sec < 3600:
        return f"{tf_sec // 60}m"
    if tf_sec < 86_400:
        return f"{tf_sec // 3600}h"
    if tf_sec == 86_400:
        return "D"
    if tf_sec % 604_800 == 0:
        return "W" if tf_sec == 604_800 else f"{tf_sec // 604_800}W"
    if tf_sec >= 28 * 86_400:
        return "M"
    return f"{tf_sec // 86_400}D"


def tf_tag(tf_sec: int) -> str:
    """Source timeframe in a level name (DOL §12.1 "4H swing H", "4H BUFVG")."""
    if tf_sec < 3600:
        return f"{tf_sec // 60}m"
    if tf_sec < 86_400:
        return f"{tf_sec // 3600}H"
    if tf_sec == 86_400:
        return "D"
    if tf_sec == 604_800:
        return "W"
    return f"{tf_sec // 86_400}D"


_SRC_PREFIX = {T.SRC_ASIA: "Asia", T.SRC_LDN: "London", T.SRC_NYAM: "NY AM", T.SRC_NYPM: "NY PM",
               T.SRC_CUSTOM: "Custom"}


def level_name(liq: Any, chart_tf_sec: int) -> str:
    """Target name from the display source and kind (DOL §12.1 field 1; SUT-R's mapping of its examples)."""
    if liq is None:
        return "—"
    hl = "H" if liq.side > 0 else "L"
    src, kind = liq.src, liq.kind
    if kind in T.ZONE_KINDS:
        base = T.KIND_NAMES.get(kind, "zone")
        if int(liq.tfSec) > int(chart_tf_sec):
            base = f"{tf_tag(int(liq.tfSec))} {base}"
    elif src == T.SRC_PD:
        base = "PD" + hl
    elif src == T.SRC_PW:
        base = "PW" + hl
    elif src == T.SRC_PM:
        base = "PM" + hl
    elif src in _SRC_PREFIX:
        base = f"{_SRC_PREFIX[src]} {hl}"
    elif src == T.SRC_OR:
        base = f"OR{max(1, int(liq.tfSec) // 60)} {hl}"
    elif src in (T.SRC_HTF, T.SRC_STF):
        base = f"{tf_tag(int(liq.tfSec))} swing {hl}"
    elif src == T.SRC_RANGE or kind in (T.KD_RNG_H, T.KD_RNG_L):
        base = f"Range {hl}"
    elif src in (T.SRC_SWING, T.SRC_SWING_INT):
        base = f"Swing {hl}"
    else:
        base = T.KIND_NAMES.get(kind, "level")
    if getattr(liq, "eqCount", 0) > 0:
        base += f" · EQx{liq.eqCount + 1}"
    if T.has_bit(int(getattr(liq, "rc", 0)), T.RC_APPROX):
        base += " · approx"
    return base


def key_name(key: Key, side: int, tick: float) -> Tuple[str, float]:
    """Name and price of a level known only by its key (AI-S16)."""
    kind, ktk, _ = key
    return T.KIND_NAMES.get(kind, "level"), ktk * tick


def _tick_decimals(tick: float) -> int:
    s = f"{tick:.10f}".rstrip("0")
    return len(s.split(".")[1]) if "." in s else 0


def fmt_px(x: float, tick: float) -> str:
    """str.tostring(x, format.mintick): nearest tick multiple, ties up, with the tick's decimals (trailing zeros)."""
    if isna(x):
        return "n/a"
    k = math.floor(x / tick + 0.5)
    v = k * tick
    d = _tick_decimals(tick)
    s = f"{abs(v):.{d}f}"
    return ("−" if v < 0 and float(s) != 0 else "") + s


def _half_up(x: float, d: int) -> float:
    m = 10 ** d
    return math.floor(abs(x) * m + 0.5) / m


def fmt_num(x: float, d: int = 2) -> str:
    if isna(x):
        return "n/a"
    v = _half_up(x, d)
    return ("−" if x < 0 and v != 0 else "") + f"{v:.{d}f}"


def fmt_signed(x: float, d: int = 1) -> str:
    if isna(x):
        return "n/a"
    v = _half_up(x, d)
    return ("−" if x < 0 and v != 0 else "+") + f"{v:.{d}f}"


def hhmm(t_ms: Optional[int]) -> str:
    """Clock time of a bar open in America/New_York (AI-S13)."""
    if t_ms is None:
        return "n/a"
    dt = datetime.fromtimestamp(int(t_ms) / 1000.0, ET)
    return dt.strftime("%H:%M")


def side_word(s: int) -> str:
    return "BUY" if s > 0 else "SELL"


def arrow(s: int) -> str:
    return "▲" if s > 0 else "▼"


# =====================================================================================================================
# 5. Checks N0-N14 (ARCH §12.2, §12.3; MATH F-60)
# =====================================================================================================================

def cone_ok(status: int, full_range: bool) -> bool:
    """V: cone status NORMAL or PROVISIONAL (default), NORMAL only under "Range needed for markers" = Full (AI-S6)."""
    if status == int(ConeStatus.NORMAL):
        return True
    return status == int(ConeStatus.PROVISIONAL) and not full_range


def q_data_fails(x: SigIn) -> List[int]:
    out = []
    if not x.warm or int(x.vState) == int(VState.WARMUP):
        out.append(int(N.N0_WARMUP))
    if not x.stdChart:
        out.append(int(N.N1_NONSTANDARD))
    if x.costIncomplete:
        out.append(int(N.N2_COSTS_UNKNOWN))
    if x.integInH:
        out.append(int(N.N3_DATA_GAP))
    return out


def v_fails(x: SigIn, H: int, full_range: bool) -> List[int]:
    out = []
    if int(x.vState) == int(VState.EXPANDED):
        out.append(int(N.N5_VOL_EXPANDED))
    if x.shockAge is not None and x.shockAge < T.ceil_int(H / 4):
        out.append(int(N.N6_SHOCK))
    if not cone_ok(int(x.coneStatus), full_range):
        out.append(int(N.N7_NO_RANGE))
    return out


def horizon_fails(x: SigIn) -> List[int]:
    return [] if (not isna(x.cmrH) and x.cmrH <= T.CMR_H_MAX) else [int(N.N8_H_TOO_SHORT)]


def event_fails(x: SigIn) -> List[int]:
    return [int(N.N4_EVENT_A)] if (int(x.tierDecision) in TIER_A or int(x.tierEntry1) in TIER_A) else []


def draw_fails(x: SigIn, s: int) -> List[int]:
    if s == 0:
        none = x.best.get(1) is None and x.best.get(-1) is None
        return [int(N.N9_NO_TARGET) if none else int(N.N10_NO_LEAD)]
    out = []
    tgt, a = x.best.get(s), x.dAtr.get(s, NaN)
    if (tgt is None or int(tgt.st) not in T.LIVE_TARGET_STATES or isna(a)
            or not (A_BAND[0] <= a <= A_BAND[1])):
        out.append(int(N.N9_NO_TARGET))
    if not x.approaching.get(s, False):
        out.append(int(N.N11_NOT_APPROACHING))
    pl = x.plan[s]
    if isna(pl.stop) or isna(pl.b) or not (B_BAND[0] <= pl.b <= B_BAND[1]):
        out.append(int(N.N12_NO_STOP))
    return out


def cost_fails(x: SigIn, s: int) -> List[int]:
    if s == 0:
        return []
    ts = int(x.plan[s].tradeState)
    if ts == int(TradeState.POOR):
        return [int(N.N13_COST_POOR)]
    if ts == int(TradeState.MARGINAL):
        return [int(N.N14_COST_MARGINAL)]
    if ts == int(TradeState.INCOMPLETE):
        return [int(N.N2_COSTS_UNKNOWN) if x.costIncomplete else int(N.N12_NO_STOP)]
    return []


def eval_checks(x: SigIn, s: int, H: int, full_range: bool) -> Tuple[Optional[int], Dict[str, bool]]:
    """The first failing check of N0-N14 for side s in §12.3 order (None if all pass), and the per-group results."""
    q, ev, v, hz = q_data_fails(x), event_fails(x), v_fails(x, H, full_range), horizon_fails(x)
    d, c = draw_fails(x, s), cost_fails(x, s)
    fails = sorted(q + ev + v + hz + d + c)
    bits = {"Q": not q, "V": not v, "C": s != 0 and not (ev or hz or c), "D": not d}
    return (fails[0] if fails else None), bits


# =====================================================================================================================
# 6. O7 records and the scenario display, bar by bar (ARCH §12.8, §9.5; MATH F-63)
# =====================================================================================================================

def _close_trade(tr: TradeX, status: TradeStatus, px: float, b: int, *, tie: bool = False, gap: bool = False) -> None:
    tr.status, tr.exit, tr.exitBar, tr.tie, tr.gap = int(status), float(px), int(b), tie, gap
    tr.bars = int(b) - int(tr.emitBar)
    g = tr.side * (tr.exit - tr.entry)
    tr.netR = (g - tr.c) / tr.S if tr.S > 0 else NaN


def advance_trade(tr: TradeX, cfg: SigCfg, i: int) -> bool:
    """Apply bars tr.upto + 1 .. i to one O7 record. True when it closed (or was an invalid fill)."""
    d, tick = tr.side, cfg.tick
    last = tr.emitBar + tr.H
    o, h, l, cl = cfg.open, cfg.high, cfg.low, cfg.close
    while tr.upto < i:
        b = tr.upto + 1
        tr.upto = b
        if tr.status == int(TradeStatus.WAIT_FILL):
            en = float(o[b])
            tr.entry, tr.entryBar = en, b
            if d * (en - tr.I) <= 0 or d * (tr.T - en) <= 0:          # AI-S7: at or beyond -> invalid fill
                tr.status, tr.exitBar = int(TradeStatus.INVALID_FILL), b
                return True
            tr.status = int(TradeStatus.OPEN)
        else:                                                          # gaps only after the entry bar
            ob = float(o[b])
            if d * (ob - tr.I) <= 0:
                _close_trade(tr, TradeStatus.STOP, ob, b, gap=True)
                return True
            if d * (ob - tr.T) >= 0:
                _close_trade(tr, TradeStatus.TARGET, ob, b, gap=True)
                return True
        if d > 0:
            stop, tgt = float(l[b]) <= tr.I, float(h[b]) >= tr.T + tick
        else:
            stop, tgt = float(h[b]) >= tr.I, float(l[b]) <= tr.T - tick
        if stop:                                                       # stop first when both on one bar
            _close_trade(tr, TradeStatus.STOP, tr.I, b, tie=tgt)
            return True
        if tgt:
            _close_trade(tr, TradeStatus.TARGET, tr.T, b)
            return True
        if b >= last:
            _close_trade(tr, TradeStatus.TIME, float(cl[b]), b)
            return True
    return False


def advance_scen(sc: ScenX, cfg: SigCfg, i: int) -> None:
    """Scenario display (ARCH §9.5): stop touch (a gap counts) -> INVALIDATED; one-tick trade-through -> TARGET;
    both on one bar -> INVALIDATED; emission + H with neither -> EXPIRED."""
    d, tick = sc.side, cfg.tick
    last = sc.emitBar + sc.H
    while sc.upto < i and sc.state == int(ScenState.LIVE):
        b = sc.upto + 1
        sc.upto = b
        hb, lb = float(cfg.high[b]), float(cfg.low[b])
        if d > 0:
            stop, tgt = lb <= sc.I, hb >= sc.T + tick
        else:
            stop, tgt = hb >= sc.I, lb <= sc.T - tick
        if stop:
            sc.state = int(ScenState.INVALIDATED)
        elif tgt:
            sc.state = int(ScenState.TARGET)
        elif b >= last:
            sc.state = int(ScenState.EXPIRED)
        if sc.state != int(ScenState.LIVE):
            sc.endBar = b


def confirm(p: Pending, x: SigIn, cfg: SigCfg) -> Tuple[bool, str]:
    """E16 A.6 at t + 1 (ARCH §12.4; MATH F-62; AI-S2). Returns (confirmed, why not)."""
    sn = p.snap
    s = sn.side
    if x.i != sn.decBar + 1:
        return False, "next bar not an engine bar"
    if not (s * (x.close - sn.C) > 0):
        return False, "close not beyond C_t"
    if s > 0:
        untouched = x.high < sn.T and x.low > sn.I
    else:
        untouched = x.low > sn.T and x.high < sn.I
    if not untouched:
        return False, "T or I touched"
    if q_data_fails(x) or v_fails(x, cfg.H, cfg.fullRange):
        return False, "Q or V check"
    if int(x.tierEntry1) in TIER_A:
        return False, "tier-A window on the entry bar t + 2"
    if not isna(x.Ac) and s * x.Ac <= -1.0:
        return False, "HTF fully opposed"
    return True, ""


# =====================================================================================================================
# 7. M23 core
# =====================================================================================================================

def snapshot(x: SigIn, s: int, cfg: SigCfg) -> Snap:
    """Freeze the plan of side s at the decision bar (AI-S12)."""
    tgt, pl = x.best[s], x.plan[s]
    Tp, I, C, A = float(tgt.price), float(pl.stop), float(x.close), float(x.atr)
    return Snap(side=s, key=tgt.key(), T=Tp, I=I, C=C, A=A, decBar=x.i, decT=x.time,
                name=level_name(tgt, cfg.tfSec), a=abs(Tp - C) / A if A > 0 else NaN,
                b=abs(C - I) / A if A > 0 else NaN, c=float(pl.c), S=abs(C - I), crrP=float(pl.crrP),
                crrPfix=float(pl.crrPfix), costState=int(pl.costState), rrG=float(pl.rrG), rrN=float(pl.rrN),
                be=float(pl.be), tradeState=int(pl.tradeState), rangeQ10=float(x.rangeQ10),
                rangeQ90=float(x.rangeQ90), coneStatus=int(x.coneStatus), listState=int(x.listState),
                evInH=bool(x.evInH), H=cfg.H, mode=cfg.mode, fixed=cfg.fixed)


def _open(st: M23StateX, out: M23OutX, tr: TradeX) -> None:
    if len(st.openTrades) >= T.LEDGER_OPEN_MAX:
        st.capHits += 1                                   # AI-S7: never dropped, counted
    st.openTrades.append(tr)
    out.opened.append(tr)


def _emit(st: M23StateX, out: M23OutX, sn: Snap, x: SigIn, cfg: SigCfg) -> None:
    """EMIT(s) at this bar: replace an opposite live scenario, open marker and mirror records, new Scen, persistence."""
    s, i = sn.side, x.i
    old = st.scen
    if old is not None and old.state == int(ScenState.LIVE):
        if old.side == s:                                 # excluded by N19 (AI-S24)
            raise AssertionError(f"M23: emission on side {s} while that side's scenario is LIVE (bar {i})")
        old.state, old.endBar = int(ScenState.REPLACED), i
        out.scenEnd, out.ended = (old.side, int(ScenState.REPLACED)), old
    sn.emitBar, sn.emitT = i, x.time
    mk = TradeX(role=int(TradeRole.MARKER), side=s, key=sn.key, emitT=x.time, emitBar=i, H=cfg.H, T=sn.T, I=sn.I,
                c=sn.c, S=sn.S, C=sn.C, A=sn.A, upto=i)
    mi = TradeX(role=int(TradeRole.MIRROR), side=-s, key=sn.key, emitT=x.time, emitBar=i, H=cfg.H, T=sn.I, I=sn.T,
                c=sn.c, S=abs(sn.C - sn.T), C=sn.C, A=sn.A, upto=i)
    _open(st, out, mk)
    _open(st, out, mi)
    sc = ScenX(side=s, key=sn.key, T=sn.T, I=sn.I, C_emit=sn.C, emitT=x.time, emitBar=i, H=cfg.H, snap=sn, trade=mk,
               upto=i)
    st.scen = sc
    st.marked.append((s, sn.key))
    st.lastMarkerBar[s] = i
    st.markerGeom.append((sn.a, sn.b))
    st.markers[s] = st.markers.get(s, 0) + 1
    out.markEvt, out.marker = s, sn


def _placebo(st: M23StateX, out: M23OutX, x: SigIn, cfg: SigCfg) -> None:
    """Causal placebo slot (ARCH §12.8; MATH F-65; AI-S9)."""
    if not x.warm or x.tau % cfg.H != 0:
        return
    out.placeboSlot = True
    st.placeboSlots += 1
    s = placebo_side(x.tau)
    a, b, dflt = placebo_geometry(st.markerGeom)
    A, C = float(x.atr), float(x.close)
    c = float(x.plan[s].c)
    ok = (not q_data_fails(x) and not v_fails(x, cfg.H, cfg.fullRange) and not horizon_fails(x)
          and int(x.tierDecision) == int(EventTier.NONE) and int(x.tierEntry1) == int(EventTier.NONE)
          and not x.tierARemainder and not x.evInH and not isna(A) and A > 0 and not isna(c))
    S = b * A if ok else NaN
    if ok:
        if cfg.placeboCrrP is None:
            raise NotImplementedError("M23 placebo permission needs CRR' for the placebo geometry: the M22 read API "
                                      "f_crrP(ctx, es, bar, bo, side, S) (sutr_engine.PROVIDERS M22; README AI-S9)")
        crr = cfg.placeboCrrP(s, S)
        ok = not isna(crr) and crr < CRR_OK
    if not ok:
        st.placeboSkipped += 1
        return
    tr = TradeX(role=int(TradeRole.PLACEBO), side=s, key=None, emitT=x.time, emitBar=x.i, H=cfg.H,
                T=C + s * a * A, I=C - s * b * A, c=c, S=S, C=C, A=A, upto=x.i, defaultGeom=dflt, tau=x.tau)
    _open(st, out, tr)
    st.placeboOpened += 1
    out.placeboOpened = True


def m23_core(st: M23StateX, x: SigIn, cfg: SigCfg) -> M23OutX:
    """One engine bar of M23 (ARCH §4.2 E14). Mutates st; returns this bar's outputs."""
    out = M23OutX()
    i = x.i
    bal = cfg.mode == int(Mode.BALANCED)
    # 1. ledger records
    keep: List[Trade] = []
    for tr in st.openTrades:
        if advance_trade(tr, cfg, i):
            out.closed.append(tr)
            if tr.status == int(TradeStatus.INVALID_FILL):
                st.invalidFills += 1
                st.invalidByRole[tr.role] = st.invalidByRole.get(tr.role, 0) + 1
            else:
                st.closed[int(tr.role)].append(tr)
        else:
            keep.append(tr)
    st.openTrades[:] = keep
    # 2. the live scenario
    sc = st.scen
    if sc is not None and sc.state == int(ScenState.LIVE):
        advance_scen(sc, cfg, i)
        if sc.state != int(ScenState.LIVE):
            out.scenEnd, out.ended = (sc.side, sc.state), sc
    # 3. BALANCED pending of the previous bar
    failed_side = 0
    if st.pending is not None:
        p = st.pending
        st.pending = None
        ok, why = confirm(p, x, cfg)
        if ok:
            _emit(st, out, p.snap, x, cfg)
        else:
            failed_side = p.side
            out.pendingFail = why
            st.pendFailed[why] = st.pendFailed.get(why, 0) + 1
    # 4. checks for the leading side
    s = int(x.leadSide)
    out.leadSide = s
    first, bits = eval_checks(x, s, cfg.H, cfg.fullRange)
    qual = first is None
    out.qualifying = {1: qual and s == 1, -1: qual and s == -1}
    key = x.best[s].key() if (qual and s != 0) else None
    live = st.scen is not None and st.scen.state == int(ScenState.LIVE)
    p_marked = qual and (s, key) in st.marked
    last = st.lastMarkerBar.get(s) if s != 0 else None
    p_cool = qual and last is not None and i - last < T.COOLDOWN_BARS
    p_live = qual and live and st.scen.side == s
    m_htf = qual and bal and not isna(x.Ac) and s * x.Ac <= -1.0
    qp = qual and not (p_marked or p_cool or p_live or m_htf)
    qp_key = (s, key) if qp else None
    transition = qp and st.prevQP != qp_key
    # 5. FAST emission / BALANCED arming
    if qp:
        if not bal:
            _emit(st, out, snapshot(x, s, cfg), x, cfg)
        elif transition:
            st.pending = Pending(snapshot(x, s, cfg))
            st.pendArmed += 1
            out.armed = True
    st.prevQP = qp_key
    # 6. reason code (§12.3 order; AI-R4: na on emission bars)
    if out.markEvt != 0:
        reason = None
    elif first is not None:
        reason = first
    elif p_marked:
        reason = int(N.N15_LEVEL_MARKED)
    elif p_cool:
        reason = int(N.N16_COOLDOWN)
    elif m_htf:
        reason = int(N.N17_HTF_OPPOSED)
    elif bal and (out.armed or failed_side == s or (qp and not transition)):
        reason = int(N.N18_CONFIRMING)
        out.n18 = "confirming" if out.armed else "failed"
    elif p_live:
        reason = int(N.N19_SCENARIO_LIVE)
    else:                                                   # pragma: no cover - every path above is exhaustive
        raise AssertionError(f"M23: no reason code and no emission at bar {i}")
    out.reasonCode = reason
    bits["P"] = not (p_marked or p_cool or p_live)
    bits["M"] = not (m_htf or reason == int(N.N18_CONFIRMING))
    out.checkBits = bits
    # 7. placebo slot, plots
    _placebo(st, out, x, cfg)
    sc = st.scen
    if sc is not None and sc.state == int(ScenState.LIVE):
        out.sgState, out.scen = sc.side, sc
        out.stopShown = sc.I
        out.crrPShown = sc.snap.crrP if sc.snap is not None else NaN
    elif s != 0:
        out.stopShown, out.crrPShown = float(x.plan[s].stop), float(x.plan[s].crrP)
    st.sm = int(SignalState.PENDING if st.pending is not None else
                SignalState.LIVE if out.sgState != 0 else SignalState.NEUTRAL)
    st.lastEngineBar = i
    return out


# =====================================================================================================================
# 8. M23 engine interface
# =====================================================================================================================

def _std_chart(ctx: T.RunContext, m01: Any) -> bool:
    v = getattr(m01, "stdChart", None)
    if v is None:
        v = (ctx.scenario or {}).get("chart_is_standard", True)
    return bool(v)


def _need(bo: T.BarOutputs, slots: Sequence[str], who: str) -> None:
    missing = [k for k in slots if getattr(bo, k) is None]
    if missing:
        raise RuntimeError(f"{who} at bar {bo.i} needs this bar's outputs of {missing}; they did not run")


def gather_m23(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> SigIn:
    """Build the M23 input record from In(t) (ARCH §3.1 row 23 inputs: M01, M09, M14, M16, M17, M18, M20, M22)."""
    _need(bo, ("m01", "m02", "m09", "m14", "m17", "m18", "m20", "m22"), "M23 step_m23")
    m01, m09, m14, m17, m20, m22 = bo.m01, bo.m09, bo.m14, bo.m17, bo.m20, bo.m22
    plan = m22.plan
    return SigIn(
        i=bar.i, time=bar.time, tau=bar.tau, open=bar.open, high=bar.high, low=bar.low, close=bar.close,
        atr=float(bo.m02.atr14), warm=bool(m01.warm), stdChart=_std_chart(ctx, m01), integInH=bool(m01.integInH),
        costIncomplete=any(int(plan[k].costState) == int(CostState.INCOMPLETE) for k in (1, -1)),
        tierDecision=int(m14.tierDecision), tierEntry1=int(m14.tierEntry1), tierARemainder=bool(m14.tierARemainder),
        evInH=bool(m14.evInH), listState=int(m14.listState), vState=int(m09.vState), shockAge=m09.shockAge,
        coneStatus=int(m20.coneStatus), rangeQ10=float(m20.rangeQ10), rangeQ90=float(m20.rangeQ90),
        cmrH=float(m22.cmrH), leadSide=int(m17.leadSide), best={1: m17.bestUp, -1: m17.bestDn},
        dAtr={1: float(m17.dAtrUp), -1: float(m17.dAtrDn)},
        approaching={1: bool(m17.approachingUp), -1: bool(m17.approachingDn)}, plan=plan, Ac=float(bo.m18.Ac))


def cfg_m23(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> SigCfg:
    inp = ctx.inputs

    def crr(side: int, S: float) -> float:
        return float(ctx.api("M22", "f_crrP")(ctx, es, bar, bo, side, S))

    return SigCfg(H=ctx.H, mode=int(ctx.mode), tick=float(ctx.sym.mintick), open=ctx.open, high=ctx.high,
                  low=ctx.low, close=ctx.close, time=ctx.time, fullRange=(inp.rangeNeeded == RANGE_FULL),
                  fixed=(inp.sizing == SIZING_FIXED), tfSec=ctx.tfSec, placeboCrrP=crr)


def init_m23(ctx: T.RunContext) -> M23StateX:
    return M23StateX()


def step_m23(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> M23OutX:
    return m23_core(es.m23, gather_m23(ctx, es, bar, bo), cfg_m23(ctx, es, bar, bo))


# =====================================================================================================================
# 9. M24 Alert Engine (ARCH §14; §15 rule 10)
# =====================================================================================================================

@dataclass
class AlertIn:
    """Everything M24 reads on one engine bar, as plain fields (In(t) plus M23's rings)."""
    i: int
    time: int
    tick: float
    ticker: str
    tfText: str
    tfSec: int
    H: int
    mode: int
    toggles: Dict[int, bool]
    m23: M23OutX
    markerRing: Sequence[Trade] = ()                                  # es.m23.closed[MARKER]
    timeOf: Callable[[int], int] = lambda b: 0
    newLead: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})     # M17
    best: Dict[int, Optional[Liq]] = field(default_factory=lambda: {1: None, -1: None})
    dAtr: Dict[int, float] = field(default_factory=lambda: {1: NaN, -1: NaN})
    tradedBest: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})  # M06
    events: Sequence[Any] = ()                                        # M06 LifeEvent list
    aheadA30: bool = False                                            # M14
    dq: Dict[str, int] = field(default_factory=dict)                  # M01
    dqBlockedNow: Sequence[str] = ()
    newIfvg: bool = False                                             # M07


def _cost_word(cs: int) -> str:
    return "manual" if cs == int(CostState.MANUAL) else "est."


def _events_text(sn: Snap) -> str:
    if sn.listState == int(EventListState.EMPTY):
        return "unknown (no list)"
    if sn.listState == int(EventListState.STALE):
        return "unknown (stale list)"
    return "registered event in horizon" if sn.evInH else "none in horizon"


def _range_status(cs: int) -> str:
    return {int(ConeStatus.PROVISIONAL): " (provisional)", int(ConeStatus.U0): " (not regime-adjusted)",
            int(ConeStatus.NONE): " (none)"}.get(cs, "")


def here_text(ring: Sequence[Trade]) -> str:
    """ARCH §12.7 "Here" short form; "record: collecting (n = k)" below 20 closed markers (F-66)."""
    n = len(ring)
    if n < T.RECORD_MIN:
        return f"record: collecting (n = {n})"
    k = sum(1 for r in ring if int(r.status) == int(TradeStatus.TARGET))
    mean = sum(float(r.netR) for r in ring) / n
    return f"{k}/{n} target first, {fmt_signed(mean, 2)} R"


def msg_qualified(sn: Snap, a: AlertIn) -> str:
    """ARCH §14 qualified-state template (classes 1, 2)."""
    s, tk = sn.side, a.tick
    crr = sn.crrGov
    return "\n".join((
        f"APEX {arrow(s)} QUALIFIED {side_word(s)} STATE (not an edge) · {a.ticker} {a.tfText} · {fmt_px(sn.C, tk)}",
        f"→ {sn.name} {fmt_px(sn.T, tk)} ({fmt_signed(s * sn.a, 1)} ATR) · stop {fmt_px(sn.I, tk)} "
        f"({fmt_signed(-s * sn.b, 1)} ATR) · CRR′ {fmt_num(crr, 2)} OK ({_cost_word(sn.costState)}) · "
        f"R:R {fmt_num(sn.rrG, 2)} gross / {fmt_num(sn.rrN, 2)} net · break-even {fmt_num(sn.be, 2)}",
        f"{TESTED_TEXT} Here: {here_text(a.markerRing)}.",
        f"Range {sn.H}b: {fmt_px(sn.rangeQ10, tk)}–{fmt_px(sn.rangeQ90, tk)}{_range_status(sn.coneStatus)}. "
        f"Events: {_events_text(sn)}. {Mode(sn.mode).name} H{sn.H}."))


def _net_text(sc: ScenX) -> str:
    tr, sn = sc.trade, sc.snap
    if tr is None:
        return "net n/a"
    if int(tr.status) == int(TradeStatus.INVALID_FILL):
        return "net n/a (invalid fill)"
    if int(tr.status) in CLOSED_STATUSES and tr.exitBar == sc.endBar:
        return f"net {fmt_signed(tr.netR, 2)} R ({_cost_word(sn.costState if sn else CostState.ESTIMATED)})"
    return "net n/a"


def msg_scen_end(sc: ScenX, a: AlertIn) -> str:
    """Classes 3, 4 (ARCH §14 templates) and 6 (SUT-R's)."""
    tk, s = a.tick, sc.side
    head = f"{a.ticker} {a.tfText}"
    frm = f"{side_word(s)} state from {hhmm(sc.emitT)}"
    if sc.state == int(ScenState.INVALIDATED):
        return (f"APEX ✕ SCENARIO INVALIDATED · {head} · {frm} · stop {fmt_px(sc.I, tk)} touched at the "
                f"{hhmm(a.timeOf(sc.endBar))} bar · {_net_text(sc)}")
    if sc.state == int(ScenState.TARGET):
        name = sc.snap.name if sc.snap else "target"
        return (f"APEX ✓ TARGET REACHED · {head} · {name} {fmt_px(sc.T, tk)} · {frm} · {sc.endBar - sc.emitBar} bars "
                f"· {_net_text(sc)}")
    return (f"APEX EXP SCENARIO EXPIRED · {head} · {frm} · {sc.H} bars, neither target nor stop · "
            f"{_net_text(sc)}")


def msg_replaced(sc: ScenX, a: AlertIn) -> str:
    return (f"APEX ↺ SCENARIO SIDE CHANGED · {a.ticker} {a.tfText} · {side_word(sc.side)} state from "
            f"{hhmm(sc.emitT)} replaced by a {side_word(-sc.side)} state at the {hhmm(a.time)} bar")


def msg_neutral(sc: ScenX, a: AlertIn) -> str:
    return (f"APEX · BACK TO NEUTRAL · {a.ticker} {a.tfText} · {side_word(sc.side)} state from {hhmm(sc.emitT)} "
            f"ended: {END_WORDS[int(sc.state)]}")


def _select(events: Sequence[Any], side: int, to_st: int, ranked: bool) -> Optional[Any]:
    """One event per side: destination to_st, lowest rankPrev first (unranked last), ties by key (AI-S16)."""
    c = [e for e in events if int(e.side) == side and int(e.toSt) == to_st and (not ranked or e.rankPrev is not None)]
    if not c:
        return None
    return min(c, key=lambda e: (e.rankPrev is None, e.rankPrev if e.rankPrev is not None else 0, tuple(e.key)))


_LIFE_CLASSES = ((10, int(T.LiqState.REJECTED), True, "LIQUIDITY SWEEP (confirmed)", " · rejected"),
                 (11, int(T.LiqState.RECLAIMED), False, "RECLAIM", ""),
                 (12, int(T.LiqState.ACCEPTED), False, "ACCEPTED BEYOND", ""))


def candidate_events(a: AlertIn) -> List[Tuple[int, int, Tuple[Any, ...], str]]:
    """Every class event of this bar before dedupe: (class, side, dedupe key, message)."""
    ev: List[Tuple[int, int, Tuple[Any, ...], str]] = []
    o = a.m23
    hd = f"{a.ticker} {a.tfText}"
    if o.markEvt != 0 and o.marker is not None:
        c = 1 if o.markEvt > 0 else 2
        ev.append((c, o.markEvt, (c, o.markEvt, o.marker.key), msg_qualified(o.marker, a)))
    sc = o.ended
    if sc is not None:
        if sc.state == int(ScenState.REPLACED):
            ev.append((5, sc.side, (5, sc.side, sc.emitT), msg_replaced(sc, a)))
        else:
            c = SCEN_END_CLASS[int(sc.state)]
            ev.append((c, sc.side, (c, sc.side, sc.emitT), msg_scen_end(sc, a)))
            ev.append((7, sc.side, (7, sc.side, sc.emitT), msg_neutral(sc, a)))
    for s in (1, -1):
        b = a.best.get(s)
        if a.newLead.get(s) and b is not None:
            d = a.dAtr.get(s, NaN)
            ev.append((8, s, (8, s, b.key()), f"APEX · NEW LEADING TARGET {arrow(s)} · {hd} · "
                                              f"{level_name(b, a.tfSec)} {fmt_px(b.price, a.tick)} "
                                              f"({fmt_signed(s * d, 1)} ATR)"))
    for s in (1, -1):
        if a.tradedBest.get(s):
            e = next((x for x in a.events if int(x.side) == s and getattr(x, "wasBest", False)), None)
            k = tuple(e.key) if e is not None else None
            nm, px = key_name(k, s, a.tick) if k is not None else ("target", NaN)
            ev.append((9, s, (9, s, k), f"APEX · LEADING TARGET TRADED THROUGH {arrow(s)} · {hd} · {nm} "
                                        f"{fmt_px(px, a.tick)}"))
    for c, to_st, ranked, words, tail in _LIFE_CLASSES:
        for s in (1, -1):
            e = _select(a.events, s, to_st, ranked)
            if e is not None:
                k = tuple(e.key)
                nm, px = key_name(k, s, a.tick)
                ev.append((c, s, (c, s, k), f"APEX · {words} {arrow(s)} · {hd} · {nm} {fmt_px(px, a.tick)}{tail}"))
    if a.aheadA30:
        ev.append((13, 0, (13, 0, a.time), f"APEX · TIER-A EVENT AHEAD · {hd} · within 30 min"))
    if a.dqBlockedNow:
        subs = ", ".join(a.dqBlockedNow)
        ev.append((14, 0, (14, 0, a.time), f"APEX · DATA QUALITY BLOCKED · {hd} · {subs}"))
    if a.newIfvg:
        ev.append((15, 0, (15, 0, a.time), f"APEX · NEW iFVG · {hd}"))
    return ev


def dq_suffix(dq: Dict[str, int]) -> str:
    names = [k for k in T.DQ_SUBSYSTEMS if k in dq] + sorted(k for k in dq if k not in T.DQ_SUBSYSTEMS)
    bad = [f"{k} {T.DQ(int(dq[k])).name}" for k in names if int(dq[k]) != int(T.DQ.OK)]
    return (" · DQ: " + ", ".join(bad)) if bad else ""


def m24_core(st: M24State, a: AlertIn) -> M24Out:
    """Dedupe, bundled alert() in priority order, the alertcondition flags, probe mask and level key (ARCH §14)."""
    order = {int(c): k for k, c in enumerate(T.ALERT_PRIORITY_SUTR)}
    cand = sorted(candidate_events(a), key=lambda e: (order[e[0]], -e[1]))
    fired = []
    for c, s, key, msg in cand:
        if st.lastKey.get(c) == key:
            continue
        st.lastKey[c] = key
        fired.append((c, s, key, msg))
    out = M24Out()
    for c, _, key, _ in fired:
        out.classMask |= 1 << (c - 1)
    lk = next((key[2] for c, _, key, _ in fired if c in LEVEL_KEY_CLASSES and key[2] is not None), None)
    out.levelKey = lk
    on = [(c, s, key, msg) for c, s, key, msg in fired if a.toggles.get(c, False)]
    if on:
        msg = "\n".join(m for _, _, _, m in on) + dq_suffix(a.dq)
        out.alerts.append(AlertEvent(type="alert", id="alert", message=msg, freq="once_per_bar_close",
                                     classes=tuple(dict.fromkeys(c for c, _, _, _ in on)),
                                     keys=tuple(key for _, _, key, _ in on)))
    for c in dict.fromkeys(c for c, _, _, _ in fired):
        title, text = ALERTCOND[c]
        out.alerts.append(AlertEvent(type="alertcondition", id=f"alertcondition_{c}", message=text, freq=None,
                                     title=title, classes=(c,), keys=tuple(k for cc, _, k, _ in fired if cc == c)))
    return out


def gather_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> AlertIn:
    _need(bo, ("m01", "m06", "m07", "m14", "m17", "m23"), "M24 step_m24")
    m17, m06 = bo.m17, bo.m06
    return AlertIn(
        i=bar.i, time=bar.time, tick=float(ctx.sym.mintick), ticker=ctx.sym.ticker, tfText=tf_text(ctx.tfSec),
        tfSec=ctx.tfSec, H=ctx.H, mode=int(ctx.mode), toggles=dict(ctx.inputs.alerts), m23=bo.m23,
        markerRing=list(es.m23.closed[int(TradeRole.MARKER)]), timeOf=lambda b: int(ctx.time[b]),
        newLead=dict(m17.newLead), best={1: m17.bestUp, -1: m17.bestDn},
        dAtr={1: float(m17.dAtrUp), -1: float(m17.dAtrDn)}, tradedBest=dict(m06.tradedBest), events=list(m06.events),
        aheadA30=bool(bo.m14.aheadA30), dq=dict(bo.m01.dq), dqBlockedNow=list(bo.m01.dqBlockedNow),
        newIfvg=bool(bo.m07.newIfvg))


def init_m24(ctx: T.RunContext) -> M24State:
    return M24State()


def step_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> M24Out:
    if not isinstance(bo.m23, M23OutX):
        raise TypeError("M24 reads M23OutX (sutr_signal.step_m23); got " + type(bo.m23).__name__)
    return m24_core(es.m24, gather_m24(ctx, es, bar, bo))


def live_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, live: T.M06Live) -> List[AlertEvent]:
    """The opt-in provisional sweep alert on the unconfirmed bar (ARCH §14 last row; §15 rule 8): alert() only,
    once per bar, message starting with "PROVISIONAL", for the displayed targets of the last confirmed bar. Writes
    no state (AI-S18)."""
    inp = ctx.inputs
    if not (inp.provSweep and inp.alerts.get(int(AlertClass.PROVISIONAL_SWEEP), False)):
        return []
    lines, keys = [], []
    tick = float(ctx.sym.mintick)
    for s in (1, -1):
        if not live.provSweepLive.get(s):
            continue
        tgt = None if es.m17 is None else (es.m17.bestUp if s > 0 else es.m17.bestDn)
        if tgt is None:
            continue
        lines.append(f"PROVISIONAL · APEX liquidity sweep {arrow(s)} (intrabar, not confirmed) · {ctx.sym.ticker} "
                     f"{tf_text(ctx.tfSec)} · {level_name(tgt, ctx.tfSec)} {fmt_px(tgt.price, tick)} traded through "
                     f"· live · provisional")
        keys.append((int(AlertClass.PROVISIONAL_SWEEP), s, tgt.key()))
    if not lines:
        return []
    return [AlertEvent(type="alert", id="alert", message="\n".join(lines), freq="once_per_bar",
                       classes=(int(AlertClass.PROVISIONAL_SWEEP),), keys=tuple(keys))]
