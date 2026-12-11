#!/usr/bin/env python3
"""ref_s10_prior: the independent Python reference for BUILD_PLAN step S10 (M17: frozen prior, ranking support,
Draw Score, ETA50, first-touch race; the M21 constants S10 needs).

What the S10 card compares (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md, S10 "Acceptance",
behavioural bullets) and what this module supplies:
  * "`pPrior` debug plots equal the Python formulas (E3 B.7 and p0) to <= 1e-9 on exported candidates"
        -> f_pPrior / f_p0 / f_eta, evaluated on the distances the Pine run exports (`check`);
  * unit asserts: RESEARCH curve crosses 0.5 at 3.40 ATR at lvr = 0; p0 crosses at 0.42156*sqrt(H) (ARCH §20.2
    R-37); p0(0.25, 60) = 0.959 (> 0.95: uncapped); Pi(1, 2; 20) = 0.659 +- 0.002; the PineTS unit test of
    array.binary_search_rightmost with the equality fix (R-18)                      -> unit_asserts() U1-U5;
  * "DS equals a brute-force count over the ring on every bar (0 mismatches, ties included)"
        -> draw_score_bruteforce() on the logits the Pine run exports;
  * "an assert that within-side rank order = distance order on every bar holds (0 violations)"
        -> the exported violation counter must be 0 (select_best() flags violations in the surrogate pool);
  * "DS in [0, 100]";
  * "challenger replay: the exported T sequence equals the MATH F-30b replay from the exported rank-1 keys and
    pPrior (0 mismatches, both modes)" (ARCH §20.2 R-23)  -> challenger_step() (the pure function), retained()
        (the R-16 band, d = 0 included) and challenger_replay(), run by `check` on the replay plots.
  G5 (prefix) and the T5 start-point run are harness runs, not references.

Design rulings 2026-12-06 (ARCH §20.2; applied 2026-12-06): R-16 retention 0 <= d <= 6.6 with d = 0 included and
d na not retained (retained()); R-18 eta* = logit(clamp(pPrior)) in both cells (default eta_form "dol"), a skipped
engine bar leaves an empty slot (draw_score_mirror(skipped_slot="empty")), the PineTS rightmost unit cases (U5);
R-17 Approaching's d_app clause is a guard for na pPrior only, counted; R-21 tgtChgWhy codes (challenger_step's
`why`); R-22 the prior cell per bar (flips counted) and the asset class of ARCH §8.2 (root sets only for futures,
prior_asset_class()); R-23 challenger_step / challenger_replay; R-37 the 0.42156 constant (U2); R-24 the T5 start
point (card D9).
Plus ETA50 (F-35), leading destination (F-31), Approaching (F-32), the prior cell (B10.1), the horizon constants
(ARCH §17.3) and the zero-drift two-barrier race (F-34), all as pure functions with ARCH names, so that Phase 6
can assemble SUT-R from them (VALIDATION_PLAN §1.1).

Sources (formulas are written from these only; INDEPENDENCE: never from apex/APEX_ULTIMATE.pine, its snapshots
or indicators/dol_engine.pine):
  ARCH = apex/APEX_ARCHITECTURE.md §8.1-§8.5, §17.3, §12.4, §3.3 E-1, §4.2 E0/E10, §13.6, §16.2; red teams
         RT_pine P-4 (uncapped f_p0), P-5 (every-bar sorted mirror, binary_search_rightmost, brute-force assert),
         P-19 (one horizon options list), P-20 (dataOK without warm-up) and RT_math M-12 (both cells read the
         clamped distance d~), M-16 (d_app), M-23 (race display is the joint triple).
  MATH = apex/APEX_MATHEMATICS.md B10.1, F-28 (p0, NR erfc), F-29 (RESEARCH), F-30 (ranking), F-31 (leading),
         F-32 (Approaching, d_app), F-33 (Draw Score), F-34 (race and its term rule), F-35 (ETA50), F-05 (asset
         class, TF group), AI-4 (f_pot cap), AI-7; worked examples EX-01..EX-06, EX-12, EX-17, EX-25.
  DOL  = apex/APEX_DOL_SPECIFICATION.md §8.1-§8.5 (eligibility, ties by smaller d, retention, leadSide, d_half),
         §9 (DS: per-bar slots, logit clamp 1e-6, the rightmost count formula), §10.1 (tables), §10.6 (ETA50).
  E3   = apex/research/experiments/E3_dol_hypotheses.md B.7 and its code
         apex/validation/python/experiments/E3_dol_hypotheses/transfer.py (+ out/transfer_results.json).
  MREF = apex/APEX_TESTS/math/apex_math_reference.py (erfc_nr, p0, eta_curve, race_H, eta50; a spec companion).
  Pine semantics (docs mirror /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/):
    ARR  = jabez4jc_pinescriptv6/reference/array.md  array.binary_search_leftmost (line 84: "first element equal
           ...; otherwise ... the last element whose value is less than the target value, or 0 if the target
           value is less than the value from the first element"), array.binary_search_rightmost (line 141: "last
           element equal ...; otherwise ... the first element whose value is greater than the target value, or
           the array's last index plus one if the target value is greater than the value from the last element");
    MATHD= jabez4jc_pinescriptv6/reference/math.md line 312 math.round: "rounded to the nearest integer, with ties
           rounding up";
    TYPE = jabez4jc_pinescriptv6/language/type_system.md line 414: comparison operators round float operands to
           nine fractional digits (refcommon.cmp9).

Formulas (bar t; d in chart-TF ATR14 units; sigma1 = 0.625; H the selected horizon):
  d~        = clamp(d, 0.25, 6)                                     ARCH §8.2 as amended by RT_math M-12
  erfc_nr   = Numerical Recipes erfcc (MATH F-28; MREF.erfc_nr), f_phi(x) = 0.5*erfc_nr(-x/sqrt(2))
  f_p0(d,H) = 2*f_phi(-d/(0.625*sqrt(H))), 1 for d <= 0, UNCAPPED  F-28; RT_pine P-4 (never v2 f_pot: it caps
                                                                     at 0.95 and scales sigma by sqrt(h) itself)
  RESEARCH  eta = 1.548 - 1.053*ln d~ - 0.174*(ln d~)^2 - 0.573*lvr, pPrior = 1/(1 + e^-eta)   F-29 (E3 B.7 5m)
  H         = Auto (60; 20 on 15m-30m, Day Trading); 5 and 10 only in the Custom style, else 20   ARCH §17.3
  cell      = RESEARCH if class in {EQIDX, ENERGY} and timeframe.in_seconds() <= 900 and H == 60 and lvr not na,
              else NONE (pPrior = f_p0(d~, H))                      ARCH §8.2, MATH B10.1
  cell      is evaluated per bar: a RESEARCH chart whose lvr is na on a bar uses p0 there (ARCH §20.2 R-22);
              the class is ARCH §8.2's: the root sets apply only when syminfo.type == "futures"
  eta*      = logit(clamp(pPrior, 1e-6, 1 - 1e-6)) in both cells   MATH F-33 / DOL §9 (ARCH §20.2 R-18)
  ring R_t  = { eta*_{s,u} : u in [t-499, t], u >= 513, engine bar, side s had a best target }  (<= 1,000 values;
              bar t included; a bar without an engine run leaves its slot empty: ARCH §20.2 R-18)
  T_s       = the challenger update, MATH F-30b (ARCH §20.2 R-23): incumbent gone (none, removed, or not retained:
              st in {4,5,6,11} and 0 <= d <= 6.6, d = 0 included, R-16) -> T = c; else c != T and
              pPrior(c) > pPrior(T) + 1e-6 -> ch = (key(c) == kappa ? ch + 1 : 1), kappa = key(c), T = c once
              ch >= n_ch (BALANCED 2, FAST 1); else ch = 0, kappa = none. tgtChgWhy (R-21): 1 first, 2 lifecycle,
              3 ejected, 4 trimmed, 5 band, 6 challenger, 7 unexplained (never)
  DS_s,t    = math.round(100 * #{x in R_t : x <= eta*_{s,t}} / #R_t), na while #R_t < 100 or no target (F-33)
  leadSide  = +1 if T+ and (no T- or pUp > pDn + 1e-6); -1 mirrored; else 0          F-31 / DOL §8.4
  Approach  = pPrior(T) >= 0.5                                                       F-32 / DOL §8.5
  ETA50     = min{H' in 5,10,20,40,60,80,100,120 : f_p0(d~, H') >= 0.5}, else "> 120"   F-35 / DOL §10.6
  Pi(a,b;H) = b/L - sum_n 2(-1)^(n+1)/(n pi) sin(n pi b/L) exp(-n^2 pi^2 sigma1^2 H/(2 L^2)), L = a + b, with
              n_T = 400 if L/(pi sigma1)*sqrt(80/H) >= 400 else max(12, ceil(...)), clamped to [0, b/L];
              a <= 0 -> 1, b <= 0 -> 0                                               F-34 (v2 f_raceH, mu = 0)

ARCH-vs-other-source differences (ARCH wins; each one is named here and in the usage card):
  1. MATH F-33 says the per-bar count uses `array.binary_search_leftmost`; ARCH §8.4 (RT_pine P-5) and DOL §9 /
     AI-6 correct it to binary_search_rightmost plus the equality fix. This module counts #{x <= v} (the
     definition) and emulates both searches (draw_score_mirror(search=...)) so the leftmost defect is recognisable.
  2. E3 transfer.py fits logit p = a + b1 ln d + b2 (ln d)^2 + c lvr + e side on pool rows already inside
     0.25-6 ATR, with full-precision coefficients (out/transfer_results.json: 1.54828, -1.05274, -0.17424,
     -0.57329, side -0.00719). ARCH uses the rounded 1.548 / -1.053 / -0.174 / -0.573, side term 0, and evaluates
     at d~ = clamp(d, 0.25, 6). The reference implements ARCH; research_full_curve() keeps the E3 form for triage:
     max |p_ARCH - p_E3| on the band at lvr in [-0.5, 0.5] is 1.0e-4 with side 0 and 1.9e-3 with side +-1
     (tests/test_ref_s10_prior.py), far above the 1e-9 gate, so the rounded ARCH coefficients are the contract.
  3. MREF.p0 uses the exact Phi (math.erfc); MATH F-28 says Pine's f_phi is the v2 Numerical Recipes erfc
     (|Phi_NR - Phi| <= 4.2e-8, EX-01), so p0 differs by up to 8.3e-8 between the two, more than the 1e-9 gate.
     The reference default is phi = "nr" (what the Pine computes); phi = "exact" reproduces MREF for triage.
  4. MATH F-33 eta for RESEARCH was "eta directly"; DOL §9 writes eta = logit(clamp(pPrior, 1e-6, 1 - 1e-6)).
     The two differ by ~1e-15 (rounding of exp/log). ARCH §20.2 R-18 rules the clamped logit in both cells (MATH
     F-33 is fixed): eta_form = "dol" (default) | "arch" (the pre-ruling form, kept for triage).
  5. v2's f_pot (MATH AI-4) caps at 0.95 and takes a per-bar sigma; ARCH §8.2 / RT_pine P-4 and the S10 card use
     the new uncapped f_p0 instead (unit assert U3: p0(0.25, 60) = 0.959 > 0.95). The cap binds for d < 0.3036 at
     H = 60 (EX-25); passing 0.625*sqrt(H) as f_pot's sigma would scale by sqrt(H) twice. Both faults fail `check`.

DOCS-SILENT choices (parameters; defaults justified in the card):
  ds_count "raw": the count #{x <= v} on raw doubles (ARCH's definition). Whether array.binary_search_* round
           operands like the comparison operators is DOCS-SILENT; the Pine equality fix `array.get(m, r) <= v` is
           an operator (nine digits on TradingView). Bars where any ring value lies within 1e-9 of v without being
           equal are counted as "near ties" (tie-sensitive) in the diagnostics; expected 0 on the data lab.
  compare "tv9": the band test, leadSide (> pDn + 1e-6), Approaching (>= 0.5) and ETA50 (>= 0.5) use Pine's
           nine-digit operator rounding (refcommon.cmp9); PineTS compares raw doubles; differing bars are counted.
  ring_window "bars": "the last 500 confirmed bars" is read as bar_index in [t-499, t] (ruled by ARCH §20.2 R-18);
           "engine" (the last 500 engine bars) differs only after bars on which the engine did not run (none after
           bar 15 on the lab).
  ds_round "half_up": math.round ties round up (MATHD 312) and the Pine form is math.round(100.0 * c / n), whose
           (100*c)/n is exact at the .5 ties ("half ties" are counted); "half_even" (Python round) for triage.

The surrogate target stream (for real-data runs and the Pine twin only; NOT the APEX liquidity database, which is
S7/S8): per side four levels from rolling extremes of the previous bars, up_k = ta.highest(high, L_k)[1],
dn_k = ta.lowest(low, L_k)[1], L = 10, 30, 90, 270; d = (up_k - close)/A or (close - dn_k)/A; a level is eligible
when 0.25 <= d <= 6; the side's best target is the eligible level with the largest pPrior (ties: smaller d, then
smaller k): the rank-1 candidate c_s. It exercises the prior, the rank, the ring, DS, ETA50 and leadSide on real
distances and lvr; it says nothing about which levels APEX will pick.
The best target T_s follows MATH F-30b (ARCH §20.2 R-23; `surrogate_challenger` "BALANCED" by default, n_ch = 2,
or "FAST", n_ch = 1): a surrogate object is a price level P (its key), alive until the window high (up) / low
(down) since the last engine bar trades strictly through it (removed, tgtChgWhy 2), at d = (P - close)/A or
(close - P)/A. `surrogate_challenger` "off" is the pre-R-23 stream without incumbent memory (T_s = c_s on every
engine bar; the card's pre-ruling numbers and a negative control). Every run writes the replay columns kT, kC, pC,
dInc, why per side, so that `check`'s challenger replay has a real-data export to run on.

Export format for the S10 check (the usage card §2.2 is the contract): see EXPORT_SPEC below. `check` reads a
run_pinets.mjs JSON (plots by title) or a CSV with a `time` column and one column per plot title (canonical names
or Pine titles; TradingView "Export chart data" files use the titles), recomputes every reference value from the
exported distances and the data's lvr, and compares.

Gates (usage card §4): p at 1e-9 * max(1, |p|); the logits at 1e-9 * max(1, |eta|, 1/(p(1-p))), the p tolerance
carried through the logit (PineTS stores series rounded to 10 decimals and logit(p) amplifies that ~24x near
p = 0.96); DS, ringN, flags, eta50, rankViol, unit exact, DS and ringN against the brute force over the EXPORTED
logits (PineTS rounding turns full-precision near ties into exact ties, so the chain from the reference logits is
information only); DS in [0, 100]; the Python unit asserts; the last-bar race when exported; the challenger replay
(ARCH §20.2 R-23): the exported T keys equal challenger_replay over the exported rank-1 keys, pPrior and the
incumbent's d (mode BALANCED or FAST), with the export contract, and tgtChgWhy when exported (R-21). Milestone T5:
on a RESEARCH chart lvr's ATR100 seed (0.99^n) still moves the logit by ~1e-5 at bar 1013 of a later start, so DS
can differ there for early start points, and with the challenger T itself depends on the start (card D9, R-24).
"""
from __future__ import annotations

import argparse
import bisect
import dataclasses
import datetime as _dt
import gzip
import io
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402
import ref_s3_atr as s3  # noqa: E402  (m02_series, data_ok, asset_class, tf_ms_of, PRESETS, pinets_p10)

REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))

__all__ = [
    "SIGMA1", "RESEARCH", "RESEARCH_E3_FULL", "D_LO", "D_HI", "H_GRID", "H_CUSTOM", "ETA_GRID", "ERFC_NR_COEF",
    "PARAMS", "EXPORT_SPEC", "PLOT_MAP", "OPTIONAL_PLOT_MAP", "GATED", "EXACT",
    "erfc_nr", "f_phi", "f_p0", "clamp_d", "eta_research", "sigmoid", "logit_clamped", "research_full_curve",
    "prior_cell_static", "prior_cell", "f_pPrior", "f_eta", "auto_horizon", "resolve_horizon", "derived_constants",
    "d_half",
    "eta50", "eta50_code", "race_pi", "race_triple", "survival", "lead_side", "approaching", "pack_flags",
    "unpack_flags", "pack_eta50", "bs_leftmost", "bs_rightmost", "count_le", "ds_round",
    "draw_score_bruteforce", "draw_score_mirror", "surrogate_pool", "select_best", "unit_asserts", "compute",
    "summarize", "load_export", "reference_from_export", "check", "export_csv", "main",
    # ARCH §20.2 rulings 2026-12-06 (R-16, R-17, R-21, R-22, R-23)
    "LIVE_STATES", "RETAIN_LO", "RETAIN_HI", "N_CH", "REPLAY_SPEC", "REPLAY_PLOT_MAP", "KEY_PARTS",
    "WHY_FIRST", "WHY_LIFECYCLE", "WHY_EJECTED", "WHY_TRIMMED", "WHY_BAND", "WHY_CHALLENGER", "WHY_UNEXPLAINED",
    "WHY_REMOVED", "prior_asset_class", "cell_flips", "approach_guard_bound", "Target", "StepOut", "retained",
    "challenger_step", "challenger_replay", "surrogate_challenger",
]

# =====================================================================================================
# Constants (each with its source). Fixed by ARCH; PARAMS below hold only the DOCS-SILENT / triage choices.
# =====================================================================================================
SIGMA1 = 0.625                                   # per-bar sd in ATR14 units (E4 R4; MATH F-28)
RESEARCH = (1.548, -1.053, -0.174, -0.573)       # E3 B.7 5m-like (a, b1, b2, c), side term 0 (ARCH §8.2; F-29)
RESEARCH_E3_FULL = {                             # E3 out/transfer_results.json "5m|compact_pooled_IS_coefs"
    "a": 1.5482766233279934, "b_logd": -1.0527421648181563, "b_logd2": -0.1742371829000072,
    "c_lvr": -0.5732879416890597, "e_side": -0.0071927486206384145,
}
D_LO, D_HI = 0.25, 6.0                           # candidate band = the clamp of d~ (ARCH §8.1, §8.2; RT_math M-12)
H_GRID = (20, 40, 60, 80, 100, 120)              # ARCH §17.3 (E17 grid)
H_CUSTOM = (5, 10)                               # Custom style only (ARCH §17.3, RT_pine P-19)
ETA_GRID = (5, 10, 20, 40, 60, 80, 100, 120)     # F-35
ETA_GT120 = -1                                   # eta50() value for "> 120 bars"
ETA_CODE_GT120, ETA_CODE_NONE = 999, 0           # pack_eta50() codes (EXPORT_SPEC `eta50`)
LEAD_EPS = 1e-6                                  # F-31
LOGIT_EPS = 1e-6                                 # DOL §9 logit clamp
TOL_REL = 1e-9                                   # card: pPrior <= 1e-9 (floats 1e-9 * max(1, |ref|))
# the logit gate propagates the p tolerance through d(eta)/dp = 1/(p(1-p)):
#   |eta_pine - eta_ref| <= TOL_REL * max(1, |eta_ref|, 1 / (p_ref (1 - p_ref)))
ERFC_NR_COEF = (-1.26551223, 1.00002368, 0.37409196, 0.09678418, -0.18628806, 0.27886807, -1.13520398,
                1.48851587, -0.82215223, 0.17087277)   # Numerical Recipes erfcc (MATH F-28; MREF.erfc_nr)
EQIDX_ENERGY = ("EQIDX", "ENERGY")               # RESEARCH asset classes (ARCH §8.2)
ROOTS_EQIDX = ("ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K")   # ARCH §8.2 / MATH F-05 (futures only)
ROOTS_ENERGY = ("CL", "MCL")
ROOTS_METALS = ("GC", "MGC", "SI")
# selection memory (ARCH §8.3; DOL §8.3; MATH F-30, F-30b; ARCH §20.2 R-15, R-16, R-21, R-23)
LIVE_STATES = (4, 5, 6, 11)                      # eligible and retained states (R-15, R-16; DOL AI-1)
RETAIN_LO, RETAIN_HI = 0.0, 6.6                  # retention band, d = 0 included (R-16); 6.6 = 1.1 x 6 (row 154)
N_CH = {"BALANCED": 2, "FAST": 1}                # challenger bars (ARCH §8.3, §12.4; MATH F-30)
WHY_FIRST, WHY_LIFECYCLE, WHY_EJECTED, WHY_TRIMMED = 1, 2, 3, 4          # tgtChgWhy (ARCH §20.2 R-21)
WHY_BAND, WHY_CHALLENGER, WHY_UNEXPLAINED = 5, 6, 7
WHY_REMOVED = -1                                 # challenger_step: removed, cause not given (one of 2, 3, 4)

PARAMS: Dict[str, Any] = {
    "H": None,                   # None = Auto (ARCH §17.3: 60, or 20 on 15m-30m in the Day Trading style)
    "style": "Day Trading",      # "Day Trading" | "Scalping" | "Swing" | "Custom": Auto H, and H = 5 / 10 take
                                 # effect only in "Custom" (else 20; resolve_horizon, ARCH §17.3)
    "phi": "nr",                 # "nr" (MATH F-28: v2 f_erfc) | "exact" (math.erfc; MREF.p0)
    "eta_form": "dol",           # "dol" (logit(clamp(pPrior)) in both cells: ARCH §20.2 R-18, MATH F-33, DOL §9)
                                 # | "arch" (pre-ruling: RESEARCH eta directly; within 1e-12, card D4)
    "compare": "tv9",            # operator comparisons: "tv9" (TYPE 414) | "raw" (PineTS)
    "ds_count": "raw",           # "raw" #{x <= v} | "tv9_fix" (Pine's equality fix with a nine-digit <=)
    "ds_round": "half_up",       # "half_up" (MATHD 312) | "half_even" (triage)
    "ring_bars": 500,            # ARCH §8.4
    "ds_min": 100,               # ARCH §8.4 "DS -" while #R < 100
    "warm_bars": 513,            # ARCH §4.2 E0 / MATH F-07 (0-based bar_index >= 513)
    "ring_includes_current": True,   # MATH F-33 spec-fill; False = the ring as of the end of bar t-1 (triage)
    "ring_window": "bars",       # "bars" | "engine"
    "lvr_source": "docs",        # "docs" (ref_s3_atr lvr) | "p10" (PineTS-rounded lvr; compute also rounds the
                                 # ATR14 denominator) | "export" (check only: the exported lvr)
    "surrogate_lookbacks": [10, 30, 90, 270],
    "dataok_require_positive": True,
    # the challenger (MATH F-30b; ARCH §20.2 R-16, R-23)
    "mode": "BALANCED",          # check: the S10 Operating mode of the exported run, n_ch = 2 (BALANCED) | 1 (FAST)
    "retention": "closed",       # "closed" 0 <= d <= 6.6 (R-16) | "open" 0 < d <= 6.6 (pre-ruling DOL §8.3; triage)
    "replay": "require",         # check: "require" (the replay plots must exist, else exit 2; the S10 gate) |
                                 # "auto" (replay when exported, else NOT RUN; the memoryless twin) | "off"
    "surrogate_challenger": "BALANCED",  # compute: T by MATH F-30b, "BALANCED" (n_ch 2, the twin's default) |
                                         # "FAST" (n_ch 1) | "off" (pre-R-23: T = c every engine bar; memoryless)
}

# The S10 export (usage card §2.2). name -> accepted titles (first present wins), kind, required, meaning.
# APEX_ULTIMATE.pine S10 carries each PARITY S10 title with its type tag (ARCH §7.1 / L-TAG), the second title.
EXPORT_SPEC: List[Dict[str, Any]] = [
    {"name": "dUp", "titles": ["Dist ▲ ATR [L2]", "PARITY S10 dUp"], "kind": "float", "required": True,
     "meaning": "d of T+ (bestUp) in ATR14, unclamped; na when T+ does not exist"},
    {"name": "dDn", "titles": ["Dist ▼ ATR [L2]", "PARITY S10 dDn"], "kind": "float", "required": True,
     "meaning": "d of T- (bestDn)"},
    {"name": "pUp", "titles": ["PARITY S10 pUp", "PARITY S10 pUp [K3·L4]"], "kind": "float", "required": True,
     "meaning": "pPrior(T+) = the frozen prior at d~ (no OE50 shift)"},
    {"name": "pDn", "titles": ["PARITY S10 pDn", "PARITY S10 pDn [K3·L4]"], "kind": "float", "required": True, "meaning": "pPrior(T-)"},
    {"name": "logitUp", "titles": ["PARITY S10 logitUp", "PARITY S10 logitUp [K3·L4]"], "kind": "float", "required": True,
     "meaning": "eta* of T+ (the logit the ring receives), whenever T+ exists (also before warm-up)"},
    {"name": "logitDn", "titles": ["PARITY S10 logitDn", "PARITY S10 logitDn [K3·L4]"], "kind": "float", "required": True, "meaning": "eta* of T-"},
    {"name": "dsUp", "titles": ["Draw Score ▲ [K2·L4]", "PARITY S10 dsUp"], "kind": "int", "required": True,
     "meaning": "DS of T+ (integer 0..100); na for 'DS -' (warm-up, #R < 100) or no T+"},
    {"name": "dsDn", "titles": ["Draw Score ▼ [K2·L4]", "PARITY S10 dsDn"], "kind": "int", "required": True,
     "meaning": "DS of T-"},
    {"name": "ringN", "titles": ["PARITY S10 ringN", "PARITY S10 ringN [L1]"], "kind": "int", "required": True,
     "meaning": "#R = size of the sorted mirror after this bar's update (0 before warm-up)"},
    {"name": "flags", "titles": ["PARITY S10 flags", "PARITY S10 flags [L4]"], "kind": "int", "required": True,
     "meaning": "(leadSide + 1) + 3*apprUp + 6*apprDn + 12*cellResearch + 24*warm"},
    {"name": "eta50", "titles": ["PARITY S10 eta50", "PARITY S10 eta50 [K3·L4]"], "kind": "int", "required": True,
     "meaning": "1000*code(ETA50 up) + code(ETA50 down); code = bars 5..120, 999 '> 120', 0 no target"},
    {"name": "rankViol", "titles": ["PARITY S10 rankViol", "PARITY S10 rankViol [L1]"], "kind": "int", "required": True,
     "meaning": "cumulative count of engine bars on which the within-side rank order != distance order (0)"},
    {"name": "unit", "titles": ["PARITY S10 unit", "PARITY S10 unit [L1]"], "kind": "int", "required": True,
     "meaning": "number of failed S10 unit asserts (0)"},
    {"name": "lvr", "titles": ["PARITY S10 lvr", "lvr [L2]"], "kind": "float", "required": False,
     "meaning": "the lvr the prior used (optional; compared with the S3 reference when present)"},
    {"name": "ftUp", "titles": ["PARITY S10 ftUp"], "kind": "float", "required": False,
     "meaning": "Pi(a, b; H), a = dUp, b = dDn, last bar only (optional)"},
    {"name": "ftNeither", "titles": ["PARITY S10 ftNeither"], "kind": "float", "required": False,
     "meaning": "N = 1 - Pi(a,b) - Pi(b,a), last bar only (optional)"},
]
# The challenger replay plots (MATH F-30b; ARCH §20.2 R-23; usage card §2.2). Required by `check` under
# replay = "require" (the default). A key is the creation key: either ONE exact scalar id per object (title as
# listed) or the triple of R-50 as three plots "<title> keyTk", "<title> kind", "<title> formT" (no hash: R-50).
REPLAY_SPEC: List[Dict[str, Any]] = [
    {"name": "kTUp", "titles": ["PARITY S10 kTUp", "PARITY S10 kTUp [L1]"], "kind": "key", "required": True,
     "meaning": "key of T+ after this bar's update (the exported T sequence); na when T+ does not exist"},
    {"name": "kTDn", "titles": ["PARITY S10 kTDn", "PARITY S10 kTDn [L1]"], "kind": "key", "required": True, "meaning": "key of T-"},
    {"name": "kCUp", "titles": ["PARITY S10 kCUp", "PARITY S10 kCUp [L1]"], "kind": "key", "required": True,
     "meaning": "key of the side's rank-1 ELIGIBLE candidate c (st in {4,5,6,11}, 0.25 <= d <= 6); na: none"},
    {"name": "kCDn", "titles": ["PARITY S10 kCDn", "PARITY S10 kCDn [L1]"], "kind": "key", "required": True, "meaning": "rank-1 key, down"},
    {"name": "pCUp", "titles": ["PARITY S10 pCUp", "PARITY S10 pCUp [K3·L4]"], "kind": "float", "required": True,
     "meaning": "pPrior(c) on this bar; na exactly where kCUp is na"},
    {"name": "pCDn", "titles": ["PARITY S10 pCDn", "PARITY S10 pCDn [K3·L4]"], "kind": "float", "required": True, "meaning": "pPrior(c), down"},
    {"name": "dIncUp", "titles": ["PARITY S10 dIncUp", "PARITY S10 dIncUp [L2]"], "kind": "float", "required": True,
     "meaning": "raw d (ATR14) on this bar of the incumbent (T+ of the previous engine bar) while it is live "
                "(st in {4,5,6,11}); na when there was no incumbent or it was removed this bar"},
    {"name": "dIncDn", "titles": ["PARITY S10 dIncDn", "PARITY S10 dIncDn [L2]"], "kind": "float", "required": True,
     "meaning": "the incumbent's d, down"},
    {"name": "whyUp", "titles": ["PARITY S10 whyUp", "PARITY S10 whyUp [L3]"], "kind": "int", "required": False,
     "meaning": "tgtChgWhy (R-21) on a bar where T+ changes, 0 otherwise (optional)"},
    {"name": "whyDn", "titles": ["PARITY S10 whyDn", "PARITY S10 whyDn [L3]"], "kind": "int", "required": False,
     "meaning": "tgtChgWhy, down (optional)"},
]
KEY_PARTS = ("keyTk", "kind", "formT")           # ARCH §20.2 R-50: key0 = (keyTk, kind, formT), three plots
REPLAY_REQUIRED = [e["name"] for e in REPLAY_SPEC if e["required"]]
REPLAY_COLUMNS = [e["name"] for e in REPLAY_SPEC]
_SPEC = {e["name"]: e for e in EXPORT_SPEC + REPLAY_SPEC}

# compare_pinets mapping of the twin / S10 titles to compute() columns (first accepted title of each entry).
PLOT_MAP: List[Tuple[str, str]] = [(e["titles"][0], e["name"]) for e in EXPORT_SPEC if e["required"]]
OPTIONAL_PLOT_MAP: List[Tuple[str, str]] = [(e["titles"][0], e["name"]) for e in EXPORT_SPEC if not e["required"]]
REPLAY_PLOT_MAP: List[Tuple[str, str]] = [(e["titles"][0], e["name"]) for e in REPLAY_SPEC]
GATED = ["pUp", "pDn", "logitUp", "logitDn", "dsUp", "dsDn", "ringN", "rankViol", "unit"]
EXACT = ["dsUp", "dsDn", "ringN", "flags", "eta50", "rankViol", "unit", "kUp", "kDn", "cell", "warm", "engine",
         "lead", "apprUp", "apprDn", "eta50Up", "eta50Dn"]


# =====================================================================================================
# helpers
# =====================================================================================================
def _f(x: Any) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    return a.reshape(-1) if a.ndim == 0 else a


def _params(params: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    p = dict(PARAMS)
    if params:
        unknown = set(params) - set(PARAMS)
        if unknown:
            raise ValueError(f"unknown params {sorted(unknown)}; known: {sorted(PARAMS)}")
        p.update(params)
    checks = {"phi": ("nr", "exact"), "eta_form": ("dol", "arch"), "compare": ("tv9", "raw"),
              "ds_count": ("raw", "tv9_fix"), "ds_round": ("half_up", "half_even"),
              "ring_window": ("bars", "engine"), "lvr_source": ("docs", "p10", "export"),
              "style": ("Day Trading", "Scalping", "Swing", "Custom"), "mode": tuple(N_CH),
              "retention": ("closed", "open"), "replay": ("require", "auto", "off"),
              "surrogate_challenger": ("off",) + tuple(N_CH)}
    for k, ok in checks.items():
        if p[k] not in ok:
            raise ValueError(f"{k} must be one of {ok}, got {p[k]!r}")
    if p["H"] is not None and int(p["H"]) not in H_GRID + H_CUSTOM:
        raise ValueError(f"H must be one of {H_GRID + H_CUSTOM} (ARCH §17.3), got {p['H']!r}")
    return p


def _cmp(a: Any, op: str, b: Any, compare: str) -> np.ndarray:
    """Pine `a op b` on floats: False where either side is na; nine-digit rounding under 'tv9' (TYPE 414)."""
    if compare == "tv9":
        return rc.cmp9(a, op, b)
    fa, fb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    ok = ~(np.isnan(fa) | np.isnan(fb))
    with np.errstate(invalid="ignore"):
        res = {"<": np.less, "<=": np.less_equal, ">": np.greater, ">=": np.greater_equal,
               "==": np.equal}[op](fa, fb)
    return np.asarray(res & ok, dtype=bool)


# =====================================================================================================
# M17 prior (MATH F-28, F-29; ARCH §8.2)
# =====================================================================================================
def erfc_nr(x: Any) -> np.ndarray:
    """Numerical Recipes erfcc (fractional error < 1.2e-7), the v2 f_erfc that MATH F-28 names for Pine's f_phi.
    Same operation order as MREF.erfc_nr (Horner from the innermost coefficient; numpy's exp may differ from
    math.exp by one ulp). na -> na."""
    x = _f(x)
    z = np.abs(x)
    t = 1.0 / (1.0 + 0.5 * z)
    c = ERFC_NR_COEF
    poly = c[9]
    for k in range(8, 0, -1):
        poly = c[k] + t * poly
    r = t * np.exp(-z * z + c[0] + t * poly)
    with np.errstate(invalid="ignore"):
        return np.where(x >= 0, r, 2.0 - r)


def f_phi(x: Any, phi: str = "nr") -> np.ndarray:
    """Standard normal CDF: 0.5 * erfc(-x / sqrt(2)); erfc = erfc_nr (phi="nr", Pine) or the exact erfc."""
    y = -_f(x) / math.sqrt(2.0)
    if phi == "nr":
        return 0.5 * erfc_nr(y)
    return 0.5 * np.array([math.erfc(v) if v == v else np.nan for v in y])


def f_p0(d: Any, H: float, phi: str = "nr") -> np.ndarray:
    """MATH F-28 / ARCH §8.2 f_p0(d, H) = 2*f_phi(-d / (0.625*sqrt(H))), UNCAPPED; d <= 0 -> 1; na -> na.
    Callers pass d~ for the prior (RT_math M-12). Never v2 f_pot (cap 0.95; per-bar sigma; MATH AI-4)."""
    d = _f(d)
    q = SIGMA1 * math.sqrt(float(H))
    p = 2.0 * f_phi(-d / q, phi)
    with np.errstate(invalid="ignore"):
        return np.where(d <= 0, 1.0, p)


def clamp_d(d: Any) -> np.ndarray:
    """d~ = math.min(math.max(d, 0.25), 6) (ARCH §8.2; Pine math.max/min propagate na)."""
    with np.errstate(invalid="ignore"):
        return np.minimum(np.maximum(_f(d), D_LO), D_HI)


def eta_research(d: Any, lvr: Any) -> np.ndarray:
    """MATH F-29: eta = 1.548 - 1.053 ln d~ - 0.174 (ln d~)^2 - 0.573 lvr (side term 0)."""
    x = np.log(clamp_d(d))
    a, b1, b2, c = RESEARCH
    return a + b1 * x + b2 * x * x + c * _f(lvr)


def sigmoid(eta: Any) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-_f(eta)))


def logit_clamped(p: Any) -> np.ndarray:
    """DOL §9: logit(clamp(p, 1e-6, 1 - 1e-6)) (finite for every prior value; p0 <= 0.971 anyway)."""
    with np.errstate(invalid="ignore"):
        q = np.minimum(np.maximum(_f(p), LOGIT_EPS), 1.0 - LOGIT_EPS)
    return np.log(q / (1.0 - q))


def research_full_curve(d: Any, lvr: Any, side: Any = 0.0, clamp: bool = True) -> np.ndarray:
    """E3 transfer.py's compact form with the full-precision IS coefficients (triage only, ARCH difference 2)."""
    dd = clamp_d(d) if clamp else _f(d)
    x = np.log(dd)
    c = RESEARCH_E3_FULL
    return sigmoid(c["a"] + c["b_logd"] * x + c["b_logd2"] * x * x + c["c_lvr"] * _f(lvr) + c["e_side"] * _f(side))


def prior_asset_class(root: Optional[str], sym_type: Optional[str]) -> str:
    """ARCH §8.2 / MATH F-05 (governing per ARCH §20.2 R-22): the root sets apply only when syminfo.type ==
    "futures" (a stock whose root is CL or ES is OTHER); CRYPTO by syminfo.type == "crypto"; else OTHER."""
    r, ty = str(root or "").upper(), str(sym_type or "")
    if ty == "futures":
        if r in ROOTS_EQIDX:
            return "EQIDX"
        if r in ROOTS_ENERGY:
            return "ENERGY"
        if r in ROOTS_METALS:
            return "METALS"
    if ty == "crypto":
        return "CRYPTO"
    return "OTHER"


def _class_of(const: Mapping[str, Any]) -> str:
    """The prior's asset class of a run (ref_s3_atr.symbol_constants output) by prior_asset_class; OTHER without a
    preset."""
    if not const.get("preset"):
        return "OTHER"
    return prior_asset_class(const.get("syminfo_root"), const.get("syminfo_type"))


def cell_flips(cell: Any, static_research: bool, engine: Any) -> int:
    """ARCH §20.2 R-22: on a RESEARCH chart the cell is evaluated per bar, and a bar whose lvr is na uses p0. The
    number of engine bars, after the first RESEARCH engine bar, whose cell differs from the previous engine bar's
    (the 'flip' counted in Debug; the ring is not emptied). 0 on a NONE chart."""
    if not static_research:
        return 0
    c = np.asarray(cell, dtype=np.int64)[np.asarray(engine, dtype=bool)]
    if not len(c) or not np.any(c == 1):
        return 0
    c = c[int(np.argmax(c == 1)):]
    return int(np.count_nonzero(np.diff(c) != 0))


def prior_cell_static(asset_class: str, tf_seconds: int, H: int) -> bool:
    """ARCH §8.2 / MATH B10.1 without the lvr clause: class in {EQIDX, ENERGY}, chart TF <= 15 min
    (timeframe.in_seconds() <= 900, MATH F-05) and H == 60."""
    return asset_class in EQIDX_ENERGY and int(tf_seconds) <= 900 and int(H) == 60


def prior_cell(static_research: bool, lvr: Any) -> np.ndarray:
    """Per-bar cell: 1 = RESEARCH (static clause and lvr not na), 0 = NONE."""
    lv = _f(lvr)
    return (bool(static_research) & ~np.isnan(lv)).astype(np.int8)


def f_pPrior(d: Any, lvr: Any, research: Any, H: float, phi: str = "nr") -> np.ndarray:
    """The frozen prior of a candidate at distance d (ARCH §8.2): RESEARCH sigmoid(eta) or NONE f_p0(d~, H).
    `research` is a bool scalar or a per-bar array (prior_cell); d na -> na."""
    d = _f(d)
    lv = np.broadcast_to(_f(lvr), d.shape)
    res = np.broadcast_to(np.asarray(research, dtype=bool), d.shape)
    p_res = sigmoid(eta_research(d, np.where(res, lv, 0.0)))
    p_none = f_p0(clamp_d(d), H, phi)
    return np.where(res, p_res, p_none)


def f_eta(d: Any, lvr: Any, research: Any, H: float, phi: str = "nr", form: str = "dol") -> np.ndarray:
    """eta* of a candidate (MATH F-33 as fixed by ARCH §20.2 R-18): logit(clamp(pPrior, 1e-6, 1 - 1e-6)) in both
    cells ("dol", the default; DOL §9); "arch" = the pre-ruling form (RESEARCH eta directly, NONE logit(clamp(p0))),
    within 1e-12 of "dol" (card D4). na where d is na."""
    d = _f(d)
    res = np.broadcast_to(np.asarray(research, dtype=bool), d.shape)
    if form == "dol":
        return logit_clamped(f_pPrior(d, lvr, research, H, phi))
    lv = np.broadcast_to(_f(lvr), d.shape)
    e_res = eta_research(d, np.where(res, lv, 0.0))
    e_none = logit_clamped(f_p0(clamp_d(d), H, phi))
    return np.where(res, e_res, e_none)


def auto_horizon(tf_seconds: int, style: str = "Day Trading") -> int:
    """ARCH §17.2/§17.3 Horizon Auto: 60; 20 on 15m-30m charts in the Day Trading style (the default style)."""
    if style == "Day Trading" and 900 <= int(tf_seconds) <= 1800:
        return 20
    return 60


def resolve_horizon(h_input: Optional[int], tf_seconds: int, style: str = "Day Trading") -> int:
    """The effective H (ARCH §17.3 with RT_pine P-19; BUILD_PLAN S10 "Add inputs"): None = Auto (auto_horizon);
    5 and 10 sit in the one constant options list but take effect only in the Custom style, otherwise the chart uses
    20 (with the amber note); every other grid value is used as selected."""
    if h_input is None:
        return auto_horizon(tf_seconds, style)
    h = int(h_input)
    if h in H_CUSTOM and style != "Custom":
        return 20
    return h


def derived_constants(H: int) -> Dict[str, Any]:
    """ARCH §17.3 per-H constants that S10 declares (W_blk and the anchors are S11/S12's, not computed here)."""
    S_p = max(1, int(math.floor(H / 12.0 + 0.5)))           # math.round(H/12), ties up (MATHD 312)
    return {"H": int(H), "S_p": S_p, "W_g": 33 * int(H), "W_cal": max(10_000, 1_300 * S_p),
            "d_app": 0.33 * float(H) ** 0.57, "shock_window": int(math.ceil(H / 4.0)),
            "invalidated_display": int(math.ceil(H / 6.0)),
            "p0_half_distance": 0.6744897501960817 * SIGMA1 * math.sqrt(H)}


def d_half(research: bool, lvr: float, H: int) -> float:
    """DOL §8.5 / N11: the distance where the active prior crosses 0.5. RESEARCH: the larger root of
    a + c*lvr + b1*L + b2*L^2 = 0, d = clamp(e^L, 0.25, 6); NONE: 0.42156*sqrt(H)."""
    if research:
        a, b1, b2, c = RESEARCH
        k = a + c * float(lvr)
        disc = b1 * b1 - 4.0 * b2 * k
        L = (-b1 - math.sqrt(disc)) / (2.0 * b2)
        return float(min(max(math.exp(L), D_LO), D_HI))
    return 0.6744897501960817 * SIGMA1 * math.sqrt(H)


def eta50(d: Any, phi: str = "nr", compare: str = "tv9") -> np.ndarray:
    """MATH F-35 / DOL §10.6: the smallest grid H' with f_p0(d~, H') >= 0.5; ETA_GT120 (-1) for "> 120 bars";
    na where d is na (no target). Returned as float (na-capable)."""
    dt = clamp_d(d)
    out = np.full(dt.shape, np.nan)
    done = np.isnan(dt)
    for h in ETA_GRID:
        hit = _cmp(f_p0(dt, h, phi), ">=", 0.5, compare) & ~done
        out[hit] = h
        done |= hit
    out[~done] = ETA_GT120
    return out


def eta50_code(e: Any) -> np.ndarray:
    """EXPORT_SPEC code of one ETA50 value: bars, 999 for '> 120', 0 for no target."""
    e = _f(e)
    return np.where(np.isnan(e), ETA_CODE_NONE, np.where(e == ETA_GT120, ETA_CODE_GT120, e)).astype(np.int64)


def pack_eta50(e_up: Any, e_dn: Any) -> np.ndarray:
    return 1000 * eta50_code(e_up) + eta50_code(e_dn)


# =====================================================================================================
# First-touch race (MATH F-34; ARCH §8.5; RT_math M-23) and survival
# =====================================================================================================
def race_pi(a: float, b: float, H: float, s: float = SIGMA1) -> float:
    """Pi(a, b; H) = P(+a reached before -b and within H), zero drift, v2 f_raceH term rule (MATH F-34)."""
    a, b, H = float(a), float(b), float(H)
    if a != a or b != b:
        return float("nan")
    if a <= 0:
        return 1.0
    if b <= 0:
        return 0.0
    if H <= 0:
        return 0.0
    L = a + b
    pinf = b / L
    nX = L / (math.pi * s) * math.sqrt(80.0 / H)
    nT = 400 if nX >= 400.0 else max(12, int(math.ceil(nX)))
    tail = 0.0
    for n in range(1, nT + 1):
        lam = 0.5 * (n * math.pi * s / L) ** 2
        c = 2.0 / (n * math.pi) * (1.0 if n % 2 == 1 else -1.0) * math.sin(n * math.pi * b / L)
        tail += c * math.exp(-lam * H)
    return min(max(pinf - tail, 0.0), pinf)


def race_triple(a: float, b: float, H: float) -> Dict[str, float]:
    """The joint triple shown in Detailed (ARCH §8.5 after RT_math M-23): up first, down first, neither within H
    (sums to 1), plus P_up of races decided (Debug only)."""
    up, dn = race_pi(a, b, H), race_pi(b, a, H)
    nei = 1.0 - up - dn
    dec = up + dn
    return {"up": up, "dn": dn, "neither": nei, "p_up_decided": up / dec if dec > 0 else float("nan")}


def survival(a: float, b: float, k: float) -> float:
    """N(k) = 1 - Pi(a,b;k) - Pi(b,a;k) (MATH F-58 form used by F-34's 'neither')."""
    if k <= 0:
        return 1.0
    return max(0.0, 1.0 - race_pi(a, b, k) - race_pi(b, a, k))


# =====================================================================================================
# Leading destination, Approaching, export packing
# =====================================================================================================
def lead_side(p_up: Any, p_dn: Any, compare: str = "tv9") -> np.ndarray:
    """F-31 / DOL §8.4: +1 if T+ exists and (no T- or pUp > pDn + 1e-6); -1 mirrored; else 0."""
    pu, pd_ = _f(p_up), _f(p_dn)
    hu, hd = ~np.isnan(pu), ~np.isnan(pd_)
    up = hu & (~hd | _cmp(pu, ">", pd_ + LEAD_EPS, compare))
    dn = hd & (~hu | _cmp(pd_, ">", pu + LEAD_EPS, compare))
    return np.where(up, 1, np.where(dn, -1, 0)).astype(np.int64)


def approaching(p: Any, compare: str = "tv9", d: Any = None, d_app: Optional[float] = None) -> np.ndarray:
    """F-32 / ARCH §8.3: pPrior(T) >= 0.5 (False where there is no target). With d and d_app given, the
    d <= 0.33*H^0.57 clause applies as a guard where pPrior is na only (ARCH §20.2 R-17); it never binds, because
    d is na wherever pPrior is (MATH AI-7), and approach_guard_bound() counts the bars where it would."""
    a = _cmp(_f(p), ">=", 0.5, compare)
    if d is None or d_app is None:
        return a
    return a | approach_guard_bound(p, d, d_app, compare)


def approach_guard_bound(p: Any, d: Any, d_app: float, compare: str = "tv9") -> np.ndarray:
    """The bars on which R-17's guard decides Approaching: pPrior na and d <= d_app (counted; expected none)."""
    pp, dd = _f(p), _f(d)
    return np.isnan(pp) & _cmp(dd, "<=", float(d_app), compare)


# =====================================================================================================
# Best target per side: retention and the challenger (MATH F-30b; ARCH §8.3; DOL §8.3; ARCH §20.2 R-16, R-21, R-23)
# =====================================================================================================
class Target(NamedTuple):
    """One object as challenger_step sees it. key: the creation key (the R-50 triple (keyTk, kind, formT)) or any
    exact scalar id, never a hash; p: pPrior on this bar at d~. For the incumbent also: d, its raw distance on this
    bar (na when it was removed); st, its state after this bar's lifecycle (None = not given: live iff d is not na);
    why_gone, the lifecycle cause when removed (2 lifecycle, 3 ejected, 4 trimmed; None = not given)."""
    key: Any
    p: float
    d: float = float("nan")
    st: Optional[int] = None
    why_gone: Optional[int] = None


class StepOut(NamedTuple):
    """challenger_step's result: T (a Target or None), the stored challenger key, the counter, and the tgtChgWhy
    code of this bar (0 = T unchanged; 1 first target; 5 band; 6 challenger; the incumbent's why_gone when removed,
    WHY_REMOVED (-1, 'one of 2, 3, 4') when the caller gave no cause)."""
    T: Optional[Target]
    chKey: Any
    ch: int
    why: int


def retained(d: Any, st: Optional[int] = None, retention: str = "closed", compare: str = "tv9") -> bool:
    """ARCH §20.2 R-16 (DOL §8.3; ARCH §8.3): the incumbent stays T while st in {4, 5, 6, 11} and 0 <= d <= 6.6,
    d = 0 included (a level at d = 0 is touched, not traded); d na is not retained. st None = the caller's object is
    live. retention = "open" is the pre-ruling DOL §8.3 band 0 < d <= 6.6 (triage and negative controls only).
    Pine operators (nine-digit rounding under "tv9")."""
    if st is not None and int(st) not in LIVE_STATES:
        return False
    x = float("nan") if d is None else float(d)
    if x != x:
        return False
    lo = ">=" if retention == "closed" else ">"
    return bool(_cmp([x], lo, [RETAIN_LO], compare)[0]) and bool(_cmp([x], "<=", [RETAIN_HI], compare)[0])


def challenger_step(incumbent: Optional[Target], cand: Optional[Target], chKey: Any, ch: int, nCh: int, *,
                    compare: str = "tv9", retention: str = "closed") -> StepOut:
    """MATH F-30b, the challenger update as a pure function (ARCH §20.2 R-23; DOL §8.3), at one engine bar, one side:
      1. incumbent gone (none, removed this bar, or not retained, R-16): T <- c, kappa <- none, ch <- 0;
      2. else if c != T and pPrior(c) > pPrior(T) + 1e-6: ch <- (key(c) == kappa ? ch + 1 : 1), kappa <- key(c);
         if ch >= n_ch then T <- c, kappa <- none, ch <- 0;
      3. otherwise ch <- 0, kappa <- none.
    incumbent: T of the previous engine bar evaluated on this bar (Target with p, d and optionally st/why_gone) or
    None; cand: the side's rank-1 eligible candidate c (Target(key, p)) or None; chKey/ch: the stored kappa and
    counter; nCh: N_CH[mode]. No other state. The `why` code is R-21's for the change made on this bar."""
    inc, c = incumbent, cand
    keep, live = False, False
    if inc is not None:
        live = (int(inc.st) in LIVE_STATES) if inc.st is not None else (inc.d == inc.d)
        keep = live and retained(inc.d, None, retention, compare)
    if inc is None or not keep:
        if inc is None:
            why = WHY_FIRST if c is not None else 0
        elif live:
            why = WHY_BAND
        else:
            why = int(inc.why_gone) if inc.why_gone is not None else WHY_REMOVED
        return StepOut(c, None, 0, why)
    if c is not None and c.key != inc.key and bool(_cmp([c.p], ">", [inc.p + LEAD_EPS], compare)[0]):
        n = ch + 1 if (chKey is not None and c.key == chKey) else 1
        if n >= int(nCh):
            return StepOut(c, None, 0, WHY_CHALLENGER)
        return StepOut(inc, c.key, n, 0)
    return StepOut(inc, None, 0, 0)


def challenger_replay(kT: Sequence[Any], kC: Sequence[Any], pC: Any, dInc: Any, pInc: Any, engine: Any, nCh: int,
                      *, compare: str = "tv9", retention: str = "closed", seed: bool = False) -> Dict[str, Any]:
    """The R-23 replay of an exported T sequence (one side). On every engine bar t the incumbent is the EXPORTED T
    of the previous engine bar (key kT), evaluated with the exported dInc[t] (na = removed or none) and its prior
    pInc[t] (the caller computes it from dInc at d~); the candidate is (kC[t], pC[t]); kappa and ch are the
    replay's own. challenger_step gives T(t), which must equal kT[t]. The replay continues from the exported T, so
    a mismatch does not cascade. seed=False: the run starts at bar_index 0 (no incumbent before the first engine
    bar); seed=True: the first engine bar's exported T is taken as given and the next nCh engine bars are not
    gated (kappa and ch before the export are unknown). Contract violations: dInc present without an incumbent, or
    a candidate key without pPrior (and the reverse). Returns per-bar replayed keys and why codes (-9 off-engine)
    and the mismatch / contract / ungated bar lists."""
    eng = np.asarray(engine, dtype=bool)
    n = len(eng)
    pc, di, pi = _f(pC), _f(dInc), _f(pInc)
    out_T: List[Any] = [None] * n
    why = np.full(n, -9, dtype=np.int64)
    inc_key: Any = None
    chKey: Any = None
    ch = 0
    mism: List[int] = []
    contract: List[int] = []
    ungated: List[int] = []
    started = not seed
    grace = 0
    for t in range(n):
        if not eng[t]:
            continue
        if not started:
            inc_key, started, grace = kT[t], True, int(nCh)
            out_T[t], why[t] = kT[t], 0
            ungated.append(t)
            continue
        if inc_key is None:
            inc = None
            if di[t] == di[t]:
                contract.append(t)
        else:
            inc = Target(inc_key, float(pi[t]), float(di[t]))
        if (kC[t] is None) != (pc[t] != pc[t]):
            contract.append(t)
        c = None if kC[t] is None else Target(kC[t], float(pc[t]))
        s = challenger_step(inc, c, chKey, ch, nCh, compare=compare, retention=retention)
        chKey, ch = s.chKey, s.ch
        out_T[t] = None if s.T is None else s.T.key
        why[t] = s.why
        if out_T[t] != kT[t]:
            if grace > 0:
                ungated.append(t)
            else:
                mism.append(t)
        grace = max(0, grace - 1)
        inc_key = kT[t]
    return {"T": out_T, "why": why, "mismatch": mism, "contract": sorted(set(contract)), "ungated": ungated}


def _keys(a: Any) -> List[Any]:
    """A scalar key column as replay keys: na -> None, else the float itself (exact)."""
    return [None if (v is None or v != v) else float(v) for v in _f(a)]


def replay_side(kT: Sequence[Any], kC: Sequence[Any], pC: Any, dInc: Any, lvr: Any, cell: Any, H: int,
                engine: Any, nCh: int, *, phi: str = "nr", compare: str = "tv9", retention: str = "closed",
                seed: bool = False) -> Dict[str, Any]:
    """challenger_replay with the incumbent's prior computed here: pInc = f_pPrior(dInc at d~, lvr, cell, H) on the
    bar (the same formula as every exported prior). Adds the threshold-sensitive bars (|pC - pInc - 1e-6| <= 1e-9:
    the lead test could flip under another operator rounding) and the incumbents kept at d = 0 (where the pre-R-16
    band 0 < d would have dropped them)."""
    pInc = f_pPrior(dInc, lvr, np.asarray(cell, dtype=bool), H, phi)
    r = challenger_replay(kT, kC, pC, dInc, pInc, engine, nCh, compare=compare, retention=retention, seed=seed)
    eng = np.asarray(engine, dtype=bool)
    pc, di = _f(pC), _f(dInc)
    with np.errstate(invalid="ignore"):
        sens = eng & (np.abs(pc - (pInc + LEAD_EPS)) <= 1e-9)
    idx = np.flatnonzero(eng)
    prev = {int(t): (kT[int(idx[i - 1])] if i > 0 else None) for i, t in enumerate(idx)}
    d0 = [int(t) for t in idx if di[t] == 0.0 and prev[int(t)] is not None and kT[t] == prev[int(t)]]
    r["threshold_sensitive"] = np.flatnonzero(sens).tolist()
    r["kept_at_d0"] = d0
    r["pInc"] = pInc
    return r


def _challenger_diag(chal: Mapping[str, Mapping[str, np.ndarray]], engine: np.ndarray, sc: str,
                     lvr: Any, cell: Any, H: int, p: Mapping[str, Any]) -> Dict[str, Any]:
    """compute()'s challenger statistics per side: T changes by tgtChgWhy, bars on which T is not the rank-1
    candidate, retained out-of-band bars (d < 0.25 or > 6, R-15/R-16), incumbents kept at d = 0 (R-16), and the
    self-replay (0 mismatches expected under BALANCED/FAST; the memoryless stream fails it by design), plus what
    the pre-R-16 open band would change."""
    out: Dict[str, Any] = {"stream": sc}
    eng = np.asarray(engine, dtype=bool)
    for s in ("Up", "Dn"):
        c = chal[s]
        kT, kC = _keys(c["kT"]), _keys(c["kC"])
        why = np.asarray(c["why"])[eng]
        dT = _f(c["dT"])[eng]
        nch = N_CH.get(sc, 2)
        rep = replay_side(kT, kC, c["pC"], c["dInc"], lvr, cell, H, eng, nch, phi=p["phi"], compare=p["compare"],
                          retention=p["retention"])
        rep_open = replay_side(kT, kC, c["pC"], c["dInc"], lvr, cell, H, eng, nch, phi=p["phi"],
                               compare=p["compare"], retention="open")
        with np.errstate(invalid="ignore"):
            oob = ~np.isnan(dT) & ((dT < D_LO) | (dT > D_HI))
        out[s] = {
            "changes_by_why": {str(int(w)): int(np.count_nonzero(why == w)) for w in sorted(set(why.tolist()))
                               if w > 0},
            "t_not_rank1_bars": int(sum(1 for t in np.flatnonzero(eng) if kT[t] != kC[t])),
            "retained_out_of_band_bars": int(np.count_nonzero(oob)),
            "kept_at_d0_bars": len(rep["kept_at_d0"]),
            "self_replay_n_ch": nch,
            "self_replay_mismatch": len(rep["mismatch"]), "self_replay_contract": len(rep["contract"]),
            "open_band_replay_mismatch": len(rep_open["mismatch"]),
            "threshold_sensitive_bars": len(rep["threshold_sensitive"]),
        }
    return out


def pack_flags(lead: Any, appr_up: Any, appr_dn: Any, cell: Any, warm: Any) -> np.ndarray:
    """EXPORT_SPEC `flags` = (leadSide + 1) + 3*apprUp + 6*apprDn + 12*cellResearch + 24*warm (0..47)."""
    return ((np.asarray(lead, dtype=np.int64) + 1) + 3 * np.asarray(appr_up, dtype=np.int64)
            + 6 * np.asarray(appr_dn, dtype=np.int64) + 12 * np.asarray(cell, dtype=np.int64)
            + 24 * np.asarray(warm, dtype=np.int64))


def unpack_flags(flags: Any) -> Dict[str, np.ndarray]:
    f = np.asarray(flags, dtype=np.float64)
    ok = ~np.isnan(f)
    v = np.where(ok, f, 0).astype(np.int64)
    out = {"lead": v % 3 - 1, "apprUp": (v // 3) % 2, "apprDn": (v // 6) % 2, "cell": (v // 12) % 2,
           "warm": (v // 24) % 2}
    return {k: np.where(ok, x, -9) for k, x in out.items()}


# =====================================================================================================
# Draw Score (ARCH §8.4; MATH F-33; DOL §9)
# =====================================================================================================
def bs_leftmost(a: Sequence[float], v: float) -> int:
    """array.binary_search_leftmost per ARR line 84: first equal index if found; else the last index whose value
    is < v, or 0 if v is below the first element (so it is 'count of smaller values - 1' when v is absent)."""
    n = len(a)
    if n == 0:
        return 0                                    # DOCS-SILENT on an empty array; the Pine forms guard n == 0
    i = bisect.bisect_left(a, v)
    if i < n and a[i] == v:
        return i
    return max(i - 1, 0)


def bs_rightmost(a: Sequence[float], v: float) -> int:
    """array.binary_search_rightmost per ARR line 141: last equal index if found; else the first index whose value
    is > v, or size if v is above the last element."""
    n = len(a)
    j = bisect.bisect_right(a, v)
    if j > 0 and a[j - 1] == v:
        return j - 1
    return j


def count_le(sorted_vals: Sequence[float], v: float, how: str = "raw") -> int:
    """#{x <= v}. 'raw' = the definition (bisect_right). 'tv9_fix' = DOL §9's Pine form r = rightmost(m, v);
    c = (r < n and m[r] <= v) ? r + 1 : r with the operator's nine-digit rounding (TYPE 414)."""
    if how == "raw":
        return bisect.bisect_right(sorted_vals, v)
    n = len(sorted_vals)
    r = bs_rightmost(sorted_vals, v)
    if r < n and bool(rc.cmp9(np.array([sorted_vals[r]]), "<=", np.array([v]))[0]):
        return r + 1
    return r


def ds_round(c: int, n: int, how: str = "half_up") -> int:
    """math.round(100.0 * c / n): (100*c)/n in double (exact at the .5 ties), ties round up (MATHD 312)."""
    x = 100.0 * c / n
    if how == "half_even":
        return int(round(x))
    return int(math.floor(x + 0.5))


def _push_mask(eta: np.ndarray, warm: np.ndarray, engine: np.ndarray) -> np.ndarray:
    return warm & engine & ~np.isnan(eta)


def draw_score_bruteforce(eta_up: Any, eta_dn: Any, warm: Any, engine: Any, *, ring_bars: int = 500,
                          ds_min: int = 100, include_current: bool = True, window: str = "bars",
                          count: str = "raw", rounding: str = "half_up", near_tol: float = 1e-9
                          ) -> Dict[str, Any]:
    """The card's brute force: for every bar t, the ring is every pushed logit of the last `ring_bars` bars
    (window 'bars': bar_index in [t - ring_bars + 1, t]; 'engine': the last ring_bars engine bars), a value being
    pushed on warm engine bars where its side has a target; DS_s = round(100 * #{x <= eta_s,t} / #R) when the bar
    is a warm engine bar, eta_s,t exists and #R >= ds_min, else na. include_current=False uses the ring as of the
    end of bar t - 1 (triage). Returns per-bar ds_up, ds_dn (float, na-capable), ring_n (int), and diagnostics:
    exact ties (another ring value equals v), near ties (|x - v| <= near_tol * max(1, |v|), x != v), half ties
    ((100*c) % n == n/2), and tv9_fix differences."""
    eu, ed = _f(eta_up), _f(eta_dn)
    w = np.asarray(warm, dtype=bool)
    e = np.asarray(engine, dtype=bool)
    n_bars = len(eu)
    pu, pdn = _push_mask(eu, w, e), _push_mask(ed, w, e)
    ds_up = np.full(n_bars, np.nan)
    ds_dn = np.full(n_bars, np.nan)
    ring_n = np.zeros(n_bars, dtype=np.int64)
    diag = {"exact_tie_bars": 0, "exact_tie_values": 0, "near_tie_bars": [], "half_tie_bars": 0,
            "tv9_fix_differs_bars": [], "ds_bars": 0, "first_ds_bar": None}
    if window == "engine":
        eng_idx = np.flatnonzero(e)
        ordinal = np.full(n_bars, -1, dtype=np.int64)
        ordinal[eng_idx] = np.arange(len(eng_idx))
    vals_u = np.where(pu, eu, np.nan)
    vals_d = np.where(pdn, ed, np.nan)
    for t in range(n_bars):
        if window == "bars":
            hi = t + 1 if include_current else t
            lo = max(0, t - ring_bars + 1) if include_current else max(0, t - ring_bars)
            seg_u, seg_d = vals_u[lo:hi], vals_d[lo:hi]
        else:
            if e[t]:
                k = ordinal[t]
                hi_k = k + 1 if include_current else k
                lo_k = max(0, k - ring_bars + 1) if include_current else max(0, k - ring_bars)
                idx = eng_idx[lo_k:hi_k]
            else:
                prev = eng_idx[eng_idx < t]
                idx = prev[-ring_bars:]
            seg_u, seg_d = vals_u[idx], vals_d[idx]
        ring = np.concatenate([seg_u[~np.isnan(seg_u)], seg_d[~np.isnan(seg_d)]])
        nR = len(ring)
        ring_n[t] = nR
        if not (w[t] and e[t]) or nR < ds_min:
            continue
        srt = None
        for v, out in ((eu[t], ds_up), (ed[t], ds_dn)):
            if v != v:
                continue
            c_raw = int(np.count_nonzero(ring <= v))
            # Pine's equality fix with a nine-digit `<=` (DOL §9 form): counted always, used under "tv9_fix"
            if srt is None:
                srt = np.sort(ring).tolist()
            c9 = count_le(srt, float(v), "tv9_fix")
            if c9 != c_raw:
                diag["tv9_fix_differs_bars"].append(t)
            c = c9 if count == "tv9_fix" else c_raw
            eq = int(np.count_nonzero(ring == v))
            if eq > (1 if include_current else 0):
                diag["exact_tie_bars"] += 1
                diag["exact_tie_values"] += eq - (1 if include_current else 0)
            near = np.abs(ring - v) <= near_tol * max(1.0, abs(v))
            if np.any(near & (ring != v)):
                diag["near_tie_bars"].append(t)
            if (100 * c) % nR * 2 == nR:
                diag["half_tie_bars"] += 1
            out[t] = ds_round(c, nR, rounding)
            diag["ds_bars"] += 1
            if diag["first_ds_bar"] is None:
                diag["first_ds_bar"] = t
    diag["near_tie_bars"] = sorted(set(diag["near_tie_bars"]))
    diag["tv9_fix_differs_bars"] = sorted(set(diag["tv9_fix_differs_bars"]))
    return {"ds_up": ds_up, "ds_dn": ds_dn, "ring_n": ring_n, "diag": diag}


def draw_score_mirror(eta_up: Any, eta_dn: Any, warm: Any, engine: Any, *, ring_bars: int = 500,
                      ds_min: int = 100, search: str = "rightmost", rounding: str = "half_up",
                      skipped_slot: str = "empty") -> Dict[str, Any]:
    """A second, independent implementation: ARCH §8.4's Pine algorithm, step by step. Two slot arrays of
    ring_bars by bar_index % ring_bars; on each warm engine bar remove the slot values leaving the ring (search the
    first equal element with bs_leftmost, then remove), store the new values and insert them at
    bs_rightmost; count with search = 'rightmost' (DOL §9: r = rightmost(m, v); c = (r < n and m[r] <= v) ?
    r + 1 : r) or 'leftmost' (the defect DOL AI-6 names: c = leftmost(m, v) + 1).
    skipped_slot = "empty" (ARCH §20.2 R-18, the default): on a warm bar on which the engine does not run, the
    slot's old values leave the mirror and the slot is set to na, so the mirror equals the brute force's 'bars'
    window on every bar; "stale" (the pre-ruling algorithm, card D8): such a bar leaves its slot in place."""
    eu, ed = _f(eta_up), _f(eta_dn)
    w = np.asarray(warm, dtype=bool)
    e = np.asarray(engine, dtype=bool)
    n_bars = len(eu)
    slot_u = [float("nan")] * ring_bars
    slot_d = [float("nan")] * ring_bars
    m: List[float] = []
    ds_up = np.full(n_bars, np.nan)
    ds_dn = np.full(n_bars, np.nan)
    ring_n = np.zeros(n_bars, dtype=np.int64)
    for t in range(n_bars):
        if w[t] and (e[t] or skipped_slot == "empty"):
            k = t % ring_bars
            news = (eu[t], ed[t]) if e[t] else (float("nan"), float("nan"))
            for slot, new in ((slot_u, news[0]), (slot_d, news[1])):
                old = slot[k]
                if old == old:
                    i = bs_leftmost(m, old)
                    if i < len(m) and m[i] == old:
                        m.pop(i)
                slot[k] = new
                if new == new:
                    j = bs_rightmost(m, new) if m else 0
                    m.insert(j, float(new))
        n = len(m)
        ring_n[t] = n
        if not (w[t] and e[t]) or n < ds_min:
            continue
        for v, out in ((eu[t], ds_up), (ed[t], ds_dn)):
            if v != v:
                continue
            if search == "rightmost":
                r = bs_rightmost(m, v)
                c = r + 1 if (r < n and m[r] <= v) else r
            else:
                c = bs_leftmost(m, v) + 1
            out[t] = ds_round(c, n, rounding)
    return {"ds_up": ds_up, "ds_dn": ds_dn, "ring_n": ring_n}


# =====================================================================================================
# Surrogate target stream (real-data runs and the Pine twin; NOT the APEX candidate set)
# =====================================================================================================
def surrogate_pool(high: Any, low: Any, close: Any, atr14: Any, lookbacks: Sequence[int] = (10, 30, 90, 270),
                   compare: str = "tv9") -> Dict[str, np.ndarray]:
    """Per side K = len(lookbacks) levels: up_k = ta.highest(high, L_k)[1], dn_k = ta.lowest(low, L_k)[1]
    (refcommon.highest/lowest + shift); d_up = (up_k - close)/A, d_dn = (close - dn_k)/A; eligible when
    0.25 <= d <= 6 (operator compare). Returns n x K matrices dUp, dDn, eligUp, eligDn and the levels."""
    h, l, c, A = _f(high), _f(low), _f(close), _f(atr14)
    ups, dns = [], []
    for L in lookbacks:
        ups.append(rc.shift(rc.highest(h, int(L)), 1))
        dns.append(rc.shift(rc.lowest(l, int(L)), 1))
    U, D = np.column_stack(ups), np.column_stack(dns)
    with np.errstate(invalid="ignore", divide="ignore"):
        dU = (U - c[:, None]) / A[:, None]
        dD = (c[:, None] - D) / A[:, None]
    eU = _cmp(dU, ">=", D_LO, compare) & _cmp(dU, "<=", D_HI, compare)
    eD = _cmp(dD, ">=", D_LO, compare) & _cmp(dD, "<=", D_HI, compare)
    return {"lvlUp": U, "lvlDn": D, "dUp": dU, "dDn": dD, "eligUp": eU, "eligDn": eD}


def select_best(d: np.ndarray, elig: np.ndarray, p: np.ndarray) -> Dict[str, np.ndarray]:
    """Within-side rank (F-30; DOL §8.2): eligible candidates by pPrior descending, ties by smaller d, then smaller
    k. Returns best d / k / p per bar (na / -1 when none) and a per-bar rank-order violation flag: a pair i, j of
    eligible candidates with p_i > p_j but d_i > d_j (rank order != distance order)."""
    n, K = d.shape
    best_d = np.full(n, np.nan)
    best_p = np.full(n, np.nan)
    best_k = np.full(n, -1, dtype=np.int64)
    viol = np.zeros(n, dtype=bool)
    for t in range(n):
        ks = [k for k in range(K) if elig[t, k]]
        if not ks:
            continue
        ks.sort(key=lambda k: (-p[t, k], d[t, k], k))
        best_k[t] = ks[0]
        best_d[t] = d[t, ks[0]]
        best_p[t] = p[t, ks[0]]
        for i in ks:
            for j in ks:
                if p[t, i] > p[t, j] and d[t, i] > d[t, j]:
                    viol[t] = True
    return {"d": best_d, "p": best_p, "k": best_k, "viol": viol}


def surrogate_challenger(side: int, lvl: np.ndarray, best: Mapping[str, np.ndarray], high: Any, low: Any,
                         close: Any, atr14: Any, engine: Any, lvr: Any, cell: Any, H: int, n_ch: int, *,
                         phi: str = "nr", compare: str = "tv9", retention: str = "closed",
                         memoryless: bool = False) -> Dict[str, np.ndarray]:
    """The surrogate stream's best target T per side under MATH F-30b (ARCH §20.2 R-23; module docstring). A
    surrogate object is a price level P (its key). The incumbent (T of the previous engine bar) is removed this bar
    (tgtChgWhy 2) when the window high (side +1) / low (side -1) of the bars since the previous engine bar trades
    strictly through P; otherwise its d is the raw (P - close)/A or (close - P)/A of this bar, its prior is
    f_pPrior at d~ and this bar's lvr and cell, and challenger_step decides with the rank-1 candidate c of
    select_best (`best`; its key = lvl[t, k]). memoryless=True is the pre-R-23 stream (T = c on every engine bar),
    whose replay columns are written too (a negative control for `check`). Off-engine bars: na outputs, state kept.
    Returns per bar: kT, kC, pC, dInc (na: no incumbent or removed), why (tgtChgWhy, 0 unchanged, -9 off engine;
    compute() writes na there), dT (the raw d of T)."""
    h, l, c, A = _f(high), _f(low), _f(close), _f(atr14)
    eng = np.asarray(engine, dtype=bool)
    lv, ce = _f(lvr), np.asarray(cell, dtype=bool)
    n = len(c)
    out = {k: np.full(n, np.nan) for k in ("kT", "kC", "pC", "dInc", "dT")}
    why = np.full(n, -9, dtype=np.int64)
    inc_key: Optional[float] = None
    ch_key: Any = None
    ch = 0
    win = float("nan")
    for t in range(n):
        x = h[t] if side > 0 else l[t]
        win = x if win != win else (max(win, x) if side > 0 else min(win, x))
        if not eng[t]:
            continue
        k = int(best["k"][t])
        cand = Target(float(lvl[t, k]), float(best["p"][t])) if k >= 0 else None
        inc = None
        d_inc = float("nan")
        if inc_key is not None:
            through = bool(_cmp([win], ">" if side > 0 else "<", [inc_key], compare)[0])
            if not through:
                d_inc = (inc_key - c[t]) / A[t] if side > 0 else (c[t] - inc_key) / A[t]
            p_inc = float(f_pPrior([d_inc], [lv[t]], bool(ce[t]), H, phi)[0])
            inc = Target(inc_key, p_inc, d_inc, None, WHY_LIFECYCLE if through else None)
        if memoryless:
            # T = c; the why of a change is the incumbent's fate, or 7 (unexplained: no F-30b rule made it)
            T = cand
            if (None if T is None else T.key) == inc_key:
                w = 0
            elif inc is None:
                w = WHY_FIRST
            elif inc.why_gone is not None:
                w = inc.why_gone
            elif not retained(d_inc, None, retention, compare):
                w = WHY_BAND
            else:
                w = WHY_UNEXPLAINED
            ch_key, ch = None, 0
        else:
            s = challenger_step(inc, cand, ch_key, ch, n_ch, compare=compare, retention=retention)
            T, w, ch_key, ch = s.T, s.why, s.chKey, s.ch
        out["kC"][t] = np.nan if cand is None else cand.key
        out["pC"][t] = np.nan if cand is None else cand.p
        out["dInc"][t] = d_inc
        out["kT"][t] = np.nan if T is None else T.key
        out["dT"][t] = np.nan if T is None else (float(best["d"][t]) if T is cand else d_inc)
        why[t] = w
        inc_key = None if T is None else float(T.key)
        win = float("nan")
    out["why"] = why
    return out


# =====================================================================================================
# Unit asserts (the S10 card)
# =====================================================================================================
def _bisect_cross(f, lo: float, hi: float, target: float = 0.5) -> float:
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) >= target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


BS_UNIT_ARRAY = (1.0, 2.0, 2.0, 3.0)
BS_UNIT_CASES = (("absent", 2.5, 3, 3), ("duplicates", 2.0, 2, 3), ("below the first", 0.5, 0, 0),
                 ("above the last", 4.0, 4, 4))          # (case, v, rightmost per ARR line 141, #{x <= v})


def unit_asserts(phi: str = "nr") -> List[Dict[str, Any]]:
    """The S10 card asserts U1-U4, plus U5 = ARCH §20.2 R-18's PineTS unit test of array.binary_search_rightmost
    (value absent, duplicates, below the first element, above the last) with the equality fix, computed here, with
    the Pine assert forms the usage card gives the writer. U2 uses ARCH §20.2 R-37's 0.42156*sqrt(H)."""
    out: List[Dict[str, Any]] = []
    fr = lambda dd: float(f_pPrior([dd], [0.0], True, 60, phi)[0])           # noqa: E731
    x = _bisect_cross(fr, 0.25, 6.0)
    out.append({"id": "U1", "what": "RESEARCH curve (lvr = 0) crosses 0.5 at 3.40 ATR", "value": x,
                "pass": round(x, 2) == 3.40 and fr(3.395) > 0.5 > fr(3.405),
                "pine": "f_pPrior(3.395, 0.0) > 0.5 and f_pPrior(3.405, 0.0) < 0.5   (RESEARCH cell)"})
    ratios, ok = {}, True
    for H in H_CUSTOM + H_GRID:
        fp = lambda dd, H=H: float(f_p0([dd], H, phi)[0])                     # noqa: E731
        r = _bisect_cross(fp, 0.01, 50.0) / math.sqrt(H)
        ratios[H] = r
        ok &= round(r, 5) == 0.42156 and fp(0.42151 * math.sqrt(H)) > 0.5 > fp(0.42161 * math.sqrt(H))
    out.append({"id": "U2", "what": "p0 crosses 0.5 at 0.42156*sqrt(H) (every grid H, 5 and 10 included; R-37)",
                "value": ratios, "pass": bool(ok),
                "pine": "for each H: f_p0(0.42151*math.sqrt(H), H) > 0.5 and f_p0(0.42161*math.sqrt(H), H) < 0.5"})
    v = float(f_p0([0.25], 60, phi)[0])
    out.append({"id": "U3", "what": "p0(0.25, 60) = 0.959 (> 0.95: uncapped)", "value": v,
                "pass": round(v, 3) == 0.959 and v > 0.95,
                "pine": "math.round(f_p0(0.25, 60), 3) == 0.959 and f_p0(0.25, 60) > 0.95"})
    r = race_pi(1.0, 2.0, 20)
    out.append({"id": "U4", "what": "Pi(1, 2; 20) = 0.659 +- 0.002 (zero-drift series)", "value": r,
                "pass": abs(r - 0.659) <= 0.002,
                "pine": "math.abs(f_raceH(...a = 1, b = 2, H = 20, mu = 0...) - 0.659) <= 0.002"})
    a = list(BS_UNIT_ARRAY)
    got = {case: (bs_rightmost(a, v), count_le(a, v, "raw"), count_le(a, v, "tv9_fix"))
           for case, v, _, _ in BS_UNIT_CASES}
    out.append({"id": "U5", "what": "array.binary_search_rightmost on [1, 2, 2, 3] (absent 2.5 -> 3, duplicates 2 "
                                    "-> 2, below 0.5 -> 0, above 4 -> 4) and the equality-fix count 3 / 3 / 0 / 4 "
                                    "(R-18)",
                "value": {case: list(g) for case, g in got.items()},
                "pass": all(got[case] == (r_, c_, c_) for case, _, r_, c_ in BS_UNIT_CASES),
                "pine": "float[] a = array.from(1.0, 2.0, 2.0, 3.0); for (v, r, c) in (2.5, 3, 3), (2.0, 2, 3), "
                        "(0.5, 0, 0), (4.0, 4, 4): array.binary_search_rightmost(a, v) == r and f_count(a, v) == c"})
    return out


# =====================================================================================================
# Per-bar reference on a dataset (surrogate stream)
# =====================================================================================================
def compute(df: pd.DataFrame, tf_ms: int, symbol: Optional[str], params: Optional[Mapping[str, Any]] = None
            ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """All S10 columns on the surrogate target stream of `df` (refcommon.load output: row i = bar_index i)."""
    p = _params(params)
    n = len(df)
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    t = df["time"].to_numpy()
    m02 = s3.m02_series(h, l, c)
    A = m02["atr14"]
    lvr = m02["lvr"]
    if p["lvr_source"] == "p10":
        # PineTS emulation (triage of a direct twin-vs-compute run): PineTS stores every series value rounded
        # to 10 decimals, which matters when ATR is tiny (BTC 2012: ATR14 down to 0.0016, d off by 2.8e-8)
        lvr = s3.pinets_p10(s3.lvr_of(s3.pinets_p10(A), s3.pinets_p10(m02["atr100"]), "raw"))
        A = s3.pinets_p10(A)
    const = s3.symbol_constants(symbol, tf_ms)
    tf_s = int(tf_ms // 1000)
    H = resolve_horizon(p["H"], tf_s, p["style"])
    cls = _class_of(const)                              # ARCH §8.2: root sets only for futures (R-22)
    static_res = prior_cell_static(cls, tf_s, H)
    cell = prior_cell(static_res, lvr)
    engine = s3.data_ok(o, h, l, c, t, A, p["dataok_require_positive"], p["compare"])
    warm = np.arange(n) >= int(p["warm_bars"])
    pool = surrogate_pool(h, l, c, A, p["surrogate_lookbacks"], p["compare"])
    K = len(p["surrogate_lookbacks"])
    res_mat = np.repeat(cell.astype(bool)[:, None], K, axis=1)
    lvr_mat = np.repeat(lvr[:, None], K, axis=1)
    sides = {}
    for s, key in (("Up", "dUp"), ("Dn", "dDn")):
        dm = pool[key]
        el = pool["elig" + s] & engine[:, None]
        pm = f_pPrior(dm.reshape(-1), lvr_mat.reshape(-1), res_mat.reshape(-1), H, p["phi"]).reshape(n, K)
        sides[s] = select_best(dm, el, pm)
    dU, dD = sides["Up"]["d"], sides["Dn"]["d"]
    # the best target per side: MATH F-30b on the surrogate objects (default BALANCED; ARCH §20.2 R-16, R-21, R-23)
    # or the rank-1 candidate on every engine bar ("off", pre-R-23); the replay columns are written either way
    sc = p["surrogate_challenger"]
    chal: Dict[str, Dict[str, np.ndarray]] = {}
    for s, sgn, lk in (("Up", 1, "lvlUp"), ("Dn", -1, "lvlDn")):
        chal[s] = surrogate_challenger(sgn, pool[lk], sides[s], h, l, c, A, engine, lvr, cell, H,
                                       N_CH.get(sc, 1), phi=p["phi"], compare=p["compare"],
                                       retention=p["retention"], memoryless=(sc == "off"))
    if sc != "off":
        dU, dD = chal["Up"]["dT"], chal["Dn"]["dT"]
    pU = f_pPrior(dU, lvr, cell.astype(bool), H, p["phi"])
    pD = f_pPrior(dD, lvr, cell.astype(bool), H, p["phi"])
    eU = f_eta(dU, lvr, cell.astype(bool), H, p["phi"], p["eta_form"])
    eD = f_eta(dD, lvr, cell.astype(bool), H, p["phi"], p["eta_form"])
    bf = draw_score_bruteforce(eU, eD, warm, engine, ring_bars=p["ring_bars"], ds_min=p["ds_min"],
                               include_current=p["ring_includes_current"], window=p["ring_window"],
                               count=p["ds_count"], rounding=p["ds_round"])
    lead = np.where(engine, lead_side(pU, pD, p["compare"]), 0)
    d_app = derived_constants(H)["d_app"]
    aU = approaching(pU, p["compare"], dU, d_app) & engine        # the d_app guard only where pPrior is na (R-17)
    aD = approaching(pD, p["compare"], dD, d_app) & engine
    guard = (approach_guard_bound(pU, dU, d_app, p["compare"]) | approach_guard_bound(pD, dD, d_app, p["compare"]))
    e50U, e50D = eta50(dU, p["phi"], p["compare"]), eta50(dD, p["phi"], p["compare"])
    viol = (sides["Up"]["viol"] | sides["Dn"]["viol"]) & engine
    units = unit_asserts(p["phi"])
    n_fail = sum(0 if u["pass"] else 1 for u in units)
    out = pd.DataFrame({"time": t.astype(np.int64)})
    out["atr14"] = A
    out["lvr"] = lvr
    out["cell"] = cell
    out["warm"] = warm.astype(np.int8)
    out["engine"] = engine.astype(np.int8)
    out["dUp"], out["dDn"] = dU, dD
    out["kUp"], out["kDn"] = sides["Up"]["k"], sides["Dn"]["k"]      # the rank-1 candidate's lookback index
    out["pUp"], out["pDn"] = pU, pD
    out["logitUp"], out["logitDn"] = eU, eD
    out["dsUp"], out["dsDn"] = bf["ds_up"], bf["ds_dn"]
    out["ringN"] = bf["ring_n"]
    out["lead"] = lead
    out["apprUp"], out["apprDn"] = aU.astype(np.int8), aD.astype(np.int8)
    out["eta50Up"], out["eta50Dn"] = e50U, e50D
    out["flags"] = pack_flags(lead, aU, aD, cell, warm)
    out["eta50"] = pack_eta50(e50U, e50D)
    out["rankViol"] = np.cumsum(viol).astype(np.int64)
    out["unit"] = np.full(n, n_fail, dtype=np.int64)
    ft = {"ftUp": np.full(n, np.nan), "ftDn": np.full(n, np.nan), "ftNeither": np.full(n, np.nan)}
    if n and dU[-1] == dU[-1] and dD[-1] == dD[-1]:
        tri = race_triple(dU[-1], dD[-1], H)
        ft["ftUp"][-1], ft["ftDn"][-1], ft["ftNeither"][-1] = tri["up"], tri["dn"], tri["neither"]
    for k, v in ft.items():
        out[k] = v
    for s in ("Up", "Dn"):                                         # the replay columns (REPLAY_SPEC; R-23)
        for nm in ("kT", "kC", "pC", "dInc"):
            out[nm + s] = chal[s][nm]
        out["why" + s] = np.where(chal[s]["why"] == -9, np.nan, chal[s]["why"])      # na off engine
    # the operator-rounding alternative (PineTS compares raw doubles): bars where the result would differ
    alt = "raw" if p["compare"] == "tv9" else "tv9"
    alt_lead = np.where(engine, lead_side(pU, pD, alt), 0)
    diag = {
        "H": H, "assetClass": cls, "tf_seconds": tf_s, "cell_static_research": bool(static_res),
        "constants": derived_constants(H), "symbol_constants": const, "units": units, "unit_fails": n_fail,
        "engine_first_bar": int(np.argmax(engine)) if engine.any() else None, "engine_bars": int(engine.sum()),
        "ds": bf["diag"], "rank_violation_bars": int(viol.sum()),
        "cell_flips": cell_flips(cell, static_res, engine),                         # R-22 (Debug counter)
        "approach_guard_bound_bars": int(np.count_nonzero(guard & engine)),        # R-17 (expected 0)
        "challenger": _challenger_diag(chal, engine, sc, lvr, cell, H, p),
        "compare_alternative": alt,
        "alt_differs": {
            "lead": int(np.count_nonzero(alt_lead != lead)),
            "apprUp": int(np.count_nonzero((approaching(pU, alt) & engine) != aU)),
            "apprDn": int(np.count_nonzero((approaching(pD, alt) & engine) != aD)),
            "eta50": int(np.count_nonzero(pack_eta50(eta50(dU, p["phi"], alt), eta50(dD, p["phi"], alt))
                                          != out["eta50"].to_numpy())),
            "band_up": int(np.count_nonzero(surrogate_pool(h, l, c, A, p["surrogate_lookbacks"], alt)["eligUp"]
                                            != pool["eligUp"])),
            "band_dn": int(np.count_nonzero(surrogate_pool(h, l, c, A, p["surrogate_lookbacks"], alt)["eligDn"]
                                            != pool["eligDn"])),
        },
        "last_bar_race": (race_triple(dU[-1], dD[-1], H) if n and dU[-1] == dU[-1] and dD[-1] == dD[-1]
                          else None),
        "last_bar_d": [None if not n or dU[-1] != dU[-1] else float(dU[-1]),
                       None if not n or dD[-1] != dD[-1] else float(dD[-1])],
    }
    return out, diag


def _q(x: np.ndarray, qs=(0.05, 0.25, 0.5, 0.75, 0.95)) -> Dict[str, float]:
    x = x[~np.isnan(x)]
    if not len(x):
        return {}
    return {f"p{int(q * 100):02d}": float(np.quantile(x, q)) for q in qs} | {"min": float(x.min()),
                                                                            "max": float(x.max())}


def summarize(df: pd.DataFrame, out: pd.DataFrame, diag: Mapping[str, Any], *, symbol: Optional[str],
              tf_ms: int, params: Mapping[str, Any]) -> Dict[str, Any]:
    inp = df.attrs.get("input", {})
    w = out["warm"].to_numpy().astype(bool) & out["engine"].to_numpy().astype(bool)
    res: Dict[str, Any] = {
        "reference": "ref_s10_prior", "step": "S10", "symbol": symbol, "tf_ms": tf_ms,
        "input": {k: inp.get(k) for k in ("path", "sha256", "bars", "skip", "rows", "first_time_iso",
                                         "last_time_iso", "rows_in_file")},
        "params": dict(params), "H": diag["H"], "assetClass": diag["assetClass"],
        "cell_static_research": diag["cell_static_research"],
        "cell_research_bars": int(out["cell"].sum()), "engine_first_bar": diag["engine_first_bar"],
        "warm_engine_bars": int(w.sum()), "constants": diag["constants"],
        "unit_asserts": [{k: u[k] for k in ("id", "value", "pass")} for u in diag["units"]],
        "rank_violation_bars": diag["rank_violation_bars"],
    }
    for s in ("Up", "Dn"):
        d = out["d" + s].to_numpy()
        res["target_share_warm_" + s] = float(np.mean(~np.isnan(d[w]))) if w.any() else None
        res["d_" + s] = _q(d[w])
        res["p_" + s] = _q(out["p" + s].to_numpy()[w])
        res["logit_" + s] = _q(out["logit" + s].to_numpy()[w])
        ds = out["ds" + s].to_numpy()
        res["ds_" + s] = _q(ds) | {"bars": int(np.count_nonzero(~np.isnan(ds))),
                                   "mean": float(np.nanmean(ds)) if np.any(~np.isnan(ds)) else None}
        res["kshare_" + s] = {str(k): int(np.count_nonzero(out["k" + s].to_numpy()[w] == k))
                              for k in range(len(params["surrogate_lookbacks"]))}
        e50 = out["eta50" + s].to_numpy()[w]
        res["eta50_" + s] = {("none" if v != v else (">120" if v == ETA_GT120 else str(int(v)))):
                             int(np.count_nonzero((e50 == v) | ((v != v) & np.isnan(e50))))
                             for v in sorted(set(e50[~np.isnan(e50)].tolist())) + [float("nan")]}
        res["approach_share_" + s] = float(out["appr" + s].to_numpy()[w].mean()) if w.any() else None
    lead = out["lead"].to_numpy()[w]
    res["lead_share"] = {str(k): float(np.mean(lead == k)) for k in (-1, 0, 1)} if w.any() else {}
    rn = out["ringN"].to_numpy()
    res["ringN"] = {"max": int(rn.max()) if len(rn) else 0, "at_last_bar": int(rn[-1]) if len(rn) else 0,
                    "first_bar_ge_100": int(np.argmax(rn >= params["ds_min"])) if np.any(rn >= params["ds_min"])
                    else None}
    dsd = dict(diag["ds"])
    dsd["near_tie_bars"] = len(dsd["near_tie_bars"])
    dsd["tv9_fix_differs_bars"] = len(dsd["tv9_fix_differs_bars"])
    res["ds_diag"] = dsd
    res["alt_compare"] = {"alternative": diag["compare_alternative"], "bars_differing": diag["alt_differs"]}
    res["last_bar"] = {"d": diag["last_bar_d"], "race": diag["last_bar_race"]}
    res["cell_flips"] = diag["cell_flips"]                                        # R-22
    res["approach_guard_bound_bars"] = diag["approach_guard_bound_bars"]          # R-17
    res["challenger"] = diag["challenger"]                                        # R-16, R-21, R-23
    return res


# =====================================================================================================
# The S10 check on a Pine export (PineTS JSON or CSV)
# =====================================================================================================
def _read_json(path: str) -> Dict[str, Any]:
    with (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")) as f:
        return json.load(f)


def _csv_time_ms(col: pd.Series) -> np.ndarray:
    num = pd.to_numeric(col, errors="coerce")
    if num.notna().all():
        v = num.to_numpy(dtype=np.float64)
        return (v * 1000.0 if np.nanmax(np.abs(v)) < 1e11 else v).astype(np.int64)
    ts = pd.to_datetime(col, utc=True)
    return (ts.astype("int64") // 1_000_000).to_numpy(dtype=np.int64)


def load_export(path: str) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Read an S10 export into a run_pinets-like dict {meta, times, plots} and the map name -> title found.

    JSON: a run_pinets.mjs --out file (plots by title). CSV (.csv / .csv.gz): a `time` column (epoch s or ms, or
    ISO) plus one column per plot, headed by a Pine title (TradingView 'Export chart data') or by the canonical
    EXPORT_SPEC name; empty cells / NaN = na. Rows must be consecutive chart bars (the brute force counts bars)."""
    if path.endswith(".json") or path.endswith(".json.gz"):
        d = _read_json(path)
        plots, times, meta = d.get("plots", {}), d.get("times", []), dict(d.get("meta", {}))
        meta["_format"] = "pinets-json"
    else:
        frame = pd.read_csv(path)
        tcol = next((c for c in frame.columns if str(c).strip().lower() in ("time", "timestamp", "datetime")), None)
        if tcol is None:
            raise ValueError(f"{path}: no time column")
        times = _csv_time_ms(frame[tcol]).tolist()
        plots = {}
        for c in frame.columns:
            if c == tcol:
                continue
            v = pd.to_numeric(frame[c], errors="coerce").to_numpy(dtype=np.float64)
            plots[str(c)] = [None if x != x else float(x) for x in v]
        meta = {"_format": "csv", "source": os.path.abspath(path), "bars": len(times)}
    found: Dict[str, Any] = {}
    for e in EXPORT_SPEC + REPLAY_SPEC:
        for title in [e["name"]] + e["titles"]:
            if title in plots:
                found[e["name"]] = title
                break
            if e["kind"] == "key" and all(f"{title} {part}" in plots for part in KEY_PARTS):
                found[e["name"]] = [f"{title} {part}" for part in KEY_PARTS]      # the R-50 triple
                break
    return {"meta": meta, "times": list(times), "plots": plots}, found


def _col(run: Dict[str, Any], title: Optional[str]) -> np.ndarray:
    if title is None:
        return np.full(len(run["times"]), np.nan)
    return np.array([np.nan if v is None or isinstance(v, str) else float(v) for v in run["plots"][title]],
                    dtype=np.float64)


def _key_col(run: Dict[str, Any], found_entry: Any) -> Tuple[List[Any], List[int]]:
    """A replay key column: one scalar plot (na -> None) or the R-50 triple (keyTk, kind, formT) as a tuple (all
    three na -> None). Returns the keys and the bars where a triple is partly na (a contract violation)."""
    if isinstance(found_entry, str):
        return _keys(_col(run, found_entry)), []
    cols = [_col(run, t) for t in found_entry]
    keys: List[Any] = []
    partial: List[int] = []
    for i in range(len(run["times"])):
        v = tuple(float(c[i]) for c in cols)
        nas = sum(1 for x in v if x != x)
        if nas:
            keys.append(None)
            if nas < len(v):
                partial.append(i)
        else:
            keys.append(v)
    return keys, partial


def _resolve(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    for base in (os.getcwd(), REPO):
        q = os.path.join(base, path)
        if os.path.isfile(q):
            return q
    return path if os.path.isfile(path) else None


def _symbol_from_tickerid(tickerid: Optional[str]) -> Optional[str]:
    if not tickerid:
        return None
    tk = str(tickerid).split(":")[-1]
    tk = re.sub(r"1!$", "", tk)
    for k, v in s3.PRESETS.items():
        if v["root"].upper() == tk.upper():
            return k
    return None


def reference_from_export(run: Dict[str, Any], found: Mapping[str, str], *, lvr: np.ndarray, engine: np.ndarray,
                          symbol: Optional[str], tf_ms: int, params: Optional[Mapping[str, Any]] = None
                          ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Every reference value recomputed from the exported distances (and the data's lvr): the prior, eta, flags,
    ETA50 (from d), DS + ringN by brute force over the EXPORTED logits (the card's DS check), DS over the
    reference logits (chain check), rankViol = unit = 0, and the last-bar race from the exported distances."""
    p = _params(params)
    n = len(run["times"])
    t = np.asarray(run["times"], dtype=np.int64)
    dU, dD = _col(run, found.get("dUp")), _col(run, found.get("dDn"))
    const = s3.symbol_constants(symbol, tf_ms)
    tf_s = int(tf_ms // 1000)
    H = resolve_horizon(p["H"], tf_s, p["style"])
    cls = _class_of(const)                              # ARCH §8.2: root sets only for futures (R-22)
    static_res = prior_cell_static(cls, tf_s, H)
    cell = prior_cell(static_res, lvr)
    res = cell.astype(bool)
    flags_pine = _col(run, found.get("flags"))
    bar = np.arange(n)
    warm = bar >= int(p["warm_bars"])
    warm_from = "bar_index"
    if run["meta"].get("_format") == "csv":
        bar_col = next((c for c in ("bar", "bar_index") if c in run["plots"]), None)
        if bar_col is not None:                             # export-csv writes the run's bar_index: 513 is gated
            warm = _col(run, bar_col) >= int(p["warm_bars"])
            warm_from = f"csv column '{bar_col}'"
        elif found.get("flags"):
            # a TradingView export need not start at bar_index 0: warm is taken from the export's own flags bit,
            # so the 513 boundary itself is not gated on this path (only on JSON or a CSV with a bar column)
            warm = unpack_flags(flags_pine)["warm"] == 1
            warm_from = "flags (513 boundary not gated)"
    pU = f_pPrior(dU, lvr, res, H, p["phi"])
    pD = f_pPrior(dD, lvr, res, H, p["phi"])
    eU = f_eta(dU, lvr, res, H, p["phi"], p["eta_form"])
    eD = f_eta(dD, lvr, res, H, p["phi"], p["eta_form"])
    eU_p, eD_p = _col(run, found.get("logitUp")), _col(run, found.get("logitDn"))
    kw = dict(ring_bars=p["ring_bars"], ds_min=p["ds_min"], include_current=p["ring_includes_current"],
              window=p["ring_window"], count=p["ds_count"], rounding=p["ds_round"])
    bf_p = draw_score_bruteforce(eU_p, eD_p, warm, engine, **kw)
    bf_r = draw_score_bruteforce(eU, eD, warm, engine, **kw)
    lead = np.where(engine, lead_side(pU, pD, p["compare"]), 0)
    d_app = derived_constants(H)["d_app"]
    aU = approaching(pU, p["compare"], dU, d_app) & engine        # the d_app guard only where pPrior is na (R-17)
    aD = approaching(pD, p["compare"], dD, d_app) & engine
    guard = approach_guard_bound(pU, dU, d_app, p["compare"]) | approach_guard_bound(pD, dD, d_app, p["compare"])
    e50 = pack_eta50(eta50(dU, p["phi"], p["compare"]), eta50(dD, p["phi"], p["compare"]))
    ref = pd.DataFrame({"time": t})
    ref["pUp"], ref["pDn"], ref["logitUp"], ref["logitDn"] = pU, pD, eU, eD
    ref["dsUp"], ref["dsDn"], ref["ringN"] = bf_p["ds_up"], bf_p["ds_dn"], bf_p["ring_n"]
    ref["dsUp_chain"], ref["dsDn_chain"], ref["ringN_chain"] = bf_r["ds_up"], bf_r["ds_dn"], bf_r["ring_n"]
    ref["flags"] = pack_flags(lead, aU, aD, cell, warm)
    ref["eta50"] = e50
    ref["rankViol"] = np.zeros(n, dtype=np.int64)
    ref["unit"] = np.zeros(n, dtype=np.int64)
    ref["lvr"] = lvr
    ref["cell"], ref["engine"] = cell, engine.astype(np.int8)
    ftU, ftN = np.full(n, np.nan), np.full(n, np.nan)
    if n and dU[-1] == dU[-1] and dD[-1] == dD[-1]:
        tri = race_triple(dU[-1], dD[-1], H)
        ftU[-1], ftN[-1] = tri["up"], tri["neither"]
    ref["ftUp"], ref["ftNeither"] = ftU, ftN
    alt = "raw" if p["compare"] == "tv9" else "tv9"
    sens = {
        "lead": np.flatnonzero(np.where(engine, lead_side(pU, pD, alt), 0) != lead).tolist(),
        "appr": np.flatnonzero(((approaching(pU, alt) & engine) != aU)
                               | ((approaching(pD, alt) & engine) != aD)).tolist(),
        "eta50": np.flatnonzero(pack_eta50(eta50(dU, p["phi"], alt), eta50(dD, p["phi"], alt)) != e50).tolist(),
    }
    info = {"H": H, "assetClass": cls, "cell_static_research": bool(static_res), "warm_from": warm_from,
            "ds_diag_pine_eta": bf_p["diag"], "ds_diag_ref_eta": bf_r["diag"], "compare_sensitive_bars": sens,
            "constants": derived_constants(H), "cell_flips": cell_flips(cell, static_res, engine),
            "approach_guard_bound_bars": int(np.count_nonzero(guard & engine))}
    return ref, info


def _replay_seed(run: Dict[str, Any], meta: Mapping[str, Any]) -> bool:
    """Whether the export starts after bar_index 0 (kappa and ch before it unknown): a PineTS JSON starts at 0; a
    CSV starts at 0 only when its `bar`/`bar_index` column says so (a TradingView export need not)."""
    if meta.get("_format") != "csv":
        return False
    bar_col = next((c for c in ("bar", "bar_index") if c in run["plots"]), None)
    return True if bar_col is None else not (_col(run, bar_col)[0] == 0)


def _replay_gates(run: Dict[str, Any], found: Mapping[str, Any], ref: pd.DataFrame, lvr: np.ndarray,
                  engine: np.ndarray, info: Mapping[str, Any], p: Mapping[str, Any], meta: Mapping[str, Any],
                  gates: Dict[str, bool], L: List[str], show: int) -> Dict[str, Any]:
    """check()'s challenger replay per side (ARCH §20.2 R-23): gate replay<Side> = 0 replay mismatches and 0
    export-contract violations; gate why<Side> (when whyUp/whyDn are exported) = the exported tgtChgWhy equals the
    replay's on every gated bar where T matched (a removal the replay cannot attribute must be 2, 3 or 4; 7 never)."""
    nch = N_CH[p["mode"]]
    seed = _replay_seed(run, meta)
    cell_v = ref["cell"].to_numpy()
    out: Dict[str, Any] = {"mode": p["mode"], "n_ch": nch, "seed": seed, "retention": p["retention"]}
    L.append(f"  [gate] challenger replay (MATH F-30b; mode {p['mode']}, n_ch {nch}; retention {p['retention']} "
             f"0 {'<=' if p['retention'] == 'closed' else '<'} d <= 6.6; "
             f"{'seeded at the first engine bar' if seed else 'from bar_index 0'}):")
    idx = np.flatnonzero(engine)
    for s_ in ("Up", "Dn"):
        kT, partT = _key_col(run, found["kT" + s_])
        kC, partC = _key_col(run, found["kC" + s_])
        pC, dI = _col(run, found["pC" + s_]), _col(run, found["dInc" + s_])
        dT, pT = _col(run, found["d" + s_]), _col(run, found["p" + s_])
        r = replay_side(kT, kC, pC, dI, lvr, cell_v, info["H"], engine, nch, phi=p["phi"], compare=p["compare"],
                        retention=p["retention"], seed=seed)
        alt = "open" if p["retention"] == "closed" else "closed"
        r_alt = replay_side(kT, kC, pC, dI, lvr, cell_v, info["H"], engine, nch, phi=p["phi"],
                            compare=p["compare"], retention=alt, seed=seed)
        # the export contract (usage card §2.2): T exists iff d does; T = c on a bar -> pPrior(T) = pPrior(c);
        # an incumbent kept -> d(T) = dInc; a key triple is all na or all present
        con = {int(t) for t in r["contract"]} | {t for t in partT + partC if engine[t]}
        prev: Any = None
        for t in idx:
            if (kT[t] is None) != (dT[t] != dT[t]):
                con.add(int(t))
            if kT[t] is not None and kT[t] == kC[t] and not abs(pT[t] - pC[t]) <= TOL_REL * max(1.0, abs(pC[t])):
                con.add(int(t))
            if (prev is not None and kT[t] == prev and dI[t] == dI[t]
                    and not abs(dT[t] - dI[t]) <= TOL_REL * max(1.0, abs(dI[t]))):
                con.add(int(t))
            prev = kT[t]
        con_l = sorted(con)
        mism = r["mismatch"]
        gates["replay" + s_] = not mism and not con_l
        w = r["why"][idx]
        by_why = {("2-4" if k == WHY_REMOVED else str(k)): int(np.count_nonzero(w == k))
                  for k in sorted(set(w.tolist())) if k != 0 and k != -9}
        out[s_] = {"engine_bars": int(len(idx)), "mismatch": len(mism), "contract": len(con_l),
                   "ungated": len(r["ungated"]), "changes_by_why": by_why,
                   "threshold_sensitive": len(r["threshold_sensitive"]), "kept_at_d0": len(r["kept_at_d0"]),
                   "alt_retention_mismatch": len(r_alt["mismatch"]), "first_mismatches": mism[:show]}
        L.append(f"    T{s_}: {len(idx)} engine bars; {len(mism)} replay mismatches, {len(con_l)} contract violations"
                 f" -> {'OK' if gates['replay' + s_] else 'FAIL'}; T changes by tgtChgWhy {by_why}; "
                 f"ungated (seed) {len(r['ungated'])}")
        L.append(f"      info: kept at d = 0 (R-16) {len(r['kept_at_d0'])} bars; the {alt} band would differ on "
                 f"{len(r_alt['mismatch'])}; lead test within 1e-9 of its threshold on "
                 f"{len(r['threshold_sensitive'])}")
        for t in mism[:show]:
            L.append(f"      bar {t}: exported T {kT[t]!r}, replay T {r['T'][t]!r}; c {kC[t]!r} pC {pC[t]!r}; "
                     f"dInc {dI[t]!r} pInc {float(r['pInc'][t])!r}")
        for t in con_l[:show]:
            L.append(f"      contract bar {t}: T {kT[t]!r} d {dT[t]!r} p {pT[t]!r}; c {kC[t]!r} pC {pC[t]!r}; "
                     f"dInc {dI[t]!r}")
        if "why" + s_ in found:
            wP = _col(run, found["why" + s_])
            skip = set(r["ungated"]) | set(mism)
            bad = []
            for t in idx:
                if int(t) in skip:
                    continue
                rw = int(r["why"][t])
                ok_ = (wP[t] in (WHY_LIFECYCLE, WHY_EJECTED, WHY_TRIMMED)) if rw == WHY_REMOVED else (wP[t] == rw)
                if not ok_:
                    bad.append(int(t))
            n7 = int(np.count_nonzero(wP[idx] == WHY_UNEXPLAINED))
            gates["why" + s_] = not bad
            out[s_]["why_mismatch"], out[s_]["why_7"] = len(bad), n7
            L.append(f"    [gate] '{found['why' + s_]}' = tgtChgWhy (R-21) vs the replay: {len(bad)} mismatches "
                     f"(code 7 'unexplained' on {n7} bars) -> {'OK' if not bad else 'FAIL'}")
            for t in bad[:show]:
                L.append(f"      bar {t}: exported why {wP[t]!r}, replay why {int(r['why'][t])}")
    return out


@dataclasses.dataclass
class CheckResult:
    exit_code: int
    lines: List[str]
    summary: Dict[str, Any]

    def text(self) -> str:
        return "\n".join(self.lines)


def check(export_path: str, *, data: Optional[str] = None, bars: Optional[int] = None, skip: Optional[int] = None,
          symbol: Optional[str] = None, tf: Optional[str] = None, params: Optional[Mapping[str, Any]] = None,
          ref_out: Optional[str] = None, show: int = 20) -> CheckResult:
    """The S10 behavioural acceptance on an export (usage card §3-§4). Exit 0 = every gated check passes, 1 = a gated
    check fails, 2 = cannot check (a required plot is missing, the data cannot be loaded or aligned)."""
    import compare_pinets as cp   # noqa: E402  (shared layer)
    p = _params(params)
    run, found = load_export(export_path)
    meta = run["meta"]
    L: List[str] = [f"ref_s10_prior check: {export_path} ({meta.get('_format')}, {len(run['times'])} bars)"]
    missing = [e["name"] for e in EXPORT_SPEC if e["required"] and e["name"] not in found]
    if p["lvr_source"] == "export" and "lvr" not in found:
        missing.append("lvr")
    replay_missing = [nm for nm in REPLAY_REQUIRED if nm not in found]
    if p["replay"] == "require":                          # the S10 challenger replay is a gate (ARCH §20.2 R-23)
        missing += replay_missing
    if missing:
        L.append("CANNOT CHECK: missing required plots " + ", ".join(
            f"{m} (titles {_SPEC[m]['titles']})" for m in missing))
        return CheckResult(2, L, {"missing": missing})
    # --- the bars the run saw
    data_p = _resolve(data or meta.get("data"))
    if data_p is None:
        L.append("CANNOT CHECK: data file not found (pass --data)")
        return CheckResult(2, L, {})
    skip_v = int(skip if skip is not None else (meta.get("skip") or 0))
    nbars = len(run["times"])
    end = int(bars) if bars is not None else skip_v + nbars
    df = rc.load(data_p, bars=end, skip=skip_v)
    tf_v = tf or meta.get("chart_tf")
    if tf_v is None:
        L.append("CANNOT CHECK: chart TF unknown (pass --tf)")
        return CheckResult(2, L, {})
    tf_ms = s3.tf_ms_of(str(tf_v))
    sym = symbol or _symbol_from_tickerid(meta.get("symbol"))
    times = np.asarray(run["times"], dtype=np.int64)
    pos = pd.Index(df["time"].to_numpy()).get_indexer(times)
    if (pos < 0).any():
        L.append(f"CANNOT CHECK: {int((pos < 0).sum())} export bars are not in the data selection "
                 f"({data_p}, bars={end}, skip={skip_v})")
        return CheckResult(2, L, {})
    if meta.get("_format") == "pinets-json" and not (len(df) == nbars and np.array_equal(pos, np.arange(nbars))):
        L.append("CANNOT CHECK: the PineTS run and the data selection differ (bars/skip)")
        return CheckResult(2, L, {})
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    m02 = s3.m02_series(h, l, c)
    engine_all = s3.data_ok(o, h, l, c, df["time"].to_numpy(), m02["atr14"], p["dataok_require_positive"],
                            p["compare"])
    if p["lvr_source"] == "export":
        lvr = _col(run, found["lvr"])
    elif p["lvr_source"] == "p10":
        lvr = s3.pinets_p10(s3.lvr_of(s3.pinets_p10(m02["atr14"]), s3.pinets_p10(m02["atr100"]), "raw"))[pos]
    else:
        lvr = m02["lvr"][pos]
    engine = engine_all[pos]
    ref, info = reference_from_export(run, found, lvr=lvr, engine=engine, symbol=sym, tf_ms=tf_ms, params=p)
    L.append(f"  data {data_p} sha256 {df.attrs['input']['sha256'][:16]}... bars={end} skip={skip_v}; symbol "
             f"{sym} ({info['assetClass']}), tf {tf_ms // 60000} min, H {info['H']}, cell "
             f"{'RESEARCH' if info['cell_static_research'] else 'NONE'} (static), lvr source {p['lvr_source']}; "
             f"warm from {info['warm_from']}")
    # --- mask non-engine bars on both sides (the export's value there is unspecified; card §2.2)
    mask = ~engine
    run_m = {"meta": dict(meta), "times": run["times"], "plots": {}}
    for title, vals in run["plots"].items():
        run_m["plots"][title] = [None if mask[i] else v for i, v in enumerate(vals)]
    ref_m = ref.copy()
    for col in ref_m.columns:
        if col != "time":
            ref_m[col] = ref_m[col].astype(np.float64)
            ref_m.loc[mask, col] = np.nan
    # write the reference (sidecar input = the data selection), then compare via the shared comparator
    if ref_out is None:
        stem = os.path.splitext(os.path.basename(export_path.replace(".gz", "")))[0]
        ref_out = os.path.join(HERE, "out", f"ref_s10_check_{stem}.csv.gz")
    rmeta = {"input": df.attrs["input"], "reference": "ref_s10_prior", "step": "S10", "mode": "check",
             "export": os.path.abspath(export_path), "found_titles": dict(found), "params": p,
             "H": info["H"], "symbol": sym, "tf_ms": tf_ms, "masked_non_engine_bars": int(mask.sum())}
    rc.write_outputs(ref_m, ref_out, rmeta, argv=[os.path.abspath(__file__), "check", export_path])
    mapping = [(found[nm], nm) for nm in ("pUp", "pDn", "dsUp", "dsDn", "ringN", "flags",
                                          "eta50", "rankViol", "unit")]
    exact = ["dsUp", "dsDn", "ringN", "flags", "eta50", "rankViol", "unit"]
    is_json = meta.get("_format") == "pinets-json"
    res = cp.compare(run_m if not is_json else dict(run_m, meta=meta), ref_out, mapping, exact=exact, warmup=0,
                     meta_check=is_json)
    L += ["  [gate] per-bar parity (compare_pinets; floats 1e-9*max(1,|ref|), ints exact; non-engine bars "
          f"masked: {int(mask.sum())}):"]
    L += ["    " + s for s in res.text(show=show).splitlines()[1:]]
    gates: Dict[str, bool] = {"parity": res.ok}
    # logits: the p tolerance propagated through the logit. PineTS stores every series value rounded to 10
    # decimals, and logit(p) amplifies that rounding by 1/(p(1-p)) (about 24 at p = 0.956), so a flat
    # 1e-9 * max(1, |eta|) would fail on PineTS for a correct script (observed 3.5e-9 at |eta| = 3.1).
    lg_sum: Dict[str, Any] = {}
    for s_ in ("Up", "Dn"):
        a = np.where(engine, _col(run, found["logit" + s_]), np.nan)
        b = np.where(engine, ref["logit" + s_].to_numpy(dtype=np.float64), np.nan)
        pr = ref["p" + s_].to_numpy(dtype=np.float64)
        both = ~np.isnan(a) & ~np.isnan(b)
        nam = int(np.count_nonzero(np.isnan(a) != np.isnan(b)))
        with np.errstate(divide="ignore", invalid="ignore"):
            amp = np.where(both, 1.0 / (pr * (1.0 - pr)), 1.0)
        tol = TOL_REL * np.maximum(np.maximum(1.0, np.abs(np.where(both, b, 0.0))), np.nan_to_num(amp, nan=np.inf))
        dlt = np.where(both, np.abs(a - b), 0.0)
        bad = both & ~(dlt <= tol)
        nbad = int(np.count_nonzero(bad))
        i_mx = int(np.argmax(dlt)) if both.any() else -1
        lg_sum["logit" + s_] = {"compared": int(both.sum()), "value_mismatch": nbad, "na_mismatch": nam,
                                "max_abs": float(dlt.max()) if both.any() else 0.0,
                                "max_ratio_to_tol": float((dlt / tol)[both].max()) if both.any() else 0.0}
        gates["logit" + s_] = nbad == 0 and nam == 0
        L.append(f"  [gate] '{found['logit' + s_]}' = logit{s_} (tol 1e-9*max(1,|eta|,1/(p(1-p)))): "
                 f"{int(both.sum())} compared; {nbad} value, {nam} na mismatches; max abs "
                 f"{lg_sum['logit' + s_]['max_abs']:.3g} (bar {i_mx}), max err/tol "
                 f"{lg_sum['logit' + s_]['max_ratio_to_tol']:.3g} -> {'OK' if gates['logit' + s_] else 'FAIL'}")
        for i in np.flatnonzero(bad | (np.isnan(a) != np.isnan(b)))[:show]:
            L.append(f"      bar {i}: pine {a[i]!r} ref {b[i]!r} p_ref {pr[i]!r} tol {tol[i]:.3g}")
    # the challenger replay (MATH F-30b; ARCH §20.2 R-16, R-21, R-23): the exported T sequence must equal the pure
    # function replayed from the exported rank-1 keys and pPrior and the incumbent's exported d
    rp_sum: Dict[str, Any] = {}
    if p["replay"] == "off" or (p["replay"] == "auto" and replay_missing):
        L.append(f"  [info] challenger replay NOT RUN (replay '{p['replay']}'; replay plots missing: "
                 f"{', '.join(replay_missing) or 'none'})")
    else:
        rp_sum = _replay_gates(run, found, ref, lvr, engine, info, p, meta, gates, L, show)
    # DS range
    ds_all = np.concatenate([_col(run, found["dsUp"])[engine], _col(run, found["dsDn"])[engine]])
    ds_all = ds_all[~np.isnan(ds_all)]
    bad_rng = int(np.count_nonzero((ds_all < 0) | (ds_all > 100) | (ds_all != np.floor(ds_all))))
    gates["ds_range"] = bad_rng == 0
    L.append(f"  [gate] DS in [0, 100] and integer: {len(ds_all)} values, {bad_rng} outside -> "
             f"{'OK' if bad_rng == 0 else 'FAIL'}")
    # Python unit asserts
    units = unit_asserts(p["phi"])
    gates["unit_python"] = all(u["pass"] for u in units)
    for u in units:
        val = u["value"] if not isinstance(u["value"], dict) else {
            k: (round(v, 6) if isinstance(v, float) else v) for k, v in u["value"].items()}
        L.append(f"  [gate] {u['id']} {u['what']}: {val} -> {'OK' if u['pass'] else 'FAIL'}")
    # optional exports
    opt: Dict[str, Any] = {}
    if "lvr" in found and p["lvr_source"] != "export":
        lp = _col(run, found["lvr"])[engine]
        lr = lvr[engine]
        both = ~np.isnan(lp) & ~np.isnan(lr)
        err = np.abs(lp[both] - lr[both]) / np.maximum(1.0, np.abs(lr[both]))
        nam = int(np.count_nonzero(np.isnan(lp) != np.isnan(lr)))
        opt["lvr"] = {"max_rel": float(err.max()) if err.size else 0.0, "na_mismatch": nam,
                      "over_1e9": int(np.count_nonzero(err > 1e-9))}
        L.append(f"  [info] lvr export vs S3 reference: max rel {opt['lvr']['max_rel']:.3g}, "
                 f"{opt['lvr']['over_1e9']} over 1e-9, {nam} na mismatches")
    for nm in ("ftUp", "ftNeither"):
        if nm in found:
            pv = _col(run, found[nm])[-1]
            rv = ref[nm].to_numpy()[-1]
            ok = (pv != pv and rv != rv) or (pv == pv and rv == rv and abs(pv - rv) <= 1e-9 * max(1.0, abs(rv)))
            gates["race_" + nm] = bool(ok)
            L.append(f"  [gate] last-bar {nm}: pine {float(pv)!r} ref {float(rv)!r} -> {'OK' if ok else 'FAIL'}")
    # informational: the chain (DS from the reference logits), ties and comparison sensitivity
    for s in ("Up", "Dn"):
        a, b = _col(run, found["ds" + s]), ref["ds" + s + "_chain"].to_numpy()
        a, b = a[engine], b[engine]
        diff = int(np.count_nonzero(~((a == b) | (np.isnan(a) & np.isnan(b)))))
        opt["chain_ds" + s] = diff
        L.append(f"  [info] DS {s} vs brute force over the REFERENCE logits (prior + ring chain): {diff} bars differ")
    dg = info["ds_diag_pine_eta"]
    L.append(f"  [info] ring over the exported logits: DS on {dg['ds_bars']} side-bars from bar {dg['first_ds_bar']}; "
             f"exact ties on {dg['exact_tie_bars']} side-bars ({dg['exact_tie_values']} tied values); near ties "
             f"(tie-sensitive) {len(dg['near_tie_bars'])}; half ties {dg['half_tie_bars']}; Pine nine-digit "
             f"equality fix would differ on {len(dg['tv9_fix_differs_bars'])}")
    sens = info["compare_sensitive_bars"]
    L.append(f"  [info] bars where raw vs nine-digit comparisons differ: lead {len(sens['lead'])}, approaching "
             f"{len(sens['appr'])}, ETA50 {len(sens['eta50'])}")
    L.append(f"  [info] prior cell flips after the first RESEARCH engine bar (R-22, ring kept): {info['cell_flips']}; "
             f"Approaching decided by the d_app guard (R-17, pPrior na): {info['approach_guard_bound_bars']} bars")
    ok = all(gates.values())
    L.append(f"  reference written: {ref_out}")
    L.append("VERDICT: " + ("PASS (every gated S10 check holds)" if ok else
                            "FAIL: " + ", ".join(k for k, v in gates.items() if not v)))
    summ = {"gates": gates, "optional": opt, "found_titles": dict(found), "H": info["H"], "symbol": sym,
            "masked_non_engine_bars": int(mask.sum()), "parity_verdict": res.verdict(),
            "columns": [{"plot": c_.plot, "column": c_.column, "compared": c_.compared, "value_mismatch":
                         c_.value_mismatch, "na_mismatch": c_.na_mismatch, "max_abs": c_.max_abs}
                        for c_ in res.columns],
            "ds_diag": {k: (len(v) if isinstance(v, list) else v) for k, v in dg.items()},
            "compare_sensitive": {k: len(v) for k, v in sens.items()}, "units": units, "logits": lg_sum,
            "replay": rp_sum, "cell_flips": info["cell_flips"],
            "approach_guard_bound_bars": info["approach_guard_bound_bars"]}
    return CheckResult(0 if ok else 1, L, summ)


def export_csv(pinets_json: str, out_csv: str) -> str:
    """Convert a run_pinets.mjs JSON into the canonical S10 CSV (time, bar, one column per EXPORT_SPEC name)."""
    run, found = load_export(pinets_json)
    frame = pd.DataFrame({"time": np.asarray(run["times"], dtype=np.int64),
                          "bar": np.arange(len(run["times"]), dtype=np.int64)})
    for e in EXPORT_SPEC + REPLAY_SPEC:
        f_ = found.get(e["name"])
        if isinstance(f_, str):
            frame[e["name"]] = _col(run, f_)
        elif f_ is not None:                                   # an R-50 key triple: three columns
            for part, title in zip(KEY_PARTS, f_):
                frame[f"{e['name']} {part}"] = _col(run, title)
    os.makedirs(os.path.dirname(os.path.abspath(out_csv)) or ".", exist_ok=True)
    buf = io.StringIO()
    frame.to_csv(buf, index=False, na_rep="")
    data = buf.getvalue().encode("utf-8")
    if out_csv.endswith(".gz"):
        with open(out_csv, "wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
                g.write(data)
    else:
        with open(out_csv, "wb") as f:
            f.write(data)
    return out_csv


# =====================================================================================================
# CLI
# =====================================================================================================
_ID = re.compile(r"(?P<sym>[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(?P<tf>1m|5m|15m|1h|4h|1D)(?:_vendor)?(?:\.csv\.gz)?")
_TF_OF_ID = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240", "1D": "D"}


def _tf_label(tf_ms: int) -> str:
    m = tf_ms // 60_000
    if tf_ms % 86_400_000 == 0:
        return f"{tf_ms // 86_400_000}D"
    return f"{m // 60}h" if m % 60 == 0 else f"{m}m"


def _load_params(s: Optional[str]) -> Optional[Dict[str, Any]]:
    if not s:
        return None
    return json.loads(open(s).read() if os.path.isfile(s) else s)


FORMULAS = {
    "dUp/dDn": "d of the surrogate best target T (ATR14, unclamped; a retained incumbent may lie in [0, 0.25) or "
               "(6, 6.6]); na when the side has no T",
    "kUp/kDn": "index of the surrogate lookback (10, 30, 90, 270) of the rank-1 candidate c; -1 none",
    "pUp/pDn": "f_pPrior(d, lvr, cell, H): RESEARCH sigmoid(eta) or NONE f_p0(d~, H) (F-28/F-29; ARCH §8.2)",
    "logitUp/logitDn": "eta* (F-33; ARCH §20.2 R-18): logit(clamp(pPrior, 1e-6, 1-1e-6)) in both cells",
    "kTUp/kTDn": "key (price level) of T after this bar's update; na none (R-23 replay)",
    "kCUp/kCDn, pCUp/pCDn": "key and pPrior of the rank-1 eligible candidate c (R-23)",
    "dIncUp/dIncDn": "raw d of the incumbent (T of the previous engine bar) while alive; na none / removed",
    "whyUp/whyDn": "tgtChgWhy (R-21): 1 first, 2 lifecycle, 5 band, 6 challenger, 7 unexplained (memoryless "
                   "stream only), 0 unchanged, na off engine",
    "dsUp/dsDn": "Draw Score: round(100 * #{x <= eta*} / #R) over the ring of the last 500 bars (>= 513)",
    "ringN": "#R after this bar's push", "cell": "1 RESEARCH / 0 NONE on this bar", "warm": "bar_index >= 513",
    "engine": "dataOK (ref_s3_atr.data_ok)", "lead": "leadSide (F-31)", "apprUp/apprDn": "pPrior >= 0.5 (F-32)",
    "eta50Up/eta50Dn": "ETA50 (F-35), -1 = '> 120 bars'", "flags": "EXPORT_SPEC packing",
    "eta50": "EXPORT_SPEC packing", "rankViol": "cumulative rank-order violations (0)", "unit": "failed unit asserts",
    "ftUp/ftDn/ftNeither": "zero-drift race triple on the last bar (F-34)", "atr14/lvr": "ref_s3_atr.m02_series",
}


def _main_compute(args: List[str]) -> int:
    ap = argparse.ArgumentParser(description="S10 reference on a data-lab file (surrogate target stream): frozen "
                                             "prior, eta, Draw Score ring, leadSide, Approaching, ETA50, race.")
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="chart TF as run_pinets.mjs --tf (60, 5, 1h, 5m); default from id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, BTC, ...); default from id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--last", type=int, default=None, help="the last N bars of the file (sets --skip rows-N)")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (triage only)")
    ap.add_argument("--out", default=None, help="output .csv.gz (default out/ref_s10_prior_<SYM>_<TF>[_b..][_s..])")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(args)
    m = _ID.fullmatch(os.path.basename(str(a.data)))
    parts = m.groupdict() if m else None
    tf = a.tf if a.tf is not None else (_TF_OF_ID[parts["tf"]] if parts else None)
    if tf is None:
        ap.error("--tf is required when --data is not a data-lab id")
    tf_ms = s3.tf_ms_of(tf)
    symbol = a.symbol if a.symbol is not None else (parts["sym"].upper() if parts else None)
    p = _params(_load_params(a.params))
    skip = a.skip
    if a.last is not None:
        if a.skip is not None or a.bars is not None:
            ap.error("--last cannot be combined with --skip or --bars")
        n_file = rc.load(a.data, bars=1).attrs["input"]["rows_in_file"]
        skip = max(0, n_file - int(a.last))
    df = rc.load(a.data, bars=a.bars, skip=skip)
    out, diag = compute(df, tf_ms, symbol, p)
    if a.out is None:
        sym = (symbol or os.path.basename(a.data).split(".")[0]).replace("/", "_")
        tag = (f"ref_s10_prior_{sym}_{_tf_label(tf_ms)}" + (f"_b{a.bars}" if a.bars else "")
               + (f"_s{skip}" if skip else ""))
        a.out = os.path.join(HERE, "out", tag + ".csv.gz")
    summ = summarize(df, out, diag, symbol=symbol, tf_ms=tf_ms, params=p)
    meta = {"input": df.attrs["input"], "reference": "ref_s10_prior", "step": "S10", "params": p, "tf_ms": tf_ms,
            "symbol": symbol, "H": diag["H"], "warmup": {}, "gated_columns": GATED, "exact_columns": EXACT,
            "plot_map": PLOT_MAP, "optional_plot_map": OPTIONAL_PLOT_MAP, "replay_plot_map": REPLAY_PLOT_MAP,
            "formulas": FORMULAS,
            "surrogate": "rolling-extreme levels (module docstring); NOT the APEX candidate set"}
    rc.write_outputs(out, a.out, meta, argv=[os.path.abspath(__file__)] + args)
    spath = a.out[: -len(".csv.gz")] + ".summary.json" if a.out.endswith(".csv.gz") else a.out + ".summary.json"
    with open(spath, "w") as f:
        json.dump(rc._jsonable(summ), f, indent=2)
        f.write("\n")
    if not a.quiet:
        inp = df.attrs["input"]
        print(f"ref_s10_prior {inp['path']} sha256 {inp['sha256'][:16]}... bars={a.bars} skip={skip} rows={len(out)} "
              f"{inp['first_time_iso']} .. {inp['last_time_iso']}")
        print(f"  {symbol} {diag['assetClass']} tf {tf_ms // 60000} min H {diag['H']}: cell "
              f"{'RESEARCH' if diag['cell_static_research'] else 'NONE'} ({summ['cell_research_bars']} RESEARCH "
              f"bars); engine from bar {diag['engine_first_bar']}; warm engine bars {summ['warm_engine_bars']}")
        print(f"  DS bars up/dn {summ['ds_Up']['bars']}/{summ['ds_Dn']['bars']}; ring max {summ['ringN']['max']}; "
              f"exact-tie side-bars {summ['ds_diag']['exact_tie_bars']}; near ties {summ['ds_diag']['near_tie_bars']}; "
              f"half ties {summ['ds_diag']['half_tie_bars']}; rank violations {summ['rank_violation_bars']}; "
              f"unit fails {diag['unit_fails']}")
        ch = diag["challenger"]
        print(f"  best target: {ch['stream']}; T changes by tgtChgWhy up {ch['Up']['changes_by_why']} down "
              f"{ch['Dn']['changes_by_why']}; kept at d = 0 {ch['Up']['kept_at_d0_bars']}/"
              f"{ch['Dn']['kept_at_d0_bars']}; "
              f"self-replay (n_ch {ch['Up']['self_replay_n_ch']}) mismatches {ch['Up']['self_replay_mismatch']}/"
              f"{ch['Dn']['self_replay_mismatch']}; cell flips {diag['cell_flips']}")
        print(f"  wrote {a.out} (+ .meta.json, .summary.json)")
    return 0


def _main_check(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s10_prior.py check", description="S10 behavioural acceptance on an "
                                 "export (run_pinets.mjs JSON or CSV).")
    ap.add_argument("--pinets", "--export", dest="export", required=True, help="run_pinets.mjs --out JSON or CSV")
    ap.add_argument("--data", default=None, help="data file (default: the JSON meta's data path)")
    ap.add_argument("--bars", type=int, default=None, help="END index (default: skip + exported bars)")
    ap.add_argument("--skip", type=int, default=None, help="default: the JSON meta's skip (0 for CSV)")
    ap.add_argument("--symbol", default=None, help="preset (default: from the JSON meta's tickerid)")
    ap.add_argument("--tf", default=None, help="chart TF (default: the JSON meta's chart_tf)")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (triage only)")
    ap.add_argument("--ref-out", default=None, help="reference CSV written for the comparison")
    ap.add_argument("--report", default=None, help="write the report (markdown code block) here")
    ap.add_argument("--json", default=None, help="write the summary JSON here")
    ap.add_argument("--show", type=int, default=20)
    a = ap.parse_args(args)
    r = check(a.export, data=a.data, bars=a.bars, skip=a.skip, symbol=a.symbol, tf=a.tf,
              params=_load_params(a.params), ref_out=a.ref_out, show=a.show)
    print(r.text())
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)) or ".", exist_ok=True)
        with open(a.report, "w") as f:
            f.write("# ref_s10_prior check report\n\n- **Created:** "
                    + _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    + f"\n- **Exit code:** {r.exit_code}\n\n```text\n" + r.text() + "\n```\n")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rc._jsonable(r.summary), f, indent=2)
            f.write("\n")
    return r.exit_code


def _main_unit(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s10_prior.py unit", description="Print the S10 unit asserts.")
    ap.add_argument("--phi", default="nr", choices=["nr", "exact"])
    a = ap.parse_args(args)
    ok = True
    for u in unit_asserts(a.phi):
        ok &= u["pass"]
        print(f"{u['id']} {'PASS' if u['pass'] else 'FAIL'} {u['what']}: {u['value']}\n    Pine form: {u['pine']}")
    for H in H_CUSTOM + H_GRID:
        dc = derived_constants(H)
        print(f"H={H:>3}: S_p={dc['S_p']} W_g={dc['W_g']} W_cal={dc['W_cal']} d_app={dc['d_app']:.3f} "
              f"p0-half={dc['p0_half_distance']:.4f} shock={dc['shock_window']} invalid={dc['invalidated_display']}")
    return 0 if ok else 1


def _main_export_csv(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s10_prior.py export-csv", description="PineTS JSON -> canonical S10 CSV")
    ap.add_argument("--pinets", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(args)
    print(export_csv(a.pinets, a.out))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "check":
        return _main_check(args[1:])
    if args and args[0] == "unit":
        return _main_unit(args[1:])
    if args and args[0] == "export-csv":
        return _main_export_csv(args[1:])
    return _main_compute(args)


if __name__ == "__main__":
    sys.exit(main())
