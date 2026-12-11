"""sutr_volatility: SUT-R M09 Volatility Engine, M10 Volume Engine (E8) and M16 Regime Engine (E9).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 rows 09, 10, 16; §3.3 edge E-6; §4.1; §4.2 E8, E9; §6.3 WARMUP
and data quality; §6.4 rings; §20.2 R-28, R-31, R-32, R-33, R-34), apex/APEX_MATHEMATICS.md ("MATH": §0.3, F-16..F-22,
F-43), the FEATURE_REGISTRY ("REG": VOL-01..07, VLM-01..04, SES-01, TRD-01) and BUILD_PLAN S9. Independence
(VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/snapshots/ and indicators/dol_engine.pine were
not opened; no Pine output was read.

The engine calls the functions below through sutr_engine.PROVIDERS (README "sutr_volatility.py"):

    series_m09(ctx) -> {m09_occKey, m09_pctRaw, m09_psi, m09_terc, m09_gAge, m09_shock}    Phase A (no slot table)
    pre_bar_m09(ctx, es, bar) -> {m09_slotN, m09_slotM, m09_dsRatio, m09_dsX, m09_pctDs, m09_pi}
                                  Phase A of bar t from the TR table as of t-1 (edge E-6); > 1h or no template:
                                  {m09_pi} = pct_raw (R-28)
    init_m09(ctx) -> M09State;   step_m09(ctx, es, bar, bo) -> M09OutX (an M09Out)       E8
    series_m10(ctx) -> {m10_wFeed, m10_wV, m10_noVol, m10_constV, m10_zeroShr[, m10_occKey]} Phase A
    pre_bar_m10(ctx, es, bar) -> {m10_volSlotN, m10_volSlotMed, m10_rvol, m10_thin}      Phase A from the t-1 table
    init_m10(ctx) -> M10State;   step_m10(ctx, es, bar, bo) -> M10OutX (an M10Out)       E8
    init_m16(ctx) -> M16State;   step_m16(ctx, es, bar, bo) -> M16OutX (an M16Out)       E9

Imported Phase 5 references (VALIDATION_PLAN §1.1 allows it; each is verified and written from ARCH):
    refcommon        percentrank (docs na rule: na while the current value or any of the 500 previous is na),
                     round9 / cmp9 (nine-digit operator rounding, scenario switch "tv9"), shift
    ref_s9_vol       tercile, tercile_age, volume_trust (R-34 rule), w_feed, HYS_SETS (the whole-run functions whose
                     inputs do not depend on the engine schedule)
    ref_s6_sessions  slot_index (fallback when M12's Phase A series is absent), local_fields (home-zone date for the
                     occurrence key), TEMPLATES
Adapted bar by bar (bit-identical to ref_s9_vol.compute on real data; tests/test_sutr_volatility.py): slot_table (TR
mean table, volume median table), ds_ratio, the Wilder RMA of refcommon.rma, the 500-bar percentrank of dsX,
used_slot_min, the warm latch, hys_classify, shock_clock, q_reg, rvol_from_table.

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (each is an archIssue in the Phase 6 report and
in notes/volatility.md; the constant or function that selects the reading is named in brackets):

RV-1  vState numbers. M09Out.vState carries sutr_types.VState (WARMUP 0, COMPRESSED 1, NORMAL 2, EXPANDED 3: "Numbers
      are SUT-R's"); ref_s9_vol and its probe plot use -1/0/1/2 (VState = ref code + 1). The record field "vState"
      ("_p Hys-B") therefore exports SUT-R numbers; a comparison with a Pine plot must map them [VSTATE_OF_REF].
RV-2  Slot index: M12's Phase A series m12_slotIdx (ARCH §3.1 row 09 input "M12 slot"); when an assembly runs M12
      without that series (a stand-in), the same ref_s6.slot_index of the session-template input is used [_slots].
      R-28: no template or a chart above 1h -> no slot: pi = pct_raw, no tables, RVOL and THIN na.
RV-3  Occurrence key (R-32): (home-zone calendar date, slot) = datekey * 100 + slot. A DST fall-back hour that
      repeats on a 1h chart is one occurrence (one mean of both bars); a data hole of whole days starts a new
      occurrence of the same slot. One mean per occurrence (F-17 "per session"; R-33 for volume) [_occ_keys].
RV-4  Table timing (ARCH §3.3 E-6, §4.2 E8; R-32 "written from the first engine bar"): Phase A of bar t reads the
      table as of t-1; E8 of an engine bar writes it. An occurrence's mean is pushed onto its slot's 20-ring when the
      next occurrence opens on an ENGINE bar (not at the session's end), so after a data hole the last occurrence is
      pushed on the first engine bar after it; an occurrence with no valid value is not pushed [SlotTable.update].
RV-5  WARMUP (§6.3, R-32): warm_now = pi valid and min over the last 500 engine bars (current included; fewer at the
      start) of min(slotN read at Phase A, 5) >= 5 (> 1h: pi valid). The latch (`var`, "stays WARMUP until") is
      evaluated on EVERY confirmed bar, a non-engine bar with the counter held from the last engine bar; SUT-R catches
      the non-engine bars up at the next engine bar from the Phase A series m09_pi (same result: vState only changes
      at E8). The unconfirmed last bar never moves the latch (Pine `var` rollback) [_catch_up].
RV-6  Hys-B input is pi masked to na until the latch (R-32); pi na -> state and counter hold (REG VOL-03). The first
      valid masked pi starts the machine with dwell 0. M09Out.dwell is 0 while the machine is undefined [hys_step].
RV-7  M09Out.pct (record volPct, plot 16 "Vol percentile [L2]") = pi UNMASKED: pct_ds on <= 1h with a template, else
      pct_raw; na until its 500-bar window holds no na (R-32 "pi is read only once ..."), whatever WARMUP says.
RV-8  ds ratio: TR / slotM if slotN >= 5 and slotM > 0, else 1.0 (F-17; R-32 "slotM <= 0 -> ratio 1.0"); the RMA14
      and the percentrank run over EVERY chart bar (Phase A), the ratio of bars 0..12 included.
RV-9  shock (F-20): TR >= 3 A[1]; na while A[1] is na or <= 0 (MATH §0.3). shockAge = bars since the last ENGINE bar
      with a shock (the clock is E8 state), None before the first (M09Out contract). VOL-05's "INSUFFICIENT -> V check
      NOT-PASSED" is the na shock flag: exported as M09OutX.shockValid; M23 decides (sutr_signal passes None).
RV-10 Tercile g (F-19) and its age (R-32: 0 on the change bar, restarts at 0 after an na) are Phase A series over chart
      bars; M09Out.g is None while psi is na. Q_reg (F-43) = 1.0 if gAge >= ceil(H/6), else 0.8 (0.8 while na).
RV-11 wV (F-22, R-34) is a Phase A series; type strings from ctx.sym.type / ctx.sym.volumetype (REG VLM-01).
      M10Out.volDq: DEGRADED when volume is unavailable (sutr_foundation.volume_dq, RF-8: wFeed-0 type, na volume,
      Σ50 nz(volume) = 0); else WARMING while bar_index < 99 (R-34 INSUFFICIENT); else DEGRADED when wV = 0 (constant
      volume: readouts hidden, X-VOLINV "DEGRADED, not BLOCKED"); else OK (a heavy zero share halves wV and stays OK)
      [vol_dq].
RV-12 RVOL (F-22, R-33): volume / median of the slot's last <= 20 stored per-occurrence mean volumes per bar (>= 10
      and median > 0), else na; an na volume bar adds nothing to its occurrence. M10Out.thin (bool) = RVOL <= 0.3,
      False while RVOL is na (REG VLM-03 "INSUFFICIENT -> not shown"); M10OutX.thinValid says which.
RV-13 Regime label text (ARCH §3.1 row 16 "volatility · trend · abnormal", REG VOL-06): "<VState name> · <TREND |
      TRANSITION | RANGE> · abnormal". WARMUP is shown as such; the trend part is omitted while M08's trState is None
      (TRD-01 "INSUFFICIENT -> no label"); "abnormal" while shockAge < ceil(H/4) (RI-8). M08 codes 1 / 0 / -1 are
      ref_s5's trend_state codes [TREND_NAME, regime_label].
RV-14 regimeChange (REG VOL-06 "event on a change of the Hys-B state"): vState differs from vState[1] and neither is
      WARMUP (ref_s9 regimeChg; leaving WARMUP is not a change). vState changes only at E8, so vState[1] on the chart
      equals the previous engine bar's value; M16 keeps that one value (a history read, not an owned structure).
RV-15 M16Out.expanded = vState == EXPANDED (N5, "the one label-gated permission"). M10 (an ARCH input of M16) does
      not enter the label: ARCH names no volume term in it.
RV-16 Comparisons (ARCH §20.2 R-72): TradingView's nine-digit operator rounding ("tv9") is the default; scenario
      "m09_compare" / "m10_compare" = "raw" is the PineTS diagnostic. tv9 applies to the operators: the ratio guard
      slotM > 0, A/C validity, the tercile cuts, the shock test, wV and the RVOL guard / THIN cut. The built-in
      ta.percentrank compares raw doubles in both modes (R-72: built-ins compare raw; ref_s9's "tv9" also rounded
      the percentrank operands, which R-72 supersedes). The Hys-B thresholds compare raw in both modes (ref_s9
      hys_classify): pi = 100 k / 500 is an exact quotient, so an operand equal to an integer threshold is exactly
      it and the rounding cannot change a decision.
RV-17 R-31 (S9 T5 on vState: tail agreement only) is a harness gate rule; no code here.
RV-18 The engine bars (table writes, Hys steps, shock clock, the 500-engine-bar window) are M01's dataOK, which
      compares A > 0 with the nine-digit rounding in every mode (sutr_foundation RF-15); ref_s9_vol's default data_ok
      compares raw. The two differ only where 0 < A < 5e-10 (a decaying flat line, stress S02: 59 bars), where SUT-R
      writes nothing; with "m09_compare" = "tv9" the reference agrees bit for bit (tests).
"""
from __future__ import annotations

import collections
import math
import os
import sys
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P5_REF = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5_REF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402  (Phase 5 common: percentrank, round9, cmp9, shift)
import ref_s6_sessions as S6  # noqa: E402  (Phase 5 S6: slot_index, local_fields, TEMPLATES)
import ref_s9_vol as S9  # noqa: E402  (Phase 5 S9: tercile, tercile_age, volume_trust, HYS_SETS)
from sutr_foundation import volume_dq  # noqa: E402  (RF-8 volume availability, shared with M01's chip)
from sutr_sessions import template_of  # noqa: E402  (M12's session-template reading, RF-2 / R-30)
from sutr_types import (  # noqa: E402
    ATR_LEN, DQ, HYS_A, HYS_B, PCT_LEN, SHOCK_TR_ATR, SLOT_SESSIONS, SLOT_WARM_SESSIONS, BarOutputs, BarView,
    EngineState, M09Out, M10Out, M16Out, NaN, RunContext, VState,
)

__all__ = [
    "series_m09", "pre_bar_m09", "init_m09", "step_m09", "series_m10", "pre_bar_m10", "init_m10", "step_m10",
    "init_m16", "step_m16", "M09OutX", "M10OutX", "M16OutX", "M09State", "M10State", "M16State", "SlotTable",
    "WilderRma", "PctRank", "hys_step", "regime_label", "vol_dq", "VSTATE_OF_REF", "TREND_NAME",
    "SUTR_VOLATILITY_VERSION",
]

SUTR_VOLATILITY_VERSION = "1.0.0"

RMA_LEN = ATR_LEN                      # F-17 x = RMA(ratio, 14)
RVOL_SESSIONS = 20                     # F-22 / R-33 ring
RVOL_MIN_SESSIONS = 10                 # F-22: >= 10 sessions per slot
THIN_CUT = 0.3                         # F-22 THIN = RVOL <= 0.3
TERC_CUTS = (33.33, 66.67)             # F-19
VOL_WARM_BARS = 99                     # R-34
COMPARE_MODES = ("raw", "tv9")         # RV-16
HYS_OF_INPUT = {"Hys-B": HYS_B, "Hys-A": HYS_A}
#: RV-1: ref_s9_vol's state codes (-1 WARMUP, 0 C, 1 N, 2 E) -> sutr_types.VState
VSTATE_OF_REF = {-1: VState.WARMUP, 0: VState.COMPRESSED, 1: VState.NORMAL, 2: VState.EXPANDED}
#: RV-13: M08 trState codes (ref_s5 trend_state: 1 TREND, 0 TRANSITION, -1 RANGE)
TREND_NAME = {1: "TREND", 0: "TRANSITION", -1: "RANGE"}
LABEL_SEP = " · "
_REF_C, _REF_N, _REF_E = 0, 1, 2       # Hys machine codes (ref_s9_vol COMPRESSED / NORMAL / EXPANDED)


# =====================================================================================================================
# 1. Small helpers
# =====================================================================================================================
def _r9(x: float) -> float:
    return float(rc.round9(x))


def _gt(a: float, b: float, tv9: bool) -> bool:
    """Pine `a > b`: False with an na operand; tv9 = the nine-digit operator rounding (RV-16)."""
    if a != a or b != b:
        return False
    return _r9(a) > _r9(b) if tv9 else a > b


def _le(a: float, b: float, tv9: bool) -> bool:
    if a != a or b != b:
        return False
    return _r9(a) <= _r9(b) if tv9 else a <= b


def _compare_mode(ctx: RunContext, key: str) -> str:
    mode = str((ctx.scenario or {}).get(key, "tv9"))
    if mode not in COMPARE_MODES:
        raise ValueError(f"{key} must be one of {COMPARE_MODES}, got {mode!r}")
    return mode


def _tf_min(ctx: RunContext) -> int:
    if ctx.tfSec < 60 or ctx.tfSec % 60:
        raise NotImplementedError("M09/M10 slots on a seconds chart: the slot index is minute-based (MATH F-17); "
                                  "SUT-R data are >= 1m")
    return ctx.tfSec // 60


def _uses_slots(ctx: RunContext) -> bool:
    """R-28 / F-17: slot tables only on <= 1h charts with a session template."""
    return ctx.tfSec <= 3600 and template_of(ctx) is not None


def _slots(ctx: RunContext) -> np.ndarray:
    """RV-2: M12's slot index series, else the same ref_s6.slot_index (stand-in assemblies). Float, na = no slot."""
    n = ctx.n
    if not _uses_slots(ctx):
        return np.full(n, NaN)
    s = ctx.series.get("m12_slotIdx")
    if s is not None:
        return np.asarray(s, dtype=np.float64)
    return np.asarray(S6.slot_index(np.asarray(ctx.time, dtype=np.int64), _tf_min(ctx), template_of(ctx)),
                      dtype=np.float64)


def _occ_keys(ctx: RunContext, slot: np.ndarray) -> np.ndarray:
    """RV-3 / R-32: occurrence key = home-zone datekey * 100 + slot (float; na where the slot is na)."""
    occ = np.full(ctx.n, NaN)
    ok = ~np.isnan(slot)
    if not ok.any():
        return occ
    tpl = template_of(ctx)
    if tpl is None:
        raise AssertionError("slot index present without a session template (R-28)")
    f = S6.local_fields(np.asarray(ctx.time, dtype=np.int64), S6.TEMPLATES[tpl].tz)
    occ[ok] = (f["datekey"][ok] * 100 + slot[ok].astype(np.int64)).astype(np.float64)
    return occ


def _slot_series(ctx: RunContext) -> Optional[np.ndarray]:
    """The slot index the tables use (RV-2): M12's m12_slotIdx, else M09's own m09_slotIdx, else M10's."""
    for name in ("m12_slotIdx", "m09_slotIdx", "m10_slotIdx"):
        s = ctx.series.get(name)
        if s is not None:
            return s
    return None


# =====================================================================================================================
# 2. Bar-by-bar building blocks (adapted from ref_s9_vol / refcommon; bit-identical, see the tests)
# =====================================================================================================================
@dataclass
class SlotTable:
    """One slot table (ARCH §6.4: <= 48 slots x 20 sessions). TR: one mean per occurrence, read as the ring's mean
    (array.avg, sequential sum); volume: one mean volume per bar per occurrence (R-33), read as the ring's median."""
    sessions: int = SLOT_SESSIONS
    stat: str = "mean"
    rings: Dict[int, Deque[float]] = field(default_factory=dict)
    runKey: Optional[int] = None
    runSlot: int = -1
    runSum: float = 0.0
    runCnt: int = 0
    commits: int = 0
    emptyOcc: int = 0
    sameSlotNewOcc: int = 0
    updates: int = 0

    def read(self, slot: float) -> Tuple[float, float]:
        """(n, statistic) of slot j as stored now; (na, na) for an na slot, (0, na) for an empty ring."""
        if slot != slot:
            return NaN, NaN
        ring = self.rings.get(int(slot))
        if not ring:
            return 0.0, NaN
        n = len(ring)
        if self.stat == "mean":
            s = 0.0
            for v in ring:
                s += v
            return float(n), s / n
        return float(n), float(np.median(np.fromiter(ring, dtype=np.float64, count=n)))

    def update(self, slot: float, key: float, x: float) -> None:
        """E8 of an engine bar (RV-4): a new occurrence pushes the open one's mean onto its slot's ring."""
        if slot != slot:
            return
        j = int(slot)
        k = int(key)
        self.updates += 1
        if k != self.runKey:
            if self.runKey is not None:
                if self.runCnt > 0:
                    r = self.rings.get(self.runSlot)
                    if r is None:
                        r = self.rings[self.runSlot] = collections.deque(maxlen=self.sessions)
                    r.append(self.runSum / self.runCnt)
                    self.commits += 1
                else:
                    self.emptyOcc += 1
                if self.runSlot == j:
                    self.sameSlotNewOcc += 1
            self.runKey, self.runSlot, self.runSum, self.runCnt = k, j, 0.0, 0
        if x == x:
            self.runSum += x
            self.runCnt += 1


@dataclass
class WilderRma:
    """Pine ta.rma(src, n) one bar at a time (refcommon.rma, na_bar 'na'): seeded by the mean of the first n non-na
    values; then s = (1/n) x + (1 - 1/n) s; an na source gives na and leaves the state unchanged."""
    n: int = RMA_LEN
    cnt: int = 0
    acc: float = 0.0
    s: float = NaN

    def step(self, v: float) -> float:
        if v != v:
            return NaN
        n = self.n
        if self.cnt < n:
            self.acc += v
            self.cnt += 1
            if self.cnt == n:
                self.s = self.acc / n
                return self.s
            return NaN
        a = 1.0 / n
        self.s = a * v + (1.0 - a) * self.s
        return self.s


@dataclass
class PctRank:
    """Pine ta.percentrank(src, n) one bar at a time with refcommon's 'docs' na rule: na while fewer than n previous
    values exist, or the current value or any of the n previous is na; else 100 k / n, k = #{previous <= current}.
    tv9 compares round9 values (refcommon round9_compare)."""
    n: int = PCT_LEN
    tv9: bool = False
    buf: np.ndarray = field(default=None)            # type: ignore[assignment]
    pos: int = 0
    seen: int = 0
    nanCnt: int = 0

    def __post_init__(self) -> None:
        if self.buf is None:
            self.buf = np.full(self.n, NaN)

    def step(self, v: float) -> float:
        x = _r9(v) if (self.tv9 and v == v) else v
        out = NaN
        if self.seen >= self.n and x == x and self.nanCnt == 0:
            k = int(np.count_nonzero(self.buf <= x))
            out = 100.0 * k / self.n
        old = self.buf[self.pos]
        if self.seen >= self.n and old != old:
            self.nanCnt -= 1
        if x != x:
            self.nanCnt += 1
        self.buf[self.pos] = x
        self.pos = (self.pos + 1) % self.n
        self.seen += 1
        return out


def hys_step(st: int, dw: int, v: float, p: Dict[str, float]) -> Tuple[int, int]:
    """MATH F-18 one engine bar (ref_s9_vol.hys_classify): st -1 undefined / 0 C / 1 N / 2 E; v na -> hold."""
    if v != v:
        return st, dw
    if st == -1:
        return (_REF_C if v <= p["enter_lo"] else (_REF_E if v >= p["enter_hi"] else _REF_N)), 0
    if dw < p["dwell"]:
        return st, dw + 1
    new = st
    if st == _REF_N:
        if v <= p["enter_lo"]:
            new = _REF_C
        elif v >= p["enter_hi"]:
            new = _REF_E
    elif st == _REF_C:
        if v >= p["enter_hi"]:
            new = _REF_E
        elif v > p["leave_lo"]:
            new = _REF_N
    else:
        if v <= p["enter_lo"]:
            new = _REF_C
        elif v < p["leave_hi"]:
            new = _REF_N
    return (new, 0) if new != st else (st, dw + 1)


# =====================================================================================================================
# 3. M09 Volatility Engine
# =====================================================================================================================
@dataclass
class M09OutX(M09Out):
    """M09Out plus the readouts the tests, the smoke run and later consumers (M20, M25) read."""
    slotIdx: Optional[int] = None
    slotN: float = NaN                  # ring size read at Phase A (table as of t-1)
    slotM: float = NaN
    dsRatio: float = NaN
    dsX: float = NaN
    pctDs: float = NaN
    pctRaw: float = NaN
    psi: float = NaN
    gAge: Optional[int] = None
    volWarmNow: bool = False
    volWarm: bool = False
    hysState: int = -1                  # ref code of the machine (-1 undefined)
    shock: Optional[bool] = None        # None while A[1] is na or <= 0 (RV-9)
    shockValid: bool = False
    shockWin: Optional[bool] = None     # shockAge < ceil(H/4); False before the first shock; None where shock na
    vStatePrev: int = int(VState.WARMUP)
    regimeChg: bool = False


@dataclass
class M09State:
    useDs: bool = False
    tv9: bool = False
    hys: Dict[str, float] = field(default_factory=lambda: dict(HYS_B))
    H: int = 60
    table: SlotTable = field(default_factory=SlotTable)
    rma: WilderRma = field(default_factory=WilderRma)
    pct: PctRank = field(default_factory=PctRank)
    smnWin: Deque[int] = field(default_factory=lambda: collections.deque(maxlen=PCT_LEN))
    smnCnt: List[int] = field(default_factory=lambda: [0] * (SLOT_WARM_SESSIONS + 1))
    smn: float = NaN                    # min(slotN, 5) over the last 500 engine bars (RV-5), held between them
    warm: bool = False
    warmBar: Optional[int] = None
    warmOnNonEngine: bool = False
    hysSt: int = -1
    hysDw: int = 0
    lastShock: int = -1
    lastBar: int = -1                   # last bar step_m09 ran on
    vState: int = int(VState.WARMUP)
    engineBars: int = 0
    catchUpBars: int = 0
    stateChanges: int = 0


def series_m09(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Phase A (ARCH §4.1): the M09 series that do not read the slot table: occurrence key (RV-3), pct_raw = percentrank
    (A, 500) (F-16), psi = percentrank(A/C, 500) with its tercile and age (F-19, RV-10), the shock flag (F-20, RV-9)."""
    tv9 = _compare_mode(ctx, "m09_compare") == "tv9"
    cm = "tv9" if tv9 else "raw"
    a14 = np.asarray(ctx.series["atr14"], dtype=np.float64)
    tr = np.asarray(ctx.series["tr"], dtype=np.float64)
    c = np.asarray(ctx.close, dtype=np.float64)
    slot = _slots(ctx)
    out: Dict[str, np.ndarray] = {"m09_occKey": _occ_keys(ctx, slot)}
    if "m12_slotIdx" not in ctx.series:
        out["m09_slotIdx"] = slot                    # RV-2: stand-in assemblies without M12's series
    out["m09_pctRaw"] = rc.percentrank(a14, PCT_LEN, na_rule="docs", round9_compare=False)   # built-in: raw (R-72)
    with np.errstate(invalid="ignore", divide="ignore"):
        ac = np.where(S9._cmp(c, ">", 0.0, cm) & S9._cmp(a14, ">", 0.0, cm), a14 / c, np.nan)
    psi = rc.percentrank(ac, PCT_LEN, na_rule="docs", round9_compare=False)          # built-in: raw (R-72)
    terc = S9.tercile(psi, TERC_CUTS, cm)
    out["m09_psi"] = psi
    out["m09_terc"] = terc
    out["m09_gAge"] = S9.tercile_age(terc)
    a1 = rc.shift(a14, 1)
    valid = S9._cmp(a1, ">", 0.0, cm)
    hit = S9._cmp(tr, ">=", SHOCK_TR_ATR * a1, cm) & valid
    out["m09_shock"] = np.where(valid, hit.astype(np.float64), np.nan)
    return out


def init_m09(ctx: RunContext) -> M09State:
    """Pine `var` initialisation. Scenario key "m09_compare": "tv9" (default, R-72) / "raw" (RV-16). Inputs.volHysteresis
    selects Hys-B (default) or Hys-A (F-18)."""
    tv9 = _compare_mode(ctx, "m09_compare") == "tv9"
    sel = getattr(ctx.inputs, "volHysteresis", "Hys-B")
    if sel not in HYS_OF_INPUT:
        raise ValueError(f"volatility hysteresis input {sel!r}; ARCH: Hys-B / Hys-A")
    use = _uses_slots(ctx)
    if use:
        _tf_min(ctx)
    return M09State(useDs=use, tv9=tv9, hys=dict(HYS_OF_INPUT[sel]), H=int(ctx.H),
                    table=SlotTable(SLOT_SESSIONS, "mean"), rma=WilderRma(RMA_LEN), pct=PctRank(PCT_LEN, False))


def pre_bar_m09(ctx: RunContext, es: EngineState, bar: BarView) -> Dict[str, float]:
    """Phase A of bar t (edge E-6): the TR table as of t-1 -> slotN, slotM; ratio (F-17, RV-8); dsX = RMA14(ratio);
    pct_ds = percentrank(dsX, 500); pi. Runs on every bar (the RMA and percentrank are global-scope built-ins)."""
    st: M09State = es.m09
    i = bar.i
    if not st.useDs:
        return {"m09_pi": float(ctx.series["m09_pctRaw"][i])}
    slot = float(_slot_series(ctx)[i])
    n, m = st.table.read(slot)
    if n != n:
        ratio = NaN
    elif n >= SLOT_WARM_SESSIONS and _gt(m, 0.0, st.tv9):
        ratio = float(ctx.series["tr"][i]) / m
    else:
        ratio = 1.0
    x = st.rma.step(ratio)
    p = st.pct.step(x)
    return {"m09_slotN": n, "m09_slotM": m, "m09_dsRatio": ratio, "m09_dsX": x, "m09_pctDs": p, "m09_pi": p}


def _warm_now(st: M09State, pi: float) -> bool:
    if pi != pi:
        return False
    return (st.smn >= SLOT_WARM_SESSIONS) if st.useDs else True


def _catch_up(ctx: RunContext, st: M09State, i: int) -> None:
    """RV-5: the latch on the confirmed non-engine bars (lastBar, i), counter held from the last engine bar."""
    j0 = st.lastBar + 1
    if st.warm or j0 >= i:
        return
    pi = ctx.series["m09_pi"]
    conf = ctx.confirmed
    for j in range(j0, i):
        st.catchUpBars += 1
        if bool(conf[j]) and _warm_now(st, float(pi[j])):
            st.warm = True
            st.warmBar = j
            st.warmOnNonEngine = True
            return


def step_m09(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M09OutX:
    """E8 (ARCH §4.2): WARMUP counter and latch (RV-5), Hys-B on pi masked until warm (F-18, RV-6), shock clock (F-20,
    RV-9), tercile (F-19), then the TR slot-table write (RV-4)."""
    st: M09State = es.m09
    i = bar.i
    S = ctx.series
    _catch_up(ctx, st, i)
    st.lastBar = i
    st.engineBars += 1
    pi = float(S["m09_pi"][i])
    slot = NaN
    n_read = NaN
    if st.useDs:
        slot = float(_slot_series(ctx)[i])
        n_read = float(S["m09_slotN"][i])
        if n_read == n_read:                           # used_slot_min: engine bars with a slot
            v = int(min(n_read, SLOT_WARM_SESSIONS))
            if len(st.smnWin) == st.smnWin.maxlen:
                st.smnCnt[st.smnWin[0]] -= 1
            st.smnWin.append(v)
            st.smnCnt[v] += 1
            st.smn = float(next(k for k, c in enumerate(st.smnCnt) if c > 0))
    wn = _warm_now(st, pi)
    if wn and not st.warm:
        st.warm = True
        st.warmBar = i
    st.hysSt, st.hysDw = hys_step(st.hysSt, st.hysDw, pi if st.warm else NaN, st.hys)
    prev = st.vState
    vs = int(VSTATE_OF_REF[st.hysSt]) if st.warm else int(VState.WARMUP)
    st.vState = vs
    chg = vs != prev and vs != int(VState.WARMUP) and prev != int(VState.WARMUP)
    st.stateChanges += int(chg)
    sh = float(S["m09_shock"][i])
    if sh == 1.0:
        st.lastShock = i
    age = (i - st.lastShock) if st.lastShock >= 0 else None
    k4 = math.ceil(st.H / 4)
    win = None if sh != sh else (age is not None and age < k4)
    terc = float(S["m09_terc"][i])
    gage = float(S["m09_gAge"][i])
    if st.useDs:
        st.table.update(slot, float(S["m09_occKey"][i]), float(S["tr"][i]))
    g = lambda name: float(S[name][i]) if name in S else NaN  # noqa: E731
    return M09OutX(
        pct=pi, pctIsDs=st.useDs, vState=vs, dwell=st.hysDw if st.hysSt != -1 else 0,
        g=None if terc != terc else int(terc), shockAge=age,
        slotWarmMin=None if st.smn != st.smn else int(st.smn),
        slotIdx=None if slot != slot else int(slot), slotN=n_read, slotM=g("m09_slotM"), dsRatio=g("m09_dsRatio"),
        dsX=g("m09_dsX"), pctDs=g("m09_pctDs"), pctRaw=g("m09_pctRaw"), psi=g("m09_psi"),
        gAge=None if gage != gage else int(gage), volWarmNow=wn, volWarm=st.warm, hysState=st.hysSt,
        shock=None if sh != sh else bool(sh == 1.0), shockValid=sh == sh, shockWin=win, vStatePrev=prev,
        regimeChg=chg)


# =====================================================================================================================
# 4. M10 Volume Engine
# =====================================================================================================================
@dataclass
class M10OutX(M10Out):
    wFeed: float = NaN
    volSlotN: float = NaN
    volSlotMed: float = NaN
    thinValid: bool = False
    noVol: bool = False
    constV: bool = False
    zeroShr: float = NaN
    availDq: int = int(DQ.OK)           # sutr_foundation.volume_dq (RF-8), the availability part of volDq


@dataclass
class M10State:
    useSlots: bool = False
    tv9: bool = False
    table: SlotTable = field(default_factory=lambda: SlotTable(RVOL_SESSIONS, "median"))
    engineBars: int = 0


def series_m10(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Phase A: wFeed and wV (F-22 with R-34; REG VLM-01) and the occurrence key when M09's is absent."""
    cm = _compare_mode(ctx, "m10_compare")
    vt = S9.volume_trust(np.asarray(ctx.volume, dtype=np.float64), ctx.sym.type, ctx.sym.volumetype, cm, "r34")
    out = {"m10_wFeed": np.asarray(vt["wFeed"], dtype=np.float64), "m10_wV": np.asarray(vt["wV"], dtype=np.float64),
           "m10_noVol": np.asarray(vt["noVol"], dtype=np.float64),
           "m10_constV": np.asarray(vt["constV"], dtype=np.float64),
           "m10_zeroShr": np.asarray(vt["zeroShr"], dtype=np.float64)}
    if "m09_occKey" not in ctx.series:
        slot = _slots(ctx)
        out["m10_slotIdx"] = slot
        out["m10_occKey"] = _occ_keys(ctx, slot)
    return out


def init_m10(ctx: RunContext) -> M10State:
    """Pine `var` initialisation. Scenario key "m10_compare": "tv9" (default, R-72) / "raw" (RV-16)."""
    tv9 = _compare_mode(ctx, "m10_compare") == "tv9"
    use = _uses_slots(ctx)
    if use:
        _tf_min(ctx)
    return M10State(useSlots=use, tv9=tv9, table=SlotTable(RVOL_SESSIONS, "median"))


def _m10_slot(ctx: RunContext, i: int) -> Tuple[float, float]:
    """(slot, occurrence key) of bar i: M09's key when M09's series ran, else M10's own (RV-2, RV-3)."""
    S = ctx.series
    key = S.get("m09_occKey")
    if key is None:
        return float(S["m10_slotIdx"][i]), float(S["m10_occKey"][i])
    return float(_slot_series(ctx)[i]), float(key[i])


def pre_bar_m10(ctx: RunContext, es: EngineState, bar: BarView) -> Dict[str, float]:
    """Phase A of bar t (edge E-6): the volume table as of t-1 -> RVOL = volume / median (>= 10 sessions, median > 0)
    and THIN = RVOL <= 0.3 (F-22, R-33; RV-12). na without slots (R-28)."""
    st: M10State = es.m10
    if not st.useSlots:
        return {"m10_rvol": NaN, "m10_thin": NaN}
    i = bar.i
    slot, _ = _m10_slot(ctx, i)
    n, med = st.table.read(slot)
    v = float(ctx.volume[i])
    rv = v / med if (n == n and n >= RVOL_MIN_SESSIONS and _gt(med, 0.0, st.tv9)) else NaN
    thin = NaN if rv != rv else float(_le(rv, THIN_CUT, st.tv9))
    return {"m10_volSlotN": n, "m10_volSlotMed": med, "m10_rvol": rv, "m10_thin": thin}


def vol_dq(volume: np.ndarray, i: int, sym_type: str, wv: float, mode: str = "tv9") -> Tuple[DQ, DQ]:
    """RV-11: (volDq, availability dq). The float operators (volume_dq's "Σ50 = 0" and "wV > 0") read `mode`, the
    run's "m10_compare" (ARCH §20.2 R-72: "tv9" default, "raw" = the PineTS diagnostic; critic round 2: they were
    the foundation default and a raw `>`)."""
    if mode not in COMPARE_MODES:
        raise ValueError(f"vol_dq mode must be one of {COMPARE_MODES}, got {mode!r}")
    avail = volume_dq(volume, i, sym_type, mode)
    if avail == DQ.DEGRADED:
        return DQ.DEGRADED, avail
    if i < VOL_WARM_BARS:
        return DQ.WARMING, avail
    if not _gt(wv, 0.0, mode == "tv9"):
        return DQ.DEGRADED, avail
    return DQ.OK, avail


def step_m10(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M10OutX:
    """E8: the volume slot-table write (R-33: the occurrence's mean volume per bar; RV-4) and the M10 readouts."""
    st: M10State = es.m10
    i = bar.i
    S = ctx.series
    st.engineBars += 1
    v = float(ctx.volume[i])
    if st.useSlots:
        slot, key = _m10_slot(ctx, i)
        st.table.update(slot, key, v)
    wv = float(S["m10_wV"][i])
    dq, avail = vol_dq(ctx.volume, i, ctx.sym.type, wv, _compare_mode(ctx, "m10_compare"))
    rv = float(S["m10_rvol"][i])
    thin = float(S["m10_thin"][i])
    g = lambda name: float(S[name][i]) if name in S else NaN  # noqa: E731
    return M10OutX(wV=wv, rvol=rv, thin=thin == 1.0, volDq=int(dq), wFeed=float(S["m10_wFeed"][i]),
                   volSlotN=g("m10_volSlotN"), volSlotMed=g("m10_volSlotMed"), thinValid=thin == thin,
                   noVol=bool(S["m10_noVol"][i]), constV=bool(S["m10_constV"][i]), zeroShr=float(S["m10_zeroShr"][i]),
                   availDq=int(avail))


# =====================================================================================================================
# 5. M16 Regime Engine
# =====================================================================================================================
@dataclass
class M16OutX(M16Out):
    volPart: str = ""
    trendPart: str = ""
    abnormal: bool = False
    gAge: Optional[int] = None


@dataclass
class M16State:
    """RV-14: vState[1] (the previous engine bar's value; vState changes only at E8)."""
    prevVState: int = int(VState.WARMUP)
    changes: int = 0
    engineBars: int = 0


def init_m16(ctx: RunContext) -> M16State:
    return M16State()


def regime_label(vstate: int, tr_state: Optional[int], shock_age: Optional[int], H: int) -> Tuple[str, str, str, bool]:
    """RV-13: (label, volatility part, trend part, abnormal)."""
    vol = VState(int(vstate)).name
    trend = "" if tr_state is None else TREND_NAME.get(int(tr_state), "")
    abn = shock_age is not None and shock_age < math.ceil(H / 4)
    parts = [vol] + ([trend] if trend else []) + (["abnormal"] if abn else [])
    return LABEL_SEP.join(parts), vol, trend, abn


def step_m16(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M16OutX:
    """E9: the descriptive label (ARCH §3.1 row 16; REG VOL-06), the regime-change event (RV-14), Q_reg (F-43, REG
    VOL-07) and the EXPANDED permission flag (RV-15)."""
    st: Optional[M16State] = getattr(es, "m16", None)
    if st is None:
        st = M16State()
        setattr(es, "m16", st)
    m09 = bo.m09 if bo.m09 is not None else M09Out()
    m08 = bo.m08
    tr_state = getattr(m08, "trState", None) if m08 is not None else None
    vs = int(m09.vState)
    label, vol, trend, abn = regime_label(vs, tr_state, m09.shockAge, int(ctx.H))
    w = int(VState.WARMUP)
    chg = vs != st.prevVState and vs != w and st.prevVState != w
    st.prevVState = vs
    st.changes += int(chg)
    st.engineBars += 1
    ga = ctx.series.get("m09_gAge")
    gage = float(ga[bar.i]) if ga is not None else NaN
    q = 1.0 if (gage == gage and gage >= math.ceil(int(ctx.H) / 6)) else 0.8
    return M16OutX(regimeLbl=label, regimeChange=chg, qReg=q, expanded=vs == int(VState.EXPANDED), volPart=vol,
                   trendPart=trend, abnormal=abn, gAge=None if gage != gage else int(gage))
