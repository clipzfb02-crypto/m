"""sutr_risk: SUT-R M22 Risk Assessment and tradeability (E13) and its read API f_crrP (ARCH §20.2 R-48).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 row 22; §4.2 E13; §11.1-§11.3; §17.5 group 3; §20.1 A-42;
§20.2 R-26, R-27, R-42, R-43, R-48, R-66), APEX_MATHEMATICS.md ("MATH": F-24, F-25, F-34, F-56 ... F-59, EX-07 ...
EX-10) and BUILD_PLAN S13, as reconciled in SPEC_RECONCILIATION (cost presets by syminfo.type and the exchange
prefix). Independence (VALIDATION_PLAN §1.1): the Pine under test, its Phase 5 snapshots and
indicators/dol_engine.pine were not opened.

Phase 5 reference: apex/APEX_TESTS/phase5/ref/ref_s13_risk.py (written from the same contract; independently
verified; R-26/R-27/R-42/R-43 applied). IMPORTED unchanged: cost_model / cost_price (presets, crypto, Manual, scenarios,
thin multiplier), is_cme_future, survival_vec (MATH F-34/F-58 f_raceH, sigma1 = 0.625), breaks_for_plan (S6 break
calendar: ahead_rule "end" = R-26, k in trading time = R-27, k <= H - 1 from the entry bar = R-66, BALANCED shift),
RUNGS / RUNG_ORDER (the ladder with R-42's rung 11), _cmp (raw / nine-digit comparisons). ADAPTED (per bar, same
operation order as its vectorised `risk_core`): the ratios, the survival-weighted gap term and the ladder. The pool
stop is SUT-R's own (ref_s13 has only surrogate pool streams); the event flags come from M14.
tests/test_sutr_risk.py cross-checks every M22 column against `risk_core` on real windows (bit-identical expected).

Per side sigma (+1 long: target above C; -1 short) at the decision bar t (ARCH §11.1-§11.3):
  stop      I = the nearest opposite-side Active pool of es.m04.lqPool (point levels; zones excluded) with
            0.5 <= b <= 8, b = sigma (C - I)/A; pools nearer than 0.5 ATR are skipped (stopSkip); none -> na.
  target    T = M17Out.bestUp / bestDn (Liq.price, the near edge of a zone), D = abs(T - C).
  cost      c (price, round trip) and its ticks from the imported cost model; thin multiplier m = Inputs.thinMult when
            M12Out.thinWin on a CME symbol (futures with a CME/CBOT/COMEX/NYMEX prefix) under the CME template.
  ratios    CRR = c/S, RR_g = D/S, RR_n = (D - c)/(S + c), BE = (1 + CRR)/(1 + D/S), drag = -CRR,
            gap_R = sum_j N(k_j) g_j (N < 0.005 dropped, <= 3 terms; g HALT 0.02, WEEKEND 0.225, OVERNIGHT 0.33),
            CRR' = CRR + gap_R, CRR'_fix = (c + S gap_R)/(1.9 A), L_real = 1 + CRR + gap_R, CMR = CMR_H = c / EM_H.
  state     the ladder (first failing rung): 1 no cost INCOMPLETE N2 -> 11 no template INCOMPLETE N2 "gap risk
            unknown: no session template" (R-42) -> 2 tier-A POOR part on the decision / entry bar POOR N4 -> 3 gate
            >= 0.10 POOR N13 -> 4 no stop INCOMPLETE N12 -> 5 no target INCOMPLETE N9 (R-43 D4) -> 6 0.05 <= gate <
            0.10 MARGINAL N14 -> 7 tier-B window MARGINAL N14 -> 8 tier-A remainder MARGINAL N4 -> 9 event in (t, t + H]
            MARGINAL N14 -> 10 CMR_H > 0.10 MARGINAL N8 -> OK. gate = CRR' (Risk-based) or CRR'_fix (Fixed contracts).

READINGS (also in notes/forecast_risk.md)
  AR-1 "Active pool" (ARCH §11.1): a Liq of es.m04.lqPool (the pool after E6 of this bar) whose state is in
       LIVE_TARGET_STATES {ACTIVE 4, APPROACHING 5, TOUCHED 6, PARTIAL 11} (CONFIRMED 3 is not yet active), whose side
       is -sigma and whose price lies beyond C on that side (b > 0). "Pool sources only; FVG zones excluded": every
       zone kind (ZONE_KINDS: FVG, OB, GAP) is excluded, point levels of every source are eligible. Parked zones
       (imPark) are not pools. Ties in b break by the key (kind, keyTk, formT).
  AR-2 Breaks: the whole-run plan list of ref_s13 breaks_for_plan's rule (S6 calendar; computed once from the bar
       times, which is causal: the calendar uses no price data), counted from Pine's time_close = ctx.closeTime
       (ARCH §20.2 R-76; sutr_sessions.break_offsets, equal to ref_s13's time + tf on data without closeTime). FAST keeps the breaks with k <= H - 1 from the entry bar
       t + 1 (= M12Out.brkK); BALANCED (entry t + 2, emission t + 1) keeps k_FAST <= H and uses k = max(0, k_FAST - 1)
       (R-43 D3), so it can list one break (k_FAST = H) that M12Out.brkK (k <= H - 1) does not carry: M22 therefore
       does not read M12's list; it checks it (`m12BrkMismatch`, FAST equality / BALANCED prefix).
  AR-3 Events (ARCH §11.3; R-47, R-85): rung 2 = M14Out.evPoor, rung 7 = M14OutX.evTierB (a tier-B window on the
       decision or t + 1 interval), rung 8 = M14Out.tierARemainder, rung 9 = M14Out.evInH; the MARGINAL reason is
       the first rung-5 item that holds, in §11.3's order 6, 7, 8, 9, 10 (S13.RUNG_ORDER). An M14Out without
       evTierB (unit fixtures) falls back to the former derivation (tierDecision == B or tierEntry1 == B, or
       evMarginal without tierARemainder and evInH), counted in `bWinDerived`.
  AR-4 Manual costs (ARCH §11.1; R-43 D2, D6): the scenario input is inactive; "Percent fee (bp)" is basis points PER
       SIDE (c adds 2 bp/1e4 C; passed to ref_s13 as pct = bp/100 percent per side; R-75 corrects R-43 D6); the
       four inputs default to 0 (None is read as 0), and Manual is INCOMPLETE ("n/a: enter costs") iff its c is 0 on
       this symbol (ARCH §20.2 R-75: every applicable input 0; the cash fee applies to futures only, the percent fee
       to every other type; sutr_foundation.manual_cost_zero, shared with M01's costs chip).
  AR-5 f_crrP(side, S, D) (R-48 as corrected by R-88): CRR' of this bar's cost and breaks for stop distance S and
       target distance D on `side`, with b = S/A and a = D/A (the placebo passes its own S = b A and D = a A; M23);
       CRR'_fix = (c + S gap)/(1.9 A) under Fixed contracts. crr_prime's D = None (tests, plan checks) reads the
       bar's plan target. na without a template (R-42), without a cost model, without
       a target (R-43 D4), or for S na / <= 0. It must be read after step_m22 of the same bar (E14 reads it).
       For the plan's own S it equals plan.crrP / crrPfix exactly (tested).
  AR-6 Non-engine bars: step_m22 is not called; the outputs are held (README "persist"). ref_s13 writes na there; the
       cross-check compares engine bars only.
  AR-7 Comparisons (bands 0.05 / 0.10, CMR_H 0.10, the N cut 0.005): raw doubles by default; scenario key
       "m22_compare" = "tv9" applies TradingView's nine-digit operator rounding (ref_s13 compare "tv9").
  AR-8 A futures symbol with a preset root but no session template (e.g. an EUREX prefix): the preset applies (A-42,
       by type and root), so the cost is ESTIMATED and CRR a readout, while R-42 makes CRR', CRR'_fix, gap_R and
       L_real na and the ladder stops at rung 11 "gap risk unknown: no session template" (gapUnknown True).
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ref_s13_risk as S13  # noqa: E402
import ref_s6_sessions as s6  # noqa: E402
import sutr_sessions as SS  # noqa: E402  (template_of: the M12 template rule with the input override, R-30)
from sutr_foundation import manual_cost_zero  # noqa: E402  (R-75: Manual INCOMPLETE iff c = 0, shared with M01)
from sutr_types import (  # noqa: E402
    BREAK_G_R, CMR_H_MAX, CRR_OK, CRR_POOR, FIXED_STOP_ATR, LIVE_TARGET_STATES, MAX_BREAK_TERMS, STOP_B_MAX,
    STOP_B_MIN, SURVIVAL_DROP, ZONE_KINDS, BarOutputs, BarView, CostState, EngineState, EventTier, Liq, M22Out, Mode,
    NaN, RunContext, SidePlan, TradeState,
)

__all__ = ["init_m22", "step_m22", "f_crrP", "crr_prime", "M22State", "M22OutX", "SidePlanX", "symbol_info_dict",
           "cost_params", "pick_stop", "G_BY_TYPE", "SIZING_FIXED"]

SIZING_FIXED = "Fixed contracts"
COMPARE_MODES = ("raw", "tv9")
G_BY_TYPE = {s6.BRK_HALT: BREAK_G_R["daily_halt"], s6.BRK_WEEKEND: BREAK_G_R["weekend_holiday"],
             s6.BRK_OVERNIGHT: BREAK_G_R["rth_overnight"]}
TYPE_NAME = {s6.BRK_HALT: "daily_halt", s6.BRK_WEEKEND: "weekend_holiday", s6.BRK_OVERNIGHT: "rth_overnight"}
COST_SOURCE = {"Auto preset": "preset", "Manual": "manual"}


# =====================================================================================================================
# Outputs and state
# =====================================================================================================================
@dataclass
class SidePlanX(SidePlan):
    T: float = NaN                    # target price T_sigma (M17)
    a: float = NaN                    # D / A [ATR]
    stopSkip: bool = False            # a nearer opposite pool inside 0.5 ATR was skipped (tooltip, ARCH §11.1)
    nTerms: int = 0                   # break terms kept in gap_R
    brkN: List[float] = field(default_factory=list)   # N(k_j) of the listed breaks (na terms kept as nan)
    survNeed: bool = False            # R-43 D7: the survival inputs exist (stop, target, template)
    tradeRung: int = 0                # ref_s13 rung (0 OK)
    tradeN: int = 0                   # the ARCH reason number N (0 when OK)
    tradeBits: int = 0                # every failing rung, bit (rung - 1)
    tradeCode: int = 0                # 100 * tradeState + N


@dataclass
class M22OutX(M22Out):
    cTicks: float = NaN               # cost in ticks
    thin: bool = False                # thin multiplier applied on this bar
    template: Optional[str] = None    # the session template in force (None: gap risk unknown)
    brkK: List[int] = field(default_factory=list)     # the plan's breaks (mode-specific, AR-2)
    brkType: List[str] = field(default_factory=list)
    brkCount: Optional[int] = None    # breaks in the plan horizon (None: no template)
    evPoor: bool = False              # rung inputs read from M14 (AR-3)
    evTierB: bool = False
    evARest: bool = False
    evInH: bool = False


@dataclass
class _BarCache:
    bar: int
    C: float
    A: float
    c: float
    ks: List[float]
    gs: List[float]
    D: Dict[int, float]


@dataclass
class M22State:
    info: Dict[str, Any] = field(default_factory=dict)       # syminfo fields ref_s13 reads
    params: Dict[str, Any] = field(default_factory=dict)     # ref_s13 parameter set of this run
    model: Any = None                                        # ref_s13 CostModel
    tpl: Optional[str] = None
    mode: str = "BALANCED"
    fixed: bool = False
    compare: str = "raw"
    thinMult: float = 1.5
    brk: Optional[Dict[str, np.ndarray]] = None              # AR-2, bound at the first step
    last: Optional[_BarCache] = None                         # for f_crrP (same bar only)
    lastBar: int = -1
    counts: Dict[str, int] = field(default_factory=lambda: {
        "engineBars": 0, "stops": 0, "stopSkips": 0, "noStop": 0, "noTarget": 0, "thinBars": 0, "breakBars": 0,
        "termsKept": 0, "termsCut": 0, "survCalls": 0, "m12BrkMismatch": 0, "m12TplMismatch": 0, "crrPCalls": 0,
        "bWinDerived": 0, "INCOMPLETE": 0, "POOR": 0, "MARGINAL": 0, "OK": 0})


# =====================================================================================================================
# Set-up helpers
# =====================================================================================================================
def symbol_info_dict(sym: Any) -> Dict[str, Any]:
    """The syminfo fields ref_s13's cost model reads, from a sutr_types SymbolInfo."""
    return {"prefix": sym.prefix, "root": sym.root, "ticker": sym.ticker, "tickerid": sym.tickerid, "type": sym.type,
            "mintick": sym.mintick, "pointvalue": sym.pointvalue, "timezone": sym.timezone, "session": sym.session}


def cost_params(ctx: RunContext) -> Tuple[Dict[str, Any], bool]:
    """ref_s13 parameters from the ARCH §17.5 group 3 inputs; second value True when Manual's c is 0 (R-75, AR-4)."""
    inp = ctx.inputs
    if inp.costSource not in COST_SOURCE:
        raise ValueError(f"cost source {inp.costSource!r}; ARCH §17.5 group 3: Auto preset / Manual")
    vals = (inp.spreadRtTicks, inp.slipSideTicks, inp.feeSideCash, inp.pctFeeBp)
    unset = manual_cost_zero(ctx.sym.type, vals, _compare_mode(ctx))   # R-72: the "== 0" tests read m22_compare
    sp, sl, fee, bp = (0.0 if v is None else float(v) for v in vals)
    p = {"cost_source": COST_SOURCE[inp.costSource], "scenario": str(inp.costScenario).upper(),
         "manual": {"spread": sp, "slip": sl, "fee": fee, "pct": bp / 100.0}, "manual_pct_rule": "per_side",
         "manual_scenario": "ignore", "preset_form": "components", "thin_mult": float(inp.thinMult), "H": int(ctx.H),
         "mode": "FAST" if int(ctx.mode) == int(Mode.FAST) else "BALANCED",
         "sizing": "fixed" if inp.sizing == SIZING_FIXED else "risk"}
    if inp.sizing not in ("Risk-based", SIZING_FIXED):
        raise ValueError(f"sizing basis {inp.sizing!r}; ARCH §17.5 group 1: Risk-based / Fixed contracts")
    return p, unset and p["cost_source"] == "manual"


def _compare_mode(ctx: RunContext) -> str:
    mode = str((ctx.scenario or {}).get("m22_compare", "tv9"))
    if mode not in COMPARE_MODES:
        raise ValueError(f"m22_compare must be one of {COMPARE_MODES}, got {mode!r}")
    return mode


def _tf_min(ctx: RunContext) -> int:
    if ctx.tfSec < 60 or ctx.tfSec % 60:
        raise NotImplementedError("M22 break offsets on a seconds chart: the S6 break calendar is minute-based; "
                                  "SUT-R data are >= 1m")
    return ctx.tfSec // 60


def _cmp(a: float, op: str, b: float, mode: str) -> bool:
    if mode == "tv9":
        return bool(S13._cmp(np.array([a]), op, b, "tv9")[0])
    if a != a or b != b:
        return False
    return {">=": a >= b, ">": a > b, "<": a < b, "<=": a <= b}[op]


def _div(a: float, b: float) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        return float(np.float64(a) / np.float64(b))


def pick_stop(pool: List[Liq], side: int, C: float, A: float, mode: str = "tv9") -> Tuple[Optional[Liq], float, bool]:
    """AR-1 structural stop for `side` (+1 long: a pool below C): (Liq or None, b, skipped). Pools nearer than 0.5 ATR
    are skipped; the first at b >= 0.5 is accepted iff b <= 8 (ARCH §11.1). The float operators (A > 0, b > 0, the
    band b < 0.5 / b >= 0.5 / b <= 8) read `mode`, the run's "m22_compare" (ARCH §20.2 R-72: "tv9" default, "raw" =
    the PineTS diagnostic; critic round 2: they were raw). The nearest-first order is a sort, not an operator."""
    if mode not in COMPARE_MODES:
        raise ValueError(f"pick_stop mode must be one of {COMPARE_MODES}, got {mode!r}")
    if not _cmp(A, ">", 0.0, mode) or C != C:
        return None, NaN, False
    cand = []
    for x in pool:
        if x.side != -side or int(x.st) not in LIVE_TARGET_STATES or x.kind in ZONE_KINDS:
            continue
        d = (x.price - C) * (-side) / A
        if _cmp(d, ">", 0.0, mode):
            cand.append((d, x.key(), x))
    cand.sort(key=lambda r: (r[0], r[1]))
    skipped = any(_cmp(d, "<", STOP_B_MIN, mode) for d, _, _ in cand)
    for d, _, x in cand:
        if _cmp(d, ">=", STOP_B_MIN, mode):
            return (x, d, skipped) if _cmp(d, "<=", STOP_B_MAX, mode) else (None, NaN, skipped)
    return None, NaN, skipped


# =====================================================================================================================
# Engine
# =====================================================================================================================
def init_m22(ctx: RunContext) -> M22State:
    """Pine `var` initialisation: the cost model (presets by syminfo.type and root, crypto, Manual; A-42), the session
    template (R-30, with the input override) and the run's ladder settings."""
    p, unset = cost_params(ctx)
    info = symbol_info_dict(ctx.sym)
    if unset:
        model = S13.CostModel(S13.COST_INCOMPLETE, "none", source="manual", note="Manual c = 0: enter costs (R-75)")
    else:
        model = S13.cost_model(info, p)
    return M22State(info=info, params=S13._params(p), model=model, tpl=SS.template_of(ctx), mode=p["mode"],
                    fixed=p["sizing"] == "fixed", compare=_compare_mode(ctx), thinMult=float(p["thin_mult"]))


def _bind(ctx: RunContext, st: M22State) -> None:
    st.brk = breaks_for_plan(ctx.time, ctx.closeTime, _tf_min(ctx), int(ctx.H), st.tpl, st.mode)


def breaks_for_plan(t_ms: Any, tc_ms: Any, tf_min: int, H: int, template: Optional[str], mode: str
                    ) -> Dict[str, np.ndarray]:
    """ref_s13.breaks_for_plan with Pine's time_close (R-76): FAST = the breaks k <= H - 1 from the decision bar's
    time_close; BALANCED = the list for H + 1 with k = max(0, k - 1) (R-43 D3). No template: all na (R-42)."""
    md = str(mode).upper()
    if md not in ("FAST", "BALANCED"):
        raise ValueError("mode must be FAST or BALANCED")
    shift_ = int(md == "BALANCED")
    r = SS.break_offsets(t_ms, tc_ms, int(tf_min), int(H) + shift_, template, max_list=3)
    out = {"brkN": np.asarray(r["brkN"], dtype=np.float64)}
    for j in (1, 2, 3):
        k = np.asarray(r[f"brkK{j}"], dtype=np.float64)
        out[f"brkK{j}"] = np.where(np.isnan(k), np.nan, np.maximum(0.0, k - shift_))
        out[f"brkT{j}"] = np.asarray(r[f"brkT{j}"], dtype=np.float64)
    return out


def _survival(a: float, b: float, ks: List[float]) -> List[float]:
    if not ks:
        return []
    return [float(v) for v in S13.survival_vec(a, b, np.asarray(ks, dtype=np.float64))]


def _gap(st: M22State, a: float, b: float, ks: List[float], gs: List[float]) -> Tuple[float, int, List[float]]:
    """sum_j N(k_j) g_j over the listed breaks, terms with N < 0.005 dropped (ref_s13 risk_core order)."""
    Ns = _survival(a, b, ks)
    st.counts["survCalls"] += int(bool(ks))
    gap, n = 0.0, 0
    for Nj, gj in zip(Ns[:MAX_BREAK_TERMS], gs):
        if Nj == Nj and not _cmp(Nj, "<", SURVIVAL_DROP, st.compare):
            gap = gap + Nj * gj
            n += 1
    return gap, n, Ns


def step_m22(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M22OutX:
    """E13 (ARCH §4.2, §11): stop per side, cost, CRR, CRR', CRR'_fix, CMR_H, RR, BE, drag, gap_R, L_real, tradeState."""
    st = getattr(es, "m22", None)
    if st is None:
        st = init_m22(ctx)
        setattr(es, "m22", st)
    if not isinstance(st, M22State):
        raise TypeError("es.m22 must come from sutr_risk.init_m22")
    for slot in ("m02", "m12", "m14", "m17", "m20"):
        if getattr(bo, slot) is None:
            raise RuntimeError(f"M22 step_m22 at bar {bar.i} needs this bar's {slot} output (ARCH §3.1 row 22)")
    if getattr(es, "m04", None) is None:
        raise RuntimeError("M22 needs M04's pool (es.m04.lqPool after E6)")
    if st.brk is None:
        _bind(ctx, st)
    i = bar.i
    if i <= st.lastBar:
        raise ValueError(f"step_m22 called for bar {i} after bar {st.lastBar}")
    st.lastBar = i
    cnt, mode, model = st.counts, st.compare, st.model
    cnt["engineBars"] += 1
    C, A = bar.close, float(bo.m02.atr14)
    emh = float(bo.m20.EM_H)
    m12, m14, m17 = bo.m12, bo.m14, bo.m17
    m12tpl = getattr(m12, "sessTpl", st.tpl)
    cnt["m12TplMismatch"] += int(m12tpl != st.tpl)

    # cost (ARCH §11.1; F-24, F-56)
    thin = bool(model.thin_on and st.tpl == "CME" and bool(m12.thinWin))
    cnt["thinBars"] += int(thin)
    cp, ctk = S13.cost_price(model, np.array([C]), np.array([thin]), st.thinMult)
    c, cticks = float(cp[0]), float(ctk[0])
    cmr = _div(c, emh)
    gap_known = st.tpl is not None

    # breaks of the plan (AR-2; R-26, R-27, R-66)
    brk = st.brk
    ks: List[float] = []
    gs: List[float] = []
    tys: List[int] = []
    for j in (1, 2, 3)[:MAX_BREAK_TERMS]:
        k = float(brk[f"brkK{j}"][i])
        if k != k:
            continue
        ty = int(brk[f"brkT{j}"][i])
        ks.append(k)
        tys.append(ty)
        gs.append(G_BY_TYPE[ty])
    cnt["breakBars"] += int(bool(ks))
    m12k = [int(x) for x in m12.brkK]
    mine = [int(x) for x in ks]
    if st.mode == "FAST":
        cnt["m12BrkMismatch"] += int(gap_known and m12k != mine)
    else:
        cnt["m12BrkMismatch"] += int(gap_known and [max(0, k - 1) for k in m12k] != mine[:len(m12k)])

    # events (ARCH §11.3; R-47; AR-3)
    a_poor = bool(m14.evPoor)
    a_rest = bool(m14.tierARemainder)
    in_h = bool(m14.evInH)
    b_x = getattr(m14, "evTierB", None)
    if b_x is not None:                               # R-85: M14OutX exports the tier-B flag
        b_win = bool(b_x)
    else:                                             # a plain M14Out (unit fixtures): the former derivation
        b_win = int(m14.tierDecision) == int(EventTier.B) or int(m14.tierEntry1) == int(EventTier.B)
        if not b_win and bool(m14.evMarginal) and not a_rest and not in_h:
            b_win = True
        cnt["bWinDerived"] += 1

    out = M22OutX(cmrH=cmr, gapUnknown=not gap_known, cTicks=cticks, thin=thin, template=st.tpl, brkK=mine,
                  brkType=[TYPE_NAME[x] for x in tys],
                  brkCount=None if not gap_known else int(np.nan_to_num(brk["brkN"][i])),
                  evPoor=a_poor, evTierB=b_win, evARest=a_rest, evInH=in_h)
    D_side: Dict[int, float] = {}
    for side in (1, -1):
        tgt = m17.bestUp if side == 1 else m17.bestDn
        Tp = NaN if tgt is None else float(tgt.price)
        x, _b, skipped = pick_stop(es.m04.lqPool, side, C, A, _compare_mode(ctx))
        I = NaN if x is None else float(x.price)
        has_t, has_i = Tp == Tp, I == I
        cnt["stops"] += int(has_i)
        cnt["stopSkips"] += int(skipped)
        cnt["noStop"] += int(not has_i)
        cnt["noTarget"] += int(not has_t)
        S = abs(C - I)
        D = abs(Tp - C)
        a, b = _div(D, A), _div(S, A)
        crr = _div(c, S)
        rrG = _div(D, S)
        rrN = _div(D - c, S + c)
        be = _div(1.0 + crr, 1.0 + _div(D, S))
        gap, nterms, Ns = _gap(st, a, b, ks, gs)
        cnt["termsKept"] += nterms
        cnt["termsCut"] += sum(1 for v in Ns if v == v) - nterms
        if not (has_t and has_i):                     # R-43 D4 (no_target "na"); no stop: na
            gap = NaN
        if gap_known:
            crrP = crr + gap
            crrPfix = _div(c + S * gap, FIXED_STOP_ATR * A)
            lReal = 1.0 + crr + gap
        else:                                         # R-42 (D5): gap risk unknown
            gap = crrP = crrPfix = lReal = NaN
        gate = crrPfix if st.fixed else crrP
        cond = {
            1: model.state == S13.COST_INCOMPLETE,
            11: not gap_known,
            2: a_poor,
            3: _cmp(gate, ">=", CRR_POOR, mode),
            4: not has_i,
            5: not has_t,
            6: _cmp(gate, ">=", CRR_OK, mode) and _cmp(gate, "<", CRR_POOR, mode),
            7: b_win,
            8: a_rest,
            9: in_h,
            10: _cmp(cmr, ">", CMR_H_MAX, mode),
        }
        rung, bits = 0, 0
        for r in S13.RUNG_ORDER:
            bits |= int(cond[r]) << (r - 1)
            if rung == 0 and cond[r]:
                rung = r
        state, nreason, text = S13.RUNGS[rung]
        if not has_t:
            a = rrG = rrN = be = NaN
        pl = SidePlanX(side=side, stop=I, stopKey=None if x is None else x.key(), b=b, S=S, D=D, c=c,
                       costState=int(model.state), crr=crr, crrP=crrP, crrPfix=crrPfix, gapR=gap, cmr=cmr, rrG=rrG,
                       rrN=rrN, be=be, drag=-crr, lReal=lReal, tradeState=int(state),
                       tradeReason="" if rung == 0 else text, T=Tp, a=a, stopSkip=bool(skipped), nTerms=nterms,
                       brkN=Ns, survNeed=bool(has_i and has_t and gap_known), tradeRung=rung, tradeN=int(nreason),
                       tradeBits=bits, tradeCode=100 * int(state) + int(nreason))
        cnt[TradeState(int(state)).name] += 1
        out.plan[side] = pl
        D_side[side] = D
    st.last = _BarCache(bar=i, C=C, A=A, c=c, ks=ks, gs=gs, D=D_side)
    return out


# =====================================================================================================================
# Read API (ARCH §20.2 R-48)
# =====================================================================================================================
def crr_prime(st: M22State, side: int, S: float, D: Optional[float] = None) -> float:
    """CRR' (CRR'_fix under Fixed contracts) of the cached bar's cost and breaks for stop distance S on `side`; the
    target distance D defaults to the bar's plan target (AR-5)."""
    cb = st.last
    if cb is None:
        raise RuntimeError("f_crrP read before any step_m22")
    st.counts["crrPCalls"] += 1
    if st.tpl is None:
        return NaN                                    # R-42
    Dv = cb.D.get(int(side), NaN) if D is None else float(D)
    S = float(S)
    if not (S > 0) or Dv != Dv or not (cb.A > 0):
        return NaN
    a, b = _div(Dv, cb.A), _div(S, cb.A)
    gap, _, _ = _gap(st, a, b, cb.ks, cb.gs)
    if st.fixed:
        return _div(cb.c + S * gap, FIXED_STOP_ATR * cb.A)
    return _div(cb.c, S) + gap


def f_crrP(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs, side: int, S: float, D: float) -> float:
    """R-48 / R-88 read API (M23 placebo permission, E14): CRR' of this bar's cost and breaks for stop distance S and
    target distance D on `side` (CRR'_fix under fixed-contract sizing), the value ARCH §11.3 compares with 0.05
    (AR-5). D na gives na (a placebo always passes a finite D)."""
    st = getattr(es, "m22", None)
    if not isinstance(st, M22State):
        raise TypeError("es.m22 must come from sutr_risk.init_m22")
    if st.last is None or st.last.bar != bar.i:
        raise RuntimeError(f"f_crrP at bar {bar.i} read before step_m22 of that bar (E13 runs before E14)")
    if int(side) not in (1, -1):
        raise ValueError("side must be +1 or -1")
    if D is None:
        raise TypeError("f_crrP needs the target distance D (ARCH §20.2 R-88)")
    return crr_prime(st, int(side), S, float(D))
