"""sutr_signal: M23 Signal Engine (step E14) and M24 Alert Engine (step E16, rewritten for R-106) of SUT-R.

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §12.1-§12.8, §9.5, §6.3 (signal machine), §11.3, §13.6 plots 1, 2,
11, 12, 17, §14, §15 rules 10, 14-16 and the design rulings §20.2 R-5, R-42, R-44, R-47-R-51, R-59; APEX_MATHEMATICS.md
F-27, F-60-F-66; APEX_DOL_SPECIFICATION.md §5.4, §12.1, §12.4; research E16 A.4/A.6 and E17 T6 for the fill
conventions ARCH adopts. Never from apex/APEX_ULTIMATE.pine, its snapshots or indicators/dol_engine.pine
(VALIDATION_PLAN §1.1). The Phase 5 O7 reference (phase5/ref/ref_s15_o7.py, written from the same sources) was read
for its fill-rule choices D1-D9; its arithmetic is re-implemented here bar by bar, not imported.

What this file provides (README "Function signatures")
    M23  init_m23(ctx) -> M23StateX; step_m23(ctx, es, bar, bo) -> M23OutX    (REMOVED by R-106 in the Pine; kept
         here until the integrator switches it off, gap G13)
    M24  init_m24(ctx) -> M24StateX; step_m24(ctx, es, bar, bo) -> M24OutX; live_m24(ctx, es, bar, live) -> [AlertEvent]
The logic itself lives in m23_core(st, SigIn, SigCfg) and m24_core(st, AlertIn): pure functions of plain per-bar
records, so they are testable without the other modules. gather_m23 / gather_m24 build those records from
BarOutputs; every field they read from another module is a plain field of SigIn / AlertIn, so the integrator can
see (and rewire) exactly what M23/M24 consume.

M24 after R-106 (gap G5, 2026-12-18; section 9; notes/r106_alerts.md has every reading and change request)
    Written from ARCH §20.2 R-106 items 5, 6 and 12, R-111, R-122 ... R-141 and VALIDATION_PLAN DEV-57 / DEV-58 only.
    Classes 1-7, the marker and scenario templates, TAG / TESTED_TEXT and the old ALERTCOND are gone; M24 reads no
    M23 output. Classes 8-15: one line each in R-122's exact text, R-123's suffix on every line, R-124's order, the
    scope rules R1 (10 engine bars per key) and R2 (3 of the previous 4 engine bars per class) on the engine flags
    (R-127), class 8 deferring a held change, classes 9-15 dropping (counted, held bit) a held event, R-111's AND with
    stdChart on classes 8-12 and 15, R-139's eight alertconditions, R-138's provisional line. The superseded M24
    readings AI-S14 ... AI-S19, AI-S27 ... AI-S29 and the M24 part of AI-S35 (now: A <= 0 in <d>) no longer apply.

Order inside step E14 (ARCH §4.2 E14):
    1. the open O7 ledger records (marker, mirror, placebo) take every bar since their last update; the records
       that close go to the rings in (exit bar, open order) (R-59 D9);
    2. the live scenario (ARCH §9.5; R-44): INVALIDATED / TARGET / EXPIRED;
    3. the BALANCED pending of the previous bar: E16 A.6 confirmation at t + 1 -> emission (EMIT) or failure (N18);
    4. the checks N0-N14 for the leading side, then persistence (N15, N16, N19) and the mode checks (N17, N18);
    5. FAST: emission at t; BALANCED: PENDING armed at t (frozen T, I, C_t, plan snapshot);
    6. the reason code (plot 17: na on emission, N18 pending, N19 while the leading side's scenario is live, else
       the first failing check for the leading side in ARCH §12.3 order; §13.6, R-47, AI-S30);
    7. the placebo slot (tau mod H == 0; R-48); plots 1, 2, 11, 12, 17.
An emission (step 3 or 5) replaces an opposite live scenario (REPLACED), opens the marker and mirror records,
creates the Scen, joins the marked set (200, FIFO) and stamps the per-side cooldown clock.

Readings (AI-S1 ... AI-S24 were SUT-R's open items; ARCH §20.2 ruled on each, see the README "Design rulings")
    AI-S1  [R-47] QP(s, key) = Q_s,t and N15/N16/N19 pass (and, in BALANCED, N17 passes). FAST emits on every bar
           where QP holds; the marked set makes that the first such bar of the key. BALANCED arms PENDING only on a
           QP rise: QP(s, key) holds now and did not hold for the same (s, key) at the previous engine bar; after a
           failed confirmation the same (s, key) re-arms only once QP has dropped and returned.
    AI-S2  [R-47] BALANCED confirmation at t + 1 (§12.4, F-62): s (C_t+1 - C_t) > 0; BUY high < T and low > I (SELL
           low > T and high < I); Q-Data (N0-N3) and V (N5-N7) re-checked; the tier-A test for the entry bar t + 2 =
           M14Out.tierEntry1 at t + 1 (the entry bar's interval starts at the preceding bar's time_close, §11.3);
           A_c != -1 at t + 1; t + 1 must be bar_index t + 1 and an engine bar. T, I, C_t, S and the plan snapshot
           stay frozen.
    AI-S3  [R-47] M18Out.Ac is the raw consensus sum(q s)/sum(q); MATH F-27's side-relative value is s * Ac; na never
           abstains. In BALANCED, A_c = -1 is checked at the qualifying bar (N17 precedes N18) and again at t + 1.
    AI-S4  [R-47] Cooldown: bar_index t - (last emission bar on that side) >= 6, evaluated at the qualifying bar t.
    AI-S5  [R-47] N0 = not M01Out.warm or Hys-B WARMUP. N1 reads M01Out.stdChart (R-47 makes it an interface;
           sutr_types.M01Out carries it since the rulings follow-up; the M01 provider sets it from the harness flag
           scenario["chart_is_standard"]). N5 =
           M09Out.vState EXPANDED. N6 = shockAge < ceil(H/4) (None = no shock on record passes), or the bar's shock
           flag na (M09OutX.shockValid False; REG VOL-05, ARCH §7.5 "a gate whose input is not VALID evaluates to
           NOT-PASSED"; integration ruling of volatility EC-3). N8: CMR_H na fails.
           N9 for the leading side s: T_s None, T_s.st not in {4, 5, 6, 11} (R-15; M17 decides eligibility), dAtr na
           or outside [0.25, 6]. No leading side: N9 when neither side has a best target, else N10. N12: stop na or b
           outside [0.5, 8]. N13 = tradeState POOR, N14 = MARGINAL. An INCOMPLETE left after N2, N9 and N12 passed
           maps to N2 / N12 / N9 (it cannot occur when M22 follows §11.3). Emission bars carry reason na.
    AI-S6  [R-47] "Range needed for markers": Provisional allowed = cone NORMAL or PROVISIONAL; Full = NORMAL only.
           U0 (pooled, not regime-adjusted) fails N7 in both settings.
    AI-S7  [R-44, R-59] O7: an entry open AT or beyond I or T is an invalid fill (counted, not in the rings); gap
           exits only on bars after the entry bar (touch exits from the entry bar); the target gap is an open at or
           beyond T; time exit at the close of emission bar + H; c = M22's plan cost at the decision bar (D4). Records
           read their bars from history, so a record whose bars include non-engine bars resolves at the next engine
           bar with the same result. Open records are never dropped; an open beyond 64 is counted in capHits.
           Trade.bars = exitBar - emitBar.
    AI-S8  [R-44] Scenario display (§9.5), resolved separately from the ledger: stop touch (a gap counts), one-tick
           target trade-through, stop first when both, EXPIRED at emission + H, REPLACED when the opposite side emits.
           An invalid ledger fill does not end the scenario.
    AI-S9  [R-48] Placebo slots: warm engine bars with tau mod H == 0. Q-Data = warm, standard chart, no GAP/HOLE in
           the horizon, cost model known, Hys-B not WARMUP; permissions V, C-Horizon, no tier-A/B window on the
           decision or entry bar, no tier-A remainder, no registered event in the horizon, and M22's read API
           f_crrP(ctx, es, bar, bo, side, S, D) < 0.05 for the placebo's own side and geometry S = b A, D = a A (ARCH
           §20.2 R-88; NotImplementedError when no provider is registered). Levels not tick-rounded; c = the slot bar's plan cost of that side; geometry =
           the medians (an even count's median is the mean of the two middle values) of the last 30 markers' a/A
           and b/A, emitted at bars <= the slot bar (D7), else 2.0 / 1.9 with defaultGeom = True.
    AI-S10 [R-44] Mirror (F-64): side -s, target = I, stop = T, same c and C; R unit abs(C - T); key = the marker's.
    AI-S11 [R-49] Plots 11-12: while a scenario is LIVE its frozen I and decision-bar CRR'; else the leading side's
           current plan stop and CRR'; else na. Plot 12 is CRR' (its title) also under fixed sizing (AI-S33).
    AI-S12 [R-51] Message and Scen values are the decision bar's frozen snapshot; "Here" is the ledger at emission.
    AI-S13 [R-51] Formatting: format.mintick emulation (nearest tick multiple, ties up, the tick's decimals, NO
           thousands separator); U+2212 minus; ATR 1 decimal; R, CRR', R:R, break-even 2 decimals (half away from
           zero); New York clock, HH:MM of the bar's open time ("BUY state from 14:35", "the 15:20 bar", AI-S34).
    AI-S14 [R-51] Templates for classes 5-16 and the alertcondition() texts are SUT-R's (MSG builders and ALERTCOND);
           every class 1-12 message carries "(not an edge)" and every message its type tag (AI-S28).
    AI-S15 [R-51] Dedupe: one var key per class; events of one class on both sides (8-12) are taken in side order
           +1, -1, each compared with and then stored as the class's last key. Keys: (1|2, s, level key),
           (3|4|6|7, s, emitT), (5, old side, old emitT), (8-12, side, level key), (13|15, 0, bar time),
           (14, subsystems, bar time). VALIDATION_PLAN X-ALERT's "10-bar scope" is a test criterion, not applied here.
    AI-S16 [R-51] Class triggers: 7 = a scenario end by TARGET / INVALIDATED / EXPIRED (not REPLACED: "3, 4 and 6
           cover it"), also when a new marker emits on the same bar; 8 = M17Out.newLead[side] with a best target;
           9 = M06Out.tradedBest[side], keyed by T_side of the previous engine bar; 10-12 see AI-S27.
    AI-S17 [R-51] Toggles gate only the bundled alert(); the 15 alertconditions fire on the deduped flags whatever
           the toggles; classMask (probe) = every deduped class event of the bar; levelKey = the level key of the first
           such class in ALERT_PRIORITY_SUTR order among 1, 2, 8-12. The bundled message joins events with "\\n".
    AI-S18 [R-51] Provisional sweep: needs the "Provisional sweep tag and alert" input and toggle 16; one alert()
           (freq once_per_bar) for both sides; reads M17's displayed targets of the last confirmed bar; writes no
           state. It names a level, so it also carries "(not an edge)".
    AI-S19 [R-51] Under fixed-contract sizing the qualified-state message prints CRR'_fix with the label "CRR′fix".
    AI-S20 M24 lives in this file (task instruction; sutr_engine.PROVIDERS["M24"] points here).
    AI-S21 Out of scope (BUILD_PLAN S15b / M25): the three-way verdict (F-67), the "Here" Wilson interval and CS, the
           tooltip (§12.7), outcome tags and labels. The rings and counters they read are kept.
    AI-S22 [R-47] M23State.sm: PENDING > LIVE > NEUTRAL.
    AI-S23 [R-47] checkBits for the leading side, evaluated completely (not only to the first failure, and the
           persistence and mode groups also when an earlier group fails): "Q" (N0-N3), "V" (N5-N7), "C" (N4, N8,
           N13, N14; False without a leading side), "D" (N9-N12), "P" (N15, N16, N19), "M" (N17, N18).
    AI-S24 [R-47] Arming and confirmation may share a bar (the pending side emits at t + 1, the other side arms).

Readings added with the rulings (each also in the README "Open items" and in this run's archIssues)
    AI-S25 N4 covers the whole tier-A window (POOR part [e - pre, e + 15 min] and the MARGINAL remainder) on the
           decision bar or the entry bar: M14Out.tierDecision / tierEntry1 in {A, A-FOMC} (M14's [e - pre, e + post]
           windows) or tierARemainder. §12.2 C-Cost says "no tier-A window on the decision or entry bar", N4's own
           status example is "FOMC +38 min (A)" (inside the remainder, past +15 min), and ref_s13 maps rung 8 to N4.
           The draft mapped the remainder to N14; §12.3's N14 text names only MARGINAL CRR', events in the horizon and
           tier-B windows. The t + 2 test of AI-S2 uses the same whole-window flag of the entry bar.
    AI-S26 [R-42] "gap risk unknown: no session template" (INCOMPLETE, N2 second text) fails Q-Data as N2. SUT-R reads
           it from M22Out.gapUnknown (an interface of sutr_types since the rulings follow-up), or from a side plan
           with tradeState INCOMPLETE whose tradeReason contains "gap risk unknown" or is the number 2 with a known
           cost model (ref_s13 rung 11).
    AI-S27 [R-5, R-51] Classes 10-12 come from the ONE selected lifecycle event per side (DOL §5.4: destinations 7b-13,
           lowest rank at t-1, unranked last, ties by the smaller key): destination 8 -> class 10 only when ranked at
           t-1 (rankPrev not None), 9 -> 11, 10 -> 12. The draft chose one event per class, which could fire two
           classes for one side on one bar (R-5: "the alert ... use one event").
    AI-S28 Type tags (§7.2, VP-H5, R-51) name no tag per class and no position. SUT-R: the tag token follows
           "(not an edge)" (or the class words for 13-15): 1/2 [L4] (and one tag per message line, as the §12.7
           tooltip lines: [L4], [L2], [R], [L2]), 3/4/6 [L3], 5/7 [L4], 8 [K2·L4], 9-12 [L3], 13 [L1], 14 [L2],
           15 [L3], provisional [L3]. Token format = §7.3 f_tag ("K2·L4", no spaces).
    AI-S29 DOL §12.4: messages of classes 8-12 carry the name, price, distance and DS. Class 8: the new T's name,
           price, s d (ATR) and "DS n (rank)" / "DS —". Classes 9-12: the object left the pool at E3 of this bar, so
           name, price and DS (or "rank r of N" / "unranked") are those shown at the previous engine bar (M24 keeps a
           one-bar snapshot of T± and a name cache of pool keys); the distance is (P - C_t)/A_t. The E2 sentence keeps
           "[provisional]" (R-51).
    AI-S30 Plot 17 follows ARCH §13.6 and R-47 (verifier fix, 2026-12-10): na on emission bars; N18 while BALANCED is
           pending (the arming bar); N19 whenever the leading side's scenario is live, whatever else fails (the state
           is not NEUTRAL, so §12.3's "NEUTRAL reason" does not apply); otherwise the first failing check in §12.3
           order, with N18 "confirmation failed". The writer's draft showed an earlier failure first (typically N15
           for the scenario's own key), which contradicts the ruling the Pine is built to (BUILD_PLAN S14).
           checkBits "M" includes N18 even when an earlier check fails (R-47 "evaluated completely").
    AI-S31 ARCH §3.1 row 23 lists M23's inputs as M01, M09, M13, M16, M17, M18, M20, M22: no M14, although N4 and the
           placebo permission need the event windows. SUT-R reads M14Out (M14 runs at E1, so the read is legal).
    AI-S32 [R-59 D9] Records that close on one engine bar enter the rings in (exit bar, open order); the open order
           is the order of creation (marker before mirror; placebo last on its bar).
    AI-S33 Plot 12 under fixed sizing: R-49 names CRR' and the title is "CRR′ [L2]"; SUT-R plots CRR' (not CRR'_fix).
    AI-S34 "BUY state from 14:35" / "touched at the 15:20 bar" / "confirmed at the 14:35 ET bar close" (§12.7, §14)
           do not say open or close time; SUT-R prints the bar's open time (the platform's bar label) everywhere.
    AI-S35 [R-72] Every float operator of M23 and M24 compares nine-digit rounded operands by default ("tv9");
           scenario "m23_compare" / "m24_compare" = "raw" is the PineTS diagnostic (sutr_engine RAW_COMPARE, DEV-51).
           M23: CMR_H <= 0.10 (N8); 0.25 <= a <= 6 (N9); 0.5 <= b <= 8 (N12); A > 0 (snapshot a, b; placebo); CRR'
           < 0.05 (placebo); s·A_c <= -1 (N17 and the t + 1 re-check); F-62's s·(C_t+1 − C_t) > 0 and the untouched
           box; the O7 and scenario price tests (open at or beyond I or T, low <= I, high >= T + tick, mirrored) and
           S > 0 for net R. Operands are the prices MATH F-63 / ARCH §12.8 name (open vs I, not d·(O − I) vs 0);
           under raw both forms are the same bit for bit. M24: A <= 0 in the distance text. Left raw: the str.tostring /
           format.mintick emulations (fmt_px, fmt_num, fmt_signed: built-ins; their sign test x < 0 could only differ
           for −5e-10 <= x < 0, where the rounded value is 0 and no minus is printed in either mode), the median of
           the placebo geometry (array.median, a built-in sort), and every int / bool / key comparison.

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_signal.py -v
"""
from __future__ import annotations

import bisect
import math
import statistics
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence, Tuple

import numpy as np

import sutr_sessions as SS  # template_of: the M12 template rule with the input override (R-30)
import sutr_types as T
from sutr_types import (NaN, AlertClass, AlertEvent, ConeStatus, CostState, EventListState, EventTier, Key, Liq,
                        LiqState, M23Out, M23State, M24Out, M24State, Mode, Reason, Scen, ScenState, SidePlan,
                        SignalState, Trade, TradeRole, TradeState, TradeStatus, VState, isna)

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
NAME_CACHE = 256                        # M24 name cache of pool keys (AI-S29; R-92)
N = Reason                              # short alias inside this file

CLOSED_STATUSES = frozenset({int(TradeStatus.TARGET), int(TradeStatus.STOP), int(TradeStatus.TIME)})
#: DOL §5.4 aggregate destinations (7b, 8, 9, 10, 11, 12, 13) and the alert class of each selected destination
AGG_DEST = frozenset({7, 8, 9, 10, 11, 12, 13})

# =====================================================================================================================
# 1b. Float comparisons (ARCH §20.2 R-72; MATH §0.3)
# =====================================================================================================================
#: A Pine operator (<, <=, >, >=, ==, !=) on floats compares its operands rounded to nine fractional digits ("tv9",
#: TradingView's rule and the default); "raw" compares the doubles (the PineTS diagnostic of the DEV-51 class (c)
#: re-run, sutr_engine.RAW_COMPARE). Built-ins (ta.*, math.*, array.sort / median, str.tostring) compare raw.
#: Scenario keys: "m23_compare" (M23), "m24_compare" (M24); sutr_visual reads "m25_compare" and sutr_debug
#: "m26_compare" through compare_key / pine_cmp below.
COMPARE_MODES = ("tv9", "raw")
COMPARE_DEFAULT = "tv9"
_OPS: Dict[str, Callable[[float, float], bool]] = {
    "<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def compare_key(ctx: Any, key: str) -> str:
    """The comparison mode a module reads from scenario[key]: "tv9" (default, R-72) or "raw"; anything else raises."""
    v = (getattr(ctx, "scenario", None) or {}).get(key, COMPARE_DEFAULT)
    if v not in COMPARE_MODES:
        raise ValueError(f"scenario[{key!r}] must be one of {COMPARE_MODES}, got {v!r}")
    return str(v)


def m23_compare(ctx: Any) -> str:
    """M23's operator rounding: scenario "m23_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic)."""
    return compare_key(ctx, "m23_compare")


def m24_compare(ctx: Any) -> str:
    """M24's operator rounding: scenario "m24_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic)."""
    return compare_key(ctx, "m24_compare")


def pine_cmp(a: Any, op: str, b: Any, mode: str = COMPARE_DEFAULT) -> bool:
    """A Pine operator `a op b` on floats (MATH §0.3, ARCH §20.2 R-72): False when either operand is na (`!=` too);
    under "tv9" both operands are rounded to nine fractional digits first (sutr_types.round9), under "raw" not.
    Operands are the values the Pine expression compares (an arithmetic operand such as T + tick or 0.10·A is
    computed first, then rounded)."""
    if mode not in COMPARE_MODES:
        raise ValueError(f"comparison mode must be one of {COMPARE_MODES}, got {mode!r}")
    if a is None or b is None:
        return False
    fa, fb = float(a), float(b)
    if fa != fa or fb != fb:
        return False
    if mode == "tv9":
        fa, fb = T.round9(fa), T.round9(fb)
    return bool(_OPS[op](fa, fb))


def stop_hit_open(d: int, px: float, I: float, mode: str = COMPARE_DEFAULT) -> bool:
    """A price at or beyond the stop I (MATH F-63 "an open already beyond I"; BUY px <= I, SELL px >= I)."""
    return pine_cmp(px, "<=", I, mode) if d > 0 else pine_cmp(px, ">=", I, mode)


def target_hit_open(d: int, px: float, Tp: float, mode: str = COMPARE_DEFAULT) -> bool:
    """A price at or beyond the target T (MATH F-63 "an open at or beyond T"; BUY px >= T, SELL px <= T)."""
    return pine_cmp(px, ">=", Tp, mode) if d > 0 else pine_cmp(px, "<=", Tp, mode)


def bar_stop_target(d: int, h: float, l: float, I: float, Tp: float, tick: float,
                    mode: str = COMPARE_DEFAULT) -> Tuple[bool, bool]:
    """(stop touched, target traded through by one tick) on one bar (ARCH §12.8, §9.5; MATH F-63): BUY low <= I and
    high >= T + tick; SELL high >= I and low <= T - tick."""
    if d > 0:
        return pine_cmp(l, "<=", I, mode), pine_cmp(h, ">=", Tp + tick, mode)
    return pine_cmp(h, ">=", I, mode), pine_cmp(l, "<=", Tp - tick, mode)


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
    c: float                 # round-trip cost [price] (M22 at the decision bar, R-59 D4)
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
    seq: int = -1            # open order over the run (R-59 D9 ring order)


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
    nextSeq: int = 0                                  # open-order counter of the O7 records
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
    firstFail: Optional[int] = None                   # first failing check of N0-N14 (None: Q_s,t holds)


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
    stdChart: bool = True                    # M01Out.stdChart (AI-S5)
    integInH: bool = False                   # GAP/HOLE in (t - H, t] [M01]
    costIncomplete: bool = False             # cost model INCOMPLETE (either side's SidePlan.costState) [M22]
    gapUnknown: bool = False                 # no session template: gap risk unknown (R-42, AI-S26) [M22]
    # C - events [M14]
    tierDecision: int = int(EventTier.NONE)
    tierEntry1: int = int(EventTier.NONE)
    tierARemainder: bool = False
    evInH: bool = False
    listState: int = int(EventListState.EMPTY)
    # V [M09, M20]
    vState: int = int(VState.NORMAL)
    shockAge: Optional[int] = None
    shockValid: bool = True          # M09OutX.shockValid (the bar's shock flag is not na); a plain M09Out: True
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
    placeboCrrP: Optional[Callable[[int, float, float], float]] = None   # M22 f_crrP(side, S, D) of this bar (AI-S9)
    cmp: str = COMPARE_DEFAULT               # scenario "m23_compare" (R-72): operator rounding of every M23 site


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


#: the session part of the one level-name table (ARCH §20.2 R-155); "SESS" is the custom session
_SRC_PREFIX = {T.SRC_ASIA: "ASIA", T.SRC_LDN: "LDN", T.SRC_NYAM: "NY AM", T.SRC_NYPM: "NY PM", T.SRC_CUSTOM: "SESS"}
_ROW_PREFIX = {T.SRC_HTF: "HTF ", T.SRC_STF: "STF "}


def level_name(liq: Any) -> str:
    """Target name (ARCH §20.2 R-155, the one name table) from the kind, the display source and the breaker bit, then
    " · EQxN" (DOL §12.1 field 1) and " · approx"; base_name is the table's name alone."""
    if liq is None:
        return "—"
    hl = "H" if liq.side > 0 else "L"
    src, kind, rc = liq.src, liq.kind, int(getattr(liq, "rc", 0))
    if kind in T.ZONE_KINDS:
        base = T.BREAKER_NAMES[kind] if T.has_bit(rc, T.RC_BREAKER) and kind in T.BREAKER_NAMES else T.KIND_NAMES[kind]
        if src == T.SRC_HTF:                                # a zone from the HTF row
            base = "HTF " + base
    elif src == T.SRC_PD:
        base = "PD" + hl
    elif src == T.SRC_PW:
        base = "PW" + hl
    elif src == T.SRC_PM:
        base = "PM" + hl
    elif src in _SRC_PREFIX:
        base = f"{_SRC_PREFIX[src]} {hl}"
    elif src == T.SRC_OR:                                   # the input's text: "OR15 H"
        base = f"OR{max(1, int(liq.tfSec) // 60)} {hl}"
    elif src == T.SRC_RANGE:
        base = f"RANGE {hl}"
    elif src in (T.SRC_HTF, T.SRC_STF, T.SRC_SWING, T.SRC_SWING_INT):
        base = _ROW_PREFIX.get(src, "") + liq_word(liq.side)
    else:
        base = T.KIND_NAMES.get(kind, "LEVEL")
    if getattr(liq, "eqCount", 0) > 0:
        base += f" · EQx{liq.eqCount + 1}"
    if T.has_bit(rc, T.RC_APPROX):
        base += " · approx"
    return base


def key_name(key: Key) -> str:
    """Name of a level known only by its key (no cached name): the kind (AI-S29 fallback)."""
    return T.KIND_NAMES.get(int(key[0]), "LEVEL")


def _tick_decimals(tick: float) -> int:
    s = f"{tick:.10f}".rstrip("0")
    return len(s.split(".")[1]) if "." in s else 0


def fmt_px(x: float, tick: float) -> str:
    """str.tostring(x, format.mintick): nearest tick multiple, ties up, with the tick's decimals (trailing zeros),
    no thousands separator, U+2212 minus (R-51)."""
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
    """Clock time of a bar open in America/New_York (AI-S13, AI-S34)."""
    if t_ms is None:
        return "n/a"
    dt = datetime.fromtimestamp(int(t_ms) / 1000.0, ET)
    return dt.strftime("%H:%M")


def side_word(s: int) -> str:
    return "BUY" if s > 0 else "SELL"


def arrow(s: int) -> str:
    return "▲" if s > 0 else "▼"


def ds_text(ds: Optional[int]) -> str:
    """DOL §12.1 field 5: "DS 74 (rank)"; "DS —" while the ring holds < 100 values."""
    return "DS —" if ds is None else f"DS {int(ds)} (rank)"


# =====================================================================================================================
# 5. Checks N0-N14 (ARCH §12.2, §12.3; MATH F-60)
# =====================================================================================================================

def cone_ok(status: int, full_range: bool) -> bool:
    """V: cone status NORMAL or PROVISIONAL (default), NORMAL only under "Range needed for markers" = Full (AI-S6)."""
    if status == int(ConeStatus.NORMAL):
        return True
    return status == int(ConeStatus.PROVISIONAL) and not full_range


def n0_text(bar_index: int, slot_warm_min: Optional[int]) -> str:
    """N0's counter text (ARCH §12.3 N0; §20.2 R-74: composed by M23 from M01's bar counter and M09's slot counter):
    "warming up {bar_index}/513" while bar_index < 513, else "volatility slots {k}/5 sessions" with k = M09Out.
    slotWarmMin (the min sessions over the slots of the last 500 bars). A chart without slot data (> 1h, k None)
    keeps the bar counter at 513/513."""
    i = int(bar_index)
    if i < T.WARMUP_BARS or slot_warm_min is None:
        return f"warming up {min(i, T.WARMUP_BARS)}/{T.WARMUP_BARS}"
    return f"volatility slots {min(int(slot_warm_min), T.SLOT_WARM_SESSIONS)}/{T.SLOT_WARM_SESSIONS} sessions"


def q_data_fails(x: SigIn) -> List[int]:
    out = []
    if not x.warm or int(x.vState) == int(VState.WARMUP):
        out.append(int(N.N0_WARMUP))
    if not x.stdChart:
        out.append(int(N.N1_NONSTANDARD))
    if x.costIncomplete or x.gapUnknown:
        out.append(int(N.N2_COSTS_UNKNOWN))
    if x.integInH:
        out.append(int(N.N3_DATA_GAP))
    return out


def v_fails(x: SigIn, H: int, full_range: bool) -> List[int]:
    out = []
    if int(x.vState) == int(VState.EXPANDED):
        out.append(int(N.N5_VOL_EXPANDED))
    if (not x.shockValid) or (x.shockAge is not None and x.shockAge < T.ceil_int(H / 4)):
        out.append(int(N.N6_SHOCK))
    if not cone_ok(int(x.coneStatus), full_range):
        out.append(int(N.N7_NO_RANGE))
    return out


def horizon_fails(x: SigIn, mode: str = COMPARE_DEFAULT) -> List[int]:
    """C-Horizon: CMR_H <= 0.10 (R-72 operator; na fails)."""
    return [] if pine_cmp(x.cmrH, "<=", T.CMR_H_MAX, mode) else [int(N.N8_H_TOO_SHORT)]


def tier_a(x: SigIn) -> bool:
    """A tier-A window (POOR part or remainder) on the decision bar or the entry bar (AI-S25)."""
    return int(x.tierDecision) in TIER_A or int(x.tierEntry1) in TIER_A or bool(x.tierARemainder)


def event_fails(x: SigIn) -> List[int]:
    return [int(N.N4_EVENT_A)] if tier_a(x) else []


def draw_fails(x: SigIn, s: int, mode: str = COMPARE_DEFAULT) -> List[int]:
    """D: N9 (0.25 <= a <= 6), N11, N12 (0.5 <= b <= 8); the band edges are R-72 operators."""
    if s == 0:
        none = x.best.get(1) is None and x.best.get(-1) is None
        return [int(N.N9_NO_TARGET) if none else int(N.N10_NO_LEAD)]
    out = []
    tgt, a = x.best.get(s), x.dAtr.get(s, NaN)
    if (tgt is None or int(tgt.st) not in T.LIVE_TARGET_STATES or isna(a)
            or not (pine_cmp(A_BAND[0], "<=", a, mode) and pine_cmp(a, "<=", A_BAND[1], mode))):
        out.append(int(N.N9_NO_TARGET))
    if not x.approaching.get(s, False):
        out.append(int(N.N11_NOT_APPROACHING))
    pl = x.plan[s]
    if isna(pl.stop) or isna(pl.b) or not (pine_cmp(B_BAND[0], "<=", pl.b, mode)
                                           and pine_cmp(pl.b, "<=", B_BAND[1], mode)):
        out.append(int(N.N12_NO_STOP))
    return out


def cost_fails(x: SigIn, s: int) -> List[int]:
    if s == 0:
        return []
    pl = x.plan[s]
    ts = int(pl.tradeState)
    if ts == int(TradeState.POOR):
        return [int(N.N13_COST_POOR)]
    if ts == int(TradeState.MARGINAL):
        return [int(N.N14_COST_MARGINAL)]
    if ts == int(TradeState.INCOMPLETE):       # AI-S5: only reachable when M22 departs from §11.3's ladder
        if x.costIncomplete or x.gapUnknown:
            return [int(N.N2_COSTS_UNKNOWN)]
        return [int(N.N12_NO_STOP) if isna(pl.stop) else int(N.N9_NO_TARGET)]
    return []


def eval_checks(x: SigIn, s: int, H: int, full_range: bool,
                mode: str = COMPARE_DEFAULT) -> Tuple[Optional[int], Dict[str, bool]]:
    """The first failing check of N0-N14 for side s in §12.3 order (None if all pass), and the per-group results."""
    q, ev, v, hz = q_data_fails(x), event_fails(x), v_fails(x, H, full_range), horizon_fails(x, mode)
    d, c = draw_fails(x, s, mode), cost_fails(x, s)
    fails = sorted(q + ev + v + hz + d + c)
    bits = {"Q": not q, "V": not v, "C": s != 0 and not (ev or hz or c), "D": not d}
    return (fails[0] if fails else None), bits


# =====================================================================================================================
# 6. O7 records and the scenario display, bar by bar (ARCH §12.8, §9.5; MATH F-63; R-44)
# =====================================================================================================================

def _close_trade(tr: TradeX, status: TradeStatus, px: float, b: int, *, tie: bool = False, gap: bool = False,
                 mode: str = COMPARE_DEFAULT) -> None:
    tr.status, tr.exit, tr.exitBar, tr.tie, tr.gap = int(status), float(px), int(b), tie, gap
    tr.bars = int(b) - int(tr.emitBar)
    g = tr.side * (tr.exit - tr.entry)
    tr.netR = (g - tr.c) / tr.S if pine_cmp(tr.S, ">", 0.0, mode) else NaN        # R-72: S > 0 is an operator


def advance_trade(tr: TradeX, cfg: SigCfg, i: int) -> bool:
    """Apply bars tr.upto + 1 .. i to one O7 record. True when it closed (or was an invalid fill). Every price test
    is an R-72 operator on the prices MATH F-63 names (open vs I / T, low vs I, high vs T + tick; mirrored for SELL).
    Under "raw" these equal ref_s15_o7 D1's d·(O − I) <= 0 / d·(T − O) <= 0 bit for bit (the sign of a difference
    of two finite doubles is the sign of their comparison)."""
    d, tick, md = tr.side, cfg.tick, cfg.cmp
    last = tr.emitBar + tr.H
    o, h, l, cl = cfg.open, cfg.high, cfg.low, cfg.close
    while tr.upto < i:
        b = tr.upto + 1
        tr.upto = b
        if tr.status == int(TradeStatus.WAIT_FILL):
            en = float(o[b])
            tr.entry, tr.entryBar = en, b
            if stop_hit_open(d, en, tr.I, md) or target_hit_open(d, en, tr.T, md):   # AI-S7: at or beyond -> invalid
                tr.status, tr.exitBar = int(TradeStatus.INVALID_FILL), b
                return True
            tr.status = int(TradeStatus.OPEN)
        else:                                                          # gaps only after the entry bar
            ob = float(o[b])
            if stop_hit_open(d, ob, tr.I, md):
                _close_trade(tr, TradeStatus.STOP, ob, b, gap=True, mode=md)
                return True
            if target_hit_open(d, ob, tr.T, md):
                _close_trade(tr, TradeStatus.TARGET, ob, b, gap=True, mode=md)
                return True
        stop, tgt = bar_stop_target(d, float(h[b]), float(l[b]), tr.I, tr.T, tick, md)
        if stop:                                                       # stop first when both on one bar
            _close_trade(tr, TradeStatus.STOP, tr.I, b, tie=tgt, mode=md)
            return True
        if tgt:
            _close_trade(tr, TradeStatus.TARGET, tr.T, b, mode=md)
            return True
        if b >= last:
            _close_trade(tr, TradeStatus.TIME, float(cl[b]), b, mode=md)
            return True
    return False


def advance_scen(sc: ScenX, cfg: SigCfg, i: int) -> None:
    """Scenario display (ARCH §9.5; R-44): stop touch (a gap counts) -> INVALIDATED; one-tick trade-through ->
    TARGET; both on one bar -> INVALIDATED; emission + H with neither -> EXPIRED. The price tests are R-72
    operators (cfg.cmp)."""
    d, tick = sc.side, cfg.tick
    last = sc.emitBar + sc.H
    while sc.upto < i and sc.state == int(ScenState.LIVE):
        b = sc.upto + 1
        sc.upto = b
        hb, lb = float(cfg.high[b]), float(cfg.low[b])
        stop, tgt = bar_stop_target(d, hb, lb, sc.I, sc.T, tick, cfg.cmp)
        if stop:
            sc.state = int(ScenState.INVALIDATED)
        elif tgt:
            sc.state = int(ScenState.TARGET)
        elif b >= last:
            sc.state = int(ScenState.EXPIRED)
        if sc.state != int(ScenState.LIVE):
            sc.endBar = b


def confirm(p: Pending, x: SigIn, cfg: SigCfg) -> Tuple[bool, str]:
    """E16 A.6 at t + 1 (ARCH §12.4; MATH F-62; AI-S2, AI-S25). Returns (confirmed, why not)."""
    sn = p.snap
    s, md = sn.side, cfg.cmp
    if x.i != sn.decBar + 1:
        return False, "next bar not an engine bar"
    if not pine_cmp(s * (x.close - sn.C), ">", 0.0, md):              # F-62 s·(C_t+1 − C_t) > 0 (R-72 operator)
        return False, "close not beyond C_t"
    if s > 0:
        untouched = pine_cmp(x.high, "<", sn.T, md) and pine_cmp(x.low, ">", sn.I, md)
    else:
        untouched = pine_cmp(x.low, ">", sn.T, md) and pine_cmp(x.high, "<", sn.I, md)
    if not untouched:
        return False, "T or I touched"
    if q_data_fails(x) or v_fails(x, cfg.H, cfg.fullRange):
        return False, "Q or V check"
    if int(x.tierEntry1) in TIER_A:
        return False, "tier-A window on the entry bar t + 2"
    if pine_cmp(s * x.Ac, "<=", -1.0, md):                             # A_c = −1 side-relative (AI-S3); na never
        return False, "HTF fully opposed"
    return True, ""


# =====================================================================================================================
# 7. M23 core
# =====================================================================================================================

def snapshot(x: SigIn, s: int, cfg: SigCfg) -> Snap:
    """Freeze the plan of side s at the decision bar (AI-S12)."""
    tgt, pl = x.best[s], x.plan[s]
    Tp, I, C, A = float(tgt.price), float(pl.stop), float(x.close), float(x.atr)
    a_ok = pine_cmp(A, ">", 0.0, cfg.cmp)                             # R-72: A > 0 is an operator
    return Snap(side=s, key=tgt.key(), T=Tp, I=I, C=C, A=A, decBar=x.i, decT=x.time,
                name=level_name(tgt), a=abs(Tp - C) / A if a_ok else NaN,
                b=abs(C - I) / A if a_ok else NaN, c=float(pl.c), S=abs(C - I), crrP=float(pl.crrP),
                crrPfix=float(pl.crrPfix), costState=int(pl.costState), rrG=float(pl.rrG), rrN=float(pl.rrN),
                be=float(pl.be), tradeState=int(pl.tradeState), rangeQ10=float(x.rangeQ10),
                rangeQ90=float(x.rangeQ90), coneStatus=int(x.coneStatus), listState=int(x.listState),
                evInH=bool(x.evInH), H=cfg.H, mode=cfg.mode, fixed=cfg.fixed)


def _open(st: M23StateX, out: M23OutX, tr: TradeX) -> None:
    if len(st.openTrades) >= T.LEDGER_OPEN_MAX:
        st.capHits += 1                                   # AI-S7: never dropped, counted
    tr.seq = st.nextSeq
    st.nextSeq += 1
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
    """Causal placebo slot (ARCH §12.8; MATH F-65; R-48; AI-S9)."""
    if not x.warm or x.tau % cfg.H != 0:
        return
    out.placeboSlot = True
    st.placeboSlots += 1
    s = placebo_side(x.tau)
    a, b, dflt = placebo_geometry(st.markerGeom)
    A, C = float(x.atr), float(x.close)
    c = float(x.plan[s].c)
    md = cfg.cmp
    ok = (not q_data_fails(x) and not v_fails(x, cfg.H, cfg.fullRange) and not horizon_fails(x, md)
          and int(x.tierDecision) == int(EventTier.NONE) and int(x.tierEntry1) == int(EventTier.NONE)
          and not x.tierARemainder and not x.evInH and pine_cmp(A, ">", 0.0, md) and not isna(c))
    S = b * A if ok else NaN
    if ok:
        if cfg.placeboCrrP is None:
            raise NotImplementedError("M23 placebo permission needs CRR' for the placebo geometry: the M22 read API "
                                      "f_crrP(ctx, es, bar, bo, side, S, D) (sutr_engine.PROVIDERS M22; ARCH §20.2 "
                                      "R-48, R-88)")
        crr = cfg.placeboCrrP(s, S, a * A)          # R-88: the placebo's own geometry S = b A, D = a A
        ok = pine_cmp(crr, "<", CRR_OK, md)         # §11.3 item 6: CRR' < 0.05 (R-72 operator; na fails)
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
    bal = cfg.mode != int(Mode.FAST)                      # LOCK differs from BALANCED in the shown-target hold only (R-169)
    # 1. ledger records; the closed ones enter the rings in (exit bar, open order) (R-59 D9)
    keep: List[Trade] = []
    done: List[TradeX] = []
    for tr in st.openTrades:
        (done if advance_trade(tr, cfg, i) else keep).append(tr)
    st.openTrades[:] = keep
    for tr in sorted(done, key=lambda r: (int(r.exitBar), int(r.seq))):
        out.closed.append(tr)
        if tr.status == int(TradeStatus.INVALID_FILL):
            st.invalidFills += 1
            st.invalidByRole[tr.role] = st.invalidByRole.get(tr.role, 0) + 1
        else:
            st.closed[int(tr.role)].append(tr)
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
    # 4. checks for the leading side; persistence and mode predicates evaluated completely (AI-S23)
    s = int(x.leadSide)
    out.leadSide = s
    first, bits = eval_checks(x, s, cfg.H, cfg.fullRange, cfg.cmp)
    out.firstFail = first
    qual = first is None
    out.qualifying = {1: qual and s == 1, -1: qual and s == -1}
    tgt = x.best.get(s) if s != 0 else None
    key = tgt.key() if tgt is not None else None
    live = st.scen is not None and st.scen.state == int(ScenState.LIVE)
    p_marked = key is not None and (s, key) in st.marked
    last = st.lastMarkerBar.get(s) if s != 0 else None
    p_cool = last is not None and i - last < T.COOLDOWN_BARS
    p_live = s != 0 and live and st.scen.side == s
    m_htf = bal and s != 0 and pine_cmp(s * x.Ac, "<=", -1.0, cfg.cmp)     # N17 (R-72 operator; na never)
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
    # 6. reason code (plot 17; ARCH §13.6 and R-47: na on emission bars, N18 while pending, N19 while the leading
    #    side's scenario is live; otherwise the first failing check in §12.3 order; AI-S30)
    n18 = bal and (out.armed or failed_side == s or (qp and not transition))      # s != 0 is implied
    if out.markEvt != 0:
        reason = None
    elif out.armed:
        reason = int(N.N18_CONFIRMING)
        out.n18 = "confirming"
    elif p_live:
        reason = int(N.N19_SCENARIO_LIVE)
    elif first is not None:
        reason = first
    elif p_marked:
        reason = int(N.N15_LEVEL_MARKED)
    elif p_cool:
        reason = int(N.N16_COOLDOWN)
    elif m_htf:
        reason = int(N.N17_HTF_OPPOSED)
    elif n18:
        reason = int(N.N18_CONFIRMING)
        out.n18 = "failed"
    else:                                                   # pragma: no cover - every path above is exhaustive
        raise AssertionError(f"M23: no reason code and no emission at bar {i}")
    out.reasonCode = reason
    bits["P"] = not (p_marked or p_cool or p_live)
    bits["M"] = not (m_htf or n18)                          # evaluated completely (R-47), not only past N0-N17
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
    """N1 reads M01Out.stdChart (ARCH §20.2 R-47; an interface of sutr_types since the rulings follow-up)."""
    return bool(m01.stdChart)


def gap_unknown(m22: Any) -> bool:
    """R-42 "gap risk unknown: no session template" (AI-S26): M22Out.gapUnknown, or (the same fact read from the
    side plans) a plan with tradeState INCOMPLETE whose reason is that text with a known cost model."""
    if bool(getattr(m22, "gapUnknown", False)):
        return True
    for pl in m22.plan.values():
        if int(pl.tradeState) != int(TradeState.INCOMPLETE) or int(pl.costState) == int(CostState.INCOMPLETE):
            continue
        r = pl.tradeReason
        if (isinstance(r, str) and "gap risk unknown" in r) or (isinstance(r, (int, np.integer)) and int(r) == 2):
            return True
    return False


def _need(bo: T.BarOutputs, slots: Sequence[str], who: str) -> None:
    missing = [k for k in slots if getattr(bo, k) is None]
    if missing:
        raise RuntimeError(f"{who} at bar {bo.i} needs this bar's outputs of {missing}; they did not run")


def gather_m23(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> SigIn:
    """Build the M23 input record from In(t) (ARCH §3.1 row 23 inputs M01, M09, M17, M18, M20, M22, plus M14 for N4
    and the placebo, AI-S31)."""
    _need(bo, ("m01", "m02", "m09", "m14", "m17", "m18", "m20", "m22"), "M23 step_m23")
    m01, m09, m14, m17, m20, m22 = bo.m01, bo.m09, bo.m14, bo.m17, bo.m20, bo.m22
    plan = m22.plan
    return SigIn(
        i=bar.i, time=bar.time, tau=bar.tau, open=bar.open, high=bar.high, low=bar.low, close=bar.close,
        atr=float(bo.m02.atr14), warm=bool(m01.warm), stdChart=_std_chart(ctx, m01), integInH=bool(m01.integInH),
        costIncomplete=any(int(plan[k].costState) == int(CostState.INCOMPLETE) for k in (1, -1)),
        gapUnknown=gap_unknown(m22),
        tierDecision=int(m14.tierDecision), tierEntry1=int(m14.tierEntry1), tierARemainder=bool(m14.tierARemainder),
        evInH=bool(m14.evInH), listState=int(m14.listState), vState=int(m09.vState), shockAge=m09.shockAge,
        shockValid=bool(getattr(m09, "shockValid", True)), coneStatus=int(m20.coneStatus),
        rangeQ10=float(m20.rangeQ10), rangeQ90=float(m20.rangeQ90),
        cmrH=float(m22.cmrH), leadSide=int(m17.leadSide), best={1: m17.bestUp, -1: m17.bestDn},
        dAtr={1: float(m17.dAtrUp), -1: float(m17.dAtrDn)},
        approaching={1: bool(m17.approachingUp), -1: bool(m17.approachingDn)}, plan=plan, Ac=float(bo.m18.Ac))


def cfg_m23(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> SigCfg:
    inp = ctx.inputs

    def crr(side: int, S: float, D: float) -> float:
        return float(ctx.api("M22", "f_crrP")(ctx, es, bar, bo, side, S, D))

    return SigCfg(H=ctx.H, mode=int(ctx.mode), tick=float(ctx.sym.mintick), open=ctx.open, high=ctx.high,
                  low=ctx.low, close=ctx.close, time=ctx.time, fullRange=(inp.rangeNeeded == RANGE_FULL),
                  fixed=(inp.sizing == SIZING_FIXED), tfSec=ctx.tfSec, placeboCrrP=crr, cmp=m23_compare(ctx))


def init_m23(ctx: T.RunContext) -> M23StateX:
    m23_compare(ctx)                                      # validates scenario "m23_compare" before bar 0
    return M23StateX()


def step_m23(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> M23OutX:
    return m23_core(es.m23, gather_m23(ctx, es, bar, bo), cfg_m23(ctx, es, bar, bo))


# =====================================================================================================================
# 9. M24 Alert Engine after R-106 (ARCH §20.2 R-106 items 6 and 12, R-111, R-122 ... R-141; §14 note; VALIDATION_PLAN
#    DEV-57, DEV-58, X-ALERT, X-DOL). Classes 8-15 and the opt-in provisional sweep; classes 1-7 are REMOVED by R-106.
# =====================================================================================================================

CLASSES: Tuple[int, ...] = (8, 9, 10, 11, 12, 13, 14, 15)
STD_GATED = frozenset({8, 9, 10, 11, 12, 15})          # R-111: ANDed with stdChart at output; 13 and 14 keep their rules
R1_SCOPE = 10                                          # DEV-58 (R1): a fired key does not fire on the next 10 engine bars
R2_WINDOW, R2_MAX = 4, 3                               # DEV-58 (R2): fired on >= 3 of the previous 4 engine bars -> held
ALERT_DEFAULT_R106 = frozenset({9})                    # R-106 item 6: class 9 ON; 8 OFF (EP-5, amended 2026-12-18); rest OFF
#: class 9 under the superseded R-106 item 6 rule (scenario "m17_hold" = "r19"): destinations that leave the live
#: states -> the detail words of the line. Under R-142/R-144 the reach is M17's own step 1 and the words are REACH_WORDS.
REACH_DEST: Dict[int, str] = {int(LiqState.SWEPT): "traded through [L3]", int(LiqState.REJECTED): "traded through [L3]",
                              int(LiqState.CONSUMED): "filled to its midpoint [L3]"}
#: R-153: what the one hit rule of R-144 found, by "is the reached target a zone" (FVG, OB, breaker): a gap is entered, a
#: point level is traded through. The rule that decides a reach is the same for both.
REACH_WORDS: Dict[bool, str] = {False: "traded through", True: "zone entered"}
#: classes 10-12 from M06's selected event per side (R-5, R-51, R-106 item 6): destination -> class
LIFE_CLASS: Dict[int, int] = {int(LiqState.REJECTED): 10, int(LiqState.RECLAIMED): 11, int(LiqState.ACCEPTED): 12}
#: R-122 words of classes 10-12: (name, ▲ detail, ▼ detail)
LIFE_WORDS: Dict[int, Tuple[str, str, str]] = {
    10: ("liquidity sweep", "traded above and closed back below [L3]", "traded below and closed back above [L3]"),
    11: ("reclaim", "closed back below after closing above [L3]", "closed back above after closing below [L3]"),
    12: ("accepted beyond", "3 closes above [L3]", "3 closes below [L3]")}
NOT_SIGNAL = "not a trade signal"
EVENT_AHEAD_MS = 30 * 60 * 1000                         # R-85: max(30 min, chart TF)
# R-106 item 12: six subsystems in R-73's slot order, R-73's codes
DQ_J: Tuple[str, ...] = ("price", "volatility", "chart type", "events", "volume", "feed")
DQ_OK, DQ_DEG, DQ_BLK, DQ_WARM = 0, 1, 2, 3
DQ_RANK = {DQ_OK: 0, DQ_DEG: 1, DQ_WARM: 2, DQ_BLK: 3}  # BLOCKED > WARMING > DEGRADED > OK (built constants 13 > 12 > 11)
WARM_BARS, WV_FROM, SLOT_WARM = 513, 99, 5             # R-106 item 12; R-126 (n = bar_index)
#: class 14 <what> (R-122, R-130): the only moves item 12's states allow
CLASS14_WHAT: Dict[int, str] = {2: "non-standard chart type", 3: "no current event list", 4: "no volume data"}
#: the eight alertcondition() titles and constant messages, exactly (R-139)
ALERTCOND: Dict[int, Tuple[str, str]] = {
    8: ("APEX DOL new target", 'APEX DOL new target · {{ticker}} {{interval}} · side {{plot("DOL side −1/0/+1 '
                               '[K2·L4]")}} (1 above, -1 below) · price {{plot("DOL price [L1]")}} [L1] · not a trade '
                               'signal'),
    9: ("APEX DOL target reached", "APEX DOL target reached · {{ticker}} {{interval}} · the target shown on the previous "
                                   "bar was traded through (a zone: entered) by one tick [L3] · not a trade "
                                   "signal"),
    10: ("APEX liquidity sweep", "APEX liquidity sweep · {{ticker}} {{interval}} · a nearby level was traded through "
                                 "and the bar closed back [L3] · not a trade signal"),
    11: ("APEX reclaim", "APEX reclaim · {{ticker}} {{interval}} · price closed back across a level it had closed "
                         "beyond [L3] · not a trade signal"),
    12: ("APEX accepted beyond", "APEX accepted beyond · {{ticker}} {{interval}} · 3 closes beyond a level [L3] · "
                                 "not a trade signal"),
    13: ("APEX tier-A event ahead", "APEX tier-A event ahead · {{ticker}} {{interval}} · a tier-A event from your list "
                                    "is due soon [L1] · not a trade signal"),
    14: ("APEX data quality warning", "APEX data quality warning · {{ticker}} {{interval}} · a data source became "
                                      "unavailable [L1] · not a trade signal"),
    15: ("APEX new iFVG", "APEX new iFVG · {{ticker}} {{interval}} · a gap was closed through and flipped [L3] · "
                          "not a trade signal"),
}


# ---- formatting parts of R-122 ---------------------------------------------------------------------------------------
def tf_r122(tf_sec: int) -> str:
    """R-122 <tf> from timeframe.multiplier: seconds "<m>s"; minutes "<m/60>h" when m % 60 = 0 else "<m>m"; "<m>D",
    "<m>W", "<m>M" (1M = 2,628,003 s, sutr_types.tf_seconds)."""
    s = int(tf_sec)
    if s >= 2_628_003 and s % 2_628_003 == 0:
        return f"{s // 2_628_003}M"
    if s < 60 or s % 60:
        return f"{s}s"
    if s < 86_400:
        m = s // 60
        return f"{m // 60}h" if m % 60 == 0 else f"{m}m"
    if s % 604_800 == 0:
        return f"{s // 604_800}W"
    return f"{s // 86_400}D"


#: R-169: the "formed" date is the trading date: hours added before the New York date is taken, by session template
#: (sutr_sessions.template_of; None = the symbol has no template). An unknown template is an error, never "no shift".
#: Crypto dates are UTC dates.
DATE_SHIFT_H: Dict[Optional[str], int] = {"CME": 6, "FX": 7, "CRYPTO": 0, "EQUITY": 0, None: 0}


def fmt_date(t_ms: Optional[int], sess_tpl: Optional[str]) -> str:
    """R-122 <date> with R-169's shift: str.format_time(formT + shift, "yyyy-MM-dd", "America/New_York")."""
    if t_ms is None:
        return "n/a"
    return datetime.fromtimestamp(int(t_ms) / 1000.0 + DATE_SHIFT_H[sess_tpl] * 3600, timezone.utc if sess_tpl == "CRYPTO" else ET).strftime("%Y-%m-%d")


def fmt_clock(t_ms: int) -> str:
    """R-122 <clock>: "yyyy-MM-dd HH:mm", New York."""
    return datetime.fromtimestamp(int(t_ms) / 1000.0, ET).strftime("%Y-%m-%d %H:%M")


def base_name(liq: Any) -> str:
    """R-122 <name> = f_levelName(kind, src, brk): SUT-R's level_name without the " · EQxN" / " · approx" suffixes
    (they are not functions of kind, src and brk)."""
    return level_name(liq).split(" · ")[0]


def liq_word(g: int) -> str:
    """R-134: BSL for ▲, SSL for ▼ on every level line, zones included."""
    return "BSL" if g > 0 else "SSL"


def dist_text(px: float, close: float, atr: float, mode: str = COMPARE_DEFAULT) -> Optional[str]:
    """R-122 <d> = str.tostring(math.abs(P − close) / A, "0.0"); None when A is na (Pine x / 0 is na too: A <= 0 is the
    one float operator here, R-72)."""
    if isna(px) or isna(close) or isna(atr) or pine_cmp(atr, "<=", 0.0, mode):
        return None
    return fmt_num(abs(px - close) / atr, 1)


# ---- R-106 item 12 data-quality subsystems ---------------------------------------------------------------------------
def dq_slots_r106(bo: Any) -> Tuple[int, ...]:
    """The six slot states (R-106 item 12) from M01's subsystem states, M09's vState and M01.stdChart. Same rule as
    sutr_engine.dq_slots (written here from item 12 so M24 does not import the engine)."""
    m01 = getattr(bo, "m01", None)
    dq = dict(getattr(m01, "dq", {}) or {})
    m09 = getattr(bo, "m09", None)
    warm_v = int(dq.get("volatility", 0)) == DQ_WARM or (m09 is not None and T.vstate_code(m09.vState) == -1)
    std = True if m01 is None else bool(getattr(m01, "stdChart", True))
    return (int(dq.get("price", 0)), DQ_WARM if warm_v else DQ_OK, DQ_OK if std else DQ_BLK, int(dq.get("events", 0)),
            int(dq.get("volume", 0)), DQ_OK)


def dq_worst(slots: Sequence[int], with_feed: bool = False) -> Optional[int]:
    """Index j of the worst subsystem (R-106 item 12): BLOCKED > WARMING > DEGRADED > OK; ties to the lowest j, except
    among DEGRADED, where the highest j wins. None when all are OK. The alert suffix never reads the feed."""
    best: Optional[int] = None
    for j, c in enumerate(slots):
        if j == 5 and not with_feed:
            continue
        r = DQ_RANK.get(int(c), 0)
        if r == 0:
            continue
        if best is None or r > DQ_RANK[int(slots[best])] or (r == DQ_RANK[DQ_DEG] and r == DQ_RANK[int(slots[best])]):
            best = j
    return best


def dq_words(j: int, code: int, bar_index: int, slot_min: Optional[int]) -> str:
    """The chip's words of subsystem j in state `code` (R-106 item 12 as amended by R-111; R-126 counters)."""
    if j == 1:
        if bar_index < WARM_BARS:
            return f"○ warming {int(bar_index)}/{WARM_BARS} [L1]"
        if slot_min is not None and min(int(slot_min), SLOT_WARM) < SLOT_WARM:
            return f"○ volatility slots {min(int(slot_min), SLOT_WARM)}/{SLOT_WARM} sessions [L1]"
        return "○ volatility warming [L1]"
    if j == 2:
        return "● non-standard chart: DOL off [L1]"
    if j == 3:
        return "◐ event risk unknown [L1]"
    if j == 4:
        return f"○ volume warming {int(bar_index)}/{WV_FROM} [L1]" if code == DQ_WARM else "◐ volume unavailable [L1]"
    if j == 5:
        return "◐ no new candle: market closed or data late [L1]"
    return ""                                          # price: OK on every engine bar (item 12), so no words exist


def dq_suffix_r123(slots: Sequence[int], bar_index: int, slot_min: Optional[int]) -> str:
    """R-123: " · <worst words>" when the worst subsystem (feed excluded) is not OK, else ""."""
    j = dq_worst(slots)
    if j is None:
        return ""
    w = dq_words(j, int(slots[j]), bar_index, slot_min)
    return f" · {w}" if w else ""


def select_life_event(events: Sequence[Any], side: int) -> Optional[Any]:
    """DOL §5.4 / R-5: of the side's events with destination 7b-13, the lowest rank at t-1; unranked last; ties by
    the smaller key (kind, keyTk, formT). None when there is no candidate."""
    c = [e for e in events if int(e.side) == side and int(e.toSt) in AGG_DEST]
    if not c:
        return None
    return min(c, key=lambda e: (e.rankPrev is None, e.rankPrev if e.rankPrev is not None else 0, tuple(e.key)))


def reach_event(prev_side: int, prev_key: Optional[Key], events: Sequence[Any]) -> Optional[Any]:
    """Class 9's raw event (R-106 item 6, R-125, DEV-57): the LifeEvent of the shown target of the previous engine bar
    (side σ(t−1), its key) whose destination leaves the live states: 7 (L7), 8 (L6) or 12 (Z3). A Z4 crop (11) is not
    reached. Shared with M25's "Reached ✓ [L1]", so the label and the event fall on the same bar. SUPERSEDED by R-144:
    read only while M17OutX.hold is None (scenario "m17_hold" = "r19")."""
    if prev_key is None or prev_side == 0:
        return None
    for e in events:
        if int(e.side) == int(prev_side) and tuple(e.key) == tuple(prev_key) and int(e.toSt) in REACH_DEST:
            return e
    return None


# ---- the eight line templates (R-122) and the provisional sweep (R-138) -----------------------------------------------
def msg_new_target(g: int, sym: str, tf: str, px: str, name: str, date: str, d: Optional[str]) -> str:
    head = f"APEX DOL {arrow(g)} new target · {sym} {tf} · {liq_word(g)} {px} · {name} formed {date}"
    return f"{head} [L1] · {NOT_SIGNAL}" if d is None else f"{head} · {d} ATR [L2] · {NOT_SIGNAL}"


def is_zone_key(key: Key) -> bool:
    """R-153: the kind of a key is a zone that is entered (FVG, OB, breaker); an opening gap follows the point rules."""
    return int(key[0]) in T.LIFE_ZONE_KINDS


def msg_reached(g: int, sym: str, tf: str, px: str, name: str, date: str, zone: bool, dest: Optional[int] = None) -> str:
    """Class 9 (R-122, R-144, R-153). `dest` only under the superseded R-19 option."""
    what = f"{REACH_WORDS[bool(zone)]} [L3]" if dest is None else REACH_DEST[int(dest)]
    return (f"APEX DOL {arrow(g)} target reached · {sym} {tf} · {liq_word(g)} {px} · {name} formed {date} · "
            f"{what} · {NOT_SIGNAL}")


def msg_life(c: int, g: int, sym: str, tf: str, px: str, name: str, date: str) -> str:
    words, up, dn = LIFE_WORDS[c]
    return (f"APEX {arrow(g)} {words} · {sym} {tf} · {liq_word(g)} {px} · {name} formed {date} · "
            f"{up if g > 0 else dn} · {NOT_SIGNAL}")


def msg_event_ahead(sym: str, tf: str, e_ms: int, tier: int) -> str:
    tw = "A-FOMC" if int(tier) == int(EventTier.A_FOMC) else "A"
    return f"APEX tier-A event ahead · {sym} {tf} · tier {tw} at {fmt_clock(e_ms)} NY [L1] · {NOT_SIGNAL}"


def msg_dq(sym: str, tf: str, j: int) -> str:
    return f"APEX data quality warning · {sym} {tf} · {CLASS14_WHAT[j]} [L1] · {NOT_SIGNAL}"


def msg_ifvg(g: int, sym: str, tf: str, bot: str, top: str, date: str) -> str:
    return (f"APEX {arrow(g)} new iFVG · {sym} {tf} · {bot}–{top} · gap formed {date} · closed through [L3] · "
            f"{NOT_SIGNAL}")


def msg_provisional(g: int, sym: str, tf: str, px: str, name: str, date: str, zone: bool) -> str:
    """R-138 as amended by R-153."""
    return (f"PROVISIONAL APEX DOL {arrow(g)} target {REACH_WORDS[bool(zone)]} · {sym} {tf} · {liq_word(g)} {px} · {name} formed "
            f"{date} · bar not closed · live · provisional [L1] · {NOT_SIGNAL}")


# ---- state, input record and output ----------------------------------------------------------------------------------
@dataclass
class M24StateX(M24State):
    """M24's `var` state (R-106 item 6 "Where"): engine-bar counter, class 8's announced (side, key), the scope-rule
    memory (R1: key -> engine bar of its last fire; R2: the classes fired on each of the previous 4 engine bars), the
    held counts, the one-bar snapshot of the shown target and of the pool objects (R-92), class 13's used events
    (R-128) and the subsystem states of the previous engine bar (class 14)."""
    nEng: int = 0
    ann8: Optional[Tuple[int, Key]] = None
    fired: Dict[Tuple[Any, ...], int] = field(default_factory=dict)
    recent: Deque[frozenset] = field(default_factory=lambda: deque(maxlen=R2_WINDOW))
    held: Dict[int, int] = field(default_factory=lambda: {c: 0 for c in CLASSES})
    sent: Dict[int, int] = field(default_factory=lambda: {c: 0 for c in CLASSES})
    prevShown: Optional[Dict[str, Any]] = None          # side, key, name, price, formT of T_σ at the last engine bar
    snap: Dict[Key, Tuple[float, int]] = field(default_factory=dict)        # key -> (price, side) at the last engine bar
    names: "OrderedDict[Key, str]" = field(default_factory=OrderedDict)     # key -> <name> (LRU, NAME_CACHE)
    used13: set = field(default_factory=set)
    prevDq: Tuple[int, ...] = (0, 0, 0, 0, 0, 0)        # R-74: every subsystem counts as OK before the first engine bar


@dataclass
class AlertIn:
    """Everything M24 reads on one engine bar, as plain fields (In(t); no M23 field)."""
    i: int
    time: int
    timeClose: int
    tfSec: int
    tfMs: int
    tick: float
    ticker: str
    sessTpl: Optional[str]                              # the run's session template (R-169: "formed" dates); None = none
    toggles: Dict[int, bool] = field(default_factory=lambda: {c: c in ALERT_DEFAULT_R106 for c in CLASSES})
    std: bool = True                                    # chart.is_standard (M01Out.stdChart; R-111)
    close: float = NaN                                  # C_t
    atr: float = NaN                                    # A_t (M02)
    shownSide: int = 0                                  # M17OutX.classicSide = czSide (R-142 hold)
    shown: Optional[Any] = None                         # M17OutX.classicTarget = dolLv
    hold: Optional[Any] = None                          # M17OutX.hold (R-142); None = the R-19 rule, reach_event decides
    events: Sequence[Any] = ()                          # M06Out.events (LifeEvent)
    objects: Sequence[Any] = ()                         # lqPool + imPark + lqWatch now (next bar's t−1 snapshot)
    tierEvents: Sequence[Tuple[int, int]] = ()          # M14's (epoch ms, tier) near this bar
    dq: Tuple[int, ...] = (0, 0, 0, 0, 0, 0)            # R-106 item 12 slot states
    slotMin: Optional[int] = None                       # M09Out.slotWarmMin (item 12's k)
    newIfvg: Sequence[Any] = ()                         # iFVGs created by an inversion on this bar (ZoneX.invBar == i)
    cmp: str = COMPARE_DEFAULT                          # scenario "m24_compare" (R-72)


@dataclass
class M24OutX(M24Out):
    """M24Out plus the S16 probe fields: masks use bit (class − 8) (R-129); `classMask` keeps sutr_types' bit (class − 1)
    for the engine's record fields, from the gated flags (R-127)."""
    engMask: int = 0                                    # the engine flags (before R-111's AND), bit (class − 8)
    alMask: int = 0                                     # "s16 alMask": the gated flags
    alHeld: int = 0                                     # "s16 alHeld": held by R1 / R2 (not gated)
    ann8: Optional[Tuple[int, Key]] = None              # "s16 ann8": class 8's last announced (side, key) after this bar
    lines: List[Tuple[int, int, Tuple[Any, ...], str]] = field(default_factory=list)   # gated events + R-123 suffix
    reach: Optional[Dict[str, Any]] = None              # class 9's raw event (before the scope rules)
    worst: Optional[int] = None                         # worst subsystem j (feed excluded), None = all OK


def alert_toggles(alerts: Dict[int, bool]) -> Dict[int, bool]:
    """The 8 toggles of §17.5 ⑨. sutr_types.ALERT_DEFAULT_ON still holds the pre-R-106 defaults {1 ... 5}; an input map
    equal to that stale default map is read as R-106's defaults (class 9 ON, the rest OFF). Change request CR-1 in
    notes/r106_alerts.md. A scenario read from JSON has the class numbers as strings."""
    alerts = {int(c): on for c, on in dict(alerts).items()}
    stale = {int(c): (c in T.ALERT_DEFAULT_ON) for c in AlertClass}
    if alerts == stale:
        return {c: c in ALERT_DEFAULT_R106 for c in CLASSES}
    return {c: bool(alerts.get(c, False)) for c in CLASSES}


def _name_of(st: M24StateX, key: Key) -> str:
    nm = st.names.get(tuple(key))
    return nm if nm is not None else key_name(key)


def reached_now(st: M24StateX, a: AlertIn) -> Optional[Dict[str, Any]]:
    """Class 9's raw event on this engine bar, before the scope rules: the shown target of t-1 (R-125: its side is
    sigma(t-1), its name and price those shown then) with `dest`. R-144: M17's hold step 1 found its near price dolP1
    traded through by one tick, zones included (dest None). Under the R-19 option: M06's event (reach_event)."""
    pv = st.prevShown
    if a.hold is not None:
        if not a.hold.reached:
            return None
        if pv is None or tuple(pv["key"]) != tuple(a.hold.hitKey) or int(pv["side"]) != int(a.hold.prevSide):
            raise AssertionError(f"M24's shown target of t-1 {pv} is not the one M17's hold ended {a.hold.hitKey}")
        return dict(pv, dest=None)
    if pv is None:
        return None
    e = reach_event(pv["side"], pv["key"], a.events)
    return None if e is None else dict(pv, dest=int(e.toSt))


def candidates(st: M24StateX, a: AlertIn, px: Optional[Dict[Tuple[Any, ...], Tuple[float, ...]]] = None) -> Dict[int, List[Tuple[int, Tuple[Any, ...], str]]]:
    """Every class event of this engine bar before the scope rules: class -> [(side, R1 key, line without suffix)], each
    list in R-124 order (▲ before ▼; class 13 by event time; class 14 by j). Also maintains class 8's reset rule and
    class 13's used set (R-128: used up on its first in-window engine bar, fired or held). `px` collects the unrounded
    prices of each line by its key (AlertEvent.prices)."""
    px = {} if px is None else px
    sym, tf, tk = a.ticker, tf_r122(a.tfSec), a.tick
    cand: Dict[int, List[Tuple[int, Tuple[Any, ...], str]]] = {c: [] for c in CLASSES}
    # class 8: the shown target's (side, key) differs from the last announced one; reset on a bar with no target
    if a.shown is None or a.shownSide == 0:
        st.ann8 = None
    else:
        g, liq = int(a.shownSide), a.shown
        sk = (g, tuple(liq.key()))
        if sk != st.ann8:
            px[(8,) + sk] = (float(liq.price),)
            cand[8].append((g, (8,) + sk, msg_new_target(
                g, sym, tf, fmt_px(float(liq.price), tk), base_name(liq), fmt_date(int(liq.formT), a.sessTpl),
                dist_text(float(liq.price), a.close, a.atr, a.cmp))))
    # class 9: the shown target of t−1 was reached (R-144), whether or not class 8 announced it
    pv = reached_now(st, a)
    if pv is not None:
        g = int(pv["side"])
        px[(9, g, tuple(pv["key"]))] = (float(pv["price"]),)
        cand[9].append((g, (9, g, tuple(pv["key"])), msg_reached(
            g, sym, tf, fmt_px(pv["price"], tk), pv["name"], fmt_date(pv["formT"], a.sessTpl), is_zone_key(pv["key"]), pv["dest"])))
    # classes 10-12: M06's ONE selected event per side (R-5), named and priced as shown at t−1 (R-92)
    for s in (1, -1):
        e = select_life_event(a.events, s)
        if e is None:
            continue
        c = LIFE_CLASS.get(int(e.toSt))
        if c is None or (c == 10 and e.rankPrev is None):
            continue
        key = tuple(e.key)
        p = st.snap.get(key, (NaN, s))[0]
        if isna(p):                                     # created and resolved on this bar: its price now
            p = next((float(x.price) for x in a.objects if tuple(x.key()) == key), NaN)
        px[(c, s, key)] = (float(p),)
        cand[c].append((s, (c, s, key), msg_life(c, s, sym, tf, fmt_px(p, tk), _name_of(st, key),
                                                 fmt_date(int(key[2]), a.sessTpl))))
    # class 13: a tier-A or A-FOMC event with 0 <= e − time_close <= max(30 min, chart TF) (R-85, R-141)
    hi = a.timeClose + max(EVENT_AHEAD_MS, int(a.tfMs))
    for e_ms, tier in sorted(a.tierEvents):
        if int(tier) in TIER_A and a.timeClose <= int(e_ms) <= hi and (int(e_ms), int(tier)) not in st.used13:
            st.used13.add((int(e_ms), int(tier)))
            cand[13].append((0, (13, int(e_ms)), msg_event_ahead(sym, tf, int(e_ms), int(tier))))
    # class 14: OK or WARMING at the previous engine bar -> DEGRADED or BLOCKED now; price and feed never raise it
    for j in sorted(CLASS14_WHAT):
        if int(st.prevDq[j]) in (DQ_OK, DQ_WARM) and int(a.dq[j]) in (DQ_DEG, DQ_BLK):
            cand[14].append((0, (14, j, int(a.time)), msg_dq(sym, tf, j)))
    # class 15: one new iFVG per side, the latest formT, with that gap's own range, not a merge's union (R-156 (a)); ▲ when it lies above the close (an up FVG closed through)
    newest: Dict[int, Any] = {}
    for z in a.newIfvg:
        g = -int(z.dir)
        if g not in newest or int(z.formT) > int(newest[g].formT):
            newest[g] = z
    for g in (1, -1):
        z = newest.get(g)
        if z is not None:
            px[(15, g, int(z.formT))] = (float(z.invBot), float(z.invTop))
            cand[15].append((g, (15, g, int(z.formT)), msg_ifvg(g, sym, tf, fmt_px(float(z.invBot), tk),
                                                                fmt_px(float(z.invTop), tk), fmt_date(int(z.formT), a.sessTpl))))
    return cand


def _remember(st: M24StateX, a: AlertIn) -> None:
    """The t−1 snapshot for the next engine bar: the shown target, σ, the pool objects' prices and names (R-92), the
    subsystem states (class 14)."""
    if a.shown is None or a.shownSide == 0:
        st.prevShown = None
    else:
        liq = a.shown
        st.prevShown = {"side": int(a.shownSide), "key": tuple(liq.key()), "name": base_name(liq),
                        "price": float(liq.price), "formT": int(liq.formT)}
    st.snap = {}
    for x in a.objects:
        k = tuple(x.key())
        st.snap[k] = (float(x.price), int(x.side))
        if hasattr(x, "src"):                           # Watch has no src: keep the name it had in the pool
            st.names[k] = base_name(x)
            st.names.move_to_end(k)
    while len(st.names) > NAME_CACHE:
        st.names.popitem(last=False)
    st.prevDq = tuple(int(c) for c in a.dq)


def m24_core(st: M24StateX, a: AlertIn) -> M24OutX:
    """One engine bar of M24: candidates, the scope rules on the engine flags (DEV-58; R-127), R-111's AND, the eight
    alertconditions, the bundled alert() of the toggled classes with R-123's suffix on every line, the probe masks."""
    st.nEng += 1
    n = st.nEng
    out = M24OutX()
    px: Dict[Tuple[Any, ...], Tuple[float, ...]] = {}
    cand = candidates(st, a, px)
    if cand[9]:
        out.reach = reached_now(st, a)
    fired: List[Tuple[int, int, Tuple[Any, ...], str]] = []
    eng: set = set()
    for c in CLASSES:
        r2 = sum(1 for m in st.recent if c in m) >= R2_MAX
        for s, key, msg in cand[c]:
            last = st.fired.get(key)
            r1 = last is not None and n - last <= R1_SCOPE
            if r1 or r2:                                # class 8 defers (retried next bar); 9-15 are dropped
                out.alHeld |= 1 << (c - 8)
                st.held[c] += 1
                continue
            fired.append((c, s, key, msg))
            eng.add(c)
    for c, s, key, _ in fired:
        st.fired[key] = n
        if c == 8:
            st.ann8 = (int(key[1]), tuple(key[2]))
    st.recent.append(frozenset(eng))
    for k in [k for k, v in st.fired.items() if n - v >= R1_SCOPE]:   # past R1's scope from the next bar on
        del st.fired[k]
    out.ann8 = st.ann8
    out.engMask = sum(1 << (c - 8) for c in eng)
    gated = [f for f in fired if a.std or f[0] not in STD_GATED]
    out.worst = dq_worst(a.dq)
    suffix = dq_suffix_r123(a.dq, a.i, a.slotMin)
    out.lines = [(c, s, key, msg + suffix) for c, s, key, msg in gated]
    gc = sorted({c for c, _, _, _ in gated})
    out.alMask = sum(1 << (c - 8) for c in gc)
    out.classMask = sum(1 << (c - 1) for c in gc)
    out.levelKey = next((tuple(key[2]) for c, _, key, _ in gated if 8 <= c <= 12), None)
    for c in gc:
        st.sent[c] += 1
    on = [ln for ln in out.lines if a.toggles.get(ln[0], False)]
    if on:
        out.alerts.append(AlertEvent(type="alert", id="alert", message="\n".join(m for _, _, _, m in on),
                                     freq="once_per_bar_close", classes=tuple(dict.fromkeys(c for c, _, _, _ in on)),
                                     keys=tuple(k for _, _, k, _ in on), prices=tuple(px.get(k, ()) for _, _, k, _ in on)))
    for c in gc:
        title, text = ALERTCOND[c]
        out.alerts.append(AlertEvent(type="alertcondition", id=f"alertcondition_{c}", message=text, freq=None,
                                     title=title, classes=(c,), keys=tuple(k for cc, _, k, _ in gated if cc == c)))
    _remember(st, a)
    return out


def gather_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> AlertIn:
    """AlertIn from In(t): M01, M02, M06, M07, M09, M14, M17 and the M04 / M07 / M14 state. No M23 read (R-106)."""
    _need(bo, ("m01", "m02", "m06", "m17"), "M24 step_m24")
    m17 = bo.m17
    side = int(getattr(m17, "classicSide", m17.leadSide) or 0)
    shown = getattr(m17, "classicTarget", None) if hasattr(m17, "classicTarget") else \
        (m17.bestUp if side > 0 else m17.bestDn if side < 0 else None)
    if shown is not None and side == 0:                   # a target with no side field: its own side (fixtures)
        side = int(getattr(shown, "side", 0) or 0)
    objs: List[Any] = []                                  # the levels an event can name (R-92); lqWatch is M06's state
    for owner, coll in (("m04", "lqPool"), ("m04", "imPark"), ("m06", "lqWatch")):
        objs.extend(getattr(getattr(es, owner, None), coll, ()) or ())
    m07s = getattr(es, "m07", None)
    newz = []
    if bo.m07 is not None and bool(getattr(bo.m07, "newIfvg", False)) and m07s is not None:
        newz = [z for z in getattr(m07s, "imIfvg", ()) if getattr(z, "invBar", None) == bar.i]
    m14s = getattr(es, "m14", None)
    tier: List[Tuple[int, int]] = []
    if m14s is not None and getattr(m14s, "events", None):
        times = getattr(m14s, "times", None) or [e for e, _ in m14s.events]
        lo = bisect.bisect_left(times, int(bar.timeClose))
        hi = bisect.bisect_right(times, int(bar.timeClose) + max(EVENT_AHEAD_MS, int(ctx.tfMs)))
        tier = [(int(e), int(k)) for e, k in m14s.events[lo:hi]]
    m09 = bo.m09
    smin = getattr(m09, "slotWarmMin", None) if m09 is not None else None
    return AlertIn(
        i=bar.i, time=int(bar.time), timeClose=int(bar.timeClose), tfSec=int(ctx.tfSec), tfMs=int(ctx.tfMs),
        tick=float(ctx.sym.mintick), ticker=ctx.sym.ticker, sessTpl=SS.template_of(ctx),
        toggles=alert_toggles(ctx.inputs.alerts),
        std=bool(getattr(bo.m01, "stdChart", True)), close=float(bar.close), atr=float(bo.m02.atr14),
        shownSide=side if shown is not None else 0, shown=shown, hold=getattr(m17, "hold", None), events=list(bo.m06.events), objects=objs,
        tierEvents=tier, dq=dq_slots_r106(bo), slotMin=None if smin is None else int(smin), newIfvg=newz,
        cmp=m24_compare(ctx))


def init_m24(ctx: T.RunContext) -> M24StateX:
    m24_compare(ctx)                                      # validates scenario "m24_compare" before bar 0
    return M24StateX()


def step_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> M24OutX:
    """E16: classes 8-15 on this engine bar. Reads no M23 output (bo.m23 may be None)."""
    if not isinstance(es.m24, M24StateX):
        raise TypeError("M24 state must be M24StateX (sutr_signal.init_m24); got " + type(es.m24).__name__)
    return m24_core(es.m24, gather_m24(ctx, es, bar, bo))


def live_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, live: T.M06Live) -> List[AlertEvent]:
    """The opt-in provisional sweep (R-106 item 6, R-138; §17.5 ⑪): on the unconfirmed bar, when the shown DOL `dolLv`
    of the last confirmed engine bar is traded through intrabar (M06Live.provSweepLive of its side). alert() only,
    freq once_per_bar, no data-quality suffix; gated only by the ⑪ input. Writes no state."""
    if not ctx.inputs.provSweep:
        return []
    st = es.m24
    pv = getattr(st, "prevShown", None)
    if pv is None:
        return []
    g = int(pv["side"])
    if not live.provSweepLive.get(g):
        return []
    m17 = es.m17                                          # M06's live flag reads M17's committed targets: the shown
    hold = getattr(m17, "hold", None)                     # target of the hold (R-142), else T of that side (R-19)
    best = None if m17 is None else hold.target if hold is not None else (m17.bestUp if g > 0 else m17.bestDn)
    if best is None or tuple(best.key()) != tuple(pv["key"]):
        return []
    msg = msg_provisional(g, ctx.sym.ticker, tf_r122(ctx.tfSec), fmt_px(pv["price"], float(ctx.sym.mintick)),
                          pv["name"], fmt_date(pv["formT"], SS.template_of(ctx)), is_zone_key(pv["key"]))
    return [AlertEvent(type="alert", id="alert", message=msg, freq="once_per_bar",
                       classes=(int(AlertClass.PROVISIONAL_SWEEP),), keys=((int(AlertClass.PROVISIONAL_SWEEP), g,
                                                                            tuple(pv["key"])),),
                       prices=((float(pv["price"]),),))]
