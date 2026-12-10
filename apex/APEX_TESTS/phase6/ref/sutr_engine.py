"""sutr_engine: the SUT-R bar loop (VALIDATION_PLAN §1.1), in the execution order of ARCH §4.

SUT-R is the independent Python implementation of ARCH §3-§14. This file owns only the schedule: Phase A (global
series, every bar, ARCH §4.1), Phase B (the confirmed-bar engine E0-E17, ARCH §4.2, run when
`barstate.isconfirmed and dataOK`), the live section (the opt-in provisional sweep, ARCH §4.3 V5) and Phase C (V1 at
the last confirmed bar, V2-V3 on the last bar, ARCH §4.3). Every module is called at exactly one named call site and
is provided by one file of this directory (PROVIDERS below; README.md "Module map"). The engine computes nothing a
module owns: it moves values between call sites, checks the declared types, and writes the per-bar record whose
fields are named after the data-window plots of ARCH §13.6 and the probe fields of VALIDATION_PLAN §1.3.

A module whose provider file or function does not exist yet raises NotImplementedError naming the module, the file
and the function signature. This is test scaffolding, filled by the module writers and the integrator; it never
returns fake values.

INDEPENDENCE (VALIDATION_PLAN §1.1): written from ARCH and the mathematics only; never from apex/APEX_ULTIMATE.pine,
apex/APEX_TESTS/phase5/snapshots/ or indicators/dol_engine.pine. Provider files may import or adapt the Phase 5
Python references in apex/APEX_TESTS/phase5/ref/ (also written from ARCH).

Interface (apex/validation/stress/run_python_ref.py):
    run(candles, scenario=None, confirmed=True) -> {"plots", "alerts", "drawings", "records", "meta"}
`candles` is the harness's list of dicts (open, high, low, close, volume, openTime, closeTime) or a DataFrame with
columns time, open, high, low, close[, volume] (apexdata / refcommon.load). `confirmed` is True (all bars confirmed),
False (the last bar is a partial real-time bar) or one flag per bar.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from sutr_types import (  # noqa: E402
    MODULE_NAMES, NaN, RHO_TPL, AlertEvent, BarOutputs, BarView, Drawings, EngineState, Excluded, Inputs, M01Out,
    M02Out, M03Out, M04Out, M04State, M05Out, M06Live, M06Out, M06State, M07Out, M07State, M08Out, M09Out, M10Out,
    M12Out, M13Out, M14Out, M16Out, M17Out, M17State, M18Out, M20Out, M21IssueOut, M21ResolveOut, M22Out, M23Out,
    M23State, M24Out, M26Out, Mode, RunContext, default_template, derive_constants, resolve_horizon, rho_key,
    symbol_info_of, tf_seconds)

SUTR_VERSION = "0.1-scaffold"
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
    Provider("M12", "sutr_sessions.py", INTEG, P5 + " S6 sessions reference (E8; not yet written)", (
        _series("m12", required=False),
        _init("m12"),
        _step("m12", "M12Out", "E1: session trackers finalise at the containing bar; slots; scheduled breaks"))),
    Provider("M14", "sutr_sessions.py", INTEG, P5 + " S6 sessions reference (E8; not yet written)", (
        _init("m14"),
        _step("m14", "M14Out", "E1: event state for t, the entry bar(s) and (t, t + H]"))),
    Provider("M21", "sutr_calibration.py", INTEG, P5 + " S12 calibration reference (probe brute force; not yet written)", (
        _series("m21", doc="Phase A: hiH = ta.highest(high, H), loH = ta.lowest(low, H)"),
        _init("m21"),
        Fn("resolve_m21", f"resolve_m21{STEP_SIG} -> M21ResolveOut", doc="E2"),
        Fn("issue_m21", f"issue_m21{STEP_SIG} -> M21IssueOut", doc="E15"),
        Fn("f_shift", "f_shift(es: EngineState, outcome: int, b: int) -> float", engine=False,
           doc="read API (edge E-1): OE50 shift of bucket b after PAV, as of the resolutions applied at E2"),
        Fn("f_isK4", "f_isK4(es: EngineState, outcome: int) -> bool", engine=False, doc="read API: gate ON"),
        Fn("k4_half", "k4_half(es: EngineState, outcome: int, b: int) -> float", engine=False,
           doc="read API: K4 interval half-width max(5 pp, 1.96 sqrt(deff p (1-p) / n_b))"),
        Fn("f_pPrior", "f_pPrior(ctx: RunContext, d: float, lvr: float, H: int) -> Tuple[float, int]", engine=False,
           file="sutr_ranking.py", owner="module writer (ranking)",
           doc="read API (ARCH §3.1 row 21): the K3 prior and its PriorCell (ARCH §8.2: RESEARCH curve or p0); "
               "provided by sutr_ranking.py, its first caller (M17 at E10), adapting the S10 prior reference"))),
    Provider("M06", "sutr_lifecycle.py", W_LIFE, "none (S8 has no Phase 5 reference; from ARCH §6.2 and DOL §5)", (
        _init("m06", "M06State"),
        _step("m06", "M06Out", "E3: HOLE segment break first, then the lifecycle on lqPool and lqWatch as of t-1"),
        Fn("live_m06", "live_m06(ctx: RunContext, es: EngineState, bar: BarView) -> M06Live", required=False,
           doc="unconfirmed bars only, when the provisional-sweep input is on; never writes state"))),
    Provider("M03", "sutr_structure.py", INTEG, P5 + " S5 structure reference (E7 pivots; not yet written)", (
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
    Provider("M08", "sutr_structure.py", INTEG, P5 + " S5 structure reference (E7 pivots; not yet written)", (
        _series("m08", required=False, doc="Phase A: ER20 inputs"),
        _init("m08", required=False),
        _step("m08", "M08Out", "E8: ER hysteresis (descriptive, weight 0)"))),
    Provider("M09", "sutr_volatility.py", INTEG, P5 + " S9 volatility reference (E4/E1; not yet written)", (
        _series("m09", required=False, doc="Phase A series that do not read the slot tables"),
        Fn("pre_bar_m09", f"pre_bar_m09{PRE_BAR_SIG}", required=False,
           doc="Phase A of bar t reading the slot tables as of t-1 (edge E-6): pct_ds, its RMA14, percentrank"),
        _init("m09"),
        _step("m09", "M09Out", "E8: TR slot update; Hys-B; shock clock; tercile"))),
    Provider("M10", "sutr_volatility.py", INTEG, P5 + " S9 volatility reference (E4/E1; not yet written)", (
        _series("m10", required=False),
        Fn("pre_bar_m10", f"pre_bar_m10{PRE_BAR_SIG}", required=False, doc="Phase A RVOL from the t-1 table (E-6)"),
        _init("m10"),
        _step("m10", "M10Out", "E8: volume trust and slot table"))),
    Provider("M11", "-", "-", "-", (), excluded="OPTIONAL-OFF auction context; no consumer in the parity contract"),
    Provider("M16", "sutr_volatility.py", INTEG, P5 + " S9 volatility reference (E4/E1; not yet written)", (
        _init("m16", required=False),
        _step("m16", "M16Out", "E9: regime label"))),
    Provider("M15", "-", "-", "-", (), excluded="feature-registry snapshot feeds only M25 tables and M26"),
    Provider("M17", "sutr_ranking.py", W_RANK, P5 + "ref_s10_prior.py (f_p0, eta_research, f_pPrior, f_eta, eta50, "
             "race_triple, count_le, ds_round)", (
        _init("m17", "M17State"),
        _step("m17", "M17Out", "E10: d, pPrior, ranks, challenger, leading side, Approaching, DS ring, ETA50"))),
    Provider("M18", "sutr_structure.py", INTEG, P5 + " S5 structure reference (E7 pivots; not yet written)", (
        _step("m18", "M18Out", "E11: structure state; A_c"),)),
    Provider("M19", "-", "-", "-", (), excluded="setup tags are display only; their M25 labels are outside the parity set"),
    Provider("M20", "sutr_forecast.py", INTEG, P5 + " S9/S11 cone references (E4/E1; not yet written)", (
        _init("m20"),
        _step("m20", "M20Out", "E12: cone ring appends, k = H mirror, coverage, FQS, EM_H"))),
    Provider("M22", "sutr_risk.py", INTEG, P5 + " S13 risk reference (E12 costs; not yet written)", (
        _init("m22", required=False),
        _step("m22", "M22Out", "E13: stop per side, costs, CRR, CRR', CMR, RR, BE, drag, tradeState"),
        Fn("f_crrP", "f_crrP(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs, side: int, S: float) "
                     "-> float", engine=False,
           doc="read API (M23 placebo permission, ARCH §12.8, MATH F-65; README AI-S9): CRR' of this bar's cost "
               "with R unit S on `side` (CRR'_fix under fixed-contract sizing), the value §11.3 compares with "
               "0.05"))),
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
        _step("m26", "M26Out", "E17: log ring; invariant counters"))),
)}

#: modules written by the four module writers of this preparation run (sutr_ranking.py also provides M21.f_pPrior)
MODULE_WRITER_FILES = {"sutr_liquidity.py": ("M04", "M05", "M07"), "sutr_lifecycle.py": ("M06",),
                       "sutr_ranking.py": ("M17",), "sutr_signal.py": ("M23", "M24")}

#: Phase A whole-run series, in ARCH §3.2 topological order of their owners
SERIES_ORDER = ("M02", "M01", "M13", "M12", "M03", "M08", "M09", "M10", "M21")
#: series names the engine itself, the record or another module relies on (ContractError if a provider omits one)
REQUIRED_SERIES = {"M02": ("tr", "atr14", "atr100", "atr200", "atrE", "lvr", "uBl"),
                   "M01": ("dataOK", "warm", "gapBar", "holeBar"),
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
    ENGINE = written by the engine itself. step = the engine step that produces it ('A' for Phase A)."""
    name: str
    title: str
    kind: str
    step: str
    get: Callable[[RunContext, EngineState, BarView, BarOutputs], Any]
    default: Any = NaN
    plot: bool = True
    src: str = ""


def _px(liq: Any, attr: str = "price") -> float:
    return NaN if liq is None else float(getattr(liq, attr))


def _key(liq: Any, j: int) -> float:
    return NaN if liq is None else float(liq.key()[j])


def _opt(x: Any) -> float:
    return NaN if x is None else float(x)


def _reach(p: float, bo: BarOutputs) -> float:
    return p if (bo.m21r is not None and bo.m21r.k4On) else NaN


DW = "ARCH §13.6"
PR = "VALIDATION_PLAN §1.3 probe (title provisional, AI-R6)"
RECORD_FIELDS: Tuple[RecField, ...] = (
    # ---- the 18 data-window plots of ARCH §13.6, in table order, exact titles --------------------------------------
    RecField("sgState", "APEX state −1/0/+1 [L4]", PERSIST, "E14", lambda c, e, b, o: o.m23.sgState, 0, src=DW + " 1"),
    RecField("markEvt", "APEX marker event −1/0/+1 [L4]", EVENT, "E14", lambda c, e, b, o: o.m23.markEvt, 0,
             src=DW + " 2"),
    RecField("tgtUp", "Target ▲ price [L1]", PERSIST, "E10", lambda c, e, b, o: _px(o.m17.bestUp), src=DW + " 3"),
    RecField("tgtDn", "Target ▼ price [L1]", PERSIST, "E10", lambda c, e, b, o: _px(o.m17.bestDn), src=DW + " 4"),
    RecField("dUp", "Dist ▲ ATR [L2]", PERSIST, "E10", lambda c, e, b, o: o.m17.dAtrUp, src=DW + " 5"),
    RecField("dDn", "Dist ▼ ATR [L2]", PERSIST, "E10", lambda c, e, b, o: o.m17.dAtrDn, src=DW + " 6"),
    RecField("dsUp", "Draw Score ▲ [K2·L4]", PERSIST, "E10", lambda c, e, b, o: _opt(o.m17.dsUp), src=DW + " 7"),
    RecField("dsDn", "Draw Score ▼ [K2·L4]", PERSIST, "E10", lambda c, e, b, o: _opt(o.m17.dsDn), src=DW + " 8"),
    RecField("reachUp", "Reach ▲ H [K4·L4, na until calibrated]", PERSIST, "E10",
             lambda c, e, b, o: _reach(o.m17.pDispUp, o), src=DW + " 9"),
    RecField("reachDn", "Reach ▼ H [K4·L4, na until calibrated]", PERSIST, "E10",
             lambda c, e, b, o: _reach(o.m17.pDispDn, o), src=DW + " 10"),
    RecField("stop", "Stop price [L3]", PERSIST, "E14", lambda c, e, b, o: o.m23.stopShown, src=DW + " 11 (AI-R1)"),
    RecField("crrP", "CRR′ [L2]", PERSIST, "E14", lambda c, e, b, o: o.m23.crrPShown, src=DW + " 12 (AI-R1)"),
    RecField("rangeQ10", "Range q10 at H [L2]", PERSIST, "E12", lambda c, e, b, o: o.m20.rangeQ10, src=DW + " 13"),
    RecField("rangeQ90", "Range q90 at H [L2]", PERSIST, "E12", lambda c, e, b, o: o.m20.rangeQ90, src=DW + " 14"),
    RecField("covHat", "Range coverage [R]", PERSIST, "E12", lambda c, e, b, o: o.m20.covHat, src=DW + " 15"),
    RecField("volPct", "Vol percentile [L2]", PERSIST, "E8", lambda c, e, b, o: o.m09.pct, src=DW + " 16 (AI-R7)"),
    RecField("reasonCode", "Reason code N [—]", PERSIST, "E14", lambda c, e, b, o: _opt(o.m23.reasonCode),
             src=DW + " 17 (AI-R4)"),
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
    RecField("vState", "_p Hys-B", PERSIST, "E8", lambda c, e, b, o: int(o.m09.vState), 0, src=PR),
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
    RecField("engine", "", ENGINE, "A", lambda c, e, b, o: NaN, 0, plot=False, src="confirmed and dataOK"),
    RecField("dataOK", "", SERIES, "A", lambda c, e, b, o: int(bool(b.s("dataOK"))), plot=False, src="ARCH §4.2 E0"),
    RecField("warm", "", SERIES, "A", lambda c, e, b, o: int(bool(b.s("warm"))), plot=False, src="ARCH §4.2 E0"),
    RecField("leadSide", "", PERSIST, "E10", lambda c, e, b, o: o.m17.leadSide, 0, plot=False, src="ARCH §8.4"),
    RecField("pDispUp", "", PERSIST, "E10", lambda c, e, b, o: o.m17.pDispUp, plot=False, src="ARCH §10.3"),
    RecField("pDispDn", "", PERSIST, "E10", lambda c, e, b, o: o.m17.pDispDn, plot=False, src="ARCH §10.3"),
    RecField("tradeStateUp", "", PERSIST, "E13", lambda c, e, b, o: int(o.m22.plan[1].tradeState), 0, plot=False,
             src="ARCH §11.3"),
    RecField("tradeStateDn", "", PERSIST, "E13", lambda c, e, b, o: int(o.m22.plan[-1].tradeState), 0, plot=False,
             src="ARCH §11.3"),
)
RECORD_BY_NAME = {f.name: f for f in RECORD_FIELDS}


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


def _lower_loader(scenario: Dict[str, Any]) -> Callable[[str], Optional[List[Dict[str, Any]]]]:
    import json
    entries = {str(e.get("tf")): e for e in (scenario.get("lower") or [])}
    base = scenario.get("data_dir") or STRESS_OUT
    cache: Dict[str, Optional[List[Dict[str, Any]]]] = {}

    def load(tf: str) -> Optional[List[Dict[str, Any]]]:
        if tf in cache:
            return cache[tf]
        e = entries.get(str(tf))
        rows = None
        if e is not None:
            path = e["json"] if os.path.isabs(e["json"]) else os.path.join(base, e["json"])
            if os.path.isfile(path):
                with open(path) as f:
                    rows = json.load(f)
        cache[tf] = rows
        return rows

    return load


def build_context(candles: Any, scenario: Optional[Dict[str, Any]] = None, confirmed: Union[bool, Sequence[bool]] = True,
                  inputs: Union[None, Inputs, Dict[str, Any]] = None, registry: Optional[Registry] = None) -> RunContext:
    sc = dict(scenario or {})
    a = _arrays(candles)
    n = len(a["time"])
    if n == 0:
        raise ValueError("no bars")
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
    tpl = default_template(sym, tf_sec) if inp.sessTemplate == "Auto" else rho_key(
        {"CME": "CME", "FX": "FX", "crypto": "CRYPTO", "equity": "EQUITY"}[inp.sessTemplate], tf_sec)
    hc = derive_constants(H, tf_sec, RHO_TPL[tpl], inp.wCal)
    ct = a["closeTime"] if a["closeTime"] is not None else a["time"] + tf_ms
    reg = registry or Registry()
    ctx = RunContext(n=n, tf=tf, tfSec=tf_sec, tfMs=tf_ms, sym=sym, inputs=inp, mode=int(Mode[inp.mode]), H=H,
                     hNote=note, hc=hc, time=a["time"], closeTime=np.asarray(ct, dtype=np.int64), open=a["open"],
                     high=a["high"], low=a["low"], close=a["close"], volume=a["volume"], confirmed=conf, scenario=sc,
                     lower=_lower_loader(sc), providers={"_registry": reg})
    return ctx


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
        self.engine_bars = 0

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
            if not self._active(_first_step(m)):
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

    def phase_a_series(self) -> None:
        """ARCH §4.1: every history-dependent built-in at global scope; here as whole-run causal arrays."""
        for m in SERIES_ORDER:
            if not self._active(_first_step(m)):
                continue
            f = self.reg.fn(m, f"series_{m.lower()}")
            if f is None:
                continue
            got = f(self.ctx)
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
        # E13 risk
        bo.m22 = self._call("E13", "M22", "step_m22", M22Out, bar, bo)
        # E14 signal machine and O7 ledger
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
                                                                           for k in a.keys]})

    def _record(self, bar: BarView, bo: BarOutputs, ran: bool) -> None:
        for f in self.fields:
            if f.kind == SERIES:
                v = f.get(self.ctx, self.es, bar, bo)
            elif f.kind == ENGINE:
                v = int(ran)
            elif ran:
                v = f.get(self.ctx, self.es, bar, bo)
                if f.kind == PERSIST:
                    self._last[f.name] = v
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
        for i in range(ctx.n):
            bar = BarView(ctx, i)
            self._pre_bar(bar)
            bo = BarOutputs(i=i)
            ran = bool(bar.confirmed) and bool(ctx.series["dataOK"][i])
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
        plots = {f.title: self.rec[f.name] for f in self.fields if f.plot}
        return {"plots": plots, "alerts": self.alerts, "drawings": drawings, "records": self.rec,
                "meta": self.meta()}

    def meta(self) -> Dict[str, Any]:
        ctx = self.ctx
        return {"sutr_version": SUTR_VERSION, "tf": ctx.tf, "tfSec": ctx.tfSec, "symbol": ctx.sym.tickerid,
                "mode": Mode(ctx.mode).name, "H": ctx.H, "hNote": ctx.hNote, "hc": asdict(ctx.hc),
                "inputs": asdict(ctx.inputs), "n": ctx.n, "engineBars": self.engine_bars, "upto": self.upto,
                "excluded": {m: p.excluded for m, p in PROVIDERS.items() if p.excluded},
                "seriesOwner": dict(ctx.seriesOwner)}


# =====================================================================================================================
# 5. Entry points
# =====================================================================================================================


def run(candles: Any, scenario: Optional[Dict[str, Any]] = None, confirmed: Union[bool, Sequence[bool]] = True, *,
        inputs: Union[None, Inputs, Dict[str, Any]] = None, providers: Optional[Dict[str, Any]] = None,
        ref_dir: Optional[str] = None, upto: Optional[str] = None, trace: Optional[list] = None) -> Dict[str, Any]:
    """Run SUT-R over `candles` (VALIDATION_PLAN §1.1; run_python_ref.py interface).

    inputs     Inputs, or a dict of overrides by field name or ARCH §17.5 title (also read from scenario['inputs']).
    providers  {file stem: module-like object} to replace provider files (tests, partial assemblies).
    ref_dir    directory to load provider files from (default: this directory).
    upto       run Phase B only up to this engine step ('E0'..'E17'); Phase C, the live section and drawings are
               skipped and the record holds only fields produced at or before that step (meta['upto'] says so).
    trace      a list to receive (bar, step, module, function) for every call (call-order tests).
    """
    ov = dict((scenario or {}).get("inputs") or {})
    if isinstance(inputs, dict):
        ov.update(inputs)
    inp = inputs if isinstance(inputs, Inputs) else (ov or None)
    ctx = build_context(candles, scenario, confirmed, inp, Registry(ref_dir, providers))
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
