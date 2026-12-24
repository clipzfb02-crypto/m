"""sutr_foundation: SUT-R M02 Instrument Normalisation and M01 Data Integrity (ARCH §4.2 E0).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §2, §3.1 rows 01-02, §4.1-§4.2 E0, §6.3, §11.1, §11.3, §13.1, §14
class 14, §16.6, §17.5 groups 3-5, §20.2 R-22, R-25, R-30, R-38, R-47, R-53, R-60, RT_pine P-15/P-20),
apex/APEX_MATHEMATICS.md ("MATH": §0.1-§0.3, F-01..F-07, F-22), the FEATURE_REGISTRY ("REG": NRM-01..09, DQ-01..07,
VLM-01..04, RSK-02), BUILD_PLAN S3/S17 and VALIDATION_PLAN X-VOLINV / VP-C3 (read only). Independence (VALIDATION_PLAN
§1.1): apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/snapshots/ and indicators/dol_engine.pine were not opened.

The engine calls the functions below through sutr_engine.PROVIDERS (README "sutr_foundation.py"):

    series_m02(ctx) -> {tr, atr14, atr100, atr200, atrE, lvr, uBl}        Phase A (MATH F-01..F-03)
    step_m02(ctx, es, bar, bo) -> M02Out                                  E0: binds the bar's units
    series_m01(ctx) -> {dataOK, warm, gapBar, holeBar}                    Phase A (MATH F-06, F-07; ARCH §4.2 E0)
    init_m01(ctx) -> M01StateX (an M01State)                              before bar 0
    step_m01(ctx, es, bar, bo) -> M01Out                                  E0: dq states, warm-up text, integrity ring

Imported Phase 5 references (VALIDATION_PLAN §1.1 allows it; each is verified and written from ARCH):
    ref_s3_atr     m02_series (TR = ta.tr(true), Wilder RMA seeded by the SMA of the first n non-na values, lvr and u
                   with the A > 0 and A-bar > 0 guard), gap_bar, data_ok, warm_flag (all with the nine-digit operator
                   rounding "tv9" the reference documents)
    ref_s6_sessions break_calendar + trading_time (the template's scheduled breaks, DST-exact through zoneinfo) and
                   parse_events (the R-30 event parser)
Adapted (cross-checked in tests/test_foundation.py on real NQ 1h): hole_flags (ref_s6/ref_s11 hole_flags, but with
time_close[t-1] read from the bars), cost_state (ref_s13_risk.cost_model), the integrity window (ref_s3 integ_in_h,
ref_s11 qData).

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (each is an archIssue in the Phase 6 report and
in notes/foundation.md; the constant or function that selects the reading is named in brackets):

RF-1  HOLE's previous close. R-25 measures [time_close_{t-1}, time_t); ref_s6 and ref_s11 use time_{t-1} + tf. SUT-R
      reads ctx.closeTime (the bars' closeTime, else time + tf), ARCH's literal text; the two agree on harness and
      data-lab bars (closeTime = openTime + tf) [hole_flags].
RF-2  HOLE's template is the session-template input (ARCH §17.5 group 5): "Auto" = the R-30 map (sutr_types.
      session_template), else the chosen template. The scheduled breaks are ref_s6's calendar (CME: Mon-Thu 17:00-18:00
      ET halt, Fri 17:00 -> Sun 18:00 ET weekend; FX: Fri 17:00 -> Sun 17:00 New York; EQUITY: 16:00 -> 09:30 ET
      overnight, Fri 16:00 -> Mon 09:30 weekend). Holidays and early closes are not predicted (R-60): the CME holiday
      halt nets exactly 4.0 h and a 13:00 ET equity early close 3.0 h, so neither is a HOLE; a full-day closure is.
      No template and CRYPTO: every gap > 4 h is a HOLE (REG DQ-02). Bar 0 is never a HOLE [template_of].
RF-3  integInH / integShareH window. MATH F-06 defines integInH on the bars (t - H, t]; ARCH §3.1 gives M01 a 120-bar
      ring updated at E0, which runs only on engine bars. SUT-R fills the ring with the GAP-or-HOLE flag of EVERY bar,
      catching up the non-engine bars since the last engine bar from the Phase A series, so a HOLE on a bar whose
      dataOK is false still counts (as in ref_s11's qData). integShareH = (flags in the last H bars) / H, with the
      denominator H from the start of the data (R-38) [step_m01].
RF-4  dq "price": OK on every engine bar. dataOK is the required-input check (ARCH §4.2 E0) and M01 runs only where
      it holds, so a price BLOCKED state cannot be observed at E0 (engine change request EC-2 in the notes).
RF-5  dq "volatility": WARMING while not `warm` (INSUFFICIENT -> WARMING, §6.3; chip "○ warming 412/513"), else OK.
      The volatility-slot warm-up (M09Out.slotWarmMin, E8) is not visible at E0.
RF-6  dq "costs": the ARCH §11.1 cost state of the run. MANUAL -> OK; ESTIMATED (futures preset by root, or crypto)
      -> DEGRADED (§13.1 chip example "◐ costs ESTIMATED"); INCOMPLETE -> BLOCKED (§6.3 "UNAVAILABLE costs ->
      BLOCKED"; chip "● costs unknown: enter costs"). Manual (ARCH §20.2 R-75): the four inputs default to 0
      (None is read as 0); Manual is INCOMPLETE iff the Manual c is 0 on this symbol, i.e. every input that applies
      to it is 0: spread RT, slippage and the cash fee on futures (the percent fee does not enter c there), spread
      RT, slippage and the percent fee on every other type (the cash fee is ignored there); else MANUAL. A futures
      symbol with tick value <= 0, or any symbol with mintick <= 0, stays INCOMPLETE (ref_s13 cost_model); a
      negative input raises (minval 0) [cost_state, manual_cost_zero].
RF-7  dq "events": the list is parsed once with the R-30 parser (ref_s6.parse_events: trimmed lines, collapsed
      spaces, case-insensitive tier, valid lines beyond 200 rejected). EMPTY (nothing kept) -> DEGRADED; STALE (every
      kept e < the bar's open time, R-30) -> DEGRADED (§6.3 "an UNAVAILABLE event list -> DEGRADED"; §11.3 "an empty
      or stale list ... is disclosed on every marker, alert and chip, and does not block"); else OK. Rejected lines do
      not change the state (the parse count is M14's text). With the default empty list the chip is therefore always
      present, which contradicts BUILD_PLAN S17's "chip absent on ES 5m with Manual costs"; §6.3/§11.3 are the
      governing text and the S17 check is read as run with a current list [events_dq].
RF-8  dq "volume" (not in the §6.3 list; X-VOLINV: "DEGRADED, not BLOCKED" on missing volume): DEGRADED when volume
      is UNAVAILABLE on this bar: wFeed = 0 for the symbol type (F-22: index, economic, fundamental), volume_t is na,
      or the sum of nz(volume) over the last 50 bars (those that exist) is 0; otherwise WARMING while bar_index < 99
      (F-22: "wV = 0 (INSUFFICIENT) until bar 99"); otherwise OK. Unavailability wins over warm-up (waiting does not
      cure it). F-22's constant-volume and zero-share rules shape M10's trust weight wV (M10Out.volDq), not this
      availability state [volume_dq].
RF-9  dq "feed": OK. A delayed feed is DEGRADED only in realtime and never gates (§6.3); `delayedLive` needs
      `timenow`, which the harness bars do not carry, and it is display only, so it is not computed.
RF-10 dqBlockedNow (alert class 14, "a subsystem changes to BLOCKED"): the subsystems BLOCKED on this engine bar that
      were not BLOCKED on the previous engine bar, in DQ_SUBSYSTEMS order. Before the first engine bar every subsystem
      reads OK (the chip's rest state; M01State.dqPrev starts empty), so a run whose costs are INCOMPLETE reports
      ["costs"] once, on its first engine bar [step_m01].
RF-11 warmText (N0 counter): "warming up {bar_index}/513" while not warm (warm iff bar_index >= 513, MATH F-07, so the
      counter is bar_index), "" afterwards. N0's text is composed by M23 (ARCH §20.2 R-74; sutr_signal.n0_text):
      this bar counter while bar_index < 513, else M09's slot counter "volatility slots k/5 sessions".
RF-12 stdChart: scenario["chart_is_standard"] (R-47; REG DQ-04), default True; strings "false"/"0"/"no" read False.
RF-13 Inputs.engineStart (ARCH §16.6 rung 6, "fixed-date engine start", default none; ARCH §20.2 R-78): Phase B
      only. An engine bar needs confirmed and dataOK and time >= start: series_m01 exports `afterStart` (1 from the
      first bar whose open time is >= engineStart; 1 everywhere when unset), which sutr_engine's bar loop ANDs into
      the engine-bar test (the session trackers of M12 are fed before it too, R-154). Phase A series (ATR seeds, percentiles, the bar_index
      warm-up counter, HTF requests) run from the first loaded bar; engine rings fill from the first engine bar.
RF-14 atrE (series and M02Out) goes through sutr_types.atr_e (R-53: max(A, ATR200), A while ATR200 is na); it equals
      ref_s3's "fallback" rule bit for bit (tested).
RF-15 GAP and the A > 0 guards use the nine-digit operator rounding (ref_s3 "tv9", TYPE §'float'); a comparison with
      an na operand is false, so GAP is false on bar 0 and while A[1] is na. Scenario key "m01_compare" = "tv9"
      (default, ARCH §20.2 R-72) / "raw" (the PineTS diagnostic of R-72's class (c) attribution, sutr_engine
      RAW_COMPARE). R-72 coverage (notes/r72_coverage.md): the same key also governs M01's other float operators,
      the cost state's mintick > 0 and tick value > 0 [cost_state], the Manual c = 0 test [manual_cost_zero] and
      the volume test sum_50 nz(volume) = 0 [volume_dq]. Those three helpers take `mode` (default "tv9"); M01 passes
      its key, sutr_risk (manual_cost_zero) passes "m22_compare" and sutr_volatility (volume_dq) "m10_compare"
      (critic round 2; before, both called them with the default, so a raw re-run kept tv9 at these sites).
      Input validation (minval 0) is not an operator and stays raw.
RF-16 M02's float operators are the guards A > 0 and A-bar > 0 of lvr and uBl (F-03; ref_s3 lvr_of / u_of). Scenario
      key "m02_compare" = "tv9" (default, R-72) / "raw". Before the R-72 coverage they were pinned to tv9 in both
      modes (S3_PARAMS). TR, the RMAs and atrE's max are built-ins and compare raw [m02_compare, series_m02].
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P5_REF = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5_REF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import ref_s3_atr as S3  # noqa: E402  (Phase 5 S3 reference: M02 series, GAP, dataOK, warm)
import ref_s6_sessions as S6  # noqa: E402  (Phase 5 S6 reference: break calendar, trading time, event parser)
from sutr_types import (  # noqa: E402
    ATR_GEOM_LEN, ATR_LEN, ATR_SLOW_LEN, COST_PRESET_TICKS, DQ, DQ_SUBSYSTEMS, GAP_ATR, HOLE_MS, INTEG_RING,
    WARMUP_BARS, BarOutputs, BarView, CostState, EngineState, EventListState, M01Out, M01State, M02Out, NaN,
    RunContext, SymbolInfo, asset_class, atr_e, round9, session_template,
)

SUTR_FOUNDATION_VERSION = "1.0.0"

#: Phase A series (sutr_engine.REQUIRED_SERIES)
M02_SERIES = ("tr", "atr14", "atr100", "atr200", "atrE", "lvr", "uBl")
M01_SERIES = ("dataOK", "warm", "gapBar", "holeBar")

#: ref_s3 parameters pinned to the ARCH constants of sutr_types (ATR lengths F-02, GAP F-06, atrE R-53, tv9)
S3_PARAMS = {"atr_len": ATR_LEN, "slow_len": ATR_SLOW_LEN, "floor_len": ATR_GEOM_LEN, "atrE_rule": "fallback",
             "gap_compare": "tv9"}
GAP_COMPARE = "tv9"
COMPARE_MODES = ("tv9", "raw")
_OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
        "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def m01_compare(ctx: RunContext) -> str:
    """RF-15: the operand rounding of M01's float operators: GAP, A > 0, and (R-72 coverage) the cost-state, Manual
    c = 0 and volume-sum tests (scenario "m01_compare", default tv9, R-72)."""
    v = (ctx.scenario or {}).get("m01_compare", GAP_COMPARE)
    if v not in COMPARE_MODES:
        raise ValueError(f"scenario['m01_compare'] must be one of {COMPARE_MODES}, got {v!r}")
    return str(v)


def m02_compare(ctx: RunContext) -> str:
    """RF-16: the operand rounding of M02's float operators, the A > 0 and A-bar > 0 guards of lvr and uBl (scenario
    "m02_compare", default tv9, R-72; "raw" = the PineTS diagnostic, sutr_engine RAW_COMPARE)."""
    v = (ctx.scenario or {}).get("m02_compare", GAP_COMPARE)
    if v not in COMPARE_MODES:
        raise ValueError(f"scenario['m02_compare'] must be one of {COMPARE_MODES}, got {v!r}")
    return str(v)


def _cmp(a: Any, op: str, b: Any, mode: str) -> bool:
    """A Pine operator on floats (MATH §0.3, ARCH §20.2 R-72): False when either operand is na (`!=` too); under
    "tv9" both operands are rounded to nine fractional digits first (sutr_types.round9), under "raw" not."""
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

#: the session-template input (ARCH §17.5 group 5) -> template name (sutr_engine.build_context uses the same map)
TEMPLATE_INPUT = {"CME": "CME", "FX": "FX", "crypto": "CRYPTO", "equity": "EQUITY"}
TZ_RULE = "zoneinfo"                   # ref_s6 calendar: exact DST through the IANA database

#: MATH F-22 volume availability (RF-8)
VOL_SUM_BARS = 50                      # Σ_50 nz(volume) = 0 -> no volume
VOL_WARM_BARS = 99                     # wV INSUFFICIENT until bar 99 (both windows full)
WFEED_ZERO_TYPES = ("index", "economic", "fundamental")   # wFeed = 0

#: ARCH §6.3 / §13.1 cost-state -> subsystem state (RF-6)
COST_DQ = {int(CostState.MANUAL): DQ.OK, int(CostState.ESTIMATED): DQ.DEGRADED, int(CostState.INCOMPLETE): DQ.BLOCKED}


# =====================================================================================================================
# 1. Pure helpers (shared by the Phase A series, the E0 steps and the tests)
# =====================================================================================================================


def template_of(ctx: RunContext) -> Optional[str]:
    """The session template of the run (RF-2): the input, or the R-30 map for "Auto". None = no template."""
    s = ctx.inputs.sessTemplate
    if s == "Auto":
        return session_template(ctx.sym)
    if s not in TEMPLATE_INPUT:
        raise ValueError(f"session template input {s!r}; ARCH §17.5 group 5: Auto, {', '.join(TEMPLATE_INPUT)}")
    return TEMPLATE_INPUT[s]


def hole_flags(time_ms: Any, close_ms: Any, template: Optional[str], hole_ms: int = HOLE_MS) -> np.ndarray:
    """HOLE_t (MATH F-06, REG DQ-02, ARCH §20.2 R-25 as corrected by R-60): the gap [time_close_{t-1}, time_t) minus
    its overlap with the template's scheduled breaks exceeds 4 h (strict). No template and CRYPTO: the raw gap. Bar 0
    is never a HOLE. Returns bool (RF-1, RF-2)."""
    t = np.asarray(time_ms, dtype=np.int64)
    ct = np.asarray(close_ms, dtype=np.int64)
    if t.shape != ct.shape or t.ndim != 1:
        raise ValueError("time and time_close must be 1-D arrays of one length")
    out = np.zeros(len(t), dtype=bool)
    if len(t) < 2:
        return out
    prev_close = ct[:-1]
    cur_open = t[1:]
    if template in (None, "CRYPTO"):
        gap = cur_open - prev_close
    else:
        if template not in S6.TEMPLATES:
            raise ValueError(f"unknown session template {template!r}")
        cal = S6.break_calendar(template, int(min(t[0], ct[0])), int(max(t[-1], ct[-1])), TZ_RULE)
        bs = cal.bs.to_numpy(np.int64)
        be = cal.be.to_numpy(np.int64)
        gap = S6.trading_time(cur_open, bs, be) - S6.trading_time(prev_close, bs, be)
    out[1:] = gap > int(hole_ms)
    return out


def cost_state(sym: SymbolInfo, cost_source: str, manual: Optional[Sequence[Any]] = None,
               mode: str = "tv9") -> CostState:
    """ARCH §11.1 cost state of a run (RF-6): Manual -> MANUAL; "Auto preset": futures whose root has an ARCH preset
    -> ESTIMATED, crypto -> ESTIMATED (12.5 bp), anything else INCOMPLETE ("enter costs"). mintick <= 0 (and, for
    futures, tick value <= 0) -> INCOMPLETE (ref_s13 cost_model). `manual` = the four Manual inputs (spread RT,
    slippage, cash fee, percent fee): Manual is INCOMPLETE iff its c is 0 on this symbol (ARCH §20.2 R-75,
    `manual_cost_zero`), the rule sutr_risk applies too, so the costs chip and M22's plan agree. `mode` is the
    operand rounding of the float operators mintick > 0 and tick value > 0 (RF-15, R-72)."""
    tick = float(sym.mintick) if sym.mintick is not None else NaN
    tv = float(sym.tickVal) if sym.mintick is not None and sym.pointvalue is not None else NaN
    typ = str(sym.type)
    if cost_source == "Manual":
        if manual_cost_zero(typ, manual if manual is not None else (0.0, 0.0, 0.0, 0.0), mode):
            return CostState.INCOMPLETE
        if not _cmp(tick, ">", 0.0, mode):
            return CostState.INCOMPLETE
        if typ == "futures" and not _cmp(tv, ">", 0.0, mode):
            return CostState.INCOMPLETE
        return CostState.MANUAL
    if cost_source != "Auto preset":
        raise ValueError(f"cost source {cost_source!r}; ARCH §17.5 group 3: Auto preset / Manual")
    if typ == "futures" and str(sym.root).upper() in COST_PRESET_TICKS:
        return CostState.ESTIMATED if (_cmp(tick, ">", 0.0, mode) and _cmp(tv, ">", 0.0, mode)) \
            else CostState.INCOMPLETE
    if typ == "crypto":
        return CostState.ESTIMATED
    return CostState.INCOMPLETE


def _manual_costs(inp: Any) -> Tuple[Any, Any, Any, Any]:
    """The four ARCH §17.5 group 3 Manual inputs (default 0, R-75; None is read as 0)."""
    return (inp.spreadRtTicks, inp.slipSideTicks, inp.feeSideCash, inp.pctFeeBp)


def manual_cost_zero(sym_type: str, manual: Sequence[Any], mode: str = "tv9") -> bool:
    """ARCH §20.2 R-75: True iff the Manual round-trip cost c is 0 on a symbol of this type, i.e. "nothing that
    applies to it was entered". c = (s_RT m + 2 eps m) mintick + 2 F / TV mintick on futures, or + 2 bp / 1e4 C on
    every other type, so the applicable inputs are (spread RT, slippage, cash fee) on futures and (spread RT,
    slippage, percent fee) elsewhere. None is read as 0; a negative input raises (the inputs have minval 0, input
    validation, not an operator). The "== 0" tests are float operators: `mode` "tv9" (default, R-72) / "raw"."""
    sp, sl, fee, bp = (0.0 if v is None else float(v) for v in manual)
    if min(sp, sl, fee, bp) < 0:
        raise ValueError(f"Manual cost inputs must be >= 0 (ARCH §17.5 minval 0), got {tuple(manual)}")
    used = (sp, sl, fee) if str(sym_type) == "futures" else (sp, sl, bp)
    return all(_cmp(v, "==", 0.0, mode) for v in used)


def events_dq(state: EventListState) -> DQ:
    """RF-7: an EMPTY or STALE list is UNAVAILABLE -> DEGRADED ("event risk unknown"); OK otherwise."""
    return DQ.OK if state == EventListState.OK else DQ.DEGRADED


def event_list_state(ev_max: Optional[int], bar_time: int) -> EventListState:
    """R-30: EMPTY with no kept event; STALE iff every kept e < the bar's open time; else OK."""
    if ev_max is None:
        return EventListState.EMPTY
    return EventListState.STALE if ev_max < int(bar_time) else EventListState.OK


def volume_dq(volume: np.ndarray, i: int, sym_type: str, mode: str = "tv9") -> DQ:
    """RF-8: DEGRADED when volume is unavailable on bar i (wFeed 0 type, na volume, or Σ_50 nz(volume) = 0);
    WARMING while i < 99; else OK. The "= 0" test is a float operator: `mode` "tv9" (default, R-72) / "raw"."""
    if str(sym_type).lower() in WFEED_ZERO_TYPES:
        return DQ.DEGRADED
    v = float(volume[i])
    if math.isnan(v):
        return DQ.DEGRADED
    w = np.asarray(volume[max(0, i - VOL_SUM_BARS + 1):i + 1], dtype=np.float64)
    if _cmp(float(np.sum(np.where(np.isnan(w), 0.0, w))), "==", 0.0, mode):
        return DQ.DEGRADED
    if i < VOL_WARM_BARS:
        return DQ.WARMING
    return DQ.OK


def chart_is_standard(scenario: Dict[str, Any]) -> bool:
    """RF-12: scenario["chart_is_standard"] (default True)."""
    v = (scenario or {}).get("chart_is_standard", True)
    if isinstance(v, str):
        return v.strip().lower() not in ("false", "0", "no", "off")
    return bool(v)


def warm_text(i: int, warm: bool) -> str:
    """RF-11: the N0 bar-count counter."""
    return "" if warm else f"warming up {int(i)}/{WARMUP_BARS}"


# =====================================================================================================================
# 2. M02 Instrument Normalisation
# =====================================================================================================================


def series_m02(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Phase A (ARCH §4.1; MATH F-01..F-03): TR = ta.tr(true) (bar 0: high - low), A = RMA(TR, 14) (first value bar
    13), A-bar = RMA(TR, 100) (bar 99), ATR200 (bar 199), atrE = atr_e(A, ATR200) (R-53), lvr = ln(A/A-bar) and
    uBl = sqrt(A A-bar) where A > 0 and A-bar > 0 (operators, rounded per m02_compare, RF-16). Wilder RMA seeded as
    Pine: the SMA of the first n non-na values."""
    s = S3.m02_series(ctx.high, ctx.low, ctx.close, dict(S3_PARAMS, gap_compare=m02_compare(ctx)))
    out = {k: np.asarray(s[k], dtype=np.float64) for k in M02_SERIES}
    a, f = out["atr14"], out["atr200"]
    out["atrE"] = np.array([atr_e(float(x), float(y)) for x, y in zip(a, f)], dtype=np.float64)   # RF-14
    return out


def step_m02(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M02Out:
    """E0: binds the bar's units (ARCH §3.1 row 02; BUILD_PLAN S3 interfaces). Asset class per R-22 (root sets only
    when syminfo.type == "futures"), tick value TV = mintick * pointvalue (MATH §0.2), TF group <= 15 min (F-05)."""
    sr = ctx.series
    i = bar.i
    a14 = float(sr["atr14"][i])
    return M02Out(tr=float(sr["tr"][i]), atr14=a14, atr100=float(sr["atr100"][i]),
                  atrE=atr_e(a14, float(sr["atr200"][i])), lvr=float(sr["lvr"][i]), uBl=float(sr["uBl"][i]),
                  tickVal=float(ctx.sym.tickVal), assetClass=int(asset_class(ctx.sym)),
                  tfGroupLe15=bool(ctx.tfSec <= 900))


# =====================================================================================================================
# 3. M01 Data Integrity
# =====================================================================================================================


@dataclass
class M01StateX(M01State):
    """M01State plus the run constants M01 derives once (Pine `var`): the template, the cost state, the parsed event
    list, and the last bar pushed into the integrity ring (RF-3)."""
    lastBar: int = -1
    template: Optional[str] = None
    costState: int = int(CostState.INCOMPLETE)
    events: List[Tuple[int, str]] = field(default_factory=list)
    evReport: Dict[str, Any] = field(default_factory=dict)
    evMax: Optional[int] = None
    blockedEvents: int = 0             # dqBlockedNow entries reported so far (smoke counter)
    cmp: str = GAP_COMPARE             # m01_compare of the run (RF-15): the operand rounding of M01's float operators


def series_m01(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Phase A (ARCH §4.2 E0; RT_pine P-15/P-20): dataOK (OHLC and time not na, A not na and A > 0; no warm-up),
    warm (bar_index >= 513, F-07), gapBar (abs(O - C[1]) > 4 A[1], strict, tv9), holeBar (R-25/R-60, RF-1/RF-2)."""
    if "atr14" not in ctx.series:
        raise KeyError("series_m01 needs the Phase A series 'atr14' (owner M02, SERIES_ORDER M02 before M01)")
    a = np.asarray(ctx.series["atr14"], dtype=np.float64)
    cm = m01_compare(ctx)
    return {
        "dataOK": np.asarray(S3.data_ok(ctx.open, ctx.high, ctx.low, ctx.close, ctx.time, a, True, cm), dtype=bool),
        "warm": np.asarray(S3.warm_flag(ctx.n, WARMUP_BARS), dtype=bool),
        "gapBar": np.asarray(S3.gap_bar(ctx.open, ctx.close, a, GAP_ATR, cm), dtype=bool),
        "holeBar": hole_flags(ctx.time, ctx.closeTime, template_of(ctx)),
        "afterStart": after_start(ctx.time, ctx.inputs.engineStart),           # RF-13 (R-78): Phase B gate only
    }


def after_start(time_ms: Any, start: Optional[int]) -> np.ndarray:
    """RF-13 (ARCH §20.2 R-78): 1 where time >= engineStart (every bar when unset)."""
    t = np.asarray(time_ms, dtype=np.int64)
    if start is None:
        return np.ones(len(t), dtype=bool)
    return t >= int(start)


def init_m01(ctx: RunContext) -> M01StateX:
    """Before bar 0 (Pine `var`): the template, the cost state (RF-6) and the event list parsed once (RF-7)."""
    if ctx.H > INTEG_RING:
        raise ValueError(f"H = {ctx.H} exceeds the {INTEG_RING}-bar integrity ring (ARCH §3.1 row 01)")
    events, rep = S6.parse_events(ctx.inputs.eventList or "")
    return M01StateX(template=template_of(ctx), costState=int(cost_state(ctx.sym, ctx.inputs.costSource,
                                                                          _manual_costs(ctx.inputs),
                                                                          m01_compare(ctx))),
                     events=list(events), evReport=dict(rep),
                     evMax=max(e for e, _ in events) if events else None, cmp=m01_compare(ctx))


def step_m01(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M01Out:
    """E0 (ARCH §3.1 row 01): integrity ring and integInH / integShareH (RF-3), warm and its counter text (RF-11),
    subsystem dq states (RF-4..RF-9), the subsystems that changed to BLOCKED (RF-10), stdChart (RF-12)."""
    st = es.m01
    if not isinstance(st, M01StateX):
        raise TypeError("es.m01 is not an M01StateX: init_m01 must run before step_m01 (sutr_engine.init_states)")
    i = bar.i
    if i <= st.lastBar:
        raise ValueError(f"step_m01 called for bar {i} after bar {st.lastBar}")
    gap = ctx.series["gapBar"]
    hole = ctx.series["holeBar"]
    for j in range(st.lastBar + 1, i + 1):            # RF-3: every bar, engine or not
        st.integRing.append(bool(gap[j]) or bool(hole[j]))
    st.lastBar = i
    st.engineBars += 1
    H = int(ctx.H)
    win = list(st.integRing)[-H:]
    n_flag = sum(1 for f in win if f)

    warm = bool(ctx.series["warm"][i])
    dq = {
        "price": DQ.OK,                                                          # RF-4
        "volatility": DQ.OK if warm else DQ.WARMING,                             # RF-5
        "costs": COST_DQ[int(st.costState)],                                     # RF-6
        "events": events_dq(event_list_state(st.evMax, bar.time)),               # RF-7
        "volume": volume_dq(ctx.volume, i, ctx.sym.type, st.cmp),               # RF-8 (operator mode RF-15)
        "feed": DQ.OK,                                                           # RF-9
    }
    dq = {k: int(dq[k]) for k in DQ_SUBSYSTEMS}
    prev = st.dq                                                                 # the previous engine bar's states
    blocked_now = [k for k in DQ_SUBSYSTEMS
                   if dq[k] == int(DQ.BLOCKED) and int(prev.get(k, int(DQ.OK))) != int(DQ.BLOCKED)]   # RF-10
    st.dqPrev = dict(prev)
    st.dq = dict(dq)
    st.blockedEvents += len(blocked_now)
    return M01Out(warm=warm, integInH=n_flag > 0, integShareH=n_flag / float(H), dq=dict(dq),
                  dqBlockedNow=blocked_now, warmText=warm_text(i, warm), stdChart=chart_is_standard(ctx.scenario))
