"""sutr_engine: the SUT-R bar loop (VALIDATION_PLAN §1.1), in the execution order of ARCH §4.

SUT-R is the independent Python implementation of ARCH §3-§14. This file owns only the schedule: Phase A (global
series, every bar, ARCH §4.1), Phase B (the confirmed-bar engine E0-E17, ARCH §4.2, run when
`barstate.isconfirmed and dataOK`), the live section (the opt-in provisional sweep, ARCH §4.3 V5) and Phase C (V1 at
the last confirmed bar, V2-V3 on the last bar, ARCH §4.3). Every module is called at exactly one named call site and
is provided by one file of this directory (PROVIDERS below; README.md "Module map"). The engine computes nothing a
module owns: it moves values between call sites, checks the declared types, and writes the per-bar record whose
fields are named after the data-window plots of ARCH §13.6 and the probe fields of VALIDATION_PLAN §1.3.

Every provider file exists (integration, 2026-12-11): a plain run (no `providers` overrides) executes E0-E17, the
live section, Phase C, the drawings and the M26 end-of-run audit (meta['audit']). A provider file or function that is
missing (a partial assembly, an empty `ref_dir`) still raises NotImplementedError naming the module, the file and the
function signature; the engine never returns fake values.

INDEPENDENCE (VALIDATION_PLAN §1.1): written from ARCH and the mathematics only; never from apex/APEX_ULTIMATE.pine,
apex/APEX_TESTS/phase5/snapshots/ or indicators/dol_engine.pine. Provider files may import or adapt the Phase 5
Python references in apex/APEX_TESTS/phase5/ref/ (also written from ARCH).

Interface (apex/validation/stress/run_python_ref.py):
    run(candles, scenario=None, confirmed=True) -> {"plots", "alerts", "drawings", "records", "meta"}
meta['audit'] holds M26's end-of-run audit (sutr_debug.audit_m26: violation counts, 0 = pass) on a full run.
`candles` is the harness's list of dicts (open, high, low, close, volume, openTime, closeTime) or a DataFrame with
columns time, open, high, low, close[, volume] (apexdata / refcommon.load). `confirmed` is True (all bars confirmed),
False (the last bar is a partial real-time bar) or one flag per bar.
"""
from __future__ import annotations

import calendar
import datetime as _dt
import importlib.util
import os
import sys
from dataclasses import asdict, dataclass, replace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import sutr_hold as HX  # noqa: E402  (R-148 / R-150 export fields of the shown-target hold)
from sutr_types import (  # noqa: E402
    DQ_SUBSYSTEMS, MODULE_NAMES, NaN, RHO_TPL, AlertEvent, BarOutputs, BarView, Drawings, EngineState, Excluded,
    Inputs, M01Out, M02Out, M03Out, M04Out, M04State, M05Out, M06Live, M06Out, M06State, M07Out, M07State, M08Out,
    M09Out, M10Out, M12Out, M13Out, M14Out, M16Out, M17Out, M17State, M18Out, M20Out, M21IssueOut, M21ResolveOut,
    M22Out, M23Out, M23State, M24Out, M26Out, Mode, Outcome, RunContext, bucket_of, default_template, derive_constants, vstate_code,
    resolve_horizon, rho_key, symbol_info_of, tf_seconds, w_cal_setting)

SUTR_VERSION = "1.3-r142"

#: ARCH §20.2 R-72 / VALIDATION_PLAN DEV-51 (rulings F-4): the scenario that switches every SUT-R operator comparison
#: to raw doubles (PineTS 0.13.1's rule). The default (absent keys) is TradingView's nine-digit rule "tv9". A SUT-R
#: (tv9) / SUT-P difference is class (c) "nine-digit comparison" when the run with run(..., scenario={**sc,
#: **RAW_COMPARE}) reproduces SUT-P's value on that bar. Since the R-72 coverage round (notes/r72_coverage.md groups
#: A, B, C) every module with a float operator has a key: M01-M10, M13, M17, M18, M20-M26 (M17 has two). M12 and
#: M14 have no float operator site (sutr_sessions docstring "R-72"); M11, M15 and M19 are excluded (README "Scope").
#: R72_KEYS lists the modules each key switches (tests/test_engine_plain.py asserts the two stay in step).
R72_KEYS: Dict[str, Tuple[str, ...]] = {
    "m01_compare": ("M01",), "m02_compare": ("M02",), "m03_compare": ("M03",), "m04_compare": ("M04",),
    "m05_compare": ("M05",), "m06_compare": ("M06",), "m07_compare": ("M07",), "m08_compare": ("M08",),
    "m09_compare": ("M09",), "m10_compare": ("M10",), "m13_compare": ("M13",), "m17_compare": ("M17",),
    "m17_ds_count": ("M17",), "m18_compare": ("M18",), "m20_compare": ("M20",), "m21_compare": ("M21",),
    "m22_compare": ("M22",), "m23_compare": ("M23",), "m24_compare": ("M24",), "m25_compare": ("M25",),
    "m26_compare": ("M26",)}
RAW_COMPARE: Dict[str, str] = {k: "raw" for k in R72_KEYS}

#: G13 (P6_READINESS): R-106 removed M22 Risk and M23 Signal from the engine, so SUT-R does not run them by default.
#: scenario {LEGACY_KEY: True} runs them for the record-only legacy fields (every E13 / E14 field: LEGACY_R106,
#: nOpen, tradeState*, stop*, crr*, costRT, cmrH), which hold their defaults otherwise. No other module reads them.
LEGACY_KEY = "legacy_m22_m23"
LEGACY_STEPS = ("E13", "E14")


def legacy_on(scenario: Optional[Dict[str, Any]]) -> bool:
    v = (scenario or {}).get(LEGACY_KEY, False)
    if not isinstance(v, bool):
        raise ValueError(f"scenario[{LEGACY_KEY!r}] must be a bool, got {v!r}")
    return v


STRESS_OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "stress", "out"))


class ContractError(RuntimeError):
    """A provider broke the contract of this file (wrong output type, missing required series, two owners of one
    series name). Distinct from NotImplementedError (provider not written yet)."""


# =====================================================================================================================
# 1. Provider registry: which file provides which module, with the exact function signatures
# =====================================================================================================================

STEP_SIG = "(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs)"
INIT_SIG = "(ctx: RunContext)"
SERIES_SIG = "(ctx: RunContext) -> Dict[str, np.ndarray]"
PRE_BAR_SIG = "(ctx: RunContext, es: EngineState, bar: BarView) -> Dict[str, float]"


@dataclass(frozen=True)
class Fn:
    name: str
    signature: str
    required: bool = True     # False: called when present, skipped when absent
    engine: bool = True       # False: a read API other modules call through ctx.api(module, name)
    doc: str = ""
    file: str = ""            # non-empty: provided by this file instead of the module's file
    owner: str = ""


@dataclass(frozen=True)
class Provider:
    module: str               # "M04"
    file: str                 # "sutr_liquidity.py"
    owner: str                # who writes the file
    phase5: str               # Phase 5 reference it may import or adapt
    fns: Tuple[Fn, ...]
    excluded: str = ""        # non-empty: not reproduced by SUT-R, with the reason

    def fn(self, name: str) -> Fn:
        for f in self.fns:
            if f.name == name:
                return f
        raise KeyError(f"{self.module} declares no function {name}")


W_LIQ = "module writer (liquidity)"
W_LIFE = "module writer (lifecycle)"
W_RANK = "module writer (ranking)"
W_SIG = "module writer (signal)"
INTEG = "integrator"
P5 = "apex/APEX_TESTS/phase5/ref/"


def _step(n: str, out: str, doc: str = "") -> Fn:
    return Fn(f"step_{n}", f"step_{n}{STEP_SIG} -> {out}", doc=doc)


def _init(n: str, state: str = "Any", required: bool = True) -> Fn:
    return Fn(f"init_{n}", f"init_{n}{INIT_SIG} -> {state}", required=required,
              doc="called once before bar 0 (Pine `var` initialisation); the result is stored in es." + n)


def _series(n: str, required: bool = True, doc: str = "") -> Fn:
    return Fn(f"series_{n}", f"series_{n}{SERIES_SIG}", required=required, doc=doc)


PROVIDERS: Dict[str, Provider] = {p.module: p for p in (
    Provider("M02", "sutr_foundation.py", INTEG, P5 + "ref_s3_atr.py (m02_series, lvr_of, u_of, asset_class, "
             "tick_value, tf_group)", (
                 _series("m02", doc="Phase A: tr, atr14, atr100, atr200, atrE, lvr, uBl (MATH F-01..F-03)"),
                 _step("m02", "M02Out", "E0: binds the bar's units"))),
    Provider("M01", "sutr_foundation.py", INTEG, P5 + "ref_s3_atr.py (gap_bar, integ_in_h, warm_flag, data_ok, tau)", (
        _series("m01", doc="Phase A: dataOK, warm, gapBar, holeBar (ARCH §4.2 E0; RT_pine P-15/P-20)"),
        _init("m01"),
        _step("m01", "M01Out", "E0: dq states, warm-up counter text, integrity ring"))),
    Provider("M13", "sutr_htf.py", INTEG, P5 + "ref_s4_htf_levels.py", (
        _series("m13", doc="Phase A: the eight requests of ARCH §16.1, aggregated as run_pinets.mjs --agg session"),
        _init("m13"),
        _step("m13", "M13Out", "E1: new-period flags from time[1]; q_k; D/W/M levels; HTF pivots and FVGs"))),
    Provider("M12", "sutr_sessions.py", INTEG, P5 + "ref_s6_sessions.py (imported)", (
        _series("m12", required=False, doc="Phase A: sessIn, session H/L finalisations per instance (m12_fin*), "
                                             "slotIdx, thinWin, the break plan (brkN, brkK1-3, brkT1-3)"),
        _init("m12"),
        _step("m12", "M12Out", "E1: session trackers finalise at the containing bar; slots; scheduled breaks"))),
    Provider("M14", "sutr_sessions.py", INTEG, P5 + "ref_s6_sessions.py (event parser R-30, imported)", (
        _init("m14"),
        _step("m14", "M14Out", "E1: event state for t, the entry bar(s) and (t, t + H]"))),
    Provider("M21", "sutr_calibration.py", INTEG, P5 + "ref_s12_calib.py (imported)", (
        _series("m21", doc="Phase A: hiH = ta.highest(high, H), loH = ta.lowest(low, H)"),
        _init("m21"),
        Fn("resolve_m21", f"resolve_m21{STEP_SIG} -> M21ResolveOut", doc="E2"),
        Fn("issue_m21", f"issue_m21{STEP_SIG} -> M21IssueOut", doc="E15"),
        Fn("f_shift", "f_shift(es: EngineState, outcome: int, b: int) -> float", engine=False,
           doc="read API (edge E-1): OE50 shift of bucket b after PAV, as of the resolutions applied at E2"),
        Fn("f_isK4", "f_isK4(es: EngineState, outcome: int) -> bool", engine=False, doc="read API: gate ON"),
        Fn("k4_half", "k4_half(es: EngineState, outcome: int, b: int, p: float) -> float", engine=False,
           doc="read API: K4 interval half-width max(5 pp, 1.96 sqrt(deff p (1-p) / n_b)) at the displayed p "
               "(MATH F-53; calibration ECR-2)"),
        Fn("f_pPrior", "f_pPrior(ctx: RunContext, d: float, lvr: float, H: int) -> Tuple[float, int]", engine=False,
           file="sutr_ranking.py", owner="module writer (ranking)",
           doc="read API (ARCH §3.1 row 21): the K3 prior and its PriorCell (ARCH §8.2: RESEARCH curve or p0); "
               "provided by sutr_ranking.py, its first caller (M17 at E10), adapting the S10 prior reference"))),
    Provider("M06", "sutr_lifecycle.py", W_LIFE, "none (S8 has no Phase 5 reference; from ARCH §6.2 and DOL §5)", (
        _init("m06", "M06State"),
        _step("m06", "M06Out", "E3: HOLE segment break first, then the lifecycle on lqPool and lqWatch as of t-1"),
        Fn("live_m06", "live_m06(ctx: RunContext, es: EngineState, bar: BarView) -> M06Live", required=False,
           doc="unconfirmed bars only, when the provisional-sweep input is on; never writes state"))),
    Provider("M03", "sutr_structure.py", INTEG, P5 + "ref_s5_structure.py (imported / adapted)", (
        _series("m03", doc="Phase A: the p = 3 and p = 5 fractal pivots in MATH F-08's form"),
        _init("m03"),
        _step("m03", "M03Out", "E4: confirm pivots; close-rule events; protH/protL; range box; EQ marks"))),
    Provider("M07", "sutr_liquidity.py", W_LIQ, "none (S7 has no Phase 5 reference; from ARCH §3.1 row 07, DOL §3.1)", (
        _init("m07", "M07State"),
        _step("m07", "M07Out", "E5: FVG detect, void merge, mitigation crop, FVG -> iFVG; candidates for M04"))),
    Provider("M04", "sutr_liquidity.py", W_LIQ, "none (S7 has no Phase 5 reference; from ARCH §3.1 row 04, DOL §3)", (
        _init("m04", "M04State"),
        _step("m04", "M04Out", "E6: inserts, merge at creation, arrival guards (E-5), re-entry, parking, ejection, "
                               "budget trim"))),
    Provider("M05", "sutr_liquidity.py", W_LIQ, "none (from ARCH §3.1 row 05, DOL §4.3)", (
        _init("m05", "M05State", required=False),
        _step("m05", "M05Out", "E7: per-side sort; bounded-span regions; attributes"))),
    Provider("M08", "sutr_structure.py", INTEG, P5 + "ref_s5_structure.py (imported / adapted)", (
        _series("m08", required=False, doc="Phase A: ER20 inputs"),
        _init("m08", required=False),
        _step("m08", "M08Out", "E8: ER hysteresis (descriptive, weight 0)"))),
    Provider("M09", "sutr_volatility.py", INTEG, P5 + "ref_s9_vol.py (imported)", (
        _series("m09", required=False, doc="Phase A series that do not read the slot tables"),
        Fn("pre_bar_m09", f"pre_bar_m09{PRE_BAR_SIG}", required=False,
           doc="Phase A of bar t reading the slot tables as of t-1 (edge E-6): pct_ds, its RMA14, percentrank"),
        _init("m09"),
        _step("m09", "M09Out", "E8: TR slot update; Hys-B; shock clock; tercile"))),
    Provider("M10", "sutr_volatility.py", INTEG, P5 + "ref_s9_vol.py (imported)", (
        _series("m10", required=False),
        Fn("pre_bar_m10", f"pre_bar_m10{PRE_BAR_SIG}", required=False, doc="Phase A RVOL from the t-1 table (E-6)"),
        _init("m10"),
        _step("m10", "M10Out", "E8: volume trust and slot table"))),
    Provider("M11", "-", "-", "-", (), excluded="OPTIONAL-OFF auction context; no consumer in the parity contract"),
    Provider("M16", "sutr_volatility.py", INTEG, P5 + "ref_s9_vol.py (imported)", (
        _init("m16", required=False),
        _step("m16", "M16Out", "E9: regime label"))),
    Provider("M15", "-", "-", "-", (), excluded="feature-registry snapshot feeds only M25 tables and M26"),
    Provider("M17", "sutr_ranking.py", W_RANK, P5 + "ref_s10_prior.py (f_p0, eta_research, f_pPrior, f_eta, eta50, "
             "race_triple, count_le, ds_round)", (
        _init("m17", "M17State"),
        _step("m17", "M17Out", "E10: d, pPrior, ranks, challenger, leading side, Approaching, DS ring, ETA50"))),
    Provider("M18", "sutr_structure.py", INTEG, P5 + "ref_s5_structure.py (imported / adapted)", (
        _step("m18", "M18Out", "E11: structure state; A_c"),)),
    Provider("M19", "-", "-", "-", (), excluded="setup tags are display only; their M25 labels are outside the parity set"),
    Provider("M20", "sutr_forecast.py", INTEG, P5 + "ref_s11_cone.py (imported)", (
        _init("m20"),
        _step("m20", "M20Out", "E12: cone ring appends, k = H mirror, coverage, FQS, EM_H"))),
    Provider("M22", "sutr_risk.py", INTEG, P5 + "ref_s13_risk.py (imported)", (
        _init("m22", required=False),
        _step("m22", "M22Out", "E13: stop per side, costs, CRR, CRR', CMR, RR, BE, drag, tradeState"),
        Fn("f_crrP", "f_crrP(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs, side: int, S: float, "
                     "D: float) -> float", engine=False,
           doc="read API (M23 placebo permission, ARCH §12.8, MATH F-65; README AI-S9; ARCH §20.2 R-88): CRR' of "
               "this bar's cost and breaks for stop distance S and target distance D on `side` (CRR'_fix under "
               "fixed-contract sizing), the value §11.3 compares with 0.05"))),
    Provider("M23", "sutr_signal.py", W_SIG, P5 + "ref_s15_o7.py (O7 fill rules D1-D3; re-implemented bar by bar)", (
        _init("m23", "M23State"),
        _step("m23", "M23Out", "E14: scenario and ledger resolution, BALANCED confirmation, Q predicates, markers, "
                               "reason code, placebo and mirror opens"))),
    Provider("M24", "sutr_signal.py", W_SIG, "none (from ARCH §14)", (
        _init("m24"),
        _step("m24", "M24Out", "E16: event flags, dedupe keys, the bundled message"),
        Fn("live_m24", "live_m24(ctx: RunContext, es: EngineState, bar: BarView, live: M06Live) -> List[AlertEvent]",
           required=False, doc="the opt-in provisional sweep alert (alert() only, once_per_bar, 'PROVISIONAL')"))),
    Provider("M25", "sutr_visual.py", INTEG, "none (from ARCH §13, §4.3)", (
        _init("m25"),
        Fn("events_m25", f"events_m25{STEP_SIG} -> None", doc="V4: marker and outcome-tag pools at the event bar"),
        Fn("v1_m25", f"v1_m25{STEP_SIG} -> None", doc="V1: cone sort, path and cone polylines on signature change"),
        Fn("v23_m25", f"v23_m25{STEP_SIG} -> None", doc="V2-V3: persistent objects and tables on the last bar"),
        Fn("drawings_m25", "drawings_m25(ctx: RunContext, es: EngineState) -> Drawings",
           doc="end-of-run object sets for the parity contract (VALIDATION_PLAN §1.2)"))),
    Provider("M26", "sutr_debug.py", INTEG, "none (from ARCH §6.2, DOL §5.5, VALIDATION_PLAN X-*)", (
        _init("m26"),
        _step("m26", "M26Out", "E17: log ring; invariant counters"),
        Fn("audit_m26", "audit_m26(ctx: RunContext, es: EngineState) -> Dict[str, int]", required=False,
           doc="end of a full run, after drawings_m25: X-PATH / X-CAPS audit of the objects V1-V3 left -> "
               "output['meta']['audit'] (visual_debug ECR-V3)"))),
)}

#: modules written by the four module writers of this preparation run (sutr_ranking.py also provides M21.f_pPrior)
MODULE_WRITER_FILES = {"sutr_liquidity.py": ("M04", "M05", "M07"), "sutr_lifecycle.py": ("M06",),
                       "sutr_ranking.py": ("M17",), "sutr_signal.py": ("M23", "M24")}

#: Phase A whole-run series, in ARCH §3.2 topological order of their owners
SERIES_ORDER = ("M02", "M01", "M13", "M12", "M03", "M08", "M09", "M10", "M21")
#: series names the engine itself, the record or another module relies on (ContractError if a provider omits one)
REQUIRED_SERIES = {"M02": ("tr", "atr14", "atr100", "atr200", "atrE", "lvr", "uBl"),
                   "M01": ("dataOK", "warm", "gapBar", "holeBar"),
                   "M09": ("m09_terc",),          # read by M21 at E2 (clause (e)) and M20 (g_s): forecast_risk EC-4
                   "M21": ("hiH", "loH")}
#: Phase A per-bar hooks that read var state of bar t-1 (edge E-6)
PRE_BAR_ORDER = ("M09", "M10")

#: the engine schedule (ARCH §3.2, §4.2): (step, module, function, BarOutputs slot, output type). The explicit call
#: sites in Engine._engine_bar follow this table line by line; tests/test_engine_scaffold.py checks that they do.
SCHEDULE: Tuple[Tuple[str, str, str, Optional[str], Any], ...] = (
    ("E0", "M02", "step_m02", "m02", M02Out),
    ("E0", "M01", "step_m01", "m01", M01Out),
    ("E1", "M13", "step_m13", "m13", M13Out),
    ("E1", "M12", "step_m12", "m12", M12Out),
    ("E1", "M14", "step_m14", "m14", M14Out),
    ("E2", "M21", "resolve_m21", "m21r", M21ResolveOut),
    ("E3", "M06", "step_m06", "m06", M06Out),
    ("E4", "M03", "step_m03", "m03", M03Out),
    ("E5", "M07", "step_m07", "m07", M07Out),
    ("E6", "M04", "step_m04", "m04", M04Out),
    ("E7", "M05", "step_m05", "m05", M05Out),
    ("E8", "M08", "step_m08", "m08", M08Out),
    ("E8", "M09", "step_m09", "m09", M09Out),
    ("E8", "M10", "step_m10", "m10", M10Out),
    ("E8", "M11", "(excluded)", "m11", None),
    ("E9", "M16", "step_m16", "m16", M16Out),
    ("E9", "M15", "(excluded)", "m15", None),
    ("E10", "M17", "step_m17", "m17", M17Out),
    ("E11", "M18", "step_m18", "m18", M18Out),
    ("E11", "M19", "(excluded)", "m19", None),
    ("E12", "M20", "step_m20", "m20", M20Out),
    ("E13", "M22", "step_m22", "m22", M22Out),
    ("E14", "M23", "step_m23", "m23", M23Out),
    ("E15", "M21", "issue_m21", "m21i", M21IssueOut),
    ("E16", "M24", "step_m24", "m24", M24Out),
    ("E16", "M25", "events_m25", None, type(None)),   # V4: label pools at the event bar (ARCH §3.2 exception)
    ("E17", "M26", "step_m26", "m26", M26Out),
)
STEPS = tuple(f"E{k}" for k in range(18))
#: init order = first appearance in the schedule; states the engine type-checks
INIT_ORDER = tuple(dict.fromkeys(m for _, m, _, _, _ in SCHEDULE if not PROVIDERS[m].excluded))
STATE_TYPES = {"M04": M04State, "M06": M06State, "M07": M07State, "M17": M17State, "M23": M23State}


def _first_step(module: str) -> str:
    """The first engine step at which `module` runs (its series and state are needed from then on)."""
    return next(s for s, m, _, _, _ in SCHEDULE if m == module)


def call_order() -> List[Tuple[str, str, str]]:
    """The Phase B call order (step, module, function) of one engine bar, excluded modules included."""
    return [(s, m, f) for s, m, f, _, _ in SCHEDULE]


class Registry:
    """Loads provider files lazily from `ref_dir` (default: this directory). `overrides` maps a file stem (or file
    name) to a module-like object, for tests and for partial assemblies."""

    def __init__(self, ref_dir: Optional[str] = None, overrides: Optional[Dict[str, Any]] = None) -> None:
        self.ref_dir = os.path.abspath(ref_dir or HERE)
        self.overrides = {k[:-3] if k.endswith(".py") else k: v for k, v in (overrides or {}).items()}
        self._cache: Dict[str, Any] = {}

    def module(self, file: str) -> Optional[Any]:
        stem = file[:-3] if file.endswith(".py") else file
        if stem in self.overrides:
            return self.overrides[stem]
        if stem in self._cache:
            return self._cache[stem]
        path = os.path.join(self.ref_dir, stem + ".py")
        if not os.path.isfile(path):
            self._cache[stem] = None
            return None
        loaded = sys.modules.get(stem)
        if loaded is not None and os.path.abspath(getattr(loaded, "__file__", "") or "") == path:
            self._cache[stem] = loaded
            return loaded
        spec = importlib.util.spec_from_file_location(stem, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[stem] = mod
        try:
            spec.loader.exec_module(mod)      # errors inside a provider propagate unchanged
        except BaseException:
            sys.modules.pop(stem, None)
            raise
        self._cache[stem] = mod
        return mod

    def fn(self, module: str, name: str, required: Optional[bool] = None) -> Optional[Callable[..., Any]]:
        prov = PROVIDERS[module]
        if prov.excluded:
            raise NotImplementedError(f"SUT-R {module} {MODULE_NAMES[module]} is excluded by design "
                                      f"({prov.excluded}); README.md 'Scope'")
        spec = prov.fn(name)
        req = spec.required if required is None else required
        file, owner = spec.file or prov.file, spec.owner or prov.owner
        mod = self.module(file)
        if mod is None:
            if not req:
                return None
            raise NotImplementedError(
                f"SUT-R {module} {MODULE_NAMES[module]} is not implemented yet: {file} does not exist; it must "
                f"provide `{spec.signature}` ({owner}). This is test scaffolding, filled by the module writers "
                f"and the integrator; it never returns fake values.")
        f = getattr(mod, name, None)
        if f is None:
            if not req:
                return None
            raise NotImplementedError(
                f"SUT-R {module} {MODULE_NAMES[module]} is not implemented yet: {file} has no `{name}`; it must "
                f"provide `{spec.signature}` ({owner}). This is test scaffolding, filled by the module writers "
                f"and the integrator; it never returns fake values.")
        return f


# =====================================================================================================================
# 2. The per-bar record: data-window plots (ARCH §13.6, exact titles) and probe fields (VALIDATION_PLAN §1.3)
# =====================================================================================================================

PERSIST, EVENT, SERIES, ENGINE = "persist", "event", "series", "engine"


@dataclass(frozen=True)
class RecField:
    """One record field. kind: PERSIST = a `var` value, carried unchanged on bars where the engine did not run
    (warm-up gaps, the unconfirmed real-time bar: ARCH §4.3 V5 'everything is anchored at the last confirmed bar');
    EVENT = defined on engine bars, `default` elsewhere; SERIES = a Phase A global, defined on every bar;
    ENGINE = written by the engine itself. step = the engine step that produces it ('A' for Phase A). off, when set,
    gives the value on a confirmed bar that is not an engine bar (ARCH §20.2 R-162 (b)): what the quantity is on that
    bar, in place of the kind's rule."""
    name: str
    title: str
    kind: str
    step: str
    get: Callable[[RunContext, EngineState, BarView, BarOutputs], Any]
    default: Any = NaN
    plot: bool = True
    src: str = ""
    off: Optional[Callable[[BarView], Any]] = None


def _px(liq: Any, attr: str = "price") -> float:
    return NaN if liq is None else float(getattr(liq, attr))


def _key(liq: Any, j: int) -> float:
    return NaN if liq is None else float(liq.key()[j])


def _opt(x: Any) -> float:
    return NaN if x is None else float(x)


def _reach_mode(c: RunContext) -> str:
    """R-72: the bucket edges of plots 9-10 are operators of the K4 readout rule, the rule of the M25 label
    (sutr_visual._reach_tail), so they read scenario "m25_compare" ("tv9" default; "raw" = the PineTS diagnostic)."""
    v = (c.scenario or {}).get("m25_compare", "tv9")
    if v not in ("tv9", "raw"):
        raise ValueError(f"scenario['m25_compare'] must be one of ('tv9', 'raw'), got {v!r}")
    return v


def _reach_bucket(c: RunContext, best: Any) -> Optional[int]:
    """b(clamp(d, 0.25, 6)) of a displayed target (the bucket clause (g) and F-53 read); None without a target or d."""
    if best is None:
        return None
    d = float(getattr(best, "dAtr", NaN))
    return bucket_of(min(max(d, 0.25), 6.0), _reach_mode(c)) if d == d else None


def _reach(c: RunContext, p: float, bo: BarOutputs, best: Any) -> float:
    """Plots 9-10 (DOL §10.4-§10.5; calibration ECR-1): p^disp only when the K4 gate is ON and clause (g) holds for
    the bucket b(clamp(d, 0.25, 6)) of the displayed target (M21ResolveOutX.gBucket, the last gate evaluation); na
    otherwise, with no target or outside the buckets. An M21 output without gBucket (a test stand-in) is read as the
    gate alone. The bucket uses _reach_mode(c), so RAW_COMPARE switches it with the label (R-72 verification)."""
    r = bo.m21r
    if r is None or not r.k4On or best is None:
        return NaN
    g = getattr(r, "gBucket", None)
    if g is None:
        return p
    d = float(getattr(best, "dAtr", NaN))
    b = bucket_of(min(max(d, 0.25), 6.0), _reach_mode(c)) if d == d else None
    return p if (b is not None and bool(g.get(b, False))) else NaN


#: ARCH §20.2 R-106 item 12: the six data-quality subsystems in R-73's slot order j = 0..5 (chart type takes the slot
#: of the removed costs subsystem); codes OK 0, DEGRADED 1, BLOCKED 2, WARMING 3 (= sutr_types.DQ)
DQ_SLOTS_R106 = ("price", "volatility", "chart type", "events", "volume", "feed")


def _std(o: BarOutputs) -> bool:
    """chart.is_standard as M01 read it (scenario['chart_is_standard'], default True; ARCH §20.2 R-47, R-111)."""
    m01 = getattr(o, "m01", None)
    return True if m01 is None else bool(getattr(m01, "stdChart", True))


def dq_slots(o: BarOutputs) -> Tuple[int, ...]:
    """R-106 item 12 states per slot from M01's subsystem states (sutr_foundation RF-4..RF-9) and M09's vState:
    price = M01 price (OK on every engine bar); volatility = WARMING while `warm` is false (M01) or vState = WARMUP,
    else OK; chart type = BLOCKED on a non-standard chart, else OK (0 offline); events, volume = M01's (EMPTY/STALE
    list -> DEGRADED; unavailable volume -> DEGRADED, else WARMING before bar 99, else OK); feed = 0 (realtime display
    flag, outside parity). M01's costs state is not read (the costs subsystem is gone)."""
    dq = o.m01.dq
    warm_v = int(dq.get("volatility", 0)) == 3 or (o.m09 is not None and vstate_code(o.m09.vState) == -1)
    return (int(dq.get("price", 0)), 3 if warm_v else 0, 0 if _std(o) else 2, int(dq.get("events", 0)),
            int(dq.get("volume", 0)), 0)


def _dq_code(o: BarOutputs) -> int:
    """dqCode = sum_j c_j 4^j over DQ_SLOTS_R106 (ARCH §20.2 R-106 item 12, R-73 packing)."""
    return int(sum(c * 4 ** j for j, c in enumerate(dq_slots(o))))


def _class_evt(o: BarOutputs, cls: int) -> int:
    """1 when alert class `cls` fired (deduped) on this engine bar: bit cls - 1 of M24's classMask (sutr_types)."""
    m24 = getattr(o, "m24", None)
    return 0 if m24 is None else (int(m24.classMask) >> (cls - 1)) & 1


#: session key of the m12_* series -> SRC code (ARCH §20.2 R-50; tests compare it with sutr_sessions.SESS_SRC)
SESSION_SRC = (("asia", 3), ("london", 4), ("nyam", 5), ("nypm", 9))


def _sess_last(b: BarView) -> List[Tuple[int, Tuple[float, float, float]]]:
    """(SRC code, (high, low, exact)) of the latest final instance of each session on bar b, by SRC code (series
    m12_last* of sutr_sessions; a session with no final instance yet is left out)."""
    out = []
    for key, src in SESSION_SRC:
        if f"m12_lastH_{key}" not in b.ctx.series:      # a stub M12 (scaffold tests); series_m12 always has them
            continue
        h = float(b.s(f"m12_lastH_{key}"))
        if h == h:
            out.append((src, (h, float(b.s(f"m12_lastL_{key}")), float(b.s(f"m12_lastX_{key}")))))
    return out


def dump_records(out: Dict[str, Any]) -> Dict[str, Any]:
    """`out` with the parity fields left out of `records`: what the JSON dumps write."""
    return dict(out, records={k: v for k, v in out["records"].items() if k not in PARITY_FIELDS})


def _ser(b: BarView, name: str) -> float:
    return float(b.s(name)) if name in b.ctx.series else NaN


def _hold_win(o: BarOutputs) -> Tuple[Optional[int], Optional[int]]:
    """(wT0, confT) of the shown target (the object of the dolT* fields); wT0 = formT for a kind without a window
    (ARCH §20.2 R-159 (a): the exported value only, Liq.wT0 stays None for it)."""
    x = getattr(getattr(o.m17, "hold", None), "target", None)
    return (None, None) if x is None else (int(x.formT if x.wT0 is None else x.wT0), int(x.confT))


def _near_k(c: RunContext, o: BarOutputs, side: int) -> Any:
    """The keys of the R-93 near set; None (unrecorded) on an overflow, as r67NearUp / r67NearDn."""
    if _r67_near(c, o, side) is None:
        return None
    return tuple(sorted(tuple(int(v) for v in k) for _m, k in _r67(o.m17, "nearKey", side, ())))


def _shown(o: BarOutputs) -> Any:
    """The shown DOL target (dolLv of ARCH §20.2 R-142; T of the R-19 side under "m17_hold" = "r19"); None under
    R-111."""
    return getattr(o.m17, "classicTarget", None) if _std(o) else None


def _k4_half(c: RunContext, e: EngineState, o: BarOutputs, side: int) -> float:
    """F-53 half-width next to Reach of `side`, from M21's read API k4_half(es, O1, b, p) (n_b of b(d~) and deff of
    the last gate evaluation, sutr_calibration AC-4); na where Reach is na (gate off, clause (g) false, no target,
    R-111) or where M21 provides no read API (test stand-ins)."""
    best = o.m17.bestUp if side > 0 else o.m17.bestDn
    p = _reach(c, o.m17.pDispUp if side > 0 else o.m17.pDispDn, o, best) if _std(o) else NaN
    b = _reach_bucket(c, best)
    if p != p or b is None:
        return NaN
    f = c.providers["_registry"].fn("M21", "k4_half", required=False)
    return NaN if f is None else float(f(e, int(Outcome.O1), b, p))


def _m20n(o: BarOutputs, name: str) -> int:
    """An M20OutX count (R-106 item 8 probe); 0 when M20's output lacks it (the base M20Out of a test stand-in)."""
    return int(getattr(o.m20, name, 0))


def _na_off(o: BarOutputs, v: Any) -> Any:
    """R-111: every data-window plot of the target or its Reach reads na on a non-standard chart."""
    return v if _std(o) else NaN


def _new_mask(m13: Any) -> int:
    """M13 new-period flags packed: newD + 2 newW + 4 newM + 8 newHTF + 16 newSTF + 32 newEXE."""
    return int(sum(int(bool(getattr(m13, k, False))) << j
                   for j, k in enumerate(("newD", "newW", "newM", "newHTF", "newSTF", "newEXE"))))


def _new_mask_a(b: BarView) -> int:
    """newMask from M13's Phase A series: the arrivals delivered on bar b, engine bar or not (ARCH §20.2 R-162 (b))."""
    return int(sum(int(_ser(b, f"m13_{k}") > 0) << j
                   for j, k in enumerate(("pdNew", "pwNew", "pmNew", "newH", "newS", "newE"))))


def _plan(o: BarOutputs, side: int, attr: str) -> float:
    return float(getattr(o.m22.plan[side], attr))


def _m21(o: BarOutputs, attr: str) -> float:
    v = getattr(o.m21r, attr, NaN)
    return NaN if v is None else float(v)


#: ARCH §20.2 R-93 caps of the R-67 start-point export: near-set slots per side (K >= 32; the pool cap of 40 bounds
#: n_sigma, so K = 40 cannot overflow) and decision-record slots per engine bar (M >= 16, the S9 probe's value).
#: Scenario keys "r67_near_k" / "r67_dec_m" override them (tests). n > K or m > M: an overflow, that export is
#: unrecorded (None) and its count and overflow flag are still recorded (fail-closed, R-67 safeguards).
R67_NEAR_K = 40
R67_DEC_M = 16
#: element order of the export tuples (sutr_ranking.SEL_FIELDS / NEAR_FIELDS; sutr_liquidity M04OutX.decisions)
R67_SEL_FIELDS = ("kind", "keyTk", "formT", "wS", "state", "price", "src")
R67_NEAR_FIELDS = ("src", "kind", "state", "price")
R67_DEC_FIELDS = ("kind", "keyTk", "formT", "rule", "q", "u")


def _r67_cap(c: RunContext, name: str, default: int) -> int:
    v = (c.scenario or {}).get(name, default)
    if isinstance(v, bool) or not isinstance(v, (int, np.integer)) or int(v) < 1:
        raise ValueError(f"scenario[{name!r}] must be a positive int, got {v!r}")
    return int(v)


def _r67(out: Any, attr: str, side: Optional[int] = None, default: Any = None) -> Any:
    """An R-67 export attribute of an M17Out / M04Out (per side when `side`); `default` for a provider that does not
    export it (stub modules of the scaffold tests; the SUT-R providers always do)."""
    v = getattr(out, attr, None)
    if v is None:
        return default
    return v[side] if side is not None else v


def _r67_near(c: RunContext, o: BarOutputs, side: int) -> Any:
    m = _r67(o.m17, "near", side, ())
    return None if len(m) > _r67_cap(c, "r67_near_k", R67_NEAR_K) else m


def _r67_dec(c: RunContext, o: BarOutputs) -> Any:
    d = _r67(o.m04, "decisions", None, ())
    if not d:
        return ()
    return None if len(d) > _r67_cap(c, "r67_dec_m", R67_DEC_M) else tuple(d)


DW = "ARCH §13.6"
PR = "VALIDATION_PLAN §1.3 probe (title provisional, AI-R6)"
R67 = "ARCH §20.2 R-67 / R-93 start-point export"
VP3 = "VALIDATION_PLAN VP-C3"
LEG = ", legacy record-only (R-106: not a plot; recorded only under scenario legacy_m22_m23, G13)"
RECORD_FIELDS: Tuple[RecField, ...] = (
    # ---- the 18 data-window plots of ARCH §13.6, in table order, exact titles --------------------------------------
    # R-106 (2026-12-16): rows 1, 2, 11, 12 and 17 (sgState, markEvt, stop, crrP, reasonCode) are record-only legacy
    # fields (plot=False, written only while scenario LEGACY_KEY runs M22 / M23; G13). The 14 plots are DW14 below, in
    # R-106's order with "DOL side" first; R-111 sets the target and Reach plots na on a non-standard chart.
    RecField("sgState", "APEX state −1/0/+1 [L4]", PERSIST, "E14", lambda c, e, b, o: o.m23.sgState, 0, plot=False,
             src=DW + " 1" + LEG),
    RecField("markEvt", "APEX marker event −1/0/+1 [L4]", EVENT, "E14", lambda c, e, b, o: o.m23.markEvt, 0,
             plot=False, src=DW + " 2" + LEG),
    RecField("tgtUp", "Target ▲ price [L1]", PERSIST, "E10", lambda c, e, b, o: _na_off(o, _px(o.m17.bestUp)),
             src=DW + " 3 (R-111)"),
    RecField("tgtDn", "Target ▼ price [L1]", PERSIST, "E10", lambda c, e, b, o: _na_off(o, _px(o.m17.bestDn)),
             src=DW + " 4 (R-111)"),
    RecField("dUp", "Dist ▲ ATR [L2]", PERSIST, "E10", lambda c, e, b, o: _na_off(o, o.m17.dAtrUp), src=DW + " 5 (R-111)"),
    RecField("dDn", "Dist ▼ ATR [L2]", PERSIST, "E10", lambda c, e, b, o: _na_off(o, o.m17.dAtrDn), src=DW + " 6 (R-111)"),
    RecField("dsUp", "Draw Score ▲ [K2·L4]", PERSIST, "E10", lambda c, e, b, o: _na_off(o, _opt(o.m17.dsUp)),
             src=DW + " 7 (R-111)"),
    RecField("dsDn", "Draw Score ▼ [K2·L4]", PERSIST, "E10", lambda c, e, b, o: _na_off(o, _opt(o.m17.dsDn)),
             src=DW + " 8 (R-111)"),
    RecField("reachUp", "Reach ▲ H [K4·L4, na until calibrated]", PERSIST, "E10",
             lambda c, e, b, o: _na_off(o, _reach(c, o.m17.pDispUp, o, o.m17.bestUp)), src=DW + " 9 (ECR-1; R-111)"),
    RecField("reachDn", "Reach ▼ H [K4·L4, na until calibrated]", PERSIST, "E10",
             lambda c, e, b, o: _na_off(o, _reach(c, o.m17.pDispDn, o, o.m17.bestDn)), src=DW + " 10 (ECR-1; R-111)"),
    RecField("stop", "Stop price [L3]", PERSIST, "E14", lambda c, e, b, o: o.m23.stopShown, plot=False,
             src=DW + " 11 (AI-R1)" + LEG),
    RecField("crrP", "CRR′ [L2]", PERSIST, "E14", lambda c, e, b, o: o.m23.crrPShown, plot=False,
             src=DW + " 12 (AI-R1)" + LEG),
    RecField("rangeQ10", "Range q10 at H [L2]", PERSIST, "E12", lambda c, e, b, o: o.m20.rangeQ10, src=DW + " 13"),
    RecField("rangeQ90", "Range q90 at H [L2]", PERSIST, "E12", lambda c, e, b, o: o.m20.rangeQ90, src=DW + " 14"),
    RecField("covHat", "Range coverage [R]", PERSIST, "E12", lambda c, e, b, o: o.m20.covHat, src=DW + " 15"),
    RecField("volPct", "Vol percentile [L2]", PERSIST, "E8", lambda c, e, b, o: o.m09.pct, src=DW + " 16 (AI-R7)"),
    RecField("reasonCode", "Reason code N [—]", PERSIST, "E14", lambda c, e, b, o: _opt(o.m23.reasonCode),
             plot=False, src=DW + " 17 (AI-R4)" + LEG),
    RecField("k4On", "K4 gate on [—]", PERSIST, "E2", lambda c, e, b, o: int(bool(o.m21r.k4On)), 0,
             src=DW + " 18 (AI-R8)"),
    # ---- probe fields (VALIDATION_PLAN §1.3) --------------------------------------------------------------------------
    RecField("tgtTopUp", "_p up top", PERSIST, "E10", lambda c, e, b, o: _px(o.m17.bestUp, "top"), src=PR),
    RecField("tgtBotUp", "_p up bottom", PERSIST, "E10", lambda c, e, b, o: _px(o.m17.bestUp, "bottom"), src=PR),
    RecField("tgtKey0Up", "_p up key0", PERSIST, "E10", lambda c, e, b, o: _key(o.m17.bestUp, 1), src=PR + " (AI-R2)"),
    RecField("tgtKindUp", "_p up kind", PERSIST, "E10", lambda c, e, b, o: _key(o.m17.bestUp, 0), src=PR + " (AI-R2)"),
    RecField("tgtFormTUp", "_p up formT", PERSIST, "E10", lambda c, e, b, o: _key(o.m17.bestUp, 2), src=PR + " (AI-R2)"),
    RecField("tgtTopDn", "_p dn top", PERSIST, "E10", lambda c, e, b, o: _px(o.m17.bestDn, "top"), src=PR),
    RecField("tgtBotDn", "_p dn bottom", PERSIST, "E10", lambda c, e, b, o: _px(o.m17.bestDn, "bottom"), src=PR),
    RecField("tgtKey0Dn", "_p dn key0", PERSIST, "E10", lambda c, e, b, o: _key(o.m17.bestDn, 1), src=PR + " (AI-R2)"),
    RecField("tgtKindDn", "_p dn kind", PERSIST, "E10", lambda c, e, b, o: _key(o.m17.bestDn, 0), src=PR + " (AI-R2)"),
    RecField("tgtFormTDn", "_p dn formT", PERSIST, "E10", lambda c, e, b, o: _key(o.m17.bestDn, 2), src=PR + " (AI-R2)"),
    RecField("atr14", "_p ATR14", SERIES, "A", lambda c, e, b, o: b.s("atr14"), src=PR),
    RecField("confirmed", "_p confirmed", SERIES, "A", lambda c, e, b, o: int(b.confirmed), src=PR),
    RecField("lifeEvUp", "_p up life event", EVENT, "E3", lambda c, e, b, o: o.m06.evCode[1], 0, src=PR + " (AI-R3)"),
    RecField("lifeEvDn", "_p dn life event", EVENT, "E3", lambda c, e, b, o: o.m06.evCode[-1], 0, src=PR + " (AI-R3)"),
    RecField("insertBar", "_p insert bar", EVENT, "E6", lambda c, e, b, o: int(bool(o.m04.inserted)), 0, src=PR),
    RecField("tgtChgWhyUp", "_p up tgtChgWhy", EVENT, "E10", lambda c, e, b, o: o.m17.tgtChgWhy[1], 0, src=PR),
    RecField("tgtChgWhyDn", "_p dn tgtChgWhy", EVENT, "E10", lambda c, e, b, o: o.m17.tgtChgWhy[-1], 0, src=PR),
    RecField("alertMask", "_p alert mask", EVENT, "E16", lambda c, e, b, o: o.m24.classMask, 0, src=PR),
    RecField("alertKey", "_p alert key", EVENT, "E16",
             lambda c, e, b, o: NaN if o.m24.levelKey is None else float(o.m24.levelKey[1]), src=PR),
    RecField("vState", "_p Hys-B", PERSIST, "E8", lambda c, e, b, o: vstate_code(o.m09.vState), -1,
             src=PR + " (R-73: WARMUP -1, COMPRESSED 0, NORMAL 1, EXPANDED 2)"),
    RecField("coneStatus", "_p cone status", PERSIST, "E12", lambda c, e, b, o: int(o.m20.coneStatus), 0, src=PR),
    RecField("nEffH", "_p n_eff", PERSIST, "E12", lambda c, e, b, o: o.m20.nEffH, src=PR),
    RecField("gapBar", "_p GAP", SERIES, "A", lambda c, e, b, o: int(bool(b.s("gapBar"))), src=PR),
    RecField("holeBar", "_p HOLE", SERIES, "A", lambda c, e, b, o: int(bool(b.s("holeBar"))), src=PR),
    RecField("sessIn", "_p session-in", PERSIST, "E1", lambda c, e, b, o: o.m12.inSessMask, 0, src=PR),
    RecField("nPool", "_p n lqPool", PERSIST, "E6", lambda c, e, b, o: len(e.m04.lqPool), 0, src=PR),
    RecField("nReg", "_p n lqReg", PERSIST, "E6", lambda c, e, b, o: len(e.m04.lqReg), 0, src=PR),
    RecField("nPark", "_p n imPark", PERSIST, "E6", lambda c, e, b, o: len(e.m04.imPark), 0, src=PR),
    RecField("nWatch", "_p n lqWatch", PERSIST, "E3", lambda c, e, b, o: len(e.m06.lqWatch), 0, src=PR),
    RecField("nRegions", "_p n lqRegions", PERSIST, "E7", lambda c, e, b, o: len(o.m05.lqRegions), 0, src=PR),
    RecField("nFvg", "_p n imFvg", PERSIST, "E5", lambda c, e, b, o: len(e.m07.imFvg), 0, src=PR),
    RecField("nIfvg", "_p n imIfvg", PERSIST, "E5", lambda c, e, b, o: len(e.m07.imIfvg), 0, src=PR),
    RecField("nPending", "_p n probes", PERSIST, "E15", lambda c, e, b, o: len(e.m21.pending), 0, src=PR),
    RecField("nOpen", "_p n O7 open", PERSIST, "E14", lambda c, e, b, o: len(e.m23.openTrades), 0, src=PR),
    RecField("invHits", "_p invariant hits", PERSIST, "E17", lambda c, e, b, o: sum(o.m26.inv.values()), 0, src=PR),
    # ---- record-only fields (Phase 6 statistics read these from SUT-R; not plots) ------------------------------------
    RecField("engine", "", ENGINE, "A", lambda c, e, b, o: NaN, 0, plot=False,
             src="confirmed and dataOK and time >= engineStart (R-78)"),
    RecField("dataOK", "", SERIES, "A", lambda c, e, b, o: int(bool(b.s("dataOK"))), plot=False, src="ARCH §4.2 E0"),
    RecField("warm", "", SERIES, "A", lambda c, e, b, o: int(bool(b.s("warm"))), plot=False, src="ARCH §4.2 E0"),
    RecField("leadSide", "_p leadSide", PERSIST, "E10", lambda c, e, b, o: o.m17.leadSide, 0,
             src="ARCH §8.4 / MATH F-31; R-106 item 9 probe"),
    RecField("pDispUp", "", PERSIST, "E10", lambda c, e, b, o: o.m17.pDispUp, plot=False, src="ARCH §10.3"),
    RecField("pDispDn", "", PERSIST, "E10", lambda c, e, b, o: o.m17.pDispDn, plot=False, src="ARCH §10.3"),
    RecField("tradeStateUp", "", PERSIST, "E13", lambda c, e, b, o: int(o.m22.plan[1].tradeState), 0, plot=False,
             src="ARCH §11.3"),
    RecField("tradeStateDn", "", PERSIST, "E13", lambda c, e, b, o: int(o.m22.plan[-1].tradeState), 0, plot=False,
             src="ARCH §11.3"),
    # ---- module parity fields (VALIDATION_PLAN VP-C3 scalar outputs; record-only; integration) ----------------------
    RecField("integInH", "", PERSIST, "E0", lambda c, e, b, o: int(bool(o.m01.integInH)), 0, plot=False,
             src=VP3 + " M01 (foundation EC-1)"),
    RecField("integShareH", "", PERSIST, "E0", lambda c, e, b, o: float(o.m01.integShareH), plot=False,
             src=VP3 + " M01"),
    RecField("dqCode", "_p dqCode", PERSIST, "E8", lambda c, e, b, o: _dq_code(o), 0,
             src="ARCH §20.2 R-106 item 12: sum c_j 4^j over DQ_SLOTS_R106 (G4: was R-73's costs packing)"),
    RecField("atr100", "", SERIES, "A", lambda c, e, b, o: b.s("atr100"), plot=False, src=VP3 + " M02 A-bar"),
    RecField("atrE", "", SERIES, "A", lambda c, e, b, o: b.s("atrE"), plot=False, src=VP3 + " M02 (R-53)"),
    RecField("lvr", "", SERIES, "A", lambda c, e, b, o: b.s("lvr"), plot=False, src=VP3 + " M02"),
    RecField("uBl", "", SERIES, "A", lambda c, e, b, o: b.s("uBl"), plot=False, src=VP3 + " M02 u"),
    RecField("newMask", "", EVENT, "E1", lambda c, e, b, o: _new_mask(o.m13), 0, plot=False,
             src=VP3 + " M13 new-period flags (D, W, M, HTF, STF, EXE bits)", off=_new_mask_a),
    RecField("qH", "", PERSIST, "E1", lambda c, e, b, o: float(o.m13.qH), plot=False, src=VP3 + " M13 q_k"),
    RecField("qS", "", PERSIST, "E1", lambda c, e, b, o: float(o.m13.qS), plot=False, src=VP3 + " M13 q_k"),
    RecField("qE", "", PERSIST, "E1", lambda c, e, b, o: float(o.m13.qE), plot=False, src=VP3 + " M13 q_k"),
    RecField("sH", "", PERSIST, "E1", lambda c, e, b, o: int(o.m13.sH), 0, plot=False, src=VP3 + " M13 s_k"),
    RecField("sS", "", PERSIST, "E1", lambda c, e, b, o: int(o.m13.sS), 0, plot=False, src=VP3 + " M13 s_k"),
    RecField("sE", "", PERSIST, "E1", lambda c, e, b, o: int(o.m13.sE), 0, plot=False, src=VP3 + " M13 s_k"),
    RecField("calN", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "calN"), plot=False, src=VP3 + " M21 (ECR-5)"),
    RecField("calK", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "calK"), plot=False, src=VP3 + " M21 (ECR-5)"),
    RecField("calS", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "calS"), plot=False, src=VP3 + " M21 (ECR-5)"),
    RecField("calV", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "calV"), plot=False, src=VP3 + " M21 (ECR-5)"),
    RecField("calDeff", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "calDeff"), plot=False,
             src=VP3 + " M21 (ECR-5)"),
    RecField("calG", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "G"), plot=False, src=VP3 + " M21 G (ECR-5)"),
    RecField("nBlk", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "nBlk"), plot=False, src=VP3 + " M21 (ECR-5)"),
    RecField("gateBits", "", PERSIST, "E2", lambda c, e, b, o: _m21(o, "gateBits"), plot=False,
             src=VP3 + " M21 clauses a + 2c + 4d + 8e + 16e' + 32f (ECR-5)"),
    RecField("driftFired", "", PERSIST, "E2", lambda c, e, b, o: int(bool(o.m21r.driftFired)), 0, plot=False,
             src=VP3 + " M21 (ECR-5)"),
) + tuple(
    RecField(f"oeShift{j + 1}", f"_p oeShift b{j + 1}", PERSIST, "E2",
             (lambda j: lambda c, e, b, o: float(o.m21r.oeShift[j]))(j),
             src=VP3 + f" M21 OE50 shift of bucket {j + 1} after PAV (ECR-5; G4 probe)") for j in range(7)
) + (
    RecField("sStr", "", PERSIST, "E4", lambda c, e, b, o: int(o.m03.sStr), 0, plot=False,
             src=VP3 + " M03 (structure EC-4)"),
    RecField("protH", "", PERSIST, "E4", lambda c, e, b, o: float(o.m03.protH), plot=False, src=VP3 + " M03"),
    RecField("protL", "", PERSIST, "E4", lambda c, e, b, o: float(o.m03.protL), plot=False, src=VP3 + " M03"),
    RecField("trState", "", PERSIST, "E8", lambda c, e, b, o: _opt(o.m08.trState), plot=False,
             src=VP3 + " M08 (na before the first valid erPct; structure EC-2/EC-4)"),
    RecField("terc", "", PERSIST, "E8", lambda c, e, b, o: _opt(o.m09.g), plot=False, src=VP3 + " M09 tercile g",
             off=lambda b: _ser(b, "m09_terc")),
    RecField("shockAge", "", PERSIST, "E8", lambda c, e, b, o: _opt(o.m09.shockAge), plot=False,
             src=VP3 + " M09 (na = no shock on record)"),
    RecField("pPriorUp", "_p pUp", PERSIST, "E10", lambda c, e, b, o: float(o.m17.pPriorUp),
             src=VP3 + " M17 (K3; record only, never displayed)"),
    RecField("pPriorDn", "_p pDn", PERSIST, "E10", lambda c, e, b, o: float(o.m17.pPriorDn),
             src=VP3 + " M17 (K3; record only, never displayed)"),
    RecField("priorCell", "", PERSIST, "E10", lambda c, e, b, o: int(o.m17.cell), 0, plot=False,
             src="ARCH §8.2 PriorCell (m17_prior_cell switch)"),
    RecField("Ac", "", PERSIST, "E11", lambda c, e, b, o: float(o.m18.Ac), plot=False,
             src=VP3 + " M18 A_c (structure EC-4)"),
    RecField("q10H", "_p q10H", PERSIST, "E12", lambda c, e, b, o: float(o.m20.q10H), src=VP3 + " M20 [ATR]; R-106 item 8"),
    RecField("q50H", "_p q50H", PERSIST, "E12", lambda c, e, b, o: float(o.m20.q50H), src=VP3 + " M20 [ATR]; R-106 item 8"),
    RecField("q90H", "_p q90H", PERSIST, "E12", lambda c, e, b, o: float(o.m20.q90H), src=VP3 + " M20 [ATR]; R-106 item 8"),
    RecField("emH", "_p EM_H", PERSIST, "E12", lambda c, e, b, o: float(o.m20.EM_H), src=VP3 + " M20 EM_H; R-106 item 8"),
    RecField("stopUp", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, 1, "stop"), plot=False, src=VP3 + " M22 I"),
    RecField("stopDn", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, -1, "stop"), plot=False, src=VP3 + " M22 I"),
    RecField("costRT", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, 1, "c"), plot=False,
             src=VP3 + " M22 c (round trip, price; one cost per bar)"),
    RecField("crrUp", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, 1, "crr"), plot=False, src=VP3 + " M22"),
    RecField("crrDn", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, -1, "crr"), plot=False, src=VP3 + " M22"),
    RecField("crrPUp", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, 1, "crrP"), plot=False, src=VP3 + " M22"),
    RecField("crrPDn", "", PERSIST, "E13", lambda c, e, b, o: _plan(o, -1, "crrP"), plot=False, src=VP3 + " M22"),
    RecField("cmrH", "", PERSIST, "E13", lambda c, e, b, o: float(o.m22.cmrH), plot=False, src=VP3 + " M22 CMR_H"),
    RecField("atr200", "", SERIES, "A", lambda c, e, b, o: b.s("atr200"), plot=False,
             src="ARCH §20.2 R-67 start-point units (ATR14 = row 29, atrE = row 66)"),
    # ---- ARCH §20.2 R-67 / R-93 start-point export (record-only; README "R-67 start-point export") -----------------
    # selection inputs per side: R67_SEL_FIELDS tuple or None; PERSIST = the last engine bar's export (R-93)
    RecField("r67TUp", "", PERSIST, "E10", lambda c, e, b, o: _r67(o.m17, "selT", 1), None, plot=False,
             src=R67 + ": displayed target T+ after F-30b"),
    RecField("r67TDn", "", PERSIST, "E10", lambda c, e, b, o: _r67(o.m17, "selT", -1), None, plot=False,
             src=R67 + ": displayed target T- after F-30b"),
    RecField("r67CUp", "", PERSIST, "E10", lambda c, e, b, o: _r67(o.m17, "selC", 1), None, plot=False,
             src=R67 + ": nearest in-band live candidate c+"),
    RecField("r67CDn", "", PERSIST, "E10", lambda c, e, b, o: _r67(o.m17, "selC", -1), None, plot=False,
             src=R67 + ": nearest in-band live candidate c-"),
    RecField("r67KUp", "", PERSIST, "E10", lambda c, e, b, o: _r67(o.m17, "selK", 1), None, plot=False,
             src=R67 + ": 2-bar challenger kappa+ (c+'s fields), None = none"),
    RecField("r67KDn", "", PERSIST, "E10", lambda c, e, b, o: _r67(o.m17, "selK", -1), None, plot=False,
             src=R67 + ": 2-bar challenger kappa- (c-'s fields), None = none"),
    RecField("r67ChUp", "", PERSIST, "E10", lambda c, e, b, o: int(_r67(o.m17, "chalCount", 1, 0)), 0, plot=False,
             src=R67 + ": challenger count ch+ (BALANCED 0/1, FAST 0)"),
    RecField("r67ChDn", "", PERSIST, "E10", lambda c, e, b, o: int(_r67(o.m17, "chalCount", -1, 0)), 0, plot=False,
             src=R67 + ": challenger count ch- (BALANCED 0/1, FAST 0)"),
    # near sets per side: a sorted tuple of R67_NEAR_FIELDS tuples (a set), None on overflow; count; overflow flag
    RecField("r67NearUp", "", PERSIST, "E10", lambda c, e, b, o: _r67_near(c, o, 1), (), plot=False,
             src=R67 + ": near set side +1 (st 4/5/6/11, d <= 6.6)"),
    RecField("r67NearDn", "", PERSIST, "E10", lambda c, e, b, o: _r67_near(c, o, -1), (), plot=False,
             src=R67 + ": near set side -1 (st 4/5/6/11, d <= 6.6)"),
    RecField("r67NearNUp", "", PERSIST, "E10", lambda c, e, b, o: len(_r67(o.m17, "near", 1, ())), 0, plot=False,
             src=R67 + ": n+ (members, also when > K)"),
    RecField("r67NearNDn", "", PERSIST, "E10", lambda c, e, b, o: len(_r67(o.m17, "near", -1, ())), 0, plot=False,
             src=R67 + ": n- (members, also when > K)"),
    RecField("r67NearOvfUp", "", PERSIST, "E10", lambda c, e, b, o: int(_r67_near(c, o, 1) is None), 0, plot=False,
             src=R67 + ": n+ > K (near set unrecorded)"),
    RecField("r67NearOvfDn", "", PERSIST, "E10", lambda c, e, b, o: int(_r67_near(c, o, -1) is None), 0, plot=False,
             src=R67 + ": n- > K (near set unrecorded)"),
    # decision records of the engine bar: a tuple of R67_DEC_FIELDS tuples in execution order, None on overflow;
    # EVENT = none on a non-engine bar (both ran flags 0)
    RecField("r67Dec", "", EVENT, "E6", lambda c, e, b, o: _r67_dec(c, o), (), plot=False,
             src=R67 + ": decision records (rule 1 registry re-entry, 2 park re-entry, 3 ejection)"),
    RecField("r67DecN", "", EVENT, "E6", lambda c, e, b, o: len(_r67(o.m04, "decisions", None, ())), 0, plot=False,
             src=R67 + ": m (all decisions on t, also when > M)"),
    RecField("r67DecOvf", "", EVENT, "E6", lambda c, e, b, o: int(_r67_dec(c, o) is None), 0, plot=False,
             src=R67 + ": m > M (no decision on t recorded)"),
    RecField("r67ReRan", "", EVENT, "E6", lambda c, e, b, o: int(bool(_r67(o.m04, "reRan", None, False))), 0, plot=False,
             src=R67 + ": registry re-entry pass ran (tau mod 5 = 0 or a push)"),
    RecField("r67EjRan", "", EVENT, "E6", lambda c, e, b, o: int(bool(_r67(o.m04, "ejRan", None, False))), 0, plot=False,
             src=R67 + ": ejection pass ran (every engine bar; park re-entry too)"),
    # ---- ARCH §20.2 R-94 / VALIDATION_PLAN DEV-53 native exports (record-only; README "R-94 native export") ---------
    # eta*: EVENT = the engine bar's own value (the ring slot candidate: a slot is filled on a warm engine bar where
    # the side has a target); NaN on a non-engine bar or with no target on that side. Read with `engine` (row 54).
    RecField("etaStarUp", "", EVENT, "E10", lambda c, e, b, o: _opt(getattr(o.m17, "etaStarUp", None)), plot=False,
             src="ARCH §20.2 R-94 / §8.4: eta*+ = logit(clamp(pPrior(T+), 1e-6, 1 - 1e-6)) of the engine bar"),
    RecField("etaStarDn", "", EVENT, "E10", lambda c, e, b, o: _opt(getattr(o.m17, "etaStarDn", None)), plot=False,
             src="ARCH §20.2 R-94 / §8.4: eta*- of the engine bar"),
    # ETA50 per side (ARCH §8.5; computed on every engine bar, displayed in Detailed/Debug only): bars, 999 = "> 120",
    # NaN = no target; PERSIST like the Dist ATR plots it is judged against (R-94 ETA50 verdict).
    RecField("eta50Up", "", PERSIST, "E10", lambda c, e, b, o: _opt(getattr(o.m17, "etaUp", None)), plot=False,
             src="ARCH §8.5 / R-94: ETA50 of T+ (999 = '> 120')"),
    RecField("eta50Dn", "", PERSIST, "E10", lambda c, e, b, o: _opt(getattr(o.m17, "etaDn", None)), plot=False,
             src="ARCH §8.5 / R-94: ETA50 of T- (999 = '> 120')"),
    # ---- G4 (2026-12-17): ARCH §20.2 R-106 items 5, 8, 9, 12; R-111; R-113; VALIDATION_PLAN DEV-56/57 §1.3 probe;
    # BUILD_PLAN S12 interfaces. Appended so every earlier field keeps its position (README "R-106 engine") ---------
    RecField("dolSide", "DOL side −1/0/+1 [K2·L4]", PERSIST, "E10",
             lambda c, e, b, o: int(getattr(o.m17, "classicSide", 0)) if _std(o) else 0, 0,
             src="ARCH §13.6 as amended by R-106 (plot 1) and R-142: czSide (sutr_ranking classicSide); 0 under R-111"),
    RecField("czCh", "_p czCh", PERSIST, "E10", lambda c, e, b, o: int(getattr(o.m17, "czCh", 0)), 0,
             src="R-106 item 9: R-19's challenger count after this bar (superseded by t5 hCh; kept for RT-21)"),
    RecField("czChSide", "_p czChSide", PERSIST, "E10", lambda c, e, b, o: int(getattr(o.m17, "czChSide", 0)), 0,
             src="R-106 item 9: the side challenging R-19's side (0 none; superseded, RT-21)"),
    RecField("dolPx", "_p dol price", PERSIST, "E10", lambda c, e, b, o: _px(_shown(o)),
             src="R-106 item 5: price of the shown DOL target (dolLv); na without one or under R-111"),
    RecField("dolTop", "_p dol top", PERSIST, "E10", lambda c, e, b, o: _px(_shown(o), "top"), src="R-106 item 5"),
    RecField("dolBot", "_p dol bottom", PERSIST, "E10", lambda c, e, b, o: _px(_shown(o), "bottom"), src="R-106 item 5"),
    RecField("dolKey0", "_p dol key0", PERSIST, "E10", lambda c, e, b, o: _key(_shown(o), 1), src="R-106 item 5 (AI-R2)"),
    RecField("slotMin", "_p slotMin", PERSIST, "E8",
             lambda c, e, b, o: _opt(None if getattr(o.m09, "slotWarmMin", None) is None
                                     else min(int(o.m09.slotWarmMin), 5)),
             src="R-106 item 12 / DEV-57: M09 slot counter k (fewest sessions, capped at SLOT_WARM 5)"),
    RecField("hH", "_p H", SERIES, "A", lambda c, e, b, o: int(c.H), src="ARCH §17.3 effective horizon"),
    RecField("calW", "_p CAL_W", SERIES, "A", lambda c, e, b, o: int(c.hc.W_cal),
             src="R-113: effective W_cal (Custom: max(input, 100 H))"),
    RecField("calWblk", "_p CAL_WBLK", SERIES, "A", lambda c, e, b, o: float(c.hc.W_blk), src="R-113: W_blk (MATH F-48)"),
) + tuple(
    RecField(f"nH{g}", f"_p nH g{g}", PERSIST, "E12",
             (lambda g: lambda c, e, b, o: int(getattr(o.m20, "nH", (0, 0, 0))[g]))(g), 0,
             src=f"R-106 item 8: size of the k = H ring of tercile {g} (full at W_g = 33 H)") for g in range(3)
) + (
    RecField("covN", "_p covN", PERSIST, "E12", lambda c, e, b, o: _m20n(o, "covN"), 0,
             src="R-106 item 8: scored coverage origins in the ring (<= N_cov)"),
    RecField("covIn", "_p covIn", PERSIST, "E12", lambda c, e, b, o: _m20n(o, "covIn"), 0, src="R-106 item 8"),
    RecField("covBelow", "_p covBelow", PERSIST, "E12", lambda c, e, b, o: _m20n(o, "covBelowN"), 0, src="R-106 item 8"),
    RecField("covAbove", "_p covAbove", PERSIST, "E12", lambda c, e, b, o: _m20n(o, "covAboveN"), 0, src="R-106 item 8"),
    RecField("fqs", "_p FQS", PERSIST, "E12", lambda c, e, b, o: float(o.m20.fqs), src="R-106 item 8: FQS (F-43)"),
    RecField("mHg", "_p M_Hg", PERSIST, "E12", lambda c, e, b, o: float(o.m20.M_Hg), src="R-106 item 8: M_{H,g} [ATR]"),
) + tuple(
    RecField(f"k4G{j}", f"_p k4G b{j}", PERSIST, "E2",
             (lambda j: lambda c, e, b, o: int(bool((getattr(o.m21r, "gBucket", None) or {}).get(j, False))))(j), 0,
             src=f"BUILD_PLAN S12 k4G: clause (g) of bucket {j} at the last gate evaluation") for j in range(1, 8)
) + (
    RecField("k4HalfUp", "_p k4Half up", PERSIST, "E10", lambda c, e, b, o: _k4_half(c, e, o, 1),
             src="BUILD_PLAN S12 k4HalfUp: MATH F-53 next to Reach ▲; na where Reach is na"),
    RecField("k4HalfDn", "_p k4Half dn", PERSIST, "E10", lambda c, e, b, o: _k4_half(c, e, o, -1),
             src="BUILD_PLAN S12 k4HalfDn: MATH F-53 next to Reach ▼; na where Reach is na"),
    RecField("class8", "_p class8 event", EVENT, "E16", lambda c, e, b, o: _class_evt(o, 8), 0,
             src="R-106 item 6: class 8 'New DOL target' fired (alertMask bit 7)"),
    RecField("class9", "_p class9 event", EVENT, "E16", lambda c, e, b, o: _class_evt(o, 9), 0,
             src="R-106 item 6, R-144: class 9 'DOL target reached' fired (alertMask bit 8)"),
) + tuple(
    # ---- ARCH §20.2 R-148 / R-150, VALIDATION_PLAN DEV-73 ... DEV-76: the shown-target hold (sutr_hold.py) ---------
    RecField(name, title, PERSIST, "E10", get, default, src="ARCH §20.2 R-148 (title: contracts/apex.json)")
    for name, title, get, default in HX.FIELDS
) + (
    RecField("mintick", "t5 mintick", SERIES, "A", lambda c, e, b, o: float(c.sym.mintick), src="ARCH §20.2 R-148"),
    RecField("dsShown", "", PERSIST, "E10",
             lambda c, e, b, o: _na_off(o, _opt(getattr(o.m17, "dsShown", None))), plot=False,
             src="ARCH §20.2 R-146: Draw Score of the shown target"),
    RecField("r19Side", "", PERSIST, "E10", lambda c, e, b, o: int(getattr(o.m17, "r19Side", 0)), 0, plot=False,
             src="the superseded R-19 side hold replayed on this run's T+ / T- (VALIDATION_PLAN RT-21)"),
    RecField("holdNear", "", PERSIST, "E10", HX.near_keys, None, plot=False,
             src="ARCH §20.2 R-93 / R-148: (near set of +1, of -1) with keys, ((src, kind, state, price), key) each"),
    RecField("hold", "", PERSIST, "E16", HX.snapshot, None, plot=False,
             src="ARCH §20.2 R-148 / R-150, DEV-75 / DEV-76: sutr_hold.SNAP_FIELDS tuple"),
    # ARCH §20.2 R-87: q10H / q50H / q90H are the displayed band (na in NONE); the tercile ring's own quantiles
    # are separate (M20OutX.q10T.., forecast AF-6): na while the tercile is na or its ring is empty, whatever the status
    RecField("q10Ring", "", PERSIST, "E12", lambda c, e, b, o: float(getattr(o.m20, "q10T", NaN)), plot=False, src="ARCH §20.2 R-87"),
    RecField("q50Ring", "", PERSIST, "E12", lambda c, e, b, o: float(getattr(o.m20, "q50T", NaN)), plot=False, src="ARCH §20.2 R-87"),
    RecField("q90Ring", "", PERSIST, "E12", lambda c, e, b, o: float(getattr(o.m20, "q90T", NaN)), plot=False, src="ARCH §20.2 R-87"),
    # ---- VALIDATION_PLAN VP-C3 sets (README "VP-C3 sets and VP-R7 values"): per bar a sorted tuple of member tuples,
    # () when empty; unrounded prices, epoch ms, ARCH integer codes, flags 0/1; left out of the dumps (VPC3_FIELDS) --
    RecField("m03PivotEvents", "", EVENT, "E4", lambda c, e, b, o: tuple(sorted(
             (int(p.p), int(p.side), float(p.price), int(p.formT)) for p in o.m03.pivots)), (), plot=False,
             src="ARCH §3.1 row 03, MATH F-08: chart pivots confirmed at t, (p, side, price, formT)"),
    RecField("m12SessHL", "", PERSIST, "E1", lambda c, e, b, o: tuple((s, x[0], x[1]) for s, x in _sess_last(b)), (),
             plot=False, src="ARCH §3.1 row 12, §20.2 R-154: latest final instance per session, (SRC, high, low)"),
    RecField("m12Exact", "", PERSIST, "E1", lambda c, e, b, o: tuple((s, int(x[2])) for s, x in _sess_last(b)), (),
             plot=False, src="ARCH §3.1 row 12: EXACT 1 / APPROX 0 of the same instances, (SRC, exact)"),
    RecField("m04Keys", "", PERSIST, "E10", lambda c, e, b, o: tuple(sorted(x.key() for x in e.m04.lqPool)), (),
             plot=False, src="ARCH §6.1, §20.2 R-50, R-93: lqPool as it leaves E10, (kind, keyTk, formT)"),
    RecField("m07Records", "", PERSIST, "E10", lambda c, e, b, o: tuple(sorted(
             (int(f), int(z.dir), float(z.top), float(z.bottom), float(z.ce), int(z.formT), int(z.mitig))
             for f, zs in ((0, e.m07.imFvg), (1, e.m07.imIfvg)) for z in zs)), (), plot=False,
             src="ARCH §3.1 row 07, §6.1 Zone: imFvg + imIfvg, (isIfvg, dir, top, bottom, ce, formT, mitig)"),
    RecField("m17Ranks", "", PERSIST, "E10", lambda c, e, b, o: tuple(sorted(
             (*k, r) for ks in o.m17.ranks.values() for r, k in enumerate(ks, 1))), (), plot=False,
             src="ARCH §8.1, §8.3, §20.2 R-17: rank within the key's side, (kind, keyTk, formT, rank)"),
    # ---- X-PAR probe fields (README "X-PAR probe fields"); left out of the dumps (PARITY_FIELDS) --------------------
    RecField("coneStyle", "", PERSIST, "E12", lambda c, e, b, o: int(getattr(o.m20, "coneStyle", 0)), 0, plot=False,
             src="ARCH §9.2, MATH F-40: outline 0 none, 1 solid, 2 dashed (numbers: ref_s11)"),
    RecField("coneText", "", PERSIST, "E12", lambda c, e, b, o: int(getattr(o.m20, "coneText", 5)), 5, plot=False,
             src="ARCH §20.2 R-87: status text code 0 NORMAL ... 5 NONE (numbers 1-4: ref_s11, AF-4)"),
    RecField("coneCap", "", SERIES, "A", lambda c, e, b, o: int(getattr(getattr(e, "m20", None), "cap", 0)), 0,
             plot=False, src="ARCH §6.3, §20.2 R-87: cap in force 0 none, 1 15m-30m, 2 CME (numbers: ref_s11)"),
    RecField("coneStatusRaw", "", PERSIST, "E12", lambda c, e, b, o: int(getattr(o.m20, "coneStatusRaw", 0)), 0,
             plot=False, src="ARCH §6.3: the cone status before the cap, coded as coneStatus"),
    RecField("calDisc", "", PERSIST, "E2", lambda c, e, b, o: int(getattr(e.m21, "discarded", 0)), 0, plot=False,
             src="ARCH §4.2 E2: probes discarded and counted, total since the first bar"),
    RecField("calDiscBar", "", EVENT, "E2", lambda c, e, b, o: int(getattr(o.m21r, "nDiscarded", 0)), 0, plot=False,
             src="ARCH §4.2 E2: probes discarded on this bar"),
    RecField("qReg", "", PERSIST, "E9", lambda c, e, b, o: float(getattr(o.m16, "qReg", NaN)), plot=False,
             src="ARCH §3.1 row 16, MATH F-43: Q_reg, 1 or 0.8"),
    RecField("m03rc", "", EVENT, "E4", lambda c, e, b, o: int(getattr(o.m03, "rcBits", 0)), 0, plot=False,
             src="ARCH §20.2 R-73: M03 reason bits"),
    RecField("r7From", "", SERIES, "A", lambda c, e, b, o: _ser(b, "m12_r7From"), plot=False,
             src="ARCH §20.2 R-112: time of the first chart bar with R7 intrabars, na before it"),
    RecField("r7k", "", SERIES, "A", lambda c, e, b, o: _ser(b, "m12_r7k"), plot=False,
             src="ARCH §16.1 R7, §20.2 R-112: k = chart TF / ltfTf"),
    RecField("ringN", "", PERSIST, "E10", lambda c, e, b, o: int(getattr(o.m17, "ringN", 0)), 0, plot=False,
             src="MATH F-33: #R after this bar's push", off=lambda b: NaN),
    RecField("apprUp", "", PERSIST, "E10", lambda c, e, b, o: int(o.m17.approachingUp), 0, plot=False,
             src="ARCH §8.3, MATH F-32: Approaching(T+)", off=lambda b: NaN),
    RecField("apprDn", "", PERSIST, "E10", lambda c, e, b, o: int(o.m17.approachingDn), 0, plot=False,
             src="ARCH §8.3, MATH F-32: Approaching(T-)", off=lambda b: NaN),
    RecField("pCUp", "", PERSIST, "E10", lambda c, e, b, o: _opt(_r67(o.m17, "rank1P", 1)), plot=False,
             src="ARCH §20.2 R-23, MATH F-30b: pPrior(c+)"),
    RecField("pCDn", "", PERSIST, "E10", lambda c, e, b, o: _opt(_r67(o.m17, "rank1P", -1)), plot=False,
             src="ARCH §20.2 R-23, MATH F-30b: pPrior(c-)"),
    RecField("dIncUp", "", PERSIST, "E10", lambda c, e, b, o: _opt(_r67(o.m17, "dInc", 1)), plot=False,
             src="ARCH §20.2 R-159 (c): raw d on t of the previous engine bar's T+"),
    RecField("dIncDn", "", PERSIST, "E10", lambda c, e, b, o: _opt(_r67(o.m17, "dInc", -1)), plot=False,
             src="ARCH §20.2 R-159 (c): raw d on t of the previous engine bar's T-"),
) + tuple(
    RecField(f"{n}{'u' if s > 0 else 'd'}{f}", "", PERSIST, "E10",
             lambda c, e, b, o, n=n, s=s, j=j: _opt((_r67(o.m17, "selX", None, {}).get((n, s)) or (None,) * 3)[j]),
             plot=False, src="ARCH §20.2 R-93, R-159 (a), §6.1; DOL §5.3 (CE)")
    for s in (1, -1) for n in "TCK" for j, f in enumerate(("WT0", "Ce", "ConfT"))
) + (
    RecField("dolTWT0", "", PERSIST, "E10", lambda c, e, b, o: _opt(_hold_win(o)[0]), plot=False,
             src="ARCH §20.2 R-93, R-142, R-159 (a): wT0 of the shown target"),
    RecField("dolTConfT", "", PERSIST, "E10", lambda c, e, b, o: _opt(_hold_win(o)[1]), plot=False,
             src="ARCH §6.1, §20.2 R-142: confT of the shown target"),
    RecField("nkUp", "", PERSIST, "E10", lambda c, e, b, o: _near_k(c, o, 1), (), plot=False,
             src="ARCH §20.2 R-93: keys of the near set of side +1, (kind, keyTk, formT)"),
    RecField("nkDn", "", PERSIST, "E10", lambda c, e, b, o: _near_k(c, o, -1), (), plot=False,
             src="ARCH §20.2 R-93: keys of the near set of side -1, (kind, keyTk, formT)"),
    RecField("decPx", "", EVENT, "E6", lambda c, e, b, o: None if _r67_dec(c, o) is None else tuple(
             (float(x),) for x in _r67(o.m04, "decPx", None, ())), (), plot=False,
             src="ARCH §20.2 R-93: P of each decision record, in r67Dec's order, (P,)"),
)
#: the VP-C3 set fields (large), and every field added for the parity comparison: read in process, so the JSON dumps
#: leave them out (dump_records) and stay as they were
VPC3_FIELDS = ("m03PivotEvents", "m12SessHL", "m12Exact", "m04Keys", "m07Records", "m17Ranks")
PARITY_FIELDS = tuple(f.name for f in RECORD_FIELDS[[f.name for f in RECORD_FIELDS].index(VPC3_FIELDS[0]):])
RECORD_BY_NAME = {f.name: f for f in RECORD_FIELDS}

#: ARCH §13.6 as amended by R-106: the 14 data-window plots in their order (DOL side first). The plots dict of a run
#: holds these first, then the probe fields ("_p ...") in record order.
DW14 = ("dolSide", "tgtUp", "tgtDn", "dUp", "dDn", "dsUp", "dsDn", "reachUp", "reachDn", "rangeQ10", "rangeQ90",
        "covHat", "volPct", "k4On")
#: the record-only legacy fields of R-106 (rows 1, 2, 11, 12, 17)
LEGACY_R106 = ("sgState", "markEvt", "stop", "crrP", "reasonCode")


def plot_fields(fields: Sequence[RecField] = RECORD_FIELDS) -> List[RecField]:
    """The plot fields in output order: DW14, then every other plot field (probe) in record order."""
    by = {f.name: f for f in fields if f.plot}
    head = [by[n] for n in DW14 if n in by]
    return head + [f for f in fields if f.plot and f.name not in DW14]


def _step_index(step: str) -> int:
    return -1 if step == "A" else STEPS.index(step)


# =====================================================================================================================
# 3. Run context
# =====================================================================================================================


def _infer_tf(time_ms: np.ndarray) -> str:
    if len(time_ms) < 2:
        raise ValueError("cannot infer the chart timeframe from fewer than 2 bars; pass scenario={'tf': ...}")
    d = int(np.median(np.diff(time_ms)))
    if d >= 6 * 86_400_000:
        return "W"
    if d >= 86_400_000:
        return "D"
    return str(max(1, d // 60_000))


def _arrays(candles: Any) -> Dict[str, np.ndarray]:
    try:
        import pandas as pd  # noqa: WPS433
        is_df = isinstance(candles, pd.DataFrame)
    except ImportError:  # pragma: no cover
        is_df = False
    if is_df:
        df = candles
        tcol = "openTime" if "openTime" in df.columns else "time"
        out = {"time": df[tcol].to_numpy(dtype=np.int64)}
        for c in ("open", "high", "low", "close"):
            out[c] = df[c].to_numpy(dtype=float)
        out["volume"] = df["volume"].to_numpy(dtype=float) if "volume" in df.columns else np.full(len(df), NaN)
        out["closeTime"] = df["closeTime"].to_numpy(dtype=np.int64) if "closeTime" in df.columns else None
        return out
    rows = list(candles)

    def col(k: str) -> np.ndarray:
        return np.array([NaN if r.get(k) is None else float(r[k]) for r in rows], dtype=float)

    t = np.array([int(r["openTime"] if "openTime" in r else r["time"]) for r in rows], dtype=np.int64)
    ct = (np.array([int(r["closeTime"]) for r in rows], dtype=np.int64)
          if rows and all(r.get("closeTime") is not None for r in rows) else None)
    return {"time": t, "closeTime": ct, "open": col("open"), "high": col("high"), "low": col("low"),
            "close": col("close"), "volume": col("volume")}


def _data_lab_rows(data: Any, t_lo: Optional[int], t_hi: Optional[int]) -> Optional[List[Dict[str, Any]]]:
    """Lower-TF bars from the data lab (refcommon.load; `data` = [SYM, TF] or "SYM_TF"), restricted to the chart's
    time range [t_lo, t_hi) so the R7 reader gets only the intrabars it can use (sessions_htf R-L2)."""
    p5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
    if p5 not in sys.path:
        sys.path.insert(0, p5)
    import refcommon as rc  # noqa: WPS433
    df = rc.load(tuple(data) if isinstance(data, (list, tuple)) else str(data))
    t = df["time"].to_numpy(dtype=np.int64)
    keep = np.ones(len(t), dtype=bool)
    if t_lo is not None:
        keep &= t >= int(t_lo)
    if t_hi is not None:
        keep &= t < int(t_hi)
    sub = df[keep]
    if sub.empty:
        return None
    return [{"time": int(a), "open": float(o), "high": float(h), "low": float(lo), "close": float(c),
             "volume": float(v)} for a, o, h, lo, c, v in zip(sub["time"], sub["open"], sub["high"], sub["low"],
                                                              sub["close"], sub["volume"])]


def _lower_loader(scenario: Dict[str, Any], t_lo: Optional[int] = None,
                  t_hi: Optional[int] = None) -> Callable[[str], Optional[List[Dict[str, Any]]]]:
    """ctx.lower(tf): the lower-TF bars a scenario ships. Entries of scenario['lower']: {"tf", "json"} (stress
    scenarios; path relative to scenario['data_dir'] or the stress out/ directory) or {"tf", "data": [SYM, TF]}
    (a data-lab file read through refcommon.load, cut to the chart's time range; sessions_htf R-L2)."""
    import json
    entries = {str(e.get("tf")): e for e in (scenario.get("lower") or [])}
    base = scenario.get("data_dir") or STRESS_OUT
    cache: Dict[str, Optional[List[Dict[str, Any]]]] = {}

    def load(tf: str) -> Optional[List[Dict[str, Any]]]:
        if tf in cache:
            return cache[tf]
        e = entries.get(str(tf))
        rows = None
        if e is not None and e.get("json"):
            path = e["json"] if os.path.isabs(e["json"]) else os.path.join(base, e["json"])
            if os.path.isfile(path):
                with open(path) as f:
                    rows = json.load(f)
        elif e is not None and e.get("data"):
            rows = _data_lab_rows(e["data"], t_lo, t_hi)
        cache[tf] = rows
        return rows

    return load


#: ARCH §17.5 session-template input values -> sutr_types template names (RHO_TPL keys via rho_key)
SESS_TEMPLATES = {"CME": "CME", "FX": "FX", "crypto": "CRYPTO", "equity": "EQUITY"}
#: charts from this TF up are calendar months: without closeTime the close is the next calendar boundary (foundation V-5)
MONTH_SEC = 28 * 86_400
_EPOCH = _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)


def _month_close(t_ms: np.ndarray, months: int) -> np.ndarray:
    """Close time of monthly bars given only their open times (foundation V-5): the open plus `months` calendar
    months, same UTC wall clock, the day clamped to the month's length. time + tf (2,628,003 s per month) would leave
    up to ~14 h between a 31-day month's close and the next open, a false HOLE under no template or CRYPTO."""
    out = np.empty(len(t_ms), dtype=np.int64)
    for i, v in enumerate(t_ms):
        d = _EPOCH + _dt.timedelta(milliseconds=int(v))
        m0 = d.month - 1 + months
        y, m = d.year + m0 // 12, m0 % 12 + 1
        e = d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1]))
        out[i] = (e - _EPOCH) // _dt.timedelta(milliseconds=1)
    return out


#: ECR-1 later start: the Phase A series of these modules are request.security series, computed on the history before
#: the later start and cut there (run_pinets.mjs --skip keeps rows [0, skip) only to aggregate the HTFs)
HISTORY_SERIES = ("M13",)


def _skip_of(skip: Any, sc: Dict[str, Any], n: int) -> int:
    s = sc.get("skip", 0) if skip is None else skip
    if isinstance(s, bool) or not isinstance(s, (int, np.integer)) or int(s) < 0:
        raise ValueError(f"skip must be an int >= 0, got {s!r}")
    if int(s) >= n:
        raise ValueError(f"skip {int(s)} leaves no bars of {n}")
    return int(s)


def build_context(candles: Any, scenario: Optional[Dict[str, Any]] = None, confirmed: Union[bool, Sequence[bool]] = True,
                  inputs: Union[None, Inputs, Dict[str, Any]] = None, registry: Optional[Registry] = None,
                  skip: Optional[int] = None) -> RunContext:
    """The run context. skip = s > 0 is ECR-1's later start (run_pinets.mjs --skip; repaint_test --mode start): the
    run starts at candle s as if the chart's first bar were candle s (bar_index 0, Pine `var` initialisation, every
    chart series seeded there: ATR14, ATR200, atrE, pivots, sessions, ...). Only the request.security series
    (HISTORY_SERIES) see candles [0, s), which aggregate their HTF bars (sutr_engine Engine.phase_a_series). `confirmed`
    flags, when a sequence, are per candle of `candles`. skip None reads scenario['skip'] (default 0)."""
    sc = dict(scenario or {})
    a = _arrays(candles)
    n = len(a["time"])
    if n == 0:
        raise ValueError("no bars")
    s0 = _skip_of(skip, sc, n)
    tf = str(sc.get("tf") or _infer_tf(a["time"]))
    tf_sec = tf_seconds(tf)
    tf_ms = tf_sec * 1000
    sym = symbol_info_of(sc)
    inp = inputs if isinstance(inputs, Inputs) else Inputs().with_overrides(inputs)
    if isinstance(confirmed, (bool, np.bool_)):
        conf = np.ones(n, dtype=bool)
        if not confirmed:
            conf[-1] = False
    else:
        conf = np.asarray(list(confirmed), dtype=bool)
        if conf.shape != (n,):
            raise ValueError(f"confirmed has {conf.size} flags for {n} bars")
        if not conf[:-1].all():
            raise ValueError("only the last bar may be unconfirmed (a partial real-time bar)")
    H, note = resolve_horizon(inp.horizon, inp.style, tf_sec)
    if inp.sessTemplate != "Auto" and inp.sessTemplate not in SESS_TEMPLATES:
        raise ValueError(f"session template {inp.sessTemplate!r}; ARCH §17.5: one of Auto, "
                         f"{', '.join(SESS_TEMPLATES)}")
    tpl = default_template(sym, tf_sec) if inp.sessTemplate == "Auto" else rho_key(
        SESS_TEMPLATES[inp.sessTemplate], tf_sec)
    w_mode, w_in = w_cal_setting(inp)                      # ⑪ Auto / Custom (ARCH §20.2 R-113)
    hc = derive_constants(H, tf_sec, RHO_TPL[tpl], w_in, w_mode)
    if a["closeTime"] is not None:
        ct = a["closeTime"]
    elif tf_sec >= MONTH_SEC:
        ct = _month_close(a["time"], max(1, int(round(tf_sec / 2_628_003))))
    else:
        ct = a["time"] + tf_ms
    ct = np.asarray(ct, dtype=np.int64)
    reg = registry or Registry()
    prov: Dict[str, Any] = {"_registry": reg}
    if s0:
        # ECR-1: the full candles stay as the request.security history; the chart starts at candle s0
        prov["_history"] = {"skip": s0, "n": n, "time": a["time"], "closeTime": ct, "open": a["open"],
                            "high": a["high"], "low": a["low"], "close": a["close"], "volume": a["volume"],
                            "confirmed": conf}
        a = {k: (None if v is None else v[s0:]) for k, v in a.items()}
        ct, conf, n = ct[s0:], conf[s0:], n - s0
    ctx = RunContext(n=n, tf=tf, tfSec=tf_sec, tfMs=tf_ms, sym=sym, inputs=inp, mode=int(Mode[inp.mode]), H=H,
                     hNote=note, hc=hc, time=a["time"], closeTime=ct, open=a["open"],
                     high=a["high"], low=a["low"], close=a["close"], volume=a["volume"], confirmed=conf, scenario=sc,
                     lower=_lower_loader(sc, int(a["time"][0]), int(ct[-1])),
                     providers=prov)
    return ctx


_REL_EQUAL = 1.0    # sutr_htf REL_CODE["equal"]: a level TF equal to the chart TF (tests check it)


def m13_later_start(cols: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """ECR-1: M13's Phase A columns computed on the history and cut at the later start -> the columns of a chart whose
    first bar is the later start. Every M13 column is pointwise in the chart bar (the [1] HTF bar found from that
    bar's own open and close, its age, its q and s), except two that read the chart's own previous bar:
      (a) a D/W/M level whose TF equals the chart TF reads the chart's high[1], low[1], time[1] (security.ts shortcut;
          sutr_htf R4-R6): na on the later run's first bar;
      (b) every new-period flag is `t1 != t1[1]` on the chart (MATH F-26, na compares false): the later run's first
          bar is never new, and (a)'s levels are not new on its second bar either.
    So (a) blanks bar 0 of those levels and (b) recomputes every flag from the cut t1 (ref_s4 new_period, the
    function series_m13 itself uses). tests/test_r67_export.py checks the result against series_m13 run on the later
    chart with ref_s4's native `history` (HtfProvider(history=...), the harness model)."""
    p5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
    if p5 not in sys.path:
        sys.path.insert(0, p5)
    import ref_s4_htf_levels as s4  # noqa: WPS433  (Phase 5 reference; VALIDATION_PLAN §1.1 allows importing it)
    out = {k: np.array(v, dtype=np.float64, copy=True) for k, v in cols.items()}
    for pre in ("pd", "pw", "pm"):
        rel = out.get(f"m13_{pre}Rel")
        if rel is not None and len(rel) and rel[0] == _REL_EQUAL:
            for c in ("H", "L", "T"):
                if f"m13_{pre}{c}" in out:
                    out[f"m13_{pre}{c}"][0] = NaN
        if f"m13_{pre}New" in out and f"m13_{pre}T" in out:
            out[f"m13_{pre}New"] = s4.new_period(out[f"m13_{pre}T"], "docs").astype(np.float64)
    for name in list(out):
        if name.startswith("m13_new"):
            t1 = out.get("m13_t1" + name[len("m13_new"):])
            if t1 is None:
                raise ContractError(f"M13 series {name!r} has no t1 column to recompute it from at a later start")
            out[name] = s4.new_period(t1, "docs").astype(np.float64)
    return out


# =====================================================================================================================
# 4. The engine
# =====================================================================================================================


class Engine:
    def __init__(self, ctx: RunContext, upto: Optional[str] = None, trace: bool = False) -> None:
        self.ctx = ctx
        self.reg: Registry = ctx.providers["_registry"]
        if upto is not None and upto not in STEPS:
            raise ValueError(f"upto must be one of {STEPS}")
        self.upto = upto
        self.upto_ix = 99 if upto is None else STEPS.index(upto)
        self.trace: Optional[List[Tuple[int, str, str, str]]] = [] if trace else None
        self.es = EngineState()
        self.alerts: List[Dict[str, Any]] = []
        self.fields = [f for f in RECORD_FIELDS if _step_index(f.step) <= self.upto_ix]
        self.rec: Dict[str, List[Any]] = {f.name: [] for f in self.fields}
        self._last: Dict[str, Any] = {f.name: f.default for f in self.fields}
        self._members: Dict[tuple, tuple] = {}            # distinct members of the VP-C3 sets (see _record)
        self.engine_bars = 0
        self.legacy = legacy_on(ctx.scenario)
        self.audit: Optional[Dict[str, int]] = None

    # ---- helpers ------------------------------------------------------------------------------------------------------
    def _log(self, i: int, step: str, module: str, fname: str) -> None:
        if self.trace is not None:
            self.trace.append((i, step, module, fname))

    def _active(self, step: str) -> bool:
        return STEPS.index(step) <= self.upto_ix

    def _call(self, step: str, module: str, fname: str, out_type: Any, bar: BarView, bo: BarOutputs) -> Any:
        """One engine call site: resolve the provider function, call it, check the declared output type."""
        if not self._active(step):
            return None
        if step in LEGACY_STEPS and not self.legacy:         # G13: M22 and M23 are not part of the engine (R-106)
            self._log(bar.i, step, module, "(off)")
            return None
        f = self.reg.fn(module, fname)
        self._log(bar.i, step, module, fname)
        out = f(self.ctx, self.es, bar, bo)
        if out_type is not None and not isinstance(out, out_type):
            raise ContractError(f"{module} {fname} returned {type(out).__name__} at bar {bar.i}; ARCH contract: "
                                f"{getattr(out_type, '__name__', out_type)} (sutr_types.py)")
        return out

    def _excluded(self, step: str, module: str, bar: BarView) -> Optional[Excluded]:
        if not self._active(step):
            return None
        prov = PROVIDERS[module]
        if module == "M11" and self.ctx.inputs.auction:
            raise NotImplementedError("M11 Auction Engine is excluded from SUT-R; the 'Auction context' input must "
                                      "stay OFF in SUT-R runs (README 'Scope')")
        self._log(bar.i, step, module, "(excluded)")
        return Excluded(module, prov.excluded)

    # ---- set-up -------------------------------------------------------------------------------------------------------
    def init_states(self) -> None:
        """Pine `var` initialisation, before bar 0, in schedule order."""
        for m in INIT_ORDER:
            prov = PROVIDERS[m]
            n = m.lower()
            fname = f"init_{n}"
            if not any(f.name == fname for f in prov.fns):
                continue
            if not self._active(_first_step(m)) or (_first_step(m) in LEGACY_STEPS and not self.legacy):
                continue
            f = self.reg.fn(m, fname)
            if f is None:
                continue
            st = f(self.ctx)
            want = STATE_TYPES.get(m)
            if want is not None and not isinstance(st, want):
                raise ContractError(f"{m} {fname} returned {type(st).__name__}; ARCH contract: {want.__name__}")
            setattr(self.es, n, st)

    def _put_series(self, module: str, name: str, values: Any) -> None:
        ctx = self.ctx
        arr = np.asarray(values)
        if arr.shape != (ctx.n,):
            raise ContractError(f"{module} series {name!r} has shape {arr.shape}; expected ({ctx.n},)")
        owner = ctx.seriesOwner.get(name)
        if owner is not None and owner != module:
            raise ContractError(f"series {name!r} has two owners ({owner}, {module}); ARCH principle 9: one owner")
        ctx.series[name] = arr
        ctx.seriesOwner[name] = module

    def _history_series(self, m: str, f: Callable[[RunContext], Dict[str, np.ndarray]]) -> Dict[str, np.ndarray]:
        """ECR-1 later start: a request.security module's series on the full history, cut at the later start."""
        h = self.ctx.providers["_history"]
        s0 = int(h["skip"])
        hctx = replace(self.ctx, n=int(h["n"]), time=h["time"], closeTime=h["closeTime"], open=h["open"],
                       high=h["high"], low=h["low"], close=h["close"], volume=h["volume"], confirmed=h["confirmed"],
                       series={}, seriesOwner={}, providers={"_registry": self.reg})
        got = f(hctx)
        if not isinstance(got, dict):
            raise ContractError(f"{m} series_{m.lower()} must return Dict[str, np.ndarray]")
        cut = {k: np.asarray(v)[s0:] for k, v in got.items()}
        if m == "M13":
            cut = m13_later_start(cut)
            # R-93 wT1 (sutr_liquidity.row_open_after): the row-bar open times t1 of the history, uncut, so a row
            # bar that opened before the later start is still found (record-only; no output reads wT1)
            h["m13T1"] = {k[len("m13_t1"):]: np.asarray(v, dtype=np.float64) for k, v in got.items()
                          if k.startswith("m13_t1") and len(k) == len("m13_t1") + 1}
        return cut

    def phase_a_series(self) -> None:
        """ARCH §4.1: every history-dependent built-in at global scope; here as whole-run causal arrays. At a later
        start (ECR-1) the HISTORY_SERIES modules read the candles before it; every other series starts at bar 0."""
        later = "_history" in self.ctx.providers
        for m in SERIES_ORDER:
            if not self._active(_first_step(m)):
                continue
            f = self.reg.fn(m, f"series_{m.lower()}")
            if f is None:
                continue
            got = self._history_series(m, f) if (later and m in HISTORY_SERIES) else f(self.ctx)
            if not isinstance(got, dict):
                raise ContractError(f"{m} series_{m.lower()} must return Dict[str, np.ndarray]")
            for name, values in got.items():
                self._put_series(m, name, values)
            missing = [s for s in REQUIRED_SERIES.get(m, ()) if s not in got]
            if missing:
                raise ContractError(f"{m} series_{m.lower()} did not provide {missing} (REQUIRED_SERIES)")

    def _pre_bar(self, bar: BarView) -> None:
        """Phase A of bar t for the series that read the slot tables as of t-1 (edge E-6)."""
        ctx = self.ctx
        for m in PRE_BAR_ORDER:
            if not self._active(_first_step(m)):
                continue
            f = self.reg.fn(m, f"pre_bar_{m.lower()}")
            if f is None:
                continue
            self._log(bar.i, "A", m, f"pre_bar_{m.lower()}")
            vals = f(ctx, self.es, bar) or {}
            for name, v in vals.items():
                if name not in ctx.series:
                    self._put_series(m, name, np.full(ctx.n, NaN))
                elif ctx.seriesOwner[name] != m:
                    raise ContractError(f"series {name!r} has two owners ({ctx.seriesOwner[name]}, {m})")
                ctx.series[name][bar.i] = v

    # ---- Phase B: one confirmed engine bar (ARCH §4.2), one call site per module ----------------------------------------
    def _engine_bar(self, bar: BarView, bo: BarOutputs) -> None:
        # E0  units; dq states; warm-up; integrity ring
        bo.m02 = self._call("E0", "M02", "step_m02", M02Out, bar, bo)
        bo.m01 = self._call("E0", "M01", "step_m01", M01Out, bar, bo)
        # E1  new-period flags; q_k; sessions finalise; D/W/M levels; event state
        bo.m13 = self._call("E1", "M13", "step_m13", M13Out, bar, bo)
        bo.m12 = self._call("E1", "M12", "step_m12", M12Out, bar, bo)
        bo.m14 = self._call("E1", "M14", "step_m14", M14Out, bar, bo)
        # E2  probe resolution, blocks, OE50 shifts + PAV, gate (M21 resolve; edge E-1)
        bo.m21r = self._call("E2", "M21", "resolve_m21", M21ResolveOut, bar, bo)
        # E3  HOLE segment break, then the lifecycle on the pool as of t-1 (edge E-5)
        bo.m06 = self._call("E3", "M06", "step_m06", M06Out, bar, bo)
        # E4  pivots, close-rule events, protH/protL, range box, EQ marks
        bo.m03 = self._call("E4", "M03", "step_m03", M03Out, bar, bo)
        # E5  FVG detect, void merge, mitigation crop, FVG -> iFVG; candidates for M04
        bo.m07 = self._call("E5", "M07", "step_m07", M07Out, bar, bo)
        # E6  inserts, merge, arrival guards, re-entry, parking, ejection, budget trim
        bo.m04 = self._call("E6", "M04", "step_m04", M04Out, bar, bo)
        # E7  regions
        bo.m05 = self._call("E7", "M05", "step_m05", M05Out, bar, bo)
        # E8  ER hysteresis; TR slots, Hys-B, shock, tercile; volume trust; (auction: excluded)
        bo.m08 = self._call("E8", "M08", "step_m08", M08Out, bar, bo)
        bo.m09 = self._call("E8", "M09", "step_m09", M09Out, bar, bo)
        bo.m10 = self._call("E8", "M10", "step_m10", M10Out, bar, bo)
        bo.m11 = self._excluded("E8", "M11", bar)
        # E9  regime label; (feature registry snapshot: excluded)
        bo.m16 = self._call("E9", "M16", "step_m16", M16Out, bar, bo)
        bo.m15 = self._excluded("E9", "M15", bar)
        # E10 ranking, challenger, leading side, Approaching, DS ring, ETA50
        bo.m17 = self._call("E10", "M17", "step_m17", M17Out, bar, bo)
        # E11 structure state, A_c; (setup tags: excluded)
        bo.m18 = self._call("E11", "M18", "step_m18", M18Out, bar, bo)
        bo.m19 = self._excluded("E11", "M19", bar)
        # E12 cone, coverage, FQS, EM_H
        bo.m20 = self._call("E12", "M20", "step_m20", M20Out, bar, bo)
        # E13 risk (R-106: removed from the engine; None unless scenario LEGACY_KEY)
        bo.m22 = self._call("E13", "M22", "step_m22", M22Out, bar, bo)
        # E14 signal machine and O7 ledger (as E13)
        bo.m23 = self._call("E14", "M23", "step_m23", M23Out, bar, bo)
        # E15 probe issue (M21 issue)
        bo.m21i = self._call("E15", "M21", "issue_m21", M21IssueOut, bar, bo)
        # E16 alerts; then V4: marker and outcome-tag label pools at the event bar (ARCH §3.2 exception)
        bo.m24 = self._call("E16", "M24", "step_m24", M24Out, bar, bo)
        self._call("E16", "M25", "events_m25", type(None), bar, bo)
        # E17 debug log ring and invariant counters
        bo.m26 = self._call("E17", "M26", "step_m26", M26Out, bar, bo)

    # ---- live section (ARCH §4.3 V5) ----------------------------------------------------------------------------------
    def _live(self, bar: BarView) -> None:
        f = self.reg.fn("M06", "live_m06", required=True)
        self._log(bar.i, "live", "M06", "live_m06")
        live = f(self.ctx, self.es, bar)
        if not isinstance(live, M06Live):
            raise ContractError(f"M06 live_m06 returned {type(live).__name__}; ARCH contract: M06Live")
        g = self.reg.fn("M24", "live_m24", required=True)
        self._log(bar.i, "live", "M24", "live_m24")
        for a in g(self.ctx, self.es, bar, live) or []:
            self._add_alert(a, bar.i)

    # ---- Phase C (ARCH §4.3) ------------------------------------------------------------------------------------------
    def _phase_c(self, bar: BarView, bo: BarOutputs) -> None:
        if bar.isLastConfirmedHistory or (bar.isLast and bar.confirmed):
            f = self.reg.fn("M25", "v1_m25")
            self._log(bar.i, "V1", "M25", "v1_m25")
            f(self.ctx, self.es, bar, bo)
        if bar.isLast:
            f = self.reg.fn("M25", "v23_m25")
            self._log(bar.i, "V2-V3", "M25", "v23_m25")
            f(self.ctx, self.es, bar, bo)

    # ---- outputs ------------------------------------------------------------------------------------------------------
    def _add_alert(self, a: AlertEvent, i: int) -> None:
        if not isinstance(a, AlertEvent):
            raise ContractError(f"alerts must be AlertEvent, got {type(a).__name__}")
        self.alerts.append({"type": a.type, "id": a.id, "title": a.title, "message": a.message, "freq": a.freq,
                            "bar": i, "classes": list(a.classes), "keys": [list(k) if isinstance(k, tuple) else k
                                                                           for k in a.keys],
                            "prices": [list(p) for p in a.prices]})

    def _record(self, bar: BarView, bo: BarOutputs, ran: bool) -> None:
        for f in self.fields:
            if f.kind == SERIES:
                v = f.get(self.ctx, self.es, bar, bo)
            elif f.kind == ENGINE:
                v = int(ran)
            elif ran:
                v = f.default if (f.step in LEGACY_STEPS and not self.legacy) else f.get(self.ctx, self.es, bar, bo)
                if type(v) is tuple and f.name in PARITY_FIELDS:      # one object per distinct member and per run of
                    last = self._last.get(f.name)                   # equal sets: the lists stay small in memory
                    v = last if v == last else tuple(self._members.setdefault(x, x) for x in v)
                if f.kind == PERSIST:
                    self._last[f.name] = v
            elif f.off is not None and bar.confirmed:           # R-162 (b)
                v = f.off(bar)
            else:
                v = self._last[f.name] if f.kind == PERSIST else f.default
            self.rec[f.name].append(v)

    # ---- the bar loop -------------------------------------------------------------------------------------------------
    def run(self) -> Dict[str, Any]:
        ctx = self.ctx
        self.init_states()
        self.phase_a_series()
        if "dataOK" not in ctx.series:
            raise ContractError("no Phase A series 'dataOK' (owner M01)")
        full = self.upto is None
        after = ctx.series.get("afterStart")
        if after is None:
            after = np.ones(ctx.n, dtype=bool)
        for i in range(ctx.n):
            bar = BarView(ctx, i)
            self._pre_bar(bar)
            bo = BarOutputs(i=i)
            ran = bool(bar.confirmed) and bool(ctx.series["dataOK"][i]) and bool(after[i])   # R-78: time >= start
            if ran:
                self.engine_bars += 1
                self._engine_bar(bar, bo)
                if bo.m24 is not None:
                    for a in bo.m24.alerts:
                        self._add_alert(a, i)
            elif full and not bar.confirmed and ctx.inputs.provSweep:
                self._live(bar)
            if full:
                self._phase_c(bar, bo)
            self._record(bar, bo, ran)
        drawings: Dict[str, Any] = {"lines": [], "boxes": [], "labels": [], "polylines": []}
        if full:
            d = self.reg.fn("M25", "drawings_m25")(ctx, self.es)
            if not isinstance(d, Drawings):
                raise ContractError(f"M25 drawings_m25 returned {type(d).__name__}; ARCH contract: Drawings")
            drawings = {"lines": d.lines, "boxes": d.boxes, "labels": d.labels, "polylines": d.polylines}
            g = self.reg.fn("M26", "audit_m26", required=False)     # end-of-run X-PATH / X-CAPS audit (ECR-V3)
            if g is not None:
                self._log(ctx.n - 1, "end", "M26", "audit_m26")
                self.audit = dict(g(ctx, self.es))
        plots = {f.title: self.rec[f.name] for f in plot_fields(self.fields)}
        return {"plots": plots, "alerts": self.alerts, "drawings": drawings, "records": self.rec,
                "meta": self.meta()}

    def meta(self) -> Dict[str, Any]:
        ctx = self.ctx
        h = ctx.providers.get("_history")
        return {"sutr_version": SUTR_VERSION, "tf": ctx.tf, "tfSec": ctx.tfSec, "symbol": ctx.sym.tickerid,
                "mode": Mode(ctx.mode).name, "H": ctx.H, "hNote": ctx.hNote, "hc": asdict(ctx.hc),
                "inputs": asdict(ctx.inputs), "n": ctx.n, "engineBars": self.engine_bars, "upto": self.upto,
                "skip": int(h["skip"]) if h else 0, "firstTime": int(ctx.time[0]),
                "legacyM22M23": self.legacy, "hold": str((ctx.scenario or {}).get("m17_hold", "r142")),
                "dsCount": str((ctx.scenario or {}).get("m17_ds_count", "tv9_fix")),   # R-94 C1 count mode
                "excluded": {m: p.excluded for m, p in PROVIDERS.items() if p.excluded},
                "seriesOwner": dict(ctx.seriesOwner), "audit": self.audit}


# =====================================================================================================================
# 5. Entry points
# =====================================================================================================================


def run(candles: Any, scenario: Optional[Dict[str, Any]] = None, confirmed: Union[bool, Sequence[bool]] = True, *,
        inputs: Union[None, Inputs, Dict[str, Any]] = None, providers: Optional[Dict[str, Any]] = None,
        ref_dir: Optional[str] = None, upto: Optional[str] = None, trace: Optional[list] = None,
        skip: Optional[int] = None) -> Dict[str, Any]:
    """Run SUT-R over `candles` (VALIDATION_PLAN §1.1; run_python_ref.py interface).

    inputs     Inputs, or a dict of overrides by field name or ARCH §17.5 title (also read from scenario['inputs']).
    providers  {file stem: module-like object} to replace provider files (tests, partial assemblies).
    ref_dir    directory to load provider files from (default: this directory).
    upto       run Phase B only up to this engine step ('E0'..'E17'); Phase C, the live section and drawings are
               skipped and the record holds only fields produced at or before that step (meta['upto'] says so).
    trace      a list to receive (bar, step, module, function) for every call (call-order tests).
    skip       ECR-1 later start s (default scenario['skip'], else 0): the run starts at candle s as if it were the
               chart's first bar; only the request.security series (M13) see candles [0, s) (build_context). Output
               bar j is candle s + j; meta['skip'] and meta['firstTime'] say so.
    """
    ov = dict((scenario or {}).get("inputs") or {})
    if isinstance(inputs, dict):
        ov.update(inputs)
    inp = inputs if isinstance(inputs, Inputs) else (ov or None)
    ctx = build_context(candles, scenario, confirmed, inp, Registry(ref_dir, providers), skip=skip)
    eng = Engine(ctx, upto=upto, trace=trace is not None)
    out = eng.run()
    if trace is not None:
        trace.extend(eng.trace or [])
    return out


def run_df(df: Any, symbol: str, tf: str, **kw: Any) -> Dict[str, Any]:
    """Convenience for apexdata / refcommon.load DataFrames: run(df, {'symbol': symbol, 'tf': tf}, **kw)."""
    sc = dict(kw.pop("scenario", None) or {})
    sc.setdefault("symbol", symbol)
    sc.setdefault("tf", tf)
    return run(df, sc, **kw)


def record_table() -> List[Dict[str, str]]:
    """The record fields as rows (name, title, kind, step, source), for README and tests."""
    return [{"name": f.name, "title": f.title, "kind": f.kind, "step": f.step, "src": f.src} for f in RECORD_FIELDS]


if __name__ == "__main__":  # pragma: no cover
    for p in PROVIDERS.values():
        print(p.module, MODULE_NAMES[p.module], "->", p.file, "|", p.owner, "|", p.excluded or "")
        for f in p.fns:
            print("   ", f.signature, "" if f.required else "[optional]", "" if f.engine else "[read API]",
                  f"[in {f.file}]" if f.file else "")
