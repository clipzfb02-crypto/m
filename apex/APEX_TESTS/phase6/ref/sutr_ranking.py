"""sutr_ranking: SUT-R M17 DOL Ranking (engine step E10) and M21's read API f_pPrior (ARCH §8; BUILD_PLAN S10).

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §8.1-§8.5 (with RT_math M-12 and M-23, RT_pine P-4/P-5), §3.3
edges E-1/E-2/E-4, §4.2 E10, §6.2 (row 4 <-> 5), §10.2-§10.3, §12.4, §13.2, §14 (alert 8), §17.3; from
APEX_DOL_SPECIFICATION.md ("DOL") §8-§10, §12.3, §16 (AI-1, AI-4, AI-5, AI-6, AI-12); APEX_MATHEMATICS.md ("MATH")
F-28..F-35 and AI-4/AI-7; BUILD_PLAN S10. Independence (VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine,
apex/APEX_TESTS/phase5/snapshots/ and indicators/dol_engine.pine were not opened. The formulas come from the Phase 5
S10 prior reference (apex/APEX_TESTS/phase5/ref/ref_s10_prior.py: f_p0, the RESEARCH curve, eta*, ETA50, the race
series, the Draw Score count and rounding), which is itself written from ARCH and MATH.

Engine functions (sutr_engine.PROVIDERS["M17"]; read API of PROVIDERS["M21"])
    init_m17(ctx) -> M17StateX                        Pine `var` initialisation (an M17State)
    step_m17(ctx, es, bar, bo) -> M17OutX             E10 of a confirmed engine bar (an M17Out)
    f_pPrior(ctx, d, lvr, H) -> (p, PriorCell)        the K3 frozen prior (ARCH §3.1 row 21; §8.2)
Helpers other modules may call (read only): prior_cell, asset_class_arch, eta_star, draw_score (DS of any value
against the current ring), ds_of (DS of a pool object: M25's Detailed list), p_disp.

What step_m17 does at E10 of bar t, in ARCH §4.2's order (inputs: bo.m02 A_t and lvr_t, bo.m01.warm, es.m04.lqPool
after E6, bo.m04/bo.m06 events of t for the change causes, es.m17 as of t-1, M21's f_shift as of t (edge E-1)):
    1. caches on every lqPool object: dAtr = abs(P - C_t)/A_t (MATH F-04), dTk = round(abs(P - C_t)/mintick),
       pPrior = f_pPrior(d) at d~ = clamp(d, 0.25, 6) (ARCH §8.2 with RT_math M-12), rank := na;
    2. per side: eligible = st in {4, 5, 6, 11} and 0.25 <= d <= 6 (DOL §8.1, AI-1); c = the rank-1 eligible
       candidate by pPrior descending, ties smaller d then smaller key (DOL §8.2); the incumbent T of t-1 is
       retained while live and 0 <= d <= 6.6 (ARCH §20.2 R-16; DOL §8.3 rule 2), else it died and T := c at once
       with the counter reset (rule 1); a challenger c != T with pPrior(c) > pPrior(T) + 1e-6 counts bars on its key and
       takes over at n_ch = 2 (BALANCED) / 1 (FAST) (ARCH §8.3, §12.4; rule 3); otherwise the counter is 0;
       only eligible candidates become a new T (rule 4); this is MATH F-30b's pure function (R-23), and the rank-1
       candidate's key and pPrior are exported per side (M17OutX.rank1Key/rank1P) for its replay. rank = position
       in (eligible + the retained incumbent); the S10 assert "rank order = distance order" is counted (rankViol);
    3. leading destination (F-31): +1 if T+ exists and (no T- or pPrior(T+) > pPrior(T-) + 1e-6); -1 mirrored;
       else 0;
    4. Approaching (F-32; ARCH §6.2 row 4 <-> 5, edge E-2): on every lqPool object in state 4 or 5, st := 5 when
       pPrior >= 0.5 (fallback d <= d_app = 0.33 H^0.57 when pPrior is na), else 4; M17's dynamic reason bits are
       cleared and rewritten on the pool (DOL §12.3; ARCH §20.2 R-14): RC_APPROACH (same predicate), RC_IMMINENT
       (d <= 0.18), RC_PRIOR_SWEEP (a same-side 7b/8 event in the last 24 engine bars) and, on T only, RC_ROUTE_*
       (DOL §7.3 counts, route_counts), and RC_FRESH from M12's trading-day index (AI-K19);
    5. p_disp of each best target and probe candidate = clamp(pPrior + shift_b(d~), 0.01, 0.99), the shift from
       ctx.api('M21', 'f_shift')(es, Outcome.O5, b) (ARCH §10.3; a missing M21 raises NotImplementedError);
    6. the Draw Score ring (ARCH §8.4 with RT_pine P-5, DOL §9, MATH F-33): eta* of T+ and T-
       (logit(clamp(pPrior, 1e-6, 1 - 1e-6)) in both cells, R-18) pushed on warm engine bars (bo.m01.warm), a side
       without a target leaving its slot empty; the ring holds the last 500 bars (bar_index window) including bar t;
       a sorted mirror is updated by binary search; DS = round_half_up(100 #{x <= eta}/#R) with #{x <= eta} =
       bisect_right (= DOL §9's binary_search_rightmost + equality fix), None ("DS -") while #R < 100 or on bars that
       are not warm;
    7. probe candidates for M21's issue step (E15): per (side, bucket) the nearest eligible candidate, T itself in
       T's bucket, no role-1 probe while T is outside the band (DOL §10.3, AI-5);
    8. the shown target (R-106 item 5) by ARCH §20.2 R-142's hold (_hold: reached / removed / rival / start; R-144's
       one-tick hit rule and dolHit flag), its Draw Score (R-146), and beside it the superseded R-19 side hold
       (_classic; the shown target only under "m17_hold" = "r19");
    9. ETA50 of T+ and T- (MATH F-35, every engine bar) and, in Display Detailed or Debug, `geom`: ETA50 plus, on
       the last confirmed bar only, the first-touch triple Pi(a, b; H), Pi(b, a; H), N (ARCH §8.5 with RT_math
       M-23), P_up of races decided only in Debug.
    10. tgtChgWhy (VALIDATION_PLAN X-WHY cause codes, WHY_*), newLead (alert 8), invariant counters.

Private subclasses (README "rules for module writers": subclass, never rename): M17StateX adds the ring's bar stamps
and counters; M17OutX adds ETA50, eta*, ring size, role-1 keys, the rank-1 candidate's key and pPrior (R-23), p_disp
per probe key, the Classic zone, per-bar diagnostics; M17LastX adds the Debug-only P_up of races decided.

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (README "Open items" AI-K1 ... AI-K28; each
is also an archIssue of the Phase 6 report). The scenario key in brackets switches the reading where one exists.

AI-K1  Retention band (ruled: ARCH §20.2 R-16). The incumbent is retained while live and 0 <= d <= 6.6 (v2 1.1 x 6),
       below 0.25 too, d = 0 included (a level at d = 0 is touched, not traded); d na is not retained. Leaving
       [0, 6.6] counts as death (WHY_BAND). (The pre-ruling literal DOL "0 < d" dropped T at d = 0; verifier fix.)
AI-K2  Rank of a retained incumbent outside the band: DOL §8.1 ranks it ("except a retained incumbent"); ARCH §8.3
       ranks only in-band candidates. SUT-R ranks it (rank by pPrior at d~, which ties or beats every in-band
       candidate below 0.25 and loses to every in-band candidate above 6) and lists it in M17Out.ranks, which the
       scaffold described as "in-band keys".
AI-K3  Tie rule: ARCH §8.3 orders by pPrior only; DOL §8.2 adds "ties by smaller d, then smaller key". DOL's, with
       "smaller key" = the lexicographic (kind, keyTk, formT) (the same as the lifecycle's AI-L3).
AI-K4  Eligible states: ARCH §8.1/§8.3 "Active candidates" vs DOL AI-1 {4, 5, 6, 11}; MATH F-12 lists {4, 5}.
       DOL AI-1 (the liquidity writer's R-L22 left it to M17).
AI-K5  Leading destination: ARCH §8.3 "the other side has no in-band target" vs DOL §8.4 / MATH F-31 "T- is none".
       They differ only when the other side's T is a retained incumbent outside the band; ARCH's wording would make
       both sides lead when both T are retained outside the band. F-31 ("T exists") is used.
AI-K6  Approaching scope: ARCH §6.2 writes the derived state per object (4 <-> 5 for every object in 4 or 5);
       DOL §8.5 says "T or any eligible candidate". SUT-R derives 4 <-> 5 on every lqPool object in state 4 or 5
       (an object below 0.25 that is not retained still shows 5, an object beyond 6 shows 4), and sets RC_APPROACH
       on every live object (4, 5, 6, 11) with the predicate true; approachingUp/Dn are the predicate of T+/T-
       whatever its state (a Touched T can be Approaching for M23's D check). stBar is not touched (M06 owns it;
       the derived state is "reason code only").
AI-K7  The d_app fallback never binds (MATH AI-7, DOL AI-12): pPrior is na only when d is na (A invalid), and then
       d <= d_app is false too, so the object reads 4. Implemented as written; bound cases are counted.
AI-K8  Ring window: ARCH "the last 500 confirmed bars after warm-up" (bars) vs RT_pine's slot form (bar_index % 500,
       which keeps stale slots when the engine skipped bars) vs "the last 500 engine bars". Default: bar_index
       window [t-499, t] ["m17_ring_window": "bars" | "engine"]. Identical while the engine runs every bar.
AI-K9  The ring includes bar t's own values when DS is computed (MATH F-33 spec-fill; ref_s10 default).
AI-K10 DS on a bar that is not warm: ARCH only says "DS - while #R < 100". SUT-R (with ref_s10) gives DS only on
       warm engine bars; identical unless `warm` falls back to false after it was true.
AI-K11 eta* (ruled: ARCH §20.2 R-18; MATH F-33 corrected): logit(clamp(pPrior, 1e-6, 1 - 1e-6)) in both cells, the
       default ("dol", ref_s10's default). "arch" = the pre-ruling form (RESEARCH eta directly), within ~1e-12;
       float rounding can reorder exact ring ties only ["m17_eta_form": "dol" | "arch"]. (Verifier fix: the default
       was "arch".)
AI-K12 MATH F-33's text says binary_search_leftmost; ARCH §8.4 and DOL §9/AI-6 correct it to rightmost + equality
       fix. ARCH: #{x <= v} = bisect_right ["m17_ds_count": "raw" | "tv9_fix" (DOL's Pine form with nine-digit
       `<=`)].
AI-K13 ETA50 timing and input: ARCH §8.5 heads "Detailed/Debug only" and puts ETA50 in that section, while §4.2
       E10 lists ETA50 apart from the gated geometry and BUILD_PLAN S10 lists etaUp/etaDn as interfaces. ETA50 is
       computed on every engine bar (M17OutX.etaUp/etaDn) and copied into `geom` in Detailed/Debug. ARCH writes
       p0(d, H'), DOL §10.6 p0(d~, H'): identical results (d < 0.25 gives 5 either way, d > 6 gives "> 120").
       "> 120 bars" is ETA50_GT120 = 999 (the S10 export code), no target None.
AI-K14 First-touch geometry uses the raw d of T+ and T- (ARCH §8.5 "best targets at distances a, b"), not d~; it
       needs both targets (NaN otherwise). "The last bar" = the last confirmed engine bar (barstate.islast on a
       closed history, or islastconfirmedhistory before a real-time bar), the bar Phase C's V1 uses.
AI-K15 Role-1 probe while T is a retained incumbent above 6 ATR: DOL AI-5 covers only "below 0.25"; ARCH §10.2's
       "always probed" is false in both cases. SUT-R issues no role-1 probe while T is outside [0.25, 6]
       (bucket_of is undefined there), and other candidates still take that bucket.
AI-K16 Probe candidate population: ARCH §10.2 "nearest Active candidate", the scaffold "nearest Active", DOL §10.3
       "nearest eligible". DOL's (consistent with AI-K4); nearest = smallest d, ties smaller key.
AI-K17 Which outcome's OE50 shift feeds p_disp: ARCH §10.3 / §10.4 keep one set of per-bucket sums (n_b, K_b, E_b)
       over all probes, i.e. O5. f_shift(es, Outcome.O5, b) for every candidate; the bucket is b(d~), so a
       retained incumbent below 0.25 uses bucket 1 and one above 6 bucket 7.
AI-K18 tgtChgWhy numbering (ARCH names the causes in VALIDATION_PLAN X-WHY, never numbers them): WHY_FIRST 1 (a
       target where the side had none), WHY_LIFECYCLE 2 (an M06 event of t moved the incumbent out of the live
       states: 7b, 8, 12, 13 by HOLE, ...), WHY_EJECT 3 / WHY_TRIM 4 (M04 events 13 / 14 of t), WHY_BAND 5 (still
       live but outside the retention band), WHY_CHALLENGER 6, WHY_UNEXPLAINED 7 (gone with no event; counted, X-WHY
       wants 0). The probe maps these numbers (AI-R2).
AI-K19 Dynamic reason bits (ruled: ARCH §20.2 R-14). M17 writes RC_APPROACH and RC_IMMINENT (ARCH §6.2 row 4 <-> 5),
       RC_PRIOR_SWEEP (AI-K25) and RC_ROUTE_FVG/_POOL/_RANGE/_PROT on T only (AI-K26); each is cleared and rewritten
       on every lqPool object every engine bar (verifier addition). RC_FRESH ("confT in the current or previous
       trading day of M12's tdIdx; the UTC date with no template") is written since the rulings follow-up
       (2026-12-10) on every lqPool object: fresh() = trading_day_index(confT - 1 ms, M12Out.tdTpl) >=
       M12Out.tdIdx - 1 (ARCH §20.2 R-84: a level's trading day is that of its confirming bar; confT is a
       time_close, the next bar's first instant; sutr_types.trading_day_index: the template's day roll, weekdays;
       crypto and no template the UTC date). An M12Out without tdIdx raises NotImplementedError; a bar
       without bo.m12 (unit fixtures) leaves the bit unset and is counted (freshNoM12).
AI-K20 The prior source can flip within a run after warm-up when lvr becomes na (RESEARCH -> NONE), which ARCH §8.4
       says cannot happen ("the source is fixed for the run"). Not special-cased; counted (cellFlipsWarm).
AI-K21 Asset class: ARCH §8.2 applies the root sets only when syminfo.type == "futures" (ruled: ARCH §20.2 R-22).
       sutr_types.asset_class applies that clause since the rulings follow-up (2026-12-10; it used to omit it), and
       asset_class_arch is that function. f_pPrior reads the class from ctx.sym; bars where bo.m02.assetClass differs
       are still counted (classMismatch; 0 when M02 uses sutr_types.asset_class).
AI-K22 Classic zone (ARCH §13.2, DOL §8.4): "the leading destination, with a 2-bar challenger whatever the mode";
       "with no leading side it keeps the previous side while that target lives, else it is hidden". SUT-R: the
       zone shows T of its side; a different leading side takes over after leading 2 consecutive engine bars
       (immediately when nothing is shown or the shown side has no T); with no leading side the side is kept while
       its T exists. The state is updated on every engine bar whatever the Look and whether a scenario is live
       (case 1, the live scenario's target, is M25's choice at render time).
       R-106 item 5 (2026-12-16) makes this hold the target of the Clean view too (`m17.czSide`): the engine exports
       classicSide as the data-window plot "DOL side -1/0/+1 [K2·L4]" and czCh / czChSide (count, side of the
       challenger after this bar) as probe fields (R-106 item 9). Checked word by word against VALIDATION_PLAN DEV-56
       P6-S1 clause (iii) (G4, 2026-12-17): "the leading side is shown; another leading side takes over after 2
       consecutive engine bars, and at once when nothing is shown or the shown side has no T; with no leading side, the
       shown side is kept while its T exists" = the four branches of _classic; equal priors give leadSide 0 (F-31),
       so they keep the shown side and reset the challenger (tests/test_r106_engine.py replays it independently).
       SUPERSEDED for the shown target by R-142 (2026-12-18; AI-K27): _classic is still replayed on every bar and
       exported as r19Side, czCh and czChSide, because VALIDATION_PLAN RT-21 compares the two rules.
AI-K27 R-142 readings. (a) Steps 3-4 compare with this module's operators (tv9 by default, R-72): the lead test is
       round9(p_rival) >= round9(p_shown + 0.20). (b) "Its near price stored at the end of each engine bar's E10" is
       dolLv.price after the hold step, so a price M06 moved at E3 of t (a Z4 crop) is first tested on t + 1. (c) The
       window of step 1 is M06's (all bars since the previous engine bar, at most 500 back; R-7, R-56), kept in M17's
       own lastBar. (d) An object that moved from lqPool to imPark has "left lqPool" (removed, 3), whatever its d.
AI-K28 R-144's per-object flag is a set of flagged frozen keys (kind, keyTk, formT), not a field of Liq: "never shown
       again" then also holds for an object that leaves the registry and is registered again under the same key. A
       per-object flag would forget it; the two can differ only on such a re-entry.
AI-K23 Comparisons: TradingView rounds float comparison operands to 9 digits, PineTS (SUT-P) does not. Ruled by
       ARCH §20.2 R-72: tv9 by default, raw = the PineTS diagnostic ["m17_compare": "tv9" | "raw"]; the rank sort
       and the binary search are built-ins and stay on raw floats; DS's equality fix is an operator, so
       "m17_ds_count" defaults to "tv9_fix".
       Phi is the Numerical Recipes erfc (MATH F-28) ["m17_phi": "nr" | "exact"].
AI-K25 RC_PRIOR_SWEEP (R-14, DOL §12.3): a bo.m06 event of any object with toSt 7 (7b) or 8 on side s within the
       last 24 engine bars, bar t included (the engine bar counter, not bar_index), sets the bit on every lqPool
       object of side s (the predicate is per side; R-14 names no narrower scope).
AI-K26 RC_ROUTE_* (R-14, DOL §7.3) on T only: route = the open interval between C_t and P_T; counted objects are lqPool
       objects in {4, 5, 6, 11} other than T: _FVG opposing FVGs (KD_FVG_DN for +1, KD_FVG_UP for -1) by near
       edge, _POOL same-side point kinds, _RANGE KD_RNG_H/L; _PROT M03's protH/protL inside the route. A bit is set
       when its count is >= 1; the counts are in M17OutX.route. RC_ROUTE_BREAK is M12's readout (DOL §12.3).
AI-K24 dTk is the absolute distance in ticks, round(abs(P - C)/mintick) (DOL §12.1 field 4 "192 ticks"); ARCH
       names the field without a formula. dAtr/dTk/pPrior are cached on every lqPool object, imPark is not ranked
       and keeps its caches (a parked zone lies beyond 10 atrE > 6 ATR).
R-67 START-POINT EXPORT (ARCH §20.2 R-67, R-93; record-only, it changes no output): r67_export() writes, per side,
       the selection inputs (displayed T, the nearest in-band live candidate c_sigma, F-30b's challenger kappa) as
       SEL_FIELDS tuples and the near set (every live lqPool object with d <= 6.6) as NEAR_FIELDS tuples into
       M17OutX (selT, selC, selK, chalKey, near; ch = chalCount). It runs after step 4 (states final for E10).
       c_sigma is R-17's rank 1 by R-93 (both priors fall strictly with d); bars where they differ are counted
       (r67CMismatch). Unchanged tuples are shared between bars (r67Prev) to keep the per-bar record small.

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_ranking.py -v
"""
from __future__ import annotations

import bisect
import math
import operator
import os
import sys
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P5_REF = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5_REF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import ref_s10_prior as S10  # noqa: E402  (Phase 5 S10 prior reference; VALIDATION_PLAN §1.1 allows importing it)
import refcommon as rc  # noqa: E402  (round9: TradingView's nine-digit comparison)
from sutr_lifecycle import _window_extremes  # noqa: E402  (R-7 / R-56 window, the one M06's sweep test uses)
from sutr_types import (  # noqa: E402
    APPROACH_P, BAND_HI, BAND_LO, CHALLENGER_BARS, DS_MIN_VALUES, DS_RING_BARS,
    IMMINENT_ATR, KD_FVG_DN, KD_FVG_UP, KD_RNG_H, KD_RNG_L, LIVE_TARGET_STATES, P_DISP_CLAMP,
    RC_APPROACH, RC_FRESH, RC_IMMINENT, RC_PRIOR_SWEEP, RC_ROUTE_FVG, RC_ROUTE_POOL, RC_ROUTE_PROT, RC_ROUTE_RANGE,
    SIGMA1, ZONE_KINDS, AssetClass,
    BarOutputs, BarView, EngineState, Key, Liq, LiqState, M17Last, M17Out, M17State, Mode, NaN, Outcome, PriorCell,
    RunContext, SymbolInfo, asset_class, bucket_of, has_bit, isna, pine_round, set_bit, trading_day_index,
)

# ---- constants (the ones not in sutr_types) -------------------------------------------------------------------------
RETAIN_LO, RETAIN_HI = 0.0, 6.6      # incumbent retention 0 <= d <= 6.6 (ARCH §20.2 R-16; DOL §8.3; AI-K1)
LEAD_EPS = 1e-6                      # strict margin of the challenger and the leading side (ARCH §8.3; F-31)
CLASSIC_CHAL_BARS = 2                # Classic zone side challenger, any mode (ARCH §13.2)
HOLD_DELTA = 0.20                    # R-142 step 3: the prior lead a rival needs over the shown target
ELIG_EXPORT = 10                     # R-148: members exported per side while T of that side is flagged
ETA50_GT120 = 999                    # "> 120 bars" (the S10 export code; AI-K13)
PRIOR_SWEEP_BARS = 24                # RC_PRIOR_SWEEP window in engine bars (ARCH §20.2 R-14; DOL §12.3; AI-K25)
_M17_DYN_BITS = (RC_FRESH, RC_APPROACH, RC_IMMINENT, RC_PRIOR_SWEEP, RC_ROUTE_FVG, RC_ROUTE_POOL, RC_ROUTE_RANGE,
                 RC_ROUTE_PROT)      # the dynamic bits M17 clears and rewrites every engine bar (ARCH §20.2 R-14)
RESEARCH_CLASSES = (AssetClass.EQIDX, AssetClass.ENERGY)
RESEARCH_TF_MAX_SEC = 900            # chart TF <= 15 min (ARCH §8.2; MATH F-05 timeframe.in_seconds() <= 900)
RESEARCH_H = 60
#: a VALIDATED cell table with zero rows (BUILD_PLAN S10 "a future export slot"): (class, tf group <= 15m, H) -> curve
VALIDATED_CELLS: Dict[Tuple[int, bool, int], Any] = {}

# tgtChgWhy cause codes (VALIDATION_PLAN X-WHY; numbers SUT-R's, AI-K18)
WHY_NONE, WHY_FIRST, WHY_LIFECYCLE, WHY_EJECT, WHY_TRIM, WHY_BAND, WHY_CHALLENGER, WHY_UNEXPLAINED = range(8)
WHY_NAMES = {WHY_NONE: "none", WHY_FIRST: "first", WHY_LIFECYCLE: "lifecycle", WHY_EJECT: "eject",
             WHY_TRIM: "trim", WHY_BAND: "band", WHY_CHALLENGER: "challenger", WHY_UNEXPLAINED: "unexplained"}

# dolWhy (ARCH §20.2 R-142; the numbers are the ruling's): the cause of the last change of the shown target
DW_NONE, DW_FIRST, DW_REACHED, DW_REMOVED, DW_BAND, DW_REPLACED = range(6)
DW_NAMES = {DW_NONE: "none", DW_FIRST: "first", DW_REACHED: "reached", DW_REMOVED: "removed", DW_BAND: "band",
            DW_REPLACED: "replaced"}
# R-147's <reason> of a removal (dolWhy 3)
RM_NONE, RM_GAP, RM_CROWDED, RM_INVALID = range(4)

#: scenario keys that switch a reading (first value = default)
OPTIONS: Dict[str, Tuple[Any, ...]] = {
    "m17_compare": ("tv9", "raw"),            # AI-K23 (R-72: tv9 default)
    "m17_phi": ("nr", "exact"),               # AI-K23 (MATH F-28)
    "m17_eta_form": ("dol", "arch"),          # AI-K11 (R-18: logit of the clamped pPrior in both cells)
    "m17_ring_window": ("bars", "engine"),    # AI-K8
    "m17_ds_count": ("tv9_fix", "raw"),       # AI-K12 (R-72: the equality fix is an operator)
    "m17_verify_ds": (False, True),           # brute-force DS check on every bar (tests, smoke)
    "m17_hold": ("r142", "r19"),              # AI-K27: the shown target's hold (R-142; "r19" = the superseded side hold,
                                              # kept for VALIDATION_PLAN RT-21 only)
    "m17_prior_cell": ("arch", "none"),       # ablation: "none" forces ARCH §8.2's NONE cell (p0) on every bar
}

_OPS: Dict[str, Callable[[float, float], bool]] = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
                                                   ">=": operator.ge, "==": operator.eq}
_LIVE = frozenset(int(s) for s in LIVE_TARGET_STATES)
_ST_ACTIVE, _ST_APPROACHING = int(LiqState.ACTIVE), int(LiqState.APPROACHING)


def option(ctx: RunContext, name: str) -> Any:
    """The scenario value of a reading switch (OPTIONS), validated."""
    allowed = OPTIONS[name]
    v = (ctx.scenario or {}).get(name, allowed[0])
    if v not in allowed:
        raise ValueError(f"scenario {name!r} must be one of {allowed}, got {v!r}")
    return v


def _cmp(a: float, op: str, b: float, mode: str) -> bool:
    """A Pine comparison on floats: False when either side is na (MATH §0.3); under 'tv9' both operands are rounded to
    nine fractional digits first (refcommon.round9, TradingView TYPE 414)."""
    if isna(a) or isna(b):
        return False
    if mode == "tv9":
        a, b = float(rc.round9(a)), float(rc.round9(b))
    return _OPS[op](float(a), float(b))


def _clamp(x: float, lo: float, hi: float) -> float:
    """Pine math.min(math.max(x, lo), hi); na stays na."""
    if isna(x):
        return NaN
    return min(max(float(x), lo), hi)


def _key(x: Optional[Liq]) -> Optional[Key]:
    return None if x is None else x.key()


# =====================================================================================================================
# The prior (ARCH §8.2; MATH F-28, F-29; M21 read API)
# =====================================================================================================================


def asset_class_arch(sym: SymbolInfo) -> AssetClass:
    """ARCH §8.2 / MATH F-05: the root sets apply only when syminfo.type == "futures" (AI-K21). Since the R-22
    follow-up this is sutr_types.asset_class itself; the name stays for callers."""
    return asset_class(sym)


def research_static(ctx: RunContext, H: int) -> bool:
    """The lvr-free part of the RESEARCH clause: class in {EQIDX, ENERGY}, chart TF <= 15 min, H = 60."""
    return (asset_class_arch(ctx.sym) in RESEARCH_CLASSES and int(ctx.tfSec) <= RESEARCH_TF_MAX_SEC
            and int(H) == RESEARCH_H)


def prior_cell(ctx: RunContext, lvr: float, H: int) -> PriorCell:
    """ARCH §8.2: RESEARCH if the static clause holds and lvr is valid (finite), else NONE. No VALIDATED row exists
    (VALIDATED_CELLS is empty at launch); a row would need its curve, which no export has produced. Scenario key
    "m17_prior_cell" = "none" (SUT-R ablation switch, integration; not an ARCH input) forces NONE on every bar, for
    the "with / without the RESEARCH prior" comparisons of VALIDATION_PLAN §2; the default "arch" is the rule above."""
    if option(ctx, "m17_prior_cell") == "none":
        return PriorCell.NONE
    cls = asset_class_arch(ctx.sym)
    if (int(cls), int(ctx.tfSec) <= RESEARCH_TF_MAX_SEC, int(H)) in VALIDATED_CELLS:
        raise NotImplementedError("a VALIDATED prior cell needs an exported curve (ARCH §8.2 export protocol)")
    lvr_ok = not isna(lvr) and math.isfinite(float(lvr))
    return PriorCell.RESEARCH if (research_static(ctx, H) and lvr_ok) else PriorCell.NONE


def _priors(ctx: RunContext, d: Sequence[float], lvr: float, H: int) -> Tuple[np.ndarray, PriorCell]:
    """Vectorised pPrior of distances d (raw, unclamped; clamped inside to d~) and the bar's cell."""
    cell = prior_cell(ctx, lvr, H)
    res = cell == PriorCell.RESEARCH
    arr = np.asarray(list(d), dtype=np.float64)
    if arr.size == 0:
        return arr, cell
    p = S10.f_pPrior(arr, float(lvr) if res else 0.0, res, H, option(ctx, "m17_phi"))
    return np.asarray(p, dtype=np.float64).reshape(-1), cell


def approach_distance(ctx: RunContext, lvr: float, H: int) -> float:
    """ARCH §20.2 R-90 / MATH AI-16: the live N11 threshold, the largest d~ in [0.25, 6] with pPrior(d~) >= 0.5 under
    the active prior cell (pPrior falls with d~ on [0.25, 6] in both cells). na when even d~ = 0.25 is below 0.5;
    6.0 when every d~ <= 6 approaches. Bracketed on a 0.05 grid, then refined three times on 101-point grids
    (resolution ~5e-6 ATR; the text shows one decimal)."""
    lo_, hi_ = BAND_LO, BAND_HI
    grid = np.linspace(lo_, hi_, int(round((hi_ - lo_) / 0.05)) + 1)
    p, _ = _priors(ctx, grid, lvr, H)
    ok = np.flatnonzero(p >= 0.5)
    if ok.size == 0:
        return NaN
    j = int(ok[-1])
    if j == len(grid) - 1:
        return float(hi_)
    a, b = float(grid[j]), float(grid[j + 1])
    for _ in range(3):
        g = np.linspace(a, b, 101)
        q, _ = _priors(ctx, g, lvr, H)
        k = int(np.flatnonzero(q >= 0.5)[-1])
        a, b = float(g[k]), float(g[min(k + 1, 100)])
    return a


def f_pPrior(ctx: RunContext, d: float, lvr: float, H: int) -> Tuple[float, int]:
    """M21 read API (ARCH §3.1 row 21): the K3 frozen prior of a candidate at distance d [ATR] and its PriorCell.

    RESEARCH: eta = 1.548 - 1.053 ln d~ - 0.174 (ln d~)^2 - 0.573 lvr, p = 1/(1 + e^-eta); NONE: p0(d~, H) =
    2 Phi(-d~ / (0.625 sqrt H)), uncapped, Phi by the Numerical Recipes erfc (MATH F-28); d~ = clamp(d, 0.25, 6) in
    both cells (RT_math M-12). d na -> (NaN, cell)."""
    p, cell = _priors(ctx, [NaN if isna(d) else float(d)], lvr, H)
    return float(p[0]), int(cell)


def eta_star(ctx: RunContext, d: float, lvr: float, H: int) -> float:
    """eta* of a target at distance d (MATH F-33; ARCH §20.2 R-18; AI-K11): logit(clamp(pPrior, 1e-6, 1 - 1e-6))
    in both cells ('dol', default); 'arch' = RESEARCH eta directly, NONE logit(clamp(p0)). na -> NaN."""
    if isna(d):
        return NaN
    cell = prior_cell(ctx, lvr, H)
    res = cell == PriorCell.RESEARCH
    e = S10.f_eta(np.array([float(d)]), float(lvr) if res else 0.0, res, H, option(ctx, "m17_phi"),
                  option(ctx, "m17_eta_form"))
    return float(np.asarray(e).reshape(-1)[0])


def eta50(ctx: RunContext, d: float) -> Optional[int]:
    """ETA50 (MATH F-35; ARCH §8.5): the smallest H' in {5, 10, 20, 40, 60, 80, 100, 120} with p0(d~, H') >= 0.5;
    ETA50_GT120 for "> 120 bars"; None when there is no target."""
    if isna(d):
        return None
    v = float(np.asarray(S10.eta50(np.array([float(d)]), option(ctx, "m17_phi"),
                                   "tv9" if option(ctx, "m17_compare") == "tv9" else "raw")).reshape(-1)[0])
    if v != v:
        return None
    return ETA50_GT120 if v == S10.ETA_GT120 else int(v)


def approaching(p: float, d: float, d_app: float, mode: str = "raw") -> Tuple[bool, bool]:
    """F-32 / ARCH §8.3: (Approaching, fallback used). pPrior >= 0.5; when pPrior is na, d <= 0.33 H^0.57."""
    if isna(p):
        return _cmp(d, "<=", d_app, mode), True
    return _cmp(p, ">=", APPROACH_P, mode), False


def p_disp(ctx: RunContext, es: EngineState, x: Liq) -> float:
    """ARCH §10.3: clamp(pPrior + shift_{b(d~)}, 0.01, 0.99), the shift from M21's read API (edge E-1; AI-K17).
    Raises NotImplementedError while no M21 provider exists (sutr_engine.Registry)."""
    if x is None or isna(x.pPrior) or isna(x.dAtr):
        return NaN
    b = bucket_of(_clamp(x.dAtr, BAND_LO, BAND_HI), option(ctx, "m17_compare"))
    shift = ctx.api("M21", "f_shift")(es, int(Outcome.O5), b)
    return _clamp(x.pPrior + float(shift), P_DISP_CLAMP[0], P_DISP_CLAMP[1])


# =====================================================================================================================
# The Draw Score ring (ARCH §8.4; RT_pine P-5; DOL §9; MATH F-33)
# =====================================================================================================================


def draw_score(sorted_ring: Sequence[float], eta: float, count: str = "raw") -> Optional[int]:
    """DS = round_half_up(100 #{x <= eta} / #R) against a sorted mirror; None ("DS -") while #R < 100 or eta na.
    #{x <= eta} = bisect_right ('raw'), or DOL §9's rightmost + equality fix with a nine-digit `<=` ('tv9_fix')."""
    n = len(sorted_ring)
    if isna(eta) or n < DS_MIN_VALUES:
        return None
    c = bisect.bisect_right(sorted_ring, float(eta)) if count == "raw" else S10.count_le(sorted_ring, float(eta),
                                                                                          "tv9_fix")
    return S10.ds_round(c, n, "half_up")


def ds_of(ctx: RunContext, es: EngineState, bo: BarOutputs, x: Liq) -> Optional[int]:
    """DS of any pool object after E10 of the same bar (R-146, R-165 (b)): its own prior ranked on the unchanged ring,
    as step_m17 does for a shown target that is not T of its side; None while the ring is not warm."""
    st = es.m17
    if not isinstance(st, M17StateX) or not bool(bo.m01.warm):
        return None
    return draw_score(st.dsSorted, eta_star(ctx, x.dAtr, bo.m02.lvr, int(ctx.H)), option(ctx, "m17_ds_count"))


def _mirror_remove(m: List[float], v: float) -> None:
    if isna(v):
        return
    k = bisect.bisect_left(m, v)
    if k >= len(m) or m[k] != v:
        raise AssertionError(f"Draw Score mirror out of sync: {v!r} not found")
    del m[k]


def _mirror_insert(m: List[float], v: float) -> None:
    if not isna(v):
        bisect.insort_right(m, float(v))


# =====================================================================================================================
# State and outputs (subclasses of the sutr_types contract)
# =====================================================================================================================


@dataclass
class HoldOut:
    """R-142 / R-148: what the hold step of one engine bar decided and read (record and M24 / M25 input). The numbers
    are copies of this bar's values; the Liq references are valid while the bar is processed."""
    changed: bool = False                   # the shown target changed on this bar
    why: int = DW_NONE                      # dolWhy after the bar (the cause of the LAST change)
    reason: int = RM_NONE                   # R-147's reason of the last change when its cause is DW_REMOVED
    side: int = 0                           # czSide after the bar
    target: Optional[Liq] = None            # dolLv after the bar
    hCh: int = 0
    dolP1: float = NaN                      # dolLv's near price stored at the end of this bar's E10
    startB: Optional[int] = None            # bar_index the hold started on (None without a shown target)
    startN: Optional[int] = None            # and its engine-bar count
    chgN: Optional[int] = None              # engine-bar count of the last change
    prevKey: Optional[Key] = None           # dolLv of t-1
    prevSide: int = 0
    prevObj: Optional[Liq] = None           # its object (names; it may have left the pool)
    prevP1: float = NaN                     # dolP1 of t-1, the price step 1 tested
    prevLive: bool = False                  # still in lqPool in a live state on t
    prevD: float = NaN                      # its raw d and pPrior on t (NaN when not live)
    prevP: float = NaN
    reached: bool = False                   # step 1 ended the hold on this bar (class 9 before R-125 and R2)
    hitKey: Optional[Key] = None            # the key that got dolHit on this bar
    hitN: int = 0                           # objects flagged so far
    cand: Dict[int, Optional[Liq]] = field(default_factory=lambda: {1: None, -1: None})   # c_sigma of steps 3-4
    rival: Optional[Liq] = None             # step 3's rival (None when step 3 did not run or found none)
    rivalP: float = NaN
    rank1: Dict[int, Optional[Liq]] = field(default_factory=lambda: {1: None, -1: None})  # F-30b's c (R-150)
    eligN: Dict[int, Optional[int]] = field(default_factory=lambda: {1: None, -1: None})  # only while T is flagged
    elig: Dict[int, Tuple[Tuple[Key, float], ...]] = field(default_factory=lambda: {1: (), -1: ()})


@dataclass
class M17StateX(M17State):
    hold: Optional[HoldOut] = None          # R-142 state as of the last engine bar (dolLv, czSide, dolP1, hCh, dolWhy)
    dolHit: set = field(default_factory=set)   # R-144's per-object flag as the set of flagged frozen keys (AI-K28)
    lastBar: Optional[int] = None           # bar_index of the last engine bar (step 1's window)
    holdChanges: Dict[int, int] = field(default_factory=lambda: {k: 0 for k in DW_NAMES})   # changes by dolWhy
    dsRingBar: Deque[int] = field(default_factory=lambda: deque(maxlen=DS_RING_BARS))   # stamp of each dsRing entry
    engineBars: int = 0                     # engine bars seen (the 'engine' ring window counts these)
    classicSide: int = 0                    # side the Classic zone shows (0 hidden)
    classicChalSide: int = 0                # side currently challenging it
    rankViolBars: int = 0                   # S10: bars on which rank order != distance order (0)
    unexplained: int = 0                    # X-WHY: T changes without a cause (0)
    fallbackBound: int = 0                  # AI-K7: Approaching decided by the d_app fallback (0)
    cellFlipsWarm: int = 0                  # AI-K20: prior-cell changes after warm-up
    lastCellWarm: Optional[int] = None
    classMismatch: int = 0                  # AI-K21: bars where bo.m02.assetClass != the ARCH class
    dsVerifyMismatch: int = 0               # m17_verify_ds: DS != brute force over the ring (0)
    lastSweepEng: Dict[int, Optional[int]] = field(default_factory=lambda: {1: None, -1: None})   # engineBars of the
                                            # last same-side 7b/8 event (RC_PRIOR_SWEEP, R-14)
    freshNoM12: int = 0                     # AI-K19: engine bars without bo.m12 (unit fixtures only), RC_FRESH unset
    changes: Dict[int, int] = field(default_factory=lambda: {k: 0 for k in WHY_NAMES})   # T changes by cause
    r67CMismatch: int = 0                   # R-93 check: engine bars where c_sigma (smallest d) != F-30b's rank-1 c
    r67Prev: Dict[Any, Any] = field(default_factory=dict)   # previous R-67 export tuples (shared when unchanged)


@dataclass
class M17LastX(M17Last):
    pUpDecided: float = NaN                 # P_up = Pi(a,b) / (Pi(a,b) + Pi(b,a)), Debug only (RT_math M-23)


@dataclass
class M17OutX(M17Out):
    etaUp: Optional[int] = None             # ETA50 of T+ every engine bar (AI-K13); 999 = "> 120"
    etaDn: Optional[int] = None
    etaStarUp: float = NaN                  # eta* of T+ (the value the ring receives on warm bars)
    etaStarDn: float = NaN
    ringN: int = 0                          # #R after this bar's update
    role1: Dict[int, Optional[Key]] = field(default_factory=lambda: {1: None, -1: None})   # role-1 probe key
    rank1Key: Dict[int, Optional[Key]] = field(default_factory=lambda: {1: None, -1: None})   # c: rank-1 eligible
    rank1P: Dict[int, float] = field(default_factory=lambda: {1: NaN, -1: NaN})   # pPrior(c) (R-23 F-30b replay)
    pDispByKey: Dict[Key, float] = field(default_factory=dict)   # p_disp of every probe candidate (frozen at issue)
    classicSide: int = 0                    # czSide: the side the Clean and Classic views show ("m17_hold")
    classicTarget: Optional[Liq] = None     # dolLv: the shown target
    hold: Optional[HoldOut] = None          # R-142 (None under "m17_hold" = "r19")
    dsShown: Optional[int] = None           # R-146: DS of the shown target (= DS of its side while it is T)
    etaStarShown: float = NaN
    r19Side: int = 0                        # the superseded R-19 side hold, always replayed beside (VP RT-21)
    czCh: int = 0                           # R-19's challenger count after this bar (0-1) and its side (0 none)
    czChSide: int = 0
    retained: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # T outside the band, retained
    chalCount: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})
    rankViol: int = 0                       # violations on this bar
    nEligible: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})
    imminentUp: bool = False
    imminentDn: bool = False
    priorSweep: Dict[int, bool] = field(default_factory=lambda: {1: False, -1: False})   # RC_PRIOR_SWEEP per side
    route: Dict[int, Optional[Tuple[int, int, int, bool]]] = field(default_factory=lambda: {1: None, -1: None})
                                            # DOL §7.3 on T: (nOppFvg, nNearPool, nRange, crossProt); None without T
    approachD: float = NaN                  # N11 "needs <= x" (ARCH §20.2 R-90; MATH AI-16): the largest d~ in
                                            # [0.25, 6] with pPrior >= 0.5 under this bar's cell, lvr and H; set
                                            # while the leading side's T is not approaching (display only)
    # ARCH §20.2 R-67 / R-93 start-point export (record-only; nothing reads it), per side, as the bar leaves E10.
    # A selection input is SEL_FIELDS = (kind, keyTk, formT, wS, state, price, src) or None; a near-set member is
    # NEAR_FIELDS = (src, kind, state, price); near holds every member, sorted (the engine record applies cap K).
    selT: Dict[int, Optional[Tuple[Any, ...]]] = field(default_factory=lambda: {1: None, -1: None})  # displayed T
    selC: Dict[int, Optional[Tuple[Any, ...]]] = field(default_factory=lambda: {1: None, -1: None})  # nearest c
    selK: Dict[int, Optional[Tuple[Any, ...]]] = field(default_factory=lambda: {1: None, -1: None})  # challenger
    chalKey: Dict[int, Optional[Key]] = field(default_factory=lambda: {1: None, -1: None})   # kappa after F-30b
    near: Dict[int, Tuple[Tuple[int, int, int, float], ...]] = field(default_factory=lambda: {1: (), -1: ()})
    dInc: Dict[int, float] = field(default_factory=lambda: {1: NaN, -1: NaN})   # R-159 (c): d of T(t-1), if live in lqPool
    selX: Dict[Tuple[str, int], Tuple[Any, ...]] = field(default_factory=dict)   # ("T"/"C"/"K", side): (wT0, CE, confT)
    nearKey: Dict[int, Tuple[Any, ...]] = field(default_factory=lambda: {1: (), -1: ()})    # near, with each key


# =====================================================================================================================
# Engine functions
# =====================================================================================================================


def init_m17(ctx: RunContext) -> M17StateX:
    """Pine `var` initialisation; validates the reading switches once."""
    for k in OPTIONS:
        option(ctx, k)
    return M17StateX()


def _rank_key(x: Liq) -> Tuple[float, float, Key]:
    """DOL §8.2: pPrior descending, ties smaller d, then smaller key (AI-K3)."""
    return (-float(x.pPrior), float(x.dAtr), x.key())


def _in_band(d: float, mode: str) -> bool:
    return _cmp(d, ">=", BAND_LO, mode) and _cmp(d, "<=", BAND_HI, mode)


def _retained(d: float, mode: str) -> bool:
    """ARCH §20.2 R-16: 0 <= d <= 6.6, d = 0 included; d na is not retained (Pine comparisons with na are false)."""
    return _cmp(d, ">=", RETAIN_LO, mode) and _cmp(d, "<=", RETAIN_HI, mode)


def fresh(conf_t: Optional[int], td_now: int, td_tpl: Optional[str]) -> bool:
    """RC_FRESH (ARCH §20.2 R-14, R-84; DOL §12.3; AI-K19): the trading day of the level's confirming bar,
    trading_day_index(confT - 1 ms), is the current or the previous trading day of M12's index (tdIdx - 1 or later).
    confT is a time_close, so the - 1 ms puts a level confirmed exactly at a day roll (crypto 00:00 UTC, CME 18:00
    ET, FX 17:00 New York) in the day that is ending."""
    if conf_t is None or isna(conf_t):
        return False
    return trading_day_index(int(conf_t) - 1, td_tpl) >= td_now - 1


def _td_now(st: "M17StateX", bo: BarOutputs) -> Tuple[Optional[int], Optional[str]]:
    """(tdIdx, tdTpl) of this bar from M12 (E1 of the same bar). M12 runs on every engine bar, so bo.m12 is missing
    only in unit fixtures that skip it: then RC_FRESH stays unset and the bar is counted (freshNoM12). An M12Out
    without tdIdx is an unimplemented interface (README rule 4)."""
    m12 = bo.m12
    if m12 is None:
        st.freshNoM12 += 1
        return None, None
    td = getattr(m12, "tdIdx", None)
    if td is None:
        raise NotImplementedError("M17 RC_FRESH (ARCH §20.2 R-14) needs M12Out.tdIdx and tdTpl, M12's trading-day "
                                  "index (sutr_types.trading_day_index); the M12 provider (sutr_sessions.py) did "
                                  "not set it")
    return int(td), getattr(m12, "tdTpl", None)


def _death_cause(key: Key, live_obj: Optional[Liq], bo: BarOutputs) -> int:
    """Why the incumbent of t-1 is not retained at t (AI-K18). M04 (E6) acts after M06 (E3), so its event wins."""
    if live_obj is not None:
        return WHY_BAND
    if bo.m04 is not None:
        for e in reversed(bo.m04.events):
            if e.key == key and int(e.toSt) not in _LIVE:
                return WHY_EJECT if int(e.toSt) == int(LiqState.INVALIDATED) else (
                    WHY_TRIM if int(e.toSt) == int(LiqState.EXPIRED) else WHY_LIFECYCLE)
    if bo.m06 is not None:
        for e in reversed(bo.m06.events):
            if e.key == key and int(e.toSt) not in _LIVE:
                return WHY_LIFECYCLE
    return WHY_UNEXPLAINED


def _select_side(ctx: RunContext, st: M17StateX, side: int, pool: List[Liq], bo: BarOutputs, out: M17OutX,
                 mode: str) -> Optional[Liq]:
    """ARCH §8.3 / DOL §8.1-§8.3 for one side; writes rank and the change bookkeeping; returns the new T."""
    n_ch = CHALLENGER_BARS[Mode(ctx.mode)]
    live = [x for x in pool if x.side == side and int(x.st) in _LIVE]
    elig = sorted((x for x in live if _in_band(x.dAtr, mode)), key=_rank_key)   # na d is never in band
    out.nEligible[side] = len(elig)
    c = elig[0] if elig else None
    out.rank1Key[side] = _key(c)                     # ARCH §20.2 R-23: exported for the MATH F-30b replay
    out.rank1P[side] = c.pPrior if c is not None else NaN
    prev = st.bestUp if side == 1 else st.bestDn
    prev_key = _key(prev)
    why = WHY_NONE
    inc: Optional[Liq] = None
    if prev is not None:
        found = next((x for x in live if x.key() == prev_key), None)
        if found is not None:
            out.dInc[side] = NaN if found.dAtr is None else float(found.dAtr)
        if found is not None and _retained(found.dAtr, mode):
            inc = found
        else:
            why = _death_cause(prev_key, found, bo)
    if inc is None:
        # rule 1 (incumbent death) or no incumbent: T := c at once (rule 4: c is eligible), counter reset
        T = c
        st.chalKey[side], st.chalCount[side] = None, 0
        if prev is None and c is not None:
            why = WHY_FIRST
    else:
        T = inc
        if c is not None and c.key() != inc.key() and _cmp(c.pPrior, ">", inc.pPrior + LEAD_EPS, mode):
            if st.chalKey[side] == c.key():
                st.chalCount[side] += 1
            else:
                st.chalKey[side], st.chalCount[side] = c.key(), 1
            if st.chalCount[side] >= n_ch:
                T, why = c, WHY_CHALLENGER
                st.chalKey[side], st.chalCount[side] = None, 0
        else:
            st.chalKey[side], st.chalCount[side] = None, 0
    out.chalCount[side] = st.chalCount[side]
    # rank: the eligible set plus a retained incumbent outside the band (DOL §8.1; AI-K2)
    ranked = list(elig)
    if T is not None and not any(x is T for x in ranked):
        ranked.append(T)
        ranked.sort(key=_rank_key)
        out.retained[side] = True
    for r, x in enumerate(ranked, 1):
        x.rank = r
    out.ranks[side] = [x.key() for x in ranked]
    # S10 assert: rank order = distance order (a pair with p_i > p_j and d_i > d_j is a violation)
    viol = 0
    for a_i in range(len(ranked)):
        for b_i in range(a_i + 1, len(ranked)):
            xa, xb = ranked[a_i], ranked[b_i]
            if xa.dAtr > xb.dAtr and xa.pPrior > xb.pPrior:
                viol += 1
    out.rankViol += viol
    # change bookkeeping (X-WHY; alert 8)
    if _key(T) != prev_key:
        if why == WHY_NONE:          # cannot happen by construction; recorded rather than hidden
            why = WHY_UNEXPLAINED
        out.tgtChgWhy[side] = why
        st.changes[why] += 1
        if why == WHY_UNEXPLAINED:
            st.unexplained += 1
        out.newLead[side] = T is not None
    return T


def route_counts(T: Liq, C: float, pool: Sequence[Liq], m03: Any, mode: str = "raw") -> Tuple[int, int, int, bool]:
    """DOL §7.3 path resistance of a target T (ARCH §20.2 R-14; AI-K26): the route is the open price interval
    between C_t and P_T. nOppFvg = live opposing FVGs (bearish KD_FVG_DN for side +1, bullish KD_FVG_UP for side -1)
    whose near edge (`price`) lies inside it; nNearPool = live same-side point candidates inside it (any d); nRange =
    live range-box edges (KD_RNG_H/L) inside it; crossProt = M03's protected reference (protH for +1, protL for -1)
    inside it. "Live" = st in {4, 5, 6, 11}; lqPool only (imPark lies beyond 10 atrE); T itself is never counted."""
    if isna(C) or isna(T.price):
        return 0, 0, 0, False
    lo, hi = min(C, T.price), max(C, T.price)

    def inside(px: float) -> bool:
        return _cmp(px, ">", lo, mode) and _cmp(px, "<", hi, mode)

    opp = KD_FVG_DN if T.side > 0 else KD_FVG_UP
    n_fvg = n_pool = n_rng = 0
    for x in pool:
        if x is T or int(x.st) not in _LIVE or not inside(x.price):
            continue
        n_fvg += int(x.kind == opp)
        n_pool += int(x.side == T.side and x.kind not in ZONE_KINDS)
        n_rng += int(x.kind in (KD_RNG_H, KD_RNG_L))
    prot = NaN if m03 is None else (m03.protH if T.side > 0 else m03.protL)
    return n_fvg, n_pool, n_rng, inside(prot)


def _classic(st: M17StateX, lead: int, best: Dict[int, Optional[Liq]]) -> None:
    """ARCH §13.2 / DOL §8.4: the Classic zone's 2-bar side challenger (AI-K22)."""
    S = st.classicSide
    shown = best.get(S) if S != 0 else None
    if lead != 0:
        if S == 0 or shown is None:
            S, st.classicChalSide, st.classicChalCount = lead, 0, 0
        elif lead == S:
            st.classicChalSide, st.classicChalCount = 0, 0
        else:
            if st.classicChalSide == lead:
                st.classicChalCount += 1
            else:
                st.classicChalSide, st.classicChalCount = lead, 1
            if st.classicChalCount >= CLASSIC_CHAL_BARS:
                S, st.classicChalSide, st.classicChalCount = lead, 0, 0
    else:
        st.classicChalSide, st.classicChalCount = 0, 0
        if shown is None:
            S = 0
    if S != 0 and best.get(S) is None:
        S = 0
    st.classicSide = S
    st.classicKey = _key(best.get(S)) if S != 0 else None
    st.classicChalKey = _key(best.get(st.classicChalSide)) if st.classicChalSide != 0 else None


# =====================================================================================================================
# The shown-target hold (ARCH §20.2 R-142, R-144; AI-K27, AI-K28)
# =====================================================================================================================


def _hold_candidate(st: M17StateX, T: Optional[Liq], ranked: Sequence[Liq]) -> Optional[Liq]:
    """R-142 "Candidates": T of the side unless it carries dolHit; then the side's best eligible object without the
    flag in the §8.3 order (`ranked` = the eligible set in that order), at any depth, else none."""
    if T is None or T.key() not in st.dolHit:
        return T
    return next((x for x in ranked if x.key() not in st.dolHit), None)


def _hold_better(a: Liq, b: Liq, eps: float, mode: str) -> Liq:
    """a = the buy side's candidate, b = the sell side's: the higher pPrior by more than eps, else the smaller raw d,
    else +1 (R-142 step 3 with eps 0, step 4 = F-31 with 1e-6)."""
    if _cmp(a.pPrior, ">", b.pPrior + eps, mode):
        return a
    if _cmp(b.pPrior, ">", a.pPrior + eps, mode):
        return b
    return b if _cmp(b.dAtr, "<", a.dAtr, mode) else a


def _hold_reached(side: int, p1: float, hw: float, lw: float, tick: float, mode: str) -> bool:
    """R-144: high > P (buy side) or low < P (sell side), P = dolP1 on the tick grid; equality is not a hit."""
    if isna(p1):
        return False
    pr = pine_round(p1 / tick) * tick
    if mode == "raw" and min(abs(hw - pr), abs(lw - pr)) < 1e-10 and (
            abs(hw - pr) < 1e-10 if side > 0 else abs(lw - pr) < 1e-10):
        return False                                 # the product k * tick may miss the bar's literal by one ulp
    return _cmp(hw, ">", pr, mode) if side > 0 else _cmp(lw, "<", pr, mode)


def _removal_reason(key: Key, bo: BarOutputs) -> int:
    """R-147's <reason> of dolWhy 3: "data gap" (the segment break's HOLE event), "too many levels nearby" (M04 trim or
    eject), "no longer valid" (anything else)."""
    if bo.m04 is not None:
        for e in reversed(bo.m04.events):
            if e.key == key and int(e.toSt) in (int(LiqState.INVALIDATED), int(LiqState.EXPIRED)):
                return RM_CROWDED
    if bo.m06 is not None:
        for e in reversed(bo.m06.events):
            if e.key == key and int(e.toSt) not in _LIVE:
                return RM_GAP if str(getattr(e, "rule", "")) == "HOLE" else RM_INVALID
    return RM_INVALID


def _hold(ctx: RunContext, st: M17StateX, bar: BarView, bo: BarOutputs, pool: Sequence[Liq],
          best: Dict[int, Optional[Liq]], mode: str) -> HoldOut:
    """R-142's four steps on engine bar t, in the ruling's order. Reads the bar's own caches (raw d and pPrior of E10),
    dolP1 and the hold state of t-1, and the prices since the previous engine bar; nothing else (no DS, K4, HTF,
    structure, volume or level type)."""
    n_hold = CHALLENGER_BARS[Mode(ctx.mode)]         # N_hold = N_CH: 2 BALANCED, 1 FAST
    prev = st.hold if st.hold is not None else HoldOut()
    cur, side = prev.target, prev.side
    cur_key = _key(cur)
    out = HoldOut(why=prev.why, reason=prev.reason, startB=prev.startB, startN=prev.startN, chgN=prev.chgN,
                  prevKey=cur_key, prevSide=side, prevObj=cur, prevP1=prev.dolP1)
    ended = DW_NONE
    live = None
    if cur is not None:
        live = next((x for x in pool if x.key() == cur_key and int(x.st) in _LIVE), None)
        if live is not None:
            out.prevLive, out.prevD, out.prevP = True, float(live.dAtr), float(live.pPrior)
        # step 1: outcome (reads dolP1 of t-1, never the object)
        hw, lw = _window_extremes(ctx, int(bar.i), st.lastBar)
        if _hold_reached(side, prev.dolP1, hw, lw, float(ctx.sym.mintick), mode):
            ended = DW_REACHED
            st.dolHit.add(cur_key)
            out.reached, out.hitKey = True, cur_key
        # step 2: removal
        elif live is None:
            ended = DW_REMOVED
        elif not _retained(live.dAtr, mode):
            ended = DW_BAND
    st.lastBar = int(bar.i)
    # candidates (after step 1's flag)
    for s in (1, -1):
        ranked = sorted((x for x in pool if x.side == s and int(x.st) in _LIVE and _in_band(x.dAtr, mode)),
                        key=_rank_key)
        out.rank1[s] = ranked[0] if ranked else None
        T = best.get(s)
        out.cand[s] = _hold_candidate(st, T, ranked)
        if T is not None and T.key() in st.dolHit:   # R-148 / R-150: what a replay needs to re-pick c_sigma
            near = sorted(ranked, key=lambda x: (float(x.dAtr), x.key()))
            out.eligN[s] = len(near)
            out.elig[s] = tuple((x.key(), float(x.dAtr)) for x in near[:ELIG_EXPORT])
    cu, cd = out.cand[1], out.cand[-1]
    new, h_ch = None, 0
    if cur is not None and ended == DW_NONE:
        # step 3: rival
        new = live
        a = None if cu is None or cu.key() == cur_key else cu
        b = None if cd is None or cd.key() == cur_key else cd
        riv = b if a is None else a if b is None else _hold_better(a, b, 0.0, mode)
        if riv is not None:
            out.rival, out.rivalP = riv, float(riv.pPrior)
            if _cmp(riv.pPrior, ">=", live.pPrior + HOLD_DELTA, mode):
                h_ch = prev.hCh + 1
        if h_ch >= n_hold and Mode(ctx.mode) != Mode.LOCK:       # LOCK: no rival replaces, hCh counts on (R-169)
            new, ended, h_ch = riv, DW_REPLACED, 0
    else:
        # step 4: start (F-31 on the candidates)
        new = cd if cu is None else cu if cd is None else _hold_better(cu, cd, LEAD_EPS, mode)
        if cur is None and new is not None:
            ended = DW_FIRST
    out.target, out.side = new, 0 if new is None else int(new.side)
    out.hCh = h_ch
    out.dolP1 = NaN if new is None else float(new.price)
    out.hitN = len(st.dolHit)
    if _key(new) != cur_key:
        out.changed, out.why, out.chgN = True, ended, st.engineBars
        out.reason = _removal_reason(cur_key, bo) if ended == DW_REMOVED else RM_NONE
        out.startB = None if new is None else int(bar.i)
        out.startN = None if new is None else st.engineBars
        st.holdChanges[ended] += 1
    st.hold = out
    return out


#: ARCH §20.2 R-93 element order of the R-67 export tuples (README "R-67 start-point export")
SEL_FIELDS = ("kind", "keyTk", "formT", "wS", "state", "price", "src")
NEAR_FIELDS = ("src", "kind", "state", "price")


def _sel(x: Optional[Liq]) -> Optional[Tuple[Any, ...]]:
    """A selection input as SEL_FIELDS (R-93): its key, wS (None for kinds without one, never P), state, price, src."""
    if x is None:
        return None
    ws = getattr(x, "wS", None)
    return (int(x.kind), int(x.keyTk), int(x.formT), None if ws is None else int(ws), int(x.st), float(x.price),
            int(x.src))


def _same(st: "M17StateX", slot: Any, new: Any) -> Any:
    """The previous export of `slot` when equal to `new` (one shared object per unchanged run of bars: the record
    keeps a reference per bar), else `new`, remembered. Near-set members are shared the same way."""
    prev = st.r67Prev.get(slot)
    if prev == new:
        return prev
    if isinstance(new, tuple) and new and isinstance(new[0], tuple) and prev:
        pool = {m: m for m in prev}
        new = tuple(pool.get(m, m) for m in new)
    st.r67Prev[slot] = new
    return new


def r67_export(st: "M17StateX", out: M17OutX, pool: Sequence[Liq], best: Dict[int, Optional[Liq]], mode: str) -> None:
    """ARCH §20.2 R-93: the R-67 selection inputs and near sets of this bar as it leaves E10 (states after step 4).
    c_sigma = the live (st in {4, 5, 6, 11}) lqPool object of side sigma with 0.25 <= d <= 6 and the smallest d, ties
    to the smaller key (kind, keyTk, formT); d compared as M17 compares it (tv9: nine-digit rounding, R-72). A
    retained out-of-band incumbent is never c_sigma. The challenger is F-30b's stored pair after the update (kappa,
    ch); its fields are those of the pool object with key kappa (c_sigma's, by construction). Near set = every live
    lqPool object of side sigma with d <= RETAIN_HI (d na: no member), as NEAR_FIELDS, sorted (a set).
    The d comparisons are _cmp's, with the nine-digit rounding done once per side on an array (the same values)."""
    tv9 = mode == "tv9"
    lo, hi, rh = ((float(v) for v in rc.round9([BAND_LO, BAND_HI, RETAIN_HI])) if tv9
                  else (BAND_LO, BAND_HI, RETAIN_HI))
    for s in (1, -1):
        live = [x for x in pool if x.side == s and int(x.st) in _LIVE]
        raw = [NaN if x.dAtr is None else float(x.dAtr) for x in live]
        ds = [float(v) for v in rc.round9(raw)] if tv9 and raw else raw       # na stays NaN: every test is False
        band = [(d, x) for d, x in zip(ds, live) if lo <= d <= hi]
        c = min(band, key=lambda p: (p[0], p[1].key()))[1] if band else None
        if _key(c) != out.rank1Key[s]:
            st.r67CMismatch += 1
        kap = st.chalKey[s]
        out.chalKey[s] = kap
        kx = None if kap is None else next((x for x in pool if x.key() == kap), None)
        out.selT[s] = _same(st, ("T", s), _sel(best.get(s)))
        out.selC[s] = _same(st, ("C", s), _sel(c))
        out.selK[s] = _same(st, ("K", s), _sel(kx))
        for nm, x in (("T", best.get(s)), ("C", c), ("K", kx)):       # R-159 (a): formT for a kind without a window
            if x is not None:
                out.selX[(nm, s)] = (int(x.formT if x.wT0 is None else x.wT0), (float(x.oTop) + float(x.oBot)) / 2.0, int(x.confT))
        near = sorted((int(x.src), int(x.kind), int(x.st), float(x.price)) for d, x in zip(ds, live) if d <= rh)
        out.near[s] = _same(st, ("N", s), tuple(near))
        # the same members with their keys, for the R-148 start-point replay (contract titles "t5 nq" / "t5 nk")
        out.nearKey[s] = _same(st, ("NK", s), tuple(sorted(
            ((int(x.src), int(x.kind), int(x.st), float(x.price)), x.key()) for d, x in zip(ds, live) if d <= rh)))


def step_m17(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M17OutX:
    """Engine step E10 (ARCH §4.2): see the module docstring for the order and the readings."""
    st = es.m17
    if not isinstance(st, M17StateX):
        raise TypeError("es.m17 must come from sutr_ranking.init_m17 (M17StateX)")
    if bo.m02 is None or bo.m01 is None:
        raise ValueError("M17 reads bo.m02 (A_t, lvr_t) and bo.m01 (warm) of the same bar (ARCH §3.2 In(t))")
    mode = option(ctx, "m17_compare")
    H = int(ctx.H)
    A, lvr, C = bo.m02.atr14, bo.m02.lvr, bar.close
    tick = ctx.sym.mintick
    warm = bool(bo.m01.warm)
    pool: List[Liq] = list(es.m04.lqPool) if es.m04 is not None else []
    st.engineBars += 1
    if int(bo.m02.assetClass) != int(asset_class_arch(ctx.sym)):
        st.classMismatch += 1

    # 1. caches (MATH F-04; ARCH §8.2) ---------------------------------------------------------------------------
    dists = [x.distance(C, A) for x in pool]
    pr, cell = _priors(ctx, dists, lvr, H)
    for x, d, p in zip(pool, dists, pr):
        x.dAtr = d
        x.dTk = None if isna(C) else pine_round(abs(x.price - C) / tick)
        x.pPrior = float(p)
        x.rank = None
    out = M17OutX(cell=int(cell))
    if warm:
        if st.lastCellWarm is not None and st.lastCellWarm != int(cell):
            st.cellFlipsWarm += 1
        st.lastCellWarm = int(cell)

    # 2. ranking, best per side, challenger (ARCH §8.3; DOL §8.1-§8.3) --------------------------------------------
    best = {s: _select_side(ctx, st, s, pool, bo, out, mode) for s in (1, -1)}
    st.bestUp, st.bestDn = best[1], best[-1]
    out.bestUp, out.bestDn = best[1], best[-1]
    if out.rankViol:
        st.rankViolBars += 1

    # 3. leading destination (F-31) ------------------------------------------------------------------------------
    pu = best[1].pPrior if best[1] is not None else NaN
    pd_ = best[-1].pPrior if best[-1] is not None else NaN
    if best[1] is not None and (best[-1] is None or _cmp(pu, ">", pd_ + LEAD_EPS, mode)):
        lead = 1
    elif best[-1] is not None and (best[1] is None or _cmp(pd_, ">", pu + LEAD_EPS, mode)):
        lead = -1
    else:
        lead = 0
    st.leadSide = out.leadSide = lead

    # 4. Approaching: derived state 4 <-> 5 and the dynamic bits (ARCH §6.2, §8.3; DOL §8.5, §12.3) ----------------
    d_app = ctx.hc.d_app
    if bo.m06 is not None:                           # RC_PRIOR_SWEEP (R-14): a same-side 7b or 8 event, any object
        for e in bo.m06.events:
            if int(e.toSt) in (int(LiqState.SWEPT), int(LiqState.REJECTED)) and e.side in (1, -1):
                st.lastSweepEng[e.side] = st.engineBars
    for s in (1, -1):
        ls = st.lastSweepEng[s]
        out.priorSweep[s] = ls is not None and st.engineBars - ls < PRIOR_SWEEP_BARS
    td_now, td_tpl = _td_now(st, bo)                 # RC_FRESH (R-14): M12's trading-day index of this bar
    for x in pool:
        for b in _M17_DYN_BITS:
            if has_bit(x.rc, b):
                x.rc -= b
        if out.priorSweep.get(x.side, False):
            x.rc = set_bit(x.rc, RC_PRIOR_SWEEP)
        if td_now is not None and fresh(x.confT, td_now, td_tpl):
            x.rc = set_bit(x.rc, RC_FRESH)
        if int(x.st) not in _LIVE:
            continue
        appr, fb = approaching(x.pPrior, x.dAtr, d_app, mode)
        if fb and appr:
            st.fallbackBound += 1
        if appr:
            x.rc = set_bit(x.rc, RC_APPROACH)
        if _cmp(x.dAtr, "<=", IMMINENT_ATR, mode):
            x.rc = set_bit(x.rc, RC_IMMINENT)
        if int(x.st) in (_ST_ACTIVE, _ST_APPROACHING):
            x.st = _ST_APPROACHING if appr else _ST_ACTIVE
    for s, T in best.items():
        if T is None:
            continue
        appr = approaching(T.pPrior, T.dAtr, d_app, mode)[0]
        imm = _cmp(T.dAtr, "<=", IMMINENT_ATR, mode)
        if s == 1:
            out.dAtrUp, out.pPriorUp, out.approachingUp, out.imminentUp = T.dAtr, T.pPrior, appr, imm
        else:
            out.dAtrDn, out.pPriorDn, out.approachingDn, out.imminentDn = T.dAtr, T.pPrior, appr, imm
        rt = route_counts(T, C, pool, bo.m03, mode)  # RC_ROUTE_* on T only (R-14; DOL §7.3)
        out.route[s] = rt
        for b, on in zip((RC_ROUTE_FVG, RC_ROUTE_POOL, RC_ROUTE_RANGE, RC_ROUTE_PROT), rt):
            if on:
                T.rc = set_bit(T.rc, b)
    if lead != 0 and not (out.approachingUp if lead == 1 else out.approachingDn):
        out.approachD = approach_distance(ctx, lvr, H)  # N11's live threshold (R-90; display only)
    r67_export(st, out, pool, best, mode)            # R-67 / R-93 export: states and selection are final here

    # 5. probe candidates (ARCH §10.2; DOL §10.3) and p_disp (ARCH §10.3) ----------------------------------------
    for s in (1, -1):
        T = best[s]
        tb = bucket_of(_clamp(T.dAtr, BAND_LO, BAND_HI), mode) if (T is not None and _in_band(T.dAtr, mode)) else None
        elig = sorted((x for x in pool if x.side == s and int(x.st) in _LIVE and _in_band(x.dAtr, mode)),
                      key=lambda x: (float(x.dAtr), x.key()))
        for x in elig:
            b = bucket_of(_clamp(x.dAtr, BAND_LO, BAND_HI), mode)
            if b is None or b == tb or (s, b) in out.probeCands:
                continue
            out.probeCands[(s, b)] = x
        if tb is not None:
            out.probeCands[(s, tb)] = T
            out.role1[s] = T.key()
    for x in list(out.probeCands.values()) + [t for t in best.values() if t is not None]:
        k = x.key()
        if k not in out.pDispByKey:
            out.pDispByKey[k] = p_disp(ctx, es, x)
    if best[1] is not None:
        out.pDispUp = out.pDispByKey[best[1].key()]
    if best[-1] is not None:
        out.pDispDn = out.pDispByKey[best[-1].key()]

    # 6. Draw Score ring (ARCH §8.4; DOL §9; MATH F-33) -----------------------------------------------------------
    e_up = eta_star(ctx, best[1].dAtr, lvr, H) if best[1] is not None else NaN
    e_dn = eta_star(ctx, best[-1].dAtr, lvr, H) if best[-1] is not None else NaN
    out.etaStarUp, out.etaStarDn = e_up, e_dn
    window = option(ctx, "m17_ring_window")
    stamp = bar.i if window == "bars" else st.engineBars
    while st.dsRingBar and st.dsRingBar[0] <= stamp - DS_RING_BARS:
        st.dsRingBar.popleft()
        old_u, old_d = st.dsRing.popleft()
        _mirror_remove(st.dsSorted, old_u)
        _mirror_remove(st.dsSorted, old_d)
    if warm and not (isna(e_up) and isna(e_dn)):
        if len(st.dsRing) == st.dsRing.maxlen:     # cannot happen after the window eviction; kept as a guard
            raise AssertionError("Draw Score ring over 500 entries")
        st.dsRingBar.append(stamp)
        st.dsRing.append((e_up, e_dn))
        _mirror_insert(st.dsSorted, e_up)
        _mirror_insert(st.dsSorted, e_dn)
    out.ringN = len(st.dsSorted)
    if warm:
        cnt = option(ctx, "m17_ds_count")
        out.dsUp = draw_score(st.dsSorted, e_up, cnt)
        out.dsDn = draw_score(st.dsSorted, e_dn, cnt)
        if option(ctx, "m17_verify_ds"):
            vals = [v for pair in st.dsRing for v in pair if not isna(v)]
            if sorted(vals) != st.dsSorted:
                st.dsVerifyMismatch += 1
            for e, ds in ((e_up, out.dsUp), (e_dn, out.dsDn)):
                bf = None
                if not isna(e) and len(vals) >= DS_MIN_VALUES:
                    bf = S10.ds_round(sum(1 for v in vals if v <= e), len(vals), "half_up")
                if cnt == "raw" and bf != ds:
                    st.dsVerifyMismatch += 1

    # 7. the shown target: R-142's hold; R-19's superseded side hold is replayed beside it -----------------------------
    _classic(st, lead, best)
    out.r19Side = st.classicSide
    out.czCh, out.czChSide = int(st.classicChalCount), int(st.classicChalSide)
    if option(ctx, "m17_hold") == "r142":
        out.hold = _hold(ctx, st, bar, bo, pool, best, mode)
        out.classicSide, out.classicTarget = out.hold.side, out.hold.target
    else:
        out.classicSide = st.classicSide
        out.classicTarget = best.get(st.classicSide) if st.classicSide != 0 else None
    shown = out.classicTarget                        # R-146: DS of the shown target on the unchanged ring
    if shown is not None:
        if shown is best[1]:
            out.etaStarShown, out.dsShown = e_up, out.dsUp
        elif shown is best[-1]:
            out.etaStarShown, out.dsShown = e_dn, out.dsDn
        else:
            out.etaStarShown = eta_star(ctx, shown.dAtr, lvr, H)
            out.dsShown = ds_of(ctx, es, bo, shown)

    # 8. ETA50 and first-touch geometry (ARCH §8.5; MATH F-34, F-35) ----------------------------------------------
    out.etaUp = eta50(ctx, best[1].dAtr) if best[1] is not None else None
    out.etaDn = eta50(ctx, best[-1].dAtr) if best[-1] is not None else None
    display = ctx.inputs.display
    if display in ("Detailed", "Debug"):
        g = M17LastX(etaUp=out.etaUp, etaDn=out.etaDn)
        last = bar.isLast or bar.isLastConfirmedHistory
        if last and best[1] is not None and best[-1] is not None:
            tri = S10.race_triple(best[1].dAtr, best[-1].dAtr, H)
            g.ftUp, g.ftDn, g.ftNeither = tri["up"], tri["dn"], tri["neither"]
            if display == "Debug":
                g.pUpDecided = tri["p_up_decided"]
        out.geom = g
    return out


__all__ = [
    "RETAIN_LO", "RETAIN_HI", "LEAD_EPS", "CLASSIC_CHAL_BARS", "HOLD_DELTA", "ELIG_EXPORT", "HoldOut",
    "DW_NONE", "DW_FIRST", "DW_REACHED", "DW_REMOVED", "DW_BAND", "DW_REPLACED", "DW_NAMES",
    "RM_NONE", "RM_GAP", "RM_CROWDED", "RM_INVALID", "ETA50_GT120", "VALIDATED_CELLS", "OPTIONS",
    "WHY_NONE", "WHY_FIRST", "WHY_LIFECYCLE", "WHY_EJECT", "WHY_TRIM", "WHY_BAND", "WHY_CHALLENGER",
    "WHY_UNEXPLAINED", "WHY_NAMES", "option", "asset_class_arch", "research_static", "prior_cell", "f_pPrior", "approach_distance",
    "eta_star", "eta50", "approaching", "p_disp", "draw_score", "route_counts", "PRIOR_SWEEP_BARS", "M17StateX",
    "M17LastX", "M17OutX", "init_m17", "step_m17", "SIGMA1", "SEL_FIELDS", "NEAR_FIELDS", "r67_export",
]
