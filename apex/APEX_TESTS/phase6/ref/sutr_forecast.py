"""sutr_forecast: SUT-R M20 Forecast Engine (cone rings, k = H mirror, status, coverage, FQS, EM_H) at E12.

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 row 20; §4.2 E12; §6.1 QBuf; §6.3 cone status and the two caps;
§9.1-§9.5; §17.3; §20.2 R-35, R-36, R-37, R-38), APEX_MATHEMATICS.md ("MATH": F-06, F-37 ... F-43), the FORECASTING
specification §3-§4 and BUILD_PLAN S11, as reconciled in SPEC_RECONCILIATION (the cone is capped PROVISIONAL on
EQIDX / ENERGY 5m-1h at H >= 40, "the CME cap"; status text codes 0-5). Independence (VALIDATION_PLAN §1.1): the
Pine under test, its Phase 5 snapshots and indicators/dol_engine.pine were not opened.

Phase 5 reference: apex/APEX_TESTS/phase5/ref/ref_s11_cone.py (written from ARCH / MATH / FORECASTING; parity-checked
against E1). IMPORTED unchanged (verified functions): anchors_for, horizon_constants, cone_cap, cone_status,
cone_text, quantile_sorted / hazen, median_abs_hazen (kth_smallest_abs), wilson, fqs_parts, the CAP / TEXT tables.
ADAPTED (re-written per bar from its whole-run loop `run_cone`, same operation order): ring appends -> coverage
scoring -> read-outs -> coverage origin -> FQS. tests/test_sutr_forecast.py cross-checks every M20 output against
`run_cone` on real windows (bit-identical expected).

What step_m20 does on an engine bar t (ARCH §4.2 E12; it is called only on confirmed dataOK bars, so its outputs are
held on the other bars, README "persist"):
  1. ring appends: for every anchor k in K(H) = {1, 3, round(H/6), round(H/3), round(H/2), round(2H/3), round(5H/6),
     H} (Pine math.round = floor(x + 0.5)): s = t - k; skipped when s < 0, A_s na or <= 0, g_s na, or a HOLE on any
     bar s+1..t (GAP windows are kept, ARCH §9.2, FORECAST FI-1); else z = (C_t - C_s)/A_s is pushed into R_{k, g_s}
     (the ORIGIN's tercile), capacity W_g = 33 H, overwriting the oldest once full. Sorted mirrors only at k = H.
  2. coverage scoring: pending origins with t - bar0 >= H are scored with z = (C_{bar0+H} - C0)/A0 against their frozen
     (q10, q90); a HOLE on bar0+1..bar0+H discards the origin; the ring keeps the last N_cov = ceil(25 H / S).
  3. read-outs at k = H for g_t: Hazen q10/q50/q90 (F-38), M_{H,g} = Hazen median of |z| (F-41), the status (F-40):
     g na -> NONE; n_T >= 25H NORMAL; >= 10H PROVISIONAL; else pooled >= 10H U0; else NONE; a cap turns NORMAL into
     PROVISIONAL. Band: NORMAL / PROVISIONAL the tercile's quantiles, U0 the pooled band (Hazen of the merged three
     k = H mirrors, R-36), NONE na. rangeQ10/90 = C_t + A_t * band. EM_H = A_t M_{H,g} when n_T >= 10H, else the
     labelled fallback A_t (0.42156 sqrt(H)) (R-37).
  4. coverage origin: tau % S == 0 (S = max(1, round(H/12)), tau = floor(time / tf)), bar_index >= 513, status
     NORMAL or PROVISIONAL, A_t > 0 and the tercile's q10/q90 valid: (bar0, C, A, q10, q90, g) is frozen.
  5. FQS (F-43) = 100 Q_n Q_cov Q_data Q_reg: Q_n = min(1, n_eff/25); Q_cov from the shrunk coverage c_s;
     Q_data = 1 - M01Out.integShareH; Q_reg = M16Out.qReg; na while g is na (R-38).

READINGS (also in notes/forecast_risk.md)
  AF-1 Tercile history g_s (ARCH §9.2 "the origin's tercile"): read from M09's Phase A series `m09_terc` (whole-run,
       causal; defined on non-engine bars too, as ref_s11's `terc`). Without that series (stand-in assemblies) M20
       records bo.m09.g of every engine bar and reads na for the others; `fallbackG` counts such reads. g_t itself is
       bo.m09.g (In(t)); a disagreement with the series is counted in `gMismatch`.
  AF-2 HOLE (F-06, R-25, R-60) is M01's Phase A series `holeBar`; A is M02's `atr14` series; C is the chart close.
  AF-3 The status cap (ARCH §6.3): CAP_15_30 (15 <= TF <= 30 min and H > 20) wins over the CME cap (asset class
       EQIDX or ENERGY by MATH F-05 incl. the futures clause R-22, 5 <= TF <= 60 min, H >= 40) when both apply
       (ref_s11 DESIGN-SILENT reading, adopted by R-38); charts that are not a whole number of minutes, and charts
       >= 1 day, carry no cap.
  AF-4 Status text codes (SPEC_RECONCILIATION; ref_s11 TEXT_NAME): 0 NORMAL, 1 PROVISIONAL, 2 PROVISIONAL under the
       15m-30m cap, 3 PROVISIONAL under the CME cap, 4 U0 "not regime-adjusted", 5 NONE "not enough history for a
       range (needs ~ N more bars)" with N = noneWait = max(0, 10H - pooled); N7's wait = 3 (10H - n_T).
  AF-5 "Range needed for markers" (ARCH §17.5 group 1; §12.3 N7): M20OutX.rangeOk = NORMAL, or PROVISIONAL with the
       input "Provisional allowed"; U0 and NONE never (R-47: U0 fails N7 in both settings). M23 keeps its own check;
       rangeOk is a readout of the same rule.
  AF-6 M20Out.q10H / q50H / q90H are the BAND quantiles (the sutr_types comment "for g_t, or pooled under U0"; na in
       NONE). The tercile ring's own quantiles (ref_s11 q10H..q90H, also in NONE while the ring is non-empty) are in
       M20OutX.q10T / q50T / q90T; coverage origins freeze those (equal to the band in NORMAL / PROVISIONAL).
  AF-7 Coverage warm-up "bar >= 513" counts bar_index (FORECAST §4.1; ref_s11 warm_bars), not M01's warm flag.
  AF-8 Comparisons: integer counts compare exactly; every float operator (the coverage tests q10 <= z <= q90, and the
       ATR guards A_t > 0 at the anchor and A_s > 0 at a ring origin) reads scenario key "m20_compare": "tv9" (the
       default, ARCH §20.2 R-72: TradingView's nine-digit operator rounding, ref_s11 compare "tv9") or "raw" (the
       PineTS diagnostic). Critic round 2: the two ATR guards were raw `> 0` in both modes.
"""
from __future__ import annotations

import bisect
import heapq
import math
import os
import sys
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ref_s11_cone as S11  # noqa: E402
import refcommon as rc  # noqa: E402
from sutr_types import (  # noqa: E402
    CONE_NORMAL_NEFF, CONE_PROV_NEFF, CONE_W_PER_H, EM_FALLBACK_K, WARMUP_BARS, BarOutputs, BarView, ConeStatus,
    EngineState, M20Out, M20State, NaN, QBuf, RunContext, asset_class, isna,
)

__all__ = ["init_m20", "step_m20", "M20OutX", "M20StateX", "cone_q", "TERC_SERIES", "COV_TARGET", "QPS"]

TERC_SERIES = "m09_terc"          # AF-1: M09's Phase A tercile series (sutr_volatility.series_m09)
QPS = S11.QPS                     # (10, 50, 90)
COV_TARGET = 0.80                 # F-42 / F-43 nominal coverage of the 10-90 band
FQS_N0 = 25.0                     # F-43 Q_n scale and the c_s prior weight
FQS_WIDTH = 0.10                  # F-43 Q_cov width
COMPARE_MODES = ("raw", "tv9")
TEXT_FMT = S11.TEXT_NAME          # AF-4 text templates by code


# =====================================================================================================================
# Outputs and state
# =====================================================================================================================
@dataclass
class M20OutX(M20Out):
    terc: Optional[int] = None        # g_t used (None while M09 is warming)
    q10T: float = NaN                 # AF-6: the tercile ring's Hazen quantiles at k = H [ATR]
    q50T: float = NaN
    q90T: float = NaN
    coneStatusRaw: int = int(ConeStatus.NONE)   # the status before the cap
    coneCap: int = S11.CAP_NONE       # 0 none, 1 CAP_15_30, 2 CAP_CME (a constant per run)
    coneStyle: int = 0                # 0 none, 1 solid, 2 dashed (ref_s11 cone_status)
    coneText: int = 5                 # AF-4 code 0..5
    coneTextStr: str = ""             # the code's text with n_eff / N filled in
    rangeOk: bool = False             # AF-5: the status satisfies "Range needed for markers"
    nH: Tuple[int, int, int] = (0, 0, 0)   # sizes of R_{H,0..2}
    appended: int = 0                 # ring appends this bar (all anchors)
    covOrigin: bool = False           # an origin was frozen this bar
    covScored: int = 0                # origins scored this bar
    covN: int = 0                     # scored origins in the ring (<= N_cov)
    covIn: int = 0
    covBelowN: int = 0
    covAboveN: int = 0
    covPending: int = 0
    covDiscard: int = 0               # origins discarded so far (HOLE in their horizon)
    covHatRaw: float = NaN            # in / count, also while n_eff,cov < 25
    covLo: float = NaN                # Wilson interval on n_eff,cov (F-42)
    covHi: float = NaN
    qN: float = NaN
    qCov: float = NaN
    qData: float = NaN
    qReg: float = NaN
    cS: float = NaN                   # the shrunk coverage c_s of F-43


@dataclass
class M20StateX(M20State):
    H: int = 0
    anchors: Tuple[int, ...] = ()
    W_g: int = 0
    S: int = 1
    N_cov: int = 0
    cap: int = S11.CAP_NONE
    emc: float = NaN                  # 0.42156 * sqrt(H), as ref_s11 (EM_H = A * emc)
    compare: str = "raw"
    ready: bool = False               # lazily bound to the Phase A series at the first step (AF-1, AF-2)
    holec: Optional[np.ndarray] = None    # cumulative HOLE count, holec[j] = #HOLE on bars 0..j-1
    terc: Optional[np.ndarray] = None     # M09's tercile series, or None (fallback)
    gHist: Dict[int, int] = field(default_factory=dict)   # AF-1 fallback: engine-bar g
    cnt: Dict[str, Any] = field(default_factory=lambda: {"in": 0, "below": 0, "above": 0})
    nDiscard: int = 0
    nOrigins: int = 0
    lastBar: int = -1
    counts: Dict[str, int] = field(default_factory=lambda: {
        "engineBars": 0, "appends": 0, "skipA": 0, "skipG": 0, "skipHole": 0, "skipNaZ": 0, "fallbackG": 0,
        "gMismatch": 0,
        "origins": 0, "scored": 0, "discarded": 0, "u0Bars": 0, "noneBars": 0, "provBars": 0, "normalBars": 0,
        "emFallbackBars": 0, "evicted": 0})


# =====================================================================================================================
# Helpers
# =====================================================================================================================
def _compare_mode(ctx: RunContext) -> str:
    mode = str((ctx.scenario or {}).get("m20_compare", "tv9"))
    if mode not in COMPARE_MODES:
        raise ValueError(f"m20_compare must be one of {COMPARE_MODES}, got {mode!r}")
    return mode


def _pos(x: float, mode: str) -> bool:
    """Pine `x > 0` (AF-8): False when x is na; nine-digit operator rounding under "tv9" (R-72)."""
    if x != x:
        return False
    if mode == "tv9":
        return bool(rc.cmp9(np.array([x]), ">", np.array([0.0]))[0])
    return x > 0


def _tf_min(ctx: RunContext) -> Optional[int]:
    """Chart TF in whole minutes for the caps (AF-3); None on a seconds chart."""
    return ctx.tfSec // 60 if ctx.tfSec >= 60 and ctx.tfSec % 60 == 0 else None


def _text(code: int, n_eff: float, wait: Optional[int]) -> str:
    s = TEXT_FMT[int(code)]
    if "{n}" in s:
        s = s.replace("{n}", str(math.floor(n_eff)) if n_eff == n_eff else "-")   # R-164: floored
    if "{N}" in s:
        s = s.replace("{N}", str(wait) if wait is not None else "-")
    return s


def _bind(ctx: RunContext, st: M20StateX) -> None:
    """Bind the Phase A series (they do not exist yet at init_m20, which runs before Phase A)."""
    hole = ctx.series.get("holeBar")
    if hole is None:
        raise RuntimeError("M20 needs M01's Phase A series 'holeBar' (sutr_foundation.series_m01; ARCH §9.2 HOLE skip)")
    if "atr14" not in ctx.series:
        raise RuntimeError("M20 needs M02's Phase A series 'atr14' (sutr_foundation.series_m02)")
    hl = np.nan_to_num(np.asarray(hole, dtype=np.float64), nan=0.0) != 0
    st.holec = np.concatenate([[0], np.cumsum(hl.astype(np.int64))])
    tr = ctx.series.get(TERC_SERIES)
    st.terc = None if tr is None else np.asarray(tr, dtype=np.float64)
    st.ready = True


def _g_at(st: M20StateX, s: int) -> float:
    if st.terc is not None:
        return float(st.terc[s])
    st.counts["fallbackG"] += 1
    g = st.gHist.get(s)
    return NaN if g is None else float(g)


def _le(a: float, b: float, mode: str) -> bool:
    return S11._le(a, b, mode)


def _lt(a: float, b: float, mode: str) -> bool:
    return S11._lt(a, b, mode)


def cone_q(st: M20StateX, k: int, g: int, p: float) -> float:
    """BUILD_PLAN S11 `coneQ(k, tau)` read-out for the drawn cone (M25): the Hazen quantile p of R_{k,g}; the k = H
    ring reads its mirror, the other anchors are sorted on demand ("the other anchors sorted on the last bar")."""
    r = st.rings.get((int(k), int(g)))
    if r is None:
        raise KeyError(f"no ring for anchor {k} (anchors {st.anchors}) and tercile {g}")
    vals = r.sorted if r.mirrorOn else sorted(r.ring)
    return S11.quantile_sorted(vals, float(p), "hazen")


# =====================================================================================================================
# Engine
# =====================================================================================================================
def init_m20(ctx: RunContext) -> M20StateX:
    """Pine `var` initialisation: 3 x |K(H)| empty rings of capacity 33 H (mirrors at k = H), the empty coverage ring
    and the constants of FORECAST §7.3 / ARCH §17.3."""
    H = int(ctx.H)
    hc = S11.horizon_constants(H, _tf_min(ctx), CONE_W_PER_H, EM_FALLBACK_K, asset_class(ctx.sym).name)
    K = tuple(S11.anchors_for(H))
    if getattr(ctx, "hc", None) is not None:
        if tuple(ctx.hc.anchors) != K or int(ctx.hc.W_g) != hc["W_g"] or int(ctx.hc.S_p) != hc["S"] \
                or int(ctx.hc.N_cov) != hc["N_cov"]:
            raise AssertionError(f"HorizonConst disagrees with ref_s11 horizon_constants at H = {H}: "
                                 f"{ctx.hc.anchors} {ctx.hc.W_g} {ctx.hc.S_p} {ctx.hc.N_cov} vs {hc}")
    st = M20StateX(H=H, anchors=K, W_g=int(hc["W_g"]), S=int(hc["S"]), N_cov=int(hc["N_cov"]),
                   cap=S11.cone_cap(_tf_min(ctx), H, asset_class(ctx.sym).name), emc=EM_FALLBACK_K * math.sqrt(H),
                   compare=_compare_mode(ctx))
    for k in K:
        for g in range(3):
            st.rings[(k, g)] = QBuf(cap=st.W_g, mirrorOn=(k == H))
    st.covRing = deque()
    st.covPending = deque()
    return st


def _ring_add(st: M20StateX, rec: Tuple[bool, bool, bool, int], sign: int) -> None:
    st.cnt["in"] += sign * int(rec[0])
    st.cnt["below"] += sign * int(rec[1])
    st.cnt["above"] += sign * int(rec[2])


def step_m20(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M20OutX:
    """E12 (ARCH §4.2): ring appends, coverage scoring, k = H read-outs and status, coverage origin, FQS, EM_H."""
    st = es.m20
    if not isinstance(st, M20StateX):
        raise TypeError("es.m20 must come from sutr_forecast.init_m20")
    for slot in ("m01", "m02", "m09", "m16"):
        if getattr(bo, slot) is None:
            raise RuntimeError(f"M20 step_m20 at bar {bar.i} needs this bar's {slot} output (ARCH §3.1 row 20)")
    if not st.ready:
        _bind(ctx, st)
    t = bar.i
    if t <= st.lastBar:
        raise ValueError(f"step_m20 called for bar {t} after bar {st.lastBar}")
    st.lastBar = t
    H, cnt, mode = st.H, st.counts, st.compare
    C = ctx.close
    A = ctx.series["atr14"]
    holec = st.holec
    ct = float(C[t])
    at = float(bo.m02.atr14)
    gv = bo.m09.g
    gt = NaN if gv is None else float(gv)
    if st.terc is None:
        if gv is not None:
            st.gHist[t] = int(gv)
    else:
        gs_ = float(st.terc[t])
        if not ((gs_ != gs_ and gt != gt) or gs_ == gt):
            cnt["gMismatch"] += 1
    a_ok = _pos(at, mode)
    cnt["engineBars"] += 1
    o = M20OutX(terc=None if gt != gt else int(gt), coneCap=st.cap)

    # 1. ring appends (z from close[s], atr14[s], g[s]; ARCH §9.2)
    n_app = 0
    for k in st.anchors:
        s = t - k
        if s < 0:
            continue
        As = float(A[s])
        if not _pos(As, mode):
            cnt["skipA"] += 1
            continue
        gs = _g_at(st, s)
        if gs != gs:
            cnt["skipG"] += 1
            continue
        if holec[t + 1] - holec[s + 1] > 0:
            cnt["skipHole"] += 1
            continue
        z = (ct - float(C[s])) / As
        if z != z:                     # a na close at s (never on loaded data): na never enters a ring (ARCH §9.2)
            cnt["skipNaZ"] += 1
            continue
        if st.rings[(k, int(gs))].push(z) is not None:
            cnt["evicted"] += 1
        n_app += 1
    cnt["appends"] += n_app
    o.appended = n_app

    # 2. coverage scoring (the first engine bar with t - bar0 >= H; F-42)
    pend: Deque[Any] = st.covPending
    while pend and t - pend[0][0] >= H:
        b0, C0, A0, q10, q90, g0 = pend.popleft()
        if holec[b0 + H + 1] - holec[b0 + 1] > 0:
            st.nDiscard += 1
            cnt["discarded"] += 1
            continue
        z = (float(C[b0 + H]) - C0) / A0
        rec = (_le(q10, z, mode) and _le(z, q90, mode), _lt(z, q10, mode), _lt(q90, z, mode), g0)
        st.covRing.append(rec)
        _ring_add(st, rec, 1)
        if len(st.covRing) > st.N_cov:
            _ring_add(st, st.covRing.popleft(), -1)
        o.covScored += 1
        cnt["scored"] += 1

    # 3. read-outs at k = H (F-38, F-40, F-41; R-36, R-37)
    sizes = tuple(st.rings[(H, g)].size() for g in range(3))
    pooled = sum(sizes)
    o.nH = sizes
    o.nEffPooled = pooled / H
    nT = 0
    if gt == gt:
        g = int(gt)
        mir = st.rings[(H, g)].sorted
        nT = len(mir)
        o.nEffH = nT / H
        if nT:
            o.q10T, o.q50T, o.q90T = (S11.quantile_sorted(mir, pp, "hazen") for pp in QPS)
            o.M_Hg = S11.median_abs_hazen(mir)
        stt, style, em_model = S11.cone_status(nT, pooled, H, True, st.cap, CONE_NORMAL_NEFF, CONE_PROV_NEFF)
        st_raw = S11.cone_status(nT, pooled, H, True, S11.CAP_NONE, CONE_NORMAL_NEFF, CONE_PROV_NEFF)[0]
        if nT < CONE_PROV_NEFF * H:
            o.needBarsTercile = 3 * (CONE_PROV_NEFF * H - nT)
        if stt in (S11.NORMAL, S11.PROVISIONAL):
            band = [o.q10T, o.q50T, o.q90T]
        elif stt == S11.U0:
            merged = list(heapq.merge(*(st.rings[(H, gg)].sorted for gg in range(3))))
            band = [S11.quantile_sorted(merged, pp, "hazen") for pp in QPS]
        else:
            band = [NaN, NaN, NaN]
    else:
        stt, style, band, em_model, st_raw = S11.NONE, 0, [NaN, NaN, NaN], True, S11.NONE
    o.coneStatus = int(stt)
    o.coneStatusRaw = int(st_raw)
    o.coneStyle = int(style)
    o.coneText = int(S11.cone_text(stt, st.cap))
    if stt == S11.NONE:
        o.needBarsPooled = max(0, CONE_PROV_NEFF * H - pooled)
    o.coneTextStr = _text(o.coneText, o.nEffH, o.needBarsPooled)
    o.rangeOk = stt == S11.NORMAL or (stt == S11.PROVISIONAL and ctx.inputs.rangeNeeded != "Full")
    o.q10H, o.q50H, o.q90H = band
    if a_ok:
        o.rangeQ10 = ct + at * band[0]
        o.rangeQ90 = ct + at * band[2]
        o.EM_H = at * (st.emc if em_model else o.M_Hg)
    o.emFallback = bool(em_model)
    cnt[{S11.NONE: "noneBars", S11.U0: "u0Bars", S11.PROVISIONAL: "provBars", S11.NORMAL: "normalBars"}[stt]] += 1
    cnt["emFallbackBars"] += int(em_model)

    # 4. coverage origin (tau stride, warm bar index, status NORMAL / PROVISIONAL; FORECAST §4.1 FI-13)
    if (bar.tau % st.S == 0 and t >= WARMUP_BARS and stt in (S11.NORMAL, S11.PROVISIONAL) and a_ok
            and o.q10T == o.q10T and o.q90T == o.q90T):
        pend.append((t, ct, at, o.q10T, o.q90T, int(gt)))
        o.covOrigin = True
        st.nOrigins += 1
        cnt["origins"] += 1

    # coverage read-outs (F-42)
    ncov = len(st.covRing)
    inside = st.cnt["in"]
    o.covDiscard = st.nDiscard
    o.covPending = len(pend)
    o.covN, o.covIn, o.covBelowN, o.covAboveN = ncov, inside, st.cnt["below"], st.cnt["above"]
    neff = ncov * st.S / H
    o.covNeff = neff
    if ncov:
        chat = inside / ncov
        o.covHatRaw = chat
        o.covHat = chat if neff >= FQS_N0 else NaN
        o.covLo, o.covHi = S11.wilson(chat, neff)
    else:
        chat = NaN

    # 5. FQS (F-43; R-38)
    o.qData = 1.0 - float(bo.m01.integShareH)
    o.qReg = float(bo.m16.qReg)
    fq = S11.fqs_parts(nT / H if gt == gt else NaN, neff, chat, o.qData, o.qReg, COV_TARGET, FQS_N0, FQS_WIDTH)
    o.qCov, o.cS = fq["qCov"], fq["cs"]
    if gt == gt:
        o.qN = fq["qN"]
        o.fqs = fq["fqs"]
    return o
