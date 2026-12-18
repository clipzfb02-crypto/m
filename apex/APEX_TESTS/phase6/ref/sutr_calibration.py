"""sutr_calibration: SUT-R M21 Calibration Engine (engine steps E2 and E15; read APIs f_shift, f_isK4, k4_half).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 row 21, §3.3 edge E-1, §4.2 E0/E2/E15, §6.1 Probe,
§10.1-§10.6, §13.6 plot 18, §20.2 R-20, R-39, R-40, R-49, R-64), apex/APEX_MATHEMATICS.md ("MATH": B12, F-44..F-54,
§A8, AI-2, AI-3, AI-11, EX-18..EX-21), APEX_DOL_SPECIFICATION.md ("DOL") §10 and BUILD_PLAN S12. Independence
(VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/snapshots/ and indicators/dol_engine.pine were
not opened; no Pine output was read.

The engine calls the functions below through sutr_engine.PROVIDERS["M21"] (README "sutr_calibration.py"):

    series_m21(ctx) -> {hiH, loH}                       Phase A: ta.highest(high, H), ta.lowest(low, H)
    init_m21(ctx) -> M21StateX                          Pine `var` initialisation (an M21State)
    resolve_m21(ctx, es, bar, bo) -> M21ResolveOutX     E2 (an M21ResolveOut)
    issue_m21(ctx, es, bar, bo) -> M21IssueOutX         E15 (an M21IssueOut)
    f_shift(es, outcome, b) -> float                    read API (edge E-1): OE50 shift of bucket b after PAV
    f_isK4(es, outcome) -> bool                         read API: the gate
    k4_half(es, outcome, b, p) -> float                 read API: K4 interval half-width (F-53; p: see AC-3)
f_pPrior (M21's fourth read API) lives in sutr_ranking.py (README); this file never computes a prior.
Helpers (read only, tests and smoke): state_of, flat_ring, audit_window, option, OPTIONS, STATUS_*.

Imported Phase 5 reference (VALIDATION_PLAN §1.1 allows it; ref_s12_calib.py is written from ARCH and MATH and was
twin-checked against a Pine fixture of its own, card ref_s12_calib.md): its pure statistics functions are used as
they are, so every float of the window sums is formed in the same order as the reference:
    record_vector (the 142 statistics of one record, ARCH §10.4 order), _block_terms (per variance group
    [S_g^2, S_g N_g, N_g^2]), oe50_shifts + pav_nonincreasing (F-50, AI-2), irls_slope (F-52), evaluate_gate
    (clauses (a)-(f) and the hysteresis, §10.5), clause_g, group_variance, deff_of, u_cs (§A8), drift_step (F-51),
    ece_readout (F-54), k4_interval (F-53), the 142-statistic offsets I_* and the variance GROUPS.
Adapted (not imported): ref_s12_calib.run_engine's bar loop (path A), rewritten here as the two engine steps on the
engine's own inputs (M01 warm/holeBar, M09 tercile, M12 session bucket, M17 probe candidates) and checked against
run_engine bar by bar on real windows (tests/test_calibration.py, bit-identical).

What resolve_m21 does at E2 of a confirmed engine bar t (ARCH §4.2; ref_s12 D1-D13 as adopted by R-40):
    1. FIFO head(s) due (bar_index - bar0 >= H): lag = t - bar0 - H; late (lag > 400) -> discarded (code 1),
       tested first (D8); else a HOLE flag on a bar in bar0+1 .. bar0+H -> discarded (code 2); GAP windows are kept;
       else y = 1{hiH[lag] > P} (BSL) / 1{loH[lag] < P} (SSL), strict (O5 = O1 rule, ARCH §10.1), and the record is
       added to block floor(tau0 / W_blkTau) (created on its first record, D1; a full ring evicts its oldest block
       first, the hard guard of §10.4, counted) and to the window accumulator;
    2. blocks close (D2): tau_t >= (idx + 1) W_blkTau and the FIFO head (if any) was issued at tau0 >= that end;
       a closing block adds [S_g^2, S_g N_g, N_g^2] per variance group to the running sums and G += 1;
    3. closed oldest blocks leave the window while t - lastIssueBar > W_cal (D3), subtracting their vector;
    4. the logistic slope is refreshed on tau mod 50 = 0 (D6);
    5. on a bar that added >= 1 record (D5): OE50 shifts (K_b - E_b)/(50 + n_b) and the weighted PAV projection
       (weights 50 + n_b); the gate (a)-(f) with the hysteresis, at the current tercile (M09 Phase A series) and the
       current session bucket (M12 at E1; clause (e') only on charts <= 1h); clause (g) per bucket; the drift audit
       (F-51) and the ECE readout (F-54).
What issue_m21 does at E15: on warm (M01, bar >= 513) bars with tau mod S_p = 0, one probe per (side, bucket) of
M17's probe candidates (E10: the nearest eligible candidate per bucket, T_sigma itself in its own bucket, R-64),
side +1 first, buckets ascending, each freezing (side, b, key, P, d, pDisp = clamp(pPrior + shift_b, 0.01, 0.99),
pPrior, tau0, bar0, issueT, g, s, role) and appended to the FIFO.

Private subclasses (README "rules for module writers": subclass, never rename): M21StateX (the block ring, running
sums, gate state and counters), CalBlock (one ring row), M21ResolveOutX (per-bar diagnostics, clause (g) per bucket,
this bar's resolved records), M21IssueOutX (this bar's probes and the validation counters).

READINGS CHOSEN where ARCH is silent, ambiguous or contradicts itself (each is an archIssue of the Phase 6 report and
in notes/calibration.md; the scenario key or constant that selects the reading is named in brackets):

AC-1  One gate per H for O1 and O5. ARCH §10.5 heads the gate "per outcome O5/O1", but the 142 statistics of §10.4
      keep only n, S, SV of the role-1 (O1) subset: an O1 gate needs k, the 20 logit bins and the tercile and session
      cells of the O1 records, none of which is stored. The gate is evaluated once on the O5 window (all probes),
      clause (f) grading the role-1 subset (ARCH §10.5 (f): "the selected targets are not proven miscalibrated");
      f_isK4(O1) = f_isK4(O5) = k4On, M21State.gate = {1: k4On, 5: k4On}. O2a is never gated in v1 (ARCH §10.6):
      f_isK4(O2A) is False; O6 / O7 are not M21 outcomes (ValueError).
AC-2  f_shift(O1) = f_shift(O5): there is one set of bucket sums; ARCH §10.2 / R-20 display O1 with the O5 shift of
      b(d~). f_shift(O2A) raises ValueError (no learner for the race in v1, ARCH §10.6); b outside 1..7 raises.
AC-3  k4_half needs the displayed probability p (F-53: max(0.05, 1.96 sqrt(deff p (1 - p) / n_b))); README's
      signature k4_half(es, outcome, b) has no p. Implemented as k4_half(es, outcome, b, p=NaN); omitting p raises
      NotImplementedError naming the gap (engine change request ECR-2).
AC-4  k4_half and clause (g) use n_b and deff of the last gate evaluation (D5), so the K4 number (its shift), the gate
      and its interval come from one set of sums; eviction and block closes between resolution bars change the
      window without a re-evaluation (ref_s12 D5). calN / calDeff of M21ResolveOut report the current window
      (after this bar's eviction), as ref_s12's per-bar n / deff columns.
AC-5  Clause (g) is per displayed target (n_b / deff >= 150 for b(d~) of T, overall deff). M21 exports it per bucket
      (M21ResolveOutX.gBucket); the engine's _reach shows p^disp on K4 when k4On alone holds (engine change request
      ECR-1: DOL §10.4 / §10.5 show a K4 number only when the gate is ON and (g) holds).
AC-6  The window constants come from ctx.hc (sutr_types.derive_constants: S_p, W_cal, W_blkTau, B_max, pendingMax),
      which equal ref_s12.horizon_constants (tests). sutr_types derives B_d = max(1, round(86,400 / tf_s)); the
      max(1, .) differs from ref_s12 only above one day.
AC-7  HOLE window = the bars bar0+1 .. bar0+H that ta.highest covers on the due bar (ARCH §10.2 "(t0, t0 + H]"), read
      from M01's Phase A series holeBar (R-25/R-60); a HOLE on a non-engine bar counts. Late is tested before HOLE
      (ref_s12 D8, R-40).
AC-8  Comparisons (ARCH §20.2 R-72, superseding R-40 / ref_s12 D11's raw gate comparisons): every float operator
      compares operands rounded to nine fractional digits by default ("tv9", refcommon.cmp9): the hit rule
      (ext > P / ext < P), the gate clauses (a), (c), (d), (e), (e'), (f) (`evaluate_gate`: ref_s12's statistics,
      the clause decisions re-taken on rounded operands), clause (g) (`clause_g`) and the drift latch
      (`drift_step`). Scenario "m21_compare" = "raw" is the PineTS diagnostic (ref_s12's raw gate). The PAV, the
      sums and the IRLS are arithmetic, not comparisons [m21_compare].
AC-9  y reads the Phase A series hiH / loH at bar bar0 + H (= hiH[lag] on the resolving bar): ta.highest's Pine
      window skips na highs (refcommon window "nonna"); ref_s12 grades with a strict H-bar window ("bars"); they
      differ only when a high or low in the window is na (none in the shipped data).
AC-10 The tercile of gate clause (e) at E2 is the Phase A series m09_terc of bar t (M09 runs at E8, after E2; the series
      equals M09Out.g of the same bar). The probe's frozen g is bo.m09.g at E15. Without m09_terc in ctx.series the
      gate raises NotImplementedError (M09 Phase A missing).
AC-11 Session bucket: M12Out.sessBucket at both E2 (gate clause (e'), current bar) and E15 (frozen s). It is the
      issue bar's open against the F-23 windows (MATH F-45; sutr_sessions AI-M6), equal to ref_s12.session_bucket
      on the real windows tested.
AC-12 Probe population: M17 builds it at E10 (sutr_ranking step 5: probeCands per (side, bucket), role1 per side,
      AI-K15/K16). M21 does not re-select; it checks each candidate (state in {4, 5, 6, 11}, b = bucket_of(clamp(d)),
      at most one role-1 probe per side, the role-1 key is T_sigma's) and counts violations without repairing
      them. Without M17OutX.role1 (a plain M17Out) role 1 = the candidate that is bestUp / bestDn.
AC-13 A candidate whose pPrior is na is not issued (it has no frozen display value to grade, clause (b)); counted.
AC-14 The frozen pDisp is M21's own clamp(pPrior + shift_b) with the shifts of this bar's E2; it equals M17's
      pDispByKey (the same shifts, edge E-1); differences are counted, never adopted.
AC-15 d is frozen as M17's dAtr (unclamped; eligible candidates lie in [0.25, 6] anyway); P is Liq.price (the level,
      or a zone's near edge: ARCH §6.1).
AC-16 The pending bound 14 (ceil(H / S_p) + 1) is a size statement (ARCH §10.2), not a cap: nothing is dropped; a
      queue above it is counted (queueOver).
AC-17 Storage: M21State.blocks holds one numpy row of 144 floats per block (142 statistics, first and last issue
      bar_index, na while empty); the flat ring of ARCH §10.4 is np.concatenate(blocks) (flat_ring). acc is a numpy
      vector. blockIndex is the tau block index of each row. Both are kept in ring order (ascending index).
AC-18 Readouts (drift audit, ECE and its floor) are refreshed only on update bars (D5) and held otherwise.
AC-19 A read API called while es.m21 is None (an assembly or a test rig in which init_m21 never ran) raises
      NotImplementedError: there is no M21 state to read, the same answer the registry gives when the provider file
      is missing (sutr_ranking's p_disp documents that exception).
AC-20 Level learner input (ARCH §17.5 group 11, §10.3; VALIDATION_PLAN V-LEARN, X-LEARN): "Auto" = ON (every cell is
      NONE or RESEARCH at launch; a VALIDATED cell does not exist in SUT-R, sutr_ranking raises), "On" = ON, "Off" =
      the displayed shift is 0: f_shift returns 0.0 and the probes freeze pDisp = clamp(pPrior, 0.01, 0.99), so the
      gate grades the prior. The bucket sums, PAV shifts (record oeShift1..7) and the drift audit keep running: the
      learner's state is a Debug readout, and only the K3 / K4 readouts may change (X-LEARN).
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

import refcommon as rc  # noqa: E402  (Phase 5 common: ta.highest / ta.lowest, cmp9)
import ref_s12_calib as S12  # noqa: E402  (Phase 5 S12: the M21 statistics, imported as they are)
from sutr_types import (  # noqa: E402
    BAND_HI, BAND_LO, BLOCK_STATS, BLOCK_STRIDE, BUCKET_EDGES, GATE_SLOPE_REFRESH, K4_HALF_MIN, LIVE_TARGET_STATES,
    OE50_M, P_DISP_CLAMP, PROBE_LATE_MAX, BarOutputs, BarView, EngineState, Key, Liq, M21IssueOut, M21ResolveOut,
    M21State, NaN, Outcome, Probe, RunContext, bucket_of, isna,
)

__all__ = [
    "series_m21", "init_m21", "resolve_m21", "issue_m21", "f_shift", "f_isK4", "k4_half", "k4_half_of",
    "M21StateX", "M21ResolveOutX", "M21IssueOutX", "CalBlock", "Resolved", "state_of", "flat_ring", "audit_window",
    "option", "OPTIONS", "STATUS_KEPT", "STATUS_LATE", "STATUS_HOLE", "N_BUCKETS", "SUTR_CALIBRATION_VERSION",
]

SUTR_CALIBRATION_VERSION = "1.0.0"

N_BUCKETS = 7
STATUS_KEPT, STATUS_LATE, STATUS_HOLE = S12.KEPT, S12.LATE, S12.HOLE     # 0, 1, 2 (discard codes 1 late, 2 HOLE)
N_GROUPS = len(S12.GROUPS)                                               # all, g0-g2, s0-s3, sel, prior0
SESS_TF_MAX = 3600                                                       # (e') only on charts <= 1h (ARCH §10.5)
_LIVE = frozenset(int(s) for s in LIVE_TARGET_STATES)

# The reference's constants must be the ones sutr_types carries (one source each, checked at import).
assert S12.N_STATS == BLOCK_STATS and S12.STRIDE == BLOCK_STRIDE and S12.EDGES == BUCKET_EDGES
assert S12.M_OE == OE50_M and (S12.P_LO, S12.P_HI) == P_DISP_CLAMP and S12.LATE_MAX == PROBE_LATE_MAX
assert S12.TAU_SLOPE == GATE_SLOPE_REFRESH and S12.K4_HW_FLOOR == K4_HALF_MIN and S12.NB == N_BUCKETS

#: scenario reading switches (first value = default)
OPTIONS: Dict[str, Tuple[Any, ...]] = {
    "m21_compare": ("tv9", "raw"),          # AC-8 / R-72: hit rule and gate clauses on nine-digit rounded operands
}


def option(ctx: RunContext, name: str) -> Any:
    """The scenario value of a reading switch (OPTIONS), validated."""
    allowed = OPTIONS[name]
    v = (ctx.scenario or {}).get(name, allowed[0])
    if v not in allowed:
        raise ValueError(f"scenario {name!r} must be one of {allowed}, got {v!r}")
    return v


# =====================================================================================================================
# State
# =====================================================================================================================
class CalBlock:
    """One block of the ring (ARCH §10.4): row[0:142] the additive statistics, row[142] / row[143] the bar_index of
    the first / last issue bar of its records (na while empty). `terms` holds its per-group variance terms once
    closed."""
    __slots__ = ("idx", "row", "closed", "terms", "lastBar0", "created", "closedBar", "ordinal")

    def __init__(self, idx: int, created: int, ordinal: int) -> None:
        self.idx = int(idx)
        self.row = np.zeros(BLOCK_STRIDE)
        self.row[BLOCK_STATS] = NaN
        self.row[BLOCK_STATS + 1] = NaN
        self.closed = False
        self.terms: Optional[np.ndarray] = None
        self.lastBar0: Optional[int] = None
        self.created = int(created)
        self.closedBar: Optional[int] = None
        self.ordinal = int(ordinal)

    @property
    def vec(self) -> np.ndarray:
        return self.row[:BLOCK_STATS]

    @property
    def first(self) -> float:
        return float(self.row[BLOCK_STATS])

    @property
    def last(self) -> float:
        return float(self.row[BLOCK_STATS + 1])


def _zeros_acc() -> np.ndarray:
    return np.zeros(BLOCK_STATS)


@dataclass
class M21StateX(M21State):
    """M21State (pending FIFO, blocks, blockIndex, acc, shift, gate, discarded, evicted) plus the ring objects, the
    running variance sums, the gate state and counters (AC-17)."""
    acc: Any = field(default_factory=_zeros_acc)                     # window accumulator (numpy, 142)
    ring: List[CalBlock] = field(default_factory=list)               # ascending block index
    Q: Any = field(default_factory=lambda: np.zeros((N_GROUPS, 3)))  # closed blocks: [sum S^2, sum S N, sum N^2]
    G: int = 0                                                       # closed blocks in the window
    shiftRaw: List[float] = field(default_factory=lambda: [0.0] * N_BUCKETS)
    slope: Dict[str, Any] = field(default_factory=lambda: {"b": NaN, "ok": False, "a": NaN, "iters": 0,
                                                            "why": "not refreshed"})
    k4On: bool = False
    drift: bool = False
    lastGate: Dict[str, Any] = field(default_factory=dict)          # the last evaluate_gate result (+ readouts)
    gBucket: Dict[int, bool] = field(default_factory=lambda: {b: False for b in range(1, N_BUCKETS + 1)})
    nbSnap: List[float] = field(default_factory=lambda: [0.0] * N_BUCKETS)   # n_b at the last evaluation (AC-4)
    deffSnap: float = NaN                                                     # deff at the last evaluation (AC-4)
    lastIssueBar: Optional[int] = None
    # per-H constants (set by init_m21 from ctx.hc)
    H: int = 0
    S_p: int = 1
    W_cal: int = 0
    W_blkTau: int = 1
    B_max: int = 0
    pendingMax: int = 0
    sessApplies: bool = True
    learnerOn: bool = True                                           # AC-20: Inputs.levelLearner != "Off"
    # counters (never reset)
    cnt: Dict[str, int] = field(default_factory=lambda: {
        "issued": 0, "issueBars": 0, "resolved": 0, "discLate": 0, "discHole": 0, "blocksCreated": 0,
        "blocksClosed": 0, "evictWin": 0, "evictFull": 0, "outOfOrder": 0, "updates": 0, "slopeRefresh": 0,
        "queueMax": 0, "queueOver": 0, "naPrior": 0, "pDispMismatch": 0, "pDispUnchecked": 0, "candBadState": 0,
        "candBadBucket": 0, "candRole1Extra": 0, "candRole1NotT": 0, "candOver14": 0})


def init_m21(ctx: RunContext) -> M21StateX:
    """Pine `var` initialisation (called once before bar 0); the per-H constants from ctx.hc (AC-6)."""
    hc = ctx.hc
    return M21StateX(H=int(hc.H), S_p=int(hc.S_p), W_cal=int(hc.W_cal), W_blkTau=int(hc.W_blkTau),
                     B_max=int(hc.B_max), pendingMax=int(hc.pendingMax), sessApplies=int(ctx.tfSec) <= SESS_TF_MAX,
                     learnerOn=learner_on(ctx))


LEARNER_MODES = ("Auto", "On", "Off")


def learner_on(ctx: RunContext) -> bool:
    """AC-20: the level-learner input (ARCH §17.5 group 11): Auto and On -> the OE50 shift is shown, Off -> 0."""
    v = str(getattr(ctx.inputs, "levelLearner", "Auto"))
    if v not in LEARNER_MODES:
        raise ValueError(f"Inputs.levelLearner must be one of {LEARNER_MODES}, got {v!r}")
    return v != "Off"


def state_of(es: EngineState) -> M21StateX:
    st = es.m21
    if not isinstance(st, M21StateX):
        raise TypeError("es.m21 must come from sutr_calibration.init_m21")
    return st


def _sync_ring(st: M21StateX) -> None:
    """Keep M21State.blocks / blockIndex (the base fields) in ring order; rows are shared, so only a change of
    membership needs this."""
    st.blocks = [b.row for b in st.ring]
    st.blockIndex = [b.idx for b in st.ring]


def flat_ring(es_or_state: Any) -> np.ndarray:
    """The flat stride-144 ring of ARCH §10.4 (AC-17)."""
    st = es_or_state.m21 if isinstance(es_or_state, EngineState) else es_or_state
    return np.concatenate(st.blocks) if st.blocks else np.zeros(0)


# =====================================================================================================================
# Phase A
# =====================================================================================================================
def series_m21(ctx: RunContext) -> Dict[str, np.ndarray]:
    """hiH = ta.highest(high, H), loH = ta.lowest(low, H): the current bar included, na values skipped (Pine), na until
    H non-na values exist (refcommon.highest / lowest, window 'nonna'; AC-9)."""
    H = int(ctx.H)
    return {"hiH": np.asarray(rc.highest(np.asarray(ctx.high, dtype=np.float64), H, window="nonna"), dtype=np.float64),
            "loH": np.asarray(rc.lowest(np.asarray(ctx.low, dtype=np.float64), H, window="nonna"), dtype=np.float64)}


# =====================================================================================================================
# E2: resolution, blocks, OE50 + PAV, gate
# =====================================================================================================================
@dataclass(frozen=True)
class Resolved:
    """One probe resolved at this bar's E2: status STATUS_KEPT / STATUS_LATE / STATUS_HOLE, y (na unless kept)."""
    probe: Probe
    status: int
    y: Optional[int]
    lag: int


@dataclass
class M21ResolveOutX(M21ResolveOut):
    discLate: int = 0                          # this bar's late (> 400) discards
    discHole: int = 0                          # this bar's HOLE discards
    records: List[Resolved] = field(default_factory=list)          # every probe resolved this bar, FIFO order
    updated: bool = False                      # OE50 + gate evaluated this bar (D5)
    slopeRefreshed: bool = False
    closedNow: int = 0
    evictedWinNow: int = 0
    evictedFullNow: int = 0
    gBucket: Dict[int, bool] = field(default_factory=dict)         # clause (g) per bucket, last evaluation (AC-5)
    oeShiftRaw: List[float] = field(default_factory=lambda: [0.0] * N_BUCKETS)
    nPending: int = 0                          # after resolution
    nBlk: int = 0
    G: int = 0
    span: float = 0.0
    calK: int = 0
    calS: float = 0.0
    calSV: float = 0.0
    calV: float = NaN
    gateBits: int = 0                          # a + 2c + 4d + 8e + 16e' + 32f of the last evaluation
    ece: float = NaN
    eceFloor: float = NaN
    eceShown: bool = False
    # G4 probe exports (ARCH §20.2 R-106 items 8-9, R-113; VALIDATION_PLAN DEV-56/57 §1.3; BUILD_PLAN S12 interfaces):
    # n_b per bucket and deff of the last gate evaluation (AC-4, the inputs of clause (g) and of F-53's interval),
    # and the effective calibration window and block length (the probe's CAL_W / CAL_WBLK).
    nbSnap: List[float] = field(default_factory=lambda: [0.0] * N_BUCKETS)
    deffSnap: float = NaN
    calW: int = 0
    calWblk: float = NaN


def k4_half_of(r: Any, b: Optional[int], p: float) -> float:
    """MATH F-53 next to a shown K4 number: max(0.05, 1.96 sqrt(deff p (1 - p) / n_b)) with n_b of bucket b and deff
    of the last gate evaluation (AC-4), read from an M21ResolveOutX. na when p is na (no Reach shown: the gate is
    off, clause (g) fails or there is no target), when b is None, or when n_b <= 0 / deff is na (ref_s12 k4_interval).
    Same value as the read API k4_half(es, outcome, b, p) on the state after E2 (tests/test_r106_engine.py)."""
    if r is None or b is None or isna(p):
        return NaN
    nb = getattr(r, "nbSnap", None)
    if nb is None:
        return NaN
    return S12.k4_interval(float(p), float(nb[_bucket(b) - 1]), float(getattr(r, "deffSnap", NaN)))


def _hit(ext: float, P: float, side: int, mode: str) -> int:
    """O5 / O1 (ARCH §10.1): strict trade-through, BSL ext > P, SSL ext < P; na -> 0 (Pine comparison)."""
    if isna(ext) or isna(P):
        return 0
    if mode == "tv9":
        return int(bool(rc.cmp9(ext, ">", P) if side > 0 else rc.cmp9(ext, "<", P)))
    return int(ext > P) if side > 0 else int(ext < P)


def _c9(a: float, op: str, b: float, mode: str) -> bool:
    """A Pine float operator: False with an na operand; 'tv9' compares nine-digit rounded operands (R-72)."""
    if isna(a) or isna(b):
        return False
    if mode == "tv9":
        a, b = float(rc.round9(a)), float(rc.round9(b))
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "==": a == b}[op]


def evaluate_gate(acc: np.ndarray, Q: np.ndarray, G: int, *, span: float, g_t: float, s_t: int,
                  sess_applies: bool, slope: Dict[str, Any], prev_on: bool, mode: str = "tv9") -> Dict[str, Any]:
    """ARCH §10.5 gate (ref_s12.evaluate_gate) with the comparison mode of R-72 (AC-8). 'raw' returns ref_s12's
    result unchanged; 'tv9' keeps its statistics and re-takes every clause decision with nine-digit operands:
    (a) n > 0, k/deff >= 100, (n - k)/deff >= 100, G >= 20, span >= 1000, distinct >= 500; (c), (e), (e')
    |S|/n + u(V)/n <= 0.05 (ON) / 0.06 (hold); (d) 0.8 <= b <= 1.25 / 0.75 <= b <= 1.33; (f) not (|S_sel|/n_sel
    - u(V_sel)/n_sel > 0.05) while n_sel/deff >= 30 and V_sel is not na."""
    g = S12.evaluate_gate(acc, Q, G, span=span, g_t=g_t, s_t=s_t, sess_applies=sess_applies, slope=slope,
                          prev_on=prev_on)
    if mode == "raw":
        return g
    m = mode

    def equiv(n: float, S: float, V: float, thr: float) -> bool:
        if not _c9(n, ">", 0.0, m) or isna(V):
            return False
        return _c9(abs(S) / n + S12.u_cs(V) / n, "<=", thr, m)

    n, k, deff = float(g["n"]), float(g["k"]), float(g["deff"])
    a = bool(_c9(n, ">", 0.0, m) and not isna(deff) and _c9(k / deff, ">=", S12.A_KEFF, m)
             and _c9((n - k) / deff, ">=", S12.A_KEFF, m) and int(g["G"]) >= S12.A_G
             and _c9(float(span), ">=", float(S12.A_SPAN), m) and _c9(float(g["distinct"]), ">=", float(S12.A_ISSUE), m))
    c_on = equiv(n, float(g["S"]), float(g["V"]), S12.DELTA_ON)
    c_hold = equiv(n, float(g["S"]), float(g["V"]), S12.DELTA_OFF)
    g_ok = g_t is not None and g_t == g_t and int(g_t) in (0, 1, 2)
    if g_ok:
        e_on = equiv(float(g["n_g"]), float(g["S_g"]), float(g["V_g"]), S12.DELTA_ON)
        e_hold = equiv(float(g["n_g"]), float(g["S_g"]), float(g["V_g"]), S12.DELTA_OFF)
    else:
        e_on = e_hold = False
    if sess_applies:
        e2_on = equiv(float(g["n_s"]), float(g["S_s"]), float(g["V_s"]), S12.DELTA_ON)
        e2_hold = equiv(float(g["n_s"]), float(g["S_s"]), float(g["V_s"]), S12.DELTA_OFF)
    else:
        e2_on = e2_hold = True
    b, sok = float(g["slope_b"]), bool(g["slope_ok"])
    d_on = bool(sok and _c9(S12.SLOPE_ON[0], "<=", b, m) and _c9(b, "<=", S12.SLOPE_ON[1], m))
    d_hold = bool(sok and _c9(S12.SLOPE_OFF[0], "<=", b, m) and _c9(b, "<=", S12.SLOPE_OFF[1], m))
    nsel, ssel, vsel = float(g["n_sel"]), float(g["S_sel"]), float(g["V_sel"])
    if not isna(deff) and _c9(nsel / deff, ">=", S12.SEL_MIN, m) and not isna(vsel):
        f = not _c9(abs(ssel) / nsel - S12.u_cs(vsel) / nsel, ">", S12.DELTA_ON, m)
    else:
        f = True
    on_now = a and c_on and d_on and e_on and e2_on and f
    hold = a and c_hold and d_hold and e_hold and e2_hold and f
    k4 = hold if prev_on else on_now
    bits = (1 if a else 0) | (2 if c_on else 0) | (4 if d_on else 0) | (8 if e_on else 0) | (16 if e2_on else 0) \
        | (32 if f else 0)
    return dict(g, a=a, c=c_on, c_hold=c_hold, d=d_on, d_hold=d_hold, e=e_on, e_hold=e_hold, e2=e2_on,
                e2_hold=e2_hold, f=f, on_now=on_now, hold=hold, k4On=k4, bits=bits)


def clause_g(n_b: float, deff: float, mode: str = "tv9") -> bool:
    """(g): n_b / deff >= 150 (ref_s12.clause_g) with the operator mode of R-72."""
    if mode == "raw":
        return S12.clause_g(n_b, deff)
    return bool(not isna(deff) and _c9(n_b / deff, ">=", S12.NB_MIN, mode))


def drift_step(fired: bool, n: float, S0: float, V0: float, mode: str = "tv9") -> bool:
    """F-51 drift latch (ref_s12.drift_step) with the operator mode of R-72: fires when |S0|/n - u(V0)/n > 0,
    clears when |S0|/n < 0.01."""
    if mode == "raw":
        return S12.drift_step(fired, n, S0, V0)
    if not _c9(n, ">", 0.0, mode):
        return fired
    if not fired:
        return bool(not isna(V0) and _c9(abs(S0) / n - S12.u_cs(V0) / n, ">", 0.0, mode))
    return not _c9(abs(S0) / n, "<", S12.DRIFT_CLEAR, mode)


def _remove_block(st: M21StateX, blk: CalBlock) -> None:
    st.acc -= blk.vec
    if blk.closed:
        st.Q -= blk.terms
        st.G -= 1


def _add_record(st: M21StateX, pr: Probe, y: int, t: int) -> None:
    """ARCH §10.4: the record goes to block floor(tau0 / W_blkTau) (created on its first record, D1) and to acc."""
    idx = int(pr.tau0) // st.W_blkTau
    blk = None
    for bb in reversed(st.ring):
        if bb.idx == idx:
            blk = bb
            break
        if bb.idx < idx:
            break
    if blk is None:
        if st.ring and idx < st.ring[-1].idx:
            st.cnt["outOfOrder"] += 1
        if len(st.ring) >= st.B_max:                       # hard guard: a full ring evicts its oldest block
            old = st.ring.pop(0)
            _remove_block(st, old)
            st.cnt["evictFull"] += 1
            st.evicted += 1
        blk = CalBlock(idx, t, st.cnt["blocksCreated"])
        st.cnt["blocksCreated"] += 1
        st.ring.append(blk)
        st.ring.sort(key=lambda z: z.idx)
        _sync_ring(st)
    b0 = int(pr.bar0)
    v = S12.record_vector(int(y), float(pr.pDisp), float(pr.pPrior), int(pr.b), pr.g, int(pr.s), int(pr.role),
                          blk.lastBar0 != b0)
    blk.lastBar0 = b0
    blk.row[:BLOCK_STATS] += v
    st.acc += v
    f, la = blk.row[BLOCK_STATS], blk.row[BLOCK_STATS + 1]
    blk.row[BLOCK_STATS] = b0 if f != f else min(f, b0)
    blk.row[BLOCK_STATS + 1] = b0 if la != la else max(la, b0)


def _span(st: M21StateX) -> float:
    """D7 (R-40): max lastIssueBar - min firstIssueBar over the blocks in the window."""
    firsts = [b.first for b in st.ring if b.first == b.first]
    lasts = [b.last for b in st.ring if b.last == b.last]
    return float(max(lasts) - min(firsts)) if firsts else 0.0


def _window_V(st: M21StateX) -> float:
    return S12.group_variance(st.G, st.Q[0, 0], st.Q[0, 1], st.Q[0, 2], float(st.acc[S12.I_S]),
                              float(st.acc[S12.I_N]))


def _terc_now(ctx: RunContext, i: int) -> float:
    s = ctx.series.get("m09_terc")
    if s is None:
        raise NotImplementedError("M21 gate clause (e) needs the tercile of bar t at E2: M09's Phase A series "
                                  "'m09_terc' is missing (sutr_volatility.series_m09; AC-10)")
    return float(s[i])


def resolve_m21(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M21ResolveOutX:
    """E2 (ARCH §4.2; §10.2-§10.5): see the module docstring, steps 1-5."""
    st = state_of(es)
    t, H = bar.i, st.H
    mode = option(ctx, "m21_compare")
    S = ctx.series
    if "holeBar" not in S:
        raise NotImplementedError("M21 resolution needs M01's Phase A series 'holeBar' (MATH F-46; AC-7)")
    hole, hiH, loH = S["holeBar"], S["hiH"], S["loH"]
    out = M21ResolveOutX()
    n_res = 0
    # 1. resolve the FIFO head(s) due
    while st.pending and t - int(st.pending[0].bar0) >= H:
        pr = st.pending.popleft()
        b0 = int(pr.bar0)
        lag = t - b0 - H
        if lag > PROBE_LATE_MAX:                                         # D8: late first
            status = STATUS_LATE
        elif bool(np.any(np.asarray(hole[b0 + 1:b0 + H + 1], dtype=bool))):
            status = STATUS_HOLE
        else:
            status = STATUS_KEPT
        if status != STATUS_KEPT:
            st.discarded += 1
            if status == STATUS_LATE:
                st.cnt["discLate"] += 1
                out.discLate += 1
            else:
                st.cnt["discHole"] += 1
                out.discHole += 1
            out.records.append(Resolved(pr, status, None, lag))
            continue
        due = b0 + H                                                     # hiH[lag] read on bar t
        y = _hit(float(hiH[due]) if pr.side > 0 else float(loH[due]), float(pr.P), int(pr.side), mode)
        _add_record(st, pr, y, t)
        st.cnt["resolved"] += 1
        n_res += 1
        out.records.append(Resolved(pr, status, y, lag))
    out.nResolved = n_res
    out.nDiscarded = out.discLate + out.discHole
    # 2. close blocks (D2)
    tau = bar.tau
    ht = int(st.pending[0].tau0) if st.pending else None
    for bb in st.ring:
        if bb.closed:
            continue
        end = (bb.idx + 1) * st.W_blkTau
        if tau >= end and (ht is None or ht >= end):
            bb.closed = True
            bb.closedBar = t
            terms = S12._block_terms(bb.vec)
            bb.terms = terms
            st.Q += terms
            st.G += 1
            st.cnt["blocksClosed"] += 1
            out.closedNow += 1
    # 3. evict closed blocks that left the window (D3)
    changed = False
    while st.ring and st.ring[0].closed and t - int(st.ring[0].last) > st.W_cal:
        old = st.ring.pop(0)
        _remove_block(st, old)
        st.cnt["evictWin"] += 1
        st.evicted += 1
        out.evictedWinNow += 1
        changed = True
    if changed:
        _sync_ring(st)
    # 4. slope refresh (D6)
    if tau % GATE_SLOPE_REFRESH == 0:
        L = st.acc[S12.I_LOGIT:S12.I_LOGIT + 3 * S12.LOGIT_BINS].reshape(S12.LOGIT_BINS, 3)
        st.slope = S12.irls_slope(L[:, 0], L[:, 1], L[:, 2])
        st.cnt["slopeRefresh"] += 1
        out.slopeRefreshed = True
    # 5. OE50 + PAV, gate, drift, ECE (D5)
    if n_res > 0:
        out.updated = True
        st.cnt["updates"] += 1
        nb = st.acc[S12.I_BUCKET:S12.I_BUCKET + 3 * N_BUCKETS].reshape(N_BUCKETS, 3)
        raw, proj = S12.oe50_shifts(nb[:, 0], nb[:, 1], nb[:, 2], pav=True)
        st.shiftRaw = [float(x) for x in raw]
        st.shift = [float(x) for x in proj]
        span = _span(st)
        if bo.m12 is None:
            raise NotImplementedError("M21 gate clause (e') needs M12's session bucket at E1 (bo.m12; AC-11)")
        gate = evaluate_gate(st.acc, st.Q, st.G, span=span, g_t=_terc_now(ctx, t), s_t=int(bo.m12.sessBucket),
                             sess_applies=st.sessApplies, slope=st.slope, prev_on=st.k4On, mode=mode)
        st.k4On = bool(gate["k4On"])
        gi = S12.GI["prior0"]
        V0 = S12.group_variance(st.G, st.Q[gi, 0], st.Q[gi, 1], st.Q[gi, 2], float(st.acc[S12.I_S0]),
                                float(st.acc[S12.I_N]))
        st.drift = drift_step(st.drift, float(st.acc[S12.I_N]), float(st.acc[S12.I_S0]), V0, mode)
        pb = st.acc[S12.I_PBIN:S12.I_PBIN + 3 * S12.ECE_BINS].reshape(S12.ECE_BINS, 3)
        ece, ece_floor = S12.ece_readout(pb[:, 0], pb[:, 1], pb[:, 2], gate["deff"])
        st.nbSnap = [float(x) for x in nb[:, 0]]
        st.deffSnap = float(gate["deff"])
        st.gBucket = {b: clause_g(st.nbSnap[b - 1], st.deffSnap, mode) for b in range(1, N_BUCKETS + 1)}
        gate = dict(gate, S0=float(st.acc[S12.I_S0]), V0=V0, drift=st.drift, ece=ece, eceFloor=ece_floor,
                    eceShown=bool(st.acc[S12.I_N] >= S12.ECE_MIN_N and span >= S12.ECE_MIN_SPAN),
                    g=dict(st.gBucket), bar=t)
        st.lastGate = gate
    st.gate = {int(Outcome.O1): int(st.k4On), int(Outcome.O5): int(st.k4On)}
    # outputs (the window after this bar's E2)
    n = float(st.acc[S12.I_N])
    V = _window_V(st)
    SV = float(st.acc[S12.I_SV])
    out.k4On = st.k4On
    out.gate = {"O1": st.lastGate, "O5": st.lastGate} if st.lastGate else {}
    out.oeShift = list(st.shift)
    out.oeShiftRaw = list(st.shiftRaw)
    out.driftFired = st.drift
    out.calN = int(n)
    out.calDeff = S12.deff_of(V, SV)
    out.gBucket = dict(st.gBucket)
    out.nbSnap = list(st.nbSnap)
    out.deffSnap = float(st.deffSnap)
    out.calW = int(ctx.hc.W_cal)
    out.calWblk = float(ctx.hc.W_blk)
    out.nPending = len(st.pending)
    out.nBlk = len(st.ring)
    out.G = st.G
    out.span = _span(st)
    out.calK = int(st.acc[S12.I_K])
    out.calS = float(st.acc[S12.I_S])
    out.calSV = SV
    out.calV = V
    if st.lastGate:
        out.gateBits = int(st.lastGate["bits"])
        out.ece, out.eceFloor, out.eceShown = st.lastGate["ece"], st.lastGate["eceFloor"], st.lastGate["eceShown"]
    return out


# =====================================================================================================================
# E15: issue
# =====================================================================================================================
@dataclass
class M21IssueOutX(M21IssueOut):
    probes: List[Probe] = field(default_factory=list)   # issued this bar, FIFO order
    nPending: int = 0                                   # after the issue
    skippedNaPrior: int = 0
    candViolations: int = 0                             # AC-12 checks failed this bar (counted, not repaired)
    pDispMismatch: int = 0                              # AC-14


def _role1_keys(m17: Any) -> Dict[int, Optional[Key]]:
    r1 = getattr(m17, "role1", None)
    if isinstance(r1, dict):
        return {1: r1.get(1), -1: r1.get(-1)}
    out: Dict[int, Optional[Key]] = {}
    for s, T in ((1, m17.bestUp), (-1, m17.bestDn)):          # AC-12: plain M17Out
        out[s] = T.key() if T is not None else None
    return out


def _clamp(x: float, lo: float, hi: float) -> float:
    return min(max(x, lo), hi)


def issue_m21(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M21IssueOutX:
    """E15 (ARCH §10.2, §4.2; MATH F-45; R-20, R-64): see the module docstring."""
    st = state_of(es)
    mode = option(ctx, "m21_compare")
    warm = bool(bo.m01.warm) if bo.m01 is not None else bool(ctx.series["warm"][bar.i])
    issue = warm and bar.tau % st.S_p == 0
    out = M21IssueOutX(issueBar=issue)
    if issue:
        m17 = bo.m17
        if m17 is None:
            raise NotImplementedError("M21 issue needs M17's probe candidates at E10 (bo.m17.probeCands; AC-12)")
        st.cnt["issueBars"] += 1
        cands = m17.probeCands
        r1 = _role1_keys(m17)
        best = {1: m17.bestUp, -1: m17.bestDn}
        pdk = getattr(m17, "pDispByKey", None)
        if len(cands) > 2 * N_BUCKETS:
            st.cnt["candOver14"] += 1
            out.candViolations += 1
        role1_seen = {1: 0, -1: 0}
        g = None if bo.m09 is None or bo.m09.g is None else int(bo.m09.g)
        if bo.m12 is None:
            raise NotImplementedError("M21 issue needs M12's session bucket at E1 (bo.m12.sessBucket; AC-11)")
        s_b = int(bo.m12.sessBucket)
        for (side, b) in sorted(cands, key=lambda k: (-k[0], k[1])):
            x: Liq = cands[(side, b)]
            key = x.key()
            # AC-12 checks (counted only)
            if int(x.st) not in _LIVE:
                st.cnt["candBadState"] += 1
                out.candViolations += 1
            if isna(x.dAtr) or bucket_of(_clamp(float(x.dAtr), BAND_LO, BAND_HI), mode) != b or x.side != side:
                st.cnt["candBadBucket"] += 1
                out.candViolations += 1
            role = 1 if (r1.get(side) is not None and key == r1[side]) else 0
            if role:
                role1_seen[side] += 1
                if role1_seen[side] > 1:
                    st.cnt["candRole1Extra"] += 1
                    out.candViolations += 1
                T = best[side]
                if T is None or T.key() != key:
                    st.cnt["candRole1NotT"] += 1
                    out.candViolations += 1
            if isna(x.pPrior):                                           # AC-13
                st.cnt["naPrior"] += 1
                out.skippedNaPrior += 1
                continue
            sh = float(st.shift[b - 1]) if st.learnerOn else 0.0        # AC-20
            pd_ = _clamp(float(x.pPrior) + sh, P_DISP_CLAMP[0], P_DISP_CLAMP[1])
            if pdk is not None and key in pdk:                           # AC-14
                q = pdk[key]
                if not (q == pd_ or (isna(q) and isna(pd_))):
                    st.cnt["pDispMismatch"] += 1
                    out.pDispMismatch += 1
            else:
                st.cnt["pDispUnchecked"] += 1
            pr = Probe(side=int(side), b=int(b), key=key, P=float(x.price), d=float(x.dAtr), pDisp=pd_,
                       pPrior=float(x.pPrior), tau0=int(bar.tau), bar0=int(bar.i), issueT=int(bar.time), g=g, s=s_b,
                       role=role)
            st.pending.append(pr)
            out.probes.append(pr)
        out.nIssued = len(out.probes)
        st.cnt["issued"] += out.nIssued
        if out.nIssued:
            st.lastIssueBar = bar.i
    n = len(st.pending)
    out.nPending = n
    st.cnt["queueMax"] = max(st.cnt["queueMax"], n)
    if n > st.pendingMax:                                                # AC-16
        st.cnt["queueOver"] += 1
    return out


# =====================================================================================================================
# Read APIs (edge E-1)
# =====================================================================================================================
def _outcome(outcome: Any) -> int:
    o = int(outcome)
    if o not in (int(Outcome.O1), int(Outcome.O2A), int(Outcome.O5), int(Outcome.O6), int(Outcome.O7)):
        raise ValueError(f"unknown outcome {outcome!r}")
    return o


def _bucket(b: Any) -> int:
    if b is None or isinstance(b, bool) or int(b) != b or not 1 <= int(b) <= N_BUCKETS:
        raise ValueError(f"bucket must be 1..{N_BUCKETS}, got {b!r}")
    return int(b)


def _api_state(es: EngineState) -> M21State:
    """The M21 state a read API reads (AC-19): an M21State (M21StateX or the base type); none -> NotImplementedError
    (init_m21 did not run in this assembly, so there is no M21 to read)."""
    st = getattr(es, "m21", None)
    if st is None:
        raise NotImplementedError("M21 read API called without M21 state: es.m21 is None (init_m21 did not run in "
                                  "this assembly; AC-19)")
    if not isinstance(st, M21State):
        raise TypeError(f"es.m21 must be an M21State, got {type(st).__name__}")
    return st


def f_shift(es: EngineState, outcome: int, b: int) -> float:
    """OE50 shift of bucket b after PAV (ARCH §10.3), as of the resolutions applied at this bar's E2 (edge E-1).
    O1 and O5 read the same shift (AC-2); 0.0 until the first update (no records)."""
    o = _outcome(outcome)
    if o not in (int(Outcome.O1), int(Outcome.O5)):
        raise ValueError(f"no OE50 learner for outcome {Outcome(o).name} (ARCH §10.3, §10.6; AC-2)")
    bb = _bucket(b)
    st = _api_state(es)
    if not getattr(st, "learnerOn", True):                       # AC-20: level learner Off
        return 0.0
    return float(st.shift[bb - 1])


def f_isK4(es: EngineState, outcome: int) -> bool:
    """The gate (ARCH §10.5) for O1 / O5 at this H (one gate, AC-1); O2a is K3 only in v1 (ARCH §10.6)."""
    o = _outcome(outcome)
    if o == int(Outcome.O2A):
        return False
    if o not in (int(Outcome.O1), int(Outcome.O5)):
        raise ValueError(f"outcome {Outcome(o).name} has no K3 -> K4 gate (ARCH §10.5)")
    st = _api_state(es)
    return bool(st.k4On) if isinstance(st, M21StateX) else bool(st.gate.get(o, 0))


def k4_half(es: EngineState, outcome: int, b: int, p: float = NaN) -> float:
    """F-53: max(0.05, 1.96 sqrt(deff p (1 - p) / n_b)) with n_b and deff of the last gate evaluation (AC-4); na
    when n_b <= 0 or deff is na. p is the displayed K4 value (AC-3: README's signature lacks it)."""
    o = _outcome(outcome)
    if o not in (int(Outcome.O1), int(Outcome.O5)):
        raise ValueError(f"no K4 interval for outcome {Outcome(o).name} (ARCH §10.5)")
    bb = _bucket(b)
    if isna(p):
        raise NotImplementedError("M21 k4_half(es, outcome, b) needs the displayed probability p (MATH F-53); the "
                                  "README signature has no p (AC-3, engine change request ECR-2): call "
                                  "k4_half(es, outcome, b, p)")
    _api_state(es)
    st = state_of(es)
    return S12.k4_interval(float(p), float(st.nbSnap[bb - 1]), float(st.deffSnap))


# =====================================================================================================================
# Audit (tests, smoke)
# =====================================================================================================================
def audit_window(es_or_state: Any) -> Dict[str, Any]:
    """Recompute the window from the ring rows (ARCH §10.4 'optional full recompute'): max abs differences of acc and
    of the closed-block variance sums against their running values, G, ring order and size, first <= last."""
    st = es_or_state.m21 if isinstance(es_or_state, EngineState) else es_or_state
    acc = np.zeros(BLOCK_STATS)
    Q = np.zeros((N_GROUPS, 3))
    G = 0
    for b in st.ring:
        acc += b.vec
        if b.closed:
            Q += S12._block_terms(b.vec)
            G += 1
    idx = [b.idx for b in st.ring]
    return {"accDiff": float(np.max(np.abs(acc - st.acc))) if len(acc) else 0.0,
            "accScale": float(np.max(np.abs(acc))) if len(acc) else 0.0,
            "QDiff": float(np.max(np.abs(Q - st.Q))), "QScale": float(np.max(np.abs(Q))),
            "G": G == st.G, "sorted": idx == sorted(idx) and len(set(idx)) == len(idx),
            "size": len(st.ring) <= st.B_max, "firstLast": all(b.first <= b.last for b in st.ring),
            "synced": st.blockIndex == idx and len(st.blocks) == len(st.ring)
            and all(r is b.row for r, b in zip(st.blocks, st.ring)),
            "pav": all(st.shift[j] >= st.shift[j + 1] for j in range(N_BUCKETS - 1))}
