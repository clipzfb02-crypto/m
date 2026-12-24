"""start_point_check: the start-point checker for P6-S1 / VP-R3 / AC-5 (OFFLINE_TOOLCHAIN T5).

P6-S1 in force (tool 3.0; VALIDATION_PLAN §3.4 as amended by DEV-3, DEV-48, DEV-50, DEV-52…DEV-57; rule 'dev56'):
    - Targets: ARCH §20.2 R-67 / R-68 (DEV-50 as corrected by DEV-52), unchanged; Dist by R-68's seed-law class, with
      ARCH §20.2 R-119's floor (every R-68 tolerance tau also read as max(tau, E), q = 1e-10) reported beside the
      frozen reading, never replacing it, with the bars where E > tau.
    - "DOL side −1/0/+1 [K2·L4]" (dolSide): the target class; a disagreement is attributed only as carried hold state
      (DEV-56 (i)-(iii), R-19's hold replayed on each run's own leadSide and target presence); the 2% cap is read
      only on whole-file pairs (DEV-55, else NOT APPLICABLE, never passed); an equal-target leadSide difference stays
      unattributed (DEV-57) and every such bar is listed.
    - M20 (Range q10/q90, Range coverage, the probe's M20 fields): tail-only; binds only when the later run's k = H
      rings are full and have been full for >= N_cov·S + H bars at the first tail bar, else "PASS (M20 NOT RUN)",
      never PASS (exit 4); `aggregate` reads the clause over pairs (every binding pair passes, >= 1 binds per SUT).
    - Vol percentile (and the Hys-B state where exported) tail-only (DEV-47); Draw Score DEV-53…DEV-55; K4 DEV-48.
    - Marker event, state, stop and CRR′: OUT OF SCOPE (DEV-56), never PASS. The DEV-49 attribution and DEV-50's
      Markers clause below are the LEGACY rule, run only with --legacy / rule='legacy' (or 'auto' on a pair that
      exports neither dolSide nor leadSide, labelled LEGACY), kept for history.
    - Tool 3.1, in force with --hold r142 (default): the shown target and "DOL side" are graded under R-142. A
      disagreement is attributed to "hold phase (R-142)" only under R-148's three conditions (hold_episodes); a replay
      mismatch on any bar fails the class (PC-HOLD1); a run without the hold fields is NOT RUN (DEV-73). The dolSide
      item above is then replaced; it applies with --hold r19 only. DEV-66's side-flip rate is reported, never gated.
Readings where the text is silent are SP-35 ... SP-39 in README.md.

LEGACY (superseded by DEV-56): ARCH §20.2 R-65, R-67 and R-68 (VALIDATION_PLAN DEV-49, DEV-50, DEV-52).

Given two runs of the same system on the same data, the later run started at a later chart bar, this tool computes
for each P6-S1 output (marker event, state, stop, CRR′, targets):
    - the agreement over the last 1,000 compared bars (gated at >= 98%, every disagreement counted);
    - `bars_to_converge` (last disagreeing bar + 1 - the later start), over all disagreements, over the attributed
      ones and over the unattributed ones; the strict 2·H rule gates the unattributed ones;
    - the attributed disagreements separately (count, bars_to_converge, episodes, longest episode, causes, and per
      cause the same items);
    - for the target prices, R-67's 2% cap on the attributed disagreements other than W (gated).
It also runs the two P6-S1 identity checks: Draw Score identical on the last 1,000 bars (VP W9, DEV-3) and
"K4 gate on" identical there where both runs hold >= 2·W_cal + H + 513 bars before that window, else NOT RUN
(DEV-48, ARCH §20.2 R-39), and, given the unmodified copy's report, R-67's planted-control criterion (DEV-52).

Contract
    ARCH §20.2 R-65 and VALIDATION_PLAN DEV-49 (marker event, state, stop, CRR′); ARCH §20.2 R-67, R-68 and R-93 and
    VALIDATION_PLAN DEV-50 as corrected by DEV-52 (targets, ATR-unit distances, the marker clause, the controls);
    DEV-48 (K4); VALIDATION_PLAN §3.4 P6-S1 procedure (>= W_cal + H + 513 bars after the larger skip); the harness's
    `repaint_test.mjs --mode start` for the comparison (`same()`, 1e-9 relative, na == na) and `bars_to_converge`.
    The same rule binds SUT-R, VP-R3, AC-5 and the milestone gate after S9, S14 and S20. This is an independent
    implementation written from the ARCH and VALIDATION_PLAN text; readings where the text is silent are SP-1 ... SP-15
    in ../ref/notes/start_point.md (R-65) and SP-16 ... SP-27 in README.md (R-67 / R-68).

Attribution, R-65 / DEV-49 (marker event, state, stop, CRR′)
    - A marker-event disagreement at emission bar e (qualifying bar q = e in FAST, q = e - 1 in BALANCED) is
      attributed when, on q or on e, the run without that marker shows plot 17 = N0, N5, N7, N8, N15, N16 or N19;
      or when the two runs differ, on q or on e, in the V check's history-dependent parts: Hys-B in or out of
      {EXPANDED, WARMUP}, or the cone status allowed or not by "Range needed". N18 never attributes. R-67 (from
      S14) adds: or when, on q or e, the target of the marker's side disagrees and that disagreement is P, U or S.
    - A state disagreement on t is attributed when a marker-event disagreement lies in [t - H - 1, t].
    - A stop or CRR′ disagreement on t is attributed when either run is LIVE on t (plot 1 != 0) and a marker-event
      disagreement lies in [t - H - 1, t].
    - For these windows every bar before the later run's first bar counts as a marker-event disagreement.

Attribution, R-67 / DEV-50 / DEV-52 (target prices; T0 = the later run's first bar, j = a later-run bar)
    - W: j < 13.
    - P: a selection input (displayed target, nearest in-band live candidate, 2-bar challenger; R-93) of either run,
      on j or j - 1, with wS < T0, that (i) has no member of the other run's near set on that bar equal on (src,
      kind, price, state) (never the key; an overflowed near set fails closed) and (ii) is live by the holding
      run's own bars from its arrival (or that run's first bar, if later) to j, from OHLC. A chart-sourced object
      with wS < T0 in the later run is a defect, never P.
    - U: a recorded R-53 decision (ejection q > 15·atrE; registry or park re-entry q <= 10·atrE, re-entry on a bar
      where both runs ran it) of one run that the other run, which ran the same pass and recorded no such decision,
      would not take with its own unit; both runs' exported units equal the ones recomputed from OHLC from each
      run's first bar (1e-9 relative), and the record's u is the deciding run's atrE. The object is then a cause on
      every bar where it is a selection input of either run, while the run that kept it still holds it.
    - S: <= 2 bars after a W, P or U bar of the same episode (an S bar opens no window).
    - A "swept" plot on j is attributed iff its price plot on j - 1 is.
    - Fail-closed: an unrecorded decision or a near-set overflow attributes nothing. Cap: the attributed bars
      other than W are <= 2% of the compared bars with j >= 13, per plot and run pair.
Seed-law class, R-68 (ATR-unit float plots X = N/U; here "Dist ▲/▼ ATR [L2]", U = ATR14)
    - Where the side's target disagrees on j, X takes its verdict. Else X is attributed iff, per run, X =
      abs(P - C)/U within 1e-9·max(1, |X|) with U recomputed from OHLC and equal to the exported unit (1e-9); the
      difference D_j = U_L - U_F satisfies D_j = alpha·D_(j-1) within 1e-9·U_F (alpha 13/14 from later bar 14 for
      ATR14, 0.995 from bar 200 for ATR200, atrE by its active branch); and j < n* <= ceiling (324 / 4,793).

Inputs (one per run; file paths or dicts)
    - SUT-R: the dict `sutr_engine.run()` returns (`records` by field name, `meta` with H, mode, inputs.rangeNeeded,
      hc.W_cal), or a JSON / JSON.gz dump of it (`sutr_dump`, which also stores the start offset `meta.skip` and,
      given the candles, the run's own OHLC and bar times as `ohlc`).
    - PineTS (`run_pinets.mjs --out`, with the probe appended): `plots` by title (README "The per-bar record" titles,
      mapped to field names by TITLE_TO_FIELD), `times`, `meta.skip`. Na is null there.
    - Or a plain {field: [values]} mapping.
    - OHLC and bar times (R-67 P(ii) and U, R-68): the runs' `ohlc`, or `ohlc=` / `--ohlc` for the data file.
    Fields read: markEvt, sgState, stop, crrP, tgtUp, tgtDn, dUp, dDn, reasonCode, vState, coneStatus; dsUp, dsDn and
    k4On for the identity checks; for R-67 the R-93 export (r67T*, r67C*, r67K*, r67Near*, r67NearOvf*, r67Dec,
    r67DecOvf, r67ReRan, r67EjRan) and the units atr14, atr200, atrE; `engine` when present. vState numbers are the
    exported codes of ARCH §20.2 R-73 (WARMUP -1 ... EXPANDED 2, sutr_types.vstate_code), coneStatus numbers
    SUT-R's (ConeStatus; integration A-42); a probe with other numbers passes its mapping (`Codes`).

Bars are indexed in the earlier run's bars (i); the later run's bar j = i - d, d = later start - earlier start.

Run (preparation only: do not run it on real data before Phase 6 reads P6-S1; VALIDATION_PLAN is frozen):
    $PY -I apex/APEX_TESTS/phase6/tools/start_point_check.py EARLY.json LATE.json --H 60 --mode FAST --out REPORT.json
    exit 0 = PASS, 1 = FAIL, 3 = INCOMPLETE (nothing failed, but a precondition or the K4 identity is NOT RUN),
    2 = input error. With --clean CLEAN_REPORT.json (a planted control): 0 = the control FAILS as R-67 requires,
    1 = the control passes (stop and return to the architect), 2 = input error.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import gzip
import json
import math
import os
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from fractions import Fraction
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.normpath(os.path.join(HERE, "..", "ref"))
for _p in (REF_DIR, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sutr_types import (ConeStatus, KD_RNG_H, KD_RNG_L, LIFE_ZONE_KINDS, Mode, Reason, SRC_IMB,  # noqa: E402
                        SRC_RANGE, SRC_SWING, SRC_SWING_INT, VState, WARMUP_BARS, vstate_code)

from hold_replay import HoldReplay, missing_titles, required_titles  # noqa: E402  (R-142 replay)

TOOL_VERSION = "3.2"
RULE = ("ARCH §20.2 R-65 / VALIDATION_PLAN DEV-49 (P6-S1 as amended by DEV-3; §1.3 as amended by DEV-47); "
        "targets ARCH §20.2 R-67 / R-68 / R-93 (DEV-50 as corrected by DEV-52); DEV-48 / R-39 for K4; VP W9 for "
        "Draw Score")
RULE_DEV56 = ("VALIDATION_PLAN §3.4 P6-S1 as amended by DEV-3, DEV-48, DEV-50, DEV-52…DEV-57 (DEV-49 superseded; the "
              "DEV-50 Markers clause void): targets R-67 / R-68 (DEV-50, DEV-52, read per DEV-55); the shown target "
              "and 'DOL side' under R-142 with ARCH §20.2 R-148's hold phase class (DEV-73, DEV-74); M20 tail-only with the binding rule; Vol percentile tail-only (DEV-47); "
              "Draw Score DEV-53…DEV-55 (R-94); K4 DEV-48 / DEV-54; R-119 floor reported beside R-68")

#: The target rule in force (ARCH §20.2 R-67 typed provenance attribution with the 2% cap and the R-68 seed-law
#: class; VALIDATION_PLAN DEV-50 as corrected by DEV-52), implemented by `attribute_targets()`.
TARGET_RULE = "R-67/R-68 (DEV-50, DEV-52)"
TARGET_RULE_FINAL = True

#: plot 17 codes that attribute a marker disagreement (R-65, DEV-49); N18 never attributes
ATTR_CODES: frozenset = frozenset(int(c) for c in (Reason.N0_WARMUP, Reason.N5_VOL_EXPANDED, Reason.N7_NO_RANGE,
                                                   Reason.N8_H_TOO_SHORT, Reason.N15_LEVEL_MARKED,
                                                   Reason.N16_COOLDOWN, Reason.N19_SCENARIO_LIVE))
assert int(Reason.N18_CONFIRMING) not in ATTR_CODES

HOLD_CAUSE = "hold phase (R-142)"      # ARCH §20.2 R-148's one cause of a shown-target disagreement
TAIL = 1000            # P6-S1: the last 1,000 bars
MIN_AGREE = 0.98       # P6-S1: >= 98% agreement
TOL = 1e-9             # harness same(): relative 1e-9, na == na

#: P6-S1 outputs -> the record fields compared for each (the targets group: SP-1 in notes/start_point.md)
OUTPUTS: Dict[str, Tuple[str, ...]] = {
    "marker": ("markEvt",),
    "state": ("sgState",),
    "stop": ("stop",),
    "crrP": ("crrP",),
    "targets": ("tgtUp", "tgtDn", "dUp", "dDn"),
}
AUX_FIELDS = ("reasonCode", "vState", "coneStatus")
DS_FIELDS = ("dsUp", "dsDn")
K4_FIELD = "k4On"

#: README "The per-bar record" plot titles of the fields this tool reads (titles provisional, AI-R6)
TITLE_TO_FIELD: Dict[str, str] = {
    "APEX state −1/0/+1 [L4]": "sgState",
    "APEX marker event −1/0/+1 [L4]": "markEvt",
    "Target ▲ price [L1]": "tgtUp",
    "Target ▼ price [L1]": "tgtDn",
    "Dist ▲ ATR [L2]": "dUp",
    "Dist ▼ ATR [L2]": "dDn",
    "Draw Score ▲ [K2·L4]": "dsUp",
    "Draw Score ▼ [K2·L4]": "dsDn",
    "Stop price [L3]": "stop",
    "CRR′ [L2]": "crrP",
    "Vol percentile [L2]": "volPct",
    "Reason code N [—]": "reasonCode",
    "K4 gate on [—]": "k4On",
    "_p up formT": "tgtFormTUp",
    "_p dn formT": "tgtFormTDn",
    "_p ATR14": "atr14",
    "_p Hys-B": "vState",
    "_p cone status": "coneStatus",
    # DEV-56 / DEV-57 (R-106 items 5, 8, 9): the DOL side plot, the hold probe and the M20 data-window and probe fields
    "DOL side −1/0/+1 [K2·L4]": "dolSide",
    "_p leadSide": "leadSide",
    "_p czCh": "czCh",
    "_p czChSide": "czChSide",
    "_p pUp": "pPriorUp",
    "_p pDn": "pPriorDn",
    "Range q10 at H [L2]": "rangeQ10",
    "Range q90 at H [L2]": "rangeQ90",
    "Range coverage [R]": "covHat",
    "_p q10H": "q10H",
    "_p q50H": "q50H",
    "_p q90H": "q90H",
    "_p EM_H": "emH",
    "_p M_Hg": "mHg",
    "_p nH g0": "nH0",
    "_p nH g1": "nH1",
    "_p nH g2": "nH2",
    "_p covN": "covN",
    "_p covIn": "covIn",
    "_p covBelow": "covBelow",
    "_p covAbove": "covAbove",
    "_p FQS": "fqs",
    # the S20 probe's titles of the same fields (apex/validation/stress/contracts/apex.json, the naming source). The
    # R-148 hold fields keep their contract titles (hold_replay.py); the R-96 exact titles are the field names already
    "t5 leadSide": "leadSide",
    "t5 pUp": "pPriorUp",
    "t5 pDn": "pPriorDn",
    "t5 vState": "vState",
    "t5 m20 st": "coneStatus",
    # R-87 / DEV-82: this probe exports the quantiles of the tercile ring R_{H,g}, not the displayed band ("_p q10H")
    "t5 m20 q10H": "q10Ring",
    "t5 m20 q50H": "q50Ring",
    "t5 m20 q90H": "q90Ring",
    "t5 m20 M_Hg": "mHg",
    "t5 m20 EM_H": "emH",
    "t5 m20 nH0": "nH0",
    "t5 m20 nH1": "nH1",
    "t5 m20 nH2": "nH2",
    "t5 m20 nCov": "covN",
    "t5 m20 nIn": "covIn",
    "t5 m20 nBel": "covBelow",
    "t5 m20 nAbv": "covAbove",
    "t5 m20 FQS": "fqs",
}
#: settings a probe exports as constant plots; they fill the run's H and W_cal and must agree with its meta
H_TITLE, WCAL_TITLE = "t5 m20 H", "t5 CAL_W"
#: record-name aliases (SUT-R before G4 named the R-19 hold side `classicSide`; it is "DOL side" since G4)
FIELD_ALIASES: Dict[str, str] = {"classicSide": "dolSide", "pUp": "pPriorUp", "pDn": "pPriorDn"}

RANGE_PROV = "Provisional allowed"
RANGE_FULL = "Full"

# ---- R-67 / R-68 constants ------------------------------------------------------------------------------------------
W_BARS = 13                    # R-67 W: later bar j < 13 (the later run's ATR14 is na)
S_BARS = 2                     # R-67 S: <= 2 bars after a W, P or U bar of the same episode
CAP_SHARE = Fraction(2, 100)   # R-67 cap: attributed bars other than W <= 2% of the compared bars j >= 13
EJECT_K = 15                   # R-53 / DOL §3.4: ejection abs(P - C) > 15·atrE
REENTRY_K = 10                 # R-53 / DOL §3.5: re-entry abs(P - C) <= 10·atrE
UNIT_TOL = 1e-9                # exported unit == recomputed (1e-9 relative); the seed law within 1e-9·U_F
RULE_REG, RULE_PARK, RULE_EJECT = 1, 2, 3          # R-93 decision rule codes

#: R-93 export tuples (element order = sutr_engine.R67_SEL_FIELDS / R67_NEAR_FIELDS / R67_DEC_FIELDS). A selection
#: input may carry three optional trailing elements no export writes yet (SP-20): the arrival time aT and the
#: zone's original range oTop / oBot; when present, P(ii) starts at aT and tests zones at CE exactly.
SEL_FIELDS = ("kind", "keyTk", "formT", "wS", "state", "price", "src")
SEL_OPTIONAL = ("aT", "oTop", "oBot")
NEAR_FIELDS = ("src", "kind", "state", "price")
DEC_FIELDS = ("kind", "keyTk", "formT", "rule", "q", "u")
X_KIND, X_KEYTK, X_FORMT, X_WS, X_STATE, X_PRICE, X_SRC, X_AT, X_OTOP, X_OBOT = range(10)
N_SRC, N_KIND, N_STATE, N_PRICE = range(4)
D_KIND, D_KEYTK, D_FORMT, D_RULE, D_Q, D_U = range(6)
SLOTS = ("T", "C", "K")        # displayed target, nearest in-band live candidate, 2-bar challenger
R67_SIDE_FIELDS: Dict[int, Dict[str, str]] = {
    1: {"T": "r67TUp", "C": "r67CUp", "K": "r67KUp", "near": "r67NearUp", "ovf": "r67NearOvfUp"},
    -1: {"T": "r67TDn", "C": "r67CDn", "K": "r67KDn", "near": "r67NearDn", "ovf": "r67NearOvfDn"},
}
R67_BAR_FIELDS = ("r67Dec", "r67DecOvf", "r67ReRan", "r67EjRan")
#: R-93 counts (n per side, m per bar). Optional inputs: when a run carries them, a count that differs from the
#: exported slots makes that export unrecorded (R-93 "n > K" / "m > M": not every member or decision is recorded).
R67_NEAR_COUNT: Dict[int, str] = {1: "r67NearNUp", -1: "r67NearNDn"}
R67_DEC_COUNT = "r67DecN"
UNIT_FIELDS = ("atr14", "atr200", "atrE")
RUNS = ("earlier", "later")


@dataclass(frozen=True)
class UnitLaw:
    """An RMA-seeded unit (R-68): RMA length, decay alpha, first later bar with a value, first later bar of the
    recursion D_j = alpha·D_(j-1), and the ceiling on n*."""
    length: int
    alpha: float
    first: int
    law_from: int
    ceiling: int


def n_star_ceiling(first: int, alpha: float, ratio: float = 10.0, tol: float = UNIT_TOL) -> int:
    """R-68: first + ceil(ln(ratio / tol) / ln(1 / alpha)) (a seed error of at most `ratio` times the unit)."""
    return first + math.ceil(math.log(ratio / tol) / math.log(1.0 / alpha))


UNIT_LAWS: Dict[str, UnitLaw] = {
    "atr14": UnitLaw(14, 13.0 / 14.0, 13, 14, 324),
    "atr200": UnitLaw(200, 0.995, 199, 200, 4793),
}
assert all(n_star_ceiling(u.first, u.alpha) == u.ceiling for u in UNIT_LAWS.values())


@dataclass(frozen=True)
class TargetRole:
    """How a field of the targets output is attributed.
    kind 'price': R-67 W/P/U/S on the selection inputs of `side` (Liq.side +1 / -1; 0 = both sides);
    kind 'swept': R-67 "'Swept DOL Price' on j is attributed iff 'DOL Price' on j - 1 is" (`price` names that plot);
    kind 'dist': R-68 seed-law class X = abs(P - C)/U, `price` the side's target plot, `unit` in UNIT_FIELDS."""
    kind: str
    side: int = 0
    price: Optional[str] = None
    unit: Optional[str] = None


DEFAULT_ROLES: Dict[str, TargetRole] = {
    "tgtUp": TargetRole("price", 1),
    "tgtDn": TargetRole("price", -1),
    "dUp": TargetRole("dist", 1, "tgtUp", "atr14"),       # ARCH §13.6 5: abs(P - C)/ATR14 (MATH F-04)
    "dDn": TargetRole("dist", -1, "tgtDn", "atr14"),
}
_ROLE_RANK = {"price": 0, "swept": 1, "dist": 2}


class InputError(ValueError):
    """The two runs cannot be compared (missing field, misaligned bars, inconsistent H / mode)."""


# =====================================================================================================================
# 1. Values: na and the harness comparison
# =====================================================================================================================


def isna(v: Any) -> bool:
    """Pine na: None (JSON null, SUT-R int/object na) or a float NaN."""
    return v is None or (isinstance(v, float) and math.isnan(v))


def same(a: Any, b: Any, tol: float = TOL) -> bool:
    """`repaint_test.mjs` same(): na == na; numbers |a - b| <= tol·max(1, |a|, |b|); anything else by equality."""
    if isna(a):
        return isna(b)
    if isna(b):
        return False
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        a, b = float(a), float(b)
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


def rel_eq(a: Any, b: Any, tol: float = UNIT_TOL) -> bool:
    """R-67 / R-68 unit equality: na == na, else |a - b| <= tol·max(|a|, |b|) (1e-9 relative, no floor)."""
    if isna(a) or isna(b):
        return isna(a) and isna(b)
    a, b = float(a), float(b)
    return abs(a - b) <= tol * max(abs(a), abs(b))


def as_int(v: Any) -> Optional[int]:
    """An integer code (plot 17, vState, coneStatus, plot 1-2) or None for na; 5.0 -> 5."""
    if isna(v):
        return None
    f = float(v)
    if not f.is_integer():
        raise InputError(f"non-integer code value {v!r}")
    return int(f)


def side_of(v: Any) -> int:
    """Plot 1 / plot 2 value as a side: +1, -1, or 0 (0 and na: no marker / not LIVE)."""
    x = as_int(v)
    return 0 if x is None else (1 if x > 0 else (-1 if x < 0 else 0))


def _f(v: Any) -> float:
    return math.nan if isna(v) else float(v)


# =====================================================================================================================
# 2. Inputs
# =====================================================================================================================


@dataclass
class Codes:
    """Numbers of the probe-only states (SUT-R's by default; integration A-42: the comparison layer must map) and
    the R-50 kind / source numbers R-67 reads (built S3 constants, the same in SUT-R and SUT-P)."""
    vstate_block: frozenset = frozenset({vstate_code(VState.WARMUP), vstate_code(VState.EXPANDED)})   # §12.2; R-73
    cone_allowed_prov: frozenset = frozenset({int(ConeStatus.PROVISIONAL), int(ConeStatus.NORMAL)})  # default input
    cone_allowed_full: frozenset = frozenset({int(ConeStatus.NORMAL)})               # "Range needed" = Full
    # U0 and NONE are never allowed (§12.2; R-47 "U0 fails N7 in both Range needed settings")
    #: R-67 "chart-sourced" (SP-17): sources whose detection reads the chart's own bars (swing, internal swing, NR7
    #: range, chart imbalance) and the NR7 range-edge kinds; also any object with wS < formT (R-93: only a chart
    #: swing, time[i - 5], or a chart FVG, time[t - 2], has a window start before its formT)
    chart_srcs: frozenset = frozenset({SRC_SWING, SRC_SWING_INT, SRC_RANGE, SRC_IMB})
    chart_kinds: frozenset = frozenset({KD_RNG_H, KD_RNG_L})
    #: R-67 (ii) zones (delivery at CE, DOL Z1-Z6): KD 2-5; range edges and KD_GAP follow the point rules (R-56)
    zone_kinds: frozenset = frozenset(int(k) for k in LIFE_ZONE_KINDS)


@dataclass
class Run:
    """One run's per-bar record, normalised to field name -> list."""
    rec: Dict[str, List[Any]]
    n: int
    times: Optional[List[Any]] = None
    skip: Optional[int] = None
    H: Optional[int] = None
    mode: Optional[str] = None
    range_needed: Optional[str] = None
    w_cal: Optional[int] = None
    label: str = ""
    ohlc: Optional[Dict[str, List[float]]] = None      # the run's own bars: time, open, high, low, close
    first_time: Optional[int] = None
    meta: Dict[str, Any] = field(default_factory=dict)  # the run's meta as loaded (dsCount, priorStatic, sutr_version)
    kind: str = "plots"                                 # "records" (SUT-R run() shape), "plots" (PineTS) or "mapping"


def _open_json(path: str) -> Any:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _norm_mode(m: Any) -> Optional[str]:
    if m is None:
        return None
    if isinstance(m, int) and not isinstance(m, bool):
        return Mode(m).name
    s = str(m).strip().upper()
    if s not in ("FAST", "BALANCED"):
        raise InputError(f"unknown mode {m!r} (FAST or BALANCED)")
    return s


def _norm_range(r: Any) -> Optional[str]:
    if r is None:
        return None
    s = str(r).strip().lower()
    if s == "full":
        return RANGE_FULL
    if s.startswith("provisional"):
        return RANGE_PROV
    raise InputError(f"unknown 'Range needed for markers' value {r!r} ('{RANGE_PROV}' or '{RANGE_FULL}')")


def _time_ms(v: Any) -> int:
    """A bar time as epoch ms: an int / float, a numpy datetime64, a pandas Timestamp or an ISO 8601 string (UTC)."""
    if isinstance(v, (bool, np.bool_)):
        raise InputError(f"bad bar time {v!r}")
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        if math.isnan(v):
            raise InputError("na bar time")
        return int(v)
    if isinstance(v, np.datetime64):
        return int(v.astype("datetime64[ms]").astype(np.int64))
    if hasattr(v, "value") and hasattr(v, "tz_localize"):          # pandas Timestamp (ns)
        return int(v.value // 1_000_000)
    s = str(v).strip()
    try:
        return int(s)
    except ValueError:
        pass
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise InputError(f"bad bar time {v!r}") from None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(round(dt.timestamp() * 1000))


def ohlc_columns(src: Any) -> Dict[str, List[Any]]:
    """{time, open, high, low, close} lists from a DataFrame, a {column: list} mapping, a list of bar dicts or a
    path (.json / .json.gz holding one of those; .csv / .csv.gz with a header). `openTime` is read as time."""
    if isinstance(src, str):
        if src.endswith((".csv", ".csv.gz")):
            op = gzip.open if src.endswith(".gz") else open
            with op(src, "rt", encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            return ohlc_columns(rows)
        return ohlc_columns(_open_json(src))
    if hasattr(src, "columns") and hasattr(src, "to_dict"):         # pandas DataFrame
        tcol = "openTime" if "openTime" in src.columns else "time"
        return {"time": list(src[tcol]), **{k: [float(x) for x in src[k]] for k in ("open", "high", "low", "close")}}
    if isinstance(src, Mapping):
        if "ohlc" in src and isinstance(src["ohlc"], (Mapping, list)):
            return ohlc_columns(src["ohlc"])
        tkey = "openTime" if "openTime" in src else "time"
        miss = [k for k in (tkey, "open", "high", "low", "close") if k not in src]
        if miss:
            raise InputError(f"OHLC: missing columns {miss}")
        return {"time": list(src[tkey]), **{k: list(src[k]) for k in ("open", "high", "low", "close")}}
    rows = list(src)
    if rows and not isinstance(rows[0], Mapping):
        raise InputError("OHLC: expected a mapping of columns or a list of bar dicts")
    tkey = "openTime" if rows and "openTime" in rows[0] else "time"
    return {"time": [r[tkey] for r in rows], **{k: [r[k] for r in rows] for k in ("open", "high", "low", "close")}}


def _norm_ohlc(src: Any, label: str = "") -> Dict[str, List[Any]]:
    cols = ohlc_columns(src)
    n = len(cols["time"])
    if any(len(cols[k]) != n for k in ("open", "high", "low", "close")):
        raise InputError(f"{label}: OHLC columns have different lengths")
    return {"time": [_time_ms(t) for t in cols["time"]],
            **{k: [_f(x) for x in cols[k]] for k in ("open", "high", "low", "close")}}


#: Flattened R-93 export of a numeric-plot probe (PineTS `plots` hold numbers only; tools/README.md "Probe export
#: contract"): a selection input F (r67TUp ... r67KDn) as plots "F.<element>" over SEL_FIELDS (+ SEL_OPTIONAL), na
#: "F.kind" = None; a near set F (r67NearUp / Dn) as "F.<k>.<element>" over NEAR_FIELDS for k < r67NearN<side>,
#: None when r67NearOvf<side> is 1; the decision records as "r67Dec.<k>.<element>" over DEC_FIELDS for k < r67DecN,
#: None when r67DecOvf is 1. Rebuilt into the tuples SUT-R exports natively (`unflatten_r93`).
FLAT_SEL = tuple(f"r67{x}{s}" for s in ("Up", "Dn") for x in ("T", "C", "K"))
FLAT_NEAR = {"r67NearUp": ("r67NearNUp", "r67NearOvfUp"), "r67NearDn": ("r67NearNDn", "r67NearOvfDn")}
FLAT_INT = {"kind", "keyTk", "formT", "wS", "state", "src", "rule", "aT"}


def _flat_val(name: str, v: Any) -> Any:
    if v is None or isna(v):
        return None
    return int(v) if name in FLAT_INT else float(v)


def unflatten_r93(rec: Dict[str, List[Any]]) -> Dict[str, List[Any]]:
    """Rebuild the R-93 tuple fields from a probe's flattened numeric plots (FLAT_* contract), in place; fields
    already present as tuples are left alone. Returns rec."""
    n = len(next(iter(rec.values()))) if rec else 0
    for f in FLAT_SEL:
        if f in rec or f"{f}.kind" not in rec:
            continue
        els = [e for e in SEL_FIELDS + SEL_OPTIONAL if f"{f}.{e}" in rec]
        miss = [e for e in SEL_FIELDS if e not in els]
        if miss:
            raise InputError(f"flattened {f}: missing plots {[f'{f}.{e}' for e in miss]}")
        rec[f] = [None if isna(rec[f"{f}.kind"][t]) else
                  tuple(_flat_val(e, rec[f"{f}.{e}"][t]) for e in els) for t in range(n)]

    def slots(f: str, fields: Tuple[str, ...], cnt: str, ovf: str) -> Optional[List[Any]]:
        if f in rec or f"{f}.0.{fields[0]}" not in rec:
            return None
        if cnt not in rec or ovf not in rec:
            raise InputError(f"flattened {f}: needs {cnt} and {ovf}")
        out: List[Any] = []
        for t in range(n):
            if as_int(rec[ovf][t]):
                out.append(None)
                continue
            m = as_int(rec[cnt][t]) or 0
            try:
                out.append(tuple(tuple(_flat_val(e, rec[f"{f}.{k}.{e}"][t]) for e in fields) for k in range(m)))
            except KeyError as ex:
                raise InputError(f"flattened {f}: bar {t} has {m} members but no plot {ex}") from None
        return out

    for f, (cnt, ovf) in FLAT_NEAR.items():
        v = slots(f, NEAR_FIELDS, cnt, ovf)
        if v is not None:
            rec[f] = [None if x is None else tuple(sorted(x)) for x in v]
    v = slots("r67Dec", DEC_FIELDS, "r67DecN", "r67DecOvf")
    if v is not None:
        rec["r67Dec"] = v
    return rec


def _setting(rec: Mapping[str, Sequence[Any]], title: str, meta_v: Any, what: str, label: str) -> Optional[int]:
    """A run setting from its meta, else from the probe's constant plot; the two must agree and the plot be constant."""
    v = None if meta_v is None else int(meta_v)
    if title in rec:
        seen = {as_int(x) for x in rec[title]} - {None}
        if len(seen) > 1:
            raise InputError(f"{label}: {title!r} is not constant over the run: {sorted(seen)[:5]}")
        if seen:
            x = seen.pop()
            if v is not None and v != x:
                raise InputError(f"{label}: meta {what} {v} but {title!r} exports {x}")
            v = x
    return v


def load_run(src: Any, label: str = "", title_map: Optional[Mapping[str, str]] = None) -> Run:
    """A run from a path (.json / .json.gz), a SUT-R `run()` dict, a PineTS export dict or a {field: list} mapping.
    An `ohlc` entry (top level or meta) gives the run's own bars (time, open, high, low, close)."""
    d = _open_json(src) if isinstance(src, str) else src
    if not isinstance(d, Mapping):
        raise InputError(f"{label or src}: not a mapping")
    tmap = dict(TITLE_TO_FIELD)
    tmap.update(title_map or {})
    meta = dict(d.get("meta") or {})
    if isinstance(d.get("records"), Mapping):
        rec = {str(k): list(v) for k, v in d["records"].items()}
        for k, v in (d.get("plots") or {}).items():      # the contract titles a record run carries as plots (R-148)
            if str(k).startswith("t5 ") and str(k) not in rec:
                rec[str(k)] = list(v)
    elif isinstance(d.get("plots"), Mapping):
        rec = unflatten_r93({tmap.get(str(k), str(k)): list(v) for k, v in d["plots"].items()})
    else:
        rec = {str(k): list(v) for k, v in d.items() if k not in ("meta", "times", "alerts", "drawings", "ohlc")
               and isinstance(v, (list, tuple))}
    for alias, name in FIELD_ALIASES.items():           # SUT-R before G4: classicSide is "DOL side" (dolSide)
        if alias in rec and name not in rec:
            rec[name] = rec.pop(alias)
    lens = {len(v) for v in rec.values()}
    if len(lens) != 1:
        raise InputError(f"{label}: record fields have different lengths {sorted(lens)}")
    n = lens.pop()
    times = d.get("times") if d.get("times") is not None else meta.get("times")
    if times is not None and len(times) != n:
        raise InputError(f"{label}: {len(times)} times for {n} bars")
    ohlc_src = d.get("ohlc") if d.get("ohlc") is not None else meta.get("ohlc")
    ohlc = None
    if ohlc_src is not None:
        ohlc = _norm_ohlc(ohlc_src, label)
        if len(ohlc["time"]) != n:
            raise InputError(f"{label}: {len(ohlc['time'])} OHLC bars for {n} record bars")
        if times is None:
            times = list(ohlc["time"])
    inputs = meta.get("inputs") or {}
    hc = meta.get("hc") or {}
    w_cal = _setting(rec, WCAL_TITLE, meta.get("W_cal", hc.get("W_cal")), "W_cal", label)
    H_ = _setting(rec, H_TITLE, meta.get("H"), "H", label)
    return Run(rec=rec, n=n, times=list(times) if times is not None else None,
               skip=None if meta.get("skip") is None else int(meta["skip"]),
               H=H_, mode=_norm_mode(meta.get("mode")),
               range_needed=_norm_range(inputs.get("rangeNeeded", meta.get("rangeNeeded"))),
               w_cal=w_cal, label=label, ohlc=ohlc,
               first_time=None if meta.get("firstTime") is None else int(meta["firstTime"]), meta=meta,
               kind="records" if isinstance(d.get("records"), Mapping) else
                    "plots" if isinstance(d.get("plots"), Mapping) else "mapping")


def _jsonable(v: Any) -> Any:
    if isinstance(v, tuple):
        return [_jsonable(x) for x in v]
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if math.isnan(float(v)) else float(v)
    return v


def sutr_dump(out: Mapping[str, Any], skip: int, path: Optional[str] = None, candles: Any = None) -> Dict[str, Any]:
    """The JSON shape this tool reads, from a SUT-R `run()` output and its start offset (`skip` = the first chart bar
    of the run in the data's indexing; the harness's --skip). `candles` (a DataFrame, list of bar dicts or column
    mapping) adds the run's own bars as `ohlc` (R-67 / R-68 read OHLC and bar times): either exactly the run's n bars,
    or the data the run was cut from, whose rows [skip, skip + n) are taken. Writes it when `path` is given (.gz
    compresses). The R-93 tuples are written as JSON lists and NaN as null."""
    keep = ("H", "mode", "inputs", "hc", "n", "tf", "symbol", "sutr_version", "firstTime", "dsCount")
    n = len(next(iter(out["records"].values()))) if out["records"] else 0
    d: Dict[str, Any] = {"meta": {**{k: out["meta"][k] for k in keep if k in out["meta"]}, "skip": int(skip)},
                         "records": {k: [_jsonable(x) for x in v] for k, v in out["records"].items()}}
    if candles is not None:
        cols = _norm_ohlc(candles, "candles")
        m = len(cols["time"])
        if m != n:
            if skip + n > m:
                raise InputError(f"candles hold {m} bars; the run needs rows {skip}..{skip + n - 1}")
            cols = {k: v[skip:skip + n] for k, v in cols.items()}
        ft = out["meta"].get("firstTime")
        if ft is not None and n and int(ft) != cols["time"][0]:
            raise InputError(f"the run's first bar time {ft} is not the candles' {cols['time'][0]} (wrong skip?)")
        d["ohlc"] = cols
    if path:
        op = gzip.open if path.endswith(".gz") else open
        with op(path, "wt", encoding="utf-8") as fh:
            json.dump(d, fh)
    return d


# =====================================================================================================================
# 3. The aligned comparison
# =====================================================================================================================


class Comparison:
    """Two runs aligned on the earlier run's bar index i. The later run covers [d, d + late.n); compared bars are
    [d, N) with N = min(early.n, d + late.n). Read-only views for the attribution rules and the target hook."""

    def __init__(self, early: Run, late: Run, *, offset: Optional[int], H: int, mode: str, range_needed: str,
                 w_cal: Optional[int], tail: int, min_agree: float, tol: float, codes: Codes):
        self.early, self.late = early, late
        self.d = self._offset(early, late, offset)
        if self.d < 1:
            raise InputError(f"the later run must start at a later bar (offset {self.d})")
        self.N = min(early.n, self.d + late.n)
        if self.N <= self.d:
            raise InputError("no common bars")
        self._check_times()
        self.H, self.mode, self.range_needed, self.w_cal = H, mode, range_needed, w_cal
        self.two_h = 2 * H
        self.tail, self.min_agree, self.tol, self.codes = tail, min_agree, tol, codes
        self.tail_lo = max(self.d, self.N - tail)
        self.cone_allowed = codes.cone_allowed_full if range_needed == RANGE_FULL else codes.cone_allowed_prov
        self.target_results: Dict[str, "TargetAttribution"] = {}   # filled prices first (TargetRole order)
        self.roles: Dict[str, TargetRole] = dict(DEFAULT_ROLES)
        self.ohlc_src: Any = None
        self.ohlc_offset: Optional[int] = None
        self._r67: Optional["R67Data"] = None
        self._price_cache: Dict[str, "TargetAttribution"] = {}

    @staticmethod
    def _offset(early: Run, late: Run, offset: Optional[int]) -> int:
        if offset is not None:
            return int(offset)
        if early.skip is not None and late.skip is not None:
            return late.skip - early.skip
        if early.times is not None and late.times:
            try:
                return early.times.index(late.times[0])
            except ValueError:
                raise InputError("the later run's first bar time is not in the earlier run") from None
        if late.skip is not None and early.skip is None:
            return late.skip            # the earlier run is taken to start at bar 0 of the data
        raise InputError("cannot align the runs: give `offset`, meta.skip in both runs, or times in both runs")

    def _check_times(self) -> None:
        if self.early.times is None or self.late.times is None:
            return
        for i in range(self.d, self.N):
            if self.early.times[i] != self.late.times[i - self.d]:
                raise InputError(f"bar times differ at earlier bar {i} / later bar {i - self.d}: "
                                 f"{self.early.times[i]} vs {self.late.times[i - self.d]}")

    # ---- per-bar reads -----------------------------------------------------------------------------------------------
    def has(self, name: str) -> bool:
        return name in self.early.rec and name in self.late.rec

    def need(self, *names: str) -> None:
        miss = [f"{r.label or 'run'}:{n}" for n in names for r in (self.early, self.late) if n not in r.rec]
        if miss:
            raise InputError("missing record fields " + ", ".join(miss))

    def E(self, name: str, i: int) -> Any:
        """The earlier run's value on bar i (None outside it)."""
        return self.early.rec[name][i] if 0 <= i < self.early.n else None

    def L(self, name: str, i: int) -> Any:
        """The later run's value on bar i (None before its first bar or after its last)."""
        j = i - self.d
        return self.late.rec[name][j] if 0 <= j < self.late.n else None

    def in_late(self, i: int) -> bool:
        return self.d <= i < self.d + self.late.n

    def value(self, run: str, name: str, i: int) -> Any:
        return self.E(name, i) if run == "earlier" else self.L(name, i)

    def first_bar(self, run: str) -> int:
        """The run's first bar in the earlier run's index."""
        return 0 if run == "earlier" else self.d

    def disagreements(self, name: str, lo: Optional[int] = None, hi: Optional[int] = None) -> List[int]:
        lo = self.d if lo is None else lo
        hi = self.N if hi is None else hi
        return [i for i in range(lo, hi) if not same(self.E(name, i), self.L(name, i), self.tol)]

    def live(self, i: int) -> bool:
        """Either run LIVE on bar i: plot 1 (live scenario side) != 0."""
        return side_of(self.E("sgState", i)) != 0 or side_of(self.L("sgState", i)) != 0

    def j(self, i: int) -> int:
        return i - self.d

    @property
    def r67(self) -> "R67Data":
        """The R-67 / R-68 inputs (OHLC, times, recomputed units, U objects), built on first use."""
        if self._r67 is None:
            self._r67 = R67Data(self)
        return self._r67


# =====================================================================================================================
# 4. Attribution, R-65 / DEV-49 (with R-67's marker clause)
# =====================================================================================================================


def _vpart_diffs(c: Comparison, b: int) -> List[str]:
    """V check history-dependent parts that differ between the runs on bar b (both runs must hold bar b; an na value
    cannot support an attribution, SP-4)."""
    if not (c.d <= b < c.N):
        return []
    out = []
    ve, vl = as_int(c.E("vState", b)), as_int(c.L("vState", b))
    if ve is not None and vl is not None and (ve in c.codes.vstate_block) != (vl in c.codes.vstate_block):
        out.append("HysB")
    ce, cl = as_int(c.E("coneStatus", b)), as_int(c.L("coneStatus", b))
    if ce is not None and cl is not None and (ce in c.cone_allowed) != (cl in c.cone_allowed):
        out.append("cone")
    return out


def _target_clause(c: Comparison, side: int, b: int) -> Optional[str]:
    """R-67 (markers, from S14): the target of the marker's side disagrees on b and that disagreement is attributed
    by P, U or S. The side's targets are the 'price' role fields of that side (or of side 0) that were evaluated."""
    for name, ta in c.target_results.items():
        role = c.roles.get(name)
        if role is None or role.kind != "price" or role.side not in (side, 0):
            continue
        cause = ta.attributed.get(b)
        if cause is not None and cause.split(":")[0] in ("P", "U", "S"):
            return f"{name}:{cause.split(':')[0]}"
    return None


def attribute_marker(c: Comparison, e: int) -> Tuple[bool, Dict[str, Any]]:
    """R-65 for one marker-event disagreement at emission bar e, with R-67's target clause. Returns (attributed,
    detail)."""
    q = e if c.mode == "FAST" else e - 1
    se, sl = side_of(c.E("markEvt", e)), side_of(c.L("markEvt", e))
    # the markers one run shows and the other does not: (run without the marker, side of the marker)
    missing = []
    if se != 0 and se != sl:
        missing.append(("later", se))
    if sl != 0 and sl != se:
        missing.append(("earlier", sl))
    codes_hit: List[str] = []
    per_missing_ok = []
    for run, side in missing:
        hit = None
        for b in ((q, e) if q != e else (e,)):
            if run == "later" and not c.in_late(b):
                continue             # SP-3: no plot 17 before the later run's first bar
            code = as_int(c.value(run, "reasonCode", b))
            if code is not None and code in ATTR_CODES:
                hit = f"N{code}@{'q' if b == q and q != e else 'e'}({run} lacks {'+1' if side > 0 else '-1'})"
                break
        if hit is None:
            for b in ((q, e) if q != e else (e,)):
                if not (c.d <= b < c.N):
                    continue
                tc = _target_clause(c, side, b)
                if tc:
                    hit = f"{tc}@{'q' if b == q and q != e else 'e'}({run} lacks {'+1' if side > 0 else '-1'})"
                    break
        per_missing_ok.append(hit is not None)
        if hit:
            codes_hit.append(hit)
    code_ok = bool(missing) and all(per_missing_ok)      # SP-2: every missing marker needs its own cause
    vdiff = sorted({f"{p}@{'q' if b == q and q != e else 'e'}" for b in ((q, e) if q != e else (e,))
                    for p in _vpart_diffs(c, b)})
    attributed = code_ok or bool(vdiff)
    detail = {"e": e, "q": q, "earlier": c.E("markEvt", e), "later": c.L("markEvt", e),
              "missing": [r for r, _ in missing], "codes": codes_hit if code_ok else [], "vdiff": vdiff}
    return attributed, detail


class MarkerWindow:
    """Membership of [t - H - 1, t] in the marker-event disagreement set, bars before the later run's first bar
    included (R-65: 'for these windows, bars before the later run's first bar count as marker disagreements')."""

    def __init__(self, c: Comparison, marker_dis: Sequence[int]):
        self.c = c
        self.sorted = sorted(set(marker_dis))

    def cause(self, t: int) -> Optional[str]:
        lo = t - self.c.H - 1
        if lo < self.c.d:
            return f"pre-start (window from later bar {lo - self.c.d})"
        k = bisect.bisect_right(self.sorted, t)              # the nearest marker disagreement at or before t
        if k and self.sorted[k - 1] >= lo:
            return f"marker@{self.sorted[k - 1]}"
        return None


# =====================================================================================================================
# 5. Targets, R-67 / R-68 (VALIDATION_PLAN DEV-50 as corrected by DEV-52; R-93 export)
# =====================================================================================================================


@dataclass
class TargetAttribution:
    """What the target hook returns: the attributed bars (earlier-run index -> cause, the cause's first ':'-separated
    token is its type), any extra gates (name -> {"pass": bool, ...}; R-67's cap), per-bar details and rule info."""
    attributed: Dict[int, str] = field(default_factory=dict)
    gates: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    detail: Dict[int, Any] = field(default_factory=dict)
    info: Dict[str, Any] = field(default_factory=dict)


def recompute_units(high: Sequence[float], low: Sequence[float], close: Sequence[float],
                    start: int = 0, extra: Sequence[int] = ()) -> Dict[str, np.ndarray]:
    """ATR14, ATR200 and atrE recomputed from OHLC, seeded at bar `start` as a Pine run whose first bar it is
    (R-67 U, R-68): TR = ta.tr(true) (start bar: high - low); RMA(n) = the SMA of the first n TRs at start + n - 1,
    then alpha·TR + (1 - alpha)·prev with alpha = 1/n (ta.rma); atrE = max(A, ATR200), or A while ATR200 is na
    (R-53). na before the start. `extra` lengths add RMA(TR, n) as "atr<n>" (R-94 C2 reads ATR100 for lvr)."""
    h = np.asarray(high, dtype=float)
    lo = np.asarray(low, dtype=float)
    cl = np.asarray(close, dtype=float)
    n = len(h)
    tr = np.full(n, np.nan)
    if start < n:
        hl = h[start:] - lo[start:]
        tr[start:] = hl
        if n - start > 1:
            pc = cl[start:-1]
            tr[start + 1:] = np.maximum(hl[1:], np.maximum(np.abs(h[start + 1:] - pc), np.abs(lo[start + 1:] - pc)))

    def rma(length: int) -> np.ndarray:
        out = np.full(n, np.nan)
        alpha = 1.0 / length
        acc, prev = 0.0, None
        trl = tr.tolist()
        for i in range(start, n):
            k = i - start
            x = trl[i]
            if k < length - 1:
                acc += x
                continue
            if k == length - 1:
                prev = (acc + x) / length
            else:
                prev = alpha * x + (1.0 - alpha) * prev
            out[i] = prev
        return out

    a14, a200 = rma(14), rma(200)
    ae = np.where(np.isnan(a200), a14, np.maximum(a14, a200))
    ae[np.isnan(a14)] = np.nan
    out = {"atr14": a14, "atr200": a200, "atrE": ae}
    for k in extra:
        out[f"atr{int(k)}"] = rma(int(k))
    return out


def _tuple(v: Any) -> Optional[Tuple[Any, ...]]:
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return tuple(v)
    raise InputError(f"R-93 export: expected a tuple, got {v!r}")


class R67Data:
    """The inputs R-67 / R-68 read beyond the plots: OHLC and bar times on the earlier run's index [0, N), T0, each
    run's units recomputed from its own first bar, the R-93 export readers, the P(ii) liveness test and the U
    objects (built once)."""

    def __init__(self, c: Comparison):
        self.c = c
        N, d = c.N, c.d
        o = self._ohlc(c)
        self.time = o["time"]
        self.high, self.low, self.close = o["high"], o["low"], o["close"]
        self.T0 = int(self.time[d])
        if c.late.first_time is not None and int(c.late.first_time) != self.T0:
            raise InputError(f"the later run's firstTime {c.late.first_time} is not bar {d}'s time {self.T0}")
        if c.early.first_time is not None and int(c.early.first_time) != int(self.time[0]):
            raise InputError(f"the earlier run's firstTime {c.early.first_time} is not bar 0's time {self.time[0]}")
        self.units = {run: recompute_units(self.high, self.low, self.close, c.first_bar(run)) for run in RUNS}
        self._exported: Dict[Tuple[str, str], np.ndarray] = {}
        self._breach: Dict[Tuple[int, int, float, bool], Optional[int]] = {}
        self._u: Optional[Dict[Tuple[int, int], List[Dict[str, Any]]]] = None
        self.u_objects: List[Dict[str, Any]] = []

    # ---- OHLC --------------------------------------------------------------------------------------------------------
    @staticmethod
    def _ohlc(c: Comparison) -> Dict[str, np.ndarray]:
        N, d = c.N, c.d
        cols: Optional[Dict[str, List[Any]]] = None
        if c.ohlc_src is not None:
            data = _norm_ohlc(c.ohlc_src, "ohlc")
            off = c.ohlc_offset
            if off is None:
                if c.early.times is not None:
                    try:
                        off = data["time"].index(_time_ms(c.early.times[0]))
                    except ValueError:
                        raise InputError("the earlier run's first bar time is not in the OHLC data") from None
                else:
                    off = c.early.skip or 0
            if off < 0 or off + N > len(data["time"]):
                raise InputError(f"the OHLC data hold {len(data['time'])} bars; rows {off}..{off + N - 1} needed")
            cols = {k: v[off:off + N] for k, v in data.items()}
        elif c.early.ohlc is not None:
            cols = {k: v[:N] for k, v in c.early.ohlc.items()}
        if cols is None:
            raise InputError("R-67 / R-68 need OHLC and bar times: give the runs' `ohlc` (sutr_dump(candles=...)) "
                             "or ohlc= / --ohlc")
        if c.late.ohlc is not None:            # the same data: the later run's bars are the earlier run's [d, N)
            for k in ("time", "open", "high", "low", "close"):
                a, b = cols[k][d:N], c.late.ohlc[k][:N - d]
                if any(not (x == y or (isna(x) and isna(y))) for x, y in zip(a, b)):
                    raise InputError(f"the runs' OHLC differ ({k}): they were not made on the same data")
        for run in (c.early, c.late):
            if run.times is not None:
                lo = 0 if run is c.early else d
                for k in range(lo, N):
                    if _time_ms(run.times[k - lo]) != cols["time"][k]:
                        raise InputError(f"{run.label}: bar {k - lo}'s time is not the OHLC time {cols['time'][k]}")
        t = np.asarray(cols["time"], dtype=np.int64)
        if len(t) > 1 and np.any(np.diff(t) <= 0):
            raise InputError("OHLC bar times are not increasing")
        return {"time": t, **{k: np.asarray(cols[k], dtype=float) for k in ("open", "high", "low", "close")}}

    # ---- units -------------------------------------------------------------------------------------------------------
    def exported(self, run: str, unit: str) -> np.ndarray:
        """The run's exported unit on the earlier run's index (NaN outside the run)."""
        key = (run, unit)
        if key not in self._exported:
            c = self.c
            a = np.full(c.N, np.nan)
            lo = c.first_bar(run)
            src = (c.early if run == "earlier" else c.late).rec[unit]
            a[lo:c.N] = [_f(x) for x in src[0:c.N - lo]]
            self._exported[key] = a
        return self._exported[key]

    def unit_ok(self, run: str, unit: str, i: int) -> bool:
        """R-67 / R-68: the exported unit equals the one recomputed from OHLC (1e-9 relative) and is not na."""
        x, r = self.exported(run, unit)[i], self.units[run][unit][i]
        return not (math.isnan(x) or math.isnan(r)) and rel_eq(x, r)

    def unit_mismatches(self) -> Dict[str, Dict[str, Any]]:
        """Diagnostic: per run and unit, the bars where the exported unit differs from the recomputed one."""
        out: Dict[str, Dict[str, Any]] = {}
        for run in RUNS:
            lo = self.c.first_bar(run)
            for unit in UNIT_FIELDS:
                x, r = self.exported(run, unit)[lo:], self.units[run][unit][lo:]
                both = np.isnan(x) & np.isnan(r)
                with np.errstate(invalid="ignore"):
                    ok = both | (np.abs(x - r) <= UNIT_TOL * np.maximum(np.abs(x), np.abs(r)))
                bad = np.nonzero(~ok)[0]
                out[f"{run}.{unit}"] = {"n": int(len(bad)),
                                        "first_i": None if not len(bad) else int(bad[0] + lo)}
        return out

    # ---- the R-93 export ---------------------------------------------------------------------------------------------
    def sel(self, run: str, side: int, b: int) -> List[Tuple[str, Tuple[Any, ...]]]:
        """The run's selection inputs of `side` on bar b: [(slot, tuple)] for T, C, K that are not none."""
        out = []
        for slot in SLOTS:
            x = _tuple(self.c.value(run, R67_SIDE_FIELDS[side][slot], b))
            if x is not None:
                if len(x) < len(SEL_FIELDS):
                    raise InputError(f"R-93 selection input with {len(x)} elements: {x!r}")
                out.append((slot, x))
        return out

    def _count_ok(self, run: str, field: str, b: int, slots: int) -> bool:
        """R-93 n / m: when the run exports the count, it must equal the exported slots (a larger count means some
        members or decisions are unrecorded; an unreadable count reads the same way). No count field: not checked."""
        if field not in (self.c.early if run == "earlier" else self.c.late).rec:
            return True
        m = self.c.value(run, field, b)
        return not isna(m) and as_int(m) == slots

    def near(self, run: str, side: int, b: int) -> Optional[List[Tuple[Any, ...]]]:
        """The run's near set of `side` on bar b, or None when it is unrecorded (n > K, R-93): the overflow flag, a
        count n that differs from the slots, or a member with an unreadable field (it may be the tested object, so
        the P(i) test cannot read the set: fail-closed, R-67)."""
        f = R67_SIDE_FIELDS[side]
        v = self.c.value(run, f["near"], b)
        ovf = self.c.value(run, f["ovf"], b)
        if v is None or (ovf is not None and as_int(ovf) == 1):
            return None
        members = [tuple(m) for m in v]
        if not self._count_ok(run, R67_NEAR_COUNT[side], b, len(members)):
            return None
        if any(len(m) < len(NEAR_FIELDS) or any(isna(m[k]) for k in range(len(NEAR_FIELDS))) for m in members):
            return None
        return members

    def decisions(self, run: str, b: int) -> Optional[List[Tuple[Any, ...]]]:
        """The run's decision records on bar b, or None when unrecorded (m > M, R-93): the overflow flag, a count m
        that differs from the slots, or a record whose key or rule is unreadable (it may be the other run's same
        decision: fail-closed, R-67)."""
        v = self.c.value(run, "r67Dec", b)
        ovf = self.c.value(run, "r67DecOvf", b)
        if v is None or (ovf is not None and as_int(ovf) == 1):
            return None
        recs = [tuple(r) for r in v]
        if not self._count_ok(run, R67_DEC_COUNT, b, len(recs)):
            return None
        if any(len(r) < len(DEC_FIELDS) or isna(r[D_KIND]) or isna(r[D_KEYTK]) or isna(r[D_RULE]) for r in recs):
            return None
        return recs

    def ran(self, run: str, flag: str, b: int) -> bool:
        return as_int(self.c.value(run, flag, b)) == 1

    # ---- P -----------------------------------------------------------------------------------------------------------
    def chart_sourced(self, x: Tuple[Any, ...]) -> bool:
        """SP-17: the object's detection reads the chart's own bars (a chart swing, chart FVG or NR7 range edge).
        An unreadable kind, src, wS or formT may hide a chart source, so it reads as chart-sourced (fail-closed)."""
        cd = self.c.codes
        ws, ft = x[X_WS], x[X_FORMT]
        if isna(x[X_KIND]) or isna(x[X_SRC]) or isna(ws) or isna(ft):
            return True
        return (as_int(x[X_KIND]) in cd.chart_kinds or as_int(x[X_SRC]) in cd.chart_srcs or int(ws) < int(ft))

    def present(self, near: Sequence[Tuple[Any, ...]], x: Tuple[Any, ...]) -> bool:
        """DEV-52: x is present in a near set when a member equals it on (src, kind, price, state); the key (and its
        formT) is never compared. Prices by the harness comparison (SP-16)."""
        for m in near:
            if (as_int(m[N_SRC]) == as_int(x[X_SRC]) and as_int(m[N_KIND]) == as_int(x[X_KIND])
                    and as_int(m[N_STATE]) == as_int(x[X_STATE]) and same(m[N_PRICE], x[X_PRICE], self.c.tol)):
                return True
        return False

    def first_breach(self, lo: int, side: int, level: float, at_ce: bool) -> Optional[int]:
        """The first bar k >= lo whose own extreme goes beyond `level` on the object's side (+1: high > level, or
        high >= CE when `at_ce`; -1: low < level, or low <= CE), or None up to N."""
        key = (lo, side, level, at_ce)
        if key not in self._breach:
            if side > 0:
                seg = self.high[lo:self.c.N]
                hit = (seg >= level) if at_ce else (seg > level)
            else:
                seg = self.low[lo:self.c.N]
                hit = (seg <= level) if at_ce else (seg < level)
            k = int(np.argmax(hit)) if len(hit) and bool(hit.any()) else -1
            self._breach[key] = None if k < 0 else lo + k
        return self._breach[key]

    def live(self, run: str, side: int, x: Tuple[Any, ...], i: int) -> Tuple[bool, Optional[int], int]:
        """R-67 P(ii): x is live by the holding run's own bars from its arrival (or the run's first bar, if later) to
        bar i. Returns (live, the breaching bar or None, the first bar checked).
        Reading SP-20: the R-93 tuple has no arrival time, so the check starts at the first bar after formT (a
        superset of the bars after the arrival: a window level is untraded inside its own window, R-11, and a chart
        swing's pivot bar is its own extreme), or after aT when the tuple carries one. A point level is traded
        through when a bar goes strictly beyond its price (DOL L6-L7, R-56); a zone without its original range is
        tested on its held near edge (a fill short of CE crops the edge to the bar's extreme, DOL Z4, so in a
        correct engine no bar after the arrival goes beyond it); with oTop / oBot, at CE (DOL Z3, δ = 0.5)."""
        at = x[X_AT] if len(x) > X_AT else None
        ref = at if not isna(at) else x[X_FORMT]
        lo = self.c.first_bar(run)
        if not isna(ref):
            lo = max(lo, int(np.searchsorted(self.time, int(ref), side="right")))
        if lo > i:
            return True, None, lo
        is_zone = as_int(x[X_KIND]) in self.c.codes.zone_kinds
        if is_zone and len(x) > X_OBOT and not isna(x[X_OTOP]) and not isna(x[X_OBOT]):
            ce = (float(x[X_OTOP]) + float(x[X_OBOT])) / 2.0
            k = self.first_breach(lo, side, ce, True)
        else:
            k = self.first_breach(lo, side, float(x[X_PRICE]), False)
        return (k is None or k > i), k, lo

    def cause_P(self, i: int, sides: Sequence[int], stats: Dict[str, int]) -> Optional[Dict[str, Any]]:
        """R-67 P for a disagreement on bar i: the first qualifying selection input (on i, then i - 1)."""
        for b in (i, i - 1):
            for run in RUNS:
                other = "later" if run == "earlier" else "earlier"
                for side in sides:
                    for slot, x in self.sel(run, side, b):
                        ws = x[X_WS]
                        if isna(ws) or not int(ws) < self.T0:
                            continue
                        if any(isna(x[k]) for k in (X_KIND, X_STATE, X_PRICE, X_SRC)):
                            stats["unreadable_reads"] += 1     # no presence or liveness test: fail-closed
                            continue
                        if run == "later" and self.chart_sourced(x):
                            stats["defect_reads"] += 1         # R-67: a defect, never P
                            continue
                        near = self.near(other, side, b)
                        if near is None:
                            stats["overflow_reads"] += 1       # R-93: the P(i) test fails closed
                            continue
                        if self.present(near, x):
                            continue
                        ok, k, lo = self.live(run, side, x, i)
                        if not ok:
                            stats["not_live"] += 1
                            continue
                        return {"cause": "P", "run": run, "side": side, "slot": slot, "b": b, "j_b": b - self.c.d,
                                "input": dict(zip(SEL_FIELDS + SEL_OPTIONAL, x)), "checked_from": lo}
        return None

    # ---- U -----------------------------------------------------------------------------------------------------------
    def _straddle(self, rule: int, q: float, u_a: float, u_b: float) -> bool:
        """The deciding run's outcome holds with its unit and the other run's would not (the same raw quantity q)."""
        if rule == RULE_EJECT:
            return q > EJECT_K * u_a and not q > EJECT_K * u_b
        return q <= REENTRY_K * u_a and not q <= REENTRY_K * u_b

    def build_u(self) -> Dict[Tuple[int, int], List[Dict[str, Any]]]:
        """R-67 U: the recorded straddles on the bars both runs hold, and the bars where each is a cause:
        {(bar, side): [object]}."""
        if self._u is not None:
            return self._u
        c = self.c
        objs: List[Dict[str, Any]] = []
        self.u_rejected: Dict[str, int] = {"unrecorded": 0, "not_ran": 0, "same_decision": 0, "unit": 0,
                                           "no_straddle": 0}
        for t in range(c.d, c.N):
            for A in RUNS:
                B = "later" if A == "earlier" else "earlier"
                dec_a = self.decisions(A, t)
                if not dec_a:
                    if dec_a is None:
                        self.u_rejected["unrecorded"] += 1
                    continue
                dec_b = self.decisions(B, t)
                if dec_b is None:                       # the other run's outcome is unrecorded: fail closed
                    self.u_rejected["unrecorded"] += len(dec_a)
                    continue
                for r in dec_a:
                    rule, q, u = as_int(r[D_RULE]), _f(r[D_Q]), _f(r[D_U])
                    if rule not in (RULE_REG, RULE_PARK, RULE_EJECT) or math.isnan(q) or math.isnan(u):
                        self.u_rejected["unrecorded"] += 1
                        continue
                    flag = "r67ReRan" if rule == RULE_REG else "r67EjRan"
                    if not (self.ran(A, flag, t) and self.ran(B, flag, t)):
                        self.u_rejected["not_ran"] += 1
                        continue
                    k = (as_int(r[D_KIND]), as_int(r[D_KEYTK]))
                    if any(as_int(s[D_RULE]) == rule and (as_int(s[D_KIND]), as_int(s[D_KEYTK])) == k for s in dec_b):
                        self.u_rejected["same_decision"] += 1
                        continue
                    u_b = float(self.exported(B, "atrE")[t])
                    if not (self.unit_ok(A, "atrE", t) and self.unit_ok(B, "atrE", t)
                            and rel_eq(u, self.exported(A, "atrE")[t])):
                        self.u_rejected["unit"] += 1
                        continue
                    if not self._straddle(rule, q, u, u_b):
                        self.u_rejected["no_straddle"] += 1
                        continue
                    objs.append({"t": t, "j_t": t - c.d, "kind": k[0], "keyTk": k[1], "formT": r[D_FORMT],
                                 "rule": rule, "q": q, "u": u, "u_other": u_b, "decider": A,
                                 "keeper": B if rule == RULE_EJECT else A})
        self.u_objects = objs
        u_map: Dict[Tuple[int, int], List[Dict[str, Any]]] = {}
        if objs:
            index = self._sel_index()
            for ob in objs:
                for b, side, holder, x in index.get((ob["kind"], ob["keyTk"]), []):
                    if b < ob["t"] or not self._formed_by(x, ob["t"]):
                        continue                        # an object formed after the decision is another object
                    hold = self._keeper_holds(ob, b, side, x)
                    if hold is False:
                        ob["ended"] = b - c.d
                        break
                    if hold:
                        u_map.setdefault((b, side), []).append(ob)
        self._u = u_map
        return u_map

    def _sel_index(self) -> Dict[Tuple[int, int], List[Tuple[int, int, str, Tuple[Any, ...]]]]:
        """(kind, keyTk) -> [(bar, side, run, tuple)] over the compared bars, in bar order (both runs)."""
        c = self.c
        idx: Dict[Tuple[int, int], List[Tuple[int, int, str, Tuple[Any, ...]]]] = {}
        for b in range(c.d, c.N):
            for run in RUNS:
                for side in (1, -1):
                    for _slot, x in self.sel(run, side, b):
                        idx.setdefault((as_int(x[X_KIND]), as_int(x[X_KEYTK])), []).append((b, side, run, x))
        return idx

    def _formed_by(self, x: Tuple[Any, ...], t: int) -> bool:
        """R-67 U identity: the decided object existed on its decision bar t, so a tuple can be that object only
        when its formT is readable and not after bar t's open (a later level at the same kind and keyTk is another
        object; formT is compared within the holding run only, never across runs, DEV-52)."""
        ft = x[X_FORMT]
        return not isna(ft) and int(ft) <= int(self.time[t])

    def _keeper_holds(self, ob: Dict[str, Any], b: int, side: int, x: Tuple[Any, ...]) -> Optional[bool]:
        """Does the run that kept the object still hold it on b? True when it is one of that run's selection inputs
        (formed by the decision bar) or a member of its near set equal on (src, kind, price) (any state); False when
        that near set is recorded and holds no such member; None when it is unrecorded (no attribution on b,
        SP-22)."""
        keeper = ob["keeper"]
        for s in (1, -1):
            if any((as_int(y[X_KIND]), as_int(y[X_KEYTK])) == (ob["kind"], ob["keyTk"]) and self._formed_by(y, ob["t"])
                   for _sl, y in self.sel(keeper, s, b)):
                return True
        near = self.near(keeper, side, b)
        if near is None:
            return None
        for m in near:
            if (as_int(m[N_SRC]) == as_int(x[X_SRC]) and as_int(m[N_KIND]) == as_int(x[X_KIND])
                    and same(m[N_PRICE], x[X_PRICE], self.c.tol)):
                return True
        return False

    def cause_U(self, i: int, sides: Sequence[int]) -> Optional[Dict[str, Any]]:
        u_map = self.build_u()
        for side in sides:
            for ob in u_map.get((i, side), []):
                return {"cause": "U", "side": side, "decided_j": ob["j_t"], "rule": ob["rule"], "q": ob["q"],
                        "u": ob["u"], "u_other": ob["u_other"], "decider": ob["decider"], "keeper": ob["keeper"],
                        "kind": ob["kind"], "keyTk": ob["keyTk"]}
        return None

    # ---- diagnostics -------------------------------------------------------------------------------------------------
    def chart_prestart_defects(self, sides: Sequence[int]) -> Dict[str, Any]:
        """R-67: later-run bars where a selection input is chart-sourced with wS < T0 (a defect, never P)."""
        c = self.c
        bars = []
        for b in range(c.d, c.N):
            for side in sides:
                if any(not isna(x[X_WS]) and int(x[X_WS]) < self.T0 and self.chart_sourced(x)
                       for _s, x in self.sel("later", side, b)):
                    bars.append(b - c.d)
                    break
        return {"bars": len(bars), "first_j": bars[0] if bars else None}


def _sides(role: TargetRole) -> Tuple[int, ...]:
    return (1, -1) if role.side == 0 else (role.side,)


def _cap_gate(c: Comparison, attributed: Mapping[int, str], root: Callable[[str], str]) -> Dict[str, Any]:
    """R-67 cap: attributed bars other than W <= 2% of the compared bars with j >= 13 (exact fraction)."""
    denom = max(0, c.N - (c.d + W_BARS))
    non_w = sum(1 for v in attributed.values() if root(v) != "W")
    ok = (non_w == 0) if denom == 0 else Fraction(non_w, denom) <= CAP_SHARE
    return {"pass": ok, "non_W": non_w, "compared_j13": denom, "limit": float(CAP_SHARE),
            "share": None if denom == 0 else round(non_w / denom, 6)}


def _price_rule(c: Comparison, name: str, dis: Sequence[int], role: TargetRole) -> TargetAttribution:
    """R-67 on a target price plot: W, P, U, then S (no chaining), fail-closed, with the cap gate."""
    r = c.r67
    sides = _sides(role)
    base: Dict[int, str] = {}
    detail: Dict[int, Any] = {}
    stats = {"defect_reads": 0, "overflow_reads": 0, "unreadable_reads": 0, "not_live": 0}
    for i in dis:
        j = i - c.d
        if j < W_BARS:
            base[i] = "W"
            detail[i] = {"cause": "W", "j": j}
            continue
        p = r.cause_P(i, sides, stats)
        if p is not None:
            base[i], detail[i] = "P", p
            continue
        u = r.cause_U(i, sides)
        if u is not None:
            base[i], detail[i] = "U", u
    att = dict(base)
    dset = set(dis)
    for i in sorted(dis):
        if i in base:
            continue
        for k in range(1, S_BARS + 1):          # the same episode: every bar in [i - k, i] disagrees
            if (i - k) not in dset:
                break
            if (i - k) in base:
                att[i] = "S"
                detail[i] = {"cause": "S", "after": base[i - k], "after_j": i - k - c.d}
                break
    info = {"rule": "R-67", "side": role.side, "T0": r.T0, "W": W_BARS, "stats": stats,
            "u_objects": len(r.u_objects), "u_rejected": dict(getattr(r, "u_rejected", {})),
            "chart_prestart_defects": r.chart_prestart_defects(sides), "unit_mismatches": r.unit_mismatches()}
    return TargetAttribution(att, {"cap": _cap_gate(c, att, lambda v: v.split(":")[0])}, detail, info)


def _price_result(c: Comparison, name: str) -> TargetAttribution:
    """The R-67 result of price plot `name` (from c.target_results, else computed and cached, not reported)."""
    if name in c.target_results:
        return c.target_results[name]
    if name not in c._price_cache:
        role = c.roles.get(name)
        if role is None or role.kind != "price":
            raise InputError(f"{name!r} is not a price plot (TargetRole 'price')")
        c.need(name)
        c._price_cache[name] = _price_rule(c, name, c.disagreements(name), role)
    return c._price_cache[name]


def _swept_rule(c: Comparison, name: str, dis: Sequence[int], role: TargetRole) -> TargetAttribution:
    """R-67: 'Swept DOL Price' on j is attributed if and only if 'DOL Price' on j - 1 is."""
    pr = _price_result(c, role.price)
    att = {i: "lag:" + pr.attributed[i - 1] for i in dis if (i - 1) in pr.attributed}
    detail = {i: {"cause": att[i], "price": role.price, "price_j": i - 1 - c.d} for i in att}

    def root(v: str) -> str:
        return v.split(":")[1] if v.startswith("lag:") else v.split(":")[0]

    return TargetAttribution(att, {"cap": _cap_gate(c, att, root)}, detail, {"rule": "R-67 Swept lag",
                                                                            "price": role.price})


def _engine_bar(c: Comparison, run: str, i: int) -> Optional[int]:
    """The bar whose engine run produced the persist value shown on i (the last engine bar <= i of that run; every
    bar when the record has no `engine` field)."""
    src = c.early if run == "earlier" else c.late
    if "engine" not in src.rec:
        return i
    lo = c.first_bar(run)
    for k in range(i, lo - 1, -1):
        if as_int(c.value(run, "engine", k)) == 1:
            return k
    return None


#: R-119: the 10-decimal export quantum of PineTS (Context.precision) and of R-68's "Plot exports carry 10 decimals"
EXPORT_Q = 1e-10


def _unit_ok_floored(r: "R67Data", run: str, unit: str, i: int) -> bool:
    """R-119 unit identity: |exported - recomputed| <= max(1e-9·U, q), U = max(|exported|, |recomputed|)."""
    x, rr = r.exported(run, unit)[i], r.units[run][unit][i]
    if math.isnan(x) or math.isnan(rr):
        return False
    return abs(x - rr) <= max(UNIT_TOL * max(abs(x), abs(rr)), EXPORT_Q)


def _r119_floor_bars(c: Comparison, name: str, role: TargetRole, r: "R67Data") -> Dict[str, Any]:
    """R-119: the compared bars where E > tau (the floor binds), per form and run: unit identity (q > 1e-9·U), seed law
    and n* (2q > 1e-9·U_F,j), X identity (q + q·(1 + X)/U > 1e-9·max(1, X))."""
    d, N = c.d, c.N
    out: Dict[str, Any] = {}
    union: Set[int] = set()
    UF = r.exported("earlier", role.unit)
    for form in ("unit", "seed", "x"):
        bars: Set[int] = set()
        for run in (RUNS if form != "seed" else ("earlier",)):
            U = r.exported(run, role.unit)
            for i in range(d, N):
                if form == "seed":
                    u = float(UF[i])
                    if not math.isnan(u) and 2 * EXPORT_Q > UNIT_TOL * abs(u):
                        bars.add(i)
                    continue
                u = float(U[i])
                if math.isnan(u):
                    continue
                if form == "unit":
                    rr = float(r.units[run][role.unit][i])
                    big = max(abs(u), abs(rr)) if not math.isnan(rr) else abs(u)
                    if EXPORT_Q > UNIT_TOL * big:
                        bars.add(i)
                else:
                    x = _f(c.value(run, name, i))
                    if math.isnan(x) or u == 0.0:
                        continue
                    if EXPORT_Q + EXPORT_Q * (1.0 + abs(x)) / abs(u) > TOL * max(1.0, abs(x)):
                        bars.add(i)
        sb = sorted(bars)
        out[form] = {"n": len(sb), "first_j": None if not sb else sb[0] - d}
        union |= bars
    su = sorted(union)
    out["bars_n"] = len(su)
    out["j"] = [i - d for i in su[:50]]
    return out


def _seed_eval(c: Comparison, name: str, dis: Sequence[int], role: TargetRole, pr: "TargetAttribution",
               delta: np.ndarray, UF: np.ndarray, branch: Callable[[str, int], Optional[str]], n_star: Optional[int],
               star_ok: bool, floored: bool) -> Tuple[Dict[int, str], Dict[int, Any], Dict[str, int]]:
    """R-68's per-bar reading; `floored` reads every tolerance as max(tau, E) (R-119)."""
    r = c.r67
    d = c.d
    att: Dict[int, str] = {}
    detail: Dict[int, Any] = {}
    fails: Dict[str, int] = {}
    for i in dis:
        if not same(c.E(role.price, i), c.L(role.price, i), c.tol):          # the target disagrees: its verdict
            if i in pr.attributed:
                att[i] = "target:" + pr.attributed[i]
                detail[i] = {"cause": att[i], "price": role.price}
            continue
        why = None
        e = _engine_bar(c, "earlier", i)
        e_l = _engine_bar(c, "later", i)
        if e is None or e != e_l:
            why = "engine bars differ"
        else:
            j = e - d
            for run in RUNS:
                x = _f(c.value(run, name, e))
                p = _f(c.value(run, role.price, e))
                u = r.units[run][role.unit][e]
                if not (r.unit_ok(run, role.unit, e) if not floored else _unit_ok_floored(r, run, role.unit, e)):
                    why = f"{run} unit != recomputed"
                    break
                if math.isnan(x) or math.isnan(p) or math.isnan(u) or u == 0.0:
                    why = f"{run} X, P or U na"
                    break
                tau = TOL * max(1.0, abs(x))                       # harness 1e-9, fixed
                if floored:                                         # R-119: X identity
                    tau = max(tau, EXPORT_Q + EXPORT_Q * (1.0 + abs(x)) / abs(u))
                if abs(x - abs(p - float(r.close[e])) / u) > tau:
                    why = f"{run} numerator identity"
                    break
            if why is None:
                br = {branch(run, k) for run in RUNS for k in (e, e - 1)}
                if None in br or len(br) != 1:
                    why = "unit branches differ"
                else:
                    law = UNIT_LAWS[br.pop()]
                    if j >= law.law_from:
                        resid = abs(float(delta[e]) - law.alpha * float(delta[e - 1]))
                        tau_s = UNIT_TOL * abs(float(UF[e]))
                        if floored:                                 # R-119: seed law
                            tau_s = max(tau_s, 2 * EXPORT_Q)
                        if not resid <= tau_s:
                            why = "seed law"
                    if why is None and not star_ok:
                        why = "n* unknown or beyond the ceiling"
                    if why is None and not j < n_star:
                        why = "j >= n*"
        if why is None:
            att[i] = "seed"
            detail[i] = {"cause": "seed", "j": e - d}
        else:
            fails[why] = fails.get(why, 0) + 1
            detail[i] = {"cause": None, "why": why}
    return att, detail, fails


def _dist_rule(c: Comparison, name: str, dis: Sequence[int], role: TargetRole) -> TargetAttribution:
    """R-68 seed-law class for X = abs(P - C)/U (U = ATR14, ATR200 or atrE)."""
    if role.unit not in UNIT_FIELDS:
        raise InputError(f"{name}: unknown unit {role.unit!r} ({', '.join(UNIT_FIELDS)})")
    r = c.r67
    pr = _price_result(c, role.price)
    d, N = c.d, c.N
    UF, UL = r.exported("earlier", role.unit), r.exported("later", role.unit)
    with np.errstate(invalid="ignore"):
        delta = UL - UF
        conv = np.abs(delta) <= UNIT_TOL * np.abs(UF)
    conv[:d] = False
    hit = np.nonzero(conv)[0]
    n_star = None if not len(hit) else int(hit[0]) - d          # the first later bar with |D_j| <= 1e-9·U_F,j

    def branch(run: str, k: int) -> Optional[str]:
        """The unit's active RMA (atrE: R-53's branch, read from the recomputed units)."""
        if role.unit != "atrE":
            return role.unit
        a14, a200 = r.units[run]["atr14"][k], r.units[run]["atr200"][k]
        if math.isnan(a14):
            return None
        return "atr14" if (math.isnan(a200) or a14 >= a200) else "atr200"

    def star_reading(ns: Optional[int]) -> Tuple[int, bool]:
        hi_j = N - d if ns is None else ns
        uses_200 = role.unit == "atr200" or (role.unit == "atrE" and any(
            branch(run, k) == "atr200" for run in RUNS for k in range(d + W_BARS, d + hi_j)))
        ceil_ = UNIT_LAWS["atr200" if uses_200 else "atr14"].ceiling
        return ceil_, ns is not None and ns <= ceil_

    ceiling, star_ok = star_reading(n_star)
    att, detail, fails = _seed_eval(c, name, dis, role, pr, delta, UF, branch, n_star, star_ok, floored=False)
    # ---- R-119 (2026-12-17): every R-68 tolerance tau also read as max(tau, E); the frozen verdict stays ----------
    with np.errstate(invalid="ignore"):
        conv_f = np.abs(delta) <= np.maximum(UNIT_TOL * np.abs(UF), 2 * EXPORT_Q)
    conv_f[:d] = False
    hit_f = np.nonzero(conv_f)[0]
    n_star_f = None if not len(hit_f) else int(hit_f[0]) - d
    ceiling_f, star_ok_f = star_reading(n_star_f)
    att_f, _, fails_f = _seed_eval(c, name, dis, role, pr, delta, UF, branch, n_star_f, star_ok_f, floored=True)
    un_f = [i for i in dis if i not in att_f]
    tl = _tail(c, dis)
    r119 = {"rule": "ARCH §20.2 R-119: tau read as max(tau, E), q = 1e-10 (reported beside the frozen reading; "
                    "never replaces it)", "q": EXPORT_Q,
            "n_star": n_star_f, "ceiling": ceiling_f, "n_star_ok": star_ok_f,
            "attributed_n": len(att_f), "unattributed_n": len(un_f), "unattributed_bars_to_converge": _btc(c, un_f),
            "converge_pass": _btc(c, un_f) <= c.two_h, "tail_pass": tl["tail_pass"],
            "pass": bool(tl["tail_pass"] and _btc(c, un_f) <= c.two_h), "unattributed_why": fails_f,
            "differs_from_frozen": sorted(att_f) != sorted(att),
            "floor_binds": _r119_floor_bars(c, name, role, r)}
    law = UNIT_LAWS.get(role.unit)
    info = {"rule": "R-68 seed law", "unit": role.unit, "price": role.price, "n_star": n_star, "ceiling": ceiling,
            "n_star_ok": star_ok, "alpha": None if law is None else law.alpha,
            "law_from": None if law is None else law.law_from, "seed_n": sum(1 for v in att.values() if v == "seed"),
            "unattributed_why": fails, "r119": r119}
    return TargetAttribution(att, {}, detail, info)


def attribute_targets(c: Comparison, name: str, dis: Sequence[int]) -> TargetAttribution:
    """ARCH §20.2 R-67 / R-68 (VALIDATION_PLAN DEV-50 as corrected by DEV-52) for one field of the targets output,
    by its TargetRole: 'price' (W, P, U, S, fail-closed, the 2% cap), 'swept' (the j - 1 lag of its price plot) or
    'dist' (the seed-law class, taking the price plot's verdict where the price disagrees). `dis` are the
    disagreeing bars (earlier-run index)."""
    role = c.roles.get(name)
    if role is None:
        raise InputError(f"no R-67 role for target field {name!r}: pass roles / --role")
    if role.kind == "price":
        return _price_rule(c, name, dis, role)
    if role.kind == "swept":
        return _swept_rule(c, name, dis, role)
    if role.kind == "dist":
        return _dist_rule(c, name, dis, role)
    raise InputError(f"{name}: unknown role kind {role.kind!r}")


def parse_role(spec: str) -> Tuple[str, TargetRole]:
    """--role FIELD=price:SIDE | FIELD=swept:PRICE | FIELD=dist:PRICE:UNIT."""
    try:
        fld, rest = spec.split("=", 1)
        parts = rest.split(":")
        kind = parts[0].strip()
        if kind == "price":
            return fld.strip(), TargetRole("price", int(parts[1]))
        if kind == "swept":
            return fld.strip(), TargetRole("swept", 0, parts[1].strip())
        if kind == "dist":
            return fld.strip(), TargetRole("dist", 0, parts[1].strip(), parts[2].strip() if len(parts) > 2
                                           else "atr14")
    except (ValueError, IndexError):
        pass
    raise InputError(f"bad --role {spec!r} (FIELD=price:SIDE, FIELD=swept:PRICE or FIELD=dist:PRICE[:UNIT])")


# =====================================================================================================================
# 6. Statistics and verdicts
# =====================================================================================================================


def episodes(bars: Sequence[int]) -> Tuple[int, int]:
    """(number of runs of consecutive bars, longest run)."""
    n = longest = cur = 0
    prev = None
    for b in sorted(bars):
        if prev is not None and b == prev + 1:
            cur += 1
        else:
            n += 1
            cur = 1
        longest = max(longest, cur)
        prev = b
    return n, longest


def _btc(c: Comparison, bars: Sequence[int]) -> int:
    """bars_to_converge (harness): last disagreeing bar + 1 - the later start; 0 without disagreements."""
    return (max(bars) + 1 - c.d) if bars else 0


def _group(c: Comparison, bars: Sequence[int]) -> Dict[str, Any]:
    n_ep, longest = episodes(bars)
    return {"n": len(bars), "bars_to_converge": _btc(c, bars), "episodes": n_ep, "longest": longest,
            "first": None if not bars else {"i": min(bars), "j": c.j(min(bars))},
            "last": None if not bars else {"i": max(bars), "j": c.j(max(bars))}}


def _tail(c: Comparison, dis: Sequence[int]) -> Dict[str, Any]:
    n = c.N - c.tail_lo
    bad = sum(1 for i in dis if i >= c.tail_lo)
    ok = n > 0 and Fraction(n - bad, n) >= Fraction(str(c.min_agree))     # exact share (SP-8)
    return {"tail_compared": n, "tail_full": n >= c.tail, "tail_mismatches": bad,
            "tail_agree_pct": None if n == 0 else round(100.0 * (n - bad) / n, 4), "tail_pass": ok}


def _cause_key(v: str) -> str:
    if v == HOLD_CAUSE:                                    # R-148's cause name is quoted whole
        return v
    return v.split("@")[0].split(" (")[0]


def series_report(c: Comparison, name: str, dis: Sequence[int], attributed: Mapping[int, str],
                  gates: Optional[Mapping[str, Mapping[str, Any]]] = None, details: int = 0,
                  extra: Optional[Mapping[int, Any]] = None, info: Optional[Mapping[str, Any]] = None,
                  list_unattributed: bool = False) -> Dict[str, Any]:
    dis = sorted(dis)
    att = sorted(i for i in dis if i in attributed)
    un = [i for i in dis if i not in attributed]
    causes: Dict[str, int] = {}
    by_bars: Dict[str, List[int]] = {}
    for i in att:
        k = _cause_key(attributed[i])
        causes[k] = causes.get(k, 0) + 1
        by_bars.setdefault(k, []).append(i)
    r: Dict[str, Any] = {"field": name, "compared": c.N - c.d, "mismatches": len(dis),
                         "agree_pct": round(100.0 * (c.N - c.d - len(dis)) / (c.N - c.d), 4)}
    r.update(_tail(c, dis))
    r["bars_to_converge_all"] = _btc(c, dis)
    r["attributed"] = {**_group(c, att), "causes": causes,
                       "by_cause": {k: {kk: v for kk, v in _group(c, b).items() if kk != "first"}
                                    for k, b in by_bars.items()}}
    r["unattributed"] = _group(c, un)
    if list_unattributed:
        r["unattributed"]["j"] = [c.j(i) for i in un]
    r["converge_pass"] = r["unattributed"]["bars_to_converge"] <= c.two_h
    r["gates"] = {k: dict(v) for k, v in (gates or {}).items()}
    r["pass"] = bool(r["tail_pass"] and r["converge_pass"] and all(bool(g.get("pass")) for g in r["gates"].values()))
    if info:
        r["rule"] = dict(info)
    if details:
        rows = []
        for i in dis[:details]:
            row = {"i": i, "j": c.j(i), "earlier": c.E(name, i), "later": c.L(name, i),
                   "attributed": attributed.get(i)}
            if extra and i in extra:
                row["detail"] = extra[i]
            rows.append(row)
        r["disagreements"] = rows
    return r


def _identity(c: Comparison, names: Sequence[str]) -> Dict[str, Any]:
    """Identity over the tail window (W9 / DEV-48 'identical on the last 1,000 bars')."""
    out: Dict[str, Any] = {}
    for name in names:
        dis = c.disagreements(name, lo=c.tail_lo)
        n = c.N - c.tail_lo
        out[name] = {"tail_compared": n, "tail_mismatches": len(dis),
                     "tail_agree_pct": None if n == 0 else round(100.0 * (n - len(dis)) / n, 4),
                     "last_differing": None if not dis else {"i": dis[-1], "j": c.j(dis[-1])},
                     "identical": not dis}
    return out


def _r67_fields(roles: Mapping[str, TargetRole], tfields: Sequence[str]) -> List[str]:
    """The R-93 export and unit fields the default target rule reads for these target fields."""
    sides: Set[int] = set()
    units: Set[str] = set()
    for f in tfields:
        role = roles[f]
        if role.kind == "price":
            sides.update(_sides(role))
        elif role.kind == "swept":
            pr = roles.get(role.price)
            if pr is not None and pr.kind == "price":
                sides.update(_sides(pr))
        elif role.kind == "dist":
            units.add(role.unit or "")
            pr = roles.get(role.price)
            if pr is not None and pr.kind == "price":
                sides.update(_sides(pr))
    out: List[str] = []
    for s in sorted(sides, reverse=True):
        out += list(R67_SIDE_FIELDS[s].values())
    if sides:
        out += list(R67_BAR_FIELDS) + ["atrE"]
    out += sorted(u for u in units if u)
    return list(dict.fromkeys(out))


# =====================================================================================================================
# 6b. Draw Score ring class and ETA50 verdict (ARCH §20.2 R-94; VALIDATION_PLAN DEV-53)
# =====================================================================================================================
#: R-94 / §8.4 constants: one slot per bar_index in [t - 499, t], warm from bar 513, "DS -" below 100 values
DS_RING_BARS = 500
DS_WARM = WARMUP_BARS
DS_MIN_VALUES = 100
ETA_FIELDS = {1: "etaStarUp", -1: "etaStarDn"}
DS_SIDE = {1: "dsUp", -1: "dsDn"}
TGT_SIDE = {1: "tgtUp", -1: "tgtDn"}
DIST_SIDE = {1: "dUp", -1: "dDn"}
ETA50_FIELDS = {1: "eta50Up", -1: "eta50Dn"}
DS_COUNTS = ("raw", "tv9_fix")
ETA_TOL = 1e-9                 # C2: exported eta* == the reference formula, 1e-9 relative (SP-32)


def _ref_s10():
    """phase5/ref/ref_s10_prior (the Phase 5 Python reference; importable per the independence rule)."""
    p5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
    if p5 not in sys.path:
        sys.path.insert(0, p5)
    import ref_s10_prior as s10  # noqa: E402
    return s10


def _count_le(srt: List[float], v: float, how: str) -> int:
    """#{x <= v} over a sorted list: 'raw' = bisect_right (B2 on PineTS); 'tv9_fix' = DOL §9's rightmost + equality
    fix with the nine-digit `<=` (R-72; SUT-R's default)."""
    if how == "raw":
        return bisect.bisect_right(srt, v)
    return int(_ref_s10().count_le(srt, float(v), "tv9_fix"))


def _ds_round(c: int, n: int) -> int:
    """round(100·c/n) half up (R-18; MATHD 312)."""
    return int(math.floor(100.0 * c / n + 0.5))


def ds_bruteforce(eta: Mapping[int, Sequence[float]], engine: Sequence[Any], count: str,
                  present: Optional[Mapping[int, Sequence[bool]]] = None) -> Dict[int, List[float]]:
    """DS +/- per own bar t of one run (R-94 C1, §8.4): slot (u, s) present when u >= 513, u is an engine bar and
    eta_s,u is not na (or `present` gives it: the hybrid ring); ring(t) = the present slots with u in [t - 499, t];
    DS_s,t = round_half_up(100·#{x <= eta_s,t}/#R) on an engine bar t >= 513 whose own slot (t, s) is present and
    #R >= 100, else na; on a bar that is not an engine bar the value of the last engine bar is carried (the record's
    PERSIST kind, ARCH §4.3 V5; SP-33). Values are floats (na = NaN)."""
    if count not in DS_COUNTS:
        raise InputError(f"DS count mode must be one of {DS_COUNTS}, got {count!r}")
    n = len(engine)
    eng = [bool(as_int(x)) for x in engine]
    pres = {s: ([bool(p) for p in present[s]] if present is not None else
                [u >= DS_WARM and eng[u] and not isna(eta[s][u]) for u in range(n)]) for s in (1, -1)}
    vals = {s: [_f(eta[s][u]) for u in range(n)] for s in (1, -1)}
    srt: List[float] = []
    out = {1: [math.nan] * n, -1: [math.nan] * n}
    last = {1: math.nan, -1: math.nan}
    for t in range(n):
        old = t - DS_RING_BARS
        if old >= 0:
            for s in (1, -1):
                if pres[s][old]:
                    del srt[bisect.bisect_left(srt, vals[s][old])]
        for s in (1, -1):
            if pres[s][t]:
                bisect.insort(srt, vals[s][t])
        if eng[t]:
            for s in (1, -1):
                ok = t >= DS_WARM and pres[s][t] and len(srt) >= DS_MIN_VALUES
                last[s] = float(_ds_round(_count_le(srt, vals[s][t], count), len(srt))) if ok else math.nan
        for s in (1, -1):
            out[s][t] = last[s]
    return out


def _ds_same(a: Any, b: Any) -> bool:
    """DS comparison: exact (integers), na equals na only (R-94 C1, C4)."""
    if isna(a) or isna(b):
        return isna(a) and isna(b)
    return float(a) == float(b)


def _run_ds_count(run: Run, given: Optional[str]) -> str:
    """The count mode of a run's DS (B2: raw on PineTS; SUT-R exports its own mode as meta.dsCount, default
    tv9_fix): `given`, else meta.dsCount, else tv9_fix for a SUT-R run (meta.sutr_version), else raw."""
    if given:
        return given
    meta = run.meta or {}
    if meta.get("dsCount"):
        return str(meta["dsCount"])
    return "tv9_fix" if meta.get("sutr_version") else "raw"


def _lvr(ohlc: Mapping[str, Sequence[float]], start: int) -> np.ndarray:
    """lvr = ln(A/A-bar) recomputed from OHLC from the run's first bar (R-94 C2; MATH F-03): A = ATR14, A-bar =
    RMA(TR, 100), na unless both > 0 (nine-digit operator, R-72)."""
    s3 = _ref_s3()
    u = recompute_units(ohlc["high"], ohlc["low"], ohlc["close"], start, extra=(100,))
    return np.asarray(s3.lvr_of(u["atr14"], u["atr100"], "tv9"), dtype=float)


def _ref_s3():
    _ref_s10()                                   # puts phase5/ref on sys.path
    import ref_s3_atr as s3  # noqa: E402
    return s3


def _prior_static(run: Run, given: Optional[bool]) -> Optional[bool]:
    """The static clause of the prior cell (asset class EQIDX/ENERGY, chart TF <= 15 min, H = 60; ARCH §8.2): `given`,
    else meta.priorStatic, else read off an exported priorCell (any RESEARCH bar), else unknown (None)."""
    if given is not None:
        return bool(given)
    if (run.meta or {}).get("priorStatic") is not None:
        return bool(run.meta["priorStatic"])
    pc = run.rec.get("priorCell")
    if pc is not None:
        return any(as_int(x) == 1 for x in pc)
    return None


def _pinets_store(run: Run):
    """pinets_store when the run was made by a PineTS version whose storage was read from source (meta.pinets), else
    None (the plain formula: SUT-R, and any other version, which then fails closed on storage differences)."""
    if (run.meta or {}).get("sutr_version"):
        return None
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import pinets_store  # noqa: E402
    return pinets_store if str((run.meta or {}).get("pinets")) in pinets_store.VERSIONS else None


def ring_class(c: "Comparison", tg_res: Mapping[str, Tuple[List[int], "TargetAttribution"]],
               tg_rep: Mapping[str, Any], *, ds_count: Optional[Mapping[str, str]] = None,
               prior_static: Optional[bool] = None, ds_from: Optional[int] = None,
               details: int = 0) -> Dict[str, Any]:
    """R-94 / DEV-53 on the pair (F = the earlier run, L = the later run). Returns the report and the attributed DS
    bars: Σ, the hybrid ring, C1 (each run's DS == the brute force over its own eta*), C2 (eta* == ref_s10_prior's
    formula at the run's own d of T, lvr from OHLC from the run's first bar), C3 (R-67's verdict on both target
    prices), C4 (brute force over the hybrid ring == F's exported DS on every compared bar), the verdict (all four),
    and the DS differences it attributes (each within 499 bars after a Σ slot)."""
    s10 = _ref_s10()
    runs = {"earlier": c.early, "later": c.late}
    counts = {k: _run_ds_count(r, (ds_count or {}).get(k)) for k, r in runs.items()}
    for v in counts.values():
        if v not in DS_COUNTS:
            raise InputError(f"DS count mode must be one of {DS_COUNTS}, got {v!r}")
    d, rep = c.d, {"counts": counts}
    eta = {k: {s: r.rec[ETA_FIELDS[s]] for s in (1, -1)} for k, r in runs.items()}
    eng = {k: r.rec["engine"] for k, r in runs.items()}
    # ---- C1 ---------------------------------------------------------------------------------------------------------
    brute = {k: ds_bruteforce(eta[k], eng[k], counts[k]) for k in runs}
    other = {k: ds_bruteforce(eta[k], eng[k], "raw" if counts[k] == "tv9_fix" else "tv9_fix") for k in runs}
    c1 = {}
    for k, r in runs.items():
        bad, split = [], 0
        for s in (1, -1):
            exp = r.rec[DS_SIDE[s]]
            for t in range(r.n):
                if not _ds_same(exp[t], brute[k][s][t]):
                    bad.append((t, s))
                    split += int(_ds_same(exp[t], other[k][s][t]))
        c1[k] = {"mismatches": len(bad), "first": [{"bar": t, "side": s} for t, s in bad[:max(details, 5)]],
                 "raw_tv9_split": split, "pass": not bad}
    rep["C1"] = {**c1, "pass": all(v["pass"] for v in c1.values())}
    # ---- C2 ---------------------------------------------------------------------------------------------------------
    st_ = {k: _prior_static(r, prior_static) for k, r in runs.items()}
    c2: Dict[str, Any] = {}
    for k, r in runs.items():
        if st_[k] is None:
            c2[k] = {"pass": False, "why": "the prior cell's static clause is unknown (pass prior_static / "
                                           "--prior-static, or export priorCell / meta.priorStatic)"}
            continue
        try:
            o = c.r67
        except InputError as ex:
            c2[k] = {"pass": False, "why": f"no OHLC ({ex})"}
            continue
        first = c.first_bar(k)
        lv_full = _lvr({"high": o.high, "low": o.low, "close": o.close}, first)
        # DEV-80: a PineTS run stores numbers on a 1e-10 grid at places its source fixes; its reference is the same
        # formula evaluated through that storage (pinets_store.py). The tolerance stays ETA_TOL.
        ps = _pinets_store(r)
        lv_store = ps.lvr_series(o.high, o.low, o.close, first) if ps and st_[k] else None
        bad, n_chk, n_plain = [], 0, 0
        for t in range(r.n):
            if not as_int(r.rec["engine"][t]):
                continue
            i = t + first
            lv = float(lv_full[i]) if i < len(lv_full) else math.nan
            res = bool(st_[k]) and not math.isnan(lv)
            for s in (1, -1):
                dv, got = _f(r.rec[DIST_SIDE[s]][t]), _f(r.rec[ETA_FIELDS[s]][t])
                want = math.nan if math.isnan(dv) else float(
                    s10.f_eta(np.array([dv]), lv if res else 0.0, res, c.H)[0])
                if ps is not None:
                    n_plain += int(not (math.isnan(want) and math.isnan(got)) and not rel_eq(got, want, ETA_TOL))
                    want = ps.eta_star(dv, lv_store[i] if res else 0.0, res, c.H, s10)
                n_chk += 1
                if not (math.isnan(want) and math.isnan(got)) and not rel_eq(got, want, ETA_TOL):
                    bad.append({"bar": t, "side": s, "eta": got, "want": want})
        c2[k] = {"checked": n_chk, "mismatches": len(bad), "first": bad[:max(details, 5)], "prior_static": st_[k],
                 "reference": "formula" if ps is None else "formula through PineTS storage (DEV-80)",
                 **({} if ps is None else {"mismatches_plain_formula": n_plain}), "pass": not bad}
    rep["C2"] = {**c2, "pass": all(v["pass"] for v in c2.values())}
    # ---- C3 and Σ ---------------------------------------------------------------------------------------------------
    have_t = all(TGT_SIDE[s] in tg_res for s in (1, -1))
    rep["C3"] = {"pass": have_t and all(tg_rep[TGT_SIDE[s]]["pass"] for s in (1, -1)),
                 **({} if have_t else {"why": "Target ▲ / ▼ price are not compared (target_fields)"})}
    sigma: Dict[int, List[int]] = {1: [], -1: []}
    for s in (1, -1):
        if TGT_SIDE[s] not in tg_res:
            continue
        att = tg_res[TGT_SIDE[s]][1].attributed
        for i in tg_res[TGT_SIDE[s]][0]:
            u = i - d
            if u >= DS_WARM and i in att and _cause_key(att[i]).split(":")[0] in ("P", "U", "S"):
                sigma[s].append(u)
    # ---- C4: the hybrid ring over L's bars ------------------------------------------------------------------------
    nL = c.late.n
    h_eta = {s: list(eta["later"][s]) for s in (1, -1)}
    h_pres = {s: [u >= DS_WARM and bool(as_int(eng["later"][u])) and not isna(h_eta[s][u]) for u in range(nL)]
              for s in (1, -1)}
    for s in (1, -1):
        for u in sigma[s]:
            i = u + d
            fv = c.E(ETA_FIELDS[s], i)
            h_eta[s][u] = fv
            h_pres[s][u] = bool(as_int(c.E("engine", i))) and not isna(fv)
    hyb = ds_bruteforce(h_eta, eng["later"], counts["earlier"], present=h_pres)
    hyb_o = ds_bruteforce(h_eta, eng["later"], "raw" if counts["earlier"] == "tv9_fix" else "tv9_fix",
                          present=h_pres)
    lo = c.tail_lo if ds_from is None else max(c.d, int(ds_from) + d)
    bad4, split4 = [], 0
    for i in range(lo, c.N):
        u = i - d
        for s in (1, -1):
            if not _ds_same(hyb[s][u], c.E(DS_SIDE[s], i)):
                bad4.append({"i": i, "j": u, "side": s})
                split4 += int(_ds_same(hyb_o[s][u], c.E(DS_SIDE[s], i)))
    rep["C4"] = {"compared_from": lo, "compared_to": c.N, "mismatches": len(bad4), "first": bad4[:max(details, 5)],
                 "raw_tv9_split": split4, "pass": not bad4}
    # ---- verdict and attribution ----------------------------------------------------------------------------------
    ok = all(rep[k]["pass"] for k in ("C1", "C2", "C3", "C4"))
    all_sigma = sorted(set(sigma[1]) | set(sigma[-1]))
    attributed: Dict[str, Dict[int, str]] = {DS_SIDE[s]: {} for s in (1, -1)}
    if ok:
        for s in (1, -1):
            for i in c.disagreements(DS_SIDE[s], lo=lo):
                j = i - d
                k = bisect.bisect_right(all_sigma, j)
                if not (k and j - all_sigma[k - 1] <= DS_RING_BARS - 1):
                    raise AssertionError(f"R-94: DS {DS_SIDE[s]} difference at j = {j} with no Σ slot in "
                                         f"[{j - DS_RING_BARS + 1}, {j}] although C1-C4 hold")
                attributed[DS_SIDE[s]][i] = f"ring:Σ@{all_sigma[k - 1]}"
    n_cmp = max(0, c.N - lo)
    rep.update({"pass": ok, "sigma": {DS_SIDE[s]: len(sigma[s]) for s in (1, -1)},
                "last_sigma_j": all_sigma[-1] if all_sigma else None,
                "attributed": {f: {"bars": len(a), "share_pct": None if not n_cmp else round(100.0 * len(a) / n_cmp, 4),
                                   "last_j": None if not a else max(a) - d} for f, a in attributed.items()}})
    return {"report": rep, "attributed": attributed, "lo": lo}


def eta50_verdict(c: "Comparison", tg_res: Mapping[str, Tuple[List[int], "TargetAttribution"]],
                  details: int = 0) -> Dict[str, Any]:
    """R-94 / DEV-53 ETA50 of side s on bar i: where "Target s price" disagrees it takes that disagreement's verdict;
    otherwise, where "Dist s ATR" disagrees, the distance's verdict (R-68); otherwise it must be identical (its code,
    exactly). Gated as a P6-S1 series (tail agreement, the 2·H rule on unattributed bars) and, in addition, 0 bars
    that break the identity clause."""
    out: Dict[str, Any] = {}
    dsets = {f: set(v[0]) for f, v in tg_res.items()}
    for s in (1, -1):
        f = ETA50_FIELDS[s]
        dis = [i for i in range(c.d, c.N) if not _ds_same(c.E(f, i), c.L(f, i))]
        att: Dict[int, str] = {}
        ident: List[int] = []
        for i in dis:
            found = False
            for src, tag in ((TGT_SIDE[s], "target"), (DIST_SIDE[s], "dist")):
                if src in tg_res:
                    if i in dsets[src]:
                        found = True
                        if i in tg_res[src][1].attributed:
                            att[i] = f"{tag}:" + tg_res[src][1].attributed[i]
                        break
                elif not same(c.E(src, i), c.L(src, i), c.tol):
                    found = True                         # not judged by this tool: unattributed, no identity breach
                    break
            if not found:
                ident.append(i)
        r = series_report(c, f, dis, att, details=details)
        r["identity_breaches"] = len(ident)
        r["identity_breach_first_j"] = [i - c.d for i in ident[:5]]
        r["pass"] = r["pass"] and not ident
        out[f] = r
    return out


# =====================================================================================================================
# 6c. DEV-56 / DEV-57 P6-S1 classes: "DOL side" (carried hold state), M20 (binding / NOT RUN), tail-only plots
# =====================================================================================================================
DOL_FIELD = "dolSide"            # "DOL side −1/0/+1 [K2·L4]" (R-106 plot 1; SUT-R `classicSide` before G4)
LEAD_FIELD = "leadSide"          # probe "_p leadSide" (R-106 item 9)
CZ_FIELDS = ("czCh", "czChSide")  # probe: the hold's challenger count after the bar, and its side
HOLD_BARS = 2                    # R-19: another leading side takes over after 2 consecutive engine bars
HOLD_CAUSES = frozenset({"W", "P", "U", "S"})   # DEV-56 (i): the target disagreement on i is attributed by these
#: DEV-56 M20 class: the data-window plots (required) and the probe fields compared where both runs export them
M20_DW = ("rangeQ10", "rangeQ90", "covHat")
M20_RINGQ = ("q10Ring", "q50Ring", "q90Ring")    # R-87: quantiles of R_{H,g}; "q10H".. = the displayed band (DEV-82)
M20_PROBE = ("coneStatus", "q10H", "q50H", "q90H", *M20_RINGQ, "mHg", "emH", "nH0", "nH1", "nH2", "covN", "covIn", "covBelow",
             "covAbove", "fqs")
M20_RING = ("nH0", "nH1", "nH2")  # the three k = H ring sizes (DEV-57: read from the later run's probe fields)
TAIL_ONLY_REQUIRED = ("volPct",)  # DEV-47 / DEV-56: Vol percentile stays tail-only
TAIL_ONLY_OPTIONAL = ("vState",)  # DEV-56 §1.3: the Hys-B state keeps DEV-47's tail gate (gated where exported)
STRUCK = {"marker": ("markEvt",), "state": ("sgState",), "stop": ("stop",), "crrP": ("crrP",)}
OUT_OF_SCOPE = "OUT OF SCOPE (DEV-56)"
M20_NOT_RUN = "PASS (M20 NOT RUN)"
RULES = ("auto", "dev56", "legacy")


def pine_round(x: float) -> int:
    """Pine's round(): half away from zero (Python's round() is half-to-even)."""
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def m20_stride(H: int) -> int:
    """ARCH §9 coverage self-check: origins every S = max(1, round(H/12)) bars."""
    return max(1, pine_round(H / 12.0))


def n_cov(H: int, S: int) -> int:
    """N_cov = ceil(25·H/S) (rounded up, ARCH §9)."""
    return -(-25 * H // S)


def hold_step(shown: int, k: int, cs: int, lead: int, has: Callable[[int], bool]) -> Tuple[int, int, int]:
    """One engine bar of ARCH §20.2 R-19's Classic-zone hold as VALIDATION_PLAN DEV-56 (iii) states it: the leading
    side is shown; another leading side takes over after 2 consecutive engine bars, and at once when nothing is shown
    or the shown side has no T; with no leading side, the shown side is kept while its T exists. `has(s)` = side s has
    a T. Returns (shown, challenger count, challenger side) after the bar (the count is 0 or 1 after a bar, as the
    probe's czCh). SP-35: a leading side without a T is no leading side; a bar on which the leading side equals the
    shown side, or there is none, ends a challenge ("consecutive")."""
    if lead != 0 and not has(lead):
        lead = 0
    if shown == 0 or not has(shown):
        return (lead if lead != 0 else 0), 0, 0
    if lead == 0 or lead == shown:
        return shown, 0, 0
    k = k + 1 if cs == lead else 1
    if k >= HOLD_BARS:
        return lead, 0, 0
    return shown, k, lead


def replay_hold(c: Comparison, run: str, i: int, hi: int) -> Optional[int]:
    """DEV-56 (iii) for one run: replay R-19's hold from bar i (its exported DOL side and, where the probe exports
    them, czCh / czChSide on i) on the run's own leadSide and target presence over (i, hi]; non-engine bars carry the
    shown side. Returns the first bar in (i, hi] whose exported DOL side the replay does not reproduce, else None."""
    src = c.early if run == "earlier" else c.late
    shown = side_of(c.value(run, DOL_FIELD, i))
    k = as_int(c.value(run, "czCh", i)) if "czCh" in src.rec else 0
    k = 0 if k is None else k
    if "czChSide" in src.rec:
        cs = side_of(c.value(run, "czChSide", i))
    else:
        cs = side_of(c.value(run, LEAD_FIELD, i)) if k else 0
    eng = "engine" in src.rec
    for t in range(i + 1, hi + 1):
        if not eng or as_int(c.value(run, "engine", t)) == 1:
            def has(s: int, t: int = t) -> bool:
                return not isna(c.value(run, TGT_SIDE[s], t))
            shown, k, cs = hold_step(shown, k, cs, side_of(c.value(run, LEAD_FIELD, t)), has)
        if side_of(c.value(run, DOL_FIELD, t)) != shown:
            return t
    return None


def _root(cause: str) -> str:
    return cause.split(":")[0]


def dol_side_class(c: Comparison, tg_res: Mapping[str, Tuple[List[int], "TargetAttribution"]],
                   whole_file: Optional[bool], details: int = 0) -> Tuple[Dict[str, Any], List[str]]:
    """VALIDATION_PLAN DEV-56 as amended by DEV-57: "DOL side −1/0/+1 [K2·L4]", the target class. A disagreement on j
    is attributed only as carried hold state, when (i) the latest bar i <= j on which either side's target (price or
    presence) differs between the runs is attributed by W, P, U or S, (ii) both runs' leadSide agree on (i, j], and
    (iii) replaying R-19's hold from i on each run's own leadSide and target presence reproduces both runs' DOL side
    on (i, j]. Anything else is unattributed and fails closed (an equal-target leadSide difference included).
    Gates: the tail (>= 98% of the last 1,000 bars, every disagreement), the 2·H rule on the unattributed ones and the
    2% cap on the attributed ones other than W, read only on a whole-file pair (DEV-55; else NOT APPLICABLE)."""
    notes: List[str] = []
    dis = c.disagreements(DOL_FIELD)
    has_lead = c.has(LEAD_FIELD)
    if not has_lead:
        notes.append("DOL side: leadSide is not exported by both runs: no disagreement can be attributed (DEV-56 (ii))")
    results = {s: (tg_res[TGT_SIDE[s]][1] if TGT_SIDE[s] in tg_res else _price_result(c, TGT_SIDE[s]))
               for s in (1, -1)}
    tdiff = sorted(set(c.disagreements(TGT_SIDE[1])) | set(c.disagreements(TGT_SIDE[-1])))
    lead_diff = c.disagreements(LEAD_FIELD) if has_lead else []
    att: Dict[int, str] = {}
    detail: Dict[int, Any] = {}
    why_n: Dict[str, int] = {}
    replay_cache: Dict[int, Tuple[Optional[int], Optional[int]]] = {}
    hi_by_i: Dict[int, int] = {}
    anchors: Dict[int, Optional[int]] = {}
    for j in dis:
        k = bisect.bisect_right(tdiff, j)
        anchors[j] = tdiff[k - 1] if k else None
        if anchors[j] is not None:
            hi_by_i[anchors[j]] = max(hi_by_i.get(anchors[j], j), j)
    if has_lead:
        for i, hi in hi_by_i.items():
            replay_cache[i] = (replay_hold(c, "earlier", i, hi), replay_hold(c, "later", i, hi))
    for j in dis:
        i = anchors[j]
        why = None
        root = None
        if i is None:
            why = "(i) no target difference at or before j"
        else:
            causes = []
            for s in (1, -1):
                f = TGT_SIDE[s]
                if not same(c.E(f, i), c.L(f, i), c.tol):
                    cz = results[s].attributed.get(i)
                    causes.append(None if cz is None else _root(cz))
            if any(cz not in HOLD_CAUSES for cz in causes):
                why = "(i) the target difference on i is unattributed"
            else:
                root = "W" if all(cz == "W" for cz in causes) else next(cz for cz in causes if cz != "W")
        if why is None and not has_lead:
            why = "(ii) leadSide not exported"
        if why is None:
            kk = bisect.bisect_right(lead_diff, i)
            if kk < len(lead_diff) and lead_diff[kk] <= j:
                why = "(ii) leadSide differs on (i, j]"
        if why is None:
            fe, fl = replay_cache[i]
            if (fe is not None and fe <= j) or (fl is not None and fl <= j):
                why = "(iii) the hold replay does not reproduce the exported DOL side"
        if why is None:
            att[j] = f"{root}:hold@{i - c.d}"
            detail[j] = {"cause": att[j], "i_j": i - c.d}
        else:
            why_n[why.split(" ")[0]] = why_n.get(why.split(" ")[0], 0) + 1
            detail[j] = {"cause": None, "why": why, "i_j": None if i is None else i - c.d}
    # W is "later bar j < 13" (R-67): a hold carried from a W anchor onto a bar j >= 13 is not W and counts in the cap
    # (as R-67's S after a W bar does)
    cap = _cap_gate(c, {j: (v if j - c.d < W_BARS else "carried:" + v) for j, v in att.items()}, _root)
    non_w = cap["non_W"]
    be = {"cap_needs_later_bars": math.ceil(Fraction(non_w) / CAP_SHARE) + W_BARS,
          "tail_max_disagreements": int(c.tail - math.ceil(c.min_agree * c.tail - 1e-9))}
    gates: Dict[str, Any] = {}
    cap_status = "PASS" if cap["pass"] else "FAIL"
    if whole_file is not True:
        cap_status = "NOT APPLICABLE"
        notes.append("DOL side cap NOT APPLICABLE: not a whole-file pair (DEV-55; never counted as passed)")
    else:
        gates["cap"] = cap
    # DEV-57: every bar where the targets agree and leadSide differs, with both runs' units, distances and priors
    eq = []
    for i in lead_diff:
        if all(same(c.E(TGT_SIDE[s], i), c.L(TGT_SIDE[s], i), c.tol) for s in (1, -1)):
            row = {"j": i - c.d}
            for f in (LEAD_FIELD, "atr14", "dUp", "dDn", "pPriorUp", "pPriorDn"):
                if c.has(f):
                    row[f] = [c.E(f, i), c.L(f, i)]
            eq.append(row)
    info = {"rule": "DEV-56 / DEV-57 carried hold state (R-19)", "whole_file": whole_file, "cap": cap,
            "cap_status": cap_status, "break_even": be, "unattributed_why": why_n,
            "lead_diff_equal_targets": {"n": len(eq), "bars": eq[:200]},
            "probe_cz": [f for f in CZ_FIELDS if c.has(f)]}
    rep = series_report(c, DOL_FIELD, dis, att, gates, details=details, extra=detail, info=info,
                        list_unattributed=True)
    rep["cap_status"] = cap_status
    return rep, notes


# ---- the shown target under R-142 (DEV-73, DEV-74; ARCH §20.2 R-148): the class in force since S17 ------------------
TGT_FIELD = "dolTarget"           # the shown target's identity: its packed key and side (`t5 T hid`, `t5 czSide`)
HOLD_PENDING = "SUT-R hold pending"                # DEV-73 / DEV-74: NOT RUN with this cause, never a pass
HOLD_NOT_EXPORTED = "R-148 hold fields not exported"
HOLD_RULES = ("r142", "r19")
NOT_RUN = "NOT RUN"
#: why an episode is not attributed: R-148's three conditions
HOLD_WHY = {
    "(1)": "(1) the two shown targets are not both live in both runs' pools from this bar to the disagreement's end",
    "(2)": "(2) a run's R-142 replay does not reproduce its shown target",
    "(3)": "(3) the disagreement does not end on the first engine bar where both runs start a new hold",
}


def hold_missing(run: Run) -> List[str]:
    """The fields of R-148's replay the run does not export."""
    return missing_titles(run.rec)


def hold_not_run(e: Run, lt: Run) -> Optional[Dict[str, Any]]:
    """DEV-73 / DEV-74: the shown-target fields are NOT RUN while a run lacks a hold field; None when both have all."""
    miss = {lab: hold_missing(r) for lab, r in (("earlier", e), ("later", lt))}
    if not any(miss.values()):
        return None
    sutr = any(m and (r.meta.get("sutr_version") is not None or r.kind == "records")
               for m, r in ((miss["earlier"], e), (miss["later"], lt)))
    return {"status": NOT_RUN, "cause": HOLD_PENDING if sutr else HOLD_NOT_EXPORTED, "pass": None,
            "missing_n": {k: len(v) for k, v in miss.items()}, "missing": {k: v[:60] for k, v in miss.items()},
            "of": len(required_titles())}


def hold_replays(c: Comparison) -> Dict[str, HoldReplay]:
    """Each run's own R-142 replay from its first bar (hold_replay.py), on its own bars."""
    out = {}
    for run, r in (("earlier", c.early), ("later", c.late)):
        lo = c.first_bar(run)
        hi = min(c.N, lo + r.n)
        o = c.r67
        out[run] = HoldReplay(r.rec, [float(x) for x in o.high[lo:hi]], [float(x) for x in o.low[lo:hi]],
                              [float(x) for x in o.close[lo:hi]], c.mode).run()
    return out


def hold_episodes(c: Comparison, dis: Sequence[int], rp: Mapping[str, HoldReplay]) -> List[Dict[str, Any]]:
    """The maximal runs [a, b] of consecutive shown-target disagreements, judged by R-148's three conditions. A bar i of
    [a, b] is attributed only when all three hold (SP-39):
      (1) on every bar of [i, b] both runs show a target, and each run's key is in the near set of its side in BOTH
          runs (the near set = live state and d <= 6.6: the R-93 export; an unreadable near set fails closed). So the
          attributed bars are an end part [s, b] of the disagreement: bars before s (the later run's first 13 bars show
          nothing; a level only one pool holds) stay unattributed;
      (2) neither run's replay has a mismatch from its first bar up to b + 1 (the bar the disagreement ends on);
      (3) b + 1 is inside both runs and is the first engine bar >= a on which both runs start a new hold. A common
          start inside [a, b] fails it: two holds that began together do not differ in phase."""
    E, L, d = rp["earlier"], rp["later"], c.d
    eps: List[List[int]] = []
    for i in dis:
        if eps and i == eps[-1][1] + 1:
            eps[-1][1] = i
        else:
            eps.append([i, i])
    bad_e, bad_l = sorted(E.mismatch), sorted(L.mismatch)
    out = []
    for a, b in eps:
        fail: List[str] = []
        lo = b + 1                                         # the first bar of the end part on which (1) holds
        for i in range(b, a - 1, -1):
            ke, kl, se, sl = E.key[i], L.key[i - d], E.side[i], L.side[i - d]
            ok = ke is not None and kl is not None and se != 0 and sl != 0
            if ok:
                for k, s in ((ke, se), (kl, sl)):
                    ne, nl = E.near(s, i), L.near(s, i - d)
                    ok = ok and ne is not None and nl is not None and k in ne and k in nl
            if not ok:
                break
            lo = i
        end = min(b + 1, c.N - 1)
        if (bad_e and bad_e[0] <= end) or (bad_l and bad_l[0] <= end - d):
            fail.append("(2)")
        both = next((i for i in range(a, end + 1) if i in E.starts and (i - d) in L.starts), None)
        if b + 1 >= c.N or both != b + 1:
            fail.append("(3)")
        if lo > b:
            fail.insert(0, "(1)")                          # not both live in both pools on the last bar: nothing attributed
        att_from = lo if not fail else None
        out.append({"a": a, "b": b, "j_a": a - d, "j_b": b - d, "bars": b - a + 1,
                    "attributed_bars": 0 if att_from is None else b - att_from + 1, "attributed_from": att_from,
                    "live_from_j": None if lo > b else lo - d, "whole": att_from == a, "fails": fail,
                    "both_start_j": None if both is None else both - d, "at_data_end": b + 1 >= c.N})
    return out


def side_flip(c: Comparison, dis_side: Sequence[int], attributed: Mapping[int, str]) -> Dict[str, Any]:
    """DEV-66's side-flip rate under R-142 (DEV-73): report only, never gated. The share of compared bars whose shown
    side ("DOL side") differs between the two runs, attributed or not, and the bars on which the two shown targets lie
    on opposite sides of the close."""
    n = c.N - c.d
    opp, both = [], 0
    for i in range(c.d, c.N):
        pe, pl, px = c.E("t5 T price", i), c.L("t5 T price", i), float(c.r67.close[i])
        if isna(pe) or isna(pl) or not c.E("t5 T hid", i) or not c.L("t5 T hid", i):
            continue
        both += 1
        if (float(pe) - px) * (float(pl) - px) < 0:
            opp.append(i)
    att = [i for i in dis_side if i in attributed]
    tail_n = sum(1 for i in dis_side if i >= c.tail_lo)
    return {"rule": "DEV-66 side-flip rate under R-142 (report only)", "report_only": True, "later_start": c.d,
            "compared_bars": n, "side_differs": len(dis_side),
            "side_differs_share": None if n == 0 else round(len(dis_side) / n, 6),
            "side_differs_attributed": len(att), "side_differs_unattributed": len(dis_side) - len(att),
            "side_differs_tail": tail_n, "tail_bars": c.N - c.tail_lo,
            "last_side_differs_j": None if not dis_side else max(dis_side) - c.d,
            "both_show_a_target": both, "opposite_sides_of_price": len(opp),
            "opposite_sides_first_j": [i - c.d for i in opp[:20]]}


def shown_target_class(c: Comparison, whole_file: Optional[bool], details: int = 0
                       ) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any], Dict[str, Any], List[str]]:
    """The shown target and "DOL side" under R-142. A disagreement is attributed to "hold phase (R-142)" only under
    R-148's three conditions (hold_episodes); everything else is unattributed, R-67's causes included (R-148 names no other cause; the bars where R-67 attributes a side's target are only counted).
    Gates per series: the tail (>= 98%, every disagreement), 2·H on the unattributed ones, the 2% cap on the attributed
    ones (whole-file pairs, DEV-55) and `replay`: neither run's R-142 replay has a mismatch on any bar (DEV-74 X-DOL;
    this is what PC-HOLD1 must fail). Returns (series, replay report, side-flip report, notes)."""
    notes: List[str] = []
    rp = hold_replays(c)
    E, L, d = rp["earlier"], rp["later"], c.d
    dis = [i for i in range(d, c.N) if (E.key[i], E.side[i]) != (L.key[i - d], L.side[i - d])]
    # the exported "DOL side" plot is the hold's side (R-142): a plot that departs from t5 czSide is an engine defect
    plot_bad = {run: sum(1 for t in range(h.n) if side_of(r.rec[DOL_FIELD][t]) != h.side[t])
                for run, r, h in (("earlier", c.early, E), ("later", c.late, L))}
    dis_side = c.disagreements(DOL_FIELD)
    eps = hold_episodes(c, dis, rp)
    att: Dict[int, str] = {}
    detail: Dict[int, Any] = {}
    why_n = {k: 0 for k in HOLD_WHY}
    for x in eps:
        for i in range(x["a"], x["b"] + 1):
            row: Dict[str, Any] = {"episode_j": [x["j_a"], x["j_b"]]}
            if x["attributed_from"] is not None and i >= x["attributed_from"]:
                att[i] = HOLD_CAUSE
            else:
                live = x["live_from_j"] is not None and i - d >= x["live_from_j"]
                ks = ([] if live else ["(1)"]) + [k for k in x["fails"] if k != "(1)"]
                for k in ks:
                    why_n[k] += 1
                row["why"] = [HOLD_WHY[k] for k in ks]
            detail[i] = row
    nm = {run: len(h.mismatch) for run, h in rp.items()}
    replay = {"rule": "R-142 replay of each run from its own probe (R-148; compared: key, side, hCh, dolWhy, start "
                      "bar, rival)", "pass": not any(nm.values()) and not any(plot_bad.values()),
              "mismatch_bars": nm, "dol_side_plot_differs": plot_bad,
              "runs": {run: h.report() for run, h in rp.items()}}

    def root(_cause: str) -> str:
        return HOLD_CAUSE                                  # never W: every attributed bar counts in the cap

    out: Dict[str, Dict[str, Any]] = {}
    for name, bars in ((TGT_FIELD, dis), (DOL_FIELD, dis_side)):
        a = {i: att[i] for i in bars if i in att}
        cap = _cap_gate(c, a, root)
        gates: Dict[str, Any] = {"replay": {"pass": replay["pass"], "mismatch_bars": nm,
                                            "dol_side_plot_differs": plot_bad}}
        if whole_file is True:
            gates["cap"] = cap
            status = "PASS" if cap["pass"] else "FAIL"
        else:
            status = "NOT APPLICABLE"
        info = {"rule": "ARCH §20.2 R-148 hold phase (R-142); DEV-73 / DEV-74", "whole_file": whole_file, "cap": cap,
                "cap_status": status}
        if name == TGT_FIELD:
            info.update({"episodes_n": len(eps), "episodes_attributed_whole": sum(1 for x in eps if x["whole"]),
                         "episodes_attributed_part": sum(1 for x in eps if x["attributed_bars"] and not x["whole"]),
                         "unattributed_why_bars": why_n, "episodes": eps[:200]})
        rep = series_report(c, name, bars, a, gates, details=0, info=info, list_unattributed=True)
        if details:
            get = ((lambda run, i: c.value(run, DOL_FIELD, i)) if name == DOL_FIELD else
                   (lambda run, i: [rp[run].key[i - c.first_bar(run)], rp[run].side[i - c.first_bar(run)]]))
            rep["disagreements"] = [{"i": i, "j": c.j(i), "earlier": get("earlier", i), "later": get("later", i),
                                     "attributed": a.get(i), "detail": detail.get(i)} for i in bars[:details]]
        rep["cap_status"] = status
        out[name] = rep
    if whole_file is not True:
        notes.append("DOL side cap NOT APPLICABLE: not a whole-file pair (DEV-55; never counted as passed)")
    # report only: bars R-148 leaves unattributed although R-67 attributes a side's target difference there
    un = [i for i in dis if i not in att]
    r67_bars = set()
    for s in (1, -1):
        ta = c.target_results.get(TGT_SIDE[s])
        r67_bars |= set() if ta is None else set(ta.attributed)
    out[TGT_FIELD]["rule"]["unattributed_with_an_R67_cause"] = sum(1 for i in un if i in r67_bars)
    if replay["pass"] is False:
        notes.append(f"R-142 replay mismatch: earlier {nm['earlier']} bars, later {nm['later']} bars; DOL side plot "
                     f"differs from t5 czSide on {plot_bad['earlier']} / {plot_bad['later']} bars")
    return out, replay, side_flip(c, dis_side, att), notes


def tail_only(c: Comparison, name: str) -> Dict[str, Any]:
    """A tail-only series (DEV-47): >= 98% agreement over the last 1,000 bars; the agreement share and the last
    differing bar are reported."""
    dis = c.disagreements(name, lo=c.tail_lo)
    r = {"field": name, **_tail(c, dis),
         "last_differing": None if not dis else {"i": dis[-1], "j": c.j(dis[-1])}}
    r["pass"] = bool(r["tail_pass"])
    return r


def m20_class(c: Comparison, S: Optional[int] = None, fields: Sequence[str] = ()) -> Dict[str, Any]:
    """VALIDATION_PLAN DEV-56 M20 class as amended by DEV-57: tail-only (>= 98% over the last 1,000 bars) for "Range
    q10/q90 at H", "Range coverage" and the probe's M20 fields; it binds only when the later run, at the first bar of
    the tail window, has every tercile's k = H ring full (W_g = 33·H) and has had it full for >= N_cov·S + H bars,
    read from the later run's exported ring sizes. Otherwise the pair reads "PASS (M20 NOT RUN)", never PASS.
    SP-36: "has had it full for n bars" = t0 - f >= n, f the first bar of the run of full bars that ends at t0."""
    H = c.H
    S_ = int(S) if S is not None else m20_stride(H)
    Wg = 33 * H
    ncov = n_cov(H, S_)
    need = ncov * S_ + H
    names = list(dict.fromkeys(list(M20_DW) + [f for f in M20_PROBE if c.has(f)] + list(fields)))
    ser = {f: tail_only(c, f) for f in names}
    j0 = c.tail_lo - c.d
    bind, why, since = False, None, None
    if not all(f in c.late.rec for f in M20_RING):
        why = "the later run exports no k = H ring sizes (nH0..nH2)"
    else:
        def full(j: int) -> bool:
            v = [as_int(c.late.rec[f][j]) for f in M20_RING]
            return all(x is not None and x >= Wg for x in v)
        if not full(j0):
            why = f"a k = H ring is not full (W_g = {Wg}) at the first tail bar (later bar {j0})"
        else:
            f0 = j0
            while f0 - 1 >= 0 and full(f0 - 1):
                f0 -= 1
            since = j0 - f0
            bind = since >= need
            if not bind:
                why = f"the rings have been full for {since} < N_cov·S + H = {need} bars at the first tail bar"
    no_rq = [f for f in M20_RINGQ if not c.has(f)]
    if no_rq and bind:                                     # DEV-82: a dropped quantity is NOT RUN, never a silent pass
        bind, why = False, f"the ring quantiles {', '.join(no_rq)} are not exported by both runs (R-87)"
    agree = all(s["pass"] for s in ser.values())
    last = [s["last_differing"]["j"] for s in ser.values() if s["last_differing"]]
    worst = min((s["tail_agree_pct"] for s in ser.values() if s["tail_agree_pct"] is not None), default=None)
    status = ("PASS" if agree else "FAIL") if bind else M20_NOT_RUN
    return {"rule": "DEV-56 M20 class (DEV-57: ring sizes from the later run's probe fields)", "H": H, "S": S_,
            "W_g": Wg, "N_cov": ncov, "need_full_bars": need, "first_tail_j": j0, "full_since_bars": since,
            "binding": bind, "why_not_run": why, "fields_not_compared": [f for f in M20_PROBE if not c.has(f)], "status": status, "pass": status == "PASS",
            "agree_pct_min": worst, "last_differing_j": max(last) if last else None,
            "covN_at_first_tail_bar": (as_int(c.late.rec["covN"][j0]) if "covN" in c.late.rec else None),
            "series": ser}


def aggregate_m20(reports: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """DEV-56: the M20 clause of P6-S1 passes only if every binding pair passes it and at least one pair binds on each
    SUT. `reports` are DEV-56 check() reports (params.sut names the SUT)."""
    per: Dict[str, Dict[str, Any]] = {}
    for r in reports:
        m = r.get("m20")
        if m is None:
            raise InputError("a report without the DEV-56 M20 class (a legacy report?)")
        sut = str(r["params"].get("sut") or "unknown")
        g = per.setdefault(sut, {"pairs": [], "binding": 0, "binding_failed": 0})
        g["pairs"].append({"offset": r["params"]["offset"], "status": m["status"],
                           "agree_pct_min": m["agree_pct_min"], "last_differing_j": m["last_differing_j"],
                           "pair_verdict": r["verdict"]})
        if m["binding"]:
            g["binding"] += 1
            g["binding_failed"] += 0 if m["pass"] else 1
    for g in per.values():
        g["pass"] = g["binding"] >= 1 and g["binding_failed"] == 0
        g["why"] = (None if g["pass"] else "no pair binds" if g["binding"] == 0 else "a binding pair fails")
    return {"rule": "DEV-56 M20 clause (every binding pair passes and >= 1 pair binds per SUT)", "per_sut": per,
            "side_flip": [r["side_flip"] for r in reports if r.get("side_flip")],
            "pass": bool(per) and all(g["pass"] for g in per.values())}


AMENDED_ONLY = "PASS (amended rule only)"          # DEV-66's label for a pair that passes only under rule (i)


def pre_results_reading(c: "Comparison", rep: Mapping[str, Any], pre: Mapping[str, Any], ident: Mapping[str, Any]
                        ) -> Dict[str, Any]:
    """DEV-66 reading (ii), the pre-results rule: §3.4 with DEV-3, DEV-48 and DEV-49 as written, before DEV-50. No
    disagreement is attributed: every target plot (prices, ATR-unit distances, the shown target and its side) needs
    >= 98% agreement on the tail and its last disagreement within 2·H bars of the later start; Draw Score is identical
    on the tail; K4 is identical where DEV-48 lets it bind. M20 and the tail-only plots have no clause there.
    The attributed classes, the caps, the replay gate and R-94's ring class are never read here."""
    ser: Dict[str, Any] = {}
    not_run: List[str] = []
    for out in ("targets", "dolSide"):
        v = rep[out]
        if v.get("status") == NOT_RUN:
            not_run.append(f"shown target NOT RUN ({v['cause']})")
            continue
        for f, s in v["series"].items():
            ser[f] = {"tail_agree_pct": s["tail_agree_pct"], "tail_mismatches": s["tail_mismatches"],
                      "bars_to_converge": s["bars_to_converge_all"], "mismatches": s["mismatches"],
                      "pass": bool(s["tail_pass"] and s["bars_to_converge_all"] <= c.two_h)}
    for f, s in _identity(c, DS_FIELDS).items():
        ser[f] = {"tail_agree_pct": s["tail_agree_pct"], "tail_mismatches": s["tail_mismatches"], "pass": s["identical"]}
    k4 = ident["k4On"]["status"]
    if k4 == "NOT RUN":
        not_run.append(f"K4 identity NOT RUN ({ident['k4On']['why_not_run']}; DEV-48)")
    if pre["length_met"] is not True:
        not_run.append("the P6-S1 length precondition is not met or not checked")
    if not pre["tail_full"]:
        not_run.append("tail window not full")
    failed = [f for f, s in ser.items() if not s["pass"]] + ([K4_FIELD] if k4 == "FAIL" else [])
    return {"rule": "DEV-66 (ii): §3.4 with DEV-3, DEV-48, DEV-49; no disagreement attributed", "series": ser, "k4On": k4,
            "failed": failed, "not_run": not_run, "status": "FAIL" if failed else (NOT_RUN if not_run else "PASS")}


def reported_verdict(verdict: str, pre_results: Optional[Mapping[str, Any]]) -> str:
    """DEV-66: a pair that passes under (i) and fails under (ii) carries the label, never a plain PASS."""
    if pre_results is None or pre_results["status"] != "FAIL":
        return verdict
    return {"PASS": AMENDED_ONLY, M20_NOT_RUN: "PASS (M20 NOT RUN; amended rule only)"}.get(verdict, verdict)


def resolve_rule(rule: str, e: Run, lt: Run) -> Tuple[str, Optional[str]]:
    """'dev56' or 'legacy'. 'auto' reads DEV-56 whenever either run exports the DOL side or leadSide; a pair with
    neither is graded by the superseded DEV-49 / DEV-50 rule and labelled so (SP-37, kept for the pre-DEV-56 fixtures;
    such a report is not a P6-S1 verdict)."""
    if rule not in RULES:
        raise InputError(f"rule must be one of {RULES} (got {rule!r})")
    if rule != "auto":
        return rule, None
    if any(f in r.rec for f in (DOL_FIELD, LEAD_FIELD) for r in (e, lt)):
        return "dev56", None
    return "legacy", ("rule auto: neither run exports dolSide or leadSide, so the superseded DEV-49 / DEV-50 rule ran "
                      "(LEGACY: not a P6-S1 verdict; DEV-56 struck the marker, state, stop and CRR′ clauses)")


def check(early: Any, late: Any, *, offset: Optional[int] = None, H: Optional[int] = None,
          mode: Optional[str] = None, range_needed: Optional[str] = None, w_cal: Optional[int] = None,
          tail: int = TAIL, min_agree: float = MIN_AGREE, tol: float = TOL,
          target_fields: Optional[Sequence[str]] = None, codes: Optional[Codes] = None,
          report_fields: Sequence[str] = (), identity: bool = True, details: int = 0,
          title_map: Optional[Mapping[str, str]] = None,
          target_hook: Optional[Callable[[Comparison, str, Sequence[int]], TargetAttribution]] = None,
          ohlc: Any = None, ohlc_offset: Optional[int] = None,
          roles: Optional[Mapping[str, TargetRole]] = None, ring: str = "auto",
          ds_count: Optional[Mapping[str, str]] = None, prior_static: Optional[bool] = None,
          ds_from: Optional[int] = None, eta50: str = "auto", rule: str = "auto",
          whole_file: Optional[bool] = None, file_rows: Optional[int] = None, m20_S: Optional[int] = None,
          m20_fields: Sequence[str] = (), sut: Optional[str] = None, hold: str = "r142",
          labels: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
    """Compare two runs under R-65 / DEV-49 and, for the targets, R-67 / R-68 (DEV-50, DEV-52). `early` / `late` are
    paths or dicts (see load_run). H, mode, range_needed and w_cal override the runs' meta (which must agree).
    `ohlc` (a path, DataFrame, column mapping or bar list; row `ohlc_offset` = the earlier run's bar 0) gives the
    data when the runs carry no `ohlc`. `roles` adds or replaces TargetRole entries.
    Draw Score (R-94 / DEV-53): `ring` "on" applies the ring class (needs etaStarUp/Dn, engine, dUp/dDn in both runs),
    "auto" (default) applies it when both runs export eta* and the engine flag and W9's strict identity otherwise
    (reported, noted), "off" = W9's strict identity. `ds_count` {"earlier"|"later": "raw"|"tv9_fix"} overrides each
    run's DS count mode (default meta.dsCount, else tv9_fix for SUT-R, raw for PineTS), `prior_static` the prior
    cell's static clause for C2, `ds_from` the first later bar j of the DS comparison (BUILD_PLAN b; default the
    tail). `eta50` "on" / "auto" / "off": the ETA50 verdict on eta50Up / eta50Dn.
    `rule` (VALIDATION_PLAN DEV-56): "dev56" grades the DOL-only P6-S1 (targets, "DOL side", M20, Vol percentile, the
    identities; marker, state, stop and CRR′ OUT OF SCOPE), "legacy" the superseded DEV-49 / DEV-50 rule (history
    only), "auto" (default) DEV-56 whenever either run exports dolSide or leadSide. `whole_file` (or `file_rows`, the
    data file's row count, with the earlier run starting at row 0) says whether the pair reads the whole file (DEV-55:
    the DOL side cap is NOT APPLICABLE otherwise). `m20_S` overrides the coverage stride S, `m20_fields` adds M20
    fields, `sut` labels the SUT for aggregate_m20. `hold` (DEV-73, DEV-74): "r142" (default) grades the shown target and
    "DOL side" under R-142 with R-148's hold phase class and the replay gate; a run without the R-148 fields makes
    them NOT RUN ("SUT-R hold pending"), so the verdict is never PASS. "r19" is the superseded R-19 class (S16 era;
    history only). `labels` (tf, dataset) go to the side-flip report. Returns the report dict."""
    if hold not in HOLD_RULES:
        raise InputError(f"hold must be one of {HOLD_RULES} (got {hold!r})")
    if ring not in ("auto", "on", "off") or eta50 not in ("auto", "on", "off"):
        raise InputError(f"ring / eta50 must be auto, on or off (got {ring!r}, {eta50!r})")
    e = early if isinstance(early, Run) else load_run(early, "earlier", title_map)
    lt = late if isinstance(late, Run) else load_run(late, "later", title_map)
    e.label, lt.label = e.label or "earlier", lt.label or "later"
    rule_, auto_note = resolve_rule(rule, e, lt)
    legacy = rule_ == "legacy"

    def pick(arg: Any, a: Any, b: Any, what: str) -> Any:
        if arg is not None:
            return arg
        if a is not None and b is not None and a != b:
            raise InputError(f"the runs disagree on {what}: {a!r} vs {b!r}")
        return a if a is not None else b

    H_ = pick(H, e.H, lt.H, "H")
    if H_ is None or int(H_) < 1:
        raise InputError("H is unknown: pass H (the runs' meta has none)")
    mode_ = _norm_mode(pick(_norm_mode(mode), e.mode, lt.mode, "mode"))
    if mode_ is None:
        raise InputError("the operating mode is unknown: pass mode FAST or BALANCED")
    rn = _norm_range(pick(_norm_range(range_needed), e.range_needed, lt.range_needed, "Range needed")) or RANGE_PROV
    wc = pick(w_cal, e.w_cal, lt.w_cal, "W_cal")
    for r_ in (e, lt):                                 # an argument never overrides a setting the run itself exports
        for title, have, given, what in ((H_TITLE, r_.H, H_, "H"), (WCAL_TITLE, r_.w_cal, wc, "W_cal")):
            if title in r_.rec and have is not None and int(have) != int(given):
                raise InputError(f"{r_.label}: {what} {given} was given but {title!r} exports {have}")
    c = Comparison(e, lt, offset=offset, H=int(H_), mode=mode_, range_needed=rn, w_cal=None if wc is None else int(wc),
                   tail=int(tail), min_agree=float(min_agree), tol=float(tol), codes=codes or Codes())
    c.roles.update(roles or {})
    c.ohlc_src, c.ohlc_offset = ohlc, ohlc_offset
    tfields = tuple(target_fields) if target_fields is not None else OUTPUTS["targets"]
    outputs = dict(OUTPUTS, targets=tfields)
    if legacy:
        c.need(*(f for fs in outputs.values() for f in fs), *AUX_FIELDS)
    else:
        hold_gap = hold_not_run(e, lt) if hold == "r142" else None
        c.need(*tfields, *TGT_SIDE.values(), *(() if hold_gap else (DOL_FIELD,)), *TAIL_ONLY_REQUIRED, *M20_DW,
               *m20_fields)
        if whole_file is None and file_rows is not None:
            whole_file = (e.skip in (None, 0)) and e.n == int(file_rows)
    hook = target_hook or attribute_targets
    if hook is attribute_targets:
        missing = [f for f in tfields if f not in c.roles]
        if missing:
            raise InputError(f"no R-67 role for target fields {missing}: pass roles / --role")
        for f in tfields:
            role = c.roles[f]
            if role.kind in ("swept", "dist") and (role.price not in c.roles or c.roles[role.price].kind != "price"):
                raise InputError(f"{f}: its price plot {role.price!r} has no 'price' role")
            if role.kind in ("swept", "dist"):
                c.need(role.price)
        c.need(*_r67_fields(c.roles, tfields))
        if tfields:
            _ = c.r67                    # OHLC, times and units now, so an input error is raised before any result
        order = sorted(tfields, key=lambda f: _ROLE_RANK.get(c.roles[f].kind, 9))
    else:
        order = list(tfields)
    c.target_results = {}

    # ---- targets first (R-67's marker clause reads them; the windows below read marker disagreements only) ---------
    tg_res: Dict[str, Tuple[List[int], TargetAttribution]] = {}
    for fname in order:
        dis = c.disagreements(fname)
        ta = hook(c, fname, dis)
        if not isinstance(ta, TargetAttribution):
            raise TypeError("the target hook must return TargetAttribution")
        dset = set(dis)
        bad = [i for i in ta.attributed if i not in dset]
        if bad:
            raise ValueError(f"the target hook attributed bars that do not disagree: {bad[:5]}")
        c.target_results[fname] = ta
        tg_res[fname] = (dis, ta)

    notes: List[str] = [auto_note] if auto_note else []
    rep: Dict[str, Any] = {}
    m20: Optional[Dict[str, Any]] = None
    sflip: Optional[Dict[str, Any]] = None
    if legacy:
        # ---- the superseded DEV-49 / DEV-50 rule, kept for history (rule='legacy' / --legacy) ---------------------
        # ---- marker events -------------------------------------------------------------------------------------------
        mk = c.disagreements("markEvt")
        mk_attr: Dict[int, str] = {}
        mk_detail: Dict[int, Any] = {}
        for b in mk:
            ok, det = attribute_marker(c, b)
            mk_detail[b] = det
            if ok:
                mk_attr[b] = (det["codes"] or det["vdiff"])[0]
        win = MarkerWindow(c, mk)

        rep["marker"] = {"series": {"markEvt": series_report(c, "markEvt", mk, mk_attr, details=details,
                                                             extra=mk_detail)}}
        # ---- state ---------------------------------------------------------------------------------------------------
        st = c.disagreements("sgState")
        st_attr = {t: cause for t in st for cause in [win.cause(t)] if cause}
        rep["state"] = {"series": {"sgState": series_report(c, "sgState", st, st_attr, details=details)}}
        # ---- stop and CRR′ -------------------------------------------------------------------------------------------
        for out_name, fname in (("stop", "stop"), ("crrP", "crrP")):
            dis = c.disagreements(fname)
            att = {}
            for t in dis:
                cause = win.cause(t) if c.live(t) else None
                if cause:
                    att[t] = "LIVE+" + cause
            rep[out_name] = {"series": {fname: series_report(c, fname, dis, att, details=details)}}
        # ---- targets (R-67 / R-68) -----------------------------------------------------------------------------------
        tg: Dict[str, Any] = {}
        for fname in tfields:
            dis, ta = tg_res[fname]
            tg[fname] = series_report(c, fname, dis, ta.attributed, ta.gates, details=details, extra=ta.detail,
                                      info=ta.info, list_unattributed=True)
        rep["targets"] = {"series": tg}
    else:
        # ---- DEV-56: marker event, state, stop and CRR′ are struck (OUT OF SCOPE, never PASS) ------------------------
        for out_name, fs in STRUCK.items():
            rep[out_name] = {"status": OUT_OF_SCOPE, "fields": list(fs), "pass": None}
        tg = {}
        for fname in tfields:
            dis, ta = tg_res[fname]
            tg[fname] = series_report(c, fname, dis, ta.attributed, ta.gates, details=details, extra=ta.detail,
                                      info=ta.info, list_unattributed=True)
        rep["targets"] = {"series": tg}
        if hold == "r19":
            ds_rep, ds_notes = dol_side_class(c, tg_res, whole_file, details=details)
            notes += ["hold r19: the superseded R-19 class graded the DOL side (S16 era, history only; not a P6-S1 "
                      "verdict of an R-142 build, DEV-73)"] + ds_notes
            rep["dolSide"] = {"series": {DOL_FIELD: ds_rep}}
        elif hold_gap:
            rep["dolSide"] = hold_gap
            sflip = {"rule": "DEV-66 side-flip rate under R-142 (report only)", "status": NOT_RUN,
                     "cause": hold_gap["cause"]}
        else:
            ser_h, replay_rep, sflip, ds_notes = shown_target_class(c, whole_file, details=details)
            notes += ds_notes
            rep["dolSide"] = {"series": ser_h, "replay": replay_rep}
        if hold == "r142":
            sflip.update({"tf": (labels or {}).get("tf"), "dataset": (labels or {}).get("dataset"), "sut": sut,
                          "later_start": c.d})
        rep["tailOnly"] = {"series": {f: tail_only(c, f) for f in
                                      list(TAIL_ONLY_REQUIRED) + [f for f in TAIL_ONLY_OPTIONAL if c.has(f)]}}
        m20 = m20_class(c, S=m20_S, fields=m20_fields)
    for v in rep.values():
        if "series" in v:
            v["pass"] = all(s["pass"] for s in v["series"].values())
    # ---- ETA50 (R-94 / DEV-53: the target's verdict, else the distance's, else identical) ----------------------------
    e50 = eta50 == "on" or (eta50 == "auto" and all(c.has(f) for f in ETA50_FIELDS.values()))
    if eta50 == "on":
        c.need(*ETA50_FIELDS.values())
    if e50:
        ser_ = eta50_verdict(c, tg_res, details=details)
        rep["eta50"] = {"series": ser_, "pass": all(v["pass"] for v in ser_.values())}
    elif eta50 == "auto":
        notes.append("ETA50 verdict NOT RUN: eta50Up / eta50Dn not exported by both runs")

    # ---- report-only fields (no attribution, not gated) -------------------------------------------------------------
    extra_rep = {}
    for fname in report_fields:
        c.need(fname)
        dis = c.disagreements(fname)
        r = series_report(c, fname, dis, {}, details=0)
        r.pop("pass"), r.pop("converge_pass")
        extra_rep[fname] = r

    # ---- preconditions and the identity checks (P6-S1 procedure, W9, DEV-48) -----------------------------------------
    after = c.N - c.d
    need_len = None if c.w_cal is None else c.w_cal + c.H + WARMUP_BARS
    pre = {"bars_after_later_start": after, "required": need_len,
           "length_met": None if need_len is None else after >= need_len,
           "tail_full": (c.N - c.tail_lo) >= c.tail}
    ident: Dict[str, Any] = {}
    if identity:
        c.need(*DS_FIELDS, K4_FIELD)
        ring_need = (*ETA_FIELDS.values(), "engine", "dUp", "dDn")
        if ring == "on":
            c.need(*ring_need)
        if ring == "on" or (ring == "auto" and all(c.has(f) for f in ring_need)):
            rc_ = ring_class(c, tg_res, tg, ds_count=ds_count, prior_static=prior_static, ds_from=ds_from,
                             details=details)
            lo, ds = rc_["lo"], {}
            for name in DS_FIELDS:
                dis = c.disagreements(name, lo=lo)
                att = rc_["attributed"][name]
                un = [i for i in dis if i not in att]
                ds[name] = {"compared": c.N - lo, "mismatches": len(dis), "attributed_ring": len(att),
                            "unattributed": len(un), "last_unattributed": None if not un else {"i": un[-1],
                                                                                              "j": c.j(un[-1])},
                            "identical": not un}
            ident["drawScore"] = {"rule": "DEV-53 ring class (ARCH §20.2 R-94)", "series": ds, "ring": rc_["report"],
                                  "pass": bool(rc_["report"]["pass"]) and all(v["identical"] for v in ds.values())}
        else:
            ds = _identity(c, DS_FIELDS)
            why = "ring='off'" if ring == "off" else "etaStarUp / etaStarDn / engine / dUp / dDn not in both runs"
            ident["drawScore"] = {"rule": "W9 strict identity", "series": ds, "ring": {"status": "NOT RUN", "why": why},
                                  "pass": all(v["identical"] for v in ds.values())}
            if ring == "auto":
                notes.append("DEV-53 ring class NOT RUN (" + why + "): Draw Score judged by W9's strict identity; "
                             "C1 / C2 unchecked")
        k4 = _identity(c, (K4_FIELD,))[K4_FIELD]
        before = c.tail_lo - c.d            # bars the later run holds before the window (the earlier holds more)
        k4_need = None if c.w_cal is None else 2 * c.w_cal + c.H + WARMUP_BARS
        run_k4 = k4_need is not None and before >= k4_need and pre["tail_full"]
        ident["k4On"] = {**k4, "bars_before_window": before, "required": k4_need,
                         "status": ("PASS" if k4["identical"] else "FAIL") if run_k4 else "NOT RUN",
                         "why_not_run": None if run_k4 else ("W_cal unknown" if k4_need is None else
                                                             "fewer than 2·W_cal + H + 513 bars before the window"
                                                             if before < k4_need else "tail window not full")}

    failed = [k for k, v in rep.items() if v.get("status") not in (OUT_OF_SCOPE, NOT_RUN) and not v["pass"]]
    if identity and not ident["drawScore"]["pass"]:
        failed.append("drawScore")
    if identity and ident["k4On"]["status"] == "FAIL":
        failed.append("k4On")
    incomplete = []
    if pre["length_met"] is False:
        incomplete.append(f"fewer than W_cal + H + 513 = {need_len} bars after the later start ({after})")
    if pre["length_met"] is None:
        incomplete.append("W_cal unknown: the P6-S1 length precondition is not checked")
    if not pre["tail_full"]:
        incomplete.append(f"tail window holds {c.N - c.tail_lo} < {c.tail} bars")
    if identity and ident["k4On"]["status"] == "NOT RUN":
        incomplete.append("K4 identity NOT RUN (" + ident["k4On"]["why_not_run"] + "; DEV-48: never counted as passed)")
    if not legacy:
        if hold == "r19" and any("t5 hCh" in r_.rec for r_ in (e, lt)):
            incomplete.append("the run exports R-142's hold but --hold r19 graded it by the superseded rule (DEV-73: not "
                              "a P6-S1 verdict)")
        if hold == "r142" and not hold_gap and not any(
                x["holds_started"] for x in rep["dolSide"]["replay"]["runs"].values()):
            incomplete.append("neither run ever shows a target: the shown-target class compared nothing")
        if rep["dolSide"].get("status") == NOT_RUN:
            incomplete.append(f"shown target and DOL side NOT RUN ({rep['dolSide']['cause']}; DEV-73 / DEV-74: never "
                              f"counted as passed)")
        elif rep["dolSide"]["series"][DOL_FIELD]["cap_status"] == "NOT APPLICABLE":
            incomplete.append("DOL side cap NOT APPLICABLE (not a whole-file pair; DEV-55: never counted as passed)")
        if m20["status"] == "FAIL":
            failed.append("m20")
        elif m20["status"] == M20_NOT_RUN:
            incomplete.append("M20 NOT RUN (" + str(m20["why_not_run"]) + "; DEV-56: never counted as passed)")
    verdict = "FAIL" if failed else ("INCOMPLETE" if incomplete else "PASS")
    if verdict == "INCOMPLETE" and all(x.startswith("M20 NOT RUN") for x in incomplete):
        verdict = M20_NOT_RUN
    readings = pre_results_reading(c, rep, pre, ident) if identity and not legacy else None

    return {"tool": "start_point_check", "version": TOOL_VERSION, "rule": RULE if legacy else RULE_DEV56,
            "rule_in_force": "legacy" if legacy else "dev56", "hold_rule": None if legacy else hold, "m20": m20,
            "side_flip": sflip,
            "target_rule": (TARGET_RULE if hook is attribute_targets
                            else (getattr(hook, "__doc__", None) or "custom hook")),
            "target_rule_final": TARGET_RULE_FINAL if hook is attribute_targets else None,
            "params": {"offset": c.d, "earlier_bars": e.n, "later_bars": lt.n, "compared_from": c.d, "compared_to": c.N,
                       "H": c.H, "two_H": c.two_h, "mode": c.mode, "range_needed": c.range_needed, "W_cal": c.w_cal,
                       "tail": c.tail, "tail_from": c.tail_lo, "min_agree": c.min_agree, "tol": c.tol,
                       "attr_codes": sorted(ATTR_CODES), "vstate_block": sorted(c.codes.vstate_block),
                       "cone_allowed": sorted(c.cone_allowed), "target_fields": list(tfields),
                       "target_roles": {f: asdict(c.roles[f]) for f in tfields if f in c.roles},
                       "T0": None if c._r67 is None else c._r67.T0, "ring": ring, "eta50": eta50,
                       "ds_from": ds_from, "whole_file": whole_file, "sut": sut},
            "preconditions": pre, "outputs": rep, "identity": ident, "report_only": extra_rep,
            "failed": failed, "incomplete": incomplete, "notes": notes, "verdict": verdict,
            "pre_results": readings, "reported": reported_verdict(verdict, readings)}


def control_outcome(control: Mapping[str, Any], clean: Mapping[str, Any]) -> Dict[str, Any]:
    """R-67 / DEV-52 planted controls: a control FAILS (is detected) when its verdict fails, or when it leaves an
    unattributed target disagreement (j >= 13) on a bar where the unmodified copy, at the same file and skip, has
    none (per target plot). The 2·H allowance never passes a control. Both arguments are check() reports.

    A control's verdict is evidence only where its twin does not fail in the same way (DEV-53: "its twin must pass"): a
    clause that the unmodified copy fails too detects nothing. So detection needs one of: a clause that only the control
    fails, a new unattributed bar, or more R-142 replay mismatch bars than the copy. If the control fails only as its
    copy does, the status says so and it is not detected."""
    for k in ("offset", "compared_from", "compared_to"):
        if control["params"][k] != clean["params"][k]:
            raise InputError(f"the control and the unmodified copy differ in {k}: not the same file and skip")
    for k in ("H", "mode", "tail", "min_agree", "tol", "W_cal", "range_needed", "whole_file"):
        if control["params"].get(k) != clean["params"].get(k):
            raise InputError(f"the control and the unmodified copy were graded with different {k}")
    for k in ("rule_in_force", "hold_rule"):
        if control.get(k) != clean.get(k):
            raise InputError(f"the control and the unmodified copy were graded by a different {k}")
    new: Dict[str, List[int]] = {}
    for name, s in control["outputs"]["targets"]["series"].items():
        cl = clean["outputs"]["targets"]["series"].get(name)
        if cl is None:
            raise InputError(f"the unmodified copy's report has no target series {name!r}")
        base = set(cl["unattributed"].get("j", []))
        extra = [j for j in s["unattributed"].get("j", []) if j >= W_BARS and j not in base]
        if extra:
            new[name] = extra
    sc, sb = ((r["outputs"].get("dolSide") or {}).get("series") or {} for r in (control, clean))
    for name, s in sc.items():                             # the shown target and DOL side (PC-HOLD1, R-148)
        base = set(((sb.get(name) or {}).get("unattributed") or {}).get("j", []))
        extra = [j for j in s["unattributed"].get("j", []) if j >= W_BARS and j not in base]
        if extra and name in sb:
            new[name] = extra
    rc = ((control["outputs"].get("dolSide") or {}).get("replay") or {}).get("mismatch_bars")
    rb = ((clean["outputs"].get("dolSide") or {}).get("replay") or {}).get("mismatch_bars")
    # a clause or replay that the unmodified copy never evaluated (NOT RUN) says nothing on what the plant changed
    blind = [k for k, v in clean["outputs"].items() if v.get("status") == NOT_RUN]
    new_clauses = ([f for f in control["failed"] if f not in clean["failed"] and f not in blind]
                   if control["verdict"] == "FAIL" else [])
    replay_new = bool(rc) and bool(rb) and any(int(rc[k] or 0) > int(rb.get(k) or 0) for k in rc)
    detected = bool(new_clauses) or bool(new) or replay_new
    inherited = control["verdict"] == "FAIL" and not detected
    return {"detected": detected, "control_verdict": control["verdict"], "clean_verdict": clean["verdict"],
            "new_unattributed_j": {k: v[:50] for k, v in new.items()},
            "new_unattributed_n": {k: len(v) for k, v in new.items()},
            "newly_failed_clauses": new_clauses, "new_hold_replay_mismatch": replay_new,
            "status": ("FAILS (detected)" if detected else
                       "NOT DETECTED (it fails only clauses that its unmodified copy fails too or never ran: no evidence)" if inherited else
                       "PASSES (not detected: stop and return to the architect; the rule is not widened)"),
            "not_run_in_clean": blind,
            "hold_replay_mismatch_bars": rc,
            "clean_hold_replay_mismatch_bars": rb,
            "clean_passes": clean["verdict"] == "PASS"}


# =====================================================================================================================
# 7. CLI
# =====================================================================================================================


def clean(o: Any) -> Any:
    """The report with NaN as null (strict JSON)."""
    if isinstance(o, float) and math.isnan(o):
        return None
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if math.isnan(float(o)) else float(o)
    if isinstance(o, Mapping):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


def summary(r: Mapping[str, Any]) -> str:
    p = r["params"]
    head = ("start-point check (LEGACY R-65 / DEV-49, superseded by DEV-56; targets R-67 / R-68)"
            if r.get("rule_in_force") == "legacy" else
            "start-point check (P6-S1 per DEV-56 / DEV-57: targets R-67 / R-68, DOL side, M20, tail-only)")
    lines = [f"{head}: later run starts {p['offset']} bars later; "
             f"compared bars {p['compared_from']}..{p['compared_to'] - 1}; H = {p['H']} (2·H = {p['two_H']}), "
             f"{p['mode']}, Range needed = {p['range_needed']}; tail = last {p['tail']} bars from {p['tail_from']}",
             "target rule: " + ("custom hook" if r["target_rule_final"] is None else
                                (r["target_rule"] + (" (final)" if r["target_rule_final"] else " (NOT FINAL)")))]
    for out, v in r["outputs"].items():
        if v.get("status") == OUT_OF_SCOPE:
            lines.append(f"  {out:8s} {OUT_OF_SCOPE}")
            continue
        if v.get("status") == NOT_RUN:
            lines.append(f"  {out:8s} NOT RUN | cause {v['cause']} | missing fields earlier {v['missing_n']['earlier']}, "
                         f"later {v['missing_n']['later']} of {v['of']}: "
                         + ", ".join((v["missing"]["earlier"] or v["missing"]["later"])[:6]) + " …")
            continue
        for name, s in v["series"].items():
            if "attributed" not in s:                      # tail-only series
                lines.append(f"  {out:8s} {name:9s} {'PASS' if s['pass'] else 'FAIL'} | tail-only "
                             f"{s['tail_agree_pct']}% ({s['tail_mismatches']}/{s['tail_compared']}) | last differing "
                             f"{s['last_differing']}")
                continue
            a, u = s["attributed"], s["unattributed"]
            extra = ""
            rule = s.get("rule") or {}
            if "n_star" in rule:
                extra = f" | n* {rule['n_star']} (ceiling {rule['ceiling']})"
            lines.append(f"  {out:8s} {name:9s} {'PASS' if s['pass'] else 'FAIL'} | tail {s['tail_agree_pct']}% "
                         f"({s['tail_mismatches']}/{s['tail_compared']}) | btc all {s['bars_to_converge_all']} | "
                         f"unattributed n {u['n']} btc {u['bars_to_converge']} | attributed n {a['n']} btc "
                         f"{a['bars_to_converge']} ep {a['episodes']} longest {a['longest']} {a['causes']}"
                         + "".join(f" | gate {k}: {'PASS' if g.get('pass') else 'FAIL'}"
                                   + (f" (share {g.get('share')}, non-W {g.get('non_W')}/{g.get('compared_j13')})"
                                      if k == "cap" else f" (mismatch bars earlier {g['mismatch_bars']['earlier']}, "
                                      f"later {g['mismatch_bars']['later']})" if k == "replay" else "")
                                   for k, g in s["gates"].items()) + extra
                         + (f" | cap {s['cap_status']}" if "cap_status" in s else "")
                         + (f" | R-119 floored {'PASS' if rule['r119']['pass'] else 'FAIL'} (floor binds on "
                            f"{rule['r119']['floor_binds']['bars_n']} bars)" if "r119" in rule else ""))
    f_ = r.get("side_flip")
    if f_ and f_.get("status") == NOT_RUN:
        lines.append(f"  sideflip NOT RUN | cause {f_['cause']} | report only (DEV-66)")
    elif f_:
        lines.append(f"  sideflip report only (DEV-66, R-142) | side differs on {f_['side_differs']} of "
                     f"{f_['compared_bars']} bars (share {f_['side_differs_share']}; attributed "
                     f"{f_['side_differs_attributed']}, tail {f_['side_differs_tail']}/{f_['tail_bars']}) | opposite sides "
                     f"of price on {f_['opposite_sides_of_price']} of {f_['both_show_a_target']} bars with two targets")
    for k, v in (r.get("identity") or {}).items():
        if k == "k4On":
            lines.append(f"  identity k4On      {v['status']} | tail mismatches {v['tail_mismatches']} | "
                         f"bars before window {v['bars_before_window']} (need {v['required']})")
        elif "tail_mismatches" in next(iter(v["series"].values()), {}):
            lines.append(f"  identity {k:9s} {'PASS' if v['pass'] else 'FAIL'} | " + ", ".join(
                f"{n}: {s['tail_mismatches']} mismatches" for n, s in v["series"].items())
                + f" | {v.get('rule', '')}")
        else:
            rg = v["ring"]
            lines.append(f"  identity {k:9s} {'PASS' if v['pass'] else 'FAIL'} | ring class "
                         + " ".join(f"{cl} {'PASS' if rg[cl]['pass'] else 'FAIL'}" for cl in ("C1", "C2", "C3", "C4"))
                         + f" | Σ {rg['sigma']} last j {rg['last_sigma_j']} | " + ", ".join(
                             f"{n}: {s['mismatches']} differ, {s['attributed_ring']} ring-attributed, "
                             f"{s['unattributed']} unattributed" for n, s in v["series"].items()))
    for name, s in (r.get("report_only") or {}).items():
        lines.append(f"  report   {name:9s} tail {s['tail_agree_pct']}% | btc all {s['bars_to_converge_all']}")
    m = r.get("m20")
    if m:
        lines.append(f"  m20      {m['status']} | binding {m['binding']} (rings full {m['full_since_bars']} bars, need "
                     f"{m['need_full_bars']}; S {m['S']}, N_cov {m['N_cov']}, W_g {m['W_g']}) | min agree "
                     f"{m['agree_pct_min']}% | last differing j {m['last_differing_j']}")
    for note in r.get("notes") or ():
        lines.append(f"  note     {note}")
    q = r.get("pre_results")
    if q:
        lines.append(f"  reading (ii) pre-results rule (DEV-66): {q['status']}"
                     + (f" | failed: {', '.join(q['failed'])}" if q["failed"] else "")
                     + (f" | {'; '.join(q['not_run'])}" if q["not_run"] else ""))
    lines.append(f"VERDICT {r.get('reported', r['verdict'])}" + (f" | failed: {', '.join(r['failed'])}" if r["failed"] else "")
                 + (f" | incomplete: {'; '.join(r['incomplete'])}" if r["incomplete"] else ""))
    if r.get("control"):
        c = r["control"]
        lines.append(f"CONTROL {c['status']} | new unattributed bars {c['new_unattributed_n']} | newly failed clauses "
                     f"{c['newly_failed_clauses']} | R-142 replay mismatch bars {c['hold_replay_mismatch_bars']} "
                     f"(unmodified copy {c['clean_hold_replay_mismatch_bars']})")
    return "\n".join(lines)


def _ints(s: Optional[str]) -> Optional[frozenset]:
    return None if s is None else frozenset(int(x) for x in s.split(",") if x.strip())


EXIT = {"PASS": 0, "FAIL": 1, "INCOMPLETE": 3, M20_NOT_RUN: 4, AMENDED_ONLY: 5,
        "PASS (M20 NOT RUN; amended rule only)": 4}


def main_aggregate(argv: Sequence[str]) -> int:
    """`start_point_check.py aggregate REPORT.json ...`: DEV-56's M20 clause over the pairs (exit 0 pass, 1 not)."""
    ap = argparse.ArgumentParser(prog="start_point_check.py aggregate",
                                 description="DEV-56 M20 clause: every binding pair passes and >= 1 pair binds per SUT")
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        agg = aggregate_m20([_open_json(x) for x in a.reports])
    except (InputError, OSError, json.JSONDecodeError, KeyError) as ex:
        print(f"start_point_check: input error: {ex}", file=sys.stderr)
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(clean(agg), fh, indent=1)
    for f_ in agg["side_flip"]:
        print(f"side flip (DEV-66, report only) {f_.get('sut')} {f_.get('dataset')} {f_.get('tf')} skip "
              f"{f_.get('later_start')}: " + (f"NOT RUN ({f_['cause']})" if f_.get("status") == NOT_RUN else
              f"side differs {f_['side_differs']}/{f_['compared_bars']} ({f_['side_differs_share']}), opposite sides of "
              f"price {f_['opposite_sides_of_price']}"))
    for sut, g in agg["per_sut"].items():
        print(f"{sut}: M20 clause {'PASS' if g['pass'] else 'FAIL'} | binding pairs {g['binding']} "
              f"(failed {g['binding_failed']}) | " + ", ".join(f"skip {x['offset']}: {x['status']}" for x in g["pairs"]))
    print(f"M20 CLAUSE {'PASS' if agg['pass'] else 'FAIL'}")
    return 0 if agg["pass"] else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "aggregate":
        return main_aggregate(argv[1:])
    ap = argparse.ArgumentParser(description="P6-S1 / VP-R3 start-point checker (VP §3.4 P6-S1 as amended by DEV-56 / "
                                             "DEV-57: ARCH §20.2 R-19, R-67, R-68, R-94, R-119; the superseded R-65 / "
                                             "DEV-49 rule only with --legacy). `aggregate REPORT...` reads DEV-56's "
                                             "M20 clause over pairs.")
    ap.add_argument("earlier", help="run from the earlier start (.json / .json.gz)")
    ap.add_argument("later", help="run from the later start (.json / .json.gz)")
    ap.add_argument("--offset", type=int, help="later start - earlier start, in chart bars (else meta.skip or times)")
    ap.add_argument("--H", type=int, help="horizon H (else meta.H)")
    ap.add_argument("--mode", choices=["FAST", "BALANCED"], help="operating mode (else meta.mode)")
    ap.add_argument("--range-needed", help="'Provisional allowed' (default) or 'Full' (else meta.inputs.rangeNeeded)")
    ap.add_argument("--w-cal", type=int, help="W_cal (else meta.hc.W_cal); needed for the length and K4 rules")
    ap.add_argument("--tail", type=int, default=TAIL)
    ap.add_argument("--min-agree", type=float, default=MIN_AGREE)
    ap.add_argument("--tol", type=float, default=TOL)
    ap.add_argument("--target-fields", help="comma list (default tgtUp,tgtDn,dUp,dDn)")
    ap.add_argument("--role", action="append", default=[],
                    help="target role: FIELD=price:SIDE, FIELD=swept:PRICE or FIELD=dist:PRICE[:UNIT] (repeatable)")
    ap.add_argument("--ohlc", help="OHLC data (.csv/.json[.gz]: time, open, high, low, close) when the runs carry none")
    ap.add_argument("--ohlc-offset", type=int, help="OHLC row of the earlier run's bar 0 (else by time or meta.skip)")
    ap.add_argument("--clean", help="the unmodified copy's report (--out) at the same file and skip: evaluate this run "
                                    "pair as a planted control (R-67, DEV-52)")
    ap.add_argument("--vstate-block", help="vState numbers of EXPANDED and WARMUP (default R-73's; write --vstate-block=-1,2)")
    ap.add_argument("--cone-allowed", help="cone status numbers 'Range needed' allows (default 2,3; with Full 3)")
    ap.add_argument("--report-fields", default="", help="comma list of extra fields reported, not gated")
    ap.add_argument("--no-identity", action="store_true", help="skip the Draw Score and K4 identity checks")
    ap.add_argument("--ring", choices=["auto", "on", "off"], default="auto",
                    help="Draw Score rule: DEV-53 ring class (on: required; Phase 6 runs use on), auto (when eta* and "
                         "the engine flag are exported) or W9 strict identity (off)")
    ap.add_argument("--ds-count", help="DS count mode per run: raw|tv9_fix, or earlier=MODE,later=MODE (default "
                                       "meta.dsCount, else tv9_fix for SUT-R, raw for PineTS)")
    ap.add_argument("--prior-static", choices=["research", "none"],
                    help="the prior cell's static clause for C2 (else meta.priorStatic or the exported priorCell)")
    ap.add_argument("--ds-from", type=int, help="first later bar j of the DS comparison (BUILD_PLAN b; default the tail)")
    ap.add_argument("--eta50", choices=["auto", "on", "off"], default="auto",
                    help="ETA50 verdict on eta50Up / eta50Dn (R-94)")
    ap.add_argument("--title-map", help="JSON file {plot title: field name} added to the built-in title map (PineTS / "
                                        "SUT-P probe titles)")
    ap.add_argument("--rule", choices=list(RULES), default="auto",
                    help="dev56 (P6-S1 per DEV-56), legacy (the superseded DEV-49 / DEV-50 rule, history only) or auto "
                         "(dev56 when either run exports dolSide or leadSide)")
    ap.add_argument("--legacy", action="store_true", help="= --rule legacy (marker, state, stop, CRR′; DEV-49)")
    ap.add_argument("--whole-file", action="store_true",
                    help="the pair's full run reads the whole data file (DEV-55: the DOL side cap is read)")
    ap.add_argument("--file-rows", type=int, help="the data file's row count (whole file = earlier run from row 0 "
                                                  "with this many bars)")
    ap.add_argument("--m20-S", type=int, help="the coverage stride S (default max(1, round(H/12)))")
    ap.add_argument("--m20-fields", default="", help="comma list of extra M20 fields (e.g. a probe's band field)")
    ap.add_argument("--sut", help="SUT label written to the report (for `aggregate`)")
    ap.add_argument("--hold", choices=list(HOLD_RULES), default="r142",
                    help="the shown target's rule: r142 (R-148's hold phase class and the R-142 replay gate; NOT RUN "
                         "without the hold fields) or r19 (the superseded S16 class, history only)")
    ap.add_argument("--tf", help="chart timeframe label for the DEV-66 side-flip report")
    ap.add_argument("--dataset", help="dataset label for the DEV-66 side-flip report")
    ap.add_argument("--details", type=int, default=0, help="list up to N disagreements per series")
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if a.legacy and a.rule not in ("auto", "legacy"):
        print("start_point_check: input error: --legacy with --rule " + a.rule, file=sys.stderr)
        return 2
    codes = Codes()
    if a.vstate_block:
        codes.vstate_block = _ints(a.vstate_block)
    if a.cone_allowed:
        codes.cone_allowed_prov = codes.cone_allowed_full = _ints(a.cone_allowed)
    try:
        roles = dict(parse_role(s) for s in a.role)
        tf = None
        if a.target_fields is not None:
            tf = [x.strip() for x in a.target_fields.split(",") if x.strip()]
        dsc = None
        if a.ds_count:
            dsc = (dict(kv.split("=", 1) for kv in a.ds_count.split(",")) if "=" in a.ds_count
                   else {"earlier": a.ds_count, "later": a.ds_count})
        tmap = _open_json(a.title_map) if a.title_map else None
        r = check(a.earlier, a.later, offset=a.offset, H=a.H, mode=a.mode, range_needed=a.range_needed,
                  w_cal=a.w_cal, tail=a.tail, min_agree=a.min_agree, tol=a.tol, target_fields=tf,
                  codes=codes, report_fields=[x.strip() for x in a.report_fields.split(",") if x.strip()],
                  identity=not a.no_identity, details=a.details, ohlc=a.ohlc, ohlc_offset=a.ohlc_offset,
                  roles=roles, ring=a.ring, ds_count=dsc, ds_from=a.ds_from, eta50=a.eta50, title_map=tmap,
                  prior_static=None if a.prior_static is None else a.prior_static == "research",
                  rule="legacy" if a.legacy else a.rule, whole_file=True if a.whole_file else None,
                  file_rows=a.file_rows, m20_S=a.m20_S, sut=a.sut, hold=a.hold,
                  labels={"tf": a.tf, "dataset": a.dataset},
                  m20_fields=[x.strip() for x in a.m20_fields.split(",") if x.strip()])
        if a.clean:
            r["control"] = control_outcome(r, _open_json(a.clean))
    except (InputError, OSError, json.JSONDecodeError, KeyError) as ex:
        print(f"start_point_check: input error: {ex}", file=sys.stderr)
        return 2
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(clean(r), fh, indent=1, default=str)
    if not a.quiet:
        print(summary(r))
    if a.clean:
        return 0 if r["control"]["detected"] else 1
    return EXIT[r["reported"]]


if __name__ == "__main__":
    sys.exit(main())
