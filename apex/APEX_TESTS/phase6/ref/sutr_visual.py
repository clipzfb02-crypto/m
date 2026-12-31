"""sutr_visual: SUT-R M25 Visual Engine after R-106 ("DOL only"; V4 at E16; V1 and V2-V3 in Phase C; end-of-run sets).

Rewritten for gap G5 (2026-12-18) from apex/APEX_ARCHITECTURE.md ("ARCH") §20.2 R-106 items 5, 7 and 12, R-107,
R-108, R-109, R-111, R-115, R-69, R-94, R-90 and §4.3 (V1-V5), §7.3 (f_tag, f_fmtProb), §9.1, §9.2, §13.2, §13.5,
§16.3; VALIDATION_PLAN DEV-57 (X-DOL, test 47) and §1.2. Independence (VALIDATION_PLAN §1.1): the Pine under test, its
Phase 5 snapshots and indicators/dol_engine.pine were not opened.

R-106 removed BUY/SELL completely: no markers, no outcome tags, no scenario status, no invalidation line, no
reward-to-risk text. M25 reads no M23 output.

Phase 5 reference: phase5/ref/ref_s11_cone.py `cone_at` (the drawn cone) is IMPORTED UNCHANGED for the opt-in cone.

What this file provides (README "Function signatures")
    init_m25(ctx) -> M25StateX
    events_m25(ctx, es, bar, bo) -> None     E16 (V4): the outcome line (R-147) and the display model at x0
    v1_m25(ctx, es, bar, bo) -> None         V1: the opt-in path and cone polylines (OFF by default), grey
    v23_m25(ctx, es, bar, bo) -> None        V2-V3: the fixed-count objects moved by setters; tables shown
    drawings_m25(ctx, es) -> Drawings        end-of-run sets (VALIDATION_PLAN §1.2)
Formatters (ARCH §7.3, R-41): f_tag, f_fmtProb, f_fmtR, f_x, tostr0; pct_ok (the X-K4 / L-PCT string rule, M26).

Roles (the `role` field of every exported object)
    lines    "target" (state "target": the shown DOL point level; state "other": the opt-in other-side target),
             "targetExtra" (Detailed top 3), "classicGlow", "classicTether"
    boxes    "targetZone" (the shown DOL zone; state "other" for the other side), "classicZone",
             "ifvgBox" (Classic look: the inversion gaps)
    labels   "dolLabel", "dolNone" (grey no-target label), "nonStandard" (R-111 notice), "pathEnd",
             "targetExtraLabel" (Detailed), "targetLabel" (state "other": the other-side target), "classicLabel"
    polylines "path", "cone" (only when their ② toggles are on)

READINGS (each also in notes/r106_alerts.md)
  V-R1  Which target (R-142): M17OutX.classicSide / classicTarget = czSide / dolLv; leadSide is not read for the
        drawing. x0 = the last engine bar, C its close, A its ATR14 (§4.3 V5).
  V-R2  Drawing: a point level = 1 line, dashed, width 2, from f_x(anchorBar) to x0 + 20 at P; a zone = 1 box
        [bottom, top] over the same span, dashed border, transparency 92. Side colour: ▲ #00C853 (#2962FF under
        "Blue / Red"), ▼ #FF1744. The label sits at (x0 + 20, P).
  V-R3  Label lines (R-146): "DOL ▲ <name>"; "<d> ATR away [L2] · Draw Score <n>/100 (nearness vs recent targets, not
        a chance) [K2·L4]" with DS of the shown target, or "… · DS — (rank warms up)" (R-106 item 5, R-109; Classic
        "Draw Score — (rank warms up)", R-156 (e)); with A na the "<d> ATR away [L2] · " part goes;
        "Est(<H>) <p> ±<h> [K4·L4]" while k4On and the bucket passes
        clause (g), only while the shown target is T of its side; where it would show for that T but another object is
        shown, "chance shown only for this side's nearest target [L1]"; then the status lines (V-R4), "live · provisional",
        the data-quality line, the tfWarn and hFell warnings; last "not a trade signal" (R-108). Classic (R-165 (d)):
        the Draw Score line always, line 3 below it, the outcome line, the live tag, "not a trade signal". <name> is the
        alerts' R-122 <name> (sutr_signal.base_name).
  V-R4  Outcome line (R-147; _outcome_text): "previous: <old> …" from dolWhy on the engine bar of a change and the next
        2, on the label that shows at the time (the new target's, or the grey no-target label), also when the scope
        rules hold class 9 back. A change with cause 1 (a start after none) has no text in R-147, so it ends an older
        line. Both looks say "reached" (R-144 as corrected, R-153). Under "m17_hold" = "r19" the old line "Reached ✓ [L1]" and class 9's old rule (sutr_signal.reach_event) stay.
  V-R5  The data-quality line shows in Clean only (Detailed and Debug carry the chip table instead), in item 12's
        words for the worst subsystem, never in the Classic label (R-165 (d)); the feed is OK offline. "live · provisional" shows while the ⑪ provisional
        input is on and the last chart bar is unconfirmed (limitation L-3); while that bar has reached the shown
        target (state 7a, live_m06) it reads "Zone entered · live · provisional" for a zone (R-153) and "Traded through ·
        live · provisional" for a point level (R-156 (b)), in both looks.
  V-R6  tfWarn = not autoFit and the chart TF above the execution TF (style row's EXE, or the EXE input under
        Custom); hFell = RunContext.hNote not empty; its <hIn> is the Horizon input.
  V-R7  No target: the grey label "DOL: no target within 6 ATR [L2]" at (x0 + 20, C), below it only the outcome line
        (R-165 (e)), no line, no "not a trade signal" (R-108). R-111: on a non-standard chart only the grey label "● non-standard
        chart: DOL off; use standard candles or bars [L1]" at (x0 + 20, C); no path, cone or other object.
  V-R8  ② Show toggles: Inputs.show over sutr_types.SHOW_DEFAULTS (the DOL target ON, everything else OFF; an unknown
        key raises). Modelled: dolTarget, otherTarget (R-164: the line at transparency 60, or the box with its
        border at 60 and its fill at 92, and the
        label "other side ▼ <name>" / "<d> ATR away [L2]" at (x0 + 20, P), x0 + 30 when P is closer than 0.5 A to the
        DOL label's price; not in the Classic look, §13.2 "What the preset hides"; nothing without a shown DOL),
        path, cone, biasTable (a plain toggle in every Display, always on in Classic: R-164). The others (session
        and HTF levels, structure labels, liquidity map, imbalance boxes, ghosts) are display-only and not modelled.
  V-R9  Path: grey #8A8F98, dotted, width 2, H + 1 points at C (§9.1, R-106 item 5). Cone: ref_s11 cone_at, grey.
        One end label at (x0 + H, C) while the path or the cone is on (item 5): the path line only with the path;
        the cone line only with the cone, BAND_TXT, M20's status words (§9.2; none in NORMAL, "not enough history
        …" in NONE, where no band is drawn) and "[L2]"; the path line has no tag (R-164). Collisions (§13.3, R-106,
        R-164): it moves once, 10 bars right, when the DOL label's or the drawn other-side target's price is closer
        than 0.5 A to C (prices only, at every H; A na = 0; the grey no-target label does not count); in the APEX look
        only (R-165 (c)).
  V-R10 Classic (item 7): §13.2 on the shown DOL (zone box, 5 glow lines, tether, label "Target: <name>" / "Draw
        Score <n>/100 (nearness, not a chance)" / line 3 / the outcome line / "not a trade signal"), no scenario
        branch; and R-165 (f)'s inversion gaps: the newest 3 of M07's active records in the order of the inversions (a merged
        record keeps its place), one box each from the bar that confirmed the original FVG (Zone.gapBar; the earliest
        after a merge) to x0 + 20 over the merged range, dir > 0 #00B478, else #E63C3C, border 50, fill 75, also without a target.
        Detailed adds the ranked list of R-165 (b): per side the first 2 of the hold's candidates (live, in the band,
        not flagged dolHit) in M17's §8.3 order, after leaving out the shown target and the side's best. Each is a line
        from its print bar to x0 + 20 and a label there: "▲ <name> · <d> ATR [L2] · DS <n> [K2·L4]" ("DS —" before the
        ring is warm; no distance part while A is na).
  V-R11 Tooltip of the DOL label (item 5 list, verbatim sentences of R-107, R-109, R-94, the zone and provisional
        sentences, R-115 when the ticker ends in "<digit>!" since SymbolInfo has no current_contract): no "%".
  V-R12 [R-72] Float operators compare tv9 by default (scenario "m25_compare"): A > 0 (distances), the K4 bucket
        edges. The str.tostring emulations and math.min/max (f_x) stay raw.

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_r106_alerts.py -v
"""
from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ref_s11_cone as S11  # noqa: E402
import sutr_lifecycle as LC  # noqa: E402  (state 7a on the live bar)
import sutr_ranking as RK  # noqa: E402  (the Draw Score of a ranked target)
import sutr_signal as SG  # noqa: E402  (format helpers, the class 9 rule and the item 12 words)
import sutr_types as T  # noqa: E402
from sutr_types import (  # noqa: E402
    BAND_TXT, SHOW_DEFAULTS, BarOutputs, BarView, ConeStatus, Drawings, EngineState, Key, M25State, NaN, RunContext,
    check_show, isna,
)

__all__ = ["init_m25", "events_m25", "v1_m25", "v23_m25", "drawings_m25", "M25StateX", "f_tag", "f_fmtProb",
           "f_fmtR", "f_x", "pct_ok", "tostr0", "object_counts", "SUTR_VISUAL_VERSION", "SHOW_DEFAULTS"]

SUTR_VISUAL_VERSION = "0.3.0-r142"

# ---- constants -------------------------------------------------------------------------------------------------------
NKR = -1                                   # f_tag kind "R" (§7.3 NKR)
NK4 = 4
GREY = "#8A8F98"                           # §9.1 path grey; the no-target and non-standard labels
SELL_COL = "#FF1744"
BUY_COL = {"Green / Red": "#00C853", "Blue / Red": "#2962FF"}
LABEL_DX = 20                              # R-106 item 5: line / box / label to x0 + 20
CLASSIC_DX = 20                            # §13.2 zone to x0 + 20
IFVG_MAX = 3                               # §13.2 "max 3 active"
IFVG_COL = {1: "#00B478", -1: "#E63C3C"}   # §13.2
TOP_N = 3                                  # Detailed "Top targets per side" (R-165 (b))
REACHED_BARS = 3                           # "Reached ✓ [L1]" for 3 engine bars (item 5)
FX_BACK = 4999                             # §13.5 f_x
OBJ_CAP = 400                              # §13.5 script caps per type (80% of 500)
POLY_CAP = 8                               # §16.3 polylines cap 8 of 10
WORST_CASE = {"lines": 127, "boxes": 39, "labels": 156, "polylines": 2}   # §16.3
GLOW = ((10, 90), (7, 80), (4, 60), (2, 30), (1, 10))   # §13.2 (width, transparency); the last is the white core
O1 = int(T.Outcome.O1)
ZONE_TRANSP, OTHER_TRANSP = 92, 60
COLLIDE_ATR, COLLIDE_DX = 0.5, 10          # §13.3 collisions: closer than 0.5 ATR -> 10 bars right
STYLE_EXE = {"Scalping": "5", "Day Trading": "60", "Swing": "240"}      # §17.2 style rows: EXE
NO_TARGET = "DOL: no target within 6 ATR [L2]"
NON_STANDARD = "● non-standard chart: DOL off; use standard candles or bars [L1]"
NOT_SIGNAL = "not a trade signal"
TF_WARN = "⚠ chart TF above the execution TF (auto-fit off) [L1]"
REACHED = "Reached ✓ [L1]"                 # only under scenario "m17_hold" = "r19"
OUTCOME = "previous: "                     # R-147's outcome line starts with this
NOT_T = "chance shown only for this side's nearest target [L1]"        # R-146
LIVE_PROV = "live · provisional"
LIVE_REACHED = {True: "Zone entered · " + LIVE_PROV, False: "Traded through · " + LIVE_PROV}  # by "is a zone" (R-153, R-156)
# tooltip sentences, verbatim (R-107, R-109, R-94, item 5, R-115, R-69)
TT_R107 = ("The nearer liquidity, not a direction call: in a test on prior-day highs and lows, the day's close moved "
           "toward the nearer one about half the time [L4]")
TT_R109 = ("Draw Score {n}: this target's reach prior ranks at or above {n} of every 100 leading targets this chart "
           "showed over the last 500 bars. The prior is built from distance in ATR and the volatility regime, so this "
           "is mostly a distance rank, not a probability or a strength [K2·L4]")
TT_R94 = ("Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another "
          "target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars "
          "[L1].")
TT_ZONE = "A zone counts as reached when price trades into it by one tick [L1]"                        # R-144
TT_HOLD = ("Shown since {t} ({k} bars) [L1]. Chances are counted over the next {H} bars from this bar (≈ {ht}) [L1]. "
           "This target stays until price reaches it, it disappears or it gets more than 6.6 ATR away{until} [L1].")   # R-147
TT_UNTIL = ", or until another target is much nearer for {n} in a row (≈ {nt})"
TT_LOCK = " (LOCK mode)"                                                                                 # R-169
TT_PROV = ("provisional: in testing, a live breach closed back inside about half the time, more often when the breach "
           "was under 0.1 ATR [L4]")
TT_R115 = ("Continuous futures: use the chart's back-adjustment setting. Without it each contract roll shows as an "
           "untraded price jump, and levels formed before a roll are prices of the old contract [L1]")
TT_END = "Not a trade signal."
TT_PATH = "Scenario, not a forecast · drift: none detected (0 of 99 tests) [L4]"
TT_CONE = ("past coverage on this chart, not a promise: out of sample, coverage ran lower on some markets in testing "
           "(CME 5m beyond 40 bars, CME 1h: as low as 0.69). The range is learned from this chart's own history, "
           "so charts that load different history can show different ranges [L1].")
#: dolWhy (sutr_ranking DW_*; R-147 "the cause line reads dolWhy") -> the tooltip's cause words; 3 uses RM_WORDS
DW_WORDS = {1: "first target", 2: "reached", 4: "now too far away", 5: "another target much nearer"}
#: R-147's <reason> of a removal (sutr_ranking RM_*)
RM_WORDS = {1: "data gap", 2: "too many levels nearby", 3: "no longer valid"}
#: tgtChgWhy (sutr_ranking WHY_*) -> item 5's cause words (only under scenario "m17_hold" = "r19")
WHY_WORDS = {1: "first target", 2: "reached or swept", 3: "removed", 4: "removed", 5: "left the band",
             6: "replaced", 7: "changed"}


# =====================================================================================================================
# Formatters (ARCH §7.3; R-41) and coordinate helpers (§13.5)
# =====================================================================================================================
def tostr0(x: float) -> str:
    """str.tostring(x, "0"): the nearest integer, halves away from zero; U+2212 minus."""
    v = math.floor(abs(x) + 0.5)
    return ("−" if x < 0 and v != 0 else "") + str(int(v))


def f_tag(k: int, lvl: int) -> str:
    """§7.3: (k == NKR ? "R" : k == 0 ? "" : "K" + k) + (k == 0 ? "" : "·") + "L" + lvl."""
    return ("R" if k == NKR else "" if k == 0 else f"K{k}") + ("" if k == 0 else "·") + f"L{lvl}"


def f_fmtProb(p: float, k: int, hw: float) -> str:
    """K4 only: "64% ±6"; "" for any other kind or na input (§7.3; R-41)."""
    if k == NK4 and not isna(p) and not isna(hw):
        return tostr0(100.0 * p) + "% ±" + tostr0(100.0 * hw)
    return ""


def f_fmtR(p: float, lo: float, hi: float, n: int) -> str:
    """R values: "51% [40–62] · n 80" (§7.1; R-41); "" when p, lo or hi is na."""
    if isna(p) or isna(lo) or isna(hi):
        return ""
    return tostr0(100.0 * p) + "% [" + tostr0(100.0 * lo) + "–" + tostr0(100.0 * hi) + "] · n " + str(int(n))


def pct_ok(s: str) -> bool:
    """§7.1 / VP-H2 (X-K4): a "%" outside the whitelisted BAND_TXT appears only with "±" (K4) or "· n " (R)."""
    t = s.replace(BAND_TXT, "")
    return "%" not in t or "±" in t or "· n " in t


def f_x(x: int, bar_index: int) -> int:
    """§13.5 v2 f_x: past x clamped to bar_index - 4999."""
    return max(int(x), int(bar_index) - FX_BACK)


def m25_compare(ctx: RunContext) -> str:
    """M25's operator rounding: scenario "m25_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic)."""
    return SG.compare_key(ctx, "m25_compare")


def side_colour(ctx: RunContext, side: int) -> str:
    return BUY_COL[ctx.inputs.markerColours] if side > 0 else SELL_COL


def show_flags(ctx: RunContext) -> Dict[str, bool]:
    """② Show toggles (V-R8): SHOW_DEFAULTS overridden by inputs.show; an unknown key raises."""
    return {**SHOW_DEFAULTS, **check_show(getattr(ctx.inputs, "show", None) or {})}


def _fmt_when(t_ms: int) -> str:
    """R-69's tooltip clock: "Wed 21 Jan 2026 13:45 NY" (with the year, as the script prints it)."""
    return datetime.fromtimestamp(int(t_ms) / 1000.0, SG.ET).strftime("%a %d %b %Y %H:%M") + " NY"


def _is_zone(liq: Any) -> bool:
    z = getattr(liq, "isZone", False)
    return bool(z() if callable(z) else z) or int(getattr(liq, "kind", -1)) in T.ZONE_KINDS


# =====================================================================================================================
# State
# =====================================================================================================================
@dataclass
class M25StateX(M25State):
    """M25State (markers / tags stay empty: R-106) plus the anchored display and the counters M26 and the smoke read."""
    anchorBar: Optional[int] = None                      # x0: the last engine bar
    anchorBo: Optional[BarOutputs] = None                # its outputs (In(t) of x0)
    nEng: int = 0                                        # engine bars seen (the "Reached ✓" clock)
    prevShown: Optional[Tuple[int, Key]] = None          # (σ, key of T_σ) at the last engine bar
    reach: Optional[Dict[str, Any]] = None               # the last class 9 raw event (side, key, n, bar)
    outcome: Optional[Dict[str, Any]] = None             # R-147: the last change (why, reason, name, n)
    lastWhy: Dict[int, int] = field(default_factory=lambda: {1: 0, -1: 0})   # last non-zero tgtChgWhy per side
    firstTime: Optional[int] = None                      # R-69 firstBarTime (display only)
    disp: Dict[str, List[Dict[str, Any]]] = field(default_factory=lambda: {"lines": [], "labels": [], "boxes": []})
    fixed: Dict[str, List[Dict[str, Any]]] = field(default_factory=lambda: {"lines": [], "labels": [], "boxes": []})
    path: Optional[Dict[str, Any]] = None
    cone: Optional[Dict[str, Any]] = None
    tables: int = 0
    dqNotOk: bool = False
    ops: Dict[str, int] = field(default_factory=lambda: {
        "engineBars": 0, "reached": 0, "dispBuilds": 0, "k4HalfCalls": 0, "v1Calls": 0, "v1Rebuilds": 0,
        "v23Calls": 0, "setters": 0, "noTarget": 0, "nonStandard": 0})


def init_m25(ctx: RunContext) -> M25StateX:
    """Pine `var`: no anchor, no polylines (§13.5: fixed-count objects exist but are transparent)."""
    m25_compare(ctx)                                     # R-72: a bad scenario value fails at init
    if ctx.inputs.markerColours not in BUY_COL:
        raise ValueError(f"side colours must be one of {tuple(BUY_COL)} (R-106 item 5), got {ctx.inputs.markerColours!r}")
    st = M25StateX()
    st.firstTime = int(ctx.time[0]) if len(ctx.time) else None
    return st


# =====================================================================================================================
# V4 at E16: the class 9 rule for "Reached ✓", then the display model anchored at this engine bar
# =====================================================================================================================
def _shown(m17: Any) -> Tuple[int, Any]:
    if m17 is None:
        return 0, None
    side = int(getattr(m17, "classicSide", getattr(m17, "leadSide", 0)) or 0)
    liq = getattr(m17, "classicTarget", None) if hasattr(m17, "classicTarget") else \
        (m17.bestUp if side > 0 else m17.bestDn if side < 0 else None)
    if liq is not None and side == 0:                    # a target with no side field: its own side (fixtures)
        side = int(getattr(liq, "side", 0) or 0)
    return (side if liq is not None else 0), liq


def events_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None:
    """E16 (V4). Reads M01, M02, M06, M09, M17, M20, M21r; never M23 or M24."""
    st: M25StateX = es.m25
    i = bar.i
    st.nEng += 1
    st.ops["engineBars"] += 1
    m06, m17 = bo.m06, bo.m17
    hold = getattr(m17, "hold", None)
    if hold is not None:                                 # R-142 / R-144 / R-147
        if hold.reached:
            st.reach = {"side": int(hold.prevSide), "key": tuple(hold.hitKey), "n": st.nEng, "bar": i, "dest": None}
            st.ops["reached"] += 1
        if hold.changed:
            old = hold.prevObj
            st.outcome = {"why": int(hold.why), "reason": int(hold.reason), "n": st.nEng, "bar": i,
                          "name": "" if old is None else SG.base_name(old)}
    elif st.prevShown is not None and m06 is not None:
        e = SG.reach_event(st.prevShown[0], st.prevShown[1], m06.events)
        if e is not None:
            st.reach = {"side": int(st.prevShown[0]), "key": tuple(st.prevShown[1]), "n": st.nEng, "bar": i,
                        "dest": int(e.toSt)}
            st.ops["reached"] += 1
    if m17 is not None:
        for s in (1, -1):
            w = int((getattr(m17, "tgtChgWhy", None) or {}).get(s, 0))
            if w:
                st.lastWhy[s] = w
    st.anchorBar, st.anchorBo = i, bo
    st.disp = build_display(ctx, es, st, bo, i)
    st.ops["dispBuilds"] += 1
    st.dqNotOk = SG.dq_worst(SG.dq_slots_r106(bo), with_feed=True) is not None
    side, liq = _shown(m17)
    st.prevShown = None if liq is None else (side, tuple(liq.key()))


# =====================================================================================================================
# The display model of the fixed-count objects (R-106 items 5 and 7; R-108, R-111)
# =====================================================================================================================
def _atr(ctx: RunContext, bo: BarOutputs, i: int) -> float:
    if bo.m02 is not None:
        return float(bo.m02.atr14)
    a = ctx.series.get("atr14")
    return float(a[i]) if a is not None else NaN


def _pool_lookup(es: EngineState) -> Dict[Key, Any]:
    m04 = es.m04
    out: Dict[Key, Any] = {}
    if m04 is not None:
        for x in list(m04.lqPool) + list(m04.imPark):
            out.setdefault(x.key(), x)
    return out


def _line(x1: int, y1: float, x2: int, y2: float, role: str, **kw: Any) -> Dict[str, Any]:
    d = {"x1": int(x1), "y1": float(y1), "x2": int(x2), "y2": float(y2), "role": role}
    d.update(kw)
    return d


def _label(x: int, y: float, text: str, role: str, yloc: str = "price", **kw: Any) -> Dict[str, Any]:
    d = {"x": int(x), "y": float(y), "yloc": yloc, "text": text, "role": role}
    d.update(kw)
    return d


def pot_line(ctx: RunContext, es: EngineState, st: M25StateX, k4: bool, p: float, d: float) -> str:
    """Line 3: "Est(<H>) <p> ±<h> [K4·L4]" while k4On and the bucket b(clamp(d, 0.25, 6)) passes clause (g) (M21's
    gBucket of the last gate evaluation; a state without it = the gate alone); "" otherwise."""
    if not k4 or isna(p) or isna(d):
        return ""
    b = T.bucket_of(min(max(float(d), 0.25), 6.0), m25_compare(ctx))       # R-72: the edges are operators
    gb = getattr(es.m21, "gBucket", None) if es is not None else None
    if b is None or (gb is not None and not bool(gb.get(b, False))):
        return ""
    st.ops["k4HalfCalls"] += 1
    s = f_fmtProb(p, NK4, ctx.api("M21", "k4_half")(es, O1, b, p))
    return f"Est({ctx.H}) {s} [{f_tag(NK4, 4)}]" if s else ""


def tf_warn(ctx: RunContext) -> bool:
    """tfWarn (item 5): auto-fit off and the chart TF above the execution TF (V-R6)."""
    inp = ctx.inputs
    if bool(getattr(inp, "autoFit", True)):
        return False
    exe = inp.exeTf if inp.style == "Custom" else STYLE_EXE.get(inp.style, inp.exeTf)
    return int(ctx.tfSec) > T.tf_seconds(exe)


def _outcome_text(oc: Dict[str, Any]) -> str:
    """R-147's outcome line of one change of the shown target; "" for a start after none (cause 1)."""
    why, old = int(oc["why"]), oc["name"]
    if why == 2:
        return f"{OUTCOME}{old} reached ✓ [L1]"
    if why == 3:
        return f"{OUTCOME}{old} dropped ({RM_WORDS[int(oc['reason'])]}) [L1]"
    if why == 4:
        return f"{OUTCOME}{old} dropped (now too far away) [L1]"
    if why == 5:
        return f"{OUTCOME}{old} dropped, this target is much nearer [L1]"
    return ""


def _span(sec: float) -> str:
    """The <H × TF> part of R-147's tooltip: "5h", "1h 30m", "2d 12h", "10m", "45s"."""
    s = int(sec)
    parts = [(s // 86_400, "d"), (s % 86_400 // 3600, "h"), (s % 3600 // 60, "m"), (s % 60, "s")]
    on = [f"{v}{u}" for v, u in parts if v]
    return " ".join(on[:2]) if on else "0s"


def outcome_lines(st: M25StateX, bo: BarOutputs) -> List[str]:
    """The outcome line (R-147; "Reached ✓" under R-19), or nothing: the only line the Classic label and the no-target
    label have below their own text (R-165 (d), (e))."""
    out: List[str] = []
    if getattr(bo.m17, "hold", None) is not None:
        if st.outcome is not None and st.nEng - int(st.outcome["n"]) < REACHED_BARS:
            t = _outcome_text(st.outcome)
            if t:
                out.append(t)
    elif st.reach is not None and st.nEng - int(st.reach["n"]) < REACHED_BARS:
        out.append(REACHED)
    return out


def status_lines(ctx: RunContext, st: M25StateX, bo: BarOutputs, i: int) -> List[str]:
    """The status lines of the APEX look's DOL label (item 5): the outcome line, the data-quality line (Clean), the two
    settings warnings. "live · provisional" is added by V2 on the unconfirmed last bar (V-R5)."""
    out = outcome_lines(st, bo)
    if ctx.inputs.display == "Clean":
        slots = SG.dq_slots_r106(bo)
        j = SG.dq_worst(slots, with_feed=True)
        if j is not None:
            m09 = bo.m09
            smin = getattr(m09, "slotWarmMin", None) if m09 is not None else None
            w = SG.dq_words(j, int(slots[j]), i, smin)
            if w:
                out.append(w)
    if tf_warn(ctx):
        out.append(TF_WARN)
    if ctx.hNote:
        out.append(f"⚠ Horizon {ctx.inputs.horizon} applies only with Trading Style = Custom, so this chart uses 20 "
                   f"bars [L1]")
    return out


def tooltip(ctx: RunContext, st: M25StateX, bo: BarOutputs, liq: Any, side: int, ds: Optional[int], C: float,
            dist: Any, i: int, not_t: bool = False) -> str:
    """The DOL label's tooltip (item 5 list; V-R11). No "%"."""
    tick = float(ctx.sym.mintick)
    tt = [f"{SG.fmt_px(float(liq.price), tick)} [L1]"]
    if ds is not None:
        tt.append(TT_R109.format(n=int(ds)))
    age = i - int(getattr(liq, "confBar", i))
    tt.append(f"formed {_fmt_when(int(liq.formT))} [L1] · age {age} bars [L2]")
    if st.firstTime is not None and int(liq.formT) < int(st.firstTime):
        tt.append(f"Formed before this chart's first bar ({_fmt_when(int(st.firstTime))}): trades before that bar are "
                  f"not checked [L1]")
    m17 = bo.m17
    hold = getattr(m17, "hold", None)
    if hold is not None and hold.startB is not None:
        n_hold = T.CHALLENGER_BARS[T.Mode(ctx.mode)]
        until = TT_LOCK if T.Mode(ctx.mode) == T.Mode.LOCK else TT_UNTIL.format(
            n="1 bar" if n_hold == 1 else f"{n_hold} bars", nt=_span(n_hold * ctx.tfSec))
        tt.append(TT_HOLD.format(t=_fmt_when(int(ctx.time[hold.startB])), k=st.nEng - int(hold.startN), H=int(ctx.H),
                                 ht=_span(int(ctx.H) * ctx.tfSec), until=until))
    if not_t:
        tt.append(NOT_T)
    tt.append(TT_R107)
    other = None if m17 is None else (m17.bestDn if side > 0 else m17.bestUp)
    if other is None:
        tt.append(f"Other side {SG.arrow(-side)}: no target within 6 ATR [L2]")
    else:
        d = dist(float(other.price))
        dd = "" if isna(d) else f" · {SG.fmt_num(d, 1)} ATR [L2]"
        tt.append(f"Other side {SG.arrow(-side)}: {SG.base_name(other)} "
                  f"{SG.fmt_px(float(other.price), tick)} [L1]{dd}")
    w = st.lastWhy.get(side, 0)
    if hold is not None:                                 # R-147: the cause line reads dolWhy
        if hold.why:
            cw = RM_WORDS[int(hold.reason)] if int(hold.why) == 3 else DW_WORDS[int(hold.why)]
            tt.append(f"Last target change: {cw} [L1]")
    elif w:
        tt.append(f"Last target change: {WHY_WORDS.get(w, 'changed')} [L1]")
    tt.append(TT_R94)
    if _is_zone(liq):
        tt.append(TT_ZONE)
    if ctx.inputs.provSweep:
        tt.append(TT_PROV)
    if re.search(r"\d!$", str(ctx.sym.ticker or "")):
        tt.append(TT_R115)
    tt.append(TT_END)
    return "\n".join(tt)


def _target_object(ctx: RunContext, liq: Any, side: int, x0: int, transp: int, state: str
                   ) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """(line, box) of one target: a point level's dashed line, or a zone's box (V-R2)."""
    col = side_colour(ctx, side)
    left = f_x(int(getattr(liq, "anchorBar", x0)), x0)
    right = x0 + LABEL_DX
    if _is_zone(liq):
        return None, {"left": left, "top": float(liq.top), "right": right, "bottom": float(liq.bottom),
                      "role": "targetZone", "side": side, "state": state, "colour": col, "style": "dashed",
                      "transp": ZONE_TRANSP, "borderTransp": 0 if state == "target" else OTHER_TRANSP}
    return _line(left, float(liq.price), right, float(liq.price), "target", side=side, state=state, style="dashed",
                 width=2, colour=col, transp=0 if state == "target" else OTHER_TRANSP), None


def _shown_ds(m17: Any, liq: Any, side: int) -> Tuple[Optional[int], bool]:
    """(DS of the shown target, whether it is T of its side) (R-146). Without M17OutX's dsShown (fixtures): T's DS."""
    best = m17.bestUp if side > 0 else m17.bestDn
    is_t = best is not None and tuple(best.key()) == tuple(liq.key())
    if getattr(m17, "hold", None) is not None:
        return m17.dsShown, is_t
    return (m17.dsUp if side > 0 else m17.dsDn), True


def _line3(ctx: RunContext, es: EngineState, st: M25StateX, m17: Any, k4: bool, side: int, is_t: bool, dist: Any) -> str:
    """R-146 line 3: the K4 value while the shown target is T of its side; NOT_T where it would show for that T but
    another object is shown; "" otherwise."""
    best = m17.bestUp if side > 0 else m17.bestDn
    if best is None:
        return ""
    p3 = pot_line(ctx, es, st, k4, m17.pDispUp if side > 0 else m17.pDispDn, dist(float(best.price)))
    return p3 if is_t or not p3 else NOT_T


def build_display(ctx: RunContext, es: EngineState, st: M25StateX, bo: BarOutputs, i: int) -> Dict[str, List[Dict]]:
    """The visible fixed-count objects anchored at engine bar x0 = i."""
    inp, H, tick = ctx.inputs, int(ctx.H), float(ctx.sym.mintick)
    show = show_flags(ctx)
    classic = str(inp.look).startswith("Classic")
    detailed = inp.display in ("Detailed", "Debug")
    x0, C, A = i, float(ctx.close[i]), _atr(ctx, bo, i)
    lines: List[Dict[str, Any]] = []
    boxes: List[Dict[str, Any]] = []
    labels: List[Dict[str, Any]] = []
    md = m25_compare(ctx)
    a_ok = SG.pine_cmp(A, ">", 0.0, md)                  # R-72: A_t > 0 is an operator (na -> False)

    def dist(px: float) -> float:
        return abs(px - C) / A if a_ok else NaN

    m01, m17, m21r = bo.m01, bo.m17, bo.m21r
    if m01 is not None and not bool(getattr(m01, "stdChart", True)):          # R-111: only the notice
        st.ops["nonStandard"] += 1
        return {"lines": [], "labels": [_label(x0 + LABEL_DX, C, NON_STANDARD, "nonStandard", colour=GREY)],
                "boxes": []}
    side, liq = _shown(m17)
    if classic:
        _ifvg_boxes(es, x0, boxes)
    if show["dolTarget"]:
        if liq is None:
            st.ops["noTarget"] += 1
            labels.append(_label(x0 + LABEL_DX, C, "\n".join([NO_TARGET] + outcome_lines(st, bo)), "dolNone", colour=GREY))
        elif classic:
            _classic(ctx, es, st, bo, liq, side, x0, C, dist, lines, boxes, labels)
        else:
            ln, bx = _target_object(ctx, liq, side, x0, 0, "target")
            if ln is not None:
                lines.append(ln)
            if bx is not None:
                boxes.append(bx)
            d = dist(float(liq.price))
            ds, is_t = _shown_ds(m17, liq, side)
            ds_txt = (f"Draw Score {int(ds)}/100 (nearness vs recent targets, not a chance) [{f_tag(2, 4)}]"
                      if ds is not None else "DS — (rank warms up)")
            l2 = ds_txt if isna(d) else f"{SG.fmt_num(d, 1)} ATR away [{f_tag(0, 2)}] · {ds_txt}"
            text = [f"DOL {SG.arrow(side)} {SG.base_name(liq)}", l2]
            k4 = bool(m21r.k4On) if m21r is not None else False
            p3 = _line3(ctx, es, st, m17, k4, side, is_t, dist)
            if p3:
                text.append(p3)
            text += status_lines(ctx, st, bo, i) + [NOT_SIGNAL]
            labels.append(_label(x0 + LABEL_DX, float(liq.price), "\n".join(text), "dolLabel", side=side,
                                 colour=side_colour(ctx, side), style="label_left",
                                 tooltip=tooltip(ctx, st, bo, liq, side, ds, C, dist, i, p3 == NOT_T)))
    def near(a: float, b: float) -> bool:                # §13.3, R-164: strict, tv9, A na = 0
        return SG.pine_cmp(abs(a - b), "<", COLLIDE_ATR * (A if a_ok else 0.0), md)

    # the prices whose labels the path-end label gives way to (R-106: DOL label > other-side target > path-end label)
    # R-165 (c): in the Classic look nothing moves (a known deviation; the other side is not drawn there)
    taken = [float(liq.price)] if show["dolTarget"] and liq is not None and not classic else []
    if show["otherTarget"] and not classic and m17 is not None and side != 0:   # §13.2: Classic hides both lines
        other = m17.bestDn if side > 0 else m17.bestUp
        if other is not None:
            ln, bx = _target_object(ctx, other, -side, x0, OTHER_TRANSP, "other")
            if ln is not None:
                lines.append(ln)
            if bx is not None:
                boxes.append(bx)
            px = float(other.price)
            d = dist(px)
            text = [f"other side {SG.arrow(-side)} {SG.base_name(other)}"]
            if not isna(d):
                text.append(f"{SG.fmt_num(d, 1)} ATR away [{f_tag(0, 2)}]")
            labels.append(_label(x0 + LABEL_DX + (COLLIDE_DX if any(near(px, q) for q in taken) else 0), px,
                                 "\n".join(text), "targetLabel", side=-side, state="other",
                                 colour=side_colour(ctx, -side), style="label_left"))
            taken.append(px)
    if detailed and m17 is not None:
        _extras(ctx, es, bo, liq, x0, dist, lines, labels)
    if show["path"] or show["cone"]:                     # one end label for both layers (item 5)
        txt = []
        if show["path"]:
            txt.append("no-drift scenario · not a forecast")
        m20 = bo.m20
        if show["cone"]:                                 # §9.2's status words, NONE included
            words = str(getattr(m20, "coneTextStr", "") or "")
            txt.append((f"{BAND_TXT} · {words}" if words else BAND_TXT) + f" [{f_tag(0, 2)}]")
        dx = COLLIDE_DX if any(near(C, q) for q in taken) else 0
        tt = ([TT_PATH] if show["path"] else []) + ([TT_CONE] if show["cone"] else [])
        labels.append(_label(x0 + H + dx, C, "\n".join(txt), "pathEnd", colour=GREY, tooltip="\n".join(tt)))
    return {"lines": lines, "labels": labels, "boxes": boxes}


def _classic(ctx: RunContext, es: EngineState, st: M25StateX, bo: BarOutputs, liq: Any, side: int, x0: int, C: float,
             dist: Any, lines: List[Dict], boxes: List[Dict], labels: List[Dict]) -> None:
    """§13.2 on the shown DOL, scenario branch removed (item 7; V-R10); the label's lines are R-165 (d)'s."""
    col = "#39FF14" if side > 0 else SELL_COL
    px = float(liq.price)
    left, right = f_x(int(getattr(liq, "anchorBar", x0)), x0), x0 + CLASSIC_DX
    boxes.append({"left": left, "top": float(liq.top), "right": right, "bottom": float(liq.bottom),
                  "role": "classicZone", "side": side, "colour": col, "style": "dashed"})
    for w, tr in GLOW:
        lines.append(_line(left, px, right, px, "classicGlow", side=side, width=w, transp=tr,
                           colour="#FFFFFF" if w == 1 else col))
    m17, m21r = bo.m17, bo.m21r
    ds, is_t = _shown_ds(m17, liq, side)
    l2 = (f"Draw Score {int(ds)}/100 (nearness, not a chance) [{f_tag(2, 4)}]" if ds is not None
          else "Draw Score — (rank warms up)")
    k4 = bool(m21r.k4On) if m21r is not None else False
    p3 = _line3(ctx, es, st, m17, k4, side, is_t, dist)
    text = [f"Target: {SG.base_name(liq)}", l2] + ([p3] if p3 else []) + outcome_lines(st, bo) + [NOT_SIGNAL]
    labels.append(_label(right, px, "\n".join(text), "classicLabel", side=side, style="label_left",
                         tooltip=tooltip(ctx, st, bo, liq, side, ds, C, dist, x0, p3 == NOT_T)))
    lines.append(_line(x0, C, right, px, "classicTether", side=side, style="dashed", transp=30, colour=col))


def _ifvg_boxes(es: EngineState, x0: int, boxes: List[Dict]) -> None:
    """R-165 (f): the newest 3 active inversion gaps after merging, whatever the target and the ② toggles. M07 keeps
    imIfvg in the order of the inversions and merges a later gap into the older record, which keeps its place."""
    for z in (getattr(es.m07, "imIfvg", None) or [])[-IFVG_MAX:]:
        side = 1 if z.dir > 0 else -1
        boxes.append({"left": f_x(int(z.gapBar), x0), "top": float(z.top), "right": x0 + CLASSIC_DX,
                      "bottom": float(z.bottom), "role": "ifvgBox", "side": side, "colour": IFVG_COL[side],
                      "borderTransp": 50, "transp": 75})


def _extras(ctx: RunContext, es: EngineState, bo: BarOutputs, shown: Any, x0: int, dist: Any, lines: List[Dict],
            labels: List[Dict]) -> None:
    """Detailed, R-165 (b): per side the first 2 of the hold's candidates (live, in the band, no dolHit) in the §8.3
    order, after leaving out the shown target and the side's best (V-R10)."""
    m17 = bo.m17
    pool = _pool_lookup(es)
    skey = None if shown is None else tuple(shown.key())
    hit = {tuple(k) for k in getattr(es.m17, "dolHit", None) or ()}
    for s in (1, -1):
        keys = list((m17.ranks or {}).get(s, []))
        best = m17.bestUp if s > 0 else m17.bestDn
        bkey = None if best is None else tuple(best.key())
        # ranks = the live in-band objects plus a retained T outside the band, and T is left out
        for k in [k for k in map(tuple, keys) if k not in (skey, bkey) and k not in hit and k in pool][:TOP_N - 1]:
            liq = pool[k]
            px = float(liq.price)
            d, ds = dist(px), RK.ds_of(ctx, es, bo, liq)
            text = [f"{SG.arrow(s)} {SG.base_name(liq)}"]
            text += [] if isna(d) else [f"{SG.fmt_num(d, 1)} ATR [{f_tag(0, 2)}]"]
            text.append("DS —" if ds is None else f"DS {int(ds)} [{f_tag(2, 4)}]")
            lines.append(_line(f_x(int(getattr(liq, "anchorBar", x0)), x0), px, x0 + LABEL_DX, px, "targetExtra", side=s,
                               style="dotted", width=1, colour=side_colour(ctx, s)))
            labels.append(_label(x0 + LABEL_DX, px, " · ".join(text), "targetExtraLabel", side=s))


# =====================================================================================================================
# V1: the opt-in path and cone polylines (§4.3 V1, §9.1, §9.2; R-106 item 5: OFF by default, always grey)
# =====================================================================================================================
class _RingView:
    """ref_s11_cone.cone_at's ring interface (`.ring`, `.sorted_values()`) over a sutr_types.QBuf."""
    __slots__ = ("ring", "_mirror")

    def __init__(self, q: Any) -> None:
        self.ring = q.ring
        self._mirror = q.sorted if getattr(q, "mirrorOn", False) else None

    def sorted_values(self) -> List[float]:
        return list(self._mirror) if self._mirror is not None else sorted(self.ring)


def cone_state(es: EngineState) -> Dict[str, Any]:
    """M20's rings in ref_s11_cone.cone_at's layout: {"H", "anchors", "rings": {k: {g: ring}}}."""
    m20 = es.m20
    rings = getattr(m20, "rings", None)
    if m20 is None or rings is None or not getattr(m20, "anchors", None):
        raise NotImplementedError("M25 cone needs M20's ring state (sutr_forecast.M20StateX: H, anchors and rings "
                                  "(k, g) -> QBuf; ARCH §9.2 'drawn cone'); this assembly's M20 has none")
    return {"H": int(m20.H), "anchors": tuple(m20.anchors),
            "rings": {k: {g: _RingView(rings[(k, g)]) for g in range(3)} for k in m20.anchors}}


def v1_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None:
    """V1 on `islastconfirmedhistory or (islast and isconfirmed)`: the path (H + 1 points at C) and the cone, each only
    while its ② toggle is on and the chart is standard (R-111); rebuilt only on a signature change."""
    st: M25StateX = es.m25
    st.ops["v1Calls"] += 1
    show = show_flags(ctx)
    abo = st.anchorBo
    std = abo is None or abo.m01 is None or bool(getattr(abo.m01, "stdChart", True))
    if st.anchorBar is None or not std or not (show["path"] or show["cone"]):
        st.path = st.cone = None
        st.polySig = None
        return
    x0 = st.anchorBar
    H, tick = int(ctx.H), float(ctx.sym.mintick)
    C, A = float(ctx.close[x0]), _atr(ctx, abo, x0)
    m20 = abo.m20
    status = int(m20.coneStatus) if m20 is not None else int(ConeStatus.NONE)
    cone = None
    if show["cone"] and status != int(ConeStatus.NONE):
        g = getattr(m20, "terc", None)
        if g is None and abo.m09 is not None:
            g = abo.m09.g
        cs = cone_state(es)
        if SG.pine_cmp(A, ">", 0.0, m25_compare(ctx)):   # R-72; cone_at repeats the test raw
            res = S11.cone_at(cs, x0, C, A, NaN if g is None else float(g), status)
            if res["drawn"]:
                cone = res
    pts = tuple(T.pine_round(p["price"] / tick) for p in cone["polygon"]) if cone is not None else ()
    sig = (x0, H, bool(show["path"]), status, pts)
    if sig == st.polySig:
        return
    st.polySig = sig
    st.ops["v1Rebuilds"] += 1
    st.path = ({"points": [{"index": x0 + k, "price": C} for k in range(H + 1)], "role": "path", "closed": False,
                "style": "dotted", "width": 2, "colour": GREY, "state": "neutral"} if show["path"] else None)
    st.cone = None if cone is None else {
        "points": cone["polygon"], "role": "cone", "closed": True, "colour": GREY, "transp": 92,
        # FORECAST §3.6: U0 is styled as NORMAL or PROVISIONAL on the pooled n_eff (M20's coneStyle 2 = dashed)
        "outline": "dashed" if status == int(ConeStatus.PROVISIONAL) or getattr(m20, "coneStyle", 0) == 2 else "none",
        "status": S11.STATUS_NAME[status], "pooled": bool(cone.get("pooled", False))}


# =====================================================================================================================
# V2-V3 and the end-of-run sets
# =====================================================================================================================
def count_tables(ctx: RunContext, st: M25StateX) -> int:
    """§13.4 after R-106: the bias table (② toggle, or the Classic look's table), the Detailed info table and its
    data-quality chip (Detailed, Debug; Clean has no chip: item 5), the Debug dashboard. Contents are not modelled."""
    view = ctx.inputs.display
    n = int(show_flags(ctx)["biasTable"] or str(ctx.inputs.look).startswith("Classic"))
    n += 2 * int(view in ("Detailed", "Debug"))
    n += int(view == "Debug")
    return n


def _live_tag(ctx: RunContext, es: EngineState, bar: BarView) -> str:
    """The ⑪ provisional tag on the unconfirmed bar (V-R5)."""
    pv = getattr(es.m24, "prevShown", None)
    if pv is None or not LC.live_m06(ctx, es, bar).provSweepLive.get(int(pv["side"])):
        return LIVE_PROV
    return LIVE_REACHED[SG.is_zone_key(pv["key"])]


def v23_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None:
    """V2: move the fixed-count objects to the anchored display model with setters (hidden = not exported); on the
    unconfirmed last bar with the ⑪ provisional input on, the DOL label shows "live · provisional" (V-R5).
    V3: the number of tables shown."""
    st: M25StateX = es.m25
    st.ops["v23Calls"] += 1
    st.fixed = {k: [dict(o) for o in v] for k, v in st.disp.items()}
    if ctx.inputs.provSweep and not bool(bar.confirmed):
        for o in st.fixed["labels"]:
            if o["role"] in ("dolLabel", "classicLabel") and LIVE_PROV not in o["text"]:
                # item 5 order: line 1, line 2, [line 3], [outcome], live · provisional, dq, warnings, last line
                parts = o["text"].split("\n")
                k = 3 if len(parts) > 2 and (
                    parts[2].startswith("Est(") or parts[2] == NOT_T) else 2
                if k < len(parts) and (parts[k] == REACHED or parts[k].startswith(OUTCOME)):
                    k += 1
                parts.insert(min(k, len(parts) - 1), _live_tag(ctx, es, bar))
                o["text"] = "\n".join(parts)
    st.ops["setters"] += sum(len(v) for v in st.fixed.values())
    st.tables = count_tables(ctx, st)


def object_counts(st: M25StateX) -> Dict[str, int]:
    """Live objects per type at this point (X-CAPS): installed fixed objects + polylines (no marker or tag pools)."""
    return {"labels": len(st.markers) + len(st.tags) + len(st.fixed["labels"]), "lines": len(st.fixed["lines"]),
            "boxes": len(st.fixed["boxes"]), "polylines": int(st.path is not None) + int(st.cone is not None)}


def drawings_m25(ctx: RunContext, es: EngineState) -> Drawings:
    """End-of-run object sets (VALIDATION_PLAN §1.2): the visible fixed-count objects as V2 left them and the path and
    cone polylines as V1 left them. No marker or outcome-tag labels exist (R-106)."""
    st: M25StateX = es.m25
    polys = [dict(p) for p in (st.path, st.cone) if p is not None]
    return Drawings(lines=[dict(o) for o in st.fixed["lines"]], boxes=[dict(o) for o in st.fixed["boxes"]],
                    labels=[dict(o) for o in st.fixed["labels"]], polylines=polys, tables=st.tables)
