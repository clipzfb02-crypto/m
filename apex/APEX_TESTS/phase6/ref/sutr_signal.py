"""sutr_signal: M23 Signal Engine (step E14) and M24 Alert Engine (step E16) of SUT-R.

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §12.1-§12.8, §9.5, §6.3 (signal machine), §11.3, §13.6 plots 1, 2,
11, 12, 17, §14, §15 rules 10, 14-16 and the design rulings §20.2 R-5, R-42, R-44, R-47-R-51, R-59; APEX_MATHEMATICS.md
F-27, F-60-F-66; APEX_DOL_SPECIFICATION.md §5.4, §12.1, §12.4; research E16 A.4/A.6 and E17 T6 for the fill
conventions ARCH adopts. Never from apex/APEX_ULTIMATE.pine, its snapshots or indicators/dol_engine.pine
(VALIDATION_PLAN §1.1). The Phase 5 O7 reference (phase5/ref/ref_s15_o7.py, written from the same sources) was read
for its fill-rule choices D1-D9; its arithmetic is re-implemented here bar by bar, not imported.

What this file provides (README "Function signatures")
    M23  init_m23(ctx) -> M23StateX; step_m23(ctx, es, bar, bo) -> M23OutX
    M24  init_m24(ctx) -> M24StateX; step_m24(ctx, es, bar, bo) -> M24Out; live_m24(ctx, es, bar, live) -> [AlertEvent]
The logic itself lives in m23_core(st, SigIn, SigCfg) and m24_core(st, AlertIn): pure functions of plain per-bar
records, so they are testable without the other modules. gather_m23 / gather_m24 build those records from
BarOutputs; every field they read from another module is a plain field of SigIn / AlertIn, so the integrator can
see (and rewire) exactly what M23/M24 consume.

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

import math
import statistics
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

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
NAME_CACHE = 256                        # M24 name cache of pool keys (AI-S29)
N = Reason                              # short alias inside this file

NOT_EDGE = "(not an edge)"
#: type tag of each alert class (AI-S28; ARCH §7.2-§7.3, f_tag format)
TAG: Dict[int, str] = {1: "[L4]", 2: "[L4]", 3: "[L3]", 4: "[L3]", 5: "[L4]", 6: "[L3]", 7: "[L4]", 8: "[K2·L4]",
                       9: "[L3]", 10: "[L3]", 11: "[L3]", 12: "[L3]", 13: "[L1]", 14: "[L2]", 15: "[L3]", 16: "[L3]"}
#: the static "Tested" sentence of the qualified-state message (ARCH §14 template; E2 flag per §12.7 and R-51)
TESTED_TEXT = ("Tested: this geometry no positive net R in 32 cells, CI below 0 in 22 (E17); "
               "toward-nearer liquidity −0.09 R/trade (E2) [provisional].")
#: alertcondition titles = the class names of the ARCH §14 table; constant messages are SUT-R's (AI-S14, AI-S28)
ALERTCOND: Dict[int, Tuple[str, str]] = {
    1: ("Qualified BUY state", 'APEX ▲ QUALIFIED BUY STATE (not an edge) [L4] · {{ticker}} {{interval}} · '
                               '{{close}} · stop {{plot("Stop price [L3]")}} · CRR′ {{plot("CRR′ [L2]")}}'),
    2: ("Qualified SELL state", 'APEX ▼ QUALIFIED SELL STATE (not an edge) [L4] · {{ticker}} {{interval}} · '
                                '{{close}} · stop {{plot("Stop price [L3]")}} · CRR′ {{plot("CRR′ [L2]")}}'),
    3: ("Scenario invalidated", "APEX ✕ SCENARIO INVALIDATED (not an edge) [L3] · {{ticker}} {{interval}} · "
                                "{{close}}"),
    4: ("Scenario target reached", "APEX ✓ TARGET REACHED (not an edge) [L3] · {{ticker}} {{interval}} · {{close}}"),
    5: ("Scenario side changed", 'APEX ↺ SCENARIO SIDE CHANGED (not an edge) [L4] · {{ticker}} {{interval}} · '
                                 'now {{plot("APEX state −1/0/+1 [L4]")}}'),
    6: ("Scenario expired", "APEX EXP SCENARIO EXPIRED (not an edge) [L3] · {{ticker}} {{interval}} · {{close}}"),
    7: ("Back to NEUTRAL", "APEX · BACK TO NEUTRAL (not an edge) [L4] · {{ticker}} {{interval}} · {{close}}"),
    8: ("New leading target ▲ / ▼", 'APEX · NEW LEADING TARGET (not an edge) [K2·L4] · {{ticker}} {{interval}} · '
                                    '▲ {{plot("Target ▲ price [L1]")}} · ▼ {{plot("Target ▼ price [L1]")}}'),
    9: ("Leading target traded through", "APEX · LEADING TARGET TRADED THROUGH (not an edge) [L3] · {{ticker}} "
                                         "{{interval}} · {{close}}"),
    10: ("Liquidity sweep (confirmed)", "APEX · LIQUIDITY SWEEP (confirmed) (not an edge) [L3] · {{ticker}} "
                                        "{{interval}} · {{close}}"),
    11: ("Reclaim", "APEX · RECLAIM (not an edge) [L3] · {{ticker}} {{interval}} · {{close}}"),
    12: ("Accepted beyond", "APEX · ACCEPTED BEYOND (not an edge) [L3] · {{ticker}} {{interval}} · {{close}}"),
    13: ("Tier-A event ahead", "APEX · TIER-A EVENT AHEAD [L1] · {{ticker}} {{interval}} · within 30 min"),
    14: ("Data quality BLOCKED", "APEX · DATA QUALITY BLOCKED [L2] · {{ticker}} {{interval}}"),
    15: ("New iFVG", "APEX · NEW iFVG [L3] · {{ticker}} {{interval}} · {{close}}"),
}
LEVEL_KEY_CLASSES = frozenset({1, 2, 8, 9, 10, 11, 12})
SCEN_END_CLASS = {int(ScenState.INVALIDATED): 3, int(ScenState.TARGET): 4, int(ScenState.EXPIRED): 6}
END_WORDS = {int(ScenState.INVALIDATED): "invalidated", int(ScenState.TARGET): "target reached",
             int(ScenState.EXPIRED): "expired", int(ScenState.REPLACED): "replaced"}
CLOSED_STATUSES = frozenset({int(TradeStatus.TARGET), int(TradeStatus.STOP), int(TradeStatus.TIME)})
#: DOL §5.4 aggregate destinations (7b, 8, 9, 10, 11, 12, 13) and the alert class of each selected destination
AGG_DEST = frozenset({7, 8, 9, 10, 11, 12, 13})
LIFE_CLASS = {int(LiqState.REJECTED): (10, "LIQUIDITY SWEEP (confirmed)", " · rejected"),
              int(LiqState.RECLAIMED): (11, "RECLAIM", ""),
              int(LiqState.ACCEPTED): (12, "ACCEPTED BEYOND", "")}
#: lifecycle destinations of a trade-through of T (L6 -> 8, L7 -> 7b, Z3 -> 12, Z4 -> 11; DOL §5.4 tradedBest)
TRADE_THROUGH_DEST = frozenset({7, 8, 11, 12})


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


def key_name(key: Key) -> str:
    """Name of a level known only by its key (no cached name): the kind (AI-S29 fallback)."""
    return T.KIND_NAMES.get(int(key[0]), "level")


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
                name=level_name(tgt, cfg.tfSec), a=abs(Tp - C) / A if a_ok else NaN,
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
    bal = cfg.mode == int(Mode.BALANCED)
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
# 9. M24 Alert Engine (ARCH §14; §15 rule 10; R-51)
# =====================================================================================================================

@dataclass
class M24StateX(M24State):
    """M24 state: the last key per class (ARCH §14) plus the one-bar snapshot classes 9-12 print (AI-S29)."""
    prevBest: Dict[int, Optional[Tuple[Key, str, float, Optional[int]]]] = field(
        default_factory=lambda: {1: None, -1: None})       # side -> (key, name, price, DS) at the last engine bar
    prevNRank: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})
    names: "OrderedDict[Key, str]" = field(default_factory=OrderedDict)   # pool key -> display name (<= 256)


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
    close: float = NaN                                                # C_t
    atr: float = NaN                                                  # A_t
    markerRing: Sequence[Trade] = ()                                  # es.m23.closed[MARKER]
    timeOf: Callable[[int], int] = lambda b: 0
    newLead: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})     # M17
    best: Dict[int, Optional[Liq]] = field(default_factory=lambda: {1: None, -1: None})
    dAtr: Dict[int, float] = field(default_factory=lambda: {1: NaN, -1: NaN})
    ds: Dict[int, Optional[int]] = field(default_factory=lambda: {1: None, -1: None})
    nRanked: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})
    tradedBest: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})  # M06
    events: Sequence[Any] = ()                                        # M06 LifeEvent list
    poolNames: Dict[Key, str] = field(default_factory=dict)           # names of the pool objects now (AI-S29)
    aheadA30: bool = False                                            # M14
    dq: Dict[str, int] = field(default_factory=dict)                  # M01
    dqBlockedNow: Sequence[str] = ()
    newIfvg: bool = False                                             # M07
    cmp: str = COMPARE_DEFAULT                                        # scenario "m24_compare" (R-72)


def _cost_word(cs: int) -> str:
    return "manual" if int(cs) == int(CostState.MANUAL) else "est."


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
    """ARCH §12.7 "Here" short form; "record: collecting (n = k)" below 20 closed markers (F-66; R-59 D14)."""
    n = len(ring)
    if n < T.RECORD_MIN:
        return f"record: collecting (n = {n})"
    k = sum(1 for r in ring if int(r.status) == int(TradeStatus.TARGET))
    mean = sum(float(r.netR) for r in ring) / n
    return f"{k}/{n} target first, {fmt_signed(mean, 2)} R"


def _head(c: int, words: str, a: AlertIn, *, side: Optional[int] = None) -> str:
    """'APEX <words> (not an edge) <tag> · <ticker> <tf>' (AI-S28); classes 13-15 carry no "(not an edge)"."""
    ne = f" {NOT_EDGE}" if c <= 12 or c == 16 else ""
    return f"APEX {words}{ne} {TAG[c]} · {a.ticker} {a.tfText}"


def msg_qualified(sn: Snap, a: AlertIn) -> str:
    """ARCH §14 qualified-state template (classes 1, 2) with R-51's honesty text and per-line tags (AI-S28)."""
    s, tk = sn.side, a.tick
    c = 1 if s > 0 else 2
    lbl = "CRR′fix" if sn.fixed else "CRR′"
    return "\n".join((
        f"{_head(c, f'{arrow(s)} QUALIFIED {side_word(s)} STATE', a)} · {fmt_px(sn.C, tk)}",
        f"→ {sn.name} {fmt_px(sn.T, tk)} ({fmt_signed(s * sn.a, 1)} ATR) · stop {fmt_px(sn.I, tk)} "
        f"({fmt_signed(-s * sn.b, 1)} ATR) · {lbl} {fmt_num(sn.crrGov, 2)} OK ({_cost_word(sn.costState)}) · "
        f"R:R {fmt_num(sn.rrG, 2)} gross / {fmt_num(sn.rrN, 2)} net · break-even {fmt_num(sn.be, 2)} [L2]",
        f"{TESTED_TEXT} Here: {here_text(a.markerRing)} [R].",
        f"Range {sn.H}b: {fmt_px(sn.rangeQ10, tk)}–{fmt_px(sn.rangeQ90, tk)}{_range_status(sn.coneStatus)} [L2]. "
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
    """Classes 3, 4 (ARCH §14 templates) and 6 (SUT-R's), with R-51's honesty text."""
    tk, s = a.tick, sc.side
    frm = f"{side_word(s)} state from {hhmm(sc.emitT)}"
    if sc.state == int(ScenState.INVALIDATED):
        return (f"{_head(3, '✕ SCENARIO INVALIDATED', a)} · {frm} · stop {fmt_px(sc.I, tk)} touched at the "
                f"{hhmm(a.timeOf(sc.endBar))} bar · {_net_text(sc)}")
    if sc.state == int(ScenState.TARGET):
        name = sc.snap.name if sc.snap else "target"
        return (f"{_head(4, '✓ TARGET REACHED', a)} · {name} {fmt_px(sc.T, tk)} · {frm} · "
                f"{sc.endBar - sc.emitBar} bars · {_net_text(sc)}")
    return f"{_head(6, 'EXP SCENARIO EXPIRED', a)} · {frm} · {sc.H} bars, neither target nor stop · {_net_text(sc)}"


def msg_replaced(sc: ScenX, a: AlertIn) -> str:
    return (f"{_head(5, '↺ SCENARIO SIDE CHANGED', a)} · {side_word(sc.side)} state from {hhmm(sc.emitT)} "
            f"replaced by a {side_word(-sc.side)} state at the {hhmm(a.time)} bar")


def msg_neutral(sc: ScenX, a: AlertIn) -> str:
    return (f"{_head(7, '· BACK TO NEUTRAL', a)} · {side_word(sc.side)} state from {hhmm(sc.emitT)} ended: "
            f"{END_WORDS[int(sc.state)]}")


def select_life_event(events: Sequence[Any], side: int) -> Optional[Any]:
    """DOL §5.4 / R-5: of the side's events with destination 7b-13, the lowest rank at t-1; unranked last; ties by
    the smaller key (kind, keyTk, formT). None when there is no candidate."""
    c = [e for e in events if int(e.side) == side and int(e.toSt) in AGG_DEST]
    if not c:
        return None
    return min(c, key=lambda e: (e.rankPrev is None, e.rankPrev if e.rankPrev is not None else 0, tuple(e.key)))


def _dist(px: float, a: AlertIn) -> str:
    if isna(px) or isna(a.close) or isna(a.atr) or pine_cmp(a.atr, "<=", 0.0, a.cmp):     # A <= 0: R-72 operator
        return "(n/a ATR)"
    return f"({fmt_signed((px - a.close) / a.atr, 1)} ATR)"


def _rank_text(st: M24StateX, e: Any, side: int) -> str:
    pb = st.prevBest.get(side)
    if pb is not None and tuple(pb[0]) == tuple(e.key):
        return ds_text(pb[3])
    if e.rankPrev is not None:
        return f"rank {int(e.rankPrev)} of {max(int(st.prevNRank.get(side, 0)), int(e.rankPrev))}"
    return "unranked"


def candidate_events(st: M24StateX, a: AlertIn) -> List[Tuple[int, int, Tuple[Any, ...], str]]:
    """Every class event of this bar before dedupe: (class, side, dedupe key, message)."""
    ev: List[Tuple[int, int, Tuple[Any, ...], str]] = []
    o = a.m23
    tk = a.tick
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
    for s in (1, -1):                                               # class 8 (M17 newLead)
        b = a.best.get(s)
        if a.newLead.get(s) and b is not None:
            d = a.dAtr.get(s, NaN)
            ev.append((8, s, (8, s, b.key()), f"{_head(8, f'· NEW LEADING TARGET {arrow(s)}', a)} · "
                                              f"{level_name(b, a.tfSec)} {fmt_px(b.price, tk)} "
                                              f"({fmt_signed(s * d, 1)} ATR) · {ds_text(a.ds.get(s))}"))
    for s in (1, -1):                                               # class 9 (M06 tradedBest; T of t-1)
        if not a.tradedBest.get(s):
            continue
        pb = st.prevBest.get(s)
        e = next((x for x in a.events if int(x.side) == s and getattr(x, "wasBest", False)
                  and int(x.toSt) in TRADE_THROUGH_DEST), None)
        if pb is not None:
            k, nm, px, ds = tuple(pb[0]), pb[1], pb[2], pb[3]
        elif e is not None:                                         # no snapshot (first engine bar): key only
            k, nm, px, ds = tuple(e.key), key_name(tuple(e.key)), int(e.key[1]) * tk, None
        else:
            k, nm, px, ds = None, "target", NaN, None
        ev.append((9, s, (9, s, k), f"{_head(9, f'· LEADING TARGET TRADED THROUGH {arrow(s)}', a)} · {nm} "
                                    f"{fmt_px(px, tk)} {_dist(px, a)} · {ds_text(ds)}"))
    for s in (1, -1):                                               # classes 10-12: the selected event (R-5)
        e = select_life_event(a.events, s)
        if e is None or int(e.toSt) not in LIFE_CLASS:
            continue
        c, words, tail = LIFE_CLASS[int(e.toSt)]
        if c == 10 and e.rankPrev is None:                          # "on a candidate ranked at t-1"
            continue
        k = tuple(e.key)
        px = float(getattr(e, "price", NaN))
        if isna(px):
            px = int(k[1]) * tk
        pb = st.prevBest.get(s)
        nm = (pb[1] if pb is not None and tuple(pb[0]) == k else None) or st.names.get(k) or key_name(k)
        ev.append((c, s, (c, s, k), f"{_head(c, f'· {words} {arrow(s)}', a)} · {nm} {fmt_px(px, tk)} "
                                    f"{_dist(px, a)} · {_rank_text(st, e, s)}{tail}"))
    hd = f"{a.ticker} {a.tfText}"
    if a.aheadA30:
        ev.append((13, 0, (13, 0, a.time), f"APEX · TIER-A EVENT AHEAD {TAG[13]} · {hd} · within 30 min"))
    if a.dqBlockedNow:
        subs = ", ".join(a.dqBlockedNow)
        ev.append((14, 0, (14, tuple(a.dqBlockedNow), a.time), f"APEX · DATA QUALITY BLOCKED {TAG[14]} · {hd} · {subs}"))
    if a.newIfvg:
        ev.append((15, 0, (15, 0, a.time), f"APEX · NEW iFVG {TAG[15]} · {hd} · {fmt_px(a.close, tk)}"))
    return ev


def dq_suffix(dq: Dict[str, int]) -> str:
    names = [k for k in T.DQ_SUBSYSTEMS if k in dq] + sorted(k for k in dq if k not in T.DQ_SUBSYSTEMS)
    bad = [f"{k} {T.DQ(int(dq[k])).name}" for k in names if int(dq[k]) != int(T.DQ.OK)]
    return (" · DQ: " + ", ".join(bad)) if bad else ""


def _remember(st: M24StateX, a: AlertIn) -> None:
    """Keep this bar's T±, their names and DS, and the pool names for the next bar's classes 9-12 (AI-S29)."""
    for s in (1, -1):
        b = a.best.get(s)
        st.prevBest[s] = None if b is None else (b.key(), level_name(b, a.tfSec), float(b.price), a.ds.get(s))
        st.prevNRank[s] = int(a.nRanked.get(s, 0))
    for k, nm in a.poolNames.items():
        st.names[tuple(k)] = nm
        st.names.move_to_end(tuple(k))
    while len(st.names) > NAME_CACHE:
        st.names.popitem(last=False)


def m24_core(st: M24StateX, a: AlertIn) -> M24Out:
    """Dedupe, bundled alert() in priority order, the alertcondition flags, probe mask and level key (ARCH §14)."""
    order = {int(c): k for k, c in enumerate(T.ALERT_PRIORITY_SUTR)}
    cand = sorted(candidate_events(st, a), key=lambda e: (order[e[0]], -e[1]))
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
    _remember(st, a)
    return out


def _pool_names(ctx: T.RunContext, es: T.EngineState) -> Dict[Key, str]:
    m04 = getattr(es, "m04", None)
    if m04 is None:
        return {}
    out: Dict[Key, str] = {}
    for coll in (getattr(m04, "lqPool", ()), getattr(m04, "imPark", ())):
        for x in coll:
            out[x.key()] = level_name(x, ctx.tfSec)
    return out


def gather_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> AlertIn:
    _need(bo, ("m01", "m02", "m06", "m07", "m14", "m17", "m23"), "M24 step_m24")
    m17, m06 = bo.m17, bo.m06
    return AlertIn(
        i=bar.i, time=bar.time, tick=float(ctx.sym.mintick), ticker=ctx.sym.ticker, tfText=tf_text(ctx.tfSec),
        tfSec=ctx.tfSec, H=ctx.H, mode=int(ctx.mode), toggles=dict(ctx.inputs.alerts), m23=bo.m23, close=bar.close,
        atr=float(bo.m02.atr14), markerRing=list(es.m23.closed[int(TradeRole.MARKER)]),
        timeOf=lambda b: int(ctx.time[b]), newLead=dict(m17.newLead), best={1: m17.bestUp, -1: m17.bestDn},
        dAtr={1: float(m17.dAtrUp), -1: float(m17.dAtrDn)}, ds={1: m17.dsUp, -1: m17.dsDn},
        nRanked={s: len(m17.ranks.get(s, ())) for s in (1, -1)}, tradedBest=dict(m06.tradedBest),
        events=list(m06.events), poolNames=_pool_names(ctx, es), aheadA30=bool(bo.m14.aheadA30),
        dq=dict(bo.m01.dq), dqBlockedNow=list(bo.m01.dqBlockedNow), newIfvg=bool(bo.m07.newIfvg),
        cmp=m24_compare(ctx))


def init_m24(ctx: T.RunContext) -> M24StateX:
    m24_compare(ctx)                                      # validates scenario "m24_compare" before bar 0
    return M24StateX()


def step_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, bo: T.BarOutputs) -> M24Out:
    if not isinstance(bo.m23, M23OutX):
        raise TypeError("M24 reads M23OutX (sutr_signal.step_m23); got " + type(bo.m23).__name__)
    if not isinstance(es.m24, M24StateX):
        raise TypeError("M24 state must be M24StateX (sutr_signal.init_m24); got " + type(es.m24).__name__)
    return m24_core(es.m24, gather_m24(ctx, es, bar, bo))


def live_m24(ctx: T.RunContext, es: T.EngineState, bar: T.BarView, live: T.M06Live) -> List[AlertEvent]:
    """The opt-in provisional sweep alert on the unconfirmed bar (ARCH §14 last row; §15 rules 8, 10): alert() only,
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
        lines.append(f"PROVISIONAL · APEX liquidity sweep {arrow(s)} (intrabar, not confirmed) {NOT_EDGE} "
                     f"{TAG[16]} · {ctx.sym.ticker} {tf_text(ctx.tfSec)} · {level_name(tgt, ctx.tfSec)} "
                     f"{fmt_px(tgt.price, tick)} traded through · live · provisional")
        keys.append((int(AlertClass.PROVISIONAL_SWEEP), s, tgt.key()))
    if not lines:
        return []
    return [AlertEvent(type="alert", id="alert", message="\n".join(lines), freq="once_per_bar",
                       classes=(int(AlertClass.PROVISIONAL_SWEEP),), keys=tuple(keys))]
