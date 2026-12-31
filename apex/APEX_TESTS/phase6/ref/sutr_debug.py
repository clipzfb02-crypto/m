"""sutr_debug: SUT-R M26 Debug & Diagnostics (step E17): the 64-entry log ring and the invariant counters.

Written from apex/APEX_ARCHITECTURE.md ("ARCH") §6.2 (invariants 1-4), §6.4 (caps), §13.1 Debug ("a 64-entry log
trail; invariant checks"), §16.3 (drawing caps), §20.2 R-8 (invariant 2 at creation), R-16, R-21 (tgtChgWhy 7),
R-44 (scenario display); APEX_DOL_SPECIFICATION.md §5.5 (invariants 5-6); VALIDATION_PLAN §4.2 X-* (X-EVT, X-MERGE
as amended by DEV-44, X-ARRIVE, X-CAPS, X-WHY, X-RARE, X-WARM, X-REGIME, X-PATH, X-BAND, X-K4, X-SCEN, X-CONF,
X-GAP, X-ALERT); BUILD_PLAN S19 ("every invariant counter 0, invariant 2 on creation bars only"). Independence
(VALIDATION_PLAN §1.1): the Pine under test, its Phase 5 snapshots and indicators/dol_engine.pine were not opened.
No Phase 5 reference exists for M26.

What this file provides (README "Function signatures")
    init_m26(ctx) -> M26StateX
    step_m26(ctx, es, bar, bo) -> M26OutX     E17, engine bars only
    audit_m26(ctx, es) -> Dict[str, int]      end-of-run checks on the drawn objects (X-PATH path end, X-CAPS
                                              objects and the live target's line); for tests and smokes
M26OutX.inv is CUMULATIVE (sutr_types: "invariant counters after this bar"), so the engine's record field invHits =
sum(inv.values()) is the running number of violations; M26OutX.hits holds this bar's increments. Non-violations that
ARCH or VALIDATION_PLAN say must be REPORTED (R-8 later merge pairs; R-16 retained out-of-band targets) are kept in
M26OutX.reports, never in inv, so a clean run has invHits = 0 on every bar (S19 acceptance).

Counters in `inv` (all must stay 0 on any data)
  m06_<name>       M06Out.invariantHits of this bar, by name (ARCH §6.2 1-4, DOL §5.5 5-6; sutr_lifecycle INV_NAMES;
                   M06's inv2_mergeTol is the R-8 creation-bar check of the previous bar; it does not exclude the
                   pairs an outward merge made on the creation bar, see notes/visual_debug.md "Verification" CR-1)
  m17_rankViol     M17OutX.rankViol (rank order != distance order), when M17 exports it
  xEvt_sweepTwice  a pool key with a second first-trade-through event (L6/L7; DOL §5.5 1) over the run
  xEvt_aggFlags    a side whose aggregate flags disagree with M06Out.evCode (ARCH §6.2 3: one aggregate per side;
                   R-91: strict on code 13, every flag false)
  xMerge_dupKey    duplicate keys among lqPool + imPark + lqWatch after E16 (always a violation, R-8)
  xMerge_creation  a point candidate inserted this bar within 0.10 A_t of a live candidate of its merge class (R-8),
                   when neither price of the pair can have been moved by an outward merge on this bar (AI-D10)
  xArrive          a key inserted this bar whose level this bar's high/low already traded through (X-ARRIVE)
  xCaps_<coll>     a collection above its ARCH §6.4 cap; xCaps_array an array >= 100,000 elements; xCaps_objects
                   live drawing objects of a type above min(400, §16.3 worst case) or polylines > 2
  xWhy             M17Out.tgtChgWhy == 7 (unexplained, R-21)
  xRare_dupKey / xRare_cooldown / xRare_live   a marker on a (side, key) marked within the last 200 markers (the ARCH
                   §6.4 marked set), < 6 bars after the previous same-side marker, or while that side's scenario was
                   live (and did not end on this bar before the emission)
  xWarm_marker / xWarm_probe / xWarm_ledger    a marker, probe or O7 record before bar 513
  xRegime          a marker while Hys-B is EXPANDED or WARMUP, or shockAge < ceil(H/4)
  xPath_order      q10H <= q50H <= q90H or rangeQ10 <= rangeQ90 violated; xPath_status the cone status disagrees
                   with the ring sizes (n_T >= 25H NORMAL, >= 10H PROVISIONAL, pooled >= 10H U0, else NONE; a cap
                   turns NORMAL into PROVISIONAL; MATH F-40)
  xBand            a displayed leading target with d outside [0.25, 6] that is not an R-16 retained incumbent
  xK4_reach        an "Est(" readout (or its old name "PoT") while k4On is false; xK4_pct a "%" string without "±" or "· n " (VP-H2, L-PCT)
  xScen_end        a scenario end that is not the first of stop touch / one-tick target / emission + H (or a REPLACED
                   end whose scenario had already resolved); xScen_tag a marker or outcome-tag object
                   exists (R-106 and VP DEV-57 removed them; before R-106: no tag at the resolution bar)
  xConf            FAST emission != decision bar, or BALANCED emission != decision bar + 1 with E16 A.6 true
  xGap             gapBar[i] != (abs(O_i - C_{i-1}) > 4 A_{i-1}) on an engine bar (the SUT-R oracle of X-GAP)
  xAlert_bundles   more than one bundled alert() (once_per_bar_close) on one bar
Reports (not violations): mergePairsLater (R-8), xBandRetained (R-16 / AI-V10; from R-142 the held target), gapUnchecked (A_{i-1} na),
xPathUnchecked (M20 without ring sizes), xConfUnchecked (M23 without the marker snapshot).
Not checked per bar (they need two runs or planted scenarios): X-LIFE, X-PERM, X-LEARN, X-VOLINV, X-SCALE, X-HTFQ,
X-DST, X-NEUTRAL (a marker rate; VALIDATION_PLAN §3 keeps rates pre-registered), X-ALERT's dedupe scopes (M24's own
smoke checks them).

READINGS (also in notes/visual_debug.md)
  AI-D1  The log ring (64 strings, FIFO) gets one entry per notable event of an engine bar: marker, scenario end,
         target change with its R-21 cause, lifecycle aggregate per side, invariant hits. Its text is SUT-R's (ARCH
         names no format) and is not compared.
  AI-D2  X-RARE's "one marker per (side, key0)" uses the ARCH §6.4 marked set of 200 (N15's memory): a key marked
         again after 200 later markers is not counted.
  AI-D3  X-GAP is checked on engine bars against M01's series gapBar; bars where A_{i-1} is na are reported, not
         checked. The oracle is abs(O_i - C_{i-1}) > 4 A_{i-1} with M01's operands (ref_s3 gap_bar) under M26's
         comparison mode (AI-D11; before R-72 it was the raw double, so a nine-digit boundary case showed as an xGap
         hit against M01's default tv9).
  AI-D10 (verifier fix) X-MERGE at creation (DEV-44) is judged on the prices after E16, so a pair that an outward merge
         made on the creation bar (M04 creates P at 62.30, 0.54 from Q at 61.76 > 0.10 A; a later entrant at 62.04
         merges into P and shifts it outward to 62.04, 0.28 from Q) looked like a creation violation. A pair counts
         as a violation only when neither member can have moved on this bar: a new candidate whose key is not in
         M04Out.merged, or an old one whose price equals its price after the previous engine bar (M26StateX.prevPx).
         Other pairs with a new member are reported (mergePairsLater), as DEV-44 says. Only live point candidates
         (POOL_STATES, not zones) are partners, as in M04's merge path. A failed merge on a bar where one member of
         the pair also moved is not counted (the check reports definite violations only).
  AI-D11 [R-72] An oracle MIRRORS a Pine operator when it re-decides a decision that a module takes with a float
         operator; it then compares under the same rule (scenario "m26_compare": "tv9" default, "raw" the PineTS
         diagnostic; sutr_signal.pine_cmp), otherwise a near tie (within 5e-10 after rounding) is a false hit. With
         one key per module, a raw diagnostic of one module should also set m26_compare = "raw" (a mismatch shows as
         a counted hit, never silently). Mirrors (converted): xArrive's high > P / low < P (the M04 arrival guard,
         DOL §2 trade-through); A_t > 0 and |P - Q| <= 0.10 A_t of xMerge_creation and mergePairsLater (M04's merge
         test, R-8); the four price tests of scen_resolution (M23's scenario end: low <= I, high >= T + tick,
         mirrored; xScen_end); xConf's s·(C_t+1 - C_t) > 0 and the untouched box (M23 F-62); xBand's 0.25 <= d <= 6
         and the R-16 retained range 0 <= d <= 6.6 (M17's band and retention tests); xGap (M01 GAP, AI-D3). Not
         mirrors (raw): moved() (a stored price against its own copy from the previous engine bar: an identity
         test), xPath_order (q10 <= q50 <= q90, rangeQ10 <= rangeQ90) and audit_m26's cone upper >= lower and path
         end == C_t (properties of exported values that check_apex.py recomputes, R-91; round9 is monotone, so raw is
         the stricter test and a correct engine passes both), and every int / count / cap / key / string test
         (cone status sizes, caps, cooldown and warm-up bars, shockAge).

Run the tests:  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_debug.py -v
"""
from __future__ import annotations

import os
import sys
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sutr_types as T  # noqa: E402
import sutr_visual as V  # noqa: E402
from sutr_types import (  # noqa: E402
    CAP, MERGE_CLASS, MERGE_TOL_ATR, POOL_STATES, BarOutputs, BarView, ConeStatus, EngineState, Key, LiqState, M26Out,
    M26State, Mode, NaN, RunContext, ScenState, VState, isna,
)

__all__ = ["init_m26", "step_m26", "audit_m26", "M26OutX", "M26StateX", "INV_KEYS", "REPORT_KEYS",
           "SUTR_DEBUG_VERSION"]

SUTR_DEBUG_VERSION = "0.1.1"
ARRAY_MAX = 100_000
INV_KEYS = ("m17_rankViol", "xEvt_sweepTwice", "xEvt_aggFlags", "xMerge_dupKey", "xMerge_creation", "xArrive",
            "xCaps_lqPool", "xCaps_lqReg", "xCaps_imPark", "xCaps_lqWatch", "xCaps_deadKeys", "xCaps_lqRegions",
            "xCaps_imFvg", "xCaps_imOb", "xCaps_imIfvg", "xCaps_markers", "xCaps_tags", "xCaps_logRing",
            "xCaps_marked", "xCaps_array", "xCaps_objects", "xWhy", "xRare_dupKey", "xRare_cooldown", "xRare_live",
            "xWarm_marker", "xWarm_probe", "xWarm_ledger", "xRegime", "xPath_order", "xPath_status", "xBand",
            "xK4_reach", "xK4_pct", "xScen_end", "xScen_tag", "xConf", "xGap", "xAlert_bundles")
REPORT_KEYS = ("mergePairsLater", "xBandRetained", "gapUnchecked", "xPathUnchecked", "xConfUnchecked")
SWEEP_RULES = ("L6", "L7")
PRE_SWEEP = (int(LiqState.ACTIVE), int(LiqState.APPROACHING), int(LiqState.TOUCHED))
SWEEP_DEST = (int(LiqState.SWEPT), int(LiqState.REJECTED))
WHY_UNEXPLAINED = 7                                   # R-21


@dataclass
class M26OutX(M26Out):
    hits: Dict[str, int] = field(default_factory=dict)       # this bar's increments of inv
    reports: Dict[str, int] = field(default_factory=dict)    # cumulative reports (not violations)
    logAdded: int = 0


@dataclass
class M26StateX(M26State):
    reports: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in REPORT_KEYS})
    sweptKeys: Set[Key] = field(default_factory=set)
    marked: Deque[Tuple[int, Key]] = field(default_factory=lambda: deque(maxlen=T.MARKED_SET))
    lastMark: Dict[int, Optional[int]] = field(default_factory=lambda: {1: None, -1: None})
    prevLive: Any = None                                    # the scenario LIVE at the end of the previous engine bar
    firstBad: List[str] = field(default_factory=list)       # the first 10 violations, for smokes
    engineBars: int = 0
    prevPx: Dict[Key, float] = field(default_factory=dict)  # lqPool + imPark prices after the previous engine bar


def m26_compare(ctx: RunContext) -> str:
    """M26's oracle rounding: scenario "m26_compare" ("tv9" default, R-72; "raw" = the PineTS diagnostic; AI-D11)."""
    return V.SG.compare_key(ctx, "m26_compare")


def _cmp(a: Any, op: str, b: Any, mode: str) -> bool:
    """A mirrored Pine operator (AI-D11): na -> False; nine-digit operands under "tv9"."""
    return V.SG.pine_cmp(a, op, b, mode)


def init_m26(ctx: RunContext) -> M26StateX:
    m26_compare(ctx)                                     # R-72: a bad scenario value fails at init
    st = M26StateX()
    st.inv = {k: 0 for k in INV_KEYS}
    return st


# =====================================================================================================================
# Helpers
# =====================================================================================================================
def _traded(side: int, price: float, high: float, low: float, mode: str = "tv9") -> bool:
    """The one sweep definition (DOL §2): side +1 high > P, side -1 low < P (Pine operators, AI-D11)."""
    return _cmp(high, ">", price, mode) if side > 0 else _cmp(low, "<", price, mode)


def _hit(st: M26StateX, hits: Dict[str, int], name: str, i: int, msg: str = "", n: int = 1) -> None:
    if n <= 0:
        return
    hits[name] = hits.get(name, 0) + n
    if len(st.firstBad) < 10:
        st.firstBad.append(f"bar {i} {name}{': ' + msg if msg else ''}")


def _cone_status_want(ctx: RunContext, m20: Any) -> Optional[int]:
    """MATH F-40 from the k = H ring sizes; None when M20 does not export them."""
    nH, g = getattr(m20, "nH", None), getattr(m20, "terc", None)
    if nH is None:
        return None
    if g is None:
        return int(ConeStatus.NONE)
    H = int(ctx.H)
    nT, pooled = int(nH[int(g)]), int(sum(nH))
    if nT >= T.CONE_NORMAL_NEFF * H:
        want = ConeStatus.NORMAL
    elif nT >= T.CONE_PROV_NEFF * H:
        want = ConeStatus.PROVISIONAL
    elif pooled >= T.CONE_PROV_NEFF * H:
        want = ConeStatus.U0
    else:
        want = ConeStatus.NONE
    if want == ConeStatus.NORMAL and int(getattr(m20, "coneCap", 0) or 0) != 0:
        want = ConeStatus.PROVISIONAL
    return int(want)


def scen_resolution(ctx: RunContext, sc: Any, upto: int, mode: Optional[str] = None
                    ) -> Tuple[Optional[int], Optional[int]]:
    """ARCH §9.5 / R-44 from the bars emitBar + 1 .. upto: (state, bar) of the first stop touch (stop first when both),
    one-tick target trade-through or emission + H; (None, None) while still LIVE. The price tests mirror M23's
    operators (AI-D11): `mode` None reads m26_compare."""
    md = m26_compare(ctx) if mode is None else mode
    tick = float(ctx.sym.mintick)
    d, last = int(sc.side), int(sc.emitBar) + int(sc.H)
    I, Tp = float(sc.I), float(sc.T)
    for b in range(int(sc.emitBar) + 1, upto + 1):
        hb, lb = float(ctx.high[b]), float(ctx.low[b])
        stop = _cmp(lb, "<=", I, md) if d > 0 else _cmp(hb, ">=", I, md)
        tgt = _cmp(hb, ">=", Tp + tick, md) if d > 0 else _cmp(lb, "<=", Tp - tick, md)
        if stop:
            return int(ScenState.INVALIDATED), b
        if tgt:
            return int(ScenState.TARGET), b
        if b >= last:
            return int(ScenState.EXPIRED), b
    return None, None


def _texts(es: EngineState, bo: BarOutputs) -> List[str]:
    out: List[str] = []
    st = es.m25
    if st is not None:
        out += [o["text"] for o in st.disp.get("labels", [])]
        out += [m.text for m in st.markers] + [t["text"] for t in st.tags]
    if bo.m24 is not None:
        out += [a.message for a in bo.m24.alerts] + [a.title or "" for a in bo.m24.alerts]
    return out


# =====================================================================================================================
# E17
# =====================================================================================================================
def step_m26(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M26OutX:
    st: M26StateX = es.m26
    i, H = bar.i, int(ctx.H)
    st.engineBars += 1
    hits: Dict[str, int] = {}
    rep = st.reports
    log: List[str] = []
    m04, m06, m17, m20, m23 = bo.m04, bo.m06, bo.m17, bo.m20, bo.m23
    A = float(bo.m02.atr14) if bo.m02 is not None else NaN
    hi, lo = bar.high, bar.low
    md = m26_compare(ctx)                                 # AI-D11

    # ---- module counters (ARCH §6.2, DOL §5.5) -------------------------------------------------------------------------
    if m06 is not None:
        for k, v in (m06.invariantHits or {}).items():
            st.inv.setdefault(f"m06_{k}", 0)              # every M06 name is a counter, also while it is 0
            _hit(st, hits, f"m06_{k}", i, "", int(v))
    if m17 is not None:
        _hit(st, hits, "m17_rankViol", i, "", int(getattr(m17, "rankViol", 0) or 0))

    # ---- X-EVT ---------------------------------------------------------------------------------------------------------
    if m06 is not None:
        for e in m06.events:
            rule = getattr(e, "rule", None)
            first = rule in SWEEP_RULES if rule is not None else (int(e.toSt) in SWEEP_DEST and
                                                                 int(e.fromSt) in PRE_SWEEP)
            if first:
                if e.key in st.sweptKeys:
                    _hit(st, hits, "xEvt_sweepTwice", i, str(e.key))
                st.sweptKeys.add(e.key)
        for s in (1, -1):
            n = sum(bool(d[s]) for d in (m06.evReject, m06.evReclaim, m06.evAccept, m06.evConsume,
                                         m06.evZonePartial))
            n += int(m06.evSweep[s] and not m06.evReject[s])
            code = int(m06.evCode[s])
            # R-91: the flags are the selected event's (DOL §5.4); code 13 carries none, so on code 0 and code 13
            # every flag must be false (strict), and any other code needs exactly one
            anyf = n or bool(m06.evSweep[s])
            if n > 1 or (code in (0, int(LiqState.INVALIDATED)) and anyf) \
                    or (code not in (0, int(LiqState.INVALIDATED)) and not n):
                _hit(st, hits, "xEvt_aggFlags", i, f"side {s} code {code}")
            if code:
                log.append(f"{i} LIFE {V.SG.arrow(s)} -> {code}")

    # ---- X-MERGE, X-ARRIVE (R-8; DEV-44) --------------------------------------------------------------------------------
    pool = list(es.m04.lqPool) if es.m04 is not None else []
    park = list(es.m04.imPark) if es.m04 is not None else []
    watch = list(es.m06.lqWatch) if es.m06 is not None else []
    keys = [x.key() for x in pool + park] + [w.key() for w in watch]
    _hit(st, hits, "xMerge_dupKey", i, "", len(keys) - len(set(keys)))
    new = set(m04.inserted) if m04 is not None else set()
    mrg = set(getattr(m04, "merged", None) or ()) if m04 is not None else set()
    tol = MERGE_TOL_ATR * A if _cmp(A, ">", 0.0, md) else NaN
    pts = [x for x in pool if x.kind in MERGE_CLASS]
    live = [y for y in pts if int(y.st) in POOL_STATES and not getattr(y, "isZone", False)]

    def moved(z: Any) -> bool:
        """AI-D10: a price an outward merge may have moved on this bar (new: merged into after its creation; old:
        its price differs from the end of the previous engine bar)."""
        k = z.key()
        return k in mrg if k in new else st.prevPx.get(k, float(z.price)) != float(z.price)

    for x in pool:
        if x.key() not in new:
            continue
        if _traded(x.side, float(x.price), hi, lo, md):
            _hit(st, hits, "xArrive", i, str(x.key()))
        if x.kind in MERGE_CLASS and not isna(tol):
            near = [y for y in live if y is not x and MERGE_CLASS[y.kind] == MERGE_CLASS[x.kind]
                    and _cmp(abs(x.price - y.price), "<=", tol, md)]
            if any(not moved(x) and not moved(y) for y in near):
                _hit(st, hits, "xMerge_creation", i, str(x.key()))
            elif near:                                    # DEV-44: "an outward merge moved a price": reported
                rep["mergePairsLater"] += 1
    if not isna(tol):
        for a in range(len(pts)):
            for b in range(a + 1, len(pts)):
                x, y = pts[a], pts[b]
                if MERGE_CLASS[x.kind] == MERGE_CLASS[y.kind] and _cmp(abs(x.price - y.price), "<=", tol, md) \
                        and x.key() not in new and y.key() not in new:
                    rep["mergePairsLater"] += 1
    st.prevPx = {z.key(): float(z.price) for z in pool + park}

    # ---- X-CAPS (ARCH §6.4, §16.3; X-CAPS) --------------------------------------------------------------------------
    sizes = {"lqPool": len(pool), "imPark": len(park), "lqWatch": len(watch),
             "lqReg": len(es.m04.lqReg) if es.m04 is not None else 0,
             "deadKeys": len(es.m06.deadKeys) if es.m06 is not None else 0,
             "lqRegions": len(bo.m05.lqRegions) if bo.m05 is not None else 0,
             "logRing": len(st.logRing)}
    if es.m07 is not None:
        sizes.update(imFvg=len(es.m07.imFvg), imOb=len(es.m07.imOb), imIfvg=len(es.m07.imIfvg))
    if es.m25 is not None:
        sizes.update(markers=len(es.m25.markers), tags=len(es.m25.tags))
    for k, v in sizes.items():
        if v > CAP[k]:
            _hit(st, hits, f"xCaps_{k}", i, f"{v} > {CAP[k]}")
    if es.m23 is not None and len(es.m23.marked) > T.MARKED_SET:
        _hit(st, hits, "xCaps_marked", i)
    arrays = []
    if es.m20 is not None and getattr(es.m20, "rings", None):
        arrays += [len(r.ring) for r in es.m20.rings.values()]
    if es.m21 is not None and getattr(es.m21, "blocks", None) is not None:
        arrays.append(len(es.m21.blocks) * T.BLOCK_STRIDE)
    if es.m17 is not None:
        arrays.append(len(es.m17.dsSorted))
    if any(n >= ARRAY_MAX for n in arrays):
        _hit(st, hits, "xCaps_array", i, str(max(arrays)))
    if es.m25 is not None:
        d = es.m25.disp
        cnt = {"labels": len(es.m25.markers) + len(es.m25.tags) + len(d["labels"]), "lines": len(d["lines"]),
               "boxes": len(d["boxes"])}
        for k, v in cnt.items():
            if v > min(V.OBJ_CAP, V.WORST_CASE[k]):
                _hit(st, hits, "xCaps_objects", i, f"{k} {v}")

    # ---- X-WHY (R-21) -----------------------------------------------------------------------------------------------
    if m17 is not None:
        for s in (1, -1):
            why = int(m17.tgtChgWhy.get(s, 0))
            if why == WHY_UNEXPLAINED:
                _hit(st, hits, "xWhy", i, f"side {s}")
            if why:
                b = m17.bestUp if s > 0 else m17.bestDn
                log.append(f"{i} T{V.SG.arrow(s)} why {why} -> {V.SG.fmt_px(b.price, ctx.sym.mintick) if b else 'none'}")

    # ---- markers: X-RARE, X-WARM, X-REGIME, X-CONF -------------------------------------------------------------------
    m21i = bo.m21i
    if i < T.WARMUP_BARS:
        if m21i is not None and int(m21i.nIssued) > 0:
            _hit(st, hits, "xWarm_probe", i)
        if m23 is not None and m23.opened:
            _hit(st, hits, "xWarm_ledger", i)
    if m23 is not None and m23.markEvt != 0:
        s = int(m23.markEvt)
        snap = getattr(m23, "marker", None)
        sc_now = es.m23.scen if es.m23 is not None else None
        key = snap.key if snap is not None else (sc_now.key if sc_now is not None else None)
        log.append(f"{i} MARK {'▲ BUY' if s > 0 else '▼ SELL'} {key}")
        if i < T.WARMUP_BARS:
            _hit(st, hits, "xWarm_marker", i)
        if (s, key) in st.marked:
            _hit(st, hits, "xRare_dupKey", i, str(key))
        last = st.lastMark.get(s)
        if last is not None and i - last < T.COOLDOWN_BARS:
            _hit(st, hits, "xRare_cooldown", i, f"{i - last} bars")
        pl = st.prevLive
        if pl is not None and int(pl.side) == s and getattr(m23, "ended", None) is not pl:
            _hit(st, hits, "xRare_live", i)
        m09 = bo.m09
        if m09 is not None and (int(m09.vState) in (int(VState.EXPANDED), int(VState.WARMUP))
                                or (m09.shockAge is not None and m09.shockAge < ctx.hc.shockWin)):
            _hit(st, hits, "xRegime", i, f"vState {m09.vState} shockAge {m09.shockAge}")
        if snap is None:
            rep["xConfUnchecked"] += 1
        elif ctx.mode == int(Mode.FAST):
            if int(snap.decBar) != i:
                _hit(st, hits, "xConf", i, f"FAST decBar {snap.decBar}")
        else:
            q = int(snap.decBar)
            c1, c0 = float(ctx.close[i]), float(ctx.close[q])
            box = (_cmp(hi, "<", snap.T, md) and _cmp(lo, ">", snap.I, md)) if s > 0 else \
                (_cmp(lo, ">", snap.T, md) and _cmp(hi, "<", snap.I, md))
            if q != i - 1 or not _cmp(s * (c1 - c0), ">", 0.0, md) or not box:
                _hit(st, hits, "xConf", i, f"BALANCED decBar {q}")
        st.marked.append((s, key))
        st.lastMark[s] = i

    if es.m25 is not None and (es.m25.markers or es.m25.tags):              # R-106: DOL only
        _hit(st, hits, "xScen_tag", i)

    # ---- X-SCEN (§9.5, R-44) ----------------------------------------------------------------------------------------
    if m23 is not None and m23.scenEnd is not None:
        sc = getattr(m23, "ended", None)
        if sc is not None:
            log.append(f"{i} END {V.SG.side_word(int(sc.side))} {ScenState(int(sc.state)).name} at {sc.endBar}")
            if int(sc.state) == int(ScenState.REPLACED):
                w_state, _ = scen_resolution(ctx, sc, i, md)
                if w_state is not None or int(sc.endBar) != i or int(m23.markEvt) != -int(sc.side):
                    _hit(st, hits, "xScen_end", i, "REPLACED")
            else:
                w_state, w_bar = scen_resolution(ctx, sc, i, md)
                if (w_state, w_bar) != (int(sc.state), int(sc.endBar)):
                    _hit(st, hits, "xScen_end", i, f"{sc.state}@{sc.endBar} vs {w_state}@{w_bar}")

    # ---- X-PATH (cone order and status; the path end is audit_m26) -----------------------------------------------------
    if m20 is not None:
        q = (m20.q10H, m20.q50H, m20.q90H)
        if all(not isna(v) for v in q) and not (q[0] <= q[1] <= q[2]):
            _hit(st, hits, "xPath_order", i, str(q))
        if not isna(m20.rangeQ10) and not isna(m20.rangeQ90) and m20.rangeQ10 > m20.rangeQ90:
            _hit(st, hits, "xPath_order", i, "range")
        want = _cone_status_want(ctx, m20)
        if want is None:
            rep["xPathUnchecked"] += 1
        elif want != int(m20.coneStatus):
            _hit(st, hits, "xPath_status", i, f"{m20.coneStatus} vs {want}")

    # ---- X-BAND (AI-V10) and X-K4 --------------------------------------------------------------------------------------
    k4 = bool(bo.m21r.k4On) if bo.m21r is not None else False
    if es.m25 is not None and m17 is not None:
        hold = getattr(m17, "hold", None)
        for ln in es.m25.disp["lines"] + es.m25.disp["boxes"]:
            if ln["role"] not in ("target", "targetZone") or ln.get("state") != "target":
                continue
            s = int(ln["side"])
            dd = m17.dAtrUp if s > 0 else m17.dAtrDn
            if hold is not None:                         # R-142: the shown object is dolLv, not always T of its side
                dd = NaN if hold.target is None else float(hold.target.dAtr)
            if _cmp(dd, ">=", T.BAND_LO, md) and _cmp(dd, "<=", T.BAND_HI, md):
                continue
            ret = bool(getattr(m17, "retained", {}).get(s, False))
            if hold is not None and not hold.changed:    # R-142 step 2 keeps a held target while 0 <= d <= 6.6
                ret = True
            if ret and _cmp(dd, ">=", 0.0, md) and _cmp(dd, "<=", 6.6, md):
                rep["xBandRetained"] += 1
            else:
                _hit(st, hits, "xBand", i, f"side {s} d {dd}")
        if not k4 and any("PoT" in o["text"] or "Est(" in o["text"] for o in es.m25.disp["labels"]):
            _hit(st, hits, "xK4_reach", i)
    bad_pct = [t for t in _texts(es, bo) if not V.pct_ok(t)]
    if bad_pct:
        _hit(st, hits, "xK4_pct", i, bad_pct[0][:60], len(bad_pct))

    # ---- X-GAP (AI-D3) ------------------------------------------------------------------------------------------------
    gap = ctx.series.get("gapBar")
    if gap is not None and i >= 1:
        a1 = ctx.hist("atr14", i, 1)
        c1 = float(ctx.close[i - 1])
        if isna(a1) or isna(c1):
            rep["gapUnchecked"] += 1
        else:
            want = _cmp(abs(float(ctx.open[i]) - c1), ">", T.GAP_ATR * a1, md)          # AI-D3 / AI-D11
            if bool(gap[i]) != want:
                _hit(st, hits, "xGap", i, f"flag {bool(gap[i])} oracle {want}")

    # ---- X-ALERT (one bundle per bar) -----------------------------------------------------------------------------------
    if bo.m24 is not None:
        nb = sum(1 for a in bo.m24.alerts if a.type == "alert" and a.freq == "once_per_bar_close")
        if nb > 1:
            _hit(st, hits, "xAlert_bundles", i, str(nb))

    # ---- bookkeeping: counters, log ring --------------------------------------------------------------------------------
    for k, v in hits.items():
        st.inv[k] = st.inv.get(k, 0) + v
    if hits:
        log.append(f"{i} INV " + " ".join(f"{k}+{v}" for k, v in sorted(hits.items())))
    for line in log:
        st.logRing.append(line)
    sc = es.m23.scen if es.m23 is not None else None
    st.prevLive = sc if (sc is not None and int(sc.state) == int(ScenState.LIVE)) else None
    return M26OutX(inv=dict(st.inv), hits=hits, reports=dict(rep), logAdded=len(log))


# =====================================================================================================================
# End of run (after Phase C): the drawn path and the live objects (X-PATH, X-CAPS)
# =====================================================================================================================
def audit_m26(ctx: RunContext, es: EngineState) -> Dict[str, int]:
    """X-PATH "path end = last confirmed close exactly" and X-CAPS on the objects V1/V2 left: counts of violations
    (0 = pass) plus `pathChecked` / `coneChecked` flags. Call after the run (Engine.run or E.run with a
    providers dict that keeps the EngineState)."""
    st = es.m25
    out = {"xPath_end": 0, "xPath_points": 0, "xPath_cone": 0, "xCaps_objects": 0, "xCaps_polylines": 0,
           "xCaps_targetLost": 0, "pathChecked": 0, "coneChecked": 0, "anchorNotLastConfirmed": 0}
    if st is None:
        return out
    conf = [j for j in range(ctx.n) if bool(ctx.confirmed[j])]
    if st.path is not None and conf:
        out["pathChecked"] = 1
        if st.anchorBar != conf[-1]:                     # AI-V4: the last confirmed bar was not an engine bar
            out["anchorNotLastConfirmed"] = 1
        c_last = float(ctx.close[st.anchorBar])
        pts = st.path["points"]
        if any(p["price"] != c_last for p in pts):
            out["xPath_end"] += 1
        if [p["index"] for p in pts] != list(range(st.anchorBar, st.anchorBar + int(ctx.H) + 1)):
            out["xPath_points"] += 1
    if st.cone is not None:
        out["coneChecked"] = 1
        pts = st.cone["points"]
        H = int(ctx.H)
        if len(pts) != 2 * (H + 1):
            out["xPath_cone"] += 1
        else:
            up, dn = pts[:H + 1], pts[H + 1:][::-1]
            if any(u["price"] < d_["price"] for u, d_ in zip(up, dn)):
                out["xPath_cone"] += 1
    cnt = V.object_counts(st)
    for k in ("labels", "lines", "boxes"):
        if cnt[k] > min(V.OBJ_CAP, V.WORST_CASE[k]):
            out["xCaps_objects"] += 1
    if cnt["polylines"] > min(V.POLY_CAP, V.WORST_CASE["polylines"]):
        out["xCaps_polylines"] += 1
    abo = st.anchorBo
    if abo is not None and abo.m17 is not None and not str(ctx.inputs.look).startswith("Classic") \
            and st.fixed["labels"]:
        # R-106 item 5: one target is drawn, the shown one (R-142 dolLv): a dashed line, or a box for a zone (V-R2)
        s, b = V._shown(abo.m17)
        std = abo.m01 is None or bool(getattr(abo.m01, "stdChart", True))
        if b is not None and std and V.show_flags(ctx)["dolTarget"] and not any(
                o["role"] in ("target", "targetZone") and o["side"] == s and o.get("state") == "target"
                for o in st.fixed["lines"] + st.fixed["boxes"]):
            out["xCaps_targetLost"] += 1
    return out
