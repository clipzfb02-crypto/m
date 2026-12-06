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
rejections, DOL §3.3), es.m17.bestUp/bestDn (incumbents T+/T- as of t-1, budget trim). Phase A series "holeBar"
(owner M01) when present. Pine semantics: na comparisons are false (MATH §0.3); trade-through is strict (`high > P`,
DOL §2); every loop runs in a fixed order so the pool is deterministic for a bar sequence (DOL §3.5).

Private subclasses (README "rules for module writers": subclass, never rename): LiqX adds insBar (insertion bar,
for "3 -> 4 at insertion + 1"), winStart/winEnd (the print's candle or window, for the same-print rule), htfZone and
anchorT; ExtX adds confBar, anchorBar, winEnd and rcExtra; ZoneX adds lastBar (void-merge run), nIn and invBar
(iFVG upkeep); M07OutX adds voidMerged (the zone-bound updates M04 applies to the Liq it owns) and counters;
M04OutX adds pushed, reentered, parked, deadSkipped and holeSkipped.

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (each is also an archIssue in the Phase 6 report
and README "Open items"; the constant that selects the reading is named in brackets):

R-L1  FVG quality gate (ARCH §17.4 fvgQMin 0.45, DOL T9 "v2 quality >= 0.45"): the quality formula is defined
      nowhere SUT-R may read (MATH F-11 has no quality term). Not applied; Zone.qual stays na. Turning it on raises
      NotImplementedError [FVG_QUALITY_FILTER = False].
R-L2  Origin lockout scope: ARCH §6.2 row "3 -> 4" and MATH F-12 apply it to every candidate; DOL §16 AI-3 and
      FEATURE_REGISTRY LIQ-05 to zones only. Zones only (DOL is the later, specific clarification, and M06 maintains
      maxAway only for zones, DOL Z2) [LOCKOUT_ZONES_ONLY = True].
R-L3  HTF zone maxAway at arrival: DOL Z1 "starts at the arrival gap/A"; MATH F-12 takes the max over u in
      (confBar, t], which is empty on the arrival bar. DOL: (P - low_t)/A_t for side +1, (high_t - P)/A_t for side
      -1, floored at 0, and 0 when A_t is na (Pine math.max would propagate na and lock the zone forever).
R-L4  Dead keys: ARCH §6.2 says every terminal state (incl. 13 and 14) pushes the key; DOL §3.3/§5.2 only 7b, 8, 12
      and arrival rejections, and DOL §3.4 lets ejected/trimmed registry-backed levels re-enter, which a dead key
      would forbid. M04 pushes only arrival rejections; ejection (13) and trim (14) push nothing.
R-L5  Insert order: ARCH §4.2 E6 lists "chart swings, HTF/STF pivots, PD/PW/PM, sessions, OR, range edges"; DOL §3.5
      fixes chart swings, range edges, chart FVG, HTF FVG, registry pushes (STF, HTF, PD, PW, PM, sessions, OR),
      registry re-entry, park re-entry, promotion, ejection, budget trim, registry cap, park cap. DOL's order.
R-L6  Registry levels reach the pool only through the re-entry pass (DOL §3.4: "pushed when untraded"; re-entry
      "on tau mod 5 = 0 or a registry entry was pushed this bar ... through the merge path (countEq = false)"), so a
      registry level never counts EQ. RC_REENTRY ("entered from the registry or park") is set on every pool object
      created from a registry entry or moved back from imPark.
R-L7  PD/PW/PM interface: M12Out.levels says "(sessions, OR, PD/PW/PM via M13)" while M13Out carries pdH/pdL/newD but
      no window start time, which DOL §3.2 makes the formT. Levels with src PD/PW/PM in bo.m12.levels are used; else
      bo.m13's new-period flag + valid flag + an attribute pdT/pwT/pmT (time[1] of the request, Phase 5 S4 column);
      without that attribute NotImplementedError names the interface gap.
R-L8  HTF vs STF row of an M13 pivot: M13Out.pivots carries tfSec only. An attribute `row` ('H'/'S'/'E') wins; else
      tfSec >= the style's nominal HTF row -> SRC_HTF, >= the STF row -> SRC_STF, otherwise EXE (not a source).
R-L9  Style switches (ARCH §17.2): Swing lists "HTF swings" only, so its default enables HTF pivots and not STF pivots
      (the input `htfStfSwings` set explicitly drives both); sessions default OFF when the chart TF > 1h in every
      style (ARCH §20.2 R-11 "Sessions are OFF above 1h"; DOL T4 "ON on <= 1h"; verifier fix: was Swing only);
      Custom ("user") defaults every switch to the Day Trading column; "EQ regions" OFF keeps the
      merge (de-duplication is not optional) but stops eqCount/RC_EQ. OB, breakers, opening gaps ON raise
      NotImplementedError (definitions are v2-only / need the M12 break calendar); OR ON is supported (M12 levels).
R-L10 Same print (DOL §3.3): abs(x - P_j) <= 0.5 tick and (the new print's chart bar == j.anchorBar, or it lies
      inside j's own multi-bar candle/window [winStart, winEnd)). "Chart prints" that count EQ = chart swings and
      range edges [CHART_EQ_SOURCES].
R-L11 Anchor scan (v2 f_anchorScan, "<= 300 bars"; ARCH §20.2 R-11): bars max(barAt(anchorT), t - 300) .. t-1 are
      scanned for a strict trade-through, older bars are assumed untraded; anchorT = the END of the formation window
      (registry pivots: the confirming HTF bar's close PivotEvent.confT; window levels: the window end; verifier fix:
      was the window start). anchorBar (display) = the first bar from barAt(formT) (<= 300 back) printing P exactly,
      else barAt(formT). barAt = first chart bar with time >= T (f_barAtTime) by bisection on `time`; the tfOpenBar map
      of M04State is not needed for that and stays empty. HTF FVGs scan from the zone's confT (the HTF third candle
      close): the middle HTF candle spans the gap by construction.
R-L12 HOLE (ARCH §6.2 "any -> 13: segment break (M01 HOLE inside the level's window)"): an arrival whose window
      (formation bar, t] contains a HOLE bar is not inserted (status unknown; no dead key; listed in holeSkipped)
      [HOLE_BLOCKS_ARRIVAL = True]; the whole window is tested, with no 300-bar cap (ARCH §20.2 R-3; verifier fix).
      Chart FVG window = (t-2, t].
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
R-L19 Regions (DOL §4.2-§4.3): centre = (lo + hi)/2 (DOL; MATH's member mean is not used); primary = nearest member
      (DOL "highest pPrior (the nearest)": pPrior at E7 is t-1's cache); sort ties by key; cap 40 in total (ARCH §6.4;
      DOL says "per side", moot with lqPool <= 40); A_t na -> each member opens its own region (Pine na compare).
      srcMask = union of source bits 0-8; zones (SRC_IMB) have no source bit, so they add no family. M05 writes only
      RC_REGION_MULTI and RC_CONFLUENCE among the dynamic bits; RC_FRESH is left to M17 (ownership unassigned).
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
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sutr_types import (
    CAP, EJECT_ATRE, FVG_MIN_ATR, KD_BSL, KD_FVG_DN, KD_FVG_UP, KD_OB_UP, KD_RNG_H, KD_RNG_L, KD_SSL,
    MERGE_CLASS, MERGE_TOL_ATR, POOL_STATES, RC_APPROX, RC_CONFLUENCE, RC_EQ, RC_REENTRY, RC_REGION_MULTI,
    RC_SRC_HTF, RC_SRC_OR, RC_SRC_PD, RC_SRC_PM, RC_SRC_PW, RC_SRC_RANGE, RC_SRC_SESS, RC_SRC_STF, RC_SRC_SWING,
    RC_VOID, REENTRY_ATRE, REENTRY_TAU_MOD, SRC_ASIA, SRC_CUSTOM, SRC_DISPLAY_ORDER, SRC_HTF, SRC_IMB, SRC_LDN,
    SRC_NYAM, SRC_NYPM, SRC_OR, SRC_PD, SRC_PM, SRC_PW, SRC_RANGE, SRC_STF, SRC_SWING, ZONE_DEPTH_ATR, BarOutputs,
    BarView, EngineState, Ext, Key, LifeEvent, Liq, LiqState, M04Out, M04State, M05Out, M05State, M07Out, M07State,
    NaN, Region, RunContext, Zone, has_bit, isna, key_tk, set_bit, tf_seconds,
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
FVG_QUALITY_FILTER = False        # R-L1
HOLE_BLOCKS_ARRIVAL = True        # R-L12
CHART_EQ_SOURCES = frozenset({SRC_SWING, SRC_RANGE})   # R-L10

#: source -> its reason-code bit (DOL §12.3); SRC_SWING_INT and SRC_IMB have none
SRC_RC_BIT: Dict[int, int] = {
    SRC_SWING: RC_SRC_SWING, SRC_STF: RC_SRC_STF, SRC_HTF: RC_SRC_HTF, SRC_PD: RC_SRC_PD, SRC_PW: RC_SRC_PW,
    SRC_PM: RC_SRC_PM, SRC_ASIA: RC_SRC_SESS, SRC_LDN: RC_SRC_SESS, SRC_NYAM: RC_SRC_SESS, SRC_NYPM: RC_SRC_SESS,
    SRC_CUSTOM: RC_SRC_SESS, SRC_RANGE: RC_SRC_RANGE, SRC_OR: RC_SRC_OR}
RC_SRC_MASK = (1 << 9) - 1
SESSION_SRCS = frozenset({SRC_ASIA, SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_CUSTOM})
_DISPLAY_RANK = {s: k for k, s in enumerate(SRC_DISPLAY_ORDER)}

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


# ---- private subclasses ------------------------------------------------------------------------------------------------
@dataclass(eq=False)
class LiqX(Liq):
    insBar: int = -1          # bar it entered lqPool (promotion 3 -> 4 needs t >= insBar + 1)
    winStart: int = 0         # the print's own candle / window [ms] (same-print rule, R-L10)
    winEnd: int = 0
    htfZone: bool = False     # HTF FVG: ejected to imPark, maxAway-only lockout
    anchorT: int = 0          # time the arrival anchor scan starts from [ms]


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


@dataclass
class M07OutX(M07Out):
    voidMerged: List[Tuple[Key, float, float, float, float]] = field(default_factory=list)  # key, top, bottom, oTop, oBot
    expired: int = 0
    ifvgRemoved: int = 0


@dataclass
class M04OutX(M04Out):
    pushed: List[Key] = field(default_factory=list)        # registry pushes this bar
    reentered: List[Key] = field(default_factory=list)     # created from the registry or moved back from imPark
    parked: List[Key] = field(default_factory=list)        # moved to imPark (arrival beyond 15 atrE, or ejection)
    deadSkipped: List[Key] = field(default_factory=list)   # arrivals whose key is already dead (no insert, no push)
    holeSkipped: List[Key] = field(default_factory=list)   # R-L12


# ---- helpers -------------------------------------------------------------------------------------------------------------
def _valid_pos(x: float) -> bool:
    return not isna(x) and x > 0


def _bar_at_time(ctx: RunContext, t_ms: int) -> int:
    """f_barAtTime: the first chart bar with time >= t_ms (n when none)."""
    return bisect.bisect_left(ctx.time, t_ms)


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
    return l.isZone and l.src == SRC_HTF


def _traded(side: int, price: float, high: float, low: float) -> bool:
    """Strict trade-through (DOL §2): side +1 high > P, side -1 low < P; na compares false."""
    return high > price if side > 0 else low < price


def _hole_in(ctx: RunContext, b0: int, t: int) -> bool:
    """A HOLE bar in (b0, t] (R-L12; ARCH §20.2 R-3: the whole formation window, no 300-bar cap: that cap belongs
    to the anchor scan's trade-through test only)."""
    if not HOLE_BLOCKS_ARRIVAL:
        return False
    hb = ctx.series.get("holeBar")
    if hb is None:
        return False
    for j in range(max(b0 + 1, 0), t + 1):
        v = hb[j]
        if not isna(v) and bool(v):
            return True
    return False


def anchor_scan(ctx: RunContext, side: int, price: float, anchor_t: int, t: int,
                print_t: Optional[int] = None) -> Tuple[bool, int]:
    """v2 f_anchorScan as DOL §3.3 states it (R-L11; ARCH §20.2 R-11): (valid, printBar). Valid = no chart bar in
    [max(barAt(anchor_t), t - 300), t - 1] traded through P, anchor_t being the end of the formation window (HTF
    FVG: confT). printBar (display only) = the first bar in [max(barAt(print_t), t - 300), t] printing P exactly,
    else barAt(print_t); print_t defaults to anchor_t (a window level prints inside its own window)."""
    b0 = min(_bar_at_time(ctx, anchor_t), t)
    lo = max(b0, t - ANCHOR_SCAN_MAX, 0)
    hi_, lo_ = ctx.high, ctx.low
    for j in range(lo, t):
        if _traded(side, price, float(hi_[j]), float(lo_[j])):
            return False, b0
    p0 = b0 if print_t is None else min(_bar_at_time(ctx, print_t), t)
    for j in range(max(p0, t - ANCHOR_SCAN_MAX, 0), t + 1):
        if (side > 0 and float(hi_[j]) == price) or (side < 0 and float(lo_[j]) == price):
            return True, j
    return True, p0


def _farthest(items: Sequence[Any], c: float, skip: Optional[set] = None) -> Optional[Any]:
    """The item with the largest abs(price - c); ties -> the larger key (R-L15)."""
    best, bk = None, None
    for x in items:
        k = x.key()
        if skip and k in skip:
            continue
        cand = (abs(x.price - c), k)
        if bk is None or cand > bk:
            best, bk = x, cand
    return best


def _incumbents(es: EngineState) -> set:
    m17 = es.m17
    out = set()
    if m17 is not None:
        for b in (m17.bestUp, m17.bestDn):
            if b is not None:
                out.add(b.key())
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


def _display_src(a: int, b: int) -> int:
    return a if _DISPLAY_RANK.get(a, 99) <= _DISPLAY_RANK.get(b, 99) else b


def _src_bit(src: int) -> int:
    return SRC_RC_BIT.get(src, 0)


# =====================================================================================================================
# M07 Imbalance Engine (E5): FVG detect, void merge, mitigation crop, FVG -> iFVG; candidates handed to M04
# =====================================================================================================================


def init_m07(ctx: RunContext) -> M07State:
    return M07State()


def _mitigate(z: Zone, h: float, l: float) -> None:
    """Tracker mitigation 0-3 and near-edge crop (R-L16)."""
    m = 0
    if z.dir > 0:                       # bullish gap below price, near edge = top, far edge = bottom
        if l <= z.top:
            m = 1
        if l <= z.ce:
            m = 2
        if l <= z.bottom:
            m = 3
        if l < z.top:
            z.top = max(z.bottom, l)
    else:                               # bearish gap above price, near edge = bottom, far edge = top
        if h >= z.bottom:
            m = 1
        if h >= z.ce:
            m = 2
        if h >= z.top:
            m = 3
        if h > z.bottom:
            z.bottom = min(z.top, h)
    if m > z.mitig:
        z.mitig = m


def _ifvg_drop(z: Zone, c: float, t: int) -> bool:
    """iFVG upkeep at a later bar (R-L18): True when it leaves imIfvg."""
    if t - z.confBar > TRACK_AGE:
        return True
    if z.dir < 0 and c > z.top:          # resistance above, closed back through the top
        return True
    if z.dir > 0 and c < z.bottom:       # support below, closed back through the bottom
        return True
    if z.bottom < c < z.top:
        n_in = getattr(z, "nIn", 0) + 1
        setattr(z, "nIn", n_in)
        if n_in > IFVG_MAX_IN:
            return True
    return False


def _invert(st: M07State, z: Zone, bar: BarView, out: M07OutX) -> None:
    """FVG -> iFVG (ARCH §13.2): original bounds, flipped polarity; overlapping same-polarity iFVGs merge."""
    top, bot = z.oTop, z.oBot
    d = -z.dir
    for y in st.imIfvg:
        if y.dir == d and y.bottom <= top and bot <= y.top:
            y.top, y.bottom = max(y.top, top), min(y.bottom, bot)
            y.oTop, y.oBot = max(y.oTop, top), min(y.oBot, bot)
            y.ce = (y.oTop + y.oBot) / 2.0
            y.nMerged += z.nMerged
            return
    st.imIfvg.append(ZoneX(kind=z.kind, dir=d, top=top, bottom=bot, oTop=top, oBot=bot, formT=z.formT,
                           confT=bar.timeClose, confBar=bar.i, tfSec=z.tfSec, ce=(top + bot) / 2.0,
                           formAtr=z.formAtr, mitig=0, nMerged=z.nMerged, isIfvg=True, liqKey=z.liqKey,
                           invBar=bar.i, lastBar=bar.i))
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
    return LiqX(id=-1, kind=z.kind, src=SRC_HTF, side=side, tfSec=int(z.tfSec), price=price, top=top, bottom=bot,
                formT=int(z.formT), confT=bar.timeClose, anchorBar=ab, confBar=bar.i,
                keyTk=key_tk(price, ctx.sym.mintick), oTop=otop, oBot=obot, insBar=bar.i, winStart=int(z.formT),
                winEnd=int(z.formT) + int(z.tfSec) * 1000, htfZone=True, anchorT=anchor_t)


def step_m07(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M07OutX:
    sw = resolve_sources(ctx.inputs, ctx.tfSec)
    if sw["ob"] or sw["breakers"]:
        raise NotImplementedError("M07 order blocks / breakers (DOL T11): the OB and breaker rules are v2 steps 7-8, "
                                  "defined nowhere SUT-R may read; the inputs are OFF in every style (ARCH §17.2)")
    if FVG_QUALITY_FILTER:
        raise NotImplementedError("FVG quality gate fvgQMin 0.45 (ARCH §17.4): the v2 quality formula is not defined "
                                  "in ARCH or MATH F-11 (R-L1)")
    st: M07State = es.m07
    out = M07OutX()
    t = bar.i
    h, l, c = bar.high, bar.low, bar.close
    a = bo.m02.atr14 if bo.m02 is not None else NaN

    # (a) iFVG upkeep (records created before t)
    keep: List[Zone] = []
    for z in st.imIfvg:
        if _ifvg_drop(z, c, t):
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
        if (z.dir > 0 and c < z.bottom) or (z.dir < 0 and c > z.top):
            _invert(st, z, bar, out)
            continue
        _mitigate(z, h, l)
        keep.append(z)
    st.imFvg = keep

    # (c) chart FVG at t (MATH F-11; DOL T9): bullish low_t > high_{t-2}, gap >= 0.15 A_t; bearish mirrored
    if sw["chartFvg"] and t >= 2 and _valid_pos(a):
        h2, l2 = float(ctx.high[t - 2]), float(ctx.low[t - 2])
        z = None
        if l > h2 and (l - h2) >= FVG_MIN_ATR * a:
            kind, d, top, bot = KD_FVG_UP, 1, l, h2
        elif h < l2 and (l2 - h) >= FVG_MIN_ATR * a:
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
                liq = LiqX(id=-1, kind=kind, src=SRC_IMB, side=side, tfSec=ctx.tfSec, price=price, top=top,
                           bottom=bot, formT=ft, confT=bar.timeClose, anchorBar=t - 1, confBar=t,
                           keyTk=key_tk(price, ctx.sym.mintick), oTop=top, oBot=bot, insBar=t, winStart=ft,
                           winEnd=ft + ctx.tfMs, htfZone=False, anchorT=ft)
                z = ZoneX(kind=kind, dir=d, top=top, bottom=bot, oTop=top, oBot=bot, formT=ft, confT=bar.timeClose,
                          confBar=t, tfSec=ctx.tfSec, ce=(top + bot) / 2.0, formAtr=a, liqKey=liq.key(), lastBar=t)
                st.imFvg.append(z)
                out.newFvg.append(z)
                out.toInsert.append(liq)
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
        cls = MERGE_CLASS[kind]
        tol = MERGE_TOL_ATR * self.a if _valid_pos(self.a) else NaN
        best, bg = None, None
        for j in self.S.lqPool:
            if j.isZone or MERGE_CLASS.get(j.kind) != cls or j.st not in POOL_STATES:
                continue
            g = abs(j.price - price)
            if not (g == 0.0 or g <= tol):
                continue
            if bg is None or g < bg:
                best, bg = j, g
        return best

    def merge_into(self, j: Liq, price: float, src: int, anchor_bar: int, count_eq: bool, rc_extra: int) -> None:
        ctx = self.ctx
        before = (j.price, j.top, j.bottom, j.oTop, j.oBot, j.anchorBar, j.eqCount, j.rc, j.src)
        same = False
        if abs(price - j.price) <= SAME_PRINT_TICKS * self.mt:
            if anchor_bar == j.anchorBar:
                same = True
            else:
                ws, we = _win(ctx, j)
                if we - ws > ctx.tfMs and 0 <= anchor_bar < ctx.n and ws <= int(ctx.time[anchor_bar]) < we:
                    same = True
        if not same and count_eq:
            j.eqCount += 1
            j.rc = set_bit(j.rc, RC_EQ)
        if (price - j.price) * j.side > SAME_PRINT_TICKS * self.mt:      # outer print: shift outward, key frozen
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
        for bit in (RC_APPROX,):
            if has_bit(rc_extra, bit):
                j.rc = set_bit(j.rc, bit)
        j.src = _display_src(src, j.src)
        if (j.price, j.top, j.bottom, j.oTop, j.oBot, j.anchorBar, j.eqCount, j.rc, j.src) != before:
            self.out.merged.append(j.key())     # a merge that changes no field is not counted (ARCH §20.2 R-4)

    def room_for(self, dist: float) -> bool:
        """R-L13: with a full pool, enter only if strictly nearer than the farthest non-incumbent (trimmed now)."""
        S = self.S
        if len(S.lqPool) < CAP["lqPool"]:
            return True
        f = _farthest(S.lqPool, self.c, self.inc)
        if f is None or not dist < abs(f.price - self.c):
            return False
        self.event(f, LiqState.EXPIRED)
        S.lqPool.remove(f)
        return True

    def insert_point(self, *, kind: int, side: int, src: int, tf_sec: int, price: float, form_t: int, conf_t: int,
                     conf_bar: int, anchor_bar: int, win_start: int, win_end: int, count_eq: bool, rc_extra: int = 0,
                     key_ticks: Optional[int] = None, reentry: bool = False) -> Optional[Liq]:
        """Merge-or-create of a point level that already passed its arrival checks (DOL §3.3 steps 1-3)."""
        S = self.S
        ktk = key_tk(price, self.mt) if key_ticks is None else key_ticks
        key = (kind, ktk, form_t)
        if key in self.keys_live():
            return None
        j = self.merge_target(kind, price)
        if j is not None:
            self.merge_into(j, price, src, anchor_bar, count_eq, rc_extra)
            return j
        if reentry and not self.room_for(abs(price - self.c)):
            return None
        dep = ZONE_DEPTH_ATR * self.a if _valid_pos(self.a) else 0.0
        top, bot = (price + dep, price) if side > 0 else (price, price - dep)
        rc = _src_bit(src) | rc_extra | (RC_REENTRY if reentry else 0)
        liq = LiqX(id=self.new_id(), kind=kind, src=src, side=side, tfSec=tf_sec, price=price, top=top, bottom=bot,
                   formT=form_t, confT=conf_t, anchorBar=anchor_bar, confBar=conf_bar, keyTk=ktk, oTop=top,
                   oBot=bot, rc=rc, stBar=self.t, insBar=self.t, winStart=win_start, winEnd=win_end,
                   htfZone=False, anchorT=win_start)
        S.lqPool.append(liq)
        self.out.inserted.append(key)
        if reentry:
            self.out.reentered.append(key)
        return liq

    # -- arrivals ----------------------------------------------------------------------------------------------------
    def arrival_ok(self, key: Key, side: int, price: float, b0: int, anchor_t: Optional[int],
                   print_t: Optional[int] = None) -> Tuple[bool, int]:
        """Dead key, HOLE, strict trade-through on the arrival bar and (anchored objects) the anchor scan.
        A trade-through rejects the arrival and pushes its key to the dead-keys ring (DOL §3.3; X-ARRIVE)."""
        out = self.out
        if key in _dead(self.es):
            out.deadSkipped.append(key)
            return False, -1
        if _hole_in(self.ctx, b0, self.t):
            out.holeSkipped.append(key)
            return False, -1
        pb = -1
        ok = not _traded(side, price, self.h, self.l)
        if ok and anchor_t is not None:
            ok, pb = anchor_scan(self.ctx, side, price, anchor_t, self.t, print_t)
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
                    win_start: int, win_end: int, b0: int, count_eq: bool) -> None:
        key = (kind, key_tk(price, self.mt), form_t)
        ok, _ = self.arrival_ok(key, side, price, b0, None)
        if not ok:
            return
        self.insert_point(kind=kind, side=side, src=src, tf_sec=self.ctx.tfSec, price=price, form_t=form_t,
                          conf_t=self.bar.timeClose, conf_bar=self.t, anchor_bar=anchor_bar, win_start=win_start,
                          win_end=win_end, count_eq=count_eq)

    def zone_arrival(self, liq: Liq, anchored: bool) -> Optional[Liq]:
        key = liq.key()
        b0 = liq.confBar - 2 if not _is_htf_zone(self.ctx, liq) else min(_bar_at_time(self.ctx, liq.formT), self.t)
        anchor_t = getattr(liq, "anchorT", liq.formT) if anchored else None
        ok, _ = self.arrival_ok(key, liq.side, liq.price, b0, anchor_t)
        if not ok:
            return None
        if key in self.keys_live():
            return None
        liq.id = self.new_id()
        liq.st = int(LiqState.CONFIRMED)
        liq.stBar = self.t
        if hasattr(liq, "insBar"):
            liq.insBar = self.t
        return liq

    def push_ext(self, *, kind: int, side: int, src: int, tf_sec: int, price: float, form_t: int, win_end: int,
                 rc_extra: int = 0, scan_t: Optional[int] = None) -> bool:
        """f_pushExt (DOL §3.4): a registry entry pushed when untraded (arrival guard + anchor scan). The scan starts
        at the end of the formation window, scan_t (pivots: the confirming HTF bar's close; window levels: the
        window end = win_end); the HOLE test covers the whole window from form_t (ARCH §20.2 R-3, R-11)."""
        S, out = self.S, self.out
        ktk = key_tk(price, self.mt)
        key = (kind, ktk, form_t)
        if _find(S.lqReg, key) is not None:
            return False
        b0 = min(_bar_at_time(self.ctx, form_t), self.t)
        a_t = win_end if scan_t is None or isna(scan_t) else int(scan_t)
        ok, pb = self.arrival_ok(key, side, price, b0, a_t, form_t)
        if not ok:
            return False
        S.lqReg.append(ExtX(kind=kind, src=src, side=side, price=price, tfSec=tf_sec, formT=form_t,
                            confT=self.bar.timeClose, keyTk=ktk, anchorT=a_t, confBar=self.t, anchorBar=pb,
                            winEnd=win_end, rcExtra=rc_extra))
        out.pushed.append(key)
        return True


def _period_levels(b: _Bar04, sw: Dict[str, bool]) -> List[Tuple[int, float, float, int, int, int, int]]:
    """PD/PW/PM, sessions, OR as (src, high, low, formT, winEnd, tfSec, rcExtra), in DOL §3.5 order (R-L7)."""
    bo = b.bo
    lv = list(bo.m12.levels) if bo.m12 is not None else []
    by_src: Dict[int, List[Any]] = {}
    for x in lv:
        by_src.setdefault(int(x.src), []).append(x)
    rows: List[Tuple[int, float, float, int, int, int, int]] = []

    def from_lv(x: Any) -> Tuple[int, float, float, int, int, int, int]:
        return (int(x.src), float(x.high), float(x.low), int(x.startT), int(x.endT), int(x.tfSec),
                0 if x.exact else RC_APPROX)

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
                         tf_seconds(tf), 0))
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
            b.chart_point(kind, int(pv.side), SRC_SWING, float(pv.price), ws, ab, ws, ws + ctx.tfMs, ab,
                          sw["eqRegions"] and SRC_SWING in CHART_EQ_SOURCES)

    # (2) range edges at the freeze bar
    if m03 is not None and sw["rangeEdges"] and m03.rangeFreeze is not None:
        hi_e, lo_e, ft = m03.rangeFreeze
        ft = int(ft)
        b0 = min(_bar_at_time(ctx, ft), t)
        for kind, side, px in ((KD_RNG_H, 1, float(hi_e)), (KD_RNG_L, -1, float(lo_e))):
            pb = b0
            for j in range(b0, t + 1):
                if (side > 0 and float(ctx.high[j]) == px) or (side < 0 and float(ctx.low[j]) == px):
                    pb = j
                    break
            b.chart_point(kind, side, SRC_RANGE, px, ft, pb, ft, bar.timeClose, b0,
                          sw["eqRegions"] and SRC_RANGE in CHART_EQ_SOURCES)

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
            ma = (z.price - b.l) / b.a if z.side > 0 else (b.h - z.price) / b.a
            z.maxAway = max(0.0, ma) if _valid_pos(b.a) and not isna(ma) else 0.0
            if _valid_pos(b.ae) and abs(z.price - c) / b.ae <= EJECT_ATRE:
                S.lqPool.append(z)
            else:
                S.imPark.append(z)
                out.parked.append(z.key())
            out.inserted.append(z.key())

    # (5) registry pushes: STF pivots, HTF pivots, PD, PW, PM, sessions, OR
    pushed = False
    m13 = bo.m13
    if m13 is not None and (sw["htfSwings"] or sw["stfSwings"]):
        hs, ss, _ = style_rows_sec(ctx.inputs)
        piv = {"S": [], "H": []}
        for pv in m13.pivots:
            row = getattr(pv, "row", None)
            row = str(row)[:1].upper() if row else ("H" if pv.tfSec >= hs else ("S" if pv.tfSec >= ss else "E"))
            if row in piv:
                piv[row].append(pv)
        for row, src, on in (("S", SRC_STF, sw["stfSwings"]), ("H", SRC_HTF, sw["htfSwings"])):
            if not on:
                continue
            for pv in piv[row]:
                ft = int(pv.formT)
                pushed |= b.push_ext(kind=KD_BSL if pv.side > 0 else KD_SSL, side=int(pv.side), src=src,
                                     tf_sec=int(pv.tfSec), price=float(pv.price), form_t=ft,
                                     win_end=ft + int(pv.tfSec) * 1000, scan_t=getattr(pv, "confT", None))
    for src, hi_, lo_, ft, we, tfs, rcx in _period_levels(b, sw):
        for kind, side, px in ((KD_BSL, 1, hi_), (KD_SSL, -1, lo_)):
            if isna(px):
                continue
            pushed |= b.push_ext(kind=kind, side=side, src=src, tf_sec=tfs, price=px, form_t=ft, win_end=we,
                                 rc_extra=rcx)

    # (6) registry re-entry within 10 atrE on tau mod 5 = 0 or a push this bar (merge path, countEq = false)
    if bar.tau % REENTRY_TAU_MOD == 0 or pushed:
        dead = _dead(es)
        for e in list(S.lqReg):
            k = e.key()
            if k in b.keys_live() or k in dead or _traded(e.side, e.price, b.h, b.l):
                continue
            if not (_valid_pos(b.ae) and abs(e.price - c) / b.ae <= REENTRY_ATRE):
                continue
            ab = getattr(e, "anchorBar", -1)
            ab = ab if ab is not None and ab >= 0 else min(_bar_at_time(ctx, e.formT), t)
            we = getattr(e, "winEnd", 0) or (e.formT + int(e.tfSec) * 1000)
            cb = getattr(e, "confBar", -1)
            b.insert_point(kind=e.kind, side=e.side, src=e.src, tf_sec=e.tfSec, price=e.price, form_t=e.formT,
                           conf_t=e.confT, conf_bar=cb if cb is not None and cb >= 0 else t, anchor_bar=ab,
                           win_start=e.formT, win_end=we, count_eq=False, rc_extra=getattr(e, "rcExtra", 0),
                           key_ticks=e.keyTk, reentry=True)

    # (7) park re-entry (every bar) within 10 atrE
    if _valid_pos(b.ae):
        dead = _dead(es)
        for z in list(S.imPark):
            if z.key() in dead or z.st not in POOL_STATES or _traded(z.side, z.price, b.h, b.l):
                continue
            d = abs(z.price - c)
            if not d / b.ae <= REENTRY_ATRE:
                continue
            if not b.room_for(d):
                continue
            S.imPark.remove(z)
            z.st = int(LiqState.CONFIRMED)
            z.stBar = t
            if hasattr(z, "insBar"):
                z.insBar = t
            z.rc = set_bit(z.rc, RC_REENTRY)
            S.lqPool.append(z)
            out.reentered.append(z.key())

    # (8) promotion 3 -> 4 (inserted on an earlier bar, survived E3, origin lockout for zones)
    for l in S.lqPool:
        if l.st != LiqState.CONFIRMED or _ins_bar(l) >= t:
            continue
        if l.isZone or not LOCKOUT_ZONES_ONLY:
            if _is_htf_zone(ctx, l):
                ok = l.maxAway >= LOCKOUT_ATR
            else:
                ok = (t - l.confBar >= LOCKOUT_BARS) and l.maxAway >= LOCKOUT_ATR
            if not ok:
                continue
        b.event(l, LiqState.ACTIVE)
        l.st = int(LiqState.ACTIVE)
        l.stBar = t

    # (9) ejection beyond 15 atrE (descending removal loop)
    if _valid_pos(b.ae):
        for k in range(len(S.lqPool) - 1, -1, -1):
            l = S.lqPool[k]
            if l.st in POOL_STATES and abs(l.price - c) / b.ae > EJECT_ATRE:
                b.event(l, LiqState.INVALIDATED)
                S.lqPool.pop(k)
                if _is_htf_zone(ctx, l):
                    l.st = int(LiqState.CONFIRMED)
                    l.stBar = t
                    S.imPark.append(l)
                    out.parked.append(l.key())

    # (10) budget trim while > 40: farthest first, never the incumbents
    while len(S.lqPool) > CAP["lqPool"]:
        f = _farthest(S.lqPool, c, b.inc)
        if f is None:
            break
        b.event(f, LiqState.EXPIRED)
        S.lqPool.remove(f)

    # (11) registry cap 60: evict the farthest (no lifecycle event)
    while len(S.lqReg) > CAP["lqReg"]:
        S.lqReg.remove(_farthest(S.lqReg, c))

    # (12) park cap 30: evict the farthest (state 14 event)
    while len(S.imPark) > CAP["imPark"]:
        f = _farthest(S.imPark, c)
        b.event(f, LiqState.EXPIRED)
        S.imPark.remove(f)

    out.sizes = {"lqPool": len(S.lqPool), "lqReg": len(S.lqReg), "imPark": len(S.imPark)}
    return out


# =====================================================================================================================
# M05 Clustering (E7): per-side bounded-span regions (DOL §4.2-§4.3)
# =====================================================================================================================


def init_m05(ctx: RunContext) -> M05State:
    return M05State()


def step_m05(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M05Out:
    S: M04State = es.m04
    a = bo.m02.atr14 if bo.m02 is not None else NaN
    c = bar.close
    span = REGION_SPAN_ATR * a if _valid_pos(a) else NaN
    for l in list(S.lqPool) + list(S.imPark):
        l.regionId = -1
        if has_bit(l.rc, RC_REGION_MULTI):
            l.rc -= RC_REGION_MULTI
        if has_bit(l.rc, RC_CONFLUENCE):
            l.rc -= RC_CONFLUENCE
    groups: List[List[Liq]] = []
    for side in (1, -1):
        mem = sorted((l for l in S.lqPool if l.side == side and l.st in POOL_STATES),
                     key=lambda l: (abs(l.price - c), l.key()))
        cur: Optional[List[Liq]] = None
        for l in mem:
            if cur is not None and abs(l.price - cur[0].price) <= span:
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
        for l in g:
            mask |= l.rc & RC_SRC_MASK
        n_indep = len({l.formT for l in g})
        fam = bin(mask).count("1")
        prim = g[0]
        d = abs(prim.price - c) / a if _valid_pos(a) else NaN
        regions.append(Region(side=prim.side, lo=lo, hi=hi, centre=(lo + hi) / 2.0, nMembers=len(g), nIndep=n_indep,
                              srcMask=mask, touches=sum(l.touches for l in g), dAtr=d, primaryKey=prim.key()))
        for l in g:
            l.regionId = rid
            if n_indep >= 2:
                l.rc = set_bit(l.rc, RC_REGION_MULTI)
            if fam >= 2:
                l.rc = set_bit(l.rc, RC_CONFLUENCE)
    if es.m05 is not None:
        es.m05.lqRegions = regions
    return M05Out(lqRegions=regions)
