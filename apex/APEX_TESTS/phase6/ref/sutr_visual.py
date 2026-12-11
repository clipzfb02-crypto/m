"""sutr_visual: SUT-R M25 Visual Engine (V4 at E16; V1 and V2-V3 in Phase C; the end-of-run drawing sets).

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §4.3 (V1-V5), §6.1 (Marker), §6.4 (pools 50 / 50), §7.1-§7.3
(f_tag, f_fmtProb, f_fmtR, L-PCT), §9.1 (the one path), §9.2 (drawn cone), §9.5 (scenario display), §12.5 (marker
appearance), §12.6, §13.1-§13.5, §16.3 and the rulings §20.2 R-16, R-41, R-44, R-51; APEX_DOL_SPECIFICATION.md §10.5,
§12.1-§12.2; VALIDATION_PLAN §1.2 (drawing parity), VP-R6, X-BAND, X-CAPS, X-PATH, X-SCEN. Independence
(VALIDATION_PLAN §1.1): the Pine under test, its Phase 5 snapshots and indicators/dol_engine.pine were not opened.

Phase 5 reference: phase5/ref/ref_s11_cone.py `cone_at` (the drawn cone: every anchor ring of the current tercile, all
three pooled in U0, Hazen quantiles, sqrt(k) interpolation, closed polygon upper k = 0..H then lower k = H..0) is
IMPORTED UNCHANGED; M25 only adapts M20's rings (sutr_forecast.M20StateX.rings[(k, g)] -> rings[k][g] with `.ring`
and `.sorted_values()`). tests/test_sutr_visual.py cross-checks the polyline on 2,000 NQ 1h bars against the same
ref_s11 primitives (ring_origins, Hazen quantile_sorted, sqrtk_interp) over rings rebuilt independently of M20.

What this file provides (README "Function signatures")
    init_m25(ctx) -> M25StateX
    events_m25(ctx, es, bar, bo) -> None     E16 (V4): outcome tag, then marker, at the event bar; the display model
    v1_m25(ctx, es, bar, bo) -> None         V1: path and cone polylines, rebuilt only on a signature change
    v23_m25(ctx, es, bar, bo) -> None        V2-V3: fixed-count objects moved by setters; table count (not compared)
    drawings_m25(ctx, es) -> Drawings        end-of-run sets (VALIDATION_PLAN §1.2)
Formatters (ARCH §7.3, R-41): f_tag, f_fmtProb, f_fmtR, f_x; pct_ok (the X-K4 / L-PCT string rule, used by M26).

Roles (the `role` field of every exported object; the parity checker selects by role)
    labels   "marker" (VP-R6), "tag" (outcome tags), "targetLabel", "targetExtraLabel" (Detailed), "invalidationLabel",
             "status", "pathEnd", "classicLabel"
    lines    "target" (the two Clean target lines), "targetExtra" (Detailed top 3), "invalidation", "classicGlow",
             "classicTether"
    boxes    "classicZone"
    polylines "path", "cone"
Only visible objects are exported (hidden fixed-count objects are transparent in Pine; see notes ECR-V1).

READINGS (ARCH silent or contradictory; each also in notes/visual_debug.md with its section)
  AI-V1  Ownership (§6.1, §13.5 vs §13.1 "outcome tags: label pool (50, FIFO)"): a tag belongs to its Marker record
         (Marker.tag); when the 51st marker is created the oldest Marker dies with its label AND its tag. Tags are
         created in scenario order, which is marker order, so the tag pool is FIFO and <= 50 by construction.
  AI-V2  Tag source = the scenario display end of M23 (M23OutX.ended; §9.5, R-44, X-SCEN), never the O7 ledger.
         x = f_x(endBar) (the resolution bar; it precedes the engine bar after skipped bars); y: "✓" = T, "✕" = I
         (also on a gap through I), "EXP" = close[endBar], "↺" = close of the replacing bar (ARCH gives no price for
         "↺"; the close is the one price every bar has). yloc price, grey, tiny. On one bar the tag is created
         before the marker (§9.5 "↺ tag; the new scenario takes over").
  AI-V3  Marker label (§12.5): x = emission bar_index, yloc belowbar (BUY) / abovebar (SELL), text exactly "▲ BUY" /
         "▼ SELL", size small. Pine ignores y under yloc.belowbar/abovebar and ARCH names no y, so y is exported as
         na (NaN); the checker compares (x, yloc, text) for these labels (ECR-V2).
  AI-V4  Anchor (§4.3 V5): x0 = the last engine bar (a confirmed dataOK bar), C_t its close, A_t its ATR14. Phase C
         on a non-engine bar (the unconfirmed real-time bar, or a dataOK = false bar) uses the cached last engine bar.
         If the last confirmed bar is not an engine bar the path ends at the last ENGINE close (X-PATH reads "last
         confirmed close"; they differ only when the last confirmed bar fails dataOK).
  AI-V5  Path (§9.1 "P(k) = C_t for k = 0...H"): one polyline of H + 1 points (x0 + k, C_t). Style: marker colour,
         width 3, dotted while a scenario is LIVE; grey #8A8F98 width 2 dashed for ceil(H/6) bars after an
         INVALIDATED end (bars x0 - endBar < ceil(H/6)); else grey width 2 dotted.
  AI-V6  V1 signature (§4.3, S17): (x0, H, path style and colour, cone status, cone points rounded to the tick).
         Offline the V1 trigger fires once per run, so the signature only matters for Phase C on live data.
  AI-V7  Target lines (§13.1): x1 = x0, x2 = x0 + H, y = the level price; thin dashed in the side tint. While a
         scenario is LIVE its side's line shows the scenario's frozen T (the plan, §12.6) solid in the marker colour,
         also when M17's T_sigma has since changed; its label then gives that level's rank ("rank r of N" or
         "unranked", DOL §12.1 field 5) unless it is still T_sigma.
  AI-V8  "Swept" (§9.5 row 3; DOL §10.5): when M06Out.tradedBest[sigma] (the T_sigma of the previous engine bar traded
         through) and that level left the live set {4, 5, 6, 11} (a zone partially consumed by Z4 stays a live
         target and is not "swept"), or when a scenario ends TARGET, the side's line and label stay at that level
         with "<name> ✓ swept" for 3 bars (the event bar and the next two bar indices); a TARGET end takes
         precedence on its side.
  AI-V9  Target label text (§13.1; DOL §10.5, §12.1): "<name> ▲ 1.8 ATR · DS 74" ("DS —" while M17Out.ds is None);
         after K4 (M21ResolveOut.k4On) "· PoT 60b 64% ±6" REPLACES "· DS 74", with p = M17's pDisp of T_sigma and
         hw = M21 k4_half(es, O1, bucket(d), p) (MATH F-53); an empty f_fmtProb (p or hw na) falls back to the DS
         text. d = M17Out.dAtrUp/Dn (plots 5-6). "▲ no target within 6 ATR" when T_sigma is None, at y = C_t +
         sigma 6 A_t (the band edge it names; ARCH gives no y).
  AI-V10 R-16 vs X-BAND: M17 may retain an incumbent with d in [0, 0.25) or (6, 6.6]. M25 draws T_sigma as M17
         gives it (it is plots 3-6); M26 reports such bars as "xBandRetained", not as X-BAND violations (archIssue).
  AI-V11 Evidence tags (§7.2 "every label ... carries its tag" vs the quoted §12.5 texts): markers and outcome tags
         carry exactly the §12.5 glyph texts (their tags live in the tooltip, §12.7); every other label appends the
         §7.3 f_tag token in brackets: targets "[K2·L4]" ("[K4·L4]" with PoT), swept "[L3]", no target "[L2]",
         invalidation "[L3]", status and path-end "[L4]".
  AI-V12 Prices in label text use format.mintick without thousands separators (R-51; the "21,346.25" of §9.5/§13.1 is
         an example); ATR distances 1 decimal; CRR′ 2 decimals; str.tostring(x, "0") rounds half away from zero.
  AI-V13 Right-edge labels (§13.3): status, target, invalidation and Detailed labels sit at x0 + 15; a label closer
         than 0.5 A_t in price to an already placed one at x0 + 15 moves once to x0 + 25, in priority order status >
         live target > other targets > invalidation > Detailed extras. Status y = C_t; path-end label at (x0 + H, C_t).
  AI-V14 Invalidation line (§9.5, §13.1): while LIVE at the scenario's frozen I; Detailed / Debug in NEUTRAL at the
         leading side's M22 plan stop (when not na); x0 -> x0 + H, dashed grey; label "INVALIDATION <I> · <b> ATR"
         with b = abs(C_t - I) / A_t at the anchor bar (the distance now, an L2 measurement).
  AI-V15 Status line (§13.1, §12.3): line 1 "NEUTRAL · 60 bars" / "▲ BUY STATE · not an edge" / for ceil(H/6) bars
         after an INVALIDATED end "✕ BUY state invalidated at <I>"; line 2 the first failing check text of M23's
         reason code, or "stop <I> · CRR′ <x> · 80% range <q10>–<q90>" while live. N4 reads M14's N4 window
         ("event: FOMC +38 min (A)": n4Name, n4Min = minutes from e to the decision bar's time_close; ARCH §20.2
         R-85, R-90) and N11 M17's d of T and approachD ("target not yet approaching (4.2 ATR; needs ≤ 3.4)", the
         live d~ at which pPrior = 0.5; MATH AI-16); without those exports the texts drop the numbers.
  AI-V16 Detailed top 3 (DOL §12.2 "one per region"): from M17Out.ranks[sigma] in rank order, skipping T_sigma and any
         key whose region (Liq.regionId >= 0) is already shown; at most 2 extra per side; label "<name> ▲ d ATR ·
         rank r of N". Classic look (§13.2): the two Clean target lines and labels are hidden; one zone box from
         f_x(anchorBar) to x0 + 20 (Liq top/bottom: zone range or the point level's display depth), 5 glow lines at
         the level over the same span, a tether from (x0, C_t) to the label at (x0 + 20, level), label "Target:
         <name>" / "Draw Score 74 (rank)" | "PoT(60): 71% ±6" | "Swept ✓". Its target: the live scenario's T, else
         M17OutX.classicTarget. Ghosts, outcome traces, session/HTF level lines, FVG/OB/iFVG boxes, structure
         labels, Debug candidate lines and the tables' contents are NOT modelled (outside the compared sets;
         README "display-only inputs not modelled"); V3 returns only the number of tables shown.
  AI-V17 Past x of objects created after their bar goes through f_x(x) = max(x, bar_index - 4999) (§13.5): outcome tags
         and the Classic zone's left edge. Markers are created at their own bar (x = bar_index).
  AI-V18 [R-72] Every float operator of M25 compares nine-digit rounded operands by default ("tv9", sutr_signal
         pine_cmp); scenario "m25_compare" = "raw" is the PineTS diagnostic. Converted: CRR′ >= 0.05 (N14 text), A_t >
         0 (the label distances, the collision test and the cone guard of V1, which ref_s11 cone_at repeats raw: the
         guard is applied first, so a tv9 A_t <= 5e-10 draws no cone), |y - y'| < 0.5 A_t (§13.3 collisions) and the
         bucket edges of the K4 label (sutr_types.bucket_of, which used tv9 in both modes before the key existed).
         Left raw: the str.tostring / format emulations (tostr0, fmt_*: built-ins), math.min / max (f_x, the 0.25-6
         clamp), the Hazen quantiles and sorts inside cone_at (built-ins), the V1 signature (a change test of stored
         values whose prices are rounded to ticks), and every int / bool / key / string comparison.

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_visual.py -v
"""
from __future__ import annotations

import math
import os
import sys
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ref_s11_cone as S11  # noqa: E402
import sutr_signal as SG  # noqa: E402  (format helpers only: level_name, fmt_px, fmt_num, arrow, side_word)
import sutr_types as T  # noqa: E402
from sutr_types import (  # noqa: E402
    BAND_TXT, CAP, DQ, BarOutputs, BarView, ConeStatus, Drawings, EngineState, Key, M25State, Marker, NaN, Reason,
    RunContext, ScenState, isna,
)

__all__ = ["init_m25", "events_m25", "v1_m25", "v23_m25", "drawings_m25", "M25StateX", "MarkerX", "f_tag",
           "f_fmtProb", "f_fmtR", "f_x", "pct_ok", "tostr0", "object_counts", "SUTR_VISUAL_VERSION"]

SUTR_VISUAL_VERSION = "0.1.0"

# ---- constants (ARCH §12.5, §13.1, §13.3, §13.5, §16.3) ---------------------------------------------------------------
NKR = -1                                   # f_tag kind "R" (§7.3 NKR)
NK4 = 4
GREY = "#8A8F98"                           # §9.1 path grey
SELL_COL = "#FF1744"
BUY_COL = {"Green / Red": "#00C853", "Blue / Red": "#2962FF"}
LABEL_DX = 15                              # §13.3 right margin x0 + 15
COLLIDE_ATR, COLLIDE_DX = 0.5, 10          # §13.3 collisions
SWEPT_BARS = 3                             # §9.5 / DOL §10.5 "for 3 bars"
CLASSIC_DX = 20                            # §13.2 zone to x0 + 20
FX_BACK = 4999                             # §13.5 f_x
NO_TARGET_ATR = 6.0                        # "no target within 6 ATR"
OBJ_CAP = 400                              # §13.5 script caps per type (80% of 500)
POLY_CAP = 8                               # §16.3 polylines cap 8 of 10
WORST_CASE = {"lines": 127, "boxes": 39, "labels": 156, "polylines": 2}   # §16.3
TAG_TEXT = {int(ScenState.TARGET): "✓", int(ScenState.INVALIDATED): "✕", int(ScenState.EXPIRED): "EXP",
            int(ScenState.REPLACED): "↺"}
GLOW = ((10, 90), (7, 80), (4, 60), (2, 30), (1, 10))   # §13.2 (width, transparency); the last is the white core
O1 = int(T.Outcome.O1)
LIVE_STATES = frozenset(int(s) for s in T.LIVE_TARGET_STATES)


# =====================================================================================================================
# Formatters (ARCH §7.3; R-41) and coordinate helpers (§13.5)
# =====================================================================================================================
def tostr0(x: float) -> str:
    """str.tostring(x, "0"): the nearest integer, halves away from zero (AI-V12); U+2212 minus."""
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


def _d1(x: float) -> str:
    return SG.fmt_num(x, 1)


# =====================================================================================================================
# State
# =====================================================================================================================
@dataclass(eq=False)
class MarkerX(Marker):
    """A drawn marker (§12.5) with its owned outcome tag (AI-V1)."""
    key: Optional[Key] = None
    text: str = ""
    yloc: str = ""
    colour: str = ""
    tag: Optional[Dict[str, Any]] = None


@dataclass
class M25StateX(M25State):
    """M25State plus the anchored display (AI-V4) and the counters the smoke and M26 read."""
    anchorBar: Optional[int] = None                      # x0: the last engine bar
    anchorBo: Optional[BarOutputs] = None                # its outputs (In(t) of x0)
    prevBest: Dict[int, Optional[Dict[str, Any]]] = field(default_factory=lambda: {1: None, -1: None})
    swept: Dict[int, Optional[Dict[str, Any]]] = field(default_factory=lambda: {1: None, -1: None})
    lastEnd: Optional[Dict[str, Any]] = None             # the last scenario end (state, endBar, side, I)
    disp: Dict[str, List[Dict[str, Any]]] = field(default_factory=lambda: {"lines": [], "labels": [], "boxes": []})
    fixed: Dict[str, List[Dict[str, Any]]] = field(default_factory=lambda: {"lines": [], "labels": [], "boxes": []})
    path: Optional[Dict[str, Any]] = None
    cone: Optional[Dict[str, Any]] = None
    tables: int = 0
    dqNotOk: bool = False
    ops: Dict[str, int] = field(default_factory=lambda: {
        "engineBars": 0, "markersCreated": 0, "markersDeleted": 0, "tagsCreated": 0, "tagsDeleted": 0,
        "orphanTags": 0, "tagTwice": 0, "sweptSet": 0, "dispBuilds": 0, "k4HalfCalls": 0, "collisions": 0,
        "v1Calls": 0, "v1Rebuilds": 0, "v23Calls": 0, "setters": 0})


def m25_compare(ctx: RunContext) -> str:
    """M25's operator rounding: scenario "m25_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic; AI-V18)."""
    return SG.compare_key(ctx, "m25_compare")


def init_m25(ctx: RunContext) -> M25StateX:
    """Pine `var`: empty pools, no anchor, no polylines (§13.5: fixed-count objects exist but are transparent)."""
    m25_compare(ctx)                                     # R-72: a bad scenario value fails at init
    if ctx.inputs.markerColours not in BUY_COL:
        raise ValueError(f"Marker colours must be one of {tuple(BUY_COL)} (ARCH §12.5), got {ctx.inputs.markerColours!r}")
    return M25StateX()


# =====================================================================================================================
# V4: outcome tags and markers at the event bar (ARCH §4.3 V4, §12.5, §9.5)
# =====================================================================================================================
def _buy_col(ctx: RunContext) -> str:
    return BUY_COL[ctx.inputs.markerColours]


def marker_colour(ctx: RunContext, side: int) -> str:
    return _buy_col(ctx) if side > 0 else SELL_COL


def _new_id(st: M25StateX) -> int:
    st.nextId += 1
    return st.nextId


def _delete_marker(st: M25StateX, m: MarkerX) -> None:
    st.ops["markersDeleted"] += 1
    if m.tag is not None:
        st.tags = deque((t for t in st.tags if t is not m.tag), maxlen=CAP["tags"])
        st.ops["tagsDeleted"] += 1
        m.tag = None


def _tag(ctx: RunContext, st: M25StateX, sc: Any, i: int) -> None:
    """The outcome tag of an ended scenario at its resolution bar (AI-V2)."""
    state, end = int(sc.state), int(sc.endBar)
    if state not in TAG_TEXT:
        raise ValueError(f"M25: scenario end with state {state} (ARCH §9.5 knows TARGET/INVALIDATED/EXPIRED/REPLACED)")
    y = {int(ScenState.TARGET): float(sc.T), int(ScenState.INVALIDATED): float(sc.I)}.get(state,
                                                                                          float(ctx.close[end]))
    st.lastEnd = {"state": state, "endBar": end, "side": int(sc.side), "I": float(sc.I), "T": float(sc.T)}
    if state == int(ScenState.TARGET):
        snap = getattr(sc, "snap", None)
        st.swept[int(sc.side)] = {"name": snap.name if snap is not None else SG.key_name(sc.key), "price": float(sc.T),
                                  "key": sc.key, "until": end + SWEPT_BARS - 1}
        st.ops["sweptSet"] += 1
    owner = next((m for m in st.markers if m.emitBar == sc.emitBar and m.side == sc.side), None)
    if owner is None:                      # its record already died (AI-V1): nothing owns a tag
        st.ops["orphanTags"] += 1
        return
    if owner.tag is not None:
        st.ops["tagTwice"] += 1
        return
    tag = {"id": _new_id(st), "x": f_x(end, i), "y": y, "yloc": "price", "text": TAG_TEXT[state], "role": "tag",
           "side": int(sc.side), "state": state, "emitBar": int(sc.emitBar), "endBar": end, "colour": GREY,
           "size": "tiny"}
    owner.tag, owner.tagId = tag, tag["id"]
    st.tags.append(tag)
    st.ops["tagsCreated"] += 1


def _marker(ctx: RunContext, st: M25StateX, side: int, bar: BarView, key: Optional[Key]) -> None:
    if len(st.markers) >= CAP["markers"]:
        _delete_marker(st, st.markers.popleft())          # FIFO: the record dies with its label and tag (§13.5)
    m = MarkerX(side=side, emitT=bar.time, emitBar=bar.i, labelId=_new_id(st), key=key,
                text="▲ BUY" if side > 0 else "▼ SELL", yloc="belowbar" if side > 0 else "abovebar",
                colour=marker_colour(ctx, side))
    st.markers.append(m)
    st.ops["markersCreated"] += 1


def _best_view(ctx: RunContext, liq: Any) -> Optional[Dict[str, Any]]:
    if liq is None:
        return None
    return {"name": SG.level_name(liq, ctx.tfSec), "price": float(liq.price), "key": liq.key()}


def events_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None:
    """E16 (V4): swept display, the outcome tag of a scenario that ended, the marker of an emission; then the display
    model of the fixed-count objects anchored at this bar (installed by V2; read by M26's per-bar checks)."""
    st: M25StateX = es.m25
    i = bar.i
    st.ops["engineBars"] += 1
    m06, m17, m23 = bo.m06, bo.m17, bo.m23
    if m06 is not None:                                   # AI-V8: T_sigma of the previous engine bar traded through
        live = None
        for s in (1, -1):
            pb = st.prevBest.get(s)
            if m06.tradedBest.get(s) and pb is not None:
                if live is None:
                    live = {x.key() for x in _pool_lookup(es).values() if int(x.st) in LIVE_STATES}
                if pb["key"] in live:                     # a zone partially consumed (Z4) stays a live target
                    continue
                st.swept[s] = dict(pb, until=i + SWEPT_BARS - 1)
                st.ops["sweptSet"] += 1
    if m23 is not None:
        if m23.scenEnd is not None:
            sc = getattr(m23, "ended", None)
            if sc is None:
                raise NotImplementedError("M25 outcome tags need the ended scenario (M23OutX.ended: side, T, I, "
                                          "emitBar, endBar, state; ARCH §9.5); M23Out.scenEnd alone has no prices")
            _tag(ctx, st, sc, i)
        if m23.markEvt != 0:
            mk = getattr(m23, "marker", None)
            _marker(ctx, st, int(m23.markEvt), bar, mk.key if mk is not None else None)
    st.anchorBar, st.anchorBo = i, bo
    st.disp = build_display(ctx, es, st, bo, i)
    st.ops["dispBuilds"] += 1
    m01 = bo.m01
    st.dqNotOk = bool(m01 is not None and any(int(v) != int(DQ.OK) for v in m01.dq.values()))
    if m17 is not None:
        st.prevBest = {1: _best_view(ctx, m17.bestUp), -1: _best_view(ctx, m17.bestDn)}


# =====================================================================================================================
# The display model of the fixed-count objects (§13.1-§13.3; installed by V2)
# =====================================================================================================================
def _atr(ctx: RunContext, bo: BarOutputs, i: int) -> float:
    if bo.m02 is not None:
        return float(bo.m02.atr14)
    a = ctx.series.get("atr14")
    return float(a[i]) if a is not None else NaN


def _live_scen(es: EngineState) -> Any:
    sc = getattr(es.m23, "scen", None) if es.m23 is not None else None
    return sc if sc is not None and int(sc.state) == int(ScenState.LIVE) else None


def _pool_lookup(es: EngineState) -> Dict[Key, Any]:
    m04 = es.m04
    out: Dict[Key, Any] = {}
    if m04 is not None:
        for x in list(m04.lqPool) + list(m04.imPark):
            out.setdefault(x.key(), x)
    return out


def _rank_text(m17: Any, side: int, key: Key) -> str:
    keys = list((m17.ranks or {}).get(side, [])) if m17 is not None else []
    if key in keys:
        return f"rank {keys.index(key) + 1} of {len(keys)}"
    return "unranked"


def _reach_tail(ctx: RunContext, es: EngineState, st: M25StateX, k4: bool, ds: Optional[int], p: float,
                d: float) -> Tuple[str, str]:
    """AI-V9: "PoT 60b 64% ±6" after K4 (f_fmtProb), else "DS 74" / "DS —"; returns (text, f_tag token). The K4
    number needs the gate ON and clause (g) for b(clamp(d, 0.25, 6)) of the displayed target (DOL §10.4; calibration
    ECR-1, applied at integration: M21StateX.gBucket of the last gate evaluation; a state without it = gate alone)."""
    if k4 and not isna(p) and not isna(d):
        b = T.bucket_of(min(max(float(d), 0.25), 6.0), m25_compare(ctx))       # R-72: the edges are operators
        gb = getattr(es.m21, "gBucket", None) if es is not None else None
        if b is not None and gb is not None and not bool(gb.get(b, False)):
            b = None
        if b is not None:
            st.ops["k4HalfCalls"] += 1
            hw = ctx.api("M21", "k4_half")(es, O1, b, p)
            s = f_fmtProb(p, NK4, hw)
            if s:
                return f"PoT {ctx.H}b {s}", f_tag(NK4, 4)
    return ("DS —" if ds is None else f"DS {int(ds)}"), f_tag(2, 4)


def _line(x1: int, y1: float, x2: int, y2: float, role: str, **kw: Any) -> Dict[str, Any]:
    d = {"x1": int(x1), "y1": float(y1), "x2": int(x2), "y2": float(y2), "role": role}
    d.update(kw)
    return d


def _label(x: int, y: float, text: str, role: str, yloc: str = "price", **kw: Any) -> Dict[str, Any]:
    d = {"x": int(x), "y": float(y), "yloc": yloc, "text": text, "role": role}
    d.update(kw)
    return d


def reason_text(ctx: RunContext, es: EngineState, bo: BarOutputs, code: Optional[int], i: int) -> str:
    """Status line 2 for the NEUTRAL reason code (ARCH §12.3 texts; AI-V15)."""
    if code is None:
        return ""
    N = Reason
    c = int(code)
    m23, m09, m17, m20, m22 = bo.m23, bo.m09, bo.m17, bo.m20, bo.m22
    lead = int(getattr(m23, "leadSide", 0) or 0)
    if c == N.N0_WARMUP:                                  # R-74: bar counter below 513, else M09's slot counter
        return SG.n0_text(i, getattr(m09, "slotWarmMin", None) if m09 is not None else None)
    if c == N.N1_NONSTANDARD:
        return "non-standard chart"
    if c == N.N2_COSTS_UNKNOWN:
        return "gap risk unknown: no session template" if (m22 is not None and m22.gapUnknown) else \
            "costs unknown: enter costs"
    if c == N.N3_DATA_GAP:
        return "data gap in horizon"
    if c == N.N4_EVENT_A:                                 # R-85 / R-90: M14's N4 window name and minutes
        m14 = bo.m14
        name = getattr(m14, "n4Name", "") if m14 is not None else ""
        mins = getattr(m14, "n4Min", None) if m14 is not None else None
        if name and mins is not None:
            return f"event: {name} {'+' if mins >= 0 else '-'}{abs(int(mins))} min (A)"
        return "event: tier-A window (A)"
    if c == N.N5_VOL_EXPANDED:
        return f"volatility expanded (pct {tostr0(m09.pct)})" if (m09 is not None and not isna(m09.pct)) else \
            "volatility expanded"
    if c == N.N6_SHOCK:
        return f"shock {m09.shockAge} bars ago" if (m09 is not None and m09.shockAge is not None) else "shock"
    if c == N.N7_NO_RANGE:
        need = m20.needBarsTercile if m20 is not None else None
        return f"not enough history for a range (needs {need} more bars)" if need is not None else \
            "not enough history for a range"
    if c == N.N8_H_TOO_SHORT:
        return "H too short for costs"
    if c == N.N9_NO_TARGET:
        return "no target within 0.25-6 ATR"
    if c == N.N10_NO_LEAD:
        return "no leading side"
    if c == N.N11_NOT_APPROACHING:
        d = (m17.dAtrUp if lead > 0 else m17.dAtrDn) if (m17 is not None and lead != 0) else NaN
        need = float(getattr(m17, "approachD", NaN)) if m17 is not None else NaN     # R-90 (MATH AI-16)
        if isna(d):
            return "target not yet approaching"
        return f"target not yet approaching ({_d1(d)} ATR; needs ≤ {_d1(need)})" if not isna(need) else \
            f"target not yet approaching ({_d1(d)} ATR)"
    if c == N.N12_NO_STOP:
        return "no structural stop 0.5-8 ATR"
    if c in (N.N13_COST_POOR, N.N14_COST_MARGINAL):
        pl = m22.plan.get(lead) if (m22 is not None and lead != 0) else None
        crr = float(pl.crrP) if pl is not None else NaN
        if c == N.N13_COST_POOR:
            return f"cost POOR (CRR′ {SG.fmt_num(crr, 2)})" if not isna(crr) else "cost POOR"
        m14 = bo.m14
        if pl is not None and SG.pine_cmp(crr, ">=", T.CRR_OK, m25_compare(ctx)):          # R-72 (na -> False)
            return f"cost MARGINAL (CRR′ {SG.fmt_num(crr, 2)})"
        if m14 is not None and m14.evInH:
            return "event in horizon"
        return "tier-B window"
    if c == N.N15_LEVEL_MARKED:
        return "level already marked"
    if c == N.N16_COOLDOWN:
        last = (es.m23.lastMarkerBar.get(lead) if (es.m23 is not None and lead != 0) else None)
        return f"cooldown {T.COOLDOWN_BARS - (i - last)} bars" if last is not None else "cooldown"
    if c == N.N17_HTF_OPPOSED:
        return "HTF fully opposed"
    if c == N.N18_CONFIRMING:
        return "confirmation failed" if getattr(m23, "n18", None) == "failed" else "confirming (1 bar)"
    if c == N.N19_SCENARIO_LIVE:
        return "scenario live on this side"
    raise ValueError(f"M25: unknown reason code {code} (ARCH §12.3 N0-N19)")


def build_display(ctx: RunContext, es: EngineState, st: M25StateX, bo: BarOutputs, i: int) -> Dict[str, List[Dict]]:
    """The visible fixed-count objects anchored at engine bar x0 = i (§13.1-§13.3; AI-V7 ... AI-V16)."""
    inp, H, tick = ctx.inputs, int(ctx.H), float(ctx.sym.mintick)
    view = inp.display
    detailed = view in ("Detailed", "Debug")
    classic = str(inp.look).startswith("Classic")
    x0, C, A = i, float(ctx.close[i]), _atr(ctx, bo, i)
    m17, m20, m21r, m22, m23 = bo.m17, bo.m20, bo.m21r, bo.m22, bo.m23
    k4 = bool(m21r.k4On) if m21r is not None else False
    scen = _live_scen(es)
    lines: List[Dict[str, Any]] = []
    boxes: List[Dict[str, Any]] = []
    edge: List[Tuple[int, Dict[str, Any]]] = []          # (priority, label) at x0 + 15 (§13.3)
    xr = x0 + LABEL_DX
    best = {1: m17.bestUp if m17 is not None else None, -1: m17.bestDn if m17 is not None else None}
    dmap = {1: m17.dAtrUp if m17 is not None else NaN, -1: m17.dAtrDn if m17 is not None else NaN}
    dsmap = {1: m17.dsUp if m17 is not None else None, -1: m17.dsDn if m17 is not None else None}
    pmap = {1: m17.pDispUp if m17 is not None else NaN, -1: m17.pDispDn if m17 is not None else NaN}
    md = m25_compare(ctx)
    a_ok = SG.pine_cmp(A, ">", 0.0, md)                  # R-72: A_t > 0 is an operator (na -> False)

    def dist(px: float) -> float:
        return abs(px - C) / A if a_ok else NaN

    # ---- Clean target lines and labels (hidden by the Classic look, §13.2) -------------------------------------------
    for s in (1, -1):
        if classic:
            break
        arw = SG.arrow(s)
        sw = st.swept.get(s)
        if sw is not None and i <= sw["until"]:
            lines.append(_line(x0, sw["price"], x0 + H, sw["price"], "target", side=s, state="swept",
                               style="dashed", colour=GREY))
            edge.append((2, _label(xr, sw["price"], f"{sw['name']} ✓ swept [{f_tag(0, 3)}]", "targetLabel", side=s,
                                   state="swept")))
            continue
        if scen is not None and scen.side == s:
            Tp = float(scen.T)
            b = best[s]
            if b is not None and b.key() == scen.key:
                d = dmap[s] if not isna(dmap[s]) else dist(Tp)
                tail, tg = _reach_tail(ctx, es, st, k4, dsmap[s], pmap[s], d)
            else:
                d = dist(Tp)
                tail, tg = _rank_text(m17, s, scen.key), f_tag(2, 4)
            snap = getattr(scen, "snap", None)
            name = snap.name if snap is not None else SG.key_name(scen.key)
            lines.append(_line(x0, Tp, x0 + H, Tp, "target", side=s, state="live", style="solid",
                               colour=marker_colour(ctx, s)))
            edge.append((1, _label(xr, Tp, f"{name} {arw} {_d1(d)} ATR · {tail} [{tg}]", "targetLabel", side=s,
                                   state="live")))
            continue
        b = best[s]
        if b is not None:
            d = dmap[s] if not isna(dmap[s]) else dist(float(b.price))
            tail, tg = _reach_tail(ctx, es, st, k4, dsmap[s], pmap[s], d)
            lines.append(_line(x0, b.price, x0 + H, b.price, "target", side=s, state="target", style="dashed",
                               colour=(_buy_col(ctx) if s > 0 else SELL_COL), transp=55))
            edge.append((2, _label(xr, b.price, f"{SG.level_name(b, ctx.tfSec)} {arw} {_d1(d)} ATR · {tail} [{tg}]",
                                   "targetLabel", side=s, state="target")))
        else:
            y = C + s * NO_TARGET_ATR * A if not isna(A) else C
            edge.append((2, _label(xr, y, f"{arw} no target within 6 ATR [{f_tag(0, 2)}]", "targetLabel", side=s,
                                   state="none")))

    # ---- plan lines (§9.5, §13.1) and the Detailed NEUTRAL invalidation line (AI-V14) --------------------------------
    inval: Optional[Tuple[int, float, str]] = None
    if scen is not None:
        inval = (int(scen.side), float(scen.I), "live")
    elif detailed and m23 is not None and m22 is not None:
        lead = int(getattr(m23, "leadSide", 0) or 0)
        if lead != 0 and not isna(m22.plan[lead].stop):
            inval = (lead, float(m22.plan[lead].stop), "neutral")
    if inval is not None:
        s, I, how = inval
        lines.append(_line(x0, I, x0 + H, I, "invalidation", side=s, state=how, style="dashed", colour=GREY))
        edge.append((3, _label(xr, I, f"INVALIDATION {SG.fmt_px(I, tick)} · {_d1(dist(I))} ATR [{f_tag(0, 3)}]",
                               "invalidationLabel", side=s, state=how)))

    # ---- Detailed: top 3 per side, one per region (AI-V16) ------------------------------------------------------------
    if detailed and not classic and m17 is not None:
        pool = _pool_lookup(es)
        for s in (1, -1):
            keys = list((m17.ranks or {}).get(s, []))
            b = best[s]
            seen = set()
            if b is not None and b.regionId >= 0:
                seen.add(b.regionId)
            extra = 0
            for r, k in enumerate(keys, 1):
                if extra >= 2:
                    break
                x = pool.get(k)
                if x is None or (b is not None and k == b.key()):
                    continue
                if x.regionId >= 0:
                    if x.regionId in seen:
                        continue
                    seen.add(x.regionId)
                extra += 1
                lines.append(_line(x0, x.price, x0 + H, x.price, "targetExtra", side=s, style="dashed",
                                   colour=(_buy_col(ctx) if s > 0 else SELL_COL), transp=70))
                edge.append((4, _label(xr, x.price, f"{SG.level_name(x, ctx.tfSec)} {SG.arrow(s)} "
                                       f"{_d1(dist(float(x.price)))} ATR · rank {r} of {len(keys)} [{f_tag(2, 4)}]",
                                       "targetExtraLabel", side=s)))

    # ---- status line (AI-V15) ---------------------------------------------------------------------------------------
    le = st.lastEnd
    inv_recent = (le is not None and le["state"] == int(ScenState.INVALIDATED)
                  and 0 <= x0 - le["endBar"] < ctx.hc.invalWin and scen is None)
    if scen is not None:
        s = int(scen.side)
        snap = getattr(scen, "snap", None)
        crr = snap.crrP if snap is not None else NaN
        line1 = f"{SG.arrow(s)} {SG.side_word(s)} STATE · not an edge"
        rng = ""
        if m20 is not None and not isna(m20.rangeQ10) and not isna(m20.rangeQ90):
            rng = f" · {BAND_TXT} {SG.fmt_px(m20.rangeQ10, tick)}–{SG.fmt_px(m20.rangeQ90, tick)}"
        line2 = f"stop {SG.fmt_px(scen.I, tick)} · CRR′ {SG.fmt_num(crr, 2)}{rng}"
    else:
        line1 = (f"✕ {SG.side_word(le['side'])} state invalidated at {SG.fmt_px(le['I'], tick)}" if inv_recent
                 else f"NEUTRAL · {H} bars")
        line2 = reason_text(ctx, es, bo, m23.reasonCode if m23 is not None else None, i)
    status = _label(xr, C, f"{line1} [{f_tag(0, 4)}]" + (f"\n{line2}" if line2 else ""), "status")
    edge.append((0, status))

    # ---- path-end label (§9.1) --------------------------------------------------------------------------------------
    labels: List[Dict[str, Any]] = [_label(x0 + H, C, f"no-drift scenario · not a forecast [{f_tag(0, 4)}]", "pathEnd")]

    # ---- Classic look (§13.2; AI-V16) -------------------------------------------------------------------------------
    if classic:
        side, liq, key, name, px = 0, None, None, "", NaN
        if scen is not None:
            side, key, px = int(scen.side), scen.key, float(scen.T)
            liq = _pool_lookup(es).get(key)
            snap = getattr(scen, "snap", None)
            name = snap.name if snap is not None else SG.key_name(key)
        elif m17 is not None and getattr(m17, "classicTarget", None) is not None:
            liq = m17.classicTarget
            side, key, px = int(liq.side), liq.key(), float(liq.price)
            name = SG.level_name(liq, ctx.tfSec)
        if side != 0:
            col = "#39FF14" if side > 0 else SELL_COL
            left = f_x(liq.anchorBar, x0) if liq is not None else x0
            top = float(liq.top) if liq is not None else px
            bot = float(liq.bottom) if liq is not None else px
            right = x0 + CLASSIC_DX
            boxes.append({"left": left, "top": top, "right": right, "bottom": bot, "role": "classicZone", "side": side,
                          "colour": col, "style": "dashed"})
            for w, tr in GLOW:
                lines.append(_line(left, px, right, px, "classicGlow", side=side, width=w, transp=tr,
                                   colour="#FFFFFF" if w == 1 else col))
            sw = st.swept.get(side)
            if sw is not None and i <= sw["until"] and sw["key"] == key:
                l2 = f"Swept ✓ [{f_tag(0, 3)}]"
            else:
                b = best[side]
                same = b is not None and b.key() == key
                ds = dsmap[side] if same else None
                l2 = f"Draw Score {'—' if ds is None else int(ds)} (rank) [{f_tag(2, 4)}]"
                if k4 and same:
                    d = dmap[side] if not isna(dmap[side]) else dist(px)
                    tail, tg = _reach_tail(ctx, es, st, k4, ds, pmap[side], d)
                    if tail.startswith("PoT"):
                        l2 = f"PoT({H}): {tail.split(' ', 2)[2]} [{tg}]"
            lab = _label(right, px, f"Target: {name}\n{l2}", "classicLabel", side=side, style="label_left")
            labels.append(lab)
            lines.append(_line(x0, C, right, px, "classicTether", side=side, style="dashed", transp=30, colour=col))

    # ---- collisions (§13.3; AI-V13) ---------------------------------------------------------------------------------
    placed: List[Dict[str, Any]] = []
    for _, lab in sorted(edge, key=lambda e: e[0]):
        if a_ok and any(SG.pine_cmp(abs(p["y"] - lab["y"]), "<", COLLIDE_ATR * A, md) for p in placed):
            lab["x"] += COLLIDE_DX
            st.ops["collisions"] += 1
        else:
            placed.append(lab)
        labels.append(lab)
    return {"lines": lines, "labels": labels, "boxes": boxes}


# =====================================================================================================================
# V1: path and cone polylines (§4.3 V1, §9.1, §9.2, §13.5)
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


def path_style(ctx: RunContext, es: EngineState, st: M25StateX, x0: int) -> Tuple[str, int, str, str]:
    """AI-V5: (style, width, colour, state)."""
    sc = _live_scen(es)
    if sc is not None:
        return "dotted", 3, marker_colour(ctx, int(sc.side)), "live"
    le = st.lastEnd
    if le is not None and le["state"] == int(ScenState.INVALIDATED) and 0 <= x0 - le["endBar"] < ctx.hc.invalWin:
        return "dashed", 2, GREY, "invalidated"
    return "dotted", 2, GREY, "neutral"


def v1_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None:
    """V1 on `islastconfirmedhistory or (islast and isconfirmed)`: the path (H + 1 points at C_t) and the cone (ref_s11
    cone_at), rebuilt only when the signature changes (AI-V6). Nothing is anchored before the first engine bar."""
    st: M25StateX = es.m25
    st.ops["v1Calls"] += 1
    if st.anchorBar is None:
        st.path = st.cone = None
        st.polySig = None
        return
    x0, abo = st.anchorBar, st.anchorBo
    H, tick = int(ctx.H), float(ctx.sym.mintick)
    C, A = float(ctx.close[x0]), _atr(ctx, abo, x0)
    style, width, colour, pstate = path_style(ctx, es, st, x0)
    m20 = abo.m20
    status = int(m20.coneStatus) if m20 is not None else int(ConeStatus.NONE)
    g = getattr(m20, "terc", None) if m20 is not None else None
    if g is None and abo.m09 is not None:
        g = abo.m09.g
    cone = None
    if status != int(ConeStatus.NONE):
        cs = cone_state(es)                              # raises first when M20 has no rings (as before)
        if SG.pine_cmp(A, ">", 0.0, m25_compare(ctx)):   # R-72 (AI-V18); cone_at repeats the test raw
            res = S11.cone_at(cs, x0, C, A, NaN if g is None else float(g), status)
            if res["drawn"]:
                cone = res
    pts = tuple(T.pine_round(p["price"] / tick) for p in cone["polygon"]) if cone is not None else ()
    sig = (x0, H, style, width, colour, status, pts)
    if sig == st.polySig:
        return
    st.polySig = sig
    st.ops["v1Rebuilds"] += 1
    st.path = {"points": [{"index": x0 + k, "price": C} for k in range(H + 1)], "role": "path", "closed": False,
               "style": style, "width": width, "colour": colour, "state": pstate}
    if cone is None:
        st.cone = None
    else:
        st.cone = {"points": cone["polygon"], "role": "cone", "closed": True, "colour": colour,
                   "transp": 92 if colour == GREY else 90,
                   "outline": "dashed" if status == int(ConeStatus.PROVISIONAL) else "none",
                   "status": S11.STATUS_NAME[status], "pooled": bool(cone.get("pooled", False))}


# =====================================================================================================================
# V2-V3 and the end-of-run sets
# =====================================================================================================================
def count_tables(ctx: RunContext, st: M25StateX) -> int:
    """§13.4: Classic table (Classic look), Detailed info (Detailed, Debug), DQ chip (Clean only when a subsystem is
    not OK; always in Detailed / Debug), Debug dashboard. Contents are not modelled (V3; README 'Scope')."""
    view = ctx.inputs.display
    n = int(str(ctx.inputs.look).startswith("Classic"))
    n += int(view in ("Detailed", "Debug"))
    n += int(view in ("Detailed", "Debug") or st.dqNotOk)
    n += int(view == "Debug")
    return n


def v23_m25(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> None:
    """V2: move the fixed-count objects to the anchored display model with setters (hidden = not exported);
    V3: the number of tables shown."""
    st: M25StateX = es.m25
    st.ops["v23Calls"] += 1
    st.fixed = {k: [dict(o) for o in v] for k, v in st.disp.items()}
    st.ops["setters"] += sum(len(v) for v in st.fixed.values())
    st.tables = count_tables(ctx, st)


def marker_labels(st: M25StateX) -> List[Dict[str, Any]]:
    return [{"id": m.labelId, "x": int(m.emitBar), "y": NaN, "yloc": m.yloc, "text": m.text, "role": "marker",
             "side": int(m.side), "colour": m.colour, "size": "small",
             "style": "label_up" if m.side > 0 else "label_down"} for m in st.markers]


def object_counts(st: M25StateX) -> Dict[str, int]:
    """Live objects per type at this point (X-CAPS): pools + installed fixed objects + polylines."""
    return {"labels": len(st.markers) + len(st.tags) + len(st.fixed["labels"]), "lines": len(st.fixed["lines"]),
            "boxes": len(st.fixed["boxes"]), "polylines": int(st.path is not None) + int(st.cone is not None)}


def drawings_m25(ctx: RunContext, es: EngineState) -> Drawings:
    """End-of-run object sets (VALIDATION_PLAN §1.2): alive markers and tags, the visible fixed-count objects as V2
    left them, the path and cone polylines as V1 left them."""
    st: M25StateX = es.m25
    labels = marker_labels(st) + [dict(t) for t in st.tags] + [dict(o) for o in st.fixed["labels"]]
    polys = [dict(p) for p in (st.path, st.cone) if p is not None]
    return Drawings(lines=[dict(o) for o in st.fixed["lines"]], boxes=[dict(o) for o in st.fixed["boxes"]],
                    labels=labels, polylines=polys, tables=st.tables)
