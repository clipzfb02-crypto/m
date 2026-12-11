"""sutr_structure: SUT-R M03 Market Structure (E4), M08 Trend Engine (E8) and M18 Directional Engine (E11).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §2 principles 3/6/9, §3.1 rows 03/08/18, §3.2-§3.3, §4.1-§4.2 E4/E8/
E10/E11, §6.2, §8.5, §15 rule 5, §17.2, §17.4, §20.2 R-7, R-10, R-47, R-54, R-58), apex/APEX_MATHEMATICS.md ("MATH":
§0.3, F-02, F-08, F-09, F-21, F-26, F-27), the FEATURE_REGISTRY ("REG": STR-01..08, TRD-01, HTF-01, HTF-03),
BUILD_PLAN S5 and the DOL spec T6 / §3.5 (range edges). Independence (VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine,
apex/APEX_TESTS/phase5/snapshots/ and indicators/dol_engine.pine were not opened.

The engine calls the functions below through sutr_engine.PROVIDERS (README "sutr_structure.py"):

    series_m03(ctx) -> {m03_pvH3, m03_pvL3, m03_pvH5, m03_pvL5 (+ ...Bar), m03_lo6, m03_hi6, m03_nr7, m03_onNR,
                        m03_hh10, m03_ll10}                                Phase A (MATH F-08; E7 S15)
    init_m03(ctx) -> M03State                                              before bar 0
    step_m03(ctx, es, bar, bo) -> M03OutX (an M03Out)                      E4
    series_m08(ctx) -> {m08_er20, m08_erPct}                               Phase A (MATH F-21)
    init_m08(ctx) -> M08State                                              before bar 0
    step_m08(ctx, es, bar, bo) -> M08OutX (an M08Out)                      E8
    step_m18(ctx, es, bar, bo) -> M18OutX (an M18Out)                      E11 (stateless)

Imported Phase 5 references (VALIDATION_PLAN §1.1 allows it; each is written from ARCH and verified in Phase 5):
    ref_s5_structure  pivots_f08 (F-08 leftmost wins, stamped at i + p), nr7_box's global nr7 / onNR series, er20,
                      _r9 / cmp_array (the nine-digit operator rounding "tv9")
    refcommon         percentrank (ta.percentrank, docs na rule), round9
Adapted bar by bar (the engine-state parts of ref_s5_structure.compute: the internal machine I(3), the ARCH C-16
swing machine S(5), failed breaks, MSS, EQ marks, the NR7 box and the F-21 hysteresis), cross-checked against
ref_s5_structure.compute in tests/test_structure.py on real NQ 1h and ES 5m windows (bit-identical).

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (each is an archIssue in the Phase 6 report and
in notes/structure.md; the constant or function that selects the reading is named in brackets):

RS-1  Engine bars. Pivots are global series (ARCH §4.1); every machine, reason code, mark and the box are engine
      state and move only on `confirmed and dataOK` bars (§2 principle 3). A pivot whose confirmation bar is not an
      engine bar is never registered and never emitted (Pine: the registration sits inside the engine block) [step_m03].
RS-2  FIX protected extreme (C-16; MATH F-09). ARCH: P_L = min low over [bar(R^H), t]. SUT-R keeps, per registered
      swing, a running min low / max high seeded at registration with ta.lowest(low, p + 1) / ta.highest(high, p + 1)
      (pivot bar .. confirmation bar) and updated on every engine bar before the break test (BUILD_PLAN "Pine
      reality": no history read beyond 500 bars; ref_s5 card §2.2 twin). Each engine bar contributes R-56's window,
      the max high / min low over the bars since the last engine bar, this bar included, na skipped (ARCH §20.2
      R-79; at most WINDOW_MAX_BACK = 500 bars back), so skipped bars inside the span count; an na seed stays na
      [_Cand, _skip_window]. With every bar an engine bar this is ARCH's span min.
RS-3  Visibility "prev" (R-54): pivots confirmed at t register AFTER bar t's break tests, MSS raids and fire tests,
      so they act from t + 1. M03Out.pivots order inside a bar: p = 5 high, p = 5 low, p = 3 high, p = 3 low (DOL §3.5
      does not fix it; the M04 stand-in of tests/smoke_liquidity.py uses the same order) [step_m03].
RS-4  M03Out.bos / choch come from the swing machine S(5), whose state is sStr: bos = +1/-1 at an INIT (first) or
      BOS break, choch = +1/-1 at a CHoCH. The internal machine I(3) (BUILD_PLAN S5 brkI3) is the extra brkI3 [M03OutX].
RS-5  Failed-break reason code (F-09, REG STR-04): from the I(3) breaks (ref_s5 "fb"), strict re-close (a close at the
      level is not a failure, KB04 "through"); the S(5) variant is the extra fbS5 and sets no rcBits. Every window
      (fb 5, MSS 8, box hysteresis 7, box life 100) is a bar_index difference checked on engine bars (ref_s5; R-7's
      "engine closes" wording is M06's lifecycle, not M03's) [FB_WINDOW, MSS_WINDOW].
RS-6  rcBits numbering (SUT-R's, README AI-R2; DOL §12.3 defines none for M03): RCB_FB_UP 1 (an up break failed),
      RCB_FB_DN 2, RCB_MSS_BULL 4, RCB_MSS_BEAR 8, RCB_EQH 16, RCB_EQL 32.
RS-7  MSS (F-09; R-54 "MSS raid pools against registered swings"; R-58): the raid pool holds registered, unswept
      swing (p = 5) prices (nine-digit operands); a raid sweeps every pooled price it exceeds and arms with the latest
      registered internal (p = 3) swing of the other side; fire at the first engine bar in [s, s + 8] with a strict
      close through it; once; a new raid re-arms. UNSW_CAP = 1,000 per side: ARCH does not say which entry leaves a
      full pool; SUT-R evicts the oldest (never reached on the test data: max 557 on BTC 1h full) [UNSW_CAP].
RS-8  Range edges (E7 S15, REG STR-07, DOL T6 "the freeze bar, if the box has not broken"): rangeFreeze is emitted on
      the bar where the extending box freezes (the first non-breaking engine bar after the start without onNR) and
      only if the box is still active at the end of that bar (a freeze on the expiry bar emits nothing). Edges are the
      raw box prices; formT = time[t0 - 9], the start of the 10-bar window the box was born from (DOL §3.5) [_box].
RS-9  Comparison operands: "tv9" (nine-digit rounding, MATH §0.3 / ref_s5 default; on tick-grid data identical to raw
      for pivots and machines; the NR7 range test is the one tie-sensitive comparison, ref_s5 card). scenario
      ["m03_compare"] = "raw" selects raw operands [compare_mode].
RS-10 ARCH row 03 lists "M13 tuples" as an M03 input; the HTF row states s_k are M13's own outputs (REG HTF-01) and
      M18 reads them from bo.m13, so M03 reads no M13 value.
RS-11 M08 (F-21, REG TRD-01): ER20 = |C - C[20]| / sum_20 |dC| (0 when the sum is 0); erPct = ta.percentrank(ER, 500)
      with the docs na rule (na until bar 520); hysteresis on engine bars, strict entry (> 70 / < 30), dwell 5; an
      na erPct holds. trState is None (int na, "INSUFFICIENT -> no label") before the first valid erPct.
RS-12 M18 structure state = M03's S(5) sStr (ARCH row 18 "structure state, not a forecast"; inputs M03, M13, M17).
RS-13 A_c (F-27, R-47) is the RAW consensus sum q_k s_k / sum q_k over the rows (HTF, STF, EXE); the marker side s is
      applied by the consumer (M18OutX.f_Ac(side) = s * A_c; M23 reads the raw value, AI-S3). na when sum q_k = 0.
RS-14 n_eff,rows (F-27): priors (top-mid, mid-chart, top-chart) map to the row pairs (HTF, STF), (STF, EXE), (HTF, EXE)
      (EXE stands for the chart row of E11 §5.4). Keyed by the rung of the rows after auto-fit (R-54, §17.2): the
      Scalping values only for rows 1H / 15m / 5m, the Day values otherwise (Custom included). The rows come from
      bo.m13 (htfTf/stfTf/exeTf or rung, sutr_htf's M13OutX), else the Phase A series m13_rung; when neither exists
      M18OutX.nEff raises NotImplementedError naming the interface gap (engine change request EC-1) [_rows_of].
RS-15 First-touch tilt (ARCH row 18, K3; MATH silent): tiltUp = ftUp / (ftUp + ftDn) from bo.m17.geom (the
      probability that the up target is touched first, given one of them is). na when geom is None (Display not
      Detailed/Debug, ARCH §4.2 E10) or the sum is not > 0 [tilt_up].
RS-16 EQ marks (F-09, E7 S4, R-54 EQ_ATR = 0.10): at the confirmation of a swing (p = 5) on an engine bar, against the
      previously registered swing of the same side: |x - x_prev| <= 0.10 * A_t (A_t = bo.m02.atr14, F-02; both sides
      of the test nine-digit rounded) -> EQH/EQL, else HH/LH (HL/LL). The previous swing moves on even when A_t is na.
RS-17 Box start window: [min low, max high] of bars t-9..t (ta.lowest/ta.highest(10)); an na inside the window gives an
      na edge, as ref_s5 (never on chart data with dataOK bars) [series_m03 m03_hh10 / m03_ll10].
RS-18 R-72 coverage, M08 (notes/r72_coverage.md): the float operators are ER20's "0 when the sum is 0" guard (den > 0)
      and the eight hysteresis thresholds of F-21 (first valid < 30 / > 70; TRANSITION < 30 / > 70; RANGE > 70 /
      > 40; TREND < 30 / < 60). Scenario key "m08_compare" = "tv9" (default, ARCH §20.2 R-72) / "raw" (the PineTS
      diagnostic, sutr_engine RAW_COMPARE). ta.percentrank's internal <= stays raw (a built-in), so erPct is the
      same in both modes; ref_s5.er20 compares raw, so the tv9 guard is re-applied here [m08_compare, er20_cmp,
      trend_next]. On percentiles of length 500 (multiples of 0.2, computed as 100 k / 500) the threshold tests
      cannot differ between the modes; the guard differs only for 0 < den < 5e-10.
RS-19 R-72 coverage, M18: the float operators are the sum q_k > 0 guards of A_c and n_eff,rows and the first-touch
      tilt's ftUp + ftDn > 0. Scenario key "m18_compare" = "tv9" (default) / "raw" [m18_compare, consensus,
      n_eff_rows, tilt_up, M18OutX.cmp]. M03's operators were already switched by "m03_compare" (RS-9); the
      remaining M03 comparisons are math.max / math.min (raw built-ins), bar-index ints or na tests.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P5_REF = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5_REF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402  (Phase 5 Pine-semantics helpers: round9, percentrank)
import ref_s5_structure as S5  # noqa: E402  (Phase 5 S5 reference: pivots_f08, nr7 / onNR, er20, _r9)
from sutr_types import (  # noqa: E402
    BarOutputs, BarView, EngineState, M03Out, M08Out, M18Out, NaN, PivotEvent, RunContext, round9,
)

SUTR_STRUCTURE_VERSION = "1.0.0"

# ---- constants (ARCH §17.4; MATH F-09, F-21, F-27; ARCH §20.2 R-54 / R-58; E7 S15) --------------------------------
P_INT = 3                      # internal pivots (ARCH §17.4)
P_SWING = 5                    # swing pivots
FB_WINDOW = 5                  # failed break: re-close within 5 bars (F-09)
MSS_WINDOW = 8                 # MSS: close through the pre-run swing within 8 bars (F-09)
EQ_ATR = 0.10                  # EQH/EQL tolerance in A (R-54: constant)
UNSW_CAP = 1000                # MSS unswept pool per side (R-54, R-58)
NR_LEN = 7                     # NR7 (E7 S15)
BOX_LB = 10                    # box start window
BOX_HYST = 7                   # onNR: within 7 bars of the latest NR7
BOX_LIFE = 100                 # box expiry
ER_LEN = 20                    # F-21
ER_PCT_LEN = 500
TR_ENTER, TR_EXIT, RG_ENTER, RG_EXIT, TR_DWELL = 70.0, 60.0, 30.0, 40.0, 5
RHO_DAY: Tuple[float, float, float] = (0.22, 0.31, 0.06)     # (top-mid, mid-chart, top-chart), F-27
RHO_SCALP: Tuple[float, float, float] = (0.25, 0.36, 0.08)
SCALP_ROWS: Tuple[str, str, str] = ("60", "15", "5")          # §17.2 Scalping rows 1H / 15m / 5m (AI-H1 rung 0)
COMPARE_DEFAULT = "tv9"

# ---- codes ------------------------------------------------------------------------------------------------------------
LBL_INIT, LBL_BOS, LBL_CHOCH = 1, 2, 3                        # brk = dir * label (ref_s5 / E7 §E S6)
RCB_FB_UP, RCB_FB_DN, RCB_MSS_BULL, RCB_MSS_BEAR, RCB_EQH, RCB_EQL = 1, 2, 4, 8, 16, 32   # RS-6
TR_TREND, TR_TRANSITION, TR_RANGE = 1, 0, -1                  # F-21 codes (ref_s5 trend_state)

M03_SERIES = ("m03_pvH3", "m03_pvL3", "m03_pvH5", "m03_pvL5", "m03_pvH3Bar", "m03_pvL3Bar", "m03_pvH5Bar",
              "m03_pvL5Bar", "m03_lo6", "m03_hi6", "m03_nr7", "m03_onNR", "m03_hh10", "m03_ll10")
M08_SERIES = ("m08_er20", "m08_erPct")
_PIV_BAR_SERIES = ("m03_pvH5Bar", "m03_pvL5Bar", "m03_pvH3Bar", "m03_pvL3Bar")
WINDOW_MAX_BACK = 500          # RS-2 / R-79: R-56's skipped-bar window reads at most 500 bars back (Pine history)

__all__ = [
    "SUTR_STRUCTURE_VERSION", "series_m03", "init_m03", "step_m03", "series_m08", "init_m08", "step_m08", "step_m18",
    "M03State", "M03OutX", "M08State", "M08OutX", "M18OutX", "compare_mode", "n_eff_rows", "consensus", "tilt_up",
    "trend_next", "RHO_DAY", "RHO_SCALP", "RCB_FB_UP", "RCB_FB_DN", "RCB_MSS_BULL", "RCB_MSS_BEAR", "RCB_EQH",
    "RCB_EQL", "m08_compare", "m18_compare", "er20_cmp",
]


# =====================================================================================================================
# 1. Helpers
# =====================================================================================================================
def _compare_key(ctx: RunContext, key: str) -> str:
    v = str((ctx.scenario or {}).get(key, COMPARE_DEFAULT))
    if v not in ("tv9", "raw"):
        raise ValueError(f"scenario[{key!r}] must be 'tv9' or 'raw', got {v!r}")
    return v


def compare_mode(ctx: RunContext) -> str:
    """RS-9: the operand rounding of the comparison operators ("tv9" default, "raw" by scenario['m03_compare'])."""
    return _compare_key(ctx, "m03_compare")


def m08_compare(ctx: RunContext) -> str:
    """RS-18: the operand rounding of M08's float operators ("tv9" default, R-72; "raw" by scenario['m08_compare'])."""
    return _compare_key(ctx, "m08_compare")


def m18_compare(ctx: RunContext) -> str:
    """RS-19: the operand rounding of M18's float operators ("tv9" default, R-72; "raw" by scenario['m18_compare'])."""
    return _compare_key(ctx, "m18_compare")


_OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
        "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def _cmp(a: float, op: str, b: float, mode: str) -> bool:
    """A Pine operator on floats (MATH §0.3, ARCH §20.2 R-72): False when either operand is na (`!=` too); under
    "tv9" both operands are rounded to nine fractional digits first (refcommon.round9's rule), under "raw" not."""
    if mode not in ("tv9", "raw"):
        raise ValueError(f"comparison mode must be 'tv9' or 'raw', got {mode!r}")
    fa, fb = float(a), float(b)
    if fa != fa or fb != fb:
        return False
    if mode == "tv9":
        fa, fb = round9(fa), round9(fb)
    return bool(_OPS[op](fa, fb))


def _window(x: np.ndarray, w: int, fn: Any) -> np.ndarray:
    """fn over bars [t - w + 1, t] (na before bar w - 1; an na inside the window propagates, RS-17)."""
    out = np.full(len(x), np.nan)
    if len(x) >= w:
        out[w - 1:] = fn(np.lib.stride_tricks.sliding_window_view(x, w), axis=1)
    return out


def _need(bo: BarOutputs, slots: Tuple[str, ...], who: str) -> None:
    missing = [s for s in slots if getattr(bo, s, None) is None]
    if missing:
        raise RuntimeError(f"{who} needs the same-bar outputs {missing} (ARCH §3.2 inputs; schedule order)")


# =====================================================================================================================
# 2. M03 Phase A series
# =====================================================================================================================
def series_m03(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Phase A (ARCH §4.1, §6.2, §15 rule 5): the F-08 pivots of order 3 and 5 stamped at the confirmation bar
    (price and pivot bar; -1 = none), the FIX seeds ta.lowest(low, 6) / ta.highest(high, 6) (RS-2), the NR7 flag and
    onNR (E7 S15; ref_s5.nr7_box's global part, nine-digit compare per RS-9) and the 10-bar box window (RS-17)."""
    cmpm = compare_mode(ctx)
    h = np.asarray(ctx.high, dtype=np.float64)
    lo = np.asarray(ctx.low, dtype=np.float64)
    c = np.asarray(ctx.close, dtype=np.float64)
    out: Dict[str, np.ndarray] = {}
    for p in (P_INT, P_SWING):
        pv = S5.pivots_f08(h, lo, p, cmpm)
        out[f"m03_pvH{p}"] = np.asarray(pv["ph"], dtype=np.float64)
        out[f"m03_pvL{p}"] = np.asarray(pv["pl"], dtype=np.float64)
        out[f"m03_pvH{p}Bar"] = np.asarray(pv["ph_bar"], dtype=np.int64)
        out[f"m03_pvL{p}Bar"] = np.asarray(pv["pl_bar"], dtype=np.int64)
    out["m03_lo6"] = _window(lo, P_SWING + 1, np.min)
    out["m03_hi6"] = _window(h, P_SWING + 1, np.max)
    bx = S5.nr7_box(h, lo, c, run=None, nr_len=NR_LEN, box_lb=BOX_LB, hyst=BOX_HYST, life=BOX_LIFE, compare=cmpm)
    out["m03_nr7"] = np.asarray(bx["nr7"], dtype=bool)
    out["m03_onNR"] = np.asarray(bx["onNR"], dtype=bool)
    out["m03_hh10"] = _window(h, BOX_LB, np.max)
    out["m03_ll10"] = _window(lo, BOX_LB, np.min)
    return out


# =====================================================================================================================
# 3. M03 engine state
# =====================================================================================================================
@dataclass
class _Cand:
    """A registered swing (p = 5) with the running extremes of RS-2 since its pivot bar."""
    bar: int                   # pivot bar i
    price: float               # raw high (swing high) or low (swing low) of bar i
    pc: float                  # its comparison operand (RS-9)
    runLo: float               # min low over [i, t] (engine bars after registration)
    runHi: float               # max high over [i, t]

    def update(self, hi: float, lo: float) -> None:
        self.runLo = min(self.runLo, lo)
        self.runHi = max(self.runHi, hi)


@dataclass
class M03State:
    """M03's `var` state (ARCH §3.1 row 03 "own pivots"; §4.2 E4)."""
    cmp: str = COMPARE_DEFAULT
    # comparison operands of the chart bars (Pine rounds the operands of every comparison; a cache, not a series)
    hc: Optional[np.ndarray] = None
    lc: Optional[np.ndarray] = None
    cc: Optional[np.ndarray] = None
    # internal machine I(3) (E7 §E S5/S6)
    iState: int = 0
    iRefH: int = -1            # bar of the reference swing high (-1 none)
    iRefL: int = -1
    # swing machine S(5) (ARCH C-16)
    b: int = 0
    PH: float = NaN
    PL: float = NaN
    WH: float = NaN
    WL: float = NaN
    tb: int = -1
    ts: int = -1
    lastSH: Optional[_Cand] = None
    lastSL: Optional[_Cand] = None
    candH: List[_Cand] = field(default_factory=list)      # R^H candidates while b = +1 (pivot bar >= tb)
    candL: List[_Cand] = field(default_factory=list)
    # failed breaks: (t_b, dir, level operand)
    fbPend: List[Tuple[int, int, float]] = field(default_factory=list)      # I(3)
    fbPendS5: List[Tuple[int, int, float]] = field(default_factory=list)    # S(5)
    # MSS
    unH: List[float] = field(default_factory=list)        # unswept swing (5) highs (operands)
    unL: List[float] = field(default_factory=list)
    lvlH: int = -1             # latest registered internal (3) swing high / low (bar)
    lvlL: int = -1
    armBear: Optional[Tuple[int, float]] = None           # (raid bar s, level operand)
    armBull: Optional[Tuple[int, float]] = None
    # EQ marks: the previous registered swing (5) price per side
    eqPrevH: float = NaN
    eqPrevL: float = NaN
    # NR7 box
    boxActive: bool = False
    boxExt: bool = False
    boxT0: int = 0
    boxTop: float = NaN
    boxBot: float = NaN
    lastBar: int = -1
    counts: Dict[str, int] = field(default_factory=lambda: {k: 0 for k in (
        "engineBars", "pivots3", "pivots5", "pivotsSkippedNonEngine", "brkI3", "brkS5", "bos", "choch", "ambI3",
        "ambS5", "fbI3", "fbS5", "fbTies", "raidsUp", "raidsDn", "arms", "raidsNoLevel", "mssBull", "mssBear",
        "poolEvictions", "maxPool", "eqh", "eql", "boxes", "boxBreaks", "boxExpired", "freezes", "freezeOnExpiry",
        "maxCandH", "maxCandL", "fixWindowBars")})


@dataclass
class M03OutX(M03Out):
    """M03Out plus the per-bar values BUILD_PLAN S5 compares (ref_s5 columns) and the diagnostics M26 may show."""
    brkS5: int = 0             # S(5): dir * label (1 INIT, 2 BOS, 3 CHoCH)
    lvlS5: float = NaN
    brkI3: int = 0             # I(3): dir * label
    lvlI3: float = NaN
    sI3: int = 0
    weakH: float = NaN         # W_H while sStr = +1
    weakL: float = NaN
    fb: int = 0                # I(3) failed breaks (1 up failed, 2 down failed)
    fbS5: int = 0
    mss: int = 0               # 1 bullish, 2 bearish
    eq: int = 0                # 1 EQH, 2 EQL
    labH5: Optional[int] = None    # +1 HH, 0 EQH, -1 LH at a swing-high confirmation
    labL5: Optional[int] = None    # +1 HL, 0 EQL, -1 LL
    boxTop: float = NaN
    boxBot: float = NaN
    boxEv: int = 0             # 1 start, +-2 break, 3 expiry
    nr7: bool = False


def init_m03(ctx: RunContext) -> M03State:
    """Pine `var` initialisation (before bar 0). The comparison operands of the chart bars are cached here."""
    cmpm = compare_mode(ctx)
    st = M03State(cmp=cmpm)
    st.hc = S5.cmp_array(ctx.high, cmpm)
    st.lc = S5.cmp_array(ctx.low, cmpm)
    st.cc = S5.cmp_array(ctx.close, cmpm)
    return st


def _r9(v: float, cmpm: str) -> float:
    return S5._r9(v, cmpm)


def _internal(st: M03State, t: int, h: np.ndarray, lo: np.ndarray) -> Tuple[int, float, float]:
    """Machine I(3) break test on engine bar t (E7 §E S5/S6; ref_s5.structure_internal, visibility 'prev').
    Returns (brk, lvl, level operand for the failed-break test)."""
    cc, hc, lc = st.cc, st.hc, st.lc
    rH, rL = st.iRefH, st.iRefL
    up = rH >= 0 and cc[t] > hc[rH]
    dn = rL >= 0 and cc[t] < lc[rL]
    if up and dn:
        st.counts["ambI3"] += 1
        return 0, NaN, NaN
    if up:
        lab = LBL_INIT if st.iState == 0 else (LBL_BOS if st.iState == 1 else LBL_CHOCH)
        lvl, lvc = float(h[rH]), float(hc[rH])
        st.iState, st.iRefH = 1, -1
        return lab, lvl, lvc
    if dn:
        lab = LBL_INIT if st.iState == 0 else (LBL_BOS if st.iState == -1 else LBL_CHOCH)
        lvl, lvc = float(lo[rL]), float(lc[rL])
        st.iState, st.iRefL = -1, -1
        return -lab, lvl, lvc
    return 0, NaN, NaN


def _best(cands: List[_Cand], hi: bool) -> Optional[_Cand]:
    """The highest (lowest) candidate by operand; the earliest wins on equal operands (R-54 "earliest R^H")."""
    k: Optional[_Cand] = None
    for cd in cands:
        if k is None or (cd.pc > k.pc if hi else cd.pc < k.pc):
            k = cd
    return k


def _skip_window(ctx: RunContext, t: int, last: int) -> Tuple[float, float]:
    """RS-2 / ARCH §20.2 R-79: (max high, min low) over the bars since the last engine bar `last`, bar t included,
    na skipped (R-56's window); the bar's own high and low on the first engine bar or with no skipped bar."""
    if last < 0 or t - last <= 1:
        return float(ctx.high[t]), float(ctx.low[t])
    a = max(last + 1, t - WINDOW_MAX_BACK)
    hs = np.asarray(ctx.high[a:t + 1], dtype=np.float64)
    ls = np.asarray(ctx.low[a:t + 1], dtype=np.float64)
    return float(np.nanmax(hs)), float(np.nanmin(ls))


def _swing(st: M03State, t: int, hi_t: float, lo_t: float, whi: Optional[float] = None,
           wlo: Optional[float] = None) -> Tuple[int, float, float]:
    """Machine S(5) on engine bar t (ARCH C-16; MATH F-09; ref_s5.structure_swing, wh_rule 'max', visibility 'prev').
    hi_t / lo_t = bar t's own high / low; whi / wlo = R-56's window of bar t (RS-2, R-79; default: the own values),
    which every running span extreme (the candidates' runLo / runHi, W_H, W_L) takes. A span that starts at bar t
    (W_H / W_L after a CHoCH) starts from bar t's own high / low. The break tests use the close only.
    Returns (brk, lvl, level operand for the failed-break test)."""
    cmpm, cc = st.cmp, st.cc
    # RS-2: running extremes of the swings that can be a reference, bar t included, before the test
    uh = hi_t if whi is None else whi
    ul = lo_t if wlo is None else wlo
    for cd in (st.lastSH, st.lastSL):
        if cd is not None:
            cd.update(uh, ul)
    for cd in st.candH:
        cd.update(uh, ul)
    for cd in st.candL:
        cd.update(uh, ul)
    if st.b == 1:
        st.WH = max(st.WH, uh)
    elif st.b == -1:
        st.WL = min(st.WL, ul)
    if st.b == 0:
        rH, rL = st.lastSH, st.lastSL
    elif st.b == 1:
        rH, rL = _best(st.candH, True), None
    else:
        rH, rL = None, _best(st.candL, False)
    c_t = cc[t]
    upB = rH is not None and c_t > rH.pc
    dnB = rL is not None and c_t < rL.pc
    chU = st.b == -1 and st.PH == st.PH and c_t > _r9(st.PH, cmpm)
    chD = st.b == 1 and st.PL == st.PL and c_t < _r9(st.PL, cmpm)
    up, dn = (upB or chU), (dnB or chD)
    if up and dn:
        st.counts["ambS5"] += 1
        return 0, NaN, NaN
    if up:
        if upB:
            brk = LBL_INIT if st.b == 0 else LBL_BOS
            lvl, lvc = rH.price, rH.pc
            st.PL = rH.runLo                       # FIX: min low over [bar(R^H), t]
            st.WH = rH.runHi                       # [R10] W_H: max high over [bar(R^H), t]
        else:
            brk = LBL_CHOCH
            lvl, lvc = st.PH, _r9(st.PH, cmpm)
            st.PL = st.WL
            st.WH = hi_t
        st.b, st.tb = 1, t
        st.candH = []
        st.candL = []          # never read again before the next bearish break clears it (b = +1 has no R^L)
        return brk, lvl, lvc
    if dn:
        if dnB:
            brk = LBL_INIT if st.b == 0 else LBL_BOS
            lvl, lvc = rL.price, rL.pc
            st.PH = rL.runHi
            st.WL = rL.runLo
        else:
            brk = LBL_CHOCH
            lvl, lvc = st.PL, _r9(st.PL, cmpm)
            st.PH = st.WH
            st.WL = lo_t
        st.b, st.ts = -1, t
        st.candL = []
        st.candH = []
        return -brk, lvl, lvc
    return 0, NaN, NaN


def _fb_step(pend: List[Tuple[int, int, float]], t: int, c_t: float, st: M03State) -> Tuple[int, List]:
    """Failed breaks (F-09, REG STR-04; ref_s5.failed_breaks, tie 'strict'): every pending break at t_b with level
    operand R fails at the first engine bar t in (t_b, t_b + 5] with a strict re-close through R."""
    bits = 0
    keep: List[Tuple[int, int, float]] = []
    for tb_, d, R in pend:
        if t - tb_ > FB_WINDOW:
            continue
        x = d * (c_t - R)
        if x == 0:
            st.counts["fbTies"] += 1
        if x < 0:
            bits |= RCB_FB_UP if d > 0 else RCB_FB_DN
        else:
            keep.append((tb_, d, R))
    return bits, keep


def _mss(st: M03State, t: int) -> int:
    """MSS (F-09, REG STR-05; RS-7; ref_s5.mss_events): raids first, then the fire tests. Returns 1 bull | 2 bear."""
    hc, lc, cc = st.hc, st.lc, st.cc
    out = 0
    if st.unH:
        h_t = hc[t]
        if any(h_t > x for x in st.unH):
            st.unH = [x for x in st.unH if not h_t > x]
            st.counts["raidsUp"] += 1
            if st.lvlL >= 0:
                st.armBear = (t, float(lc[st.lvlL]))
                st.counts["arms"] += 1
            else:
                st.counts["raidsNoLevel"] += 1
    if st.unL:
        l_t = lc[t]
        if any(l_t < x for x in st.unL):
            st.unL = [x for x in st.unL if not l_t < x]
            st.counts["raidsDn"] += 1
            if st.lvlH >= 0:
                st.armBull = (t, float(hc[st.lvlH]))
                st.counts["arms"] += 1
            else:
                st.counts["raidsNoLevel"] += 1
    if st.armBear is not None:
        if t - st.armBear[0] > MSS_WINDOW:
            st.armBear = None
        elif cc[t] < st.armBear[1]:
            out |= 2
            st.counts["mssBear"] += 1
            st.armBear = None
    if st.armBull is not None:
        if t - st.armBull[0] > MSS_WINDOW:
            st.armBull = None
        elif cc[t] > st.armBull[1]:
            out |= 1
            st.counts["mssBull"] += 1
            st.armBull = None
    return out


def _pool_add(st: M03State, pool: List[float], x: float) -> None:
    pool.append(x)
    if len(pool) > UNSW_CAP:                      # RS-7: the oldest leaves a full pool
        pool.pop(0)
        st.counts["poolEvictions"] += 1


def _eq(st: M03State, t: int, side: int, x: float, A: float) -> Tuple[int, Optional[int]]:
    """EQH/EQL mark and HH/LH/HL/LL label at a swing (5) confirmation (F-09, E7 S4, RS-16; ref_s5.eq_marks)."""
    cmpm = st.cmp
    if side > 0:
        xp, st.eqPrevH = st.eqPrevH, x
    else:
        xp, st.eqPrevL = st.eqPrevL, x
    if xp != xp or A != A:
        return 0, None
    d, tol = abs(x - xp), EQ_ATR * A
    if _r9(d, cmpm) <= _r9(tol, cmpm):
        return (1 if side > 0 else 2), 0
    up = _r9(x, cmpm) > _r9(xp, cmpm)
    return 0, (1 if up else -1)


def _box(st: M03State, ctx: RunContext, t: int, hi_t: float, lo_t: float
         ) -> Tuple[int, Optional[Tuple[float, float, int]]]:
    """NR7 range box (E7 S15, REG STR-07; ref_s5.nr7_box) and the DOL T6 freeze event (RS-8)."""
    sr, cmpm, cc = ctx.series, st.cmp, st.cc
    ev = 0
    froze = False
    if st.boxActive:
        if cc[t] > _r9(st.boxTop, cmpm):
            ev, st.boxActive = 2, False
        elif cc[t] < _r9(st.boxBot, cmpm):
            ev, st.boxActive = -2, False
        else:
            if st.boxExt and bool(sr["m03_onNR"][t]):
                st.boxTop = max(st.boxTop, hi_t)          # math.max / math.min: raw values
                st.boxBot = min(st.boxBot, lo_t)
            else:
                froze = st.boxExt
                st.boxExt = False
            if t - st.boxT0 >= BOX_LIFE:
                ev, st.boxActive = 3, False
    elif bool(sr["m03_nr7"][t]) and t >= BOX_LB:
        st.boxTop, st.boxBot = float(sr["m03_hh10"][t]), float(sr["m03_ll10"][t])
        st.boxT0, st.boxActive, st.boxExt = t, True, True
        ev = 1
    freeze = None
    if froze:
        if st.boxActive:
            freeze = (float(st.boxTop), float(st.boxBot), int(ctx.time[st.boxT0 - BOX_LB + 1]))
        else:
            st.counts["freezeOnExpiry"] += 1
    return ev, freeze


def step_m03(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M03OutX:
    """E4 (ARCH §4.2): close-rule breaks of I(3) and S(5), failed breaks, MSS, then the pivots confirmed at t are
    emitted and registered (RS-3), then EQ marks and the NR7 box. Returns M03OutX."""
    st: M03State = es.m03
    if st is None or st.cc is None:
        raise RuntimeError("step_m03 needs es.m03 from init_m03 (engine `var` initialisation)")
    t = bar.i
    if t <= st.lastBar:
        raise RuntimeError(f"step_m03 called out of order: bar {t} after bar {st.lastBar}")
    sr = ctx.series
    for k in range(st.lastBar + 1, t):           # RS-1: pivots confirmed on non-engine bars are never registered
        st.counts["pivotsSkippedNonEngine"] += sum(int(sr[nm][k] >= 0) for nm in _PIV_BAR_SERIES)
    whi, wlo = _skip_window(ctx, t, st.lastBar)   # RS-2 / R-79: the FIX span's contribution of this engine bar
    st.counts["fixWindowBars"] += int(st.lastBar >= 0 and t - st.lastBar > 1)
    st.lastBar = t
    st.counts["engineBars"] += 1
    h, lo = ctx.high, ctx.low
    hi_t, lo_t = float(h[t]), float(lo[t])
    c_t = st.cc[t]
    # ---- machines (tests before registration: visibility "prev", R-54)
    brkI, lvlI, lvcI = _internal(st, t, h, lo)
    brkS, lvlS, lvcS = _swing(st, t, hi_t, lo_t, whi, wlo)
    # ---- failed breaks: pending breaks of earlier bars first, then this bar's break joins
    fb, st.fbPend = _fb_step(st.fbPend, t, c_t, st)
    fbS5, st.fbPendS5 = _fb_step(st.fbPendS5, t, c_t, st)
    if brkI != 0:
        st.counts["brkI3"] += 1
        st.fbPend.append((t, 1 if brkI > 0 else -1, float(lvcI)))
    if brkS != 0:
        st.counts["brkS5"] += 1
        st.fbPendS5.append((t, 1 if brkS > 0 else -1, float(lvcS)))
    st.counts["fbI3"] += bin(fb).count("1")
    st.counts["fbS5"] += bin(fbS5).count("1")
    # ---- MSS: raids and fire tests against the pools as of t - 1
    mss = _mss(st, t)
    # ---- pivots confirmed at t: emit and register (RS-1, RS-3)
    pivots: List[PivotEvent] = []
    A = float(bo.m02.atr14) if bo.m02 is not None else float(ctx.hist("atr14", t))
    eq = 0
    labH5: Optional[int] = None
    labL5: Optional[int] = None
    closeT = bar.timeClose
    for p in (P_SWING, P_INT):
        for side, nm, arr in ((1, "H", h), (-1, "L", lo)):
            j = int(sr[f"m03_pv{nm}{p}Bar"][t])
            if j < 0:
                continue
            price = float(arr[j])
            pivots.append(PivotEvent(p=p, side=side, price=price, formT=int(ctx.time[j]), confT=closeT,
                                     pivotBar=j, tfSec=ctx.tfSec))
            st.counts["pivots%d" % p] += 1
            if p == P_INT:
                # I(3): a newer pivot replaces the reference; MSS level: the latest internal swing
                if side > 0:
                    st.iRefH = j
                    st.lvlH = j
                else:
                    st.iRefL = j
                    st.lvlL = j
                continue
            pc = float(st.hc[j] if side > 0 else st.lc[j])
            cd = _Cand(bar=j, price=price, pc=pc, runLo=float(sr["m03_lo6"][t]), runHi=float(sr["m03_hi6"][t]))
            if side > 0:
                st.lastSH = cd
                if st.b == 1 and j >= st.tb:
                    st.candH.append(cd)
                _pool_add(st, st.unH, pc)
                bit, lab = _eq(st, t, 1, price, A)
                eq |= bit
                labH5 = lab
            else:
                st.lastSL = cd
                if st.b == -1 and j >= st.ts:
                    st.candL.append(cd)
                _pool_add(st, st.unL, pc)
                bit, lab = _eq(st, t, -1, price, A)
                eq |= bit
                labL5 = lab
    st.counts["maxPool"] = max(st.counts["maxPool"], len(st.unH), len(st.unL))
    st.counts["maxCandH"] = max(st.counts["maxCandH"], len(st.candH))
    st.counts["maxCandL"] = max(st.counts["maxCandL"], len(st.candL))
    st.counts["eqh"] += eq & 1
    st.counts["eql"] += (eq & 2) >> 1
    # ---- NR7 box and the range-edge freeze
    boxEv, freeze = _box(st, ctx, t, hi_t, lo_t)
    if boxEv == 1:
        st.counts["boxes"] += 1
    elif boxEv in (2, -2):
        st.counts["boxBreaks"] += 1
    elif boxEv == 3:
        st.counts["boxExpired"] += 1
    if freeze is not None:
        st.counts["freezes"] += 1
    # ---- outputs
    b = st.b
    bos = choch = 0
    if brkS != 0:
        d = 1 if brkS > 0 else -1
        if abs(brkS) == LBL_CHOCH:
            choch = d
            st.counts["choch"] += 1
        else:
            bos = d
            st.counts["bos"] += 1
    rc_bits = fb
    if mss & 1:
        rc_bits |= RCB_MSS_BULL
    if mss & 2:
        rc_bits |= RCB_MSS_BEAR
    if eq & 1:
        rc_bits |= RCB_EQH
    if eq & 2:
        rc_bits |= RCB_EQL
    return M03OutX(
        pivots=pivots,
        protH=float(st.PH) if b == -1 else NaN,
        protL=float(st.PL) if b == 1 else NaN,
        sStr=int(b), bos=bos, choch=choch, rangeFreeze=freeze, rcBits=int(rc_bits),
        brkS5=int(brkS), lvlS5=float(lvlS), brkI3=int(brkI), lvlI3=float(lvlI), sI3=int(st.iState),
        weakH=float(st.WH) if b == 1 else NaN, weakL=float(st.WL) if b == -1 else NaN,
        fb=int(fb), fbS5=int(fbS5), mss=int(mss), eq=int(eq), labH5=labH5, labL5=labL5,
        boxTop=float(st.boxTop) if st.boxActive else NaN, boxBot=float(st.boxBot) if st.boxActive else NaN,
        boxEv=int(boxEv), nr7=bool(sr["m03_nr7"][t]))


# =====================================================================================================================
# 4. M08 Trend Engine (MATH F-21; REG TRD-01)
# =====================================================================================================================
def er20_cmp(close: Any, n: int = ER_LEN, mode: str = COMPARE_DEFAULT) -> np.ndarray:
    """F-21 ER20 with the operator rounding of RS-18: ref_s5.er20 (den > 0 compared raw) for "raw"; for "tv9" the
    guard den > 0 is taken on nine-digit operands, so a denominator in (0, 5e-10) reads as 0 and gives ER = 0. den is
    re-summed in ref_s5's order (each window oldest to newest), so every other bar is ref_s5's value bit for bit."""
    if mode not in ("tv9", "raw"):
        raise ValueError(f"comparison mode must be 'tv9' or 'raw', got {mode!r}")
    c = np.asarray(close, dtype=np.float64)
    er = np.asarray(S5.er20(c, n), dtype=np.float64)
    N = len(c)
    if mode == "raw" or N <= n:
        return er
    d = np.abs(np.diff(c))
    W = np.lib.stride_tricks.sliding_window_view(d, n)
    den = W[:, 0].copy()
    for k in range(1, n):
        den = den + W[:, k]
    t = np.arange(n, N)
    with np.errstate(invalid="ignore"):
        tie = (den > 0) & ~rc.cmp9(den, ">", 0.0) & ~np.isnan(er[t])
    er[t[tie]] = 0.0
    return er


def series_m08(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Phase A: ER20 (ref_s5.er20; 0 when the denominator is 0, the guard per m08_compare, RS-18; na before bar 20)
    and erPct = ta.percentrank(ER, 500) (refcommon.percentrank, docs na rule: na until bar 520; raw comparisons,
    a built-in)."""
    er = er20_cmp(ctx.close, ER_LEN, m08_compare(ctx))
    pct = np.asarray(rc.percentrank(er, ER_PCT_LEN), dtype=np.float64)
    return {"m08_er20": er, "m08_erPct": pct}


@dataclass
class M08State:
    """M08's `var` state: the hysteresis state (None before the first valid percentile) and its dwell counter."""
    state: Optional[int] = None
    dwell: int = 0
    lastBar: int = -1
    cmp: str = COMPARE_DEFAULT         # m08_compare (RS-18)
    counts: Dict[str, int] = field(default_factory=lambda: {"engineBars": 0, "naPct": 0, "switches": 0, "trend": 0,
                                                            "transition": 0, "range": 0})


@dataclass
class M08OutX(M08Out):
    erPct: float = NaN
    er20: float = NaN
    dwell: Optional[int] = None


def init_m08(ctx: RunContext) -> M08State:
    return M08State(cmp=m08_compare(ctx))


def trend_next(state: Optional[int], dwell: int, v: float, mode: str = COMPARE_DEFAULT) -> Tuple[Optional[int], int]:
    """One F-21 hysteresis step on an engine bar (ref_s5.trend_state, ties 'arch'): first valid -> RANGE if < 30,
    TREND if > 70, else TRANSITION, dwell 0; while dwell < 5: dwell + 1, no transition; TRANSITION: > 70 TREND,
    < 30 RANGE; TREND: < 30 RANGE, < 60 TRANSITION; RANGE: > 70 TREND, > 40 TRANSITION; a change resets dwell to 0,
    else dwell + 1; na percentile -> hold. The threshold tests are float operators (RS-18): `mode` "tv9" / "raw"."""
    if v != v:
        return state, dwell
    lt = lambda x: _cmp(v, "<", x, mode)    # noqa: E731
    gt = lambda x: _cmp(v, ">", x, mode)    # noqa: E731
    if state is None:
        return (TR_RANGE if lt(RG_ENTER) else (TR_TREND if gt(TR_ENTER) else TR_TRANSITION)), 0
    if dwell < TR_DWELL:
        return state, dwell + 1
    new = state
    if state == TR_TRANSITION:
        if lt(RG_ENTER):
            new = TR_RANGE
        elif gt(TR_ENTER):
            new = TR_TREND
    elif state == TR_RANGE:
        if gt(TR_ENTER):
            new = TR_TREND
        elif gt(RG_EXIT):
            new = TR_TRANSITION
    else:
        if lt(RG_ENTER):
            new = TR_RANGE
        elif lt(TR_EXIT):
            new = TR_TRANSITION
    if new != state:
        return new, 0
    return state, dwell + 1


def step_m08(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M08OutX:
    """E8 (ARCH §4.2; MATH F-21): the ER20 percentile hysteresis, descriptive, weight 0 (RS-11)."""
    st: M08State = es.m08
    if st is None:
        raise RuntimeError("step_m08 needs es.m08 from init_m08 (engine `var` initialisation)")
    t = bar.i
    if t <= st.lastBar:
        raise RuntimeError(f"step_m08 called out of order: bar {t} after bar {st.lastBar}")
    st.lastBar = t
    st.counts["engineBars"] += 1
    v = float(ctx.series["m08_erPct"][t])
    if v != v:
        st.counts["naPct"] += 1
    prev = st.state
    st.state, st.dwell = trend_next(st.state, st.dwell, v, st.cmp)
    if prev is not None and st.state != prev:
        st.counts["switches"] += 1
    if st.state is not None:
        st.counts[{TR_TREND: "trend", TR_TRANSITION: "transition", TR_RANGE: "range"}[st.state]] += 1
    return M08OutX(trState=st.state, erPct=v, er20=float(ctx.series["m08_er20"][t]),
                   dwell=(st.dwell if st.state is not None else None))


# =====================================================================================================================
# 5. M18 Directional Engine (MATH F-27; REG HTF-03; ARCH §3.1 row 18; R-47; R-54)
# =====================================================================================================================
def consensus(q: Tuple[float, float, float], s: Tuple[int, int, int],
              mode: str = COMPARE_DEFAULT) -> Tuple[float, float]:
    """(A_c raw, sum q_k): A_c = sum q_k s_k / sum q_k over (HTF, STF, EXE); na when sum q_k is not > 0 (F-27; the
    operator per `mode`, RS-19)."""
    sq = q[0] + q[1] + q[2]
    if not _cmp(sq, ">", 0.0, mode):
        return NaN, sq
    return (q[0] * s[0] + q[1] * s[1] + q[2] * s[2]) / sq, sq


def n_eff_rows(q: Tuple[float, float, float], rho: Tuple[float, float, float], mode: str = COMPARE_DEFAULT) -> float:
    """n_eff,rows = (sum q_k)^2 / sum_j sum_k q_j q_k rho_jk, rho_kk = 1; rho = (top-mid, mid-chart, top-chart) on the
    row pairs (HTF, STF), (STF, EXE), (HTF, EXE) (RS-14). na when sum q_k is not > 0 (operator per `mode`, RS-19)."""
    sq = q[0] + q[1] + q[2]
    if not _cmp(sq, ">", 0.0, mode):
        return NaN
    R = ((1.0, rho[0], rho[2]), (rho[0], 1.0, rho[1]), (rho[2], rho[1], 1.0))
    den = 0.0
    for j in range(3):
        for k in range(3):
            den += q[j] * q[k] * R[j][k]
    return sq * sq / den


def tilt_up(geom: Any, mode: str = COMPARE_DEFAULT) -> float:
    """RS-15: P(up target first | one is touched) = ftUp / (ftUp + ftDn) from M17's K3 geometry; na without it or
    when ftUp + ftDn is not > 0 (operator per `mode`, RS-19)."""
    if geom is None:
        return NaN
    a, b = float(geom.ftUp), float(geom.ftDn)
    if a != a or b != b or not _cmp(a + b, ">", 0.0, mode):
        return NaN
    return a / (a + b)


_TF_NORM = {"1H": "60", "60": "60", "15": "15", "15M": "15", "5": "5", "5M": "5", "4H": "240", "240": "240",
            "1D": "D", "D": "D", "W": "W", "1W": "W", "M": "M", "1M": "M"}


def _rows_of(ctx: RunContext, m13: Any) -> Tuple[Optional[Tuple[str, str, str]], Optional[int], str]:
    """The rows in force after auto-fit (RS-14): bo.m13's htfTf/stfTf/exeTf, else its rung, else the Phase A series
    m13_rung. Returns (rows or None, rung or None, source)."""
    rows = tuple(str(getattr(m13, a, "") or "") for a in ("htfTf", "stfTf", "exeTf"))
    rung = getattr(m13, "rung", None)
    if all(rows):
        return tuple(_TF_NORM.get(r.upper(), r) for r in rows), rung, "bo.m13 rows"   # type: ignore[return-value]
    if rung is not None:
        return None, int(rung), "bo.m13 rung"
    if "m13_rung" in ctx.series:
        v = float(ctx.series["m13_rung"][0])
        if v == v:
            return None, int(v), "series m13_rung"
    return None, None, "M13Out carries no rows (htfTf/stfTf/exeTf) or rung"


@dataclass
class M18OutX(M18Out):
    """M18Out plus the row inputs, the n_eff,rows readout (F-27) and the K3 first-touch tilt (RS-15)."""
    q: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    s: Tuple[int, int, int] = (0, 0, 0)
    sumQ: float = 0.0
    rows: Optional[Tuple[str, str, str]] = None
    rung: Optional[int] = None
    rho: Optional[Tuple[float, float, float]] = None
    rhoSrc: str = ""
    tiltUp: float = NaN
    cmp: str = COMPARE_DEFAULT         # m18_compare of the run (RS-19)

    @property
    def nEff(self) -> float:
        """n_eff,rows (F-27); na when sum q_k = 0; NotImplementedError when the rows in force are unknown (RS-14)."""
        if not _cmp(self.sumQ, ">", 0.0, self.cmp):
            return NaN
        if self.rho is None:
            raise NotImplementedError(f"M18 n_eff,rows needs the rows in force after auto-fit (R-54 rung keying): "
                                      f"{self.rhoSrc} (sutr_structure RS-14; engine change request EC-1)")
        return n_eff_rows(self.q, self.rho, self.cmp)

    def f_Ac(self, side: int) -> float:
        """BUILD_PLAN S5 interface f_Ac(side): A_c toward the marker side s (F-27: A_c = s * raw)."""
        return float(side) * self.Ac


def step_m18(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M18OutX:
    """E11: structure state (M03's sStr, RS-12), the raw MTF consensus A_c (RS-13), n_eff,rows (RS-14) and the
    first-touch tilt (RS-15). Stateless (ARCH §3.1 row 18: state "—")."""
    _need(bo, ("m03", "m13"), "M18 step_m18")
    cm = m18_compare(ctx)
    m13 = bo.m13
    q = (float(m13.qH), float(m13.qS), float(m13.qE))
    s = (int(m13.sH), int(m13.sS), int(m13.sE))
    ac, sq = consensus(q, s, cm)
    rows, rung, src = _rows_of(ctx, m13)
    rho: Optional[Tuple[float, float, float]]
    if rows is not None:
        rho = RHO_SCALP if rows == SCALP_ROWS else RHO_DAY
    elif rung is not None:
        rho = RHO_SCALP if rung == 0 else RHO_DAY
    else:
        rho = None
    geom = getattr(bo.m17, "geom", None) if bo.m17 is not None else None
    return M18OutX(sStr=int(bo.m03.sStr), Ac=float(ac), q=q, s=s, sumQ=float(sq), rows=rows, rung=rung, rho=rho,
                   rhoSrc=src, tiltUp=tilt_up(geom, cm), cmp=cm)
