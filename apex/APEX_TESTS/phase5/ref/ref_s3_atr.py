#!/usr/bin/env python3
"""ref_s3_atr: the independent Python reference for BUILD_PLAN step S3 (M02 units; the M01 flags S3 reports).

What the S3 card compares (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md, S3 "Acceptance"):
  * behavioural, parity: the `atr14`, `atr100` and `lvr` debug plots match "a Python RMA reference built on
    apexdata.py (relative error <= 1e-9 after 100 bars)"  -> columns atr14, atr100, lvr;
  * "GAP flags on the CME roll days listed by E5 R10.2 are reported"  -> column gapBar + roll_report().
The reload-dependence prefix test (T6) and the PineTS ms/bar baseline are harness runs, not references.
Everything else here is the rest of M02 and the reload-free part of M01 that S3 exports (ARCH names), so that
Phase 6 can assemble SUT-R from it (VALIDATION_PLAN §1.1); those columns are informational for S3.

Rulings 2026-12-06 (ARCH §20.2; applied the same day): R-53 atrE = A while ATR200 is na (default `atrE_rule`
"fallback"; the pre-ruling na-until-bar-199 reading is kept as "strict"); R-25 HOLE is the gap net of the template's
scheduled breaks > 4 h, and the no-template branch (every > 4 h gap) is what S3 built (documentation only; no HOLE
column here, see "Not computed here").

Sources (formulas are written from these only; INDEPENDENCE: never from apex/APEX_ULTIMATE.pine, its
snapshots or indicators/dol_engine.pine):
  ARCH = apex/APEX_ARCHITECTURE.md: §3.1 rows 01-02, §4.1 (global-scope ta.* calls), §4.2 E0 (dataOK, warm),
         §6.3 (data-quality states), §7.2 (L2 type of ATR/lvr), red-team RT_pine P-15/P-20 (integInH = GAP or HOLE;
         dataOK without the warm-up); §20.2 design rulings R-25 (HOLE) and R-53 (atrE).
  REG  = apex/APEX_FEATURE_REGISTRY.md NRM-04 (atrE) and DQ-02 (HOLE).
  MATH = apex/APEX_MATHEMATICS.md: §0.1 (tau), §0.3 (na, zero and sign rules), F-01 TR, F-02 ATR family,
         F-03 lvr and u, F-05 asset class and TF group, F-06 integrity flags, F-07 warm-up thresholds, §0.2 TV.
  E5   = apex/research/experiments/E5_statslib.md R10.2 (roll bars) and DATA_CATALOG §5.5 (the same switches).
  Pine semantics: refcommon.py (tr, rma, atr, cmp9, pine_max; each cites the docs mirror) and the docs mirror
  /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/:
    TYPE = jabez4jc_pinescriptv6/language/type_system.md  line 414 (comparison operators round float operands to
           nine fractional digits), 431 (a bool is never na: an unavailable bool is false), 931/942 (math.max
           returns na if at least one argument is na);
    REF  = mmmy_pine-script-doc-v6/pine-script-reference/Functions.md  ta.atr 13460, ta.rma 14893, ta.tr 15344,
           math.log 6373 (defined for number > 0; the result for <= 0 is DOCS-SILENT), timeframe.in_seconds 16858
           (a month counts 2628003 s);
    METH = mmmy_pine-script-doc-v6/pine-script-docs/language/methods.md line 466 (a float division by 0 gives na);
    VAR  = mmmy_pine-script-doc-v6/pine-script-reference/Variables.md 3021 (`time` = bar open, ms UTC).

Formulas (bar t, Pine bar_index t of the run; every series causal):
  tr      = ta.tr(true)                                  F-01: bar 0 (no previous close) gives high - low
  atr14   = A  = ta.atr(14) = ta.rma(ta.tr(true), 14)    F-02: Wilder RMA, alpha 1/n, seeded by the SMA of the
  atr100  = Ā  = ta.rma(ta.tr(true), 100)                       first n values; first value at bar n - 1
  atr200       = ta.atr(200)                             F-02: for atrE only
  atrE         = na(atr200) ? atr14 : math.max(atr14, atr200)
                                                         F-02 (v2's geometry floor) as ruled by ARCH §20.2 R-53:
                                                         A while ATR200 is na (bars < 199), so atrE is first valid
                                                         on bar 13 with A (na on bars 0-12, where A is na)
  lvr     = ln(A / Ā)        if A > 0 and Ā > 0 else na  F-03; MATH §0.3: A <= 0 or na makes every ATR-unit
  uBl     = sqrt(A · Ā)      if A > 0 and Ā > 0 else na         quantity INVALID (na); "> 0" with the nine-digit
                                                                 operator rounding (TYPE 414)
  gapBar  = abs(open - close[1]) > 4 · A[1]              F-06 / ARCH §3.1 M01; strict ">", nine-digit rounding;
                                                         false where A[1] is na (bar 0..13) (TYPE 431)
  tau     = floor(time / tf_ms), tf_ms = timeframe.in_seconds() · 1000      MATH §0.1, ARCH principle 6
  warm    = bar_index >= 513                             F-07: the 500-bar percentile of A is valid from bar 513
  dataOK  = OHLC and time not na, A not na and A > 0     ARCH §4.2 E0 ("required inputs valid ... A computable";
                                                         no warm-up inside); MATH §0.3 + ARCH §6.3 (INVALID on a
                                                         required input -> BLOCKED)
  dtMin   = (time - time[1]) / 60000                     open-to-open minutes, a HOLE diagnostic (see below)

Not computed here, by design:
  HOLE / integInH: F-06 as ruled by ARCH §20.2 R-25: HOLE_t iff the gap [time_close_{t-1}, time_t), minus its
    overlap with the session template's scheduled breaks (daily halt, weekend; F-24, the calendar of M12/S6),
    exceeds 4 h (strict). Holidays and early closes are not predicted, so they are HOLEs. With no template every
    gap > 4 h is a HOLE (REG DQ-02): that no-template branch is M01's flag as built in S3, and S6 narrows it. On
    the data-lab files time_close_{t-1} = time_{t-1} + tf, so the no-template gap is dtMin - tf and the branch is
    dtMin - tf > 240 min (summary "time_gaps.bars_missing_interval_over_240min" counts those bars). This module
    exports dtMin and integ_in_h() (the window rule) but no HOLE column; the template branch is
    ref_s6_sessions.hole_flags (rule "template"; rule "dt" is the no-template branch).
  tickVal, assetClass, tfGroup are per-run constants (syminfo / timeframe), reported in the sidecar "constants"
    from the run_pinets.mjs symbol presets (PRESETS below mirrors them; the tests cross-check the harness).
  stdChart (chart.is_standard) is true for every harness run.

ARCH-vs-experiment differences (ARCH wins; listed for triage; numerically all agree within 1e-12 relative from
bar 100 on the data-lab files, see tests/test_ref_s3_atr.py::TestResearchCodeAgreement):
  E3 e3lib.true_range: bar 0 uses close[0] as the previous close (max(h-l, |h-c0|, |l-c0|) = h - l when c0 is
    inside the bar, i.e. on every data-lab bar); e3lib.rma seeds with nanmean(x[:n]) at index n - 1 and updates
    s + (x - s)/n (same value up to rounding); E3 also cuts windows at its own segments, Pine never resets.
  E4 e4lib.rma: an na source bar HOLDS the previous value (refcommon rma(na_bar="hold")); Pine/PineTS give na.
    Chart TR has no na, so no difference on chart data.
  E14 e14ref.atr: update (prev * (n - 1) + tr) / n, PineTS's atr.ts form; differs from alpha*tr + (1-alpha)*prev
    by rounding only.
  None of the experiments defines atrE, uBl, gapBar with A[1] or dataOK; those follow ARCH/MATH only.

DOCS-SILENT / ARCH-ambiguous choices (each a parameter, default first; see PARAMS):
  gap_compare  "tv9": the operator's nine-digit rounding (TYPE 414) | "raw": plain double compare (PineTS and
               the research code). The summary counts the bars where they differ ("tie-sensitive").
  dataok_require_positive  true: A > 0 is part of "A computable" (A <= 0 is INVALID, MATH §0.3) | false: A not
               na only. They differ only where A == 0 (BTC 1h 2012: bars 13-14).
  warm_bars    513 read as a 0-based bar_index threshold (MATH F-07 "valid from bar >= 513"; ARCH §4.2 E0 says
               "bar count >= 513"); a 1-based count would set the flag on bar 512, where percentrank(A, 500) is
               still na, so the 0-based reading is the only one consistent with F-07.
  atrE_rule    "fallback" (ARCH §20.2 R-53, MATH F-02, Rulings 2026-12-06): A while ATR200 is na, else
               math.max(A, ATR200) | "strict": the pre-ruling default, plain math.max (na until bar 199, MATH §0.3
               na rule) | "v2_nz": REG NRM-04's literal v2 form math.max(nz(A), nz(ATR200, nz(A))), equal to
               "fallback" except on bars 0-12, where it gives 0 instead of na (dataOK is false there).

PineTS 0.13.1 (the offline runtime of the gates) stores every float assigned to a series rounded to 10 decimals
(src/Context.class.ts `precision()`, applied by `set()` and by every ta.* return; read from the package source
map). For atr14/atr100 that is an absolute 5e-11, inside the 1e-9 * max(1, |x|) rule. For lvr = ln(A/Ā) it is a
RELATIVE error of 5e-11/A + 5e-11/Ā, which breaks the 1e-9 rule only when A is tiny: on BTC 1h 2012 (the first
8,000 bars, A down to 0.0017) about a third of the bars differ by up to 3e-8. Columns lvr_p10 and gapBar_p10
reproduce PineTS's storage rounding (Math.round half-up at 1e-10, skipped from |x|·1e10 >= 2^53, the same guard)
so that such a difference can be named as a PineTS divergence (VALIDATION_PLAN §1.2 class (c)) instead of a
writer defect. On NQ 1h, ES 5m and BTC 1h 2025-2026 lvr and lvr_p10 agree within 1e-10.

Library API (pure functions; numpy float64 in and out; na = NaN; bool arrays for flags):
  m02_series(high, low, close, params=None) -> dict   tr, atr14, atr100, atr200, atrE, lvr, uBl
  atr_e(a14, a200, rule="fallback")                    atrE (F-02, ARCH §20.2 R-53)
  lvr_of(a14, a100, compare="tv9"), u_of(a14, a100, compare="tv9")
  gap_bar(open_, close, atr14, mult=4.0, compare="tv9")
  integ_in_h(flags, H)          any flag in (t - H, t] (F-06), for SUT-R; not exported as a column
  tau(time_ms, tf_ms), tf_ms_of(tf), warm_flag(n, warm_bars), data_ok(...), dt_min(time_ms)
  pinets_p10(x)                 PineTS Context.precision(x, 10)
  asset_class(root, type_), tf_group(tf_seconds), tick_value(mintick, pointvalue), symbol_constants(symbol, tf)
  compute(df, tf_ms, params=None) -> DataFrame         one row per bar, the CSV columns below
  warmup_map(params=None) -> dict                      the sidecar's first compared bar per column
  roll_report(df, out, symbol) -> list of dict         E5 R10.2 roll and control bars in the selection
  summarize(df, out, ...) -> dict                      the run summary written next to the output
  roll_table(pinets_json, ref_csv) -> dict             the card's GAP report: roll bars, reference vs PineTS

CLI (writes <out>.csv.gz, <out>.meta.json via refcommon.write_outputs, and <out>.summary.json):
  $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/ref_s3_atr.py --data NQ_1h [--tf 60] [--symbol NQ]
        [--bars N | --last N] [--skip K] [--params '{"gap_compare": "raw"}'] [--out PATH.csv.gz] [--quiet]
  --data   data-lab id (NQ_1h), file name or path, as refcommon.load; --bars/--skip exactly as run_pinets.mjs
           (--bars is an END index into the file); --last N is a convenience for --skip rows-N (the summary and
           sidecar record the resulting --skip, which is what the PineTS run must use).
  --tf     chart timeframe as run_pinets.mjs takes it (60, 5, 1h, 5m, D, W, M); default from the data-lab id.
  --symbol run_pinets.mjs preset (NQ, ES, BTC, ...); default: the data-lab id prefix when it is a preset.
GAP report (the card's "GAP flags on the CME roll days ... are reported"):
  ... ref_s3_atr.py rolls --pinets RUN.json --ref REF.csv.gz [--gap-title "GAP flag [L3]"] [--atr-title "ATR14 [L2]"]
        [--report FILE.md]       exit 0 = every listed bar agrees, 1 = a flag differs, 2 = cannot compare
Output columns: time, tr, atr14, atr100, atr200, atrE, lvr, uBl, gapBar, tau, warm, dataOK, dtMin, lvr_p10,
gapBar_p10 (flags are 0/1). The sidecar's "warmup" map gives the first compared bar per column (100 for the
three gated columns, per the card).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402

__all__ = [
    "PARAMS", "PRESETS", "CME_ROLL_EVENTS", "COLUMNS", "WARMUP",
    "ATRE_RULES", "m02_series", "atr_e", "warmup_map", "lvr_of", "u_of", "gap_bar", "integ_in_h", "tau", "tf_ms_of",
    "warm_flag", "data_ok", "dt_min",
    "pinets_p10", "asset_class", "tf_group", "tick_value", "symbol_constants", "compute", "roll_report",
    "summarize", "roll_table", "rolls_main", "main",
]

# Every numeric constant, with its source. Overridable for triage only (the card fixes them).
PARAMS: Dict[str, Any] = {
    "atr_len": 14,             # A = ATR14, fixed length, no input (F-02; ARCH §17.5)
    "slow_len": 100,           # Ā = RMA(TR, 100) (F-02; row 8; E3 B.6)
    "floor_len": 200,          # ATR200 for atrE (F-02)
    "gap_mult": 4.0,           # GAP: abs(O - C[1]) > 4·A[1] (F-06; ARCH §3.1 M01; E4 §1.0)
    "warm_bars": 513,          # F-07: 500 + 14 - 1, 0-based bar_index
    "hole_minutes": 240,       # F-06 "> 4 h"; used only for the holeCand diagnostic counts
    "gap_compare": "tv9",      # DOCS-SILENT reading, see module docstring
    "dataok_require_positive": True,
    "atrE_rule": "fallback",   # ARCH §20.2 R-53 (A while ATR200 is na); "strict" = the pre-ruling default
}
ATRE_RULES = ("fallback", "strict", "v2_nz")
_ATRE_FORMULA = {
    "fallback": "na(atr200) ? atr14 : math.max(atr14, atr200) (F-02; ARCH §20.2 R-53)",
    "strict": "math.max(atr14, atr200) (F-02; pre-ruling reading, na until bar 199)",
    "v2_nz": "math.max(nz(atr14), nz(atr200, nz(atr14))) (REG NRM-04 literal v2 form; 0 on bars 0-12)",
}

COLUMNS = ["tr", "atr14", "atr100", "atr200", "atrE", "lvr", "uBl", "gapBar", "tau", "warm", "dataOK", "dtMin",
           "lvr_p10", "gapBar_p10"]
GATED = ["atr14", "atr100", "lvr"]          # the S3 card's parity columns
EXACT = ["gapBar", "tau", "warm", "dataOK", "gapBar_p10"]

# run_pinets.mjs SYMBOL_PRESETS (apex/validation/pine/run_pinets.mjs, `const fut(...)` and the BTC/EURUSD rows):
# only the fields M02 reads (syminfo.root, .type, .mintick, .pointvalue). tests/test_ref_s3_atr.py checks this
# table against the harness module itself (node), so a preset change cannot pass silently.
PRESETS: Dict[str, Dict[str, Any]] = {
    "NQ": {"root": "NQ", "type": "futures", "mintick": 0.25, "pointvalue": 20},
    "MNQ": {"root": "MNQ", "type": "futures", "mintick": 0.25, "pointvalue": 2},
    "ES": {"root": "ES", "type": "futures", "mintick": 0.25, "pointvalue": 50},
    "MES": {"root": "MES", "type": "futures", "mintick": 0.25, "pointvalue": 5},
    "YM": {"root": "YM", "type": "futures", "mintick": 1, "pointvalue": 5},
    "RTY": {"root": "RTY", "type": "futures", "mintick": 0.1, "pointvalue": 50},
    "GC": {"root": "GC", "type": "futures", "mintick": 0.1, "pointvalue": 100},
    "CL": {"root": "CL", "type": "futures", "mintick": 0.01, "pointvalue": 1000},
    "BTC": {"root": "BTCUSDT", "type": "crypto", "mintick": 0.01, "pointvalue": 1},
    "EURUSD": {"root": "EURUSD", "type": "forex", "mintick": 0.00001, "pointvalue": 1},
}

# E5 R10.2 (apex/research/experiments/E5_statslib.md, "R10.2 Data errors found") = DATA_CATALOG §5.5 switch bars.
# Times are bar opens, UTC. "gap_1h" is E5's quoted open minus previous close on the 1h files (E5 §1.3 for NQ,
# R10.2 for ES), kept so a test can confirm the data still has the switch where E5 saw it.
CME_ROLL_EVENTS: Dict[str, List[Dict[str, Any]]] = {
    "ES": [
        {"time": "2025-05-22T00:00:00Z", "kind": "roll", "gap_1h": 57.25,
         "note": "ES switches 3 weeks before the CME roll (E5 R10.2); thin back month until 2025-06-12"},
        {"time": "2025-06-08T22:00:00Z", "kind": "control", "gap_1h": 5.25,
         "note": "E5's original ES 'roll': an ordinary weekend gap (R10.2), kept as a control"},
        {"time": "2025-09-01T00:00:00Z", "kind": "roll", "gap_1h": None,
         "note": "Labor Day switch, thin until 2025-09-12 (R10.2)"},
        {"time": "2025-09-03T04:00:00Z", "kind": "interleaved", "gap_1h": -56.0,
         "note": "single interleaved front-month 1h bar: -56.00 into it, +53.50 out of it (R10.2)"},
        {"time": "2025-09-03T05:00:00Z", "kind": "interleaved-exit", "gap_1h": 53.5,
         "note": "the bar after the interleaved bar (R10.2)"},
        {"time": "2025-12-14T23:00:00Z", "kind": "roll", "gap_1h": 56.5, "note": "after the volume roll (R10.2)"},
        {"time": "2026-03-15T22:00:00Z", "kind": "roll", "gap_1h": 34.5, "note": "after the volume roll (R10.2)"},
    ],
    "NQ": [
        {"time": "2025-06-08T22:00:00Z", "kind": "roll", "gap_1h": 236.0, "note": "thin until 2025-06-12 (R10.2)"},
        {"time": "2025-09-01T00:00:00Z", "kind": "roll", "gap_1h": 247.25, "note": "Labor Day switch (R10.2)"},
        {"time": "2025-12-14T23:00:00Z", "kind": "roll", "gap_1h": 260.75, "note": "(E5 §1.3)"},
        {"time": "2026-03-15T22:00:00Z", "kind": "roll", "gap_1h": 164.75, "note": "(E5 §1.3)"},
    ],
}

_F_EQIDX = {"ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K"}      # MATH F-05
_F_ENERGY = {"CL", "MCL"}
_F_METALS = {"GC", "MGC", "SI"}
_MONTH_S = 2628003                                                   # REF 16893


# =====================================================================================================
# Pure functions
# =====================================================================================================
def _f(x: Any) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    if a.ndim != 1:
        raise ValueError("series must be 1-D")
    return a


def _params(params: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    p = dict(PARAMS)
    if params:
        unknown = set(params) - set(PARAMS)
        if unknown:
            raise ValueError(f"unknown params {sorted(unknown)}; known: {sorted(PARAMS)}")
        p.update(params)
    if p["gap_compare"] not in ("tv9", "raw"):
        raise ValueError("gap_compare must be 'tv9' or 'raw'")
    if p["atrE_rule"] not in ATRE_RULES:
        raise ValueError(f"atrE_rule must be one of {ATRE_RULES}")
    return p


def _gt(a: Any, b: Any, compare: str) -> np.ndarray:
    """Pine `a > b` on floats: false where either side is na; nine-digit operator rounding under 'tv9'."""
    if compare == "tv9":
        return rc.cmp9(a, ">", b)
    fa, fb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        return np.asarray((fa > fb) & ~(np.isnan(fa) | np.isnan(fb)), dtype=bool)


def lvr_of(a14: Any, a100: Any, compare: str = "tv9") -> np.ndarray:
    """MATH F-03: lvr = ln(A / Ā), na unless A > 0 and Ā > 0 (MATH §0.3; ARCH §3.1 notation lvr = ln(A/Ā)).

    The guard is what makes the Pine value defined: math.log is documented for number > 0 only (REF 6373) and a
    float division by 0 is na (METH 466). na until Ā exists (bar slow_len - 1 = 99), F-03 "lvr is na until Ā is
    valid"."""
    A, B = _f(a14), _f(a100)
    ok = _gt(A, 0.0, compare) & _gt(B, 0.0, compare)
    out = np.full(len(A), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[ok] = np.log(A[ok] / B[ok])
    return out


def u_of(a14: Any, a100: Any, compare: str = "tv9") -> np.ndarray:
    """MATH F-03: u = sqrt(A · Ā), the blended unit; same guard and na rule as lvr. Never fed into ATR14
    coefficients (C-22: d_u = d · exp(lvr / 2))."""
    A, B = _f(a14), _f(a100)
    ok = _gt(A, 0.0, compare) & _gt(B, 0.0, compare)
    out = np.full(len(A), np.nan)
    out[ok] = np.sqrt(A[ok] * B[ok])
    return out


def atr_e(a14: Any, a200: Any, rule: str = "fallback") -> np.ndarray:
    """MATH F-02 / ARCH §20.2 R-53: atrE = max(A, ATR200), or A while ATR200 is na (bars < 199), the unit of the
    ejection and re-entry distances only. Pine: `na(atr200) ? atr14 : math.max(atr14, atr200)`; na where A is na
    (bars 0-12). rule "strict" is the pre-ruling reading (math.max propagates na: na until bar 199); rule "v2_nz" is
    REG NRM-04's literal v2 form math.max(nz(A), nz(ATR200, nz(A))) (0 instead of na on bars 0-12)."""
    A, F = _f(a14), _f(a200)
    if rule == "strict":
        return rc.pine_max(A, F)
    if rule == "v2_nz":
        nA = np.where(np.isnan(A), 0.0, A)
        return rc.pine_max(nA, np.where(np.isnan(F), nA, F))
    if rule != "fallback":
        raise ValueError(f"atrE rule must be one of {ATRE_RULES}")
    return np.where(np.isnan(F), A, rc.pine_max(A, F))


def m02_series(high: Any, low: Any, close: Any, params: Optional[Mapping[str, Any]] = None) -> Dict[str, np.ndarray]:
    """M02 instrument normalisation as series (ARCH §3.1 row 02, §4.1; MATH F-01, F-02, F-03).

    Returns tr, atr14 (A), atr100 (Ā), atr200, atrE, lvr, uBl, each one value per bar. atr14 = ta.atr(14) =
    ta.rma(ta.tr(true), 14) (refcommon.atr, REF 13460); atr100 = ta.rma(ta.tr(true), 100) (refcommon.rma, REF 14893:
    SMA seed of the first n values, then alpha = 1/n). The TR fed to both is ta.tr(true) (F-01): a Pine writer who
    uses the VARIABLE `ta.tr` gets ta.tr(false) on TradingView (na on bar 0, so Ā starts at bar 100), while
    PineTS 0.13.1 defaults that variable to handle_na = true (refcommon README table), so only a static check
    catches it: write `ta.rma(ta.tr(true), 100)`.
    """
    p = _params(params)
    h, l, c = _f(high), _f(low), _f(close)
    tr = rc.tr(h, l, c, handle_na=True)
    a14 = rc.rma(tr, p["atr_len"])
    a100 = rc.rma(tr, p["slow_len"])
    a200 = rc.rma(tr, p["floor_len"])
    return {
        "tr": tr,
        "atr14": a14,
        "atr100": a100,
        "atr200": a200,
        "atrE": atr_e(a14, a200, p["atrE_rule"]),  # R-53: A until bar floor_len - 1, then max(A, ATR200)
        "lvr": lvr_of(a14, a100, p["gap_compare"]),
        "uBl": u_of(a14, a100, p["gap_compare"]),
    }


def gap_bar(open_: Any, close: Any, atr14: Any, mult: float = 4.0, compare: str = "tv9") -> np.ndarray:
    """MATH F-06 / ARCH §3.1 M01: GAP_t = abs(O_t - C_{t-1}) > mult · A_{t-1} (strict).

    Bar 0 (no C[1]) and every bar whose A[1] is na give false: a Pine comparison with an na operand is false and a
    bool is never na (TYPE 431). With A[1] = 0 any non-zero gap is a GAP (and a zero gap is not)."""
    o, c, A = _f(open_), _f(close), _f(atr14)
    with np.errstate(invalid="ignore"):
        g = np.abs(o - rc.shift(c, 1))
    return _gt(g, mult * rc.shift(A, 1), compare)


def integ_in_h(flags: Any, H: int) -> np.ndarray:
    """MATH F-06: integInH_t = any flag in (t - H, t], i.e. on bars t - H + 1 .. t (the current bar included).
    `flags` is GAP | HOLE (RT_pine P-15). Bars before the first H - 1 use the bars that exist. Not exported as an S3
    column (no HOLE column here: R-25's template branch needs the S6 break calendar, see the module docstring)."""
    f = np.asarray(flags, dtype=bool)
    n = int(H)
    if n != H or n < 1:
        raise ValueError("H must be an integer >= 1")
    cs = np.concatenate([[0], np.cumsum(f.astype(np.int64))])
    idx = np.arange(len(f))
    lo = np.maximum(idx + 1 - n, 0)
    return (cs[idx + 1] - cs[lo]) > 0


def tf_ms_of(tf: Any) -> int:
    """timeframe.in_seconds() * 1000 for a run_pinets.mjs --tf value: '60', '5', '1h', '4h', '5m', 'D', '2D', 'W',
    'M' (Pine: minutes, upper-case M = months at 2628003 s, REF 16893), 'NS' seconds."""
    s = str(tf).strip()
    m = re.fullmatch(r"(\d+)", s)
    if m:
        return int(m.group(1)) * 60_000
    m = re.fullmatch(r"(\d+)h", s, flags=re.I)
    if m:
        return int(m.group(1)) * 3_600_000
    m = re.fullmatch(r"(\d+)m", s)
    if m:
        return int(m.group(1)) * 60_000
    m = re.fullmatch(r"(\d*)([SDWM])", s)
    if m:
        k = int(m.group(1) or 1)
        unit = {"S": 1, "D": 86_400, "W": 604_800, "M": _MONTH_S}[m.group(2)]
        return k * unit * 1000
    raise ValueError(f"timeframe {tf!r} not understood")


def tau(time_ms: Any, tf_ms: int) -> np.ndarray:
    """MATH §0.1: tau_t = floor(time_t / Δ), Δ = chart bar duration in ms; ARCH S3 helper f_tau(). Exact integer
    arithmetic (a Pine float division then math.floor gives the same integer for epoch-ms times)."""
    t = np.asarray(time_ms)
    if not np.issubdtype(t.dtype, np.integer):
        t = t.astype(np.int64)
    return np.floor_divide(t, int(tf_ms)).astype(np.int64)


def warm_flag(n: int, warm_bars: int = 513) -> np.ndarray:
    """F-07 warm-up flag `warm` = bar_index >= warm_bars (0-based; see module docstring)."""
    return np.arange(int(n)) >= int(warm_bars)


def data_ok(open_: Any, high: Any, low: Any, close: Any, time_ms: Any, atr14: Any, require_positive: bool = True,
            compare: str = "tv9") -> np.ndarray:
    """ARCH §4.2 E0: dataOK = required inputs valid: OHLC and `time` not na, A computable (not na, and A > 0 under
    require_positive, MATH §0.3). It does NOT contain the warm-up (RT_pine P-20)."""
    o, h, l, c, A = _f(open_), _f(high), _f(low), _f(close), _f(atr14)
    t = np.asarray(time_ms, dtype=np.float64)
    ok = ~(np.isnan(o) | np.isnan(h) | np.isnan(l) | np.isnan(c) | np.isnan(t) | np.isnan(A))
    if require_positive:
        ok &= _gt(A, 0.0, compare)
    return ok


def dt_min(time_ms: Any) -> np.ndarray:
    """(time - time[1]) / 60000: open-to-open minutes, na on bar 0. The raw input of the HOLE test (F-06, ARCH §20.2
    R-25): the gap [time_close[1], time) is dtMin - tf on the data-lab bars; with no template HOLE is that gap
    > 240 min, and with a template the gap is first netted of the scheduled breaks (S6)."""
    t = np.asarray(time_ms, dtype=np.float64)
    out = np.full(len(t), np.nan)
    out[1:] = (t[1:] - t[:-1]) / 60_000.0
    return out


def pinets_p10(x: Any) -> np.ndarray:
    """PineTS 0.13.1 Context.precision(value, 10): Math.round(value * 1e10) / 1e10 (half toward +inf), returned
    unchanged when !(|value| * 1e10 < 2^53). Emulation for triage only (it is not Pine semantics)."""
    a = np.asarray(x, dtype=np.float64)
    out = a.copy()
    with np.errstate(invalid="ignore", over="ignore"):
        y = a * 1e10
        ok = np.abs(y) < 2.0 ** 53
    q = np.floor(y[ok])
    r = q + ((y[ok] - q) >= 0.5)            # exact: y - floor(y) has no rounding error for a double y
    out[ok] = r / 1e10
    return out


def asset_class(root: str, type_: str) -> str:
    """MATH F-05 / ARCH §8.2 (governing per ARCH §20.2 R-22): EQIDX / ENERGY / METALS by syminfo.root only when
    syminfo.type == "futures" (a stock whose root is CL or ES is OTHER), CRYPTO by syminfo.type == "crypto", else
    OTHER."""
    r = str(root).upper()
    if str(type_) == "futures":
        if r in _F_EQIDX:
            return "EQIDX"
        if r in _F_ENERGY:
            return "ENERGY"
        if r in _F_METALS:
            return "METALS"
    if str(type_) == "crypto":
        return "CRYPTO"
    return "OTHER"


def tf_group(tf_seconds: int) -> str:
    """MATH F-05: the prior's TF group, '<=15m' when timeframe.in_seconds() <= 900, else '>15m'."""
    return "<=15m" if int(tf_seconds) <= 900 else ">15m"


def tick_value(mintick: float, pointvalue: float) -> float:
    """MATH §0.2: TV = syminfo.mintick * syminfo.pointvalue (E12 C3)."""
    return float(mintick) * float(pointvalue)


def symbol_constants(symbol: Optional[str], tf_ms: int) -> Dict[str, Any]:
    """Per-run constants of M02 for a run_pinets.mjs preset (None if the preset is unknown)."""
    sec = tf_ms // 1000
    out: Dict[str, Any] = {"tf_seconds": int(sec), "tfGroup": tf_group(sec)}
    p = PRESETS.get(str(symbol).upper()) if symbol else None
    if p:
        out.update({"preset": str(symbol).upper(), "syminfo_root": p["root"], "syminfo_type": p["type"],
                    "mintick": p["mintick"], "pointvalue": p["pointvalue"],
                    "tickVal": tick_value(p["mintick"], p["pointvalue"]), "assetClass": asset_class(p["root"], p["type"])})
    else:
        out["preset"] = None
    return out


# =====================================================================================================
# Per-bar table, reports
# =====================================================================================================
WARMUP: Dict[str, int] = {"atr14": 100, "atr100": 100, "lvr": 100, "uBl": 100, "lvr_p10": 100,
                          "atr200": 200, "atrE": 100}      # atrE 100: it is A before bar 199 (R-53)


def warmup_map(params: Optional[Mapping[str, Any]] = None) -> Dict[str, int]:
    """The sidecar's first compared bar per column; atrE starts at 200 under the pre-ruling "strict" rule."""
    w = dict(WARMUP)
    if _params(params)["atrE_rule"] == "strict":
        w["atrE"] = 200
    return w


def compute(df: pd.DataFrame, tf_ms: int, params: Optional[Mapping[str, Any]] = None) -> pd.DataFrame:
    """All S3 columns for the bars of `df` (refcommon.load output: row i = Pine bar_index i)."""
    p = _params(params)
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    t = df["time"].to_numpy()
    s = m02_series(h, l, c, p)
    A, B = s["atr14"], s["atr100"]
    A10, B10 = pinets_p10(A), pinets_p10(B)
    lvr10 = pinets_p10(lvr_of(A10, B10, "raw"))
    out = pd.DataFrame({"time": t.astype(np.int64)})
    for k in ("tr", "atr14", "atr100", "atr200", "atrE", "lvr", "uBl"):
        out[k] = s[k]
    out["gapBar"] = gap_bar(o, c, A, p["gap_mult"], p["gap_compare"])
    out["tau"] = tau(t, tf_ms)
    out["warm"] = warm_flag(len(df), p["warm_bars"])
    out["dataOK"] = data_ok(o, h, l, c, t, A, p["dataok_require_positive"], p["gap_compare"])
    out["dtMin"] = dt_min(t)
    out["lvr_p10"] = lvr10
    out["gapBar_p10"] = gap_bar(o, c, A10, p["gap_mult"], "raw")
    return out


def _iso(ms: int) -> str:
    return pd.Timestamp(int(ms), unit="ms", tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(x: Any) -> Any:
    if x is None:
        return None
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    v = float(x)
    return None if not math.isfinite(v) else v


def roll_report(df: pd.DataFrame, out: pd.DataFrame, symbol: Optional[str]) -> List[Dict[str, Any]]:
    """The E5 R10.2 roll / control / interleaved bars of `symbol` that fall inside the selection.

    For each listed time inside [first bar, last bar]: the bar with that open time, or else the first later bar
    (flagged `exact_time: false`; e.g. a 5m file whose session starts later). Fields: Pine bar index in the run,
    time, open, previous close, gap = open - close[1], A[1] = atr14[1], ratio = |gap| / A[1] (na if A[1] is na or
    0), gapBar (the flag S3 reports), kind and note. Times outside the selection are listed with in_selection
    false so the card can say which roll bars a run cannot show."""
    ev = CME_ROLL_EVENTS.get(str(symbol).upper(), []) if symbol else []
    t = df["time"].to_numpy(dtype=np.int64)
    o, c = df["open"].to_numpy(), df["close"].to_numpy()
    A = out["atr14"].to_numpy()
    rep: List[Dict[str, Any]] = []
    for e in ev:
        ms = int(pd.Timestamp(e["time"]).value // 1_000_000)
        row: Dict[str, Any] = {"listed_time": e["time"], "kind": e["kind"], "note": e["note"],
                               "e5_gap_1h": e["gap_1h"]}
        if len(t) == 0 or ms < t[0] or ms > t[-1]:
            row["in_selection"] = False
            rep.append(row)
            continue
        i = int(np.searchsorted(t, ms, side="left"))
        if i == 0:
            row["in_selection"] = False
            row["reason"] = "first bar of the run (no previous close)"
            rep.append(row)
            continue
        a1 = A[i - 1]
        gap = o[i] - c[i - 1]
        row.update({
            "in_selection": True, "exact_time": bool(t[i] == ms), "bar": i, "time": _iso(t[i]),
            "open": _num(o[i]), "prev_close": _num(c[i - 1]), "gap": _num(gap), "atr14_prev": _num(a1),
            "ratio_gap_to_atr14_prev": _num(abs(gap) / a1) if (a1 == a1 and a1 > 0) else None,
            "gapBar": bool(out["gapBar"].iat[i]), "gapBar_p10": bool(out["gapBar_p10"].iat[i]),
        })
        rep.append(row)
    return rep


def _stats(x: np.ndarray, start: int) -> Dict[str, Any]:
    v = x[start:]
    v = v[np.isfinite(v)]
    nn = np.flatnonzero(np.isfinite(x))
    d: Dict[str, Any] = {"first_valid_bar": int(nn[0]) if len(nn) else None, "non_na": int(np.isfinite(x).sum()),
                         "from_bar": int(start), "n": int(len(v))}
    if len(v):
        q = np.quantile(v, [0.0, 0.05, 0.5, 0.95, 1.0])
        d.update({"min": float(q[0]), "p05": float(q[1]), "median": float(q[2]), "p95": float(q[3]),
                  "max": float(q[4]), "mean": float(v.mean())})
    return d


def summarize(df: pd.DataFrame, out: pd.DataFrame, *, symbol: Optional[str], tf_ms: int,
              params: Optional[Mapping[str, Any]] = None, list_gaps: int = 60) -> Dict[str, Any]:
    """Run summary: input record, key statistics, GAP list, roll report, PineTS-rounding and tie diagnostics."""
    p = _params(params)
    t = out["time"].to_numpy(dtype=np.int64)
    g = out["gapBar"].to_numpy(dtype=bool)
    A = out["atr14"].to_numpy()
    o, c = df["open"].to_numpy(), df["close"].to_numpy()
    raw_gap = gap_bar(o, c, A, p["gap_mult"], "raw")
    tv9_gap = gap_bar(o, c, A, p["gap_mult"], "tv9")
    lv, lv10 = out["lvr"].to_numpy(), out["lvr_p10"].to_numpy()
    with np.errstate(invalid="ignore"):
        dl = np.abs(lv - lv10)
    w = WARMUP["lvr"]
    na_x = (np.isnan(lv) != np.isnan(lv10))
    dok_alt = data_ok(o, df["high"].to_numpy(), df["low"].to_numpy(), c, t, A, not p["dataok_require_positive"],
                      p["gap_compare"])
    dtm = out["dtMin"].to_numpy()
    tf_min = tf_ms / 60_000.0
    gi = np.flatnonzero(g)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.abs(o - rc.shift(c, 1)) / rc.shift(A, 1)
    summ: Dict[str, Any] = {
        "reference": "ref_s3_atr", "step": "S3",
        "input": df.attrs.get("input"),
        "tf_ms": int(tf_ms), "symbol": symbol, "constants": symbol_constants(symbol, tf_ms),
        "params": p,
        "rows": int(len(out)),
        "stats": {k: _stats(out[k].to_numpy(dtype=np.float64), warmup_map(p).get(k, 0))
                  for k in ("tr", "atr14", "atr100", "atr200", "atrE", "lvr", "uBl")},
        "gap": {
            "count": int(g.sum()),
            "first_possible_bar": p["atr_len"],
            "tie_sensitive_bars_tv9_vs_raw": [int(i) for i in np.flatnonzero(raw_gap != tv9_gap)],
            "differs_from_pinets_p10_bars": [int(i) for i in np.flatnonzero(g != out["gapBar_p10"].to_numpy(bool))],
            "list": [{"bar": int(i), "time": _iso(t[i]), "gap": _num(o[i] - c[i - 1]), "atr14_prev": _num(A[i - 1]),
                      "ratio": _num(ratio[i])} for i in gi[:list_gaps]],
            "listed": int(min(len(gi), list_gaps)),
        },
        "rolls_e5_r10_2": roll_report(df, out, symbol),
        "pinets_rounding": {
            "lvr_vs_lvr_p10_max_abs_from_bar_100": _num(np.nanmax(dl[w:])) if np.isfinite(dl[w:]).any() else None,
            "lvr_vs_lvr_p10_bars_over_1e-9_from_bar_100": int((dl[w:] > 1e-9).sum()),
            "lvr_vs_lvr_p10_na_mismatch_bars": int(na_x.sum()),
            "atr14_min_from_bar_100": _num(np.nanmin(A[100:])) if np.isfinite(A[100:]).any() else None,
        },
        "dataOK": {"false_bars": int((~out["dataOK"].to_numpy(bool)).sum()),
                   "first_true_bar": int(np.argmax(out["dataOK"].to_numpy(bool))) if out["dataOK"].any() else None,
                   "bars_where_alternative_reading_differs": [int(i) for i in
                                                             np.flatnonzero(dok_alt != out["dataOK"].to_numpy(bool))][:50]},
        "warm": {"first_true_bar": int(p["warm_bars"]) if len(out) > p["warm_bars"] else None},
        "time_gaps": {
            "tf_minutes": tf_min,
            "bars_dt_open_to_open_over_240min": int(np.nansum(dtm > p["hole_minutes"])),
            "bars_missing_interval_over_240min": int(np.nansum((dtm - tf_min) > p["hole_minutes"])),
            "largest_dtMin": sorted(({"bar": int(i), "time": _iso(t[i]), "dtMin": float(dtm[i])}
                                     for i in np.flatnonzero(np.isfinite(dtm))), key=lambda r: -r["dtMin"])[:10],
        },
    }
    return summ


# =====================================================================================================
# CLI
# =====================================================================================================
_ID = re.compile(r"(?P<sym>[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(?P<tf>1m|5m|15m|1h|4h|1D)(?:_vendor)?(?:\.csv\.gz)?")


def _id_parts(src: str) -> Optional[Dict[str, str]]:
    m = _ID.fullmatch(os.path.basename(str(src)))
    return m.groupdict() if m else None


def _tf_from_id(tf_id: str) -> str:
    return {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240", "1D": "D"}[tf_id]


def _tf_label(tf_ms: int) -> str:
    m = tf_ms // 60_000
    if tf_ms % 86_400_000 == 0:
        return f"{tf_ms // 86_400_000}D"
    if m % 60 == 0:
        return f"{m // 60}h"
    return f"{m}m"


def roll_table(pinets: Any, ref: str, gap_title: str = "GAP flag [L3]",
               atr_title: Optional[str] = "ATR14 [L2]") -> Dict[str, Any]:
    """The S3 card's GAP report: the E5 R10.2 bars of a reference run next to the PineTS plot values there.

    pinets  run_pinets.mjs --out JSON (path or dict) of the same data and selection as the reference `ref`
            (a ref_s3_atr .csv.gz; its sidecar holds the roll rows). Rows are joined by bar open time.
    Returns {"rows": [...], "ok": all flags equal, "markdown": table}. Raises ValueError if the plot is missing or
    the PineTS run is not of the reference's input (data SHA-256 and --skip must match)."""
    if isinstance(pinets, str):
        with open(pinets) as f:
            pj = json.load(f)
    else:
        pj = pinets
    df, meta = rc.read_outputs(ref)
    if meta is None:
        raise ValueError(f"{ref}: no sidecar")
    pm = pj.get("meta", {})
    inp = meta["inputs"][0]
    if pm.get("data_sha256") != inp["sha256"] or int(pm.get("skip", 0)) != int(inp["skip"]):
        raise ValueError("the PineTS run is not of the reference's input (data SHA-256 or --skip differ)")
    if gap_title not in pj["plots"]:
        raise ValueError(f"plot {gap_title!r} not in the PineTS output; plots: {sorted(pj['plots'])}")
    pos = {int(t): i for i, t in enumerate(pj["times"])}
    rows: List[Dict[str, Any]] = []
    ok = True
    for r in meta.get("rolls_e5_r10_2", []):
        if not r.get("in_selection"):
            continue
        ms = int(pd.Timestamp(r["time"]).value // 1_000_000)
        i = pos.get(ms)
        pv = None if i is None else pj["plots"][gap_title][i]
        pflag = None if pv is None else int(bool(pv))
        pa = None
        if atr_title and atr_title in pj["plots"] and i is not None and i > 0:
            pa = pj["plots"][atr_title][i - 1]
        agree = pflag is not None and pflag == int(r["gapBar"])
        ok &= agree
        rows.append({**{k: r.get(k) for k in ("kind", "time", "bar", "gap", "atr14_prev", "ratio_gap_to_atr14_prev",
                                               "gapBar")}, "pine_gap_flag": pflag, "pine_atr14_prev": pa,
                     "agree": agree})
    lines = ["| kind | bar open (UTC) | bar | O − C[1] | A[1] ref | A[1] Pine | ratio | GAP ref | GAP Pine | agree |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ratio = r["ratio_gap_to_atr14_prev"]
        lines.append(f"| {r['kind']} | {r['time']} | {r['bar']} | {r['gap']:+.2f} | {r['atr14_prev']:.6f} | "
                     f"{'n/a' if r['pine_atr14_prev'] is None else format(r['pine_atr14_prev'], '.6f')} | "
                     f"{'n/a' if ratio is None else format(ratio, '.3f')} | {int(r['gapBar'])} | "
                     f"{'n/a' if r['pine_gap_flag'] is None else r['pine_gap_flag']} | {'yes' if r['agree'] else 'NO'} |")
    if not rows:
        lines.append("| (no E5 R10.2 bar inside this selection) | | | | | | | | | |")
    return {"rows": rows, "ok": bool(ok), "markdown": "\n".join(lines)}


def rolls_main(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s3_atr.py rolls",
                                 description="S3 GAP report: E5 R10.2 roll bars, reference vs PineTS (exit 0 all agree,"
                                             " 1 a flag differs, 2 cannot compare)")
    ap.add_argument("--pinets", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--gap-title", default="GAP flag [L3]")
    ap.add_argument("--atr-title", default="ATR14 [L2]")
    ap.add_argument("--report", default=None, help="also write the Markdown table to this file")
    a = ap.parse_args(argv)
    try:
        res = roll_table(a.pinets, a.ref, a.gap_title, a.atr_title)
    except (ValueError, OSError, KeyError) as e:
        print(f"CANNOT COMPARE: {e}")
        return 2
    print(res["markdown"])
    print("VERDICT: " + ("GAP flags agree on every listed bar" if res["ok"] else "GAP FLAG MISMATCH"))
    if a.report:
        with open(a.report, "w") as f:
            f.write(f"# S3 GAP report (E5 R10.2 bars)\n\n- PineTS: `{a.pinets}`\n- reference: `{a.ref}`\n\n"
                    + res["markdown"] + "\n")
    return 0 if res["ok"] else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "rolls":
        return rolls_main(args[1:])
    ap = argparse.ArgumentParser(description="S3 reference: ATR14, ATR100, lvr (+ M02/M01 S3 columns), Pine-exact.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="chart TF as run_pinets.mjs --tf (60, 5, 1h, 5m, D); default from id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, BTC, ...); default from id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--last", type=int, default=None, help="the last N bars of the file (sets --skip rows-N)")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (triage only)")
    ap.add_argument("--out", default=None, help="output .csv.gz (default out/ref_s3_atr_<SYM>_<TF>[_b..][_s..])")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(args)

    parts = _id_parts(a.data)
    tf = a.tf if a.tf is not None else (_tf_from_id(parts["tf"]) if parts else None)
    if tf is None:
        ap.error("--tf is required when --data is not a data-lab id")
    tf_ms = tf_ms_of(tf)
    symbol = a.symbol if a.symbol is not None else (parts["sym"].upper() if parts and parts["sym"].upper() in PRESETS
                                                     else None)
    params = None
    if a.params:
        params = json.loads(open(a.params).read() if os.path.isfile(a.params) else a.params)
    p = _params(params)
    skip = a.skip
    if a.last is not None:
        if a.skip is not None or a.bars is not None:
            ap.error("--last cannot be combined with --skip or --bars")
        n_file = rc.load(a.data, bars=1).attrs["input"]["rows_in_file"]
        skip = max(0, n_file - int(a.last))
    df = rc.load(a.data, bars=a.bars, skip=skip)
    out = compute(df, tf_ms, p)
    if a.out is None:
        sym = (symbol or (parts["sym"] if parts else os.path.basename(a.data).split(".")[0])).replace("/", "_")
        tag = f"ref_s3_atr_{sym}_{_tf_label(tf_ms)}" + (f"_b{a.bars}" if a.bars else "") + (f"_s{skip}" if skip else "")
        a.out = os.path.join(HERE, "out", tag + ".csv.gz")
    summ = summarize(df, out, symbol=symbol, tf_ms=tf_ms, params=p)
    meta = {
        "input": df.attrs["input"], "reference": "ref_s3_atr", "step": "S3",
        "params": p, "tf_ms": int(tf_ms), "symbol": symbol, "constants": summ["constants"],
        "warmup": warmup_map(p),
        "gated_columns": GATED, "exact_columns": EXACT,
        "formulas": {
            "tr": "ta.tr(true) (F-01)", "atr14": "ta.atr(14) (F-02)", "atr100": "ta.rma(ta.tr(true), 100) (F-02)",
            "atr200": "ta.atr(200) (F-02)", "atrE": _ATRE_FORMULA[p["atrE_rule"]],
            "lvr": "atr14 > 0 and atr100 > 0 ? math.log(atr14 / atr100) : na (F-03, MATH §0.3)",
            "uBl": "atr14 > 0 and atr100 > 0 ? math.sqrt(atr14 * atr100) : na (F-03)",
            "gapBar": "math.abs(open - close[1]) > 4 * atr14[1] (F-06)",
            "tau": "math.floor(time / (timeframe.in_seconds() * 1000)) (MATH §0.1)",
            "warm": "bar_index >= 513 (F-07)", "dataOK": "OHLC/time not na and atr14 > 0 (ARCH §4.2 E0)",
            "dtMin": "(time - time[1]) / 60000", "lvr_p10": "PineTS 10-decimal storage emulation of lvr (triage)",
            "gapBar_p10": "gapBar with PineTS-rounded atr14[1], raw compare (triage)",
        },
        "rolls_e5_r10_2": summ["rolls_e5_r10_2"],
    }
    rc.write_outputs(out, a.out, meta, argv=[os.path.abspath(__file__)] + args)
    spath = a.out[: -len(".csv.gz")] + ".summary.json" if a.out.endswith(".csv.gz") else a.out + ".summary.json"
    with open(spath, "w") as f:
        json.dump(rc._jsonable(summ), f, indent=2)
        f.write("\n")
    if not a.quiet:
        inp = df.attrs["input"]
        st = summ["stats"]
        print(f"ref_s3_atr {inp['path']} sha256 {inp['sha256'][:16]}… bars={a.bars} skip={skip} rows={len(out)} "
              f"{inp['first_time_iso']} .. {inp['last_time_iso']}")
        print(f"  atr14  first {st['atr14']['first_valid_bar']}  median {st['atr14'].get('median', float('nan')):.6g}"
              f"  atr100 first {st['atr100']['first_valid_bar']}  lvr median {st['lvr'].get('median', float('nan')):.4f}"
              f" [p05 {st['lvr'].get('p05', float('nan')):.4f}, p95 {st['lvr'].get('p95', float('nan')):.4f}]")
        pr = summ["pinets_rounding"]
        print(f"  GAP bars {summ['gap']['count']}  tie-sensitive {len(summ['gap']['tie_sensitive_bars_tv9_vs_raw'])}"
              f"  lvr vs PineTS-rounding: max {pr['lvr_vs_lvr_p10_max_abs_from_bar_100']}, "
              f"{pr['lvr_vs_lvr_p10_bars_over_1e-9_from_bar_100']} bars > 1e-9")
        for r in summ["rolls_e5_r10_2"]:
            if r.get("in_selection"):
                print(f"  {r['kind']:<16} {r['time']} bar {r['bar']}: gap {r['gap']:+.2f}, A[1] {r['atr14_prev']:.3f},"
                      f" ratio {r['ratio_gap_to_atr14_prev'] if r['ratio_gap_to_atr14_prev'] is None else round(r['ratio_gap_to_atr14_prev'], 3)}"
                      f" -> gapBar {int(r['gapBar'])}")
        print(f"  wrote {a.out} (+ .meta.json, .summary.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
