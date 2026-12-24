"""sutr_liquidity: SUT-R M07 Imbalance Engine (E5), M04 Liquidity Database (E6) and M05 Clustering (E7).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 rows 04, 05, 07; §4.2 E5-E7; §6.1 Liq/Ext/Region/Zone; §6.2;
§6.4; §8.1; §13.2; §17.2; §17.4), apex/APEX_DOL_SPECIFICATION.md ("DOL": §3, §4, §5.2-§5.3, §12.3, §16),
APEX_MATHEMATICS.md ("MATH": F-04, F-08, F-11, F-12), BUILD_PLAN S7-S8 and DOL_V2_MIGRATION M050. Independence
(VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/snapshots/ and indicators/dol_engine.pine
were not opened. Types are sutr_types'; the engine calls the functions below through sutr_engine.PROVIDERS:

    init_m07(ctx) -> M07State      step_m07(ctx, es, bar, bo) -> M07OutX (an M07Out)      E5
    init_m04(ctx) -> M04State      step_m04(ctx, es, bar, bo) -> M04OutX (an M04Out)      E6
    init_m05(ctx) -> M05State      step_m05(ctx, es, bar, bo) -> M05Out                   E7

Inputs read: bo.m02 (atr14 = A_t, atrE), bo.m03 (pivots, rangeFreeze), bo.m13 (HTF/STF pivots, PD/PW/PM, htfFvg),
bo.m12.levels (sessions, OR, PD/PW/PM), bo.m07 (FVG candidates), es.m06.deadKeys (read and appended: arrival
rejections, DOL §3.3), es.m17.bestUp/bestDn/hold.target (T+/T- and the shown target as of t-1, budget trim). Phase A series "holeBar"
(owner M01) when present. Pine semantics: na comparisons are false (MATH §0.3); trade-through is strict (`high > P`,
DOL §2); every loop runs in a fixed order so the pool is deterministic for a bar sequence (DOL §3.5).

Private subclasses (README "rules for module writers": subclass, never rename): LiqX adds insBar (insertion bar,
for "3 -> 4 at insertion + 1"), winStart/winEnd (the print's candle or window, for the same-print rule), htfZone,
anchorT and insPrice (the price at insertion; M06 inv2_mergeTol tells an outward merge from a missed merge);
ExtX adds confBar, anchorBar, winEnd and rcExtra; ZoneX adds lastBar (void-merge run), nIn and invBar (iFVG upkeep);
M07OutX adds voidMerged (the zone-bound updates M04 applies to the Liq it owns) and counters; M04OutX adds pushed,
reentered, parked, deadSkipped and holeSkipped, and the ARCH §20.2 R-93 decision records (`decisions`, `reRan`,
`ejRan`).

R-67 START-POINT EXPORT (ARCH §20.2 R-67, R-93; record-only, no output reads it): every Liq gets wT0/wT1/wS at
creation (sutr_types.Liq) and every registry Ext gets wT0/wT1, copied into the Liq on re-entry and never changed by a
merge, an outer print or a crop. Chart swing: wS = time[i - 5] (i the pivot bar), no window; chart FVG: wS =
time[t - 2] (the first candle), no window; NR7 range edge: [time[t0 - 9], time_close of the freeze bar), wS = wT0;
HTF FVG: [the middle candle's open, the third candle's open), wS = wT0; STF/HTF pivot: [the pivot row bar's open
(formT), row bar i + 1's open), wS = wT0; both wT1 are row-bar open times of the request (row_open_after: M13's t1
column, the history's at a later start), never formT + tfSec, which stays only as the fallback of unit fixtures
without M13 series; PD/PW/PM: [the period's open, the arrival bar's time); session and OR: [S, E). The same-print
window [winStart, winEnd) is R-93's [wT0, wT1) ("a time x lies in the window when wT0 <= x < wT1 (R-11's same
print)"): STF/HTF pivots and HTF FVGs set winEnd = wT1 (critic round 2; was formT + tfSec, which differs from the
row's next open only where a row bar is not tfSec long), and every other source already had winEnd = wT1.
M04 records one decision per effectual R-53 threshold decision, in execution order (DOL §3.5): rule 1 registry
re-entry (an lqReg entry with q <= 10 u inserted, or merged with a field change; the entry's key), rule 2 park
re-entry, rule 3 ejection (q > 15 u), each as (kind, keyTk, formT, rule, q = abs(P - C_t), u = atrE_t). No
record for a full-pool or dead-key refusal or a no-op re-merge. reRan = the registry re-entry pass ran (tau mod 5 =
0 or a push on t); ejRan = True on every engine bar (ejection and park re-entry run on every bar; with atrE na their
tests are false).

R-72 FLOAT COMPARISONS (ARCH §20.2 R-72, MATH §0.3; notes/r72_coverage.md group C): every comparison that Pine
writes with an operator (<, <=, >, >=, ==, !=) on float operands compares both operands rounded to nine fractional
digits ("tv9", TradingView's rule, the default); "raw" compares the doubles (PineTS 0.13.1, the DEV-51 class (c)
re-run, sutr_engine.RAW_COMPARE). One scenario key per module, read by m04_compare / m05_compare / m07_compare
("tv9" default; any other value than "tv9" / "raw" raises ValueError, checked at init): "m07_compare" (M07: BOS
tracker, F-11b quality guards and gate, FVG detection, invalidation, mitigation, iFVG upkeep and merge),
"m04_compare" (M04: A_t > 0 and atrE > 0 guards, strict trade-through, anchor-scan print test, merge tolerance and
nearest member, same / outer print, full-pool "strictly nearer", HTF-zone pool test, re-entry, origin lockout,
ejection, the "farthest" selections of trim and caps), "m05_compare" (M05: A_t > 0, the bounded-span join). All go
through _cmp(a, op, b, mode) (na is false, `!=` too). Raw by rule (built-ins): math.max / math.min (crops, unions,
the HTF maxAway floor, the F-11b min(1, .) terms), math.round of keyTk, M05's per-side sort by distance (an array
sort, like M17's rank sort, AI-K23). Not float operators: ints (bars, tau, counts, caps, mitig 0-3, kinds, states),
times in ms, keys, bools, na tests; merge_into's "did the merge change a field" test (a stored value against its
own copy, like M06's _moved: an assignment either changed the double or did not). Distances of the "farthest" /
"nearer" tests stay abs(P - C_t) in price (R-L15: A_t and atrE are common positive factors); under tv9 that price
distance is the rounded operand (R-L24).

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (each is also an archIssue in the Phase 6 report
and README "Open items"; the constant that selects the reading is named in brackets):

R-L1  FVG quality gate. RULED (ARCH §20.2 R-10; rulings follow-up 2026-12-10): the gate is kept and MATH F-11b
      states it. fvg_quality() computes q for every chart FVG (Zone.qual); the FVG becomes a candidate iff q >= 0.45
      (FVG_QMIN) and is tracked in imFvg either way (gated ones counted in M07OutX.gated, liqKey None). The BOS term
      reads M07StateX's tracker (_bos_step: the latest chart swing-5 pivot of M03, BOS = close beyond it tested
      before this bar's pivot update, then na), run at the start of E5 so a BOS on bar t counts for an FVG at t.
      A'' = nz(ATR14_{t-2}, ATR14_t) reads the Phase A series "atr14". HTF FVGs are not gated (their quality is
      M13's attribute). [FVG_QUALITY_FILTER = True; False only to isolate other rules in a test.]
R-L2  Origin lockout scope: ARCH §6.2 row "3 -> 4" and MATH F-12 apply it to every candidate; DOL §16 AI-3 and
      FEATURE_REGISTRY LIQ-05 to zones only. Zones only (DOL is the later, specific clarification, and M06 maintains
      maxAway only for zones, DOL Z2) [LOCKOUT_ZONES_ONLY = True].
R-L3  HTF zone maxAway at arrival. RULED (ARCH §20.2 R-1; rulings follow-up 2026-12-10): the Z2 update runs once
      at E6 on arrival with A' = ATR14 of the previous close (Phase A "atr14"[1]), not A_t: (P - low_t)/A' for side
      +1, (high_t - P)/A' for side -1, floored at 0; 0 while A' is na or <= 0. The arrival bar's own high / low are
      used, not R-56's window extremes (R-56 governs the E3 price tests; the zone did not exist before it arrived).
R-L4  Dead keys: ARCH §6.2 says every terminal state (incl. 13 and 14) pushes the key; DOL §3.3/§5.2 only 7b, 8, 12
      and arrival rejections, and DOL §3.4 lets ejected/trimmed registry-backed levels re-enter, which a dead key
      would forbid. M04 pushes only arrival rejections; ejection (13) and trim (14) push nothing.
R-L5  Insert order: ARCH §4.2 E6 lists "chart swings, HTF/STF pivots, PD/PW/PM, sessions, OR, range edges"; DOL §3.5
      fixes chart swings, range edges, chart FVG, HTF FVG, registry pushes (STF, HTF, PD, PW, PM, sessions, OR),
      registry re-entry, park re-entry, promotion, ejection, budget trim, registry cap, park cap. DOL's order.
R-L6  Registry levels reach the pool only through the re-entry pass (DOL §3.4: "pushed when untraded"; re-entry
      "on tau mod 5 = 0 or a registry entry was pushed this bar ... through the merge path (countEq = false)"), so a
      registry level never counts EQ. RC_REENTRY ("entered from the registry or park", ARCH §20.2 R-4) is set on
      every registry or park entrant: a pool object created from a registry entry, the pool member a registry entry
      merges into (merge path; rulings follow-up 2026-12-10), and a zone moved back from imPark.
R-L7  PD/PW/PM interface: M12Out.levels says "(sessions, OR, PD/PW/PM via M13)" while M13Out carries pdH/pdL/newD but
      no window start time, which DOL §3.2 makes the formT. Levels with src PD/PW/PM in bo.m12.levels are used; else
      bo.m13's new-period flag + valid flag + an attribute pdT/pwT/pmT (time[1] of the request, Phase 5 S4 column);
      without that attribute NotImplementedError names the interface gap.
R-L8  HTF vs STF row of an M13 pivot. RULED (ARCH §20.2 R-11; rulings follow-up 2026-12-10): M13 pivots carry
      their row (sutr_types.PivotEvent.row 'HTF' / 'STF') and `src` comes from the row (SRC_HTF / SRC_STF), never
      from tfSec; a pivot without a row raises NotImplementedError (the M13 provider's interface); any other row
      (e.g. 'EXE') is not a source.
R-L9  Style switches (ARCH §17.2): Swing lists "HTF swings" only, so its default enables HTF pivots and not STF pivots
      (the input `htfStfSwings` set explicitly drives both); sessions default OFF when the chart TF > 1h in every
      style (ARCH §20.2 R-11 "Sessions are OFF above 1h"; DOL T4 "ON on <= 1h"; verifier fix: was Swing only);
      Custom ("user") defaults every switch to the Day Trading column; "EQ regions" OFF keeps the
      merge (de-duplication is not optional) but stops eqCount/RC_EQ. OB, breakers, opening gaps ON raise
      NotImplementedError (definitions are v2-only / need the M12 break calendar); OR ON is supported (M12 levels).
R-L10 Same print (DOL §3.3): abs(x - P_j) <= 0.5 tick and (the new print's chart bar == j.anchorBar, or it lies
      inside j's own multi-bar candle/window [winStart, winEnd)). "Chart prints" that count EQ = chart swings and
      range edges [CHART_EQ_SOURCES]. Since R-165 (a) a session level's anchorBar is its printing bar also when that bar
      opened before S, so the chart swing of that bar is the same print and no longer an EQ count.
R-L11 Anchor scan (v2 f_anchorScan, "<= 300 bars"; ARCH §20.2 R-11): bars max(barAt(anchorT), t - 300) .. t-1 are
      scanned for a strict trade-through, older bars are assumed untraded; anchorT = the END of the formation window
      (registry pivots: the confirming HTF bar's close PivotEvent.confT; window levels: the window end; verifier fix:
      was the window start). anchorBar (display) = the bar that printed P: for a session level M12's hiBar / loBar
      (R-165 (a): also a bar that opened before S), else the first bar from barAt(formT) (<= 300 back) printing P
      exactly, else barAt(formT). barAt = first chart bar with time >= T (f_barAtTime) by bisection on `time`; the tfOpenBar map
      of M04State is not needed for that and stays empty. HTF FVGs scan from the zone's confT (the HTF third candle
      close): the middle HTF candle spans the gap by construction. On its arrival bar an HTF FVG (T10 only) enters
      only while price is strictly outside the gap (low_t > top bullish, high_t < bottom bearish; §20.2 R-163 (a)): a
      touch rejects it like a trade-through. Point levels and chart zones keep the strict trade-through test.
R-L12 HOLE (ARCH §20.2 R-3, R-161 (a)): an arrival is not inserted (status unknown; no dead key; listed in
      holeSkipped) iff a HOLE bar with open time > T0 exists at or before the confirmation bar t
      [HOLE_BLOCKS_ARRIVAL = True]. T0 = the first instant of the formation window: formT for every point level and
      HTF FVG (DOL §3.2, R-93), the open of the first candle (bar t - 2) for a chart FVG. Times are compared, never
      bar counts: a HOLE bar that is the first bar existing in the window blocks when it opens after T0; one that
      opens at or before T0 has its gap before the window and blocks nothing. No 300-bar cap.
R-L13 Re-entry with a full pool (DOL §3.4 "enters only if it is nearer than the farthest pool member (which is then
      trimmed)"): when len(lqPool) >= 40 the entry enters only if strictly nearer than the farthest non-incumbent
      member, which is trimmed at once (state 14). Applied to park re-entry too (same no-churn purpose). Park re-entry
      runs every bar (no cadence is given); registry re-entry on tau mod 5 = 0 or a successful push this bar.
R-L14 Ejected HTF zones get a state-13 event and move to imPark with st = 3 (DOL §5.2: imPark holds 3-6, 11; on
      re-entry they pass promotion again); arrivals beyond 15 atrE (or with atrE na) go to imPark without an event.
      Park eviction over 30 is a state-14 event. Registry eviction has no event (an Ext is not a lifecycle object).
R-L15 "Farthest" ties (trim, park, registry cap): the larger key is removed (deterministic regardless of list
      order). Distances compare abs(P - C_t): A_t and atrE are common positive factors, so the order equals the d or
      atrE order and needs no na handling. Merge-at-creation ties: the earliest pool member (strict < scan).
R-L16 Zone tracker (Zone.mitig, ARCH §6.1 "0 none / 1 touch / 2 CE / 3 full"; atlas 05 zone states): bullish zone
      (dir +1): touch low <= top, CE low <= ce, full low <= bottom; crop top = max(bottom, low) when low < top;
      bearish mirrored. Inversion = a close strictly beyond the far edge (ARCH §13.2), which wins over mitigation on
      the same bar; the zone leaves imFvg for imIfvg with the original bounds and the polarity flipped (dir = -dir).
      Tracker age cap TRACK_AGE = 500 bars (DOL_V2_MIGRATION M050 `trackAge`, kept): removed when t - confBar > 500.
      HTF FVGs are converted to Liq candidates only; imFvg tracks chart FVGs.
R-L17 Void merge (DOL §3.3 "consecutive same-direction chart FVGs from one impulse"): a new FVG at t merges into the
      tracked zone of the same kind last extended at t-1 that is untouched (mitig 0) and whose Liq is still live;
      bounds and original bounds become the union, ce the mid of the union, nMerged += 1, RC_VOID on the Liq; the
      key, formT, confBar and formAtr stay.
R-L18 iFVG upkeep (ARCH §13.2: "<= 10 tracked, overlapping same-direction inversions merge"; DOL_V2_MIGRATION M050
      `ifvgMaxIn` 2): removed on a close back through the other side, on more than 2 body closes strictly inside, or
      at age > 500; an overlapping same-polarity iFVG absorbs a new inversion (union, older record kept); newIfvg
      (alert 15) only when a new iFVG record is created. FIFO cap 10.
R-L19 Regions (DOL §4.2-§4.3; RULED ARCH §20.2 R-13, R-57): centre = (lo + hi)/2; primary = the nearest member by
      d_t; sort ties by key; cap 40 in total (implied by the pool cap); A_t na -> each member opens its own region
      (Pine na compare). srcMask = union of the members' RC_SRC_* bits (display). Families are counted per member
      (member_families; Region.nFam): a zone member (KD 2-5, 10) counts in the imbalance family only, its RC_SRC_*
      bits unread; a point member counts the families of its RC_SRC_* bits (structure {SWING, STF, HTF}, calendar
      {PD, PW, PM}, session {sessions, OR}, range); RC_CONFLUENCE at >= 2 families (the earlier bin(mask).count("1")
      counted source bits, not families). An HTF FVG carries RC_SRC_HTF from its arrival (R-57's premise; chart FVGs,
      SRC_IMB, have no bit). M05 writes RC_REGION_MULTI and RC_CONFLUENCE; M17 writes RC_FRESH (R-14).
R-L20 Merge tolerance is checked at creation only (DOL §5.5 #2 "no two same-side point candidates within 0.10·A at
      creation"); VALIDATION_PLAN's X-MERGE wording ("no same-side pair within 0.10·A") would also flag pairs that
      come within 0.10·A_t later because A_t grew. SUT-R never re-merges existing members (the plan is frozen and not
      edited; the smoke run counts such bars separately).
R-L21 A registry entry whose own key is live is skipped. One that merged into another pool member earlier (so its key
      never became live) passes the merge path again on every tau mod 5 = 0 bar; that merge is idempotent for the
      member's bounds and bits, and a merge that changes no field of the member is not listed in M04Out.merged
      (ARCH §20.2 R-4, DOL §3.3; verifier fix).
R-L22 Promotion eligibility: MATH F-12 lists states {4, 5} as eligible while DOL §16 AI-1 lists {4, 5, 6, 11}. M04
      only promotes 3 -> 4 and never reads eligibility; the choice belongs to the ranking writer (M17).
R-L23 (rulings follow-up 2026-12-10) A chart FVG that fails the F-11b gate is tracked with no Liq (liqKey None), so
      the void merge of R-L17 (which needs the earlier zone's Liq live) does not extend it: the next consecutive FVG
      opens its own zone and is gated on its own q. Zone kinds (ARCH §20.2 R-56): the origin lockout and the HTF-zone
      test use the lifecycle zones KD 2-5 (sutr_types.LIFE_ZONE_KINDS); the merge class "zone" is KD 2-5 and 10
      (ZONE_KINDS); never "kind >= 2". Kind and source numbers are the built S3 constants (R-50).
R-L24 (R-72 group C, 2026-12-11) The operand of the "farthest" (budget trim, full-pool re-entry, registry and park
      caps) and "nearer" tests under tv9. ARCH names the unit loosely (R-4 "its d", DOL §3.4 "farthest in atrE" for
      the registry, "largest d" for the trim); SUT-R compares abs(P - C_t) in price in both modes (R-L15), so under
      tv9 the nine-digit rounding applies to that price distance. A Pine form that divides by A_t or atrE first
      rounds a different number; the two can resolve a near tie (|x1 - x2| < 5e-10 after rounding) differently, so
      a SUT-P difference there is class (d), never (c). Tick-grid prices on one close give exact distances, so the
      rule decides only symmetric levels whose decimal distances are equal (the binary ones differ by an ulp).
R-L25 (R-72 group C, 2026-12-11) The guards A_t > 0, A' > 0, A'' > 0 (F-11b) and atrE > 0 are MATH §0.3's "Zero
      and sign" rule (A <= 0 or na makes every ATR-unit quantity INVALID), a comparison the spec writes out, so they
      are operators and round under tv9 (like M02's dataOK); A'' and atrE are read as ATR units under that rule. On
      the stress scenario S02 (flat block) A'' = 6.757e-12 rounds to 0, so the chart FVG of bar 1,001 has q na and
      is gated out. A Pine form relying on x/0 = na instead of a guard would give it a q: class (d), never (c).
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sutr_types import (
    CAP, EJECT_ATRE, FVG_MIN_ATR, FVG_QMIN, KD_BSL, KD_FVG_DN, KD_FVG_UP, KD_OB_UP, KD_RNG_H, KD_RNG_L, KD_SSL,
    LIFE_ZONE_KINDS, ZONE_KINDS, M07State,
    MERGE_CLASS, MERGE_TOL_ATR, POOL_STATES, RC_APPROX, RC_CONFLUENCE, RC_EQ, RC_REENTRY, RC_REGION_MULTI,
    RC_SRC_HTF, RC_SRC_OR, RC_SRC_PD, RC_SRC_PM, RC_SRC_PW, RC_SRC_RANGE, RC_SRC_SESS, RC_SRC_STF, RC_SRC_SWING,
    RC_VOID, REENTRY_ATRE, REENTRY_TAU_MOD, SRC_ASIA, SRC_CUSTOM, SRC_DISPLAY_ORDER, SRC_HTF, SRC_IMB, SRC_LDN,
    SRC_NYAM, SRC_NYPM, SRC_OR, SRC_PD, SRC_PM, SRC_PW, SRC_RANGE, SRC_STF, SRC_SWING, ZONE_DEPTH_ATR, BarOutputs,
    BarView, EngineState, Ext, Key, LifeEvent, Liq, LiqState, M04Out, M04State, M05Out, M05State, M07Out, M07State,
    NaN, Region, RunContext, Zone, has_bit, isna, key_tk, nz, round9, set_bit, tf_seconds,
)

# ---- constants (ARCH §17.4 / DOL; the ones not in sutr_types) --------------------------------------------------------
SWING_P = 5                       # chart swing pivots are candidates (DOL T1); p = 3 internal is attribute-only (AI-15)
INTERNAL_P = 3
REGION_SPAN_ATR = 0.75            # bounded span (DOL §4.1, v2 clusATR)
LOCKOUT_BARS = 3                  # origin lockout (ARCH §6.2, MATH F-12)
LOCKOUT_ATR = 1.0
ANCHOR_SCAN_MAX = 300             # f_anchorScan look-back (DOL §3.3)
TRACK_AGE = 500                   # FVG/iFVG tracker age cap (DOL_V2_MIGRATION M050 `trackAge`)
IFVG_MAX_IN = 2                   # iFVG removed after more than 2 body closes inside (M050 `ifvgMaxIn`)
SAME_PRINT_TICKS = 0.5            # same/outer print threshold (DOL §3.3)
LOCKOUT_ZONES_ONLY = True         # R-L2
FVG_QUALITY_FILTER = True         # R-L1, ruled ARCH §20.2 R-10: the F-11b gate is kept (q >= fvgQMin 0.45)
FVG_DISP_MULT = 1.2               # MATH F-11b `dispMult`, fixed (DOL_V2_MIGRATION M026)
FVG_Q_WEIGHTS = (0.40, 0.20, 0.20, 0.20)   # MATH F-11b: body, body/range, gap, BOS within 3 bars
FVG_GAP_ATR = 0.75                # MATH F-11b gap term: min(1, gap / (0.75 A''))
FVG_BOS_BARS = 3                  # MATH F-11b: 1[t - bosUpBar <= 3]
HOLE_BLOCKS_ARRIVAL = True        # R-L12
#: ARCH §20.2 R-93 decision-record rule codes (R-67 cause U): 1 registry re-entry, 2 park re-entry, 3 ejection
DEC_REENTRY_REG, DEC_REENTRY_PARK, DEC_EJECT = 1, 2, 3
CHART_EQ_SOURCES = frozenset({SRC_SWING, SRC_RANGE})   # R-L10

#: source -> its reason-code bit (DOL §12.3); SRC_SWING_INT and SRC_IMB have none
SRC_RC_BIT: Dict[int, int] = {
    SRC_SWING: RC_SRC_SWING, SRC_STF: RC_SRC_STF, SRC_HTF: RC_SRC_HTF, SRC_PD: RC_SRC_PD, SRC_PW: RC_SRC_PW,
    SRC_PM: RC_SRC_PM, SRC_ASIA: RC_SRC_SESS, SRC_LDN: RC_SRC_SESS, SRC_NYAM: RC_SRC_SESS, SRC_NYPM: RC_SRC_SESS,
    SRC_CUSTOM: RC_SRC_SESS, SRC_RANGE: RC_SRC_RANGE, SRC_OR: RC_SRC_OR}
RC_SRC_MASK = (1 << 9) - 1
#: source families of a point member's RC_SRC_* bits (ARCH §20.2 R-13); a zone member (KD 2-5, 10) counts in the
#: imbalance family only and its RC_SRC_* bits are not read (R-57)
FAMILY_OF_BIT: Dict[int, str] = {
    RC_SRC_SWING: "structure", RC_SRC_STF: "structure", RC_SRC_HTF: "structure",
    RC_SRC_PD: "calendar", RC_SRC_PW: "calendar", RC_SRC_PM: "calendar",
    RC_SRC_SESS: "session", RC_SRC_OR: "session", RC_SRC_RANGE: "range"}
FAMILY_IMB = "imbalance"
SESSION_SRCS = frozenset({SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_CUSTOM})
#: rank of a source when levels merge (ARCH §20.2 R-155): PM, PW, PD, session, opening range, HTF swing, STF swing,
#: dealing range, chart swing. One rank for all sessions: between two of them neither is higher. A source outside R-155's
#: order has the lowest rank, the chart swing's (R-156 (c)).
_DISPLAY_RANK = {s: SRC_DISPLAY_ORDER.index(SRC_ASIA) if s in SESSION_SRCS else min(k, SRC_DISPLAY_ORDER.index(SRC_SWING))
                 for k, s in enumerate(SRC_DISPLAY_ORDER)}

#: ARCH §17.2 "Liquidity sources ON" per style (R-L9). Keys are the internal switches; `htfStfSwings` of Inputs.sources
#: maps onto htfSwings and stfSwings together.
STYLE_SOURCES: Dict[str, Dict[str, bool]] = {
    "Scalping": dict(chartSwings=True, htfSwings=False, stfSwings=False, pd=True, pw=False, pm=False, sessions=True,
                     eqRegions=True, rangeEdges=False, chartFvg=True, htfFvg=False),
    "Day Trading": dict(chartSwings=True, htfSwings=True, stfSwings=True, pd=True, pw=True, pm=False, sessions=True,
                        eqRegions=True, rangeEdges=True, chartFvg=True, htfFvg=True),
    "Swing": dict(chartSwings=False, htfSwings=True, stfSwings=False, pd=True, pw=True, pm=True, sessions=True,
                  eqRegions=True, rangeEdges=True, chartFvg=False, htfFvg=True),
}
OFF_EVERYWHERE = ("ob", "breakers", "or", "openingGaps")
#: nominal context rows (HTF, STF, EXE) per style (ARCH §17.2), for R-L8
STYLE_ROWS = {"Scalping": ("60", "15", "5"), "Day Trading": ("D", "240", "60"), "Swing": ("W", "D", "240")}


def resolve_sources(inputs: Any, tf_sec: int) -> Dict[str, bool]:
    """The source switches in force (ARCH §17.2 style template overlaid with explicit Inputs.sources; R-L9)."""
    style = getattr(inputs, "style", "Day Trading")
    base = dict(STYLE_SOURCES.get(style if style != "Custom" else "Day Trading") or {})
    if not base:
        raise ValueError(f"unknown trading style {style!r} (ARCH §17.2: Scalping / Day Trading / Swing / Custom)")
    if tf_sec > 3600:
        base["sessions"] = False                     # sessions OFF above 1h in every style (ARCH §20.2 R-11; DOL T4)
    for k in OFF_EVERYWHERE:
        base[k] = False
    for k, v in (getattr(inputs, "sources", None) or {}).items():
        if v is None:
            continue
        if k == "htfStfSwings":
            base["htfSwings"] = base["stfSwings"] = bool(v)
        else:
            base[k] = bool(v)
    return base


def style_rows_sec(inputs: Any) -> Tuple[int, int, int]:
    style = getattr(inputs, "style", "Day Trading")
    rows = STYLE_ROWS.get(style) or (inputs.htfTf, inputs.stfTf, inputs.exeTf)
    return tuple(tf_seconds(r) for r in rows)   # type: ignore[return-value]


# ---- float comparisons (ARCH §20.2 R-72; MATH §0.3; module docstring "R-72 FLOAT COMPARISONS") --------------------
COMPARE_MODES = ("tv9", "raw")
COMPARE_DEFAULT = "tv9"
_OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
        "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def compare_key(ctx: Any, key: str) -> str:
    """The comparison mode a module reads from scenario[key]: "tv9" (default, R-72) or "raw"; anything else raises."""
    v = (getattr(ctx, "scenario", None) or {}).get(key, COMPARE_DEFAULT)
    if v not in COMPARE_MODES:
        raise ValueError(f"scenario[{key!r}] must be one of {COMPARE_MODES}, got {v!r}")
    return str(v)


def m04_compare(ctx: Any) -> str:
    """M04's operator rounding: scenario "m04_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic)."""
    return compare_key(ctx, "m04_compare")


def m05_compare(ctx: Any) -> str:
    """M05's operator rounding: scenario "m05_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic)."""
    return compare_key(ctx, "m05_compare")


def m07_compare(ctx: Any) -> str:
    """M07's operator rounding: scenario "m07_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic)."""
    return compare_key(ctx, "m07_compare")


def _cmp(a: Any, op: str, b: Any, mode: str = COMPARE_DEFAULT) -> bool:
    """A Pine operator `a op b` on floats (MATH §0.3, ARCH §20.2 R-72): False when either operand is na (`!=` too);
    under "tv9" both operands are rounded to nine fractional digits first (sutr_types.round9), under "raw" not.
    Operands are the values the Pine expression compares (an arithmetic operand such as 0.15·A or abs(P - C)/atrE
    is computed first, then rounded)."""
    if mode not in COMPARE_MODES:
        raise ValueError(f"comparison mode must be one of {COMPARE_MODES}, got {mode!r}")
    if a is None or b is None:
        return False
    fa, fb = float(a), float(b)
    if fa != fa or fb != fb:
        return False
    if mode == "tv9":
        fa, fb = round9(fa), round9(fb)
    return bool(_OPS[op](fa, fb))


# ---- private subclasses ------------------------------------------------------------------------------------------------
@dataclass(eq=False)
class LiqX(Liq):
    insBar: int = -1          # bar it entered lqPool (promotion 3 -> 4 needs t >= insBar + 1)
    winStart: int = 0         # the print's own candle / window [ms] (same-print rule, R-L10)
    winEnd: int = 0
    htfZone: bool = False     # HTF FVG: ejected to imPark, maxAway-only lockout
    anchorT: int = 0          # time the arrival anchor scan starts from [ms]
    insPrice: float = NaN     # price when it entered lqPool (M06 inv2_mergeTol: was it moved since; AI-L19)


@dataclass(eq=False)
class ExtX(Ext):
    confBar: int = -1         # push bar (confBar of the Liq it creates)
    anchorBar: int = -1       # print bar found by the anchor scan (display)
    winEnd: int = 0           # end of the print's candle / window [ms]
    rcExtra: int = 0          # RC_APPROX for inexact sessions


@dataclass(eq=False)
class ZoneX(Zone):
    lastBar: int = -1         # bar of the last void-merge extension (consecutive-run test)
    nIn: int = 0              # iFVG: body closes inside since inversion
    invBar: Optional[int] = None
    invTop: float = NaN       # iFVG: the inverted FVG's own oTop / oBot at its inversion; a merge leaves them (R-156 (a))
    invBot: float = NaN
    gapBar: Optional[int] = None  # iFVG, display: the bar that confirmed the original FVG, the earliest after a merge
                                  # (R-165 (f))


@dataclass
class M07StateX(M07State):
    """The F-11b BOS tracker (MATH F-11b; ARCH §20.2 R-10, v2 M129): the latest chart swing-5 pivot high / low and the
    bar of the last close beyond it."""
    obSwingH: float = NaN
    obSwingL: float = NaN
    bosUpBar: Optional[int] = None
    bosDnBar: Optional[int] = None
    cmp: str = COMPARE_DEFAULT  # m07_compare of the run (R-72; read again from the scenario at every step)


@dataclass
class M07OutX(M07Out):
    voidMerged: List[Tuple[Key, float, float, float, float]] = field(default_factory=list)  # key, top, bottom, oTop, oBot
    expired: int = 0
    ifvgRemoved: int = 0
    gated: int = 0            # chart FVGs tracked but not handed to M04: q < 0.45 or q na (MATH F-11b; R-10)


@dataclass
class M04OutX(M04Out):
    pushed: List[Key] = field(default_factory=list)        # registry pushes this bar
    reentered: List[Key] = field(default_factory=list)     # created from the registry or moved back from imPark
    parked: List[Key] = field(default_factory=list)        # moved to imPark (arrival beyond 15 atrE, or ejection)
    deadSkipped: List[Key] = field(default_factory=list)   # arrivals whose key is already dead (no insert, no push)
    holeSkipped: List[Key] = field(default_factory=list)   # R-L12
    # ARCH §20.2 R-93 (R-67 start-point export, record-only): the effectual R-53 decisions of this bar in execution
    # order, each (kind, keyTk, formT, rule, q, u) with rule DEC_*, q = abs(P - C_t) [price], u = atrE_t [price]
    decisions: List[Tuple[int, int, int, int, float, float]] = field(default_factory=list)
    decPx: List[float] = field(default_factory=list)       # P, the price the rule reads, of each decision record
    reRan: bool = False                                    # the registry re-entry pass ran (tau mod 5 = 0 or a push)
    ejRan: bool = False                                    # the ejection pass ran (every engine bar)


# ---- helpers -------------------------------------------------------------------------------------------------------------
def _valid_pos(x: float, mode: str = COMPARE_DEFAULT) -> bool:
    """`x > 0` on a float (A_t, atrE, A', A''): na is not valid (R-72 operator)."""
    return _cmp(x, ">", 0.0, mode)


def _bar_at_time(ctx: RunContext, t_ms: int) -> int:
    """f_barAtTime: the first chart bar with time >= t_ms (n when none)."""
    return bisect.bisect_left(ctx.time, t_ms)


def row_open_after(ctx: RunContext, row: str, t_ms: int, i: int) -> Optional[int]:
    """ARCH §20.2 R-93 wT1 from the request's own row-bar open times: the open time of the first bar of M13 row `row`
    ('H' HTF, 'S' STF) that opens after t_ms, as known on chart bar i (wT1 of a pivot whose row bar opens at t_ms is
    row bar i + 1's open; of an HTF FVG whose middle candle opens at t_ms, the third candle's open). The row-bar
    times are M13's [1] open time t1, which steps through every row bar on the first chart bar of the next one and
    is non-decreasing, na only before the row's second bar. At an ECR-1 later start the column of the history
    (sutr_engine `_history`['m13T1'], uncut) is read, so a row bar before the chart's first bar is found as well.
    None when unknown (no M13 series: unit fixtures; or no such bar yet): the caller keeps formT + tfSec."""
    h = ctx.providers.get("_history") if isinstance(ctx.providers, dict) else None
    col, off = None, 0
    if h is not None and row in (h.get("m13T1") or {}):
        col, off = h["m13T1"][row], int(h["skip"])
    elif ctx.series is not None and f"m13_t1{row}" in ctx.series:
        col = ctx.series[f"m13_t1{row}"]
    if col is None:
        return None
    end = min(off + int(i) + 1, len(col))
    lo, hi = 0, end                                      # the first valid t1 (na is a prefix)
    while lo < hi:
        mid = (lo + hi) // 2
        if isna(col[mid]):
            lo = mid + 1
        else:
            hi = mid
    j = bisect.bisect_right(col, float(t_ms), lo, end)   # t1 is sorted on [lo, end)
    return int(col[j]) if j < end else None


def _ins_bar(l: Liq) -> int:
    v = getattr(l, "insBar", -1)
    return l.confBar if v is None or v < 0 else v


def _win(ctx: RunContext, l: Liq) -> Tuple[int, int]:
    ws, we = getattr(l, "winStart", 0), getattr(l, "winEnd", 0)
    if we > ws:
        return ws, we
    return l.formT, l.formT + int(l.tfSec) * 1000


def _is_htf_zone(ctx: RunContext, l: Liq) -> bool:
    v = getattr(l, "htfZone", None)
    if v is not None:
        return bool(v)
    return l.kind in LIFE_ZONE_KINDS and l.src == SRC_HTF


def _traded(side: int, price: float, high: float, low: float, mode: str = COMPARE_DEFAULT) -> bool:
    """Strict trade-through (DOL §2): side +1 high > P, side -1 low < P; na compares false (R-72 operator)."""
    return _cmp(high, ">", price, mode) if side > 0 else _cmp(low, "<", price, mode)


def _touched(side: int, price: float, high: float, low: float, mode: str = COMPARE_DEFAULT) -> bool:
    """Not strictly outside a zone whose near edge is `price` (ARCH §20.2 R-163 (a), HTF FVG arrival): side +1 unless
    high < P, side -1 unless low > P (R-72 operators)."""
    return not (_cmp(high, "<", price, mode) if side > 0 else _cmp(low, ">", price, mode))


def _hole_in(ctx: RunContext, win_t: int, t: int) -> bool:
    """A HOLE bar j <= t with time[j] > win_t, win_t = T0, the first instant of the formation window (R-L12; ARCH
    §20.2 R-161 (a), R-3: the whole window; the 300-bar cap belongs to the anchor scan's trade-through test only)."""
    if not HOLE_BLOCKS_ARRIVAL:
        return False
    hb = ctx.series.get("holeBar")
    if hb is None:
        return False
    for j in range(bisect.bisect_right(ctx.time, win_t), t + 1):
        v = hb[j]
        if not isna(v) and bool(v):
            return True
    return False


def anchor_scan(ctx: RunContext, side: int, price: float, anchor_t: int, t: int,
                print_t: Optional[int] = None, mode: str = COMPARE_DEFAULT) -> Tuple[bool, int]:
    """v2 f_anchorScan as DOL §3.3 states it (R-L11; ARCH §20.2 R-11): (valid, printBar). Valid = no chart bar in
    [max(barAt(anchor_t), t - 300), t - 1] traded through P, anchor_t being the end of the formation window (HTF
    FVG: confT). printBar (display only) = the first bar in [max(barAt(print_t), t - 300), t] printing P exactly,
    else barAt(print_t); print_t defaults to anchor_t (a window level prints inside its own window). Both tests are
    Pine operators (`high > P`, `high == P`; R-72, `mode`)."""
    b0 = min(_bar_at_time(ctx, anchor_t), t)
    lo = max(b0, t - ANCHOR_SCAN_MAX, 0)
    hi_, lo_ = ctx.high, ctx.low
    for j in range(lo, t):
        if _traded(side, price, float(hi_[j]), float(lo_[j]), mode):
            return False, b0
    p0 = b0 if print_t is None else min(_bar_at_time(ctx, print_t), t)
    for j in range(max(p0, t - ANCHOR_SCAN_MAX, 0), t + 1):
        if (side > 0 and _cmp(float(hi_[j]), "==", price, mode)) or (
                side < 0 and _cmp(float(lo_[j]), "==", price, mode)):
            return True, j
    return True, p0


def _farthest(items: Sequence[Any], c: float, skip: Optional[set] = None,
              mode: str = COMPARE_DEFAULT) -> Optional[Any]:
    """The item with the largest abs(price - c); ties -> the larger key (R-L15). The selection is a loop of Pine
    operators `d > dMax or (d == dMax and key > keyMax)` on the distance (R-72): under "tv9" the distance is rounded
    to nine digits first (R-L24), so distances within 5e-10 tie and the larger key goes; "raw" compares the doubles.
    An na distance never wins against a number (Python's tuple order with NaN, as before)."""
    tv9 = mode == "tv9"
    if not tv9 and mode != "raw":
        raise ValueError(f"comparison mode must be one of {COMPARE_MODES}, got {mode!r}")
    best, bk = None, None
    for x in items:
        k = x.key()
        if skip and k in skip:
            continue
        dist = abs(x.price - c)
        cand = (round9(dist) if tv9 else dist, k)
        if bk is None or cand > bk:
            best, bk = x, cand
    return best


def _incumbents(es: EngineState) -> set:
    """Keys the budget trim never removes, as of t-1 (edge E-7): T+ and T-, and the shown target dolLv (ARCH §20.2
    R-142 "Protection"; None under scenario "m17_hold" = "r19")."""
    m17 = es.m17
    out = set()
    if m17 is not None:
        for b in (m17.bestUp, m17.bestDn):
            if b is not None:
                out.add(b.key())
        hold = getattr(m17, "hold", None)
        if hold is not None and hold.target is not None:
            out.add(hold.target.key())
    return out


def _dead(es: EngineState):
    if es.m06 is None:
        raise RuntimeError("M04 needs es.m06.deadKeys (M06 init_m06 runs before E6; DOL §3.3)")
    return es.m06.deadKeys


def _push_dead(es: EngineState, key: Key) -> None:
    d = _dead(es)
    if key not in d:
        d.append(key)


def _find(lst: Sequence[Any], key: Key) -> Optional[Any]:
    for x in lst:
        if x.key() == key:
            return x
    return None


def _display_src(old: int, new: int) -> int:
    """ARCH §20.2 R-155: a merged level shows its highest source; on a tie (two sessions) the source that was there
    first stays."""
    return new if _DISPLAY_RANK[new] < _DISPLAY_RANK[old] else old


def _src_bit(src: int) -> int:
    return SRC_RC_BIT.get(src, 0)


# =====================================================================================================================
# M07 Imbalance Engine (E5): FVG detect, void merge, mitigation crop, FVG -> iFVG; candidates handed to M04
# =====================================================================================================================


def init_m07(ctx: RunContext) -> M07StateX:
    return M07StateX(cmp=m07_compare(ctx))       # validates scenario["m07_compare"] (R-72)


def _bos_step(st: M07StateX, bar: BarView, bo: BarOutputs, mode: str = COMPARE_DEFAULT) -> None:
    """MATH F-11b BOS tracker: BOS_up = C_t > obSwingH tested before this bar's pivot update; on a BOS, bosUpBar = t
    and the tracker becomes na; then the chart swing-5 pivots confirmed this bar (M03) replace the tracker. Mirrored
    for lows. Runs at the start of E5, before this bar's FVG test, so a BOS on bar t counts for an FVG at t.
    `C > obSwingH` and `C < obSwingL` are Pine operators (R-72, `mode`; na is false)."""
    t, c = bar.i, bar.close
    if _cmp(c, ">", st.obSwingH, mode):
        st.bosUpBar, st.obSwingH = t, NaN
    if _cmp(c, "<", st.obSwingL, mode):
        st.bosDnBar, st.obSwingL = t, NaN
    if bo.m03 is not None:
        for pv in bo.m03.pivots:
            if pv.p != SWING_P:
                continue
            if pv.side > 0:
                st.obSwingH = float(pv.price)
            else:
                st.obSwingL = float(pv.price)


def fvg_quality(ctx: RunContext, bar: BarView, a_t: float, d: int, bos_bar: Optional[int],
                mode: str = COMPARE_DEFAULT) -> float:
    """MATH F-11b quality of a chart FVG confirmed at t (middle candle t-1; ARCH §20.2 R-10), d = +1 bullish:
    q = 0.40 min(1, Body_{t-1}/(1.2 A'')) + 0.20 rho_{t-1} + 0.20 min(1, (lo_t - hi_{t-2})/(0.75 A''))
        + 0.20 1[t - bosUpBar <= 3], halved unless C_{t-1} > O_{t-1}; A'' = nz(ATR14_{t-2}, ATR14_t); rho = Body/range,
    0 when the range is 0. Bearish mirrored (gap lo_{t-2} - hi_t, C_{t-1} < O_{t-1}, bosDnBar). na (NaN) when A'' is
    na or <= 0 (Pine: x/0 and math.min(1, na) are na), and na never passes the gate. The guards A'' <= 0 and
    range > 0 and the direction test C > O are Pine operators (R-72, `mode`); the min(1, .) terms are built-ins."""
    t = bar.i
    a2 = bar.s("atr14", 2) if "atr14" in ctx.series else NaN
    app = nz(a2, a_t)
    if isna(app) or _cmp(app, "<=", 0.0, mode):
        return NaN
    o1, h1, l1, c1 = (float(ctx.open[t - 1]), float(ctx.high[t - 1]), float(ctx.low[t - 1]),
                      float(ctx.close[t - 1]))
    body, rng = abs(c1 - o1), h1 - l1
    rho = body / rng if _cmp(rng, ">", 0.0, mode) else 0.0
    if d > 0:
        gap, dir_ok = bar.low - float(ctx.high[t - 2]), _cmp(c1, ">", o1, mode)
    else:
        gap, dir_ok = float(ctx.low[t - 2]) - bar.high, _cmp(c1, "<", o1, mode)
    wb, wr, wg, wbos = FVG_Q_WEIGHTS
    bos = 1.0 if bos_bar is not None and t - bos_bar <= FVG_BOS_BARS else 0.0
    q = (wb * min(1.0, body / (FVG_DISP_MULT * app)) + wr * rho + wg * min(1.0, gap / (FVG_GAP_ATR * app))
         + wbos * bos)
    return q if dir_ok else 0.5 * q


def _mitigate(z: Zone, h: float, l: float, mode: str = COMPARE_DEFAULT) -> None:
    """Tracker mitigation 0-3 and near-edge crop (R-L16). The edge tests are Pine operators (R-72, `mode`); the crop
    itself is math.max / math.min (raw)."""
    m = 0
    if z.dir > 0:                       # bullish gap below price, near edge = top, far edge = bottom
        if _cmp(l, "<=", z.top, mode):
            m = 1
        if _cmp(l, "<=", z.ce, mode):
            m = 2
        if _cmp(l, "<=", z.bottom, mode):
            m = 3
        if _cmp(l, "<", z.top, mode):
            z.top = max(z.bottom, l)
    else:                               # bearish gap above price, near edge = bottom, far edge = top
        if _cmp(h, ">=", z.bottom, mode):
            m = 1
        if _cmp(h, ">=", z.ce, mode):
            m = 2
        if _cmp(h, ">=", z.top, mode):
            m = 3
        if _cmp(h, ">", z.bottom, mode):
            z.bottom = min(z.top, h)
    if m > z.mitig:
        z.mitig = m


def _ifvg_drop(z: Zone, c: float, t: int, mode: str = COMPARE_DEFAULT) -> bool:
    """iFVG upkeep at a later bar (R-L18): True when it leaves imIfvg. Price tests are Pine operators (R-72)."""
    if t - z.confBar > TRACK_AGE:
        return True
    if z.dir < 0 and _cmp(c, ">", z.top, mode):      # resistance above, closed back through the top
        return True
    if z.dir > 0 and _cmp(c, "<", z.bottom, mode):   # support below, closed back through the bottom
        return True
    if _cmp(z.bottom, "<", c, mode) and _cmp(c, "<", z.top, mode):
        n_in = getattr(z, "nIn", 0) + 1
        setattr(z, "nIn", n_in)
        if n_in > IFVG_MAX_IN:
            return True
    return False


def _invert(st: M07State, z: Zone, bar: BarView, out: M07OutX, mode: str = COMPARE_DEFAULT) -> None:
    """FVG -> iFVG (ARCH §13.2): original bounds, flipped polarity; overlapping same-polarity iFVGs merge (the
    overlap test is two Pine operators, R-72; the union is math.max / math.min)."""
    top, bot = z.oTop, z.oBot
    d = -z.dir
    for y in st.imIfvg:
        if y.dir == d and _cmp(y.bottom, "<=", top, mode) and _cmp(bot, "<=", y.top, mode):
            y.top, y.bottom = max(y.top, top), min(y.bottom, bot)
            y.oTop, y.oBot = max(y.oTop, top), min(y.oBot, bot)
            y.ce = (y.oTop + y.oBot) / 2.0
            y.nMerged += z.nMerged
            y.gapBar = z.confBar if y.gapBar is None else min(y.gapBar, z.confBar)
            return
    st.imIfvg.append(ZoneX(kind=z.kind, dir=d, top=top, bottom=bot, oTop=top, oBot=bot, formT=z.formT,
                           confT=bar.timeClose, confBar=bar.i, tfSec=z.tfSec, ce=(top + bot) / 2.0,
                           formAtr=z.formAtr, mitig=0, nMerged=z.nMerged, isIfvg=True, liqKey=z.liqKey,
                           invBar=bar.i, lastBar=bar.i, invTop=top, invBot=bot, gapBar=z.confBar))
    out.newIfvg = True
    while len(st.imIfvg) > CAP["imIfvg"]:
        st.imIfvg.pop(0)


def _liq_live(es: EngineState, key: Optional[Key]) -> bool:
    if es.m04 is None:
        return True
    if key is None:
        return False
    for l in list(es.m04.lqPool) + list(es.m04.imPark):
        if l.key() == key and l.st in POOL_STATES:
            return True
    return False


def htf_zone_liq(ctx: RunContext, bar: BarView, z: Zone) -> LiqX:
    """An HTF FVG (M13 Zone) as a Liq candidate (DOL T10; side by kind, DOL §3.1)."""
    side = -1 if z.kind in (KD_FVG_UP, KD_OB_UP) else 1
    top, bot = float(z.top), float(z.bottom)
    price = top if side < 0 else bot
    otop = top if isna(z.oTop) else float(z.oTop)
    obot = bot if isna(z.oBot) else float(z.oBot)
    anchor_t = int(z.confT) if z.confT is not None and not isna(z.confT) else int(z.formT)
    ab = min(_bar_at_time(ctx, int(z.formT)), bar.i)
    w1 = row_open_after(ctx, "H", int(z.formT), bar.i)  # R-93: the third candle's open (the HTF row's bar after formT)
    w1 = int(z.formT) + int(z.tfSec) * 1000 if w1 is None else w1
    return LiqX(id=-1, kind=z.kind, src=SRC_HTF, side=side, tfSec=int(z.tfSec), price=price, top=top, bottom=bot,
                formT=int(z.formT), confT=bar.timeClose, anchorBar=ab, confBar=bar.i,
                keyTk=key_tk(price, ctx.sym.mintick), oTop=otop, oBot=obot, insBar=bar.i, insPrice=price,
                winStart=int(z.formT), winEnd=w1, htfZone=True, anchorT=anchor_t,     # same print = [wT0, wT1)
                wT0=int(z.formT), wT1=w1, wS=int(z.formT))


def step_m07(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M07OutX:
    sw = resolve_sources(ctx.inputs, ctx.tfSec)
    if sw["ob"] or sw["breakers"]:
        raise NotImplementedError("M07 order blocks / breakers (DOL T11): the OB and breaker rules are v2 steps 7-8, "
                                  "defined nowhere SUT-R may read; the inputs are OFF in every style (ARCH §17.2)")
    st: M07StateX = es.m07
    if not isinstance(st, M07StateX):
        raise TypeError("es.m07 must come from sutr_liquidity.init_m07 (M07StateX: the F-11b BOS tracker)")
    out = M07OutX()
    t = bar.i
    h, l, c = bar.high, bar.low, bar.close
    a = bo.m02.atr14 if bo.m02 is not None else NaN
    cm = m07_compare(ctx)                        # R-72 operator rounding ("tv9" default)
    st.cmp = cm
    _bos_step(st, bar, bo, cm)                   # MATH F-11b BOS tracker, before this bar's FVG test

    # (a) iFVG upkeep (records created before t)
    keep: List[Zone] = []
    for z in st.imIfvg:
        if _ifvg_drop(z, c, t, cm):
            out.ifvgRemoved += 1
        else:
            keep.append(z)
    st.imIfvg = keep

    # (b) FVG tracker: age cap, mitigation and crop, inversion (inversion wins)
    keep = []
    for z in st.imFvg:
        if t - z.confBar > TRACK_AGE:
            out.expired += 1
            continue
        if (z.dir > 0 and _cmp(c, "<", z.bottom, cm)) or (z.dir < 0 and _cmp(c, ">", z.top, cm)):
            _invert(st, z, bar, out, cm)
            continue
        _mitigate(z, h, l, cm)
        keep.append(z)
    st.imFvg = keep

    # (c) chart FVG at t (MATH F-11; DOL T9): bullish low_t > high_{t-2}, gap >= 0.15 A_t; bearish mirrored
    if sw["chartFvg"] and t >= 2 and _valid_pos(a, cm):
        h2, l2 = float(ctx.high[t - 2]), float(ctx.low[t - 2])
        z = None
        if _cmp(l, ">", h2, cm) and _cmp(l - h2, ">=", FVG_MIN_ATR * a, cm):
            kind, d, top, bot = KD_FVG_UP, 1, l, h2
        elif _cmp(h, "<", l2, cm) and _cmp(l2 - h, ">=", FVG_MIN_ATR * a, cm):
            kind, d, top, bot = KD_FVG_DN, -1, l2, h
        else:
            kind = None
        if kind is not None:
            prev = None
            for y in st.imFvg:
                if y.kind == kind and getattr(y, "lastBar", y.confBar) == t - 1 and y.mitig == 0:
                    prev = y
            if prev is not None and _liq_live(es, prev.liqKey):
                prev.top, prev.bottom = max(prev.top, top), min(prev.bottom, bot)
                prev.oTop, prev.oBot = max(prev.oTop, top), min(prev.oBot, bot)
                prev.ce = (prev.oTop + prev.oBot) / 2.0
                prev.nMerged += 1
                prev.lastBar = t
                if prev.liqKey is not None:
                    out.voidMerged.append((prev.liqKey, prev.top, prev.bottom, prev.oTop, prev.oBot))
            else:
                side = -d                    # bullish gap is sell-side (below), near edge top (DOL §3.1)
                price = top if side < 0 else bot
                ft = int(ctx.time[t - 1])
                q = fvg_quality(ctx, bar, a, d, st.bosUpBar if d > 0 else st.bosDnBar, cm)
                cand = (not FVG_QUALITY_FILTER) or _cmp(q, ">=", FVG_QMIN, cm)      # MATH F-11b gate (R-10)
                liq = LiqX(id=-1, kind=kind, src=SRC_IMB, side=side, tfSec=ctx.tfSec, price=price, top=top,
                           bottom=bot, formT=ft, confT=bar.timeClose, anchorBar=t - 1, confBar=t,
                           keyTk=key_tk(price, ctx.sym.mintick), oTop=top, oBot=bot, insBar=t, insPrice=price,
                           winStart=ft, winEnd=ft + ctx.tfMs, htfZone=False, anchorT=ft,
                           wS=int(ctx.time[t - 2]))  # R-93: the first candle's open (no window)
                z = ZoneX(kind=kind, dir=d, top=top, bottom=bot, oTop=top, oBot=bot, formT=ft, confT=bar.timeClose,
                          confBar=t, tfSec=ctx.tfSec, ce=(top + bot) / 2.0, formAtr=a, qual=q,
                          liqKey=liq.key() if cand else None, lastBar=t)
                st.imFvg.append(z)                # tracked in imFvg either way (F-11b)
                out.newFvg.append(z)
                if cand:
                    out.toInsert.append(liq)
                else:
                    out.gated += 1
                while len(st.imFvg) > CAP["imFvg"]:
                    st.imFvg.pop(0)

    # (d) HTF FVGs delivered by M13 this bar -> M04 (pool or imPark)
    if sw["htfFvg"] and bo.m13 is not None:
        for zh in bo.m13.htfFvg:
            out.toInsertHtf.append(htf_zone_liq(ctx, bar, zh))
    return out


# =====================================================================================================================
# M04 Liquidity Database (E6)
# =====================================================================================================================


def init_m04(ctx: RunContext) -> M04State:
    m04_compare(ctx)                             # validates scenario["m04_compare"] (R-72)
    return M04State()


class _Bar04:
    """Per-bar context of one M04 step."""

    def __init__(self, ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs, out: M04OutX):
        self.ctx, self.es, self.bar, self.bo, self.out = ctx, es, bar, bo, out
        self.S: M04State = es.m04
        self.t = bar.i
        self.h, self.l, self.c = bar.high, bar.low, bar.close
        self.a = bo.m02.atr14 if bo.m02 is not None else NaN
        self.ae = bo.m02.atrE if bo.m02 is not None else NaN
        self.mt = ctx.sym.mintick
        self.inc = _incumbents(es)
        self.cmp = m04_compare(ctx)              # R-72 operator rounding ("tv9" default)

    def keys_live(self) -> set:
        return {x.key() for x in self.S.lqPool} | {x.key() for x in self.S.imPark}

    def new_id(self) -> int:
        i = self.S.idCounter
        self.S.idCounter += 1
        return i

    def event(self, l: Liq, to: int) -> None:
        self.out.events.append(LifeEvent(key=l.key(), side=l.side, fromSt=int(l.st), toSt=int(to)))

    # -- merge at creation (DOL §3.3) ------------------------------------------------------------------------------
    def merge_target(self, kind: int, price: float) -> Optional[Liq]:
        cm = self.cmp
        cls = MERGE_CLASS[kind]
        tol = MERGE_TOL_ATR * self.a if _valid_pos(self.a, cm) else NaN
        best, bg = None, None
        for j in self.S.lqPool:
            if j.isZone or MERGE_CLASS.get(j.kind) != cls or j.st not in POOL_STATES:
                continue
            g = abs(j.price - price)
            if not (_cmp(g, "==", 0.0, cm) or _cmp(g, "<=", tol, cm)):
                continue
            if bg is None or _cmp(g, "<", bg, cm):          # nearest; ties: the earliest member (R-4)
                best, bg = j, g
        return best

    def merge_into(self, j: Liq, price: float, src: int, anchor_bar: int, count_eq: bool, rc_extra: int) -> None:
        ctx = self.ctx
        cm = self.cmp
        before = (j.price, j.top, j.bottom, j.oTop, j.oBot, j.anchorBar, j.eqCount, j.rc, j.src)
        same = False
        if _cmp(abs(price - j.price), "<=", SAME_PRINT_TICKS * self.mt, cm):
            if anchor_bar == j.anchorBar:
                same = True
            else:
                ws, we = _win(ctx, j)
                if we - ws > ctx.tfMs and 0 <= anchor_bar < ctx.n and ws <= int(ctx.time[anchor_bar]) < we:
                    same = True
        if not same and count_eq:
            j.eqCount += 1
            j.rc = set_bit(j.rc, RC_EQ)
        if _cmp((price - j.price) * j.side, ">", SAME_PRINT_TICKS * self.mt, cm):   # outer print, key frozen
            dlt = price - j.price
            j.price = price
            j.top += dlt
            j.bottom += dlt
            j.oTop += dlt
            j.oBot += dlt
            j.anchorBar = anchor_bar
        b = _src_bit(src)
        if b:
            j.rc = set_bit(j.rc, b)
        for bit in (RC_APPROX, RC_REENTRY):        # RC_REENTRY: a registry entrant on the merge path (R-4)
            if has_bit(rc_extra, bit):
                j.rc = set_bit(j.rc, bit)
        j.src = _display_src(j.src, src)
        if (j.price, j.top, j.bottom, j.oTop, j.oBot, j.anchorBar, j.eqCount, j.rc, j.src) != before:
            self.out.merged.append(j.key())     # a merge that changes no field is not counted (ARCH §20.2 R-4)

    def room_for(self, dist: float) -> bool:
        """R-L13: with a full pool, enter only if strictly nearer than the farthest non-incumbent (trimmed now)."""
        S = self.S
        if len(S.lqPool) < CAP["lqPool"]:
            return True
        f = _farthest(S.lqPool, self.c, self.inc, self.cmp)
        if f is None or not _cmp(dist, "<", abs(f.price - self.c), self.cmp):
            return False
        self.event(f, LiqState.EXPIRED)
        S.lqPool.remove(f)
        return True

    def insert_point(self, *, kind: int, side: int, src: int, tf_sec: int, price: float, form_t: int, conf_t: int,
                     conf_bar: int, anchor_bar: int, win_start: int, win_end: int, count_eq: bool, rc_extra: int = 0,
                     key_ticks: Optional[int] = None, reentry: bool = False, w_t0: Optional[int] = None,
                     w_t1: Optional[int] = None, w_s: Optional[int] = None) -> Optional[Liq]:
        """Merge-or-create of a point level that already passed its arrival checks (DOL §3.3 steps 1-3). w_t0, w_t1,
        w_s: the R-93 window and window start of a created object (a merge never changes the target's)."""
        S = self.S
        ktk = key_tk(price, self.mt) if key_ticks is None else key_ticks
        key = (kind, ktk, form_t)
        if key in self.keys_live():
            return None
        j = self.merge_target(kind, price)
        if j is not None:
            self.merge_into(j, price, src, anchor_bar, count_eq, rc_extra | (RC_REENTRY if reentry else 0))
            return j
        if reentry and not self.room_for(abs(price - self.c)):
            return None
        dep = ZONE_DEPTH_ATR * self.a if _valid_pos(self.a, self.cmp) else 0.0
        top, bot = (price + dep, price) if side > 0 else (price, price - dep)
        rc = _src_bit(src) | rc_extra | (RC_REENTRY if reentry else 0)
        liq = LiqX(id=self.new_id(), kind=kind, src=src, side=side, tfSec=tf_sec, price=price, top=top, bottom=bot,
                   formT=form_t, confT=conf_t, anchorBar=anchor_bar, confBar=conf_bar, keyTk=ktk, oTop=top,
                   oBot=bot, rc=rc, stBar=self.t, insBar=self.t, insPrice=price, winStart=win_start, winEnd=win_end,
                   htfZone=False, anchorT=win_start, wT0=w_t0, wT1=w_t1, wS=w_s)
        S.lqPool.append(liq)
        self.out.inserted.append(key)
        if reentry:
            self.out.reentered.append(key)
        return liq

    # -- arrivals ----------------------------------------------------------------------------------------------------
    def arrival_ok(self, key: Key, side: int, price: float, win_t: int, anchor_t: Optional[int],
                   print_t: Optional[int] = None, outside: bool = False) -> Tuple[bool, int]:
        """Dead key, HOLE after win_t (R-L12), strict trade-through on the arrival bar (outside = True, HTF FVG: a
        touch, R-163 (a)) and (anchored objects) the anchor scan.
        A trade-through or such a touch rejects the arrival and pushes its key to the dead-keys ring (DOL §3.3; X-ARRIVE)."""
        out = self.out
        if key in _dead(self.es):
            out.deadSkipped.append(key)
            return False, -1
        if _hole_in(self.ctx, win_t, self.t):
            out.holeSkipped.append(key)
            return False, -1
        pb = -1
        ok = not (_touched if outside else _traded)(side, price, self.h, self.l, self.cmp)
        if ok and anchor_t is not None:
            ok, pb = anchor_scan(self.ctx, side, price, anchor_t, self.t, print_t, self.cmp)
        if not ok:
            # The key triple is not unique across sources: a chart FVG and an HTF FVG (or a chart swing and a window
            # level) can share (kind, keyTk, formT). A rejected arrival whose key is held by a live object is a
            # duplicate of that object and must not kill it: no dead key then (DOL §5.5 "no dead key live";
            # ARCH §6.2 invariant 2; verifier fix, ES 1h bar 2243).
            if key not in self.keys_live():
                _push_dead(self.es, key)
            out.arrivalRejected.append(key)
            return False, -1
        return True, pb

    def chart_point(self, kind: int, side: int, src: int, price: float, form_t: int, anchor_bar: int,
                    win_start: int, win_end: int, count_eq: bool, w_t0: Optional[int] = None,
                    w_t1: Optional[int] = None, w_s: Optional[int] = None) -> None:
        key = (kind, key_tk(price, self.mt), form_t)
        ok, _ = self.arrival_ok(key, side, price, form_t, None)
        if not ok:
            return
        self.insert_point(kind=kind, side=side, src=src, tf_sec=self.ctx.tfSec, price=price, form_t=form_t,
                          conf_t=self.bar.timeClose, conf_bar=self.t, anchor_bar=anchor_bar, win_start=win_start,
                          win_end=win_end, count_eq=count_eq, w_t0=w_t0, w_t1=w_t1, w_s=w_s)

    def zone_arrival(self, liq: Liq, anchored: bool) -> Optional[Liq]:
        key = liq.key()
        htf = _is_htf_zone(self.ctx, liq)
        t0 = int(liq.formT) if htf else int(self.ctx.time[max(liq.confBar - 2, 0)])
        anchor_t = getattr(liq, "anchorT", liq.formT) if anchored else None
        ok, _ = self.arrival_ok(key, liq.side, liq.price, t0, anchor_t, outside=htf)
        if not ok:
            return None
        if key in self.keys_live():
            return None
        liq.id = self.new_id()
        liq.st = int(LiqState.CONFIRMED)
        liq.stBar = self.t
        b = _src_bit(liq.src)                   # an HTF FVG carries RC_SRC_HTF (R-57); SRC_IMB has no bit
        if b:
            liq.rc = set_bit(liq.rc, b)
        if hasattr(liq, "insBar"):
            liq.insBar = self.t
            liq.insPrice = liq.price
        return liq

    def push_ext(self, *, kind: int, side: int, src: int, tf_sec: int, price: float, form_t: int, win_end: int,
                 rc_extra: int = 0, scan_t: Optional[int] = None, w_t1: Optional[int] = None,
                 print_bar: Optional[int] = None) -> bool:
        """f_pushExt (DOL §3.4): a registry entry pushed when untraded (arrival guard + anchor scan). The scan starts
        at the end of the formation window, scan_t (pivots: the confirming HTF bar's close; window levels: the
        window end = win_end); the HOLE test covers the whole window from form_t (ARCH §20.2 R-3, R-161). The entry's
        R-93 window is [form_t, w_t1) (w_t1 None: win_end). print_bar: the known print bar (R-165 (a); else the
        scan's)."""
        S, out = self.S, self.out
        ktk = key_tk(price, self.mt)
        key = (kind, ktk, form_t)
        if _find(S.lqReg, key) is not None:
            return False
        a_t = win_end if scan_t is None or isna(scan_t) else int(scan_t)
        ok, pb = self.arrival_ok(key, side, price, form_t, a_t, form_t)
        if not ok:
            return False
        pb = pb if print_bar is None else int(print_bar)
        S.lqReg.append(ExtX(kind=kind, src=src, side=side, price=price, tfSec=tf_sec, formT=form_t,
                            confT=self.bar.timeClose, keyTk=ktk, anchorT=a_t, confBar=self.t, anchorBar=pb,
                            winEnd=win_end, rcExtra=rc_extra, wT0=form_t, wT1=win_end if w_t1 is None else w_t1))
        out.pushed.append(key)
        return True


def _period_levels(b: _Bar04, sw: Dict[str, bool]) -> List[Tuple[Any, ...]]:
    """PD/PW/PM, sessions, OR as (src, high, low, formT, winEnd, tfSec, rcExtra, hiBar, loBar), in DOL §3.5 order
    (R-L7)."""
    bo = b.bo
    lv = list(bo.m12.levels) if bo.m12 is not None else []
    by_src: Dict[int, List[Any]] = {}
    for x in lv:
        by_src.setdefault(int(x.src), []).append(x)
    rows: List[Tuple[Any, ...]] = []

    def from_lv(x: Any) -> Tuple[Any, ...]:
        return (int(x.src), float(x.high), float(x.low), int(x.startT), int(x.endT), int(x.tfSec),
                0 if x.exact else RC_APPROX, x.hiBar, x.loBar)

    m13 = bo.m13
    for src, sw_key, flag, valid, hk, lk, tk, tf in (
            (SRC_PD, "pd", "newD", "pdValid", "pdH", "pdL", "pdT", "D"),
            (SRC_PW, "pw", "newW", "pwValid", "pwH", "pwL", "pwT", "W"),
            (SRC_PM, "pm", "newM", "pmValid", "pmH", "pmL", "pmT", "M")):
        if not sw[sw_key]:
            continue
        if src in by_src:
            rows.extend(from_lv(x) for x in by_src[src])
            continue
        if m13 is not None and getattr(m13, flag) and getattr(m13, valid):
            ft = getattr(m13, tk, None)
            if ft is None or isna(ft):
                raise NotImplementedError(
                    f"M04 needs the window start of the {tf} level (DOL §3.2 formT = the window's start time): "
                    f"M13Out has no `{tk}` and M12Out.levels delivered no src {src} level this bar (R-L7)")
            rows.append((src, float(getattr(m13, hk)), float(getattr(m13, lk)), int(ft), b.bar.time,
                         tf_seconds(tf), 0, None, None))
    if sw["sessions"]:
        for src in (SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_CUSTOM):
            rows.extend(from_lv(x) for x in by_src.get(src, []))
    if sw["or"]:
        rows.extend(from_lv(x) for x in by_src.get(SRC_OR, []))
    return rows


def step_m04(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M04OutX:
    sw = resolve_sources(ctx.inputs, ctx.tfSec)
    if sw["openingGaps"]:
        raise NotImplementedError("M04 opening gaps NDOG/NWOG (DOL T12) need the break calendar and PDR, which "
                                  "M12Out does not carry; the input is OFF in every style (ARCH §17.2)")
    out = M04OutX()
    b = _Bar04(ctx, es, bar, bo, out)
    S, t, c = b.S, b.t, b.c
    cm = b.cmp                                   # R-72 operator rounding ("tv9" default; m04_compare)
    m07 = bo.m07

    # (0) void-merge updates of zone Liqs owned here (M07 E5 -> M04 API)
    if m07 is not None:
        for key, top, bot, otop, obot in getattr(m07, "voidMerged", ()):
            z = _find(list(S.lqPool) + list(S.imPark), key)
            if z is None:
                continue
            z.top, z.bottom, z.oTop, z.oBot = top, bot, otop, obot
            z.price = top if z.side < 0 else bot
            z.rc = set_bit(z.rc, RC_VOID)

    # (1) chart swings p = 5 (p = 3 internal pivots are attribute-only: no candidate)
    m03 = bo.m03
    if m03 is not None and sw["chartSwings"]:
        for pv in m03.pivots:
            if pv.p != SWING_P:
                continue
            kind = KD_BSL if pv.side > 0 else KD_SSL
            ab = int(pv.pivotBar)
            ws = int(pv.formT)
            r67_ws = int(ctx.time[ab - SWING_P]) if ab >= SWING_P else None   # R-93: open of chart bar i - 5
            b.chart_point(kind, int(pv.side), SRC_SWING, float(pv.price), ws, ab, ws, ws + ctx.tfMs,
                          sw["eqRegions"] and SRC_SWING in CHART_EQ_SOURCES, w_s=r67_ws)

    # (2) range edges at the freeze bar
    if m03 is not None and sw["rangeEdges"] and m03.rangeFreeze is not None:
        hi_e, lo_e, ft = m03.rangeFreeze
        ft = int(ft)
        b0 = min(_bar_at_time(ctx, ft), t)
        for kind, side, px in ((KD_RNG_H, 1, float(hi_e)), (KD_RNG_L, -1, float(lo_e))):
            pb = b0
            for j in range(b0, t + 1):
                if (side > 0 and _cmp(float(ctx.high[j]), "==", px, cm)) or (
                        side < 0 and _cmp(float(ctx.low[j]), "==", px, cm)):
                    pb = j
                    break
            b.chart_point(kind, side, SRC_RANGE, px, ft, pb, ft, bar.timeClose,
                          sw["eqRegions"] and SRC_RANGE in CHART_EQ_SOURCES, w_t0=ft, w_t1=bar.timeClose, w_s=ft)

    # (3) chart FVG
    if m07 is not None:
        for liq in m07.toInsert:
            z = b.zone_arrival(liq, anchored=False)
            if z is not None:
                S.lqPool.append(z)
                out.inserted.append(z.key())

    # (4) HTF FVG: pool when atrE distance <= 15, else imPark
    if m07 is not None:
        for liq in m07.toInsertHtf:
            z = b.zone_arrival(liq, anchored=True)
            if z is None:
                continue
            # ARCH §20.2 R-1: the Z2 update once on arrival with A' = ATR14 of the previous close, floored at 0;
            # with A' na or <= 0 maxAway stays 0. The arrival bar's own high / low (the zone did not exist earlier).
            a1 = bar.s("atr14", 1) if "atr14" in ctx.series else NaN
            if _valid_pos(a1, cm):
                ma = (z.price - b.l) / a1 if z.side > 0 else (b.h - z.price) / a1
                z.maxAway = max(0.0, ma) if not isna(ma) else 0.0
            else:
                z.maxAway = 0.0
            if _valid_pos(b.ae, cm) and _cmp(abs(z.price - c) / b.ae, "<=", EJECT_ATRE, cm):
                S.lqPool.append(z)
            else:
                S.imPark.append(z)
                out.parked.append(z.key())
            out.inserted.append(z.key())

    # (5) registry pushes: STF pivots, HTF pivots, PD, PW, PM, sessions, OR
    pushed = False
    m13 = bo.m13
    if m13 is not None and (sw["htfSwings"] or sw["stfSwings"]):
        piv = {"STF": [], "HTF": []}
        for pv in m13.pivots:
            row = getattr(pv, "row", None)
            if row is None:
                raise NotImplementedError("M04 registry pivots need PivotEvent.row ('HTF' / 'STF'): ARCH §20.2 R-11, "
                                          "`src` comes from the M13 row, never from tfSec; the M13 provider did not "
                                          "set it")
            row = str(row).upper()
            if row in piv:
                piv[row].append(pv)
        for row, src, on in (("STF", SRC_STF, sw["stfSwings"]), ("HTF", SRC_HTF, sw["htfSwings"])):
            if not on:
                continue
            for pv in piv[row]:
                ft = int(pv.formT)
                w1 = row_open_after(ctx, row[0], ft, t)        # R-93: row bar i + 1's open
                pushed |= b.push_ext(kind=KD_BSL if pv.side > 0 else KD_SSL, side=int(pv.side), src=src,
                                     tf_sec=int(pv.tfSec), price=float(pv.price), form_t=ft,
                                     win_end=ft + int(pv.tfSec) * 1000 if w1 is None else w1,   # same print = [wT0, wT1)
                                     scan_t=getattr(pv, "confT", None), w_t1=w1)
    for src, hi_, lo_, ft, we, tfs, rcx, hb, lb in _period_levels(b, sw):
        for kind, side, px, prt in ((KD_BSL, 1, hi_, hb), (KD_SSL, -1, lo_, lb)):
            if isna(px):
                continue
            pushed |= b.push_ext(kind=kind, side=side, src=src, tf_sec=tfs, price=px, form_t=ft, win_end=we,
                                 rc_extra=rcx, print_bar=prt)

    # (6) registry re-entry within 10 atrE on tau mod 5 = 0 or a push this bar (merge path, countEq = false)
    out.ejRan = True                     # R-93: ejection and park re-entry run on every engine bar
    if bar.tau % REENTRY_TAU_MOD == 0 or pushed:
        out.reRan = True
        dead = _dead(es)
        for e in list(S.lqReg):
            k = e.key()
            if k in b.keys_live() or k in dead or _traded(e.side, e.price, b.h, b.l, cm):
                continue
            if not (_valid_pos(b.ae, cm) and _cmp(abs(e.price - c) / b.ae, "<=", REENTRY_ATRE, cm)):
                continue
            ab = getattr(e, "anchorBar", -1)
            ab = ab if ab is not None and ab >= 0 else min(_bar_at_time(ctx, e.formT), t)
            we = getattr(e, "winEnd", 0) or (e.formT + int(e.tfSec) * 1000)
            cb = getattr(e, "confBar", -1)
            w0 = getattr(e, "wT0", None)
            w0 = e.formT if w0 is None else w0
            w1 = getattr(e, "wT1", None)
            n_ins, n_mrg = len(out.inserted), len(out.merged)
            b.insert_point(kind=e.kind, side=e.side, src=e.src, tf_sec=e.tfSec, price=e.price, form_t=e.formT,
                           conf_t=e.confT, conf_bar=cb if cb is not None and cb >= 0 else t, anchor_bar=ab,
                           win_start=e.formT, win_end=we, count_eq=False, rc_extra=getattr(e, "rcExtra", 0),
                           key_ticks=e.keyTk, reentry=True, w_t0=w0, w_t1=we if w1 is None else w1, w_s=w0)
            if len(out.inserted) > n_ins or len(out.merged) > n_mrg:     # R-93 rule 1: an effectual entry
                out.decisions.append((int(e.kind), int(e.keyTk), int(e.formT), DEC_REENTRY_REG,
                                      abs(e.price - c), float(b.ae)))
                out.decPx.append(float(e.price))

    # (7) park re-entry (every bar) within 10 atrE
    if _valid_pos(b.ae, cm):
        dead = _dead(es)
        for z in list(S.imPark):
            if z.key() in dead or z.st not in POOL_STATES or _traded(z.side, z.price, b.h, b.l, cm):
                continue
            d = abs(z.price - c)
            if not _cmp(d / b.ae, "<=", REENTRY_ATRE, cm):
                continue
            if not b.room_for(d):
                continue
            S.imPark.remove(z)
            z.st = int(LiqState.CONFIRMED)
            z.stBar = t
            if hasattr(z, "insBar"):
                z.insBar = t
                z.insPrice = z.price
            z.rc = set_bit(z.rc, RC_REENTRY)
            S.lqPool.append(z)
            out.reentered.append(z.key())
            out.decisions.append((int(z.kind), int(z.keyTk), int(z.formT), DEC_REENTRY_PARK, d, float(b.ae)))
            out.decPx.append(float(z.price))

    # (8) promotion 3 -> 4 (inserted on an earlier bar, survived E3, origin lockout for zones)
    for l in S.lqPool:
        if l.st != LiqState.CONFIRMED or _ins_bar(l) >= t:
            continue
        if l.kind in LIFE_ZONE_KINDS or not LOCKOUT_ZONES_ONLY:     # lifecycle zones KD 2-5 (R-1, R-56)
            if _is_htf_zone(ctx, l):
                ok = _cmp(l.maxAway, ">=", LOCKOUT_ATR, cm)
            else:
                ok = (t - l.confBar >= LOCKOUT_BARS) and _cmp(l.maxAway, ">=", LOCKOUT_ATR, cm)
            if not ok:
                continue
        b.event(l, LiqState.ACTIVE)
        l.st = int(LiqState.ACTIVE)
        l.stBar = t

    # (9) ejection beyond 15 atrE (descending removal loop)
    if _valid_pos(b.ae, cm):
        for k in range(len(S.lqPool) - 1, -1, -1):
            l = S.lqPool[k]
            if l.st in POOL_STATES and _cmp(abs(l.price - c) / b.ae, ">", EJECT_ATRE, cm):
                b.event(l, LiqState.INVALIDATED)
                S.lqPool.pop(k)
                out.decisions.append((int(l.kind), int(l.keyTk), int(l.formT), DEC_EJECT, abs(l.price - c),
                                      float(b.ae)))
                out.decPx.append(float(l.price))
                if _is_htf_zone(ctx, l):
                    l.st = int(LiqState.CONFIRMED)
                    l.stBar = t
                    S.imPark.append(l)
                    out.parked.append(l.key())

    # (10) budget trim while > 40: farthest first, never the incumbents
    while len(S.lqPool) > CAP["lqPool"]:
        f = _farthest(S.lqPool, c, b.inc, cm)
        if f is None:
            break
        b.event(f, LiqState.EXPIRED)
        S.lqPool.remove(f)

    # (11) registry cap 60: evict the farthest (no lifecycle event)
    while len(S.lqReg) > CAP["lqReg"]:
        S.lqReg.remove(_farthest(S.lqReg, c, None, cm))

    # (12) park cap 30: evict the farthest (state 14 event)
    while len(S.imPark) > CAP["imPark"]:
        f = _farthest(S.imPark, c, None, cm)
        b.event(f, LiqState.EXPIRED)
        S.imPark.remove(f)

    out.sizes = {"lqPool": len(S.lqPool), "lqReg": len(S.lqReg), "imPark": len(S.imPark)}
    return out


# =====================================================================================================================
# M05 Clustering (E7): per-side bounded-span regions (DOL §4.2-§4.3)
# =====================================================================================================================


def init_m05(ctx: RunContext) -> M05State:
    m05_compare(ctx)                             # validates scenario["m05_compare"] (R-72)
    return M05State()


def member_families(l: Liq) -> set:
    """ARCH §20.2 R-13 / R-57: the source families of one region member. A zone member (KD 2-5, 10) counts in the
    imbalance family only (its RC_SRC_* bits are not read); a point member counts the families of its RC_SRC_* bits
    (a merged point pool can span families)."""
    if l.kind in ZONE_KINDS:
        return {FAMILY_IMB}
    return {f for b, f in FAMILY_OF_BIT.items() if has_bit(l.rc, b)}


def step_m05(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M05Out:
    S: M04State = es.m04
    a = bo.m02.atr14 if bo.m02 is not None else NaN
    c = bar.close
    cm = m05_compare(ctx)                        # R-72 operator rounding ("tv9" default)
    a_ok = _valid_pos(a, cm)                     # A_t > 0 (one test, read by the span and by d)
    span = REGION_SPAN_ATR * a if a_ok else NaN
    for l in list(S.lqPool) + list(S.imPark):
        l.regionId = -1
        if has_bit(l.rc, RC_REGION_MULTI):
            l.rc -= RC_REGION_MULTI
        if has_bit(l.rc, RC_CONFLUENCE):
            l.rc -= RC_CONFLUENCE
    groups: List[List[Liq]] = []
    for side in (1, -1):
        # the per-side sort is an array sort (a built-in: raw distances, ties by key; like M17's rank sort)
        mem = sorted((l for l in S.lqPool if l.side == side and l.st in POOL_STATES),
                     key=lambda l: (abs(l.price - c), l.key()))
        cur: Optional[List[Liq]] = None
        for l in mem:
            if cur is not None and _cmp(abs(l.price - cur[0].price), "<=", span, cm):   # bounded span (R-72)
                cur.append(l)
                continue
            if len(groups) >= CAP["lqRegions"]:
                cur = None
                break
            cur = [l]
            groups.append(cur)
    regions: List[Region] = []
    for rid, g in enumerate(groups):
        ps = [l.price for l in g]
        lo, hi = min(ps), max(ps)
        mask = 0
        fams: set = set()
        for l in g:
            mask |= l.rc & RC_SRC_MASK
            fams |= member_families(l)
        n_indep = len({l.formT for l in g})
        fam = len(fams)
        prim = g[0]
        d = abs(prim.price - c) / a if a_ok else NaN
        regions.append(Region(side=prim.side, lo=lo, hi=hi, centre=(lo + hi) / 2.0, nMembers=len(g), nIndep=n_indep,
                              srcMask=mask, touches=sum(l.touches for l in g), dAtr=d, primaryKey=prim.key(),
                              nFam=fam))
        for l in g:
            l.regionId = rid
            if n_indep >= 2:
                l.rc = set_bit(l.rc, RC_REGION_MULTI)
            if fam >= 2:
                l.rc = set_bit(l.rc, RC_CONFLUENCE)
    if es.m05 is not None:
        es.m05.lqRegions = regions
    return M05Out(lqRegions=regions)
