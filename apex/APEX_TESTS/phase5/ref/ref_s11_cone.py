#!/usr/bin/env python3
"""ref_s11_cone: the independent Python reference for BUILD_PLAN step S11 (M20 Forecast: U3 cone, coverage, EM_H).

What the S11 card compares (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md, S11 "Acceptance",
behavioural) and what carries it here:
  * "q10/q50/q90 at k = H equal E1's U3 Python band code (e1_eval.py, same ring contents) to <= 1e-9 ATR on NQ 1h
    and ES 5m"            -> columns q10H/q50H/q90H; e1_parity() (this engine vs E1's rolling_q_group on the same
                             ring contents) and the `e1-check` subcommand (E1's code run directly on the Pine's own
                             terc/HOLE series, compared with the Pine's q plots);
  * "A-19 parity: k = H quantiles from the incremental mirror equal a full re-sort on every bar of a 3,000-bar
    window"                -> column a19Diff (max |mirror - re-sort| over p and terciles inside the window, else na)
                             and summary["a19"];
  * "full-history coverage on NQ 1h is within 3 pp of 0.80 (E1 U3)" -> summary["coverage_full"] (every bar whose
                             displayed band is the tercile band, scored at t + H) and summary["coverage_stride"];
  * "status changes occur at the bar counts predicted by ARCH §9.2 (+- tercile variation; reported)"
                          -> column coneStatus, summary["status_timeline"] (actual vs the ARCH §9.2 / F-40 counts);
  * "the polyline rebuild count <= the number of signature changes" -> summary["last_bar_cone"] (the polygon the
                             Pine must draw on the last bar) and the `poly-check` subcommand (end-of-run polylines);
  * interfaces coneQ(k, p), coneStatus, nEffH, EM_H, M_Hg, covHat, fqs -> same-named columns / cone_at().

Sources (formulas are written from these only; INDEPENDENCE: never from apex/APEX_ULTIMATE.pine, its snapshots or
indicators/dol_engine.pine):
  ARCH = apex/APEX_ARCHITECTURE.md §9.2 (rings, HOLE skip with GAP windows kept, Hazen, sqrt(k), status), §9.3
         (M_{H,g}, EM_H + fallback, coverage ring, FQS), §6.1 (QBuf), §6.3 (cone status machine; U0 trigger RT_pine
         P-16), §6.4 (sizes), §4.2 E0/E12 (engine = `barstate.isconfirmed and dataOK`, ring appends + mirror +
         coverage + FQS + EM_H in step E12), §4.3 V1 (other anchors sorted on the last bar; polygon), §13.6 rows
         13-15, §17.3 (H, S, W_g), red-team RT_pine P-16 and RT_math M-3 (GAP windows kept), M-13 (ceil), M-15,
         M-28 (NONE wait), second pass (EM_H fallback 0.42156*sqrt(H)).
  MATH = apex/APEX_MATHEMATICS.md F-06 (GAP, HOLE), F-19 (tercile), F-37 (anchors, rings), F-38 (Hazen, EX-13),
         F-39 (sqrt(k), EX-14), F-40 (status, U0 AI-6, 15-30m cap), F-41 (M_{H,g}, EM_H), F-42 (coverage, EX-29),
         F-43 (FQS, EX-22), §0.3 (na/zero rules), §0.1 (tau).
  FORECAST = apex/APEX_FORECASTING_SPECIFICATION.md §3.1-§3.7, §4.1-§4.3, §7.3 (derived constants), §8.3, §9.1,
         FI-1/FI-2/FI-3/FI-13/FI-16.
  Research code (agreement only, never for the formulas): E1 e1_eval.py rolling_q_group (the U3 band code),
  E14 e14ref.py ref_p2 (the P2 prototype reference).
  Pine semantics (docs mirror /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/
  mmmy_pine-script-doc-v6/pine-script-reference/Functions.md): math.round 6578 ("nearest integer, with ties rounding
  up"), ta.percentrank 14679 (via refcommon.percentrank), ta.atr 13460 / ta.rma 14893 (refcommon.atr),
  array.percentile_linear_interpolation 1445 (rule undocumented; PineTS = Hazen within 1e-10, E14 P2),
  array.binary_search_leftmost 175 / _rightmost 222 (not-found return values: see the usage card, mirror insert).

Formulas (bar t = Pine bar_index of the run; "engine" = dataOK, ARCH §4.2 E0; all state changes on engine bars):
  A        = ta.atr(14)                       F-02 (refcommon.atr)
  terc g   = psi < 33.33 ? 0 : psi < 66.67 ? 1 : 2,  psi = ta.percentrank(C > 0 and A > 0 ? A/C : na, 500)
             F-19 / FORECAST §3.1 (ref_s9_vol.tercile; docs na rule: na until bar 513)
  HOLE_t   = a gap > 240 min between bar t-1's close (time + tf) and bar t's open that is NOT scheduled break time
             (F-06; break calendar = ref_s6_sessions.break_calendar of the symbol's template, holidays not predicted)
  GAP_t    = abs(O_t - C_{t-1}) > 4 A_{t-1}   F-06 (ref_s3_atr.gap_bar); used only by Q_data. GAP never skips.
  anchors  K(H) = {1, 3, round(H/6), round(H/3), round(H/2), round(2H/3), round(5H/6), H} de-duplicated,
             round = math.round (ties up)      F-37
  rings    R_{k,g}, capacity W_g = 33 H (every anchor), push up to W_g then overwrite the oldest, no na pre-fill.
           On engine bar t, for each k: s = t - k; skip if s < 0, A_s na or <= 0, g_s na, or a HOLE on bars s+1..t;
           else push z = (C_t - C_s)/A_s into R_{k, g_s}.                                  F-37, ARCH §9.2
  Hazen    kappa = p n/100 - 0.5; Q = x(0) if kappa <= 0; x(n-1) if kappa >= n-1; else x(i)(1-f) + x(i+1) f,
           i = floor(kappa), f = kappa - i; n = 0 -> na                                   F-38
  q10H/q50H/q90H = Hazen of the k = H ring of the CURRENT tercile g_t (sorted mirror, every bar); na if g_t na or
           the ring is empty.
  nH0..2   = size(R_{H,g}); nEffH = size(R_{H,g_t})/H; nEffPool = sum_g size(R_{H,g})/H
  coneStatusRaw (codes 0 NONE, 1 U0, 2 PROVISIONAL, 3 NORMAL; the n_eff class before any cap):
           g_t na -> NONE; nT >= 25H -> NORMAL; nT >= 10H -> PROVISIONAL; else pooled >= 10H -> U0; else NONE.
  coneCap  (a per-chart constant; codes 0 none, 1 CAP_15_30, 2 CAP_CME)                       ARCH §6.3, F-40, A-44
           CAP_15_30: 15 <= TF <= 30 min and H > 20;
           CAP_CME:   asset class EQIDX or ENERGY (F-05: syminfo.type == "futures" and root in {ES, MES, NQ, MNQ, YM,
                      MYM, RTY, M2K} / {CL, MCL}), 5 <= TF <= 60 min and H >= 40 (decision 2026-12-05; E17 R10.5).
           Both apply on a CME 15m-30m chart with H >= 40: the 15m text wins (DESIGN-SILENT; the S11 card: "on a 15m
           chart at H = 40 the 15m cap text shows"). Each cap is one constant block (CAP_RULES) for a VP-D4 lift.
  coneStatus = coneStatusRaw, with NORMAL -> PROVISIONAL when coneCap != 0.                  ARCH §6.3, F-40
  coneStyle 0 none, 1 solid, 2 dashed: NORMAL solid, PROVISIONAL dashed, U0 solid iff pooled >= 25H and not capped.
  coneText (the path-end label line 2 / status text, FORECAST §3.6 FI-16; codes, the strings are TEXT_NAME):
           0 "" (NORMAL); 1 "range provisional (n_eff X)" (PROVISIONAL, no cap); 2 "range provisional beyond 20 bars on
           15m (E17)" (PROVISIONAL under CAP_15_30); 3 "range provisional beyond 40 bars on CME 5m-1h (E17)"
           (PROVISIONAL under CAP_CME; no expected coverage is claimed); 4 "not regime-adjusted" (U0); 5 "not enough
           history for a range (needs ≈ N more bars)" (NONE).
  noneWait = max(0, 10 H - sum_g size(R_{H,g})) on NONE bars, else na (the NONE label's N; RT_math M-28).
  n7Wait   = 3 (10 H - size(R_{H,g_t})) while g_t is valid and nT < 10 H, else na (the N7 marker reason count).
  coneCode = coneStatus + 10 coneStyle + 100 coneText + 1000 coneCap + 10000 coneStatusRaw (one exact parity plot
             for the five state columns; e.g. 32322 = n_eff class NORMAL shown PROVISIONAL, dashed, CME cap text).
  band     NORMAL/PROVISIONAL: the tercile quantiles; U0: Hazen of the union of the three k = H rings
           ("quantiles from the three rings pooled", FORECAST §3.6); NONE: na.  bandQ10H/bandQ50H/bandQ90H.
           DESIGN-SILENT in U0 (verifier note 2026-12-06): FORECAST §8.3 rows 13-14 literally read
           C_t + A_t Q_{H,g_t}(p) ("na when status NONE") and §3.4 feeds plots 13-14 from the per-tercile mirror,
           while §3.6 draws the U0 polygon from the pooled rings ("sorted on the last bar"). u0_band "pooled"
           (default: the plotted range = the drawn band) | "tercile" (the §8.3 formula: q10H/q90H of g_t in U0 too)
           | "na". The drawn U0 polygon (cone_at) is pooled under every setting.
  rangeQ10/rangeQ90 = C_t + A_t * bandQ10H / bandQ90H   ARCH §13.6 plots 13-14 ("Range q10/q90 at H [L2]")
  M_Hg     = Hazen median of abs(z) over R_{H,g_t} (order statistics by a two-sorted-run selection)   F-41
  EM_H     = A_t * M_Hg if nT >= 10H, else A_t * 0.42156 sqrt(H) (emModel = 1, "model")         F-41
  coverage S = max(1, round(H/12)); N_cov = ceil(25 H / S).                                   F-42, FI-2
           origin on engine bar t iff tau_t mod S == 0 and bar >= 513 and coneStatus in {NORMAL, PROVISIONAL}
           (FI-13) : freeze q10H, q90H, g_t, status, C_t, A_t, bar t. Scored on the first engine bar with
           bar - bar0 >= H: z = (C_{bar0+H} - C_bar0)/A_bar0, cover = q10 <= z <= q90, below z < q10, above z > q90;
           an origin with a HOLE on bars bar0+1..bar0+H is discarded and counted (covDiscard). Ring = the last N_cov
           scored origins. covPack = covN + 1e3 covIn + 1e6 covBelowN + 1e9 covAboveN (one exact parity plot).
           covHatRaw = inside/count; covNeff = count S/H; covHat = covHatRaw if covNeff >= 25 else na (plot 15,
           FI-16); covLo/covHi = Wilson 95% on (covHatRaw, covNeff); covHat0..2 per frozen tercile.
  FQS      = 100 qN qCov qData qReg; qN = min(1, nEffH/25); cs = (covNeff covHatRaw + 25*0.80)/(covNeff + 25)
           (0.80 with no scored origin); qCov = max(0, 1 - |cs - 0.80|/0.10); qData = 1 - #(GAP or HOLE on bars
           t-H+1..t)/H; qReg = gAge >= ceil(H/6) ? 1 : 0.8 (ref_s9_vol.q_reg); na while g_t is na.     F-43
  Last bar (cone_at): every anchor ring of g_T (pooled in U0) sorted; Qhat_k(p) Hazen; Qtilde_0 = 0;
           Qtilde_k = Qhat_ka + (Qhat_kb - Qhat_ka)(sqrt k - sqrt ka)/(sqrt kb - sqrt ka) between adjacent anchors;
           polygon = (T + k, C_T + A_T Qtilde_k(90)) for k = 0..H, then (T + k, C_T + A_T Qtilde_k(10)) for k = H..0.

ARCH-vs-experiment differences (ARCH wins; the usage card ref_s11_cone.md has the numbers):
  E1. Quantile estimator: E1's band code uses pandas rolling .quantile (linear, Hyndman-Fan type 7); ARCH/F-38 use
      Hazen (type 5). The parity of the S11 card is therefore run with E1's grouping/window/lag logic and the Hazen
      estimator (e1_u3_band(method="hazen")); E1 verbatim (type 7) is reported, and the port is checked against it.
  E2. Window: E1's pre-registered U3 used W // 3 = 666 per tercile with min_periods = W (no band until the ring is
      full); E1's post-hoc U3c (the 33*H rule) used W = 33 k per tercile, also min_periods = W. ARCH keeps W_g = 33 H
      for every anchor and has quantiles from the first value (the status gate decides what is shown).
  E3. HOLE skip: E1 keeps every window; ARCH skips windows with a HOLE (GAP windows kept, RT_math M-3). "Same ring
      contents" = E1's code fed with the origins ARCH keeps (ring_origins()).
  E4. Tercile: E1 = pandas rolling(500).rank(pct=True) of ewm-ATR/close (current bar included); ARCH = ta.percentrank
      of Pine ATR/close (the previous 500). Agreement 99.75-99.91 % (ref_s9_vol card D3). The parity runs feed both
      sides the same g.
  E5. U0: E1's U0 = the last W origins of every tercile; ARCH U0 = the union of the three k = H tercile rings, used
      only while the current tercile ring is below 10 H and the pooled count is >= 10 H.
  E6. Live self-check: E1 §11.7 suggests "last 200 cones"; ARCH = tau-keyed stride S, ring ceil(25 H/S), origins
      only in NORMAL/PROVISIONAL (FORECAST FI-13 spec-fill).
  E7. E14 P2 scored every origin cumulatively with a 3-state gate; ARCH uses the ring above.
  E8. Caps: E1 has none; the CME cap (ARCH §6.3, A-44, decision 2026-12-05) comes from E17 R10.5's per-dataset TEST
      coverage, and the 15m-30m cap from E17 B1 T5. Neither changes a quantile, a ring or the coverage ring (a capped
      PROVISIONAL cone still issues self-check origins: FI-13 gates on the status, and a capped cone is PROVISIONAL).
  E9. Full-history coverage on the data-lab NQ_1h (6,271 bars, 2025-03-21 .. 2026-04-15) is 0.7363 at H = 60, outside
      the S11 card's "within 3 pp of 0.80". That is the ARCH algorithm (E1-port parity passes), not a defect: the band
      exists on 3,750 bars = 62.5 independent horizons (Wilson [0.616, 0.830] contains 0.80); E1's band code on the
      same rings gives 0.747-0.779 for W = 666-1,000 (Hazen or type 7, min_periods 10 H or W) and 0.736 at W = 1,980;
      ES_1h gives 0.724; this is the CME 1h out-of-sample shortfall that made ARCH §6.3 cap the cone at H >= 40 with no
      coverage claim (E17 R10.5). Uncapped, NQ_1h at H = 20 gives 0.780 and NQL_1h at H = 60 0.789 (within 3 pp).
DESIGN-SILENT choices (parameters; the defaults follow the nearest ARCH/FORECAST text, see the card):
  hole_rule ("template" | "dt" | "none"), u0_band ("pooled" | "tercile" | "na"), cov_status ("band" | "any"), the cap-text
  precedence on CME 15m-30m charts, noneWait clipped at 0 when g_t is na after the pooled count reached 10 H,
  em_fallback_c (0.42156: MATH F-41 / FORECAST §3.7 / RT_math; ARCH prose rounds it to 0.4216), status NONE and the
  EM_H fallback while g_t is na, qData's denominator H at the start of the data, cs = 0.80 with no scored origin,
  outputs on non-engine bars (computed from the held state), quantile ("hazen" | "linear" for triage).

API (pure functions; Phase 6 SUT-R imports them)
  PARAMS, STATUS_NAME, CAP_NAME, CAP_RULES, TEXT_NAME, COLUMNS, EXACT_COLUMNS, TOL_COLUMNS, Q_TITLES, pine_round,
  horizon_constants, anchors_for, asset_class_of, cone_cap, cone_text, hazen, quantile_sorted, kth_smallest_abs,
  median_abs_hazen, wilson, cone_status, fqs_parts, QBuf, hole_flags,
  build_inputs, run_cone, sqrtk_interp, cone_at, ring_origins, e1_u3_band, e1_parity, coverage_full,
  status_timeline, compute, summarize, e1_check, poly_check, main.

CLI
  ref_s11_cone.py --data NQ_1h [--tf 60] [--symbol NQ] [--bars N] [--skip K] [--params JSON] [--out F.csv.gz]
                  (default --out: out/ref_s11_cone_<SYM>_<TF>[_H<H> when params set H][_b<N>][_s<K>].csv.gz)
                  [--inputs-from-pinets RUN.json [--terc-title T] [--hole-title T]] [--e1-parity] [--a19 3000]
                  [--a19-start BAR] [--quiet]   (A-19 window = the last N bars, or [BAR, BAR + N) with --a19-start)
  ref_s11_cone.py e1-check --pinets RUN.json --data NQ_1h [--tf 60] [--symbol NQ] [--bars N] [--skip K]
                  [--q-titles "PARITY S11 q10H [L2],PARITY S11 q50H [L2],PARITY S11 q90H [L2]"]
                  [--terc-title "terc [L2]"] [--hole-title T] [--H 60]
  ref_s11_cone.py poly-check --pinets RUN.json --summary REF.summary.json [--tol 1e-9]
  Exit codes of the checks: 0 match, 1 mismatch, 2 cannot check.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import heapq
import json
import math
import os
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402
import ref_s3_atr as s3  # noqa: E402
import ref_s6_sessions as s6  # noqa: E402
import ref_s9_vol as s9  # noqa: E402

__all__ = [
    "REFERENCE", "PARAMS", "NONE", "U0", "PROVISIONAL", "NORMAL", "STATUS_NAME", "STYLE_NAME", "CAP_NONE",
    "CAP_15_30", "CAP_CME", "CAP_NAME", "CAP_RULES", "TEXT_NAME", "COLUMNS", "EXACT_COLUMNS", "TOL_COLUMNS",
    "WARMUP_BARS", "Q_TITLES", "pine_round", "horizon_constants", "anchors_for", "asset_class_of", "cone_cap",
    "cone_text", "hazen", "quantile_sorted", "kth_smallest_abs", "median_abs_hazen", "wilson", "cone_status",
    "fqs_parts", "QBuf", "hole_flags", "build_inputs", "run_cone", "sqrtk_interp", "cone_at", "ring_origins",
    "e1_u3_band", "e1_parity", "coverage_full", "status_timeline", "compute", "summarize", "e1_check", "poly_check",
    "main",
]

REFERENCE = "ref_s11_cone"
REPO = rc.REPO
E1_DIR = os.path.join(REPO, "apex", "validation", "python", "experiments", "E1_forecast_paths")
E1_PREREG_W = 2000 // 3   # E1 pre-registered U3 window per tercile (e1_eval.py: W // 3)

NONE, U0, PROVISIONAL, NORMAL = 0, 1, 2, 3
STATUS_NAME = {NONE: "NONE", U0: "U0", PROVISIONAL: "PROVISIONAL", NORMAL: "NORMAL"}
STYLE_NAME = {0: "none", 1: "solid", 2: "dashed"}
CAP_NONE, CAP_15_30, CAP_CME = 0, 1, 2
CAP_NAME = {CAP_NONE: "none", CAP_15_30: "15m-30m beyond H = 20", CAP_CME: "CME 5m-1h at H >= 40"}
# ARCH §6.3 / BUILD_PLAN S11: each cap is one constant block, so a VP-D4 lift per root and TF is a one-line change.
CAP_RULES: Dict[int, Dict[str, Any]] = {
    CAP_15_30: {"tf_min": (15, 30), "H_gt": 20, "classes": None},              # E17 B1 T5 (any asset class)
    CAP_CME: {"tf_min": (5, 60), "H_ge": 40, "classes": ("EQIDX", "ENERGY")},  # E17 R10.5 / R10b; A-44
}
TEXT_NAME = {0: "", 1: "range provisional (n_eff {n})", 2: "range provisional beyond 20 bars on 15m (E17)",
             3: "range provisional beyond 40 bars on CME 5m-1h (E17)", 4: "not regime-adjusted",
             5: "not enough history for a range (needs \u2248 {N} more bars)"}
EQIDX_ROOTS = ("ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K")   # MATH F-05 / ARCH §8.2
ENERGY_ROOTS = ("CL", "MCL")
METALS_ROOTS = ("GC", "MGC", "SI")
QPS = (10.0, 50.0, 90.0)
WILSON_Z = 1.959964

PARAMS: Dict[str, Any] = {
    "H": None,                # None = ARCH §17.3 Auto (ref_s6_sessions.default_horizon): 20 on 15-30m, else 60
    "atr_len": 14,            # F-02 A
    "pct_len": 500,           # F-19 window
    "terc_cuts": [33.33, 66.67],  # F-19
    "pct_na_rule": "docs",    # refcommon.percentrank (docs: na until bar 513; S9 card gates PineTS to the same)
    "compare": "raw",         # "raw" (PineTS, research code) | "tv9" (nine-digit operator rounding)
    "window_mult": 33,        # W_g = 33 H (F-37; E1 §11.4)
    "neff_normal": 25,        # F-40
    "neff_prov": 10,          # F-40
    "quantile": "hazen",      # F-38 | "linear" (E1's pandas type 7; triage only)
    "anchors": None,          # None = F-37 set; a list overrides (ARCH §16.6 rung 4: 6 anchors)
    "hole_rule": "template",  # F-06 "not a scheduled break": "template" | "dt" (any open-gap beyond tf) | "none"
    "hole_minutes": 240,      # F-06 "> 4 h"
    "gap_mult": 4.0,          # F-06 GAP (Q_data only)
    "gap_compare": "tv9",     # ref_s3_atr.gap_bar default (S3 card)
    "cap_15_30": True,        # F-40 / FORECAST §3.6 (E17 B1 T5; VC)
    "cap_cme": True,          # ARCH §6.3 / F-40 / A-44: EQIDX or ENERGY, TF 5m-1h, H >= 40 (decision 2026-12-05)
    "asset_class": None,      # None = F-05 from the run_pinets.mjs preset of --symbol (root + type); else a class name
    "u0_band": "pooled",      # FORECAST §3.6 (U0 band = pooled quantiles) | "tercile" (FORECAST §8.3 literal) | "na"
    "cov_status": "band",     # FORECAST §4.1 FI-13: origins only in NORMAL/PROVISIONAL | "any" (any tercile band)
    "cov_target": 0.80,       # F-42/F-43
    "fqs_n": 25.0,            # F-43 Q_n and the c_s prior weight
    "fqs_width": 0.10,        # F-43 Q_cov
    "em_fallback_c": 0.42156,  # F-41 (Phi^-1(0.75) * 0.625 = 0.421556...)
    "warm_bars": 513,         # F-07 / FORECAST §4.1 "bar >= 513"
    "engine": "dataOK",       # ARCH §4.2 E0 | "all" (triage)
    "atr_round": None,        # PineTS triage: round A to this many decimals (PineTS rounds ta.* outputs to 10)
}

COLUMNS = ["time", "terc", "holeBar", "gapBar", "integFlag", "engine", "nH0", "nH1", "nH2", "nHPack", "nEffH",
           "nEffPool", "coneStatusRaw", "coneStatus", "coneCap", "coneStyle", "coneText", "coneCode", "noneWait",
           "n7Wait", "q10H", "q50H", "q90H", "bandQ10H", "bandQ50H", "bandQ90H", "rangeQ10", "rangeQ90", "M_Hg", "EM_H",
           "emModel", "covOrigin", "covScored", "covDiscard", "covPending", "covN", "covIn", "covBelowN", "covAboveN",
           "covPack", "covHatRaw", "covNeff", "covHat", "covLo", "covHi", "covHat0", "covHat1", "covHat2", "gAge",
           "qN", "qCov", "qData", "qReg", "fqs", "a19Diff"]
EXACT_COLUMNS = ["terc", "holeBar", "gapBar", "integFlag", "engine", "nH0", "nH1", "nH2", "nHPack", "coneStatusRaw",
                 "coneStatus", "coneCap", "coneStyle", "coneText", "coneCode", "noneWait", "n7Wait", "emModel",
                 "covOrigin", "covScored", "covDiscard", "covPending", "covN", "covIn", "covBelowN", "covAboveN",
                 "covPack", "gAge", "qReg"]
TOL_COLUMNS = [c for c in COLUMNS if c not in EXACT_COLUMNS and c != "time"]
# terc is na until bar 513 under the docs rule; PineTS's unguarded ta.percentrank has numbers on bars 500-512 (the
# S9 card gates it). Every cone column is compared from bar 0 (the na pattern is part of the contract).
WARMUP_BARS = {"terc": 513, "gAge": 513}


# =====================================================================================================================
# Small helpers
# =====================================================================================================================
def _f(x: Any) -> np.ndarray:
    return np.asarray(x, dtype=np.float64)


def _params(params: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    p = dict(PARAMS)
    for k, v in (params or {}).items():
        if k not in PARAMS:
            raise KeyError(f"unknown parameter {k!r}; known: {sorted(PARAMS)}")
        p[k] = v
    for k, allowed in (("quantile", ("hazen", "linear")), ("hole_rule", ("template", "dt", "none")),
                       ("u0_band", ("pooled", "tercile", "na")), ("cov_status", ("band", "any")),
                       ("compare", ("raw", "tv9")), ("gap_compare", ("raw", "tv9")),
                       ("pct_na_rule", ("docs", "pinets")), ("engine", ("dataOK", "all"))):
        if p[k] not in allowed:
            raise ValueError(f"{k} must be one of {allowed}")
    if p["asset_class"] is not None and p["asset_class"] not in ("EQIDX", "ENERGY", "METALS", "CRYPTO", "OTHER"):
        raise ValueError("asset_class must be None or one of EQIDX, ENERGY, METALS, CRYPTO, OTHER")
    return p


def _le(a: float, b: float, compare: str) -> bool:
    if a != a or b != b:
        return False
    if compare == "tv9":
        return bool(rc.cmp9(np.array([a]), "<=", np.array([b]))[0])
    return a <= b


def _lt(a: float, b: float, compare: str) -> bool:
    if a != a or b != b:
        return False
    if compare == "tv9":
        return bool(rc.cmp9(np.array([a]), "<", np.array([b]))[0])
    return a < b


def pine_round(x: float) -> int:
    """Pine math.round: nearest integer, ties rounding up (docs Functions.md 6578). Python's round() is banker's."""
    return int(math.floor(x + 0.5))


def anchors_for(H: int) -> List[int]:
    """F-37 anchors K(H) = {1, 3, round(H/6), round(H/3), round(H/2), round(2H/3), round(5H/6), H}, de-duplicated,
    ascending; values outside 1..H dropped (only possible for H < 3, outside the input's range)."""
    H = int(H)
    ks = [1, 3, pine_round(H / 6), pine_round(H / 3), pine_round(H / 2), pine_round(2 * H / 3), pine_round(5 * H / 6), H]
    return sorted({k for k in ks if 1 <= k <= H})


def asset_class_of(root: Optional[str], type_: Optional[str]) -> str:
    """MATH F-05 / ARCH §8.2: EQIDX / ENERGY / METALS by syminfo.root only when syminfo.type == "futures" (a stock whose
    root is CL is OTHER, E12 R10 pass 2); CRYPTO when syminfo.type == "crypto"; else OTHER."""
    r, t = str(root or "").upper(), str(type_ or "")
    if t == "futures":
        if r in EQIDX_ROOTS:
            return "EQIDX"
        if r in ENERGY_ROOTS:
            return "ENERGY"
        if r in METALS_ROOTS:
            return "METALS"
    if t == "crypto":
        return "CRYPTO"
    return "OTHER"


def _symbol_class(symbol: Optional[str]) -> Optional[str]:
    """F-05 class of a run_pinets.mjs preset (root from ref_s3_atr.PRESETS, which mirrors the harness); None if the
    preset is unknown."""
    if not symbol or symbol.upper() not in s3.PRESETS:
        return None
    pr = s3.PRESETS[symbol.upper()]
    return asset_class_of(pr["root"], pr["type"])


def cone_cap(tf_min: Optional[int], H: int, asset_class: Optional[str], cap_15_30: bool = True,
             cap_cme: bool = True) -> int:
    """ARCH §6.3 / F-40 cap in force for a chart (a constant per run): CAP_15_30 (15 <= TF <= 30 min, H > 20) wins over
    CAP_CME (class EQIDX/ENERGY, 5 <= TF <= 60 min, H >= 40) when both apply (DESIGN-SILENT; S11 card); else 0."""
    if tf_min is None:
        return CAP_NONE
    tf, H = int(tf_min), int(H)
    r15 = CAP_RULES[CAP_15_30]
    if cap_15_30 and r15["tf_min"][0] <= tf <= r15["tf_min"][1] and H > r15["H_gt"]:
        return CAP_15_30
    rc_ = CAP_RULES[CAP_CME]
    if cap_cme and asset_class in rc_["classes"] and rc_["tf_min"][0] <= tf <= rc_["tf_min"][1] and H >= rc_["H_ge"]:
        return CAP_CME
    return CAP_NONE


def cone_text(status: int, cap: int) -> int:
    """FORECAST §3.6 status text code (TEXT_NAME): NORMAL 0; PROVISIONAL 1, or 2/3 under CAP_15_30/CAP_CME; U0 4;
    NONE 5."""
    if status == NORMAL:
        return 0
    if status == PROVISIONAL:
        return 2 if cap == CAP_15_30 else 3 if cap == CAP_CME else 1
    return 4 if status == U0 else 5


def horizon_constants(H: int, tf_min: Optional[int] = None, window_mult: int = 33,
                      em_fallback_c: float = 0.42156, asset_class: Optional[str] = None) -> Dict[str, Any]:
    """The per-H constants of FORECAST §7.3 / ARCH §17.3 (S, W_g, N_cov, anchors, history needed, windows) and the
    §6.3 caps for (tf_min, H, asset_class)."""
    H = int(H)
    S = max(1, pine_round(H / 12))
    return {
        "H": H, "S": S, "anchors": anchors_for(H), "W_g": window_mult * H, "N_cov": int(math.ceil(25 * H / S)),
        "normal_bars": 75 * H + 500 + H, "provisional_bars": 30 * H + 500 + H, "u0_pooled_count": 10 * H,
        "shock_window": int(math.ceil(H / 4)), "invalidated_bars": int(math.ceil(H / 6)),
        "em_fallback_atr": em_fallback_c * math.sqrt(H),
        "cap_15_30": bool(tf_min is not None and 15 <= int(tf_min) <= 30 and H > 20),
        "asset_class": asset_class,
        "cap_cme": bool(tf_min is not None and asset_class in ("EQIDX", "ENERGY") and 5 <= int(tf_min) <= 60
                        and H >= 40),
        "cap": cone_cap(tf_min, H, asset_class),
    }


def hazen(sorted_vals: Sequence[float], p: float) -> float:
    """F-38 Hazen quantile (Hyndman-Fan type 5) of an ascending sequence; p in [0, 100]; n = 0 -> na."""
    n = len(sorted_vals)
    if n == 0:
        return math.nan
    kap = p * n / 100.0 - 0.5
    if kap <= 0:
        return float(sorted_vals[0])
    if kap >= n - 1:
        return float(sorted_vals[n - 1])
    i = int(math.floor(kap))
    f = kap - i
    return float(sorted_vals[i]) * (1.0 - f) + float(sorted_vals[i + 1]) * f


def _linear(sorted_vals: Sequence[float], p: float) -> float:
    """Hyndman-Fan type 7 (numpy/pandas 'linear'): h = (n - 1) p/100. E1's estimator (triage only)."""
    n = len(sorted_vals)
    if n == 0:
        return math.nan
    h = (n - 1) * p / 100.0
    i = int(math.floor(h))
    if i >= n - 1:
        return float(sorted_vals[n - 1])
    f = h - i
    lo = float(sorted_vals[i])
    return lo + f * (float(sorted_vals[i + 1]) - lo)


def quantile_sorted(sorted_vals: Sequence[float], p: float, method: str = "hazen") -> float:
    return hazen(sorted_vals, p) if method == "hazen" else _linear(sorted_vals, p)


def kth_smallest_abs(s: Sequence[float], i: int, m: Optional[int] = None) -> float:
    """The i-th (0-based) smallest abs(x) of an ascending sequence s, in O(log n): the abs values are the merge of the
    negated, reversed negative part a = (-s[m-1], ..., -s[0]) and the non-negative part b = (s[m], ..., s[n-1]),
    m = #(x < 0) (F-41 "two-sorted-array selection")."""
    n = len(s)
    if not 0 <= i < n:
        raise IndexError("i out of range")
    if m is None:
        m = bisect.bisect_left(s, 0.0)
    la, lb = m, n - m

    def a(j: int) -> float:
        return -s[m - 1 - j]

    def b(j: int) -> float:
        return s[m + j]

    lo, hi = max(0, i + 1 - lb), min(i + 1, la)        # x = how many of the first i+1 come from a
    while lo < hi:
        x = (lo + hi) // 2
        y = i + 1 - x
        if x < la and y > 0 and a(x) < b(y - 1):
            lo = x + 1
        else:
            hi = x
    x = lo
    y = i + 1 - x
    cand = []
    if x > 0:
        cand.append(a(x - 1))
    if y > 0:
        cand.append(b(y - 1))
    return float(max(cand))


def median_abs_hazen(s: Sequence[float]) -> float:
    """F-41 M = Hazen median (p = 50) of abs(z) from the ascending mirror s, via kth_smallest_abs."""
    n = len(s)
    if n == 0:
        return math.nan
    kap = 50.0 * n / 100.0 - 0.5
    if kap <= 0:
        return kth_smallest_abs(s, 0)
    if kap >= n - 1:
        return kth_smallest_abs(s, n - 1)
    m = bisect.bisect_left(s, 0.0)
    i = int(math.floor(kap))
    f = kap - i
    return kth_smallest_abs(s, i, m) * (1.0 - f) + kth_smallest_abs(s, i + 1, m) * f


def wilson(p: float, n: float, z: float = WILSON_Z) -> Tuple[float, float]:
    """Wilson score interval for a proportion p on a (possibly non-integer) n (F-42: n = n_eff,cov). na if n <= 0."""
    if not (n > 0) or p != p:
        return math.nan, math.nan
    z2 = z * z
    den = 1.0 + z2 / n
    c = (p + z2 / (2.0 * n)) / den
    h = z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / den
    return c - h, c + h


def cone_status(n_terc: int, n_pooled: int, H: int, g_valid: bool = True, cap: bool = False, neff_normal: int = 25,
                neff_prov: int = 10) -> Tuple[int, int, bool]:
    """ARCH §6.3 / F-40 status machine on the k = H ring sizes: (status, style, emModel).
    status: g na -> NONE; n_terc >= 25H NORMAL; >= 10H PROVISIONAL; else pooled >= 10H U0; else NONE; a cap (any
    truthy `cap`: CAP_15_30 or CAP_CME, see cone_cap) turns NORMAL into PROVISIONAL. style: 0 none, 1 solid (NORMAL;
    U0 with pooled >= 25H and no cap), 2 dashed.
    emModel (F-41 fallback): the tercile ring has n_eff < 10 (n_terc < 10H), or g is na."""
    if not g_valid:
        return NONE, 0, True
    if n_terc >= neff_normal * H:
        st = NORMAL
    elif n_terc >= neff_prov * H:
        st = PROVISIONAL
    elif n_pooled >= neff_prov * H:
        st = U0
    else:
        st = NONE
    if cap and st == NORMAL:
        st = PROVISIONAL
    style = 0 if st == NONE else 1 if st == NORMAL else 2 if st == PROVISIONAL else \
        (1 if (n_pooled >= neff_normal * H and not cap) else 2)
    return st, style, not (n_terc >= neff_prov * H)


def fqs_parts(neff_cone: float, neff_cov: float, cov_hat: float, q_data: float, q_reg: float, target: float = 0.80,
              n0: float = 25.0, width: float = 0.10) -> Dict[str, float]:
    """F-43: FQS = 100 Q_n Q_cov Q_data Q_reg; Q_n = min(1, n_eff/25); c_s = (n c + 25 * 0.80)/(n + 25) with
    n = n_eff,cov (c_s = 0.80 with no scored origin: cov_hat na or neff_cov 0); Q_cov = max(0, 1 - |c_s - 0.80|/0.10).
    neff_cone na -> qN and fqs na (g na)."""
    if neff_cov > 0 and cov_hat == cov_hat:
        cs = (neff_cov * cov_hat + n0 * target) / (neff_cov + n0)
    else:
        cs = target
    q_cov = max(0.0, 1.0 - abs(cs - target) / width)
    if neff_cone != neff_cone:
        return {"cs": cs, "qCov": q_cov, "qN": math.nan, "fqs": math.nan}
    q_n = min(1.0, neff_cone / n0)
    return {"cs": cs, "qCov": q_cov, "qN": q_n, "fqs": 100.0 * q_n * q_cov * q_data * q_reg}


class QBuf:
    """ARCH §6.1 `QBuf`: one cone ring (capacity cap; push until full, then overwrite the oldest at `head`) with an
    optional ascending sorted mirror (insert/evict by binary search). E14 P2 port, written from F-37/F-38."""

    __slots__ = ("ring", "head", "cap", "mirror")

    def __init__(self, cap: int, mirror_on: bool = False) -> None:
        if cap < 1:
            raise ValueError("cap must be >= 1")
        self.ring: List[float] = []
        self.head = 0
        self.cap = int(cap)
        self.mirror: Optional[List[float]] = [] if mirror_on else None

    def __len__(self) -> int:
        return len(self.ring)

    def push(self, z: float) -> Optional[float]:
        """Append z; returns the evicted value (None while not full)."""
        old = None
        if len(self.ring) < self.cap:
            self.ring.append(z)
        else:
            old = self.ring[self.head]
            self.ring[self.head] = z
            self.head = (self.head + 1) % self.cap
        if self.mirror is not None:
            if old is not None:
                j = bisect.bisect_left(self.mirror, old)
                if j >= len(self.mirror) or self.mirror[j] != old:
                    raise AssertionError("mirror out of sync")
                del self.mirror[j]
            bisect.insort(self.mirror, z)
        return old

    def chrono(self) -> List[float]:
        """Values oldest -> newest."""
        if len(self.ring) < self.cap:
            return list(self.ring)
        return self.ring[self.head:] + self.ring[: self.head]

    def sorted_values(self) -> List[float]:
        return list(self.mirror) if self.mirror is not None else sorted(self.ring)

    def quantile(self, p: float, method: str = "hazen") -> float:
        return quantile_sorted(self.mirror if self.mirror is not None else sorted(self.ring), p, method)


# =====================================================================================================================
# Inputs: tercile, HOLE, GAP, engine mask, tau
# =====================================================================================================================
def hole_flags(time_ms: Any, tf_ms: int, template: Optional[str], rule: str = "template", minutes: float = 240,
               tz_rule: str = "zoneinfo") -> np.ndarray:
    """F-06 HOLE_t: the time between bar t-1's close (time + tf) and bar t's open, minus the template's scheduled break
    time inside it (ref_s6_sessions.break_calendar / trading_time), exceeds `minutes` (strict). rule "dt" ignores the
    calendar (any gap beyond tf; S3's holeCand superset); "none" gives no HOLE (E1's construction). Templates None and
    CRYPTO have no scheduled breaks. Bar 0 is never a HOLE."""
    t = np.asarray(time_ms, dtype=np.int64)
    N = len(t)
    out = np.zeros(N, dtype=bool)
    if rule == "none" or N < 2:
        return out
    prev_close = t[:-1] + int(tf_ms)
    cur_open = t[1:]
    if rule == "template" and template not in (None, "CRYPTO"):
        cal = s6.break_calendar(template, int(t[0]), int(t[-1]) + int(tf_ms), tz_rule)
        bs = cal["bs"].to_numpy(dtype=np.int64)
        be = cal["be"].to_numpy(dtype=np.int64)
        gap = s6.trading_time(cur_open, bs, be) - s6.trading_time(prev_close, bs, be)
    else:
        gap = cur_open - prev_close
    out[1:] = gap > float(minutes) * 60_000.0
    return out


def _template_of(symbol: Optional[str]) -> Optional[str]:
    if not symbol or symbol.upper() not in s6.SYMBOL_PRESETS:
        return None
    return s6.template_for(s6.symbol_info(symbol))


def build_inputs(df: pd.DataFrame, tf_min: int, symbol: Optional[str] = None,
                 params: Optional[Mapping[str, Any]] = None, *, terc: Optional[Any] = None,
                 hole: Optional[Any] = None) -> Dict[str, Any]:
    """Every series the cone reads, from the bars of `df` (refcommon.load output; row i = bar_index i). `terc` and
    `hole` override the reference's own tercile / HOLE (e.g. the Pine's plots, for a same-ring-contents check)."""
    p = _params(params)
    cmpm = p["compare"]
    t = df["time"].to_numpy(dtype=np.int64)
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    tf_ms = int(tf_min) * 60_000
    a14 = rc.atr(h, l, c, int(p["atr_len"]))
    if p["atr_round"] is not None:
        a14 = np.round(a14, int(p["atr_round"]))
    ok = s9.data_ok(o, h, l, c, t, a14, cmpm)
    with np.errstate(invalid="ignore", divide="ignore"):
        ac = np.where(s9._cmp(c, ">", 0.0, cmpm) & s9._cmp(a14, ">", 0.0, cmpm), a14 / c, np.nan)
    psi = rc.percentrank(ac, int(p["pct_len"]), na_rule=p["pct_na_rule"], round9_compare=(cmpm == "tv9"))
    g_own = s9.tercile(psi, p["terc_cuts"], cmpm)
    template = _template_of(symbol)
    hole_own = hole_flags(t, tf_ms, template, p["hole_rule"], p["hole_minutes"])
    g = g_own if terc is None else _f(terc)
    hl = hole_own if hole is None else np.asarray(np.nan_to_num(_f(hole), nan=0.0) != 0, dtype=bool)
    gap = s3.gap_bar(o, c, a14, float(p["gap_mult"]), p["gap_compare"])
    engine = ok if p["engine"] == "dataOK" else np.ones(len(t), dtype=bool)
    return {"time": t, "open": o, "high": h, "low": l, "close": c, "atr14": a14, "dataOK": ok, "engine": engine,
            "psi": psi, "terc": g, "terc_own": g_own, "hole": hl, "hole_own": hole_own, "gap": gap,
            "tau": s3.tau(t, tf_ms), "tf_ms": tf_ms, "tf_min": int(tf_min), "template": template}


# =====================================================================================================================
# The engine (ARCH §4.2 E12)
# =====================================================================================================================
def run_cone(close: Any, atr14: Any, terc: Any, hole: Any, engine: Any, tau: Any, H: int, tf_min: int,
             params: Optional[Mapping[str, Any]] = None, *, gap: Optional[Any] = None,
             a19_window: Optional[Tuple[int, int]] = None,
             asset_class: Optional[str] = None) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    """Run M20 over every bar. Returns (per-bar columns, final state). a19_window = (first, last_exclusive): on those
    bars every tercile's k = H mirror quantiles are compared with a full re-sort of the ring (column a19Diff).
    asset_class (F-05; params["asset_class"] overrides it) decides the CME cap."""
    p = _params(params)
    C, A, G = _f(close), _f(atr14), _f(terc)
    HL = np.asarray(hole, dtype=bool)
    EN = np.asarray(engine, dtype=bool)
    TAU = np.asarray(tau, dtype=np.int64)
    GP = np.zeros(len(C), dtype=bool) if gap is None else np.asarray(gap, dtype=bool)
    N = len(C)
    H = int(H)
    acls = p["asset_class"] if p["asset_class"] is not None else asset_class
    hc = horizon_constants(H, tf_min, int(p["window_mult"]), float(p["em_fallback_c"]), acls)
    K = sorted(set(int(k) for k in p["anchors"])) if p["anchors"] else hc["anchors"]
    if H not in K:
        raise ValueError("the anchor set must contain H")
    W, S, NCOV = hc["W_g"], hc["S"], hc["N_cov"]
    cap = cone_cap(tf_min, H, acls, bool(p["cap_15_30"]), bool(p["cap_cme"]))
    qm, cmpm = p["quantile"], p["compare"]
    emc = float(p["em_fallback_c"]) * math.sqrt(H)
    warm_bars = int(p["warm_bars"])
    target, fq_n, fq_w = float(p["cov_target"]), float(p["fqs_n"]), float(p["fqs_width"])

    rings: Dict[int, List[QBuf]] = {k: [QBuf(W, mirror_on=(k == H)) for _ in range(3)] for k in K}
    holec = np.concatenate([[0], np.cumsum(HL.astype(np.int64))])
    integ = HL | GP
    intc = np.concatenate([[0], np.cumsum(integ.astype(np.int64))])
    g_age = s9.tercile_age(G)
    q_reg = s9.q_reg(g_age, H)

    col = {name: np.full(N, np.nan) for name in COLUMNS if name != "time"}
    skips = {k: {"A": 0, "g": 0, "hole": 0, "appended": 0} for k in K}
    pending: collections.deque = collections.deque()
    cov_ring: collections.deque = collections.deque()
    cov_all: List[Dict[str, Any]] = []
    n_discard = 0
    n_origins = 0
    cnt = {"in": 0, "below": 0, "above": 0, "g_n": [0, 0, 0], "g_in": [0, 0, 0]}

    def _ring_add(r: Mapping[str, Any], sign: int) -> None:
        cnt["in"] += sign * r["cover"]
        cnt["below"] += sign * r["below"]
        cnt["above"] += sign * r["above"]
        cnt["g_n"][r["g"]] += sign
        cnt["g_in"][r["g"]] += sign * r["cover"]
    a19 = {"bars": 0, "compared": 0, "mismatches": 0, "max_abs_diff": 0.0, "window": list(a19_window) if a19_window
           else None, "mirror_equals_sorted_ring": True}

    for t in range(N):
        ct, at, gt = C[t], A[t], G[t]
        a_ok = at == at and at > 0
        if EN[t]:
            # 1. ring appends (z from close[k], atr14[k], g[k]; no origin queue)
            for k in K:
                s = t - k
                if s < 0:
                    continue
                As = A[s]
                if not (As == As and As > 0):
                    skips[k]["A"] += 1
                    continue
                gs = G[s]
                if gs != gs:
                    skips[k]["g"] += 1
                    continue
                if holec[t + 1] - holec[s + 1] > 0:
                    skips[k]["hole"] += 1
                    continue
                rings[k][int(gs)].push((ct - C[s]) / As)
                skips[k]["appended"] += 1
            # 2. coverage scoring (first engine bar with bar - bar0 >= H)
            while pending and t - pending[0]["bar0"] >= H:
                o = pending.popleft()
                b0 = o["bar0"]
                if holec[b0 + H + 1] - holec[b0 + 1] > 0:
                    n_discard += 1
                    continue
                z = (C[b0 + H] - o["C"]) / o["A"]
                rec = {"bar0": b0, "bar": t, "g": o["g"], "status": o["status"], "z": z, "q10": o["q10"],
                       "q90": o["q90"], "cover": _le(o["q10"], z, cmpm) and _le(z, o["q90"], cmpm),
                       "below": _lt(z, o["q10"], cmpm), "above": _lt(o["q90"], z, cmpm)}
                cov_ring.append(rec)
                _ring_add(rec, 1)
                cov_all.append(rec)
                if len(cov_ring) > NCOV:
                    _ring_add(cov_ring.popleft(), -1)
                col["covScored"][t] = 1.0 if np.isnan(col["covScored"][t]) else col["covScored"][t] + 1.0
        # 3. read-outs from the state (every bar; state changes only on engine bars)
        sizes = [len(rings[H][g]) for g in range(3)]
        col["nH0"][t], col["nH1"][t], col["nH2"][t] = sizes
        col["nHPack"][t] = sizes[0] + 1e4 * sizes[1] + 1e8 * sizes[2]
        pooled = sum(sizes)
        col["nEffPool"][t] = pooled / H
        if gt == gt:
            g = int(gt)
            ring = rings[H][g]
            mir = ring.mirror
            nT = len(mir)
            col["terc"][t] = g
            col["nEffH"][t] = nT / H
            if nT:
                q = [quantile_sorted(mir, pp, qm) for pp in QPS]
                col["q10H"][t], col["q50H"][t], col["q90H"][t] = q
                col["M_Hg"][t] = median_abs_hazen(mir)
            st, style, em_model = cone_status(nT, pooled, H, True, cap, int(p["neff_normal"]), int(p["neff_prov"]))
            st_raw = cone_status(nT, pooled, H, True, CAP_NONE, int(p["neff_normal"]), int(p["neff_prov"]))[0]
            if nT < int(p["neff_prov"]) * H:
                col["n7Wait"][t] = 3 * (int(p["neff_prov"]) * H - nT)
            if st in (NORMAL, PROVISIONAL):
                band = [col["q10H"][t], col["q50H"][t], col["q90H"][t]]
            elif st == U0 and p["u0_band"] == "pooled":
                merged = list(heapq.merge(*(rings[H][gg].mirror for gg in range(3))))
                band = [quantile_sorted(merged, pp, qm) for pp in QPS]
            elif st == U0 and p["u0_band"] == "tercile":
                band = [col["q10H"][t], col["q50H"][t], col["q90H"][t]]
            else:
                band = [math.nan] * 3
        else:
            st, style, band, em_model, nT = NONE, 0, [math.nan] * 3, True, 0
            st_raw = NONE
        col["coneStatusRaw"][t] = st_raw
        col["coneStatus"][t] = st
        col["coneCap"][t] = cap
        col["coneStyle"][t] = style
        col["coneText"][t] = cone_text(st, cap)
        col["coneCode"][t] = st + 10 * style + 100 * col["coneText"][t] + 1000 * cap + 10000 * st_raw
        if st == NONE:
            col["noneWait"][t] = max(0, int(p["neff_prov"]) * H - pooled)
        col["bandQ10H"][t], col["bandQ50H"][t], col["bandQ90H"][t] = band
        if a_ok:
            col["rangeQ10"][t] = ct + at * band[0]
            col["rangeQ90"][t] = ct + at * band[2]
            col["EM_H"][t] = at * (emc if em_model else col["M_Hg"][t])
            col["emModel"][t] = 1.0 if em_model else 0.0
        # 4. coverage origin (engine bar, tau stride, warm, status; FI-13)
        if EN[t]:
            ok_status = st in (NORMAL, PROVISIONAL) if p["cov_status"] == "band" else (gt == gt and nT > 0)
            if (TAU[t] % S == 0 and t >= warm_bars and ok_status and a_ok
                    and col["q10H"][t] == col["q10H"][t] and col["q90H"][t] == col["q90H"][t]):
                pending.append({"bar0": t, "C": ct, "A": at, "q10": col["q10H"][t], "q90": col["q90H"][t],
                                "g": int(gt), "status": st})
                col["covOrigin"][t] = 1.0
                n_origins += 1
        if np.isnan(col["covOrigin"][t]):
            col["covOrigin"][t] = 0.0
        if np.isnan(col["covScored"][t]):
            col["covScored"][t] = 0.0
        ncov = len(cov_ring)
        inside = cnt["in"]
        col["covDiscard"][t] = n_discard
        col["covPending"][t] = len(pending)
        col["covN"][t] = ncov
        col["covIn"][t] = inside
        col["covBelowN"][t] = cnt["below"]
        col["covAboveN"][t] = cnt["above"]
        col["covPack"][t] = ncov + 1e3 * inside + 1e6 * cnt["below"] + 1e9 * cnt["above"]
        neff = ncov * S / H
        col["covNeff"][t] = neff
        if ncov:
            chat = inside / ncov
            col["covHatRaw"][t] = chat
            col["covHat"][t] = chat if neff >= fq_n else math.nan
            col["covLo"][t], col["covHi"][t] = wilson(chat, neff)
            for g in range(3):
                if cnt["g_n"][g]:
                    col[f"covHat{g}"][t] = cnt["g_in"][g] / cnt["g_n"][g]
        else:
            chat = math.nan
        # 5. FQS (F-43)
        col["gAge"][t] = g_age[t]
        col["qReg"][t] = q_reg[t]
        lo = max(0, t - H + 1)
        col["qData"][t] = 1.0 - (intc[t + 1] - intc[lo]) / H
        col["holeBar"][t] = 1.0 if HL[t] else 0.0
        col["gapBar"][t] = 1.0 if GP[t] else 0.0
        col["integFlag"][t] = 1.0 if integ[t] else 0.0
        col["engine"][t] = 1.0 if EN[t] else 0.0
        fq = fqs_parts(nT / H if gt == gt else math.nan, neff, chat, col["qData"][t], col["qReg"][t],
                       target, fq_n, fq_w)
        col["qCov"][t] = fq["qCov"]
        if gt == gt:
            col["qN"][t] = fq["qN"]
            col["fqs"][t] = fq["fqs"]
        # 6. A-19: incremental mirror vs a full re-sort of the ring
        if a19_window and a19_window[0] <= t < a19_window[1]:
            a19["bars"] += 1
            worst = 0.0
            for g in range(3):
                rb = rings[H][g]
                srt = sorted(rb.ring)
                if srt != rb.mirror:
                    a19["mirror_equals_sorted_ring"] = False
                for pp in QPS:
                    x, y = quantile_sorted(rb.mirror, pp, qm), quantile_sorted(srt, pp, qm)
                    if x == x or y == y:
                        a19["compared"] += 1
                        d = abs(x - y) if (x == x and y == y) else math.inf
                        if d != 0.0:
                            a19["mismatches"] += 1
                        worst = max(worst, d)
            col["a19Diff"][t] = worst
            a19["max_abs_diff"] = max(a19["max_abs_diff"], worst)

    state = {"H": H, "anchors": K, "constants": hc, "cap": cap, "rings": rings, "pending": list(pending),
             "cov_ring": list(cov_ring), "cov_all": cov_all, "n_discard": n_discard, "n_origins": n_origins,
             "skips": skips, "a19": a19, "params": p}
    return col, state


# =====================================================================================================================
# The last-bar cone (ARCH §4.3 V1; F-39, F-40)
# =====================================================================================================================
def sqrtk_interp(anchor_q: Mapping[int, float], H: int) -> np.ndarray:
    """F-39: Qtilde_k for k = 0..H from anchor values {k: Qhat_k}; Qtilde_0 = 0; linear in sqrt(k) between adjacent
    anchors with a value (an anchor whose ring is empty is skipped, DESIGN-SILENT); na beyond the last valued
    anchor."""
    ks = sorted(k for k, v in anchor_q.items() if v == v)
    out = np.full(int(H) + 1, np.nan)
    out[0] = 0.0
    pts = [(0, 0.0)] + [(k, float(anchor_q[k])) for k in ks]
    for (ka, qa), (kb, qb) in zip(pts[:-1], pts[1:]):
        ra, rb = math.sqrt(ka), math.sqrt(kb)
        for k in range(ka, kb + 1):
            if k > H:
                break
            if k == ka:
                out[k] = qa
            elif k == kb:
                out[k] = qb
            else:
                out[k] = qa + (qb - qa) * (math.sqrt(k) - ra) / (rb - ra)
    return out


def cone_at(state: Mapping[str, Any], bar: int, close_t: float, atr_t: float, g_t: float, status: int,
            quantile: str = "hazen") -> Dict[str, Any]:
    """The cone the Pine draws on bar `bar` (the last bar of a run): every anchor ring of the current tercile (all
    three pooled in U0) sorted once, Hazen Qhat_k(10/50/90), sqrt(k) interpolation and the closed polygon (upper k =
    0..H, then lower k = H..0; x = bar + k, xloc.bar_index). NONE or an invalid A -> drawn False."""
    H, K = int(state["H"]), list(state["anchors"])
    res: Dict[str, Any] = {"bar": int(bar), "H": H, "anchors": K, "status": STATUS_NAME[int(status)],
                           "tercile": None if g_t != g_t else int(g_t), "close": float(close_t),
                           "atr14": float(atr_t), "drawn": False}
    if int(status) == NONE or not (atr_t == atr_t and atr_t > 0) or g_t != g_t:
        return res
    rings = state["rings"]
    qhat: Dict[str, Dict[int, float]] = {str(int(pp)): {} for pp in QPS}
    sizes = {}
    for k in K:
        if int(status) == U0:
            vals = sorted(v for gg in range(3) for v in rings[k][gg].ring)
        else:
            vals = rings[k][int(g_t)].sorted_values()
        sizes[k] = len(vals)
        for pp in QPS:
            qhat[str(int(pp))][k] = quantile_sorted(vals, pp, quantile)
    qt = {pk: sqrtk_interp(v, H) for pk, v in qhat.items()}
    upper = close_t + atr_t * qt["90"]
    lower = close_t + atr_t * qt["10"]
    poly = [(int(bar) + k, float(upper[k])) for k in range(H + 1)] + \
           [(int(bar) + k, float(lower[k])) for k in range(H, -1, -1)]
    res.update({"drawn": True, "pooled": int(status) == U0, "ring_sizes": {str(k): v for k, v in sizes.items()},
                "qhat": {pk: {str(k): v for k, v in d.items()} for pk, d in qhat.items()},
                "qtilde": {pk: [float(x) for x in v] for pk, v in qt.items()},
                "upper": [float(x) for x in upper], "lower": [float(x) for x in lower],
                "polygon": [{"index": x, "price": y} for x, y in poly]})
    return res


# =====================================================================================================================
# E1 agreement (the U3 band code, same ring contents)
# =====================================================================================================================
def ring_origins(close: Any, atr14: Any, terc: Any, hole: Any, engine: Any, k: int) -> Tuple[np.ndarray, np.ndarray]:
    """The origins whose k-step z ARCH appends (F-37): returns (z, g_origin) indexed by origin s, with g_origin = -1
    where the origin is not appended (s + k beyond the data, engine off at s + k, A_s na/<= 0, g_s na, a HOLE on
    bars s+1..s+k). Feeding these to E1's rolling_q_group reproduces the ring contents."""
    C, A, G = _f(close), _f(atr14), _f(terc)
    HL = np.asarray(hole, dtype=bool)
    EN = np.asarray(engine, dtype=bool)
    N = len(C)
    hc = np.concatenate([[0], np.cumsum(HL.astype(np.int64))])
    z = np.full(N, np.nan)
    go = np.full(N, -1, dtype=np.int64)
    s = np.arange(max(0, N - k))
    if len(s):
        with np.errstate(invalid="ignore", divide="ignore"):
            zz = (C[s + k] - C[s]) / A[s]
        ok = EN[s + k] & (A[s] > 0) & ~np.isnan(A[s]) & ~np.isnan(G[s]) & ((hc[s + k + 1] - hc[s + 1]) == 0)
        z[s] = zz
        go[s[ok]] = G[s[ok]].astype(np.int64)
    return z, go


def e1_u3_band(z: Any, g_origin: Any, lag: int, W: int, qs: Sequence[float] = (0.1, 0.5, 0.9),
               method: str = "hazen", min_periods: Optional[int] = None,
               g_target: Optional[Any] = None) -> np.ndarray:
    """Port of E1 e1_eval.rolling_q_group (the U3 band code): for each group v, the rolling quantiles of the last W
    z of origins in v (origin order); target t of group v reads the window ending at the last v-origin <= t - lag.
    Generalised: g_target (default g_origin, as in E1) is the target's group, min_periods (default W, as in E1),
    method "hazen" (ARCH F-38) or "linear" (E1's pandas type 7). Returns (n, len(qs))."""
    zz, go = _f(z), np.asarray(g_origin, dtype=np.int64)
    gt = go if g_target is None else np.asarray(np.nan_to_num(_f(g_target), nan=-1), dtype=np.int64)
    n = len(zz)
    mp = int(W) if min_periods is None else int(min_periods)
    out = np.full((n, len(qs)), np.nan)
    npm = "hazen" if method == "hazen" else "linear"
    for v in np.unique(go[go >= 0]):
        pos = np.where(go == v)[0]
        x = zz[pos]
        Q = np.full((len(pos), len(qs)), np.nan)
        for j in range(len(pos)):
            lo = max(0, j - int(W) + 1)
            if j - lo + 1 >= mp:
                Q[j] = np.quantile(x[lo:j + 1], qs, method=npm)
        tgt = np.where(gt == v)[0]
        last = np.searchsorted(pos, tgt - lag, side="right") - 1
        ok = last >= 0
        out[tgt[ok]] = Q[last[ok]]
    return out


def _import_e1():
    if E1_DIR not in sys.path:
        sys.path.insert(0, E1_DIR)
    import e1_eval  # noqa: E402
    return e1_eval


def _maxdiff(a: np.ndarray, b: np.ndarray) -> Dict[str, Any]:
    both = ~np.isnan(a) & ~np.isnan(b)
    na_mis = int(np.sum(np.isnan(a) != np.isnan(b)))
    d = np.abs(a[both] - b[both])
    return {"compared": int(both.sum()), "na_mismatches": na_mis,
            "max_abs_diff": float(d.max()) if len(d) else None,
            "over_1e-9": int(np.sum(d > 1e-9 * np.maximum(1.0, np.abs(b[both])))) if len(d) else 0}


def e1_parity(inp: Mapping[str, Any], cols: Mapping[str, np.ndarray], H: int, W: int,
              verbatim: bool = True) -> Dict[str, Any]:
    """The S11 card's U3 bullet on the reference side. (a) engine q10H/q50H/q90H vs the E1 band code fed the same
    ring contents, Hazen estimator, min_periods = 1 (every bar with a ring); (b) the port with E1's own settings
    (type 7, min_periods = W) vs e1_eval.rolling_q_group itself, where E1 gives a value (validates the port);
    (c) how far E1's type 7 is from Hazen on the same rings (the documented difference E1)."""
    z, go = ring_origins(inp["close"], inp["atr14"], inp["terc"], inp["hole"], inp["engine"], H)
    eng = np.column_stack([cols["q10H"], cols["q50H"], cols["q90H"]])
    port_h = e1_u3_band(z, go, H, W, method="hazen", min_periods=1, g_target=inp["terc"])
    res: Dict[str, Any] = {"H": H, "W": W, "origins_kept": int(np.sum(go >= 0)),
                           "engine_vs_e1port_hazen": {n: _maxdiff(eng[:, i], port_h[:, i])
                                                      for i, n in enumerate(("q10", "q50", "q90"))}}
    port_l = e1_u3_band(z, go, H, W, method="linear", min_periods=1, g_target=inp["terc"])
    res["hazen_minus_linear_same_rings"] = {n: _maxdiff(port_h[:, i], port_l[:, i])
                                           for i, n in enumerate(("q10", "q50", "q90"))}
    if verbatim:
        # E1's own function (type 7, min_periods = W, target group = origin group) vs the port with the same
        # settings, at W_g and at E1's pre-registered per-tercile window 2000 // 3 = 666 (W_g rings may never fill).
        E = _import_e1()
        zv = np.where(go >= 0, z, 0.0)
        res["e1_verbatim_vs_port_linear"] = {}
        for Wv in sorted({int(W), E1_PREREG_W}):
            ver = E.rolling_q_group(zv, go.astype(int), H, Wv, E.QS)
            port_v = e1_u3_band(zv, go, H, Wv, method="linear", min_periods=Wv)
            d = {n: _maxdiff(port_v[:, i], ver[:, i]) for i, n in enumerate(("q10", "q50", "q90"))}
            d["bars_with_value"] = int(np.sum(~np.isnan(ver[:, 0])))
            d["pass"] = bool(all(v["na_mismatches"] == 0 and v["over_1e-9"] == 0
                                 for k, v in d.items() if k in ("q10", "q50", "q90")))
            res["e1_verbatim_vs_port_linear"][str(Wv)] = d
        vv = res["e1_verbatim_vs_port_linear"].values()
        res["port_validated_against_e1"] = bool(all(d["pass"] for d in vv) and any(d["bars_with_value"] for d in vv))
    # Coverage of E1's band code on the same rings against the window (evaluation only; future bars): every bar with a
    # band, z at t + H inside the data (the usage card's NQ 1h coverage discussion, difference E9).
    C, A = _f(inp["close"]), _f(inp["atr14"])
    tt = np.arange(max(0, len(C) - H))
    with np.errstate(invalid="ignore", divide="ignore"):
        zr = (C[tt + H] - C[tt]) / A[tt]
    cw: Dict[str, Any] = {}
    for Wv in sorted({E1_PREREG_W, 1000, int(W)}):
        for meth in ("hazen", "linear"):
            for mp in sorted({min(10 * H, Wv), Wv}):
                Q = e1_u3_band(z, go, H, Wv, method=meth, min_periods=mp, g_target=inp["terc"])
                ok = ~np.isnan(Q[tt, 0]) & ~np.isnan(zr)
                with np.errstate(invalid="ignore"):
                    cov = (Q[tt, 0] <= zr) & (zr <= Q[tt, 2])
                cw[f"W={Wv} {meth} min_periods={mp}"] = {"n": int(ok.sum()),
                                                          "coverage": round(float(cov[ok].mean()), 6) if ok.any()
                                                          else None}
    res["coverage_by_window"] = cw
    worst = [v["max_abs_diff"] for v in res["engine_vs_e1port_hazen"].values() if v["max_abs_diff"] is not None]
    res["pass"] = bool(all(v["over_1e-9"] == 0 and v["na_mismatches"] == 0
                           for v in res["engine_vs_e1port_hazen"].values()) and worst)
    return res


# =====================================================================================================================
# Coverage over the whole history, status timeline
# =====================================================================================================================
def coverage_full(inp: Mapping[str, Any], cols: Mapping[str, np.ndarray], H: int) -> Dict[str, Any]:
    """Evaluation only (uses future bars): every bar t whose displayed band is the tercile band (NORMAL/PROVISIONAL),
    scored at t + H inside the data: cover = bandQ10H <= z <= bandQ90H, z = (C_{t+H} - C_t)/A_t. Also U0 bars (pooled
    band), and the same with HOLE windows removed."""
    C, A = _f(inp["close"]), _f(inp["atr14"])
    HL = np.asarray(inp["hole"], dtype=bool)
    hc = np.concatenate([[0], np.cumsum(HL.astype(np.int64))])
    N = len(C)
    st = cols["coneStatus"]
    lo, hi = cols["bandQ10H"], cols["bandQ90H"]
    t = np.arange(max(0, N - H))
    with np.errstate(invalid="ignore", divide="ignore"):
        zr = (C[t + H] - C[t]) / A[t]
    has = ~np.isnan(lo[t]) & ~np.isnan(hi[t]) & ~np.isnan(zr)
    holew = (hc[t + H + 1] - hc[t + 1]) > 0
    with np.errstate(invalid="ignore"):
        cov = (lo[t] <= zr) & (zr <= hi[t])
        below = zr < lo[t]
        above = zr > hi[t]

    def agg(m: np.ndarray) -> Dict[str, Any]:
        n = int(m.sum())
        if not n:
            return {"n": 0}
        c = float(cov[m].mean())
        return {"n": n, "coverage": round(c, 6), "below": round(float(below[m].mean()), 6),
                "above": round(float(above[m].mean()), 6), "dev_pp": round(100 * (c - 0.80), 3),
                "n_eff": round(n / H, 2), "wilson_n_eff": [round(x, 4) for x in wilson(c, n / H)]}

    band = has & np.isin(st[t], (NORMAL, PROVISIONAL))
    raw = cols["coneStatusRaw"] if "coneStatusRaw" in cols else st
    out = {"definition": "bars with a tercile band (NORMAL/PROVISIONAL), z at t+H inside the data",
           "all": agg(band), "excluding_hole_windows": agg(band & ~holew),
           "NORMAL": agg(has & (st[t] == NORMAL)), "PROVISIONAL": agg(has & (st[t] == PROVISIONAL)),
           "neff_ge_25": agg(has & (raw[t] == NORMAL)), "neff_10_to_25": agg(has & (raw[t] == PROVISIONAL)),
           "U0_pooled": agg(has & (st[t] == U0)),
           "by_tercile": {str(g): agg(band & (cols["terc"][t] == g)) for g in range(3)}}
    a = out["all"]
    out["within_3pp_of_0.80"] = bool(a.get("n") and abs(a["coverage"] - 0.80) <= 0.03)
    return out


def coverage_stride(state: Mapping[str, Any], H: int) -> Dict[str, Any]:
    """Every scored self-check origin over the history (the tau-stride sample of F-42, not only the last ring)."""
    rs = state["cov_all"]
    S = state["constants"]["S"]
    if not rs:
        return {"n": 0, "discarded": state["n_discard"]}
    c = np.array([r["cover"] for r in rs], dtype=float)
    out = {"n": len(rs), "n_eff": round(len(rs) * S / H, 2), "coverage": round(float(c.mean()), 6),
           "below": round(float(np.mean([r["below"] for r in rs])), 6),
           "above": round(float(np.mean([r["above"] for r in rs])), 6),
           "wilson_n_eff": [round(x, 4) for x in wilson(float(c.mean()), len(rs) * S / H)],
           "discarded_hole": state["n_discard"], "origins_issued": state["n_origins"],
           "by_status": {}, "by_tercile": {}}
    for nm, code in (("NORMAL", NORMAL), ("PROVISIONAL", PROVISIONAL)):
        sub = [r["cover"] for r in rs if r["status"] == code]
        out["by_status"][nm] = {"n": len(sub), "coverage": round(float(np.mean(sub)), 6) if sub else None}
    for g in range(3):
        sub = [r["cover"] for r in rs if r["g"] == g]
        out["by_tercile"][str(g)] = {"n": len(sub), "coverage": round(float(np.mean(sub)), 6) if sub else None}
    return out


def status_timeline(cols: Mapping[str, np.ndarray], H: int, first_g_bar: Optional[int]) -> Dict[str, Any]:
    """Status transitions and the first bars of U0 / PROVISIONAL / NORMAL against the ARCH §9.2 / F-40 counts:
    U0 at a pooled count of 10 H (one origin per bar from the first valid tercile bar g0: g0 + H + 10H - 1),
    PROVISIONAL ~ 30 H + 500 + H, NORMAL ~ 75 H + 500 + H (terciles ~ 1/3 of origins). Per-tercile ring fills too."""
    st = cols["coneStatus"].astype(int)
    tr = [{"bar": int(i), "from": STATUS_NAME[int(st[i - 1])], "to": STATUS_NAME[int(st[i])]}
          for i in range(1, len(st)) if st[i] != st[i - 1]]

    def first(mask: np.ndarray) -> Optional[int]:
        idx = np.flatnonzero(mask)
        return int(idx[0]) if len(idx) else None

    n = [cols["nH0"], cols["nH1"], cols["nH2"]]
    pooled = n[0] + n[1] + n[2]
    g0 = 513 if first_g_bar is None else int(first_g_bar)
    pred = {"U0": g0 + H + 10 * H - 1, "PROVISIONAL": 30 * H + 500 + H, "NORMAL": 75 * H + 500 + H}
    act = {"U0": first(st == U0), "PROVISIONAL": first(st == PROVISIONAL), "NORMAL": first(st == NORMAL),
           "pooled_10H": first(pooled >= 10 * H)}
    raw = cols["coneStatusRaw"].astype(int) if "coneStatusRaw" in cols else st
    act_raw = {"U0": first(raw == U0), "PROVISIONAL": first(raw == PROVISIONAL), "NORMAL": first(raw == NORMAL)}
    fills = {str(g): {"10H": first(n[g] >= 10 * H), "25H": first(n[g] >= 25 * H), "full_33H": first(n[g] >= 33 * H)}
             for g in range(3)}
    return {"transitions": tr[:200], "n_transitions": len(tr), "first_bar": act, "first_bar_raw": act_raw,
            "predicted_bar": pred,
            "deviation_bars": {k: (None if act[k] is None else act[k] - pred[k]) for k in pred},
            "deviation_bars_raw": {k: (None if act_raw[k] is None else act_raw[k] - pred[k]) for k in pred},
            "first_valid_tercile_bar": first_g_bar, "tercile_ring_fill_bar": fills}


def cap_check(cols: Mapping[str, np.ndarray], H: int, cap: int) -> Dict[str, Any]:
    """The S11 card's "caps" bullet on the reference side. Capped chart: no NORMAL bar, and every bar with the current
    tercile at n_eff >= 10 is PROVISIONAL with the cap text. Uncapped chart: the first NORMAL bar is the first bar with
    n_eff >= 25 in the current tercile, and NORMAL never shows below n_eff 25."""
    st, raw, txt = cols["coneStatus"], cols["coneStatusRaw"], cols["coneText"]
    neff = cols["nEffH"]
    with np.errstate(invalid="ignore"):
        ge10 = neff >= 10
        ge25 = neff >= 25
    want_txt = cone_text(PROVISIONAL, cap)
    out: Dict[str, Any] = {"cap": CAP_NAME[cap], "bars_neff_ge_10": int(ge10.sum()), "bars_neff_ge_25": int(ge25.sum()),
                           "normal_bars": int(np.sum(st == NORMAL))}
    if cap:
        bad = ge10 & ~((st == PROVISIONAL) & (txt == want_txt))
        out.update({"cap_text": TEXT_NAME[want_txt], "violations": int(bad.sum()),
                    "first_violation": _first(bad), "pass": bool(not bad.any() and not np.any(st == NORMAL)
                                                                and ge10.any())})
    else:
        fn, f25 = _first(st == NORMAL), _first(ge25)
        below = (st == NORMAL) & ~ge25
        out.update({"first_normal_bar": fn, "first_neff_ge_25_bar": f25, "normal_below_25": int(below.sum()),
                    "pass": bool(fn is not None and fn == f25 and not below.any()
                                 and np.all((st == NORMAL) == (raw == NORMAL)))})
    return out


# =====================================================================================================================
# Whole module
# =====================================================================================================================
def compute(df: pd.DataFrame, tf_min: int, symbol: Optional[str] = None, params: Optional[Mapping[str, Any]] = None,
            *, terc: Optional[Any] = None, hole: Optional[Any] = None,
            a19_window: Optional[Tuple[int, int]] = None) -> pd.DataFrame:
    """All S11 columns (COLUMNS) for the bars of `df`. out.attrs["s11"] holds the inputs, the final state and the
    last-bar cone."""
    p = _params(params)
    H = int(p["H"]) if p["H"] else s6.default_horizon(int(tf_min))
    inp = build_inputs(df, tf_min, symbol, p, terc=terc, hole=hole)
    cols, state = run_cone(inp["close"], inp["atr14"], inp["terc"], inp["hole"], inp["engine"], inp["tau"], H,
                           int(tf_min), p, gap=inp["gap"], a19_window=a19_window,
                           asset_class=_symbol_class(symbol))
    out = pd.DataFrame({"time": inp["time"], **{c: cols[c] for c in COLUMNS if c != "time"}}, columns=COLUMNS)
    T = len(out) - 1
    last = cone_at(state, T, inp["close"][T], inp["atr14"][T], inp["terc"][T], int(cols["coneStatus"][T]),
                   p["quantile"]) if T >= 0 else {}
    out.attrs["s11"] = {"params": p, "H": H, "tf_min": int(tf_min), "symbol": symbol, "inputs": inp, "state": state,
                        "last_bar_cone": last}
    return out


def _first(mask: np.ndarray) -> Optional[int]:
    idx = np.flatnonzero(mask)
    return int(idx[0]) if len(idx) else None


def _q(x: np.ndarray) -> Dict[str, Any]:
    x = x[~np.isnan(x)]
    if not len(x):
        return {"n": 0}
    return {"n": int(len(x)), "p10": round(float(np.percentile(x, 10)), 6), "median": round(float(np.median(x)), 6),
            "p90": round(float(np.percentile(x, 90)), 6), "min": round(float(x.min()), 6),
            "max": round(float(x.max()), 6)}


def summarize(df: pd.DataFrame, out: pd.DataFrame, *, e1: bool = False) -> Dict[str, Any]:
    a = out.attrs["s11"]
    inp, state, H = a["inputs"], a["state"], a["H"]
    cols = {c: out[c].to_numpy() for c in COLUMNS if c != "time"}
    st = cols["coneStatus"]
    N = len(out)
    hole_own, hole = inp["hole_own"], inp["hole"]
    hole_bars = [int(i) for i in np.flatnonzero(hole)]
    s = {
        "reference": REFERENCE, "input": df.attrs["input"], "rows": N, "H": H, "tf_min": a["tf_min"],
        "symbol": a["symbol"], "template": inp["template"], "constants": state["constants"],
        "anchors": state["anchors"], "asset_class": state["constants"]["asset_class"],
        "cap": {"code": int(state["cap"]), "name": CAP_NAME[int(state["cap"])],
                "text": TEXT_NAME[cone_text(PROVISIONAL, int(state["cap"]))]},
        "cap_check": cap_check(cols, H, int(state["cap"])),
        "first_valid_bar": {"terc": _first(~np.isnan(inp["terc"])), "q10H": _first(~np.isnan(cols["q10H"])),
                            "rangeQ10": _first(~np.isnan(cols["rangeQ10"])), "covHat": _first(~np.isnan(cols["covHat"])),
                            "fqs": _first(~np.isnan(cols["fqs"]))},
        "status_share": {STATUS_NAME[k]: round(float(np.mean(st == k)), 6) for k in STATUS_NAME},
        "status_raw_share": {STATUS_NAME[k]: round(float(np.mean(cols["coneStatusRaw"] == k)), 6) for k in STATUS_NAME},
        "text_share": {str(k): round(float(np.mean(cols["coneText"] == k)), 6) for k in TEXT_NAME},
        "status_timeline": status_timeline(cols, H, _first(~np.isnan(inp["terc"]))),
        "hole": {"rule": a["params"]["hole_rule"], "bars": len(hole_bars), "first_bars": hole_bars[:40],
                 "times_iso": [rc._iso(int(inp["time"][i])) for i in hole_bars[:40]],
                 "own_rule_bars": int(np.sum(hole_own)), "gap_bars": int(np.sum(inp["gap"]))},
        "append_skips": {str(k): v for k, v in state["skips"].items()},
        "final_ring_sizes": {str(k): [len(state["rings"][k][g]) for g in range(3)] for k in state["anchors"]},
        "q_at_H_ATR": {"q10H": _q(cols["q10H"]), "q50H": _q(cols["q50H"]), "q90H": _q(cols["q90H"])},
        "band_width_ATR_normal_prov": _q((cols["bandQ90H"] - cols["bandQ10H"])[np.isin(st, (NORMAL, PROVISIONAL))]),
        "M_Hg": _q(cols["M_Hg"]), "EM_H_over_A": _q(cols["EM_H"] / inp["atr14"]),
        "emModel_share": round(float(np.nanmean(cols["emModel"])), 6),
        "coverage_full": coverage_full(inp, cols, H),
        "coverage_stride": coverage_stride(state, H),
        "self_check_last_bar": {k: (None if v != v else round(float(v), 6)) for k, v in
                                ((c, cols[c][-1]) for c in ("covN", "covIn", "covNeff", "covHatRaw", "covHat",
                                                            "covLo", "covHi", "covHat0", "covHat1", "covHat2",
                                                            "covDiscard", "covPending"))} if N else {},
        "fqs": _q(cols["fqs"]), "a19": state["a19"],
        "last_bar_cone": {k: v for k, v in a["last_bar_cone"].items() if k not in ("qtilde", "upper", "lower")},
    }
    if e1:
        s["e1_parity"] = e1_parity(inp, cols, H, state["constants"]["W_g"])
    return s


# =====================================================================================================================
# Checks on a PineTS run
# =====================================================================================================================
# The transient parity titles the usage card asks S11 to add (ARCH §16.2; S20 removes them).
Q_TITLES = ("PARITY S11 q10H [L2]", "PARITY S11 q50H [L2]", "PARITY S11 q90H [L2]")


def _load_json(path: str) -> Dict[str, Any]:
    with open(path) as f:
        return json.load(f)


def _plot(run: Mapping[str, Any], title: str) -> np.ndarray:
    if title not in run.get("plots", {}):
        raise KeyError(f"plot {title!r} not in the PineTS run; plots: {sorted(run.get('plots', {}))[:60]}")
    return np.array([np.nan if v is None else float(v) for v in run["plots"][title]], dtype=np.float64)


def _align(df: pd.DataFrame, run: Mapping[str, Any]) -> np.ndarray:
    times = np.asarray(run["times"], dtype=np.int64)
    t = df["time"].to_numpy(dtype=np.int64)
    if len(times) != len(t) or np.any(times != t):
        raise ValueError("the PineTS run's bar times differ from the loaded data (check --data/--bars/--skip)")
    return times


def e1_check(run: Mapping[str, Any], df: pd.DataFrame, tf_min: int, symbol: Optional[str], H: Optional[int] = None,
             q_titles: Sequence[str] = Q_TITLES, terc_title: Optional[str] = "terc [L2]",
             hole_title: Optional[str] = None, params: Optional[Mapping[str, Any]] = None,
             tol: float = 1e-9) -> Dict[str, Any]:
    """The S11 U3 bullet in its literal form: E1's band code (e1_u3_band, Hazen, E1's window/lag/grouping) run on the
    ring contents the Pine itself builds (closes from the data, the reference ATR, the Pine's own terc and HOLE
    plots when given), compared with the Pine's q10/q50/q90 plots: |diff| <= tol * max(1, |ref|), na == na."""
    p = _params(params)
    _align(df, run)
    Hh = int(H or p["H"] or s6.default_horizon(int(tf_min)))
    terc = _plot(run, terc_title) if terc_title else None
    hole = _plot(run, hole_title) if hole_title else None
    inp = build_inputs(df, tf_min, symbol, p, terc=terc, hole=hole)
    z, go = ring_origins(inp["close"], inp["atr14"], inp["terc"], inp["hole"], inp["engine"], Hh)
    W = int(p["window_mult"]) * Hh
    ref = e1_u3_band(z, go, Hh, W, method=p["quantile"], min_periods=1, g_target=inp["terc"])
    res: Dict[str, Any] = {"H": Hh, "W": W, "terc_from": terc_title or "reference", "hole_from": hole_title or
                           f"reference ({p['hole_rule']})", "columns": {}}
    ok = True
    for i, title in enumerate(q_titles):
        pine = _plot(run, title)
        r = ref[:, i]
        both = ~np.isnan(pine) & ~np.isnan(r)
        na_mis = np.flatnonzero(np.isnan(pine) != np.isnan(r))
        d = np.abs(pine - r)
        bad = np.flatnonzero(both & (d > tol * np.maximum(1.0, np.abs(r))))
        res["columns"][title] = {"compared": int(both.sum()), "value_mismatches": int(len(bad)),
                                 "na_mismatches": int(len(na_mis)),
                                 "max_abs_diff": float(np.nanmax(np.where(both, d, np.nan))) if both.any() else None,
                                 "first": [int(x) for x in np.concatenate([bad, na_mis])[:10]]}
        ok &= not len(bad) and not len(na_mis) and both.any()
    res["pass"] = bool(ok)
    return res


def poly_check(run: Mapping[str, Any], summary: Mapping[str, Any], tol: float = 1e-9) -> Dict[str, Any]:
    """End-of-run cone polygon (run_pinets.mjs --drawings: drawings.polylines[*].points [{index, price}]) vs the
    reference's last_bar_cone.polygon. The cone is the closed polyline with 2(H + 1) points; the rebuild count is
    not observable offline (one historical run = one rebuild at barstate.islastconfirmedhistory)."""
    lbc = summary.get("last_bar_cone") or {}
    pl = (run.get("drawings") or {}).get("polylines")
    if not isinstance(pl, list):
        return {"pass": False, "exit": 2, "why": "no full polylines in the run (use run_pinets.mjs --drawings)"}
    want = lbc.get("polygon") if lbc.get("drawn") else None
    H = int(lbc.get("H", 0))
    alive = [p for p in pl if not p.get("_deleted")]
    cones = [p for p in alive if p.get("closed") and len(p.get("points", [])) == 2 * (H + 1)]
    res: Dict[str, Any] = {"polylines_alive": len(alive), "polylines_deleted": len(pl) - len(alive),
                           "cone_candidates": len(cones), "reference_drawn": bool(want)}
    if not want:
        res.update({"pass": not cones, "exit": 0 if not cones else 1,
                    "why": "reference status NONE: no cone polygon expected"})
        return res
    if len(cones) != 1:
        res.update({"pass": False, "exit": 1, "why": f"expected exactly one closed cone polyline, found {len(cones)}"})
        return res
    pts = cones[0]["points"]
    bad = []
    worst = 0.0
    for j, (a, b) in enumerate(zip(pts, want)):
        if int(a.get("index")) != int(b["index"]):
            bad.append({"point": j, "kind": "index", "pine": a.get("index"), "ref": b["index"]})
            continue
        d = abs(float(a.get("price")) - b["price"])
        worst = max(worst, d)
        if d > tol * max(1.0, abs(b["price"])):
            bad.append({"point": j, "kind": "price", "pine": a.get("price"), "ref": b["price"], "abs": d})
    res.update({"points": len(pts), "mismatches": len(bad), "first": bad[:10], "max_abs_diff": worst,
                "pass": not bad, "exit": 0 if not bad else 1})
    return res


# =====================================================================================================================
# CLI
# =====================================================================================================================
def _id_parts(src: str) -> Optional[Tuple[str, int]]:
    sym, tfm = s6.infer_symbol_tf(src)
    return (sym, tfm) if sym and tfm else None


def _tf_label(tf_min: int) -> str:
    if tf_min % 1440 == 0:
        return f"{tf_min // 1440}D"
    if tf_min % 60 == 0:
        return f"{tf_min // 60}h"
    return f"{tf_min}m"


def _resolve(a: argparse.Namespace, ap: argparse.ArgumentParser) -> Tuple[int, Optional[str]]:
    parts = _id_parts(a.data)
    tf_min = s6.tf_minutes(a.tf) if a.tf is not None else (parts[1] if parts else None)
    if tf_min is None:
        ap.error("--tf is required when --data is not a data-lab id")
    symbol = a.symbol.upper() if a.symbol else (parts[0].upper() if parts and parts[0].upper() in
                                                s6.SYMBOL_PRESETS else None)
    return int(tf_min), symbol


def _load_params(spec: Optional[str]) -> Optional[Dict[str, Any]]:
    if not spec:
        return None
    if os.path.isfile(spec):
        with open(spec, encoding="utf-8") as fh:
            return json.load(fh)
    return json.loads(spec)


def _common_args(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="chart TF as run_pinets.mjs --tf (60, 5, 1h, 5m); default from id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, BTC, ...); default from id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (triage only)")


def e1_check_main(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s11_cone.py e1-check", description="E1 U3 band code on the Pine's rings")
    _common_args(ap)
    ap.add_argument("--pinets", required=True)
    ap.add_argument("--H", type=int, default=None)
    ap.add_argument("--q-titles", default=",".join(Q_TITLES), help="the three k = H quantile plots (z units)")
    ap.add_argument("--terc-title", default="terc [L2]", help="'' = the reference's own tercile")
    ap.add_argument("--hole-title", default="", help="'' = the reference's own HOLE rule")
    ap.add_argument("--report", default=None)
    a = ap.parse_args(list(argv))
    tf_min, symbol = _resolve(a, ap)
    try:
        run = _load_json(a.pinets)
        df = rc.load(a.data, bars=a.bars, skip=a.skip)
        res = e1_check(run, df, tf_min, symbol, a.H, [x.strip() for x in a.q_titles.split(",")],
                       a.terc_title or None, a.hole_title or None, _load_params(a.params))
    except (KeyError, ValueError, FileNotFoundError) as e:
        print(f"CANNOT CHECK: {e}")
        return 2
    txt = json.dumps(res, indent=2)
    print(txt)
    if a.report:
        with open(a.report, "w") as f:
            f.write(txt + "\n")
    return 0 if res["pass"] else 1


def poly_check_main(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s11_cone.py poly-check", description="end-of-run cone polygon check")
    ap.add_argument("--pinets", required=True, help="run_pinets.mjs output written WITH --drawings")
    ap.add_argument("--summary", required=True, help="the reference's .summary.json for the same --data/--bars/--skip")
    ap.add_argument("--tol", type=float, default=1e-9)
    a = ap.parse_args(list(argv))
    try:
        run, summ = _load_json(a.pinets), _load_json(a.summary)
    except (FileNotFoundError, ValueError) as e:
        print(f"CANNOT CHECK: {e}")
        return 2
    if summ.get("input", {}).get("sha256") != run.get("meta", {}).get("data_sha256"):
        print("CANNOT CHECK: the summary's input SHA-256 differs from the PineTS run's data_sha256")
        return 2
    res = poly_check(run, summ, a.tol)
    print(json.dumps(res, indent=2))
    return int(res.get("exit", 1))


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "e1-check":
        return e1_check_main(args[1:])
    if args and args[0] == "poly-check":
        return poly_check_main(args[1:])
    ap = argparse.ArgumentParser(description="S11 reference: U3 cone rings, Hazen quantiles, status, coverage ring, "
                                             "M_Hg/EM_H, FQS (M20), Pine-exact.")
    _common_args(ap)
    ap.add_argument("--out", default=None, help="output .csv.gz (default out/ref_s11_cone_<SYM>_<TF>[_b..][_s..])")
    ap.add_argument("--inputs-from-pinets", default=None, help="take terc (and HOLE) from a PineTS run's plots")
    ap.add_argument("--terc-title", default="terc [L2]")
    ap.add_argument("--hole-title", default="", help="'' = the reference's own HOLE rule")
    ap.add_argument("--e1-parity", action="store_true", help="add the E1 band-code agreement to the summary")
    ap.add_argument("--a19", type=int, default=0, help="A-19 window length: mirror vs re-sort on the last N bars")
    ap.add_argument("--a19-start", type=int, default=None,
                    help="A-19 window start bar (window = [start, start + --a19)); default: the last --a19 bars")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(args)
    tf_min, symbol = _resolve(a, ap)
    params = _load_params(a.params)
    p = _params(params)
    df = rc.load(a.data, bars=a.bars, skip=a.skip)
    terc = hole = None
    if a.inputs_from_pinets:
        run = _load_json(a.inputs_from_pinets)
        _align(df, run)
        terc = _plot(run, a.terc_title) if a.terc_title else None
        hole = _plot(run, a.hole_title) if a.hole_title else None
    if a.a19 and a.a19_start is not None:
        win = (int(a.a19_start), min(len(df), int(a.a19_start) + a.a19))
    else:
        win = (max(0, len(df) - a.a19), len(df)) if a.a19 else None
    out = compute(df, tf_min, symbol, params, terc=terc, hole=hole, a19_window=win)
    if a.out is None:
        parts = _id_parts(a.data)   # the data-lab id names the file (NQL_1h runs with --symbol NQ)
        sym = (parts[0] if parts else (symbol or os.path.basename(a.data).split(".")[0])).replace("/", "_")
        tag = f"{REFERENCE}_{sym}_{_tf_label(tf_min)}" + (f"_H{int(p['H'])}" if p["H"] else "") + \
              (f"_b{a.bars}" if a.bars else "") + (f"_s{a.skip}" if a.skip else "")
        a.out = os.path.join(HERE, "out", tag + ".csv.gz")
    summ = summarize(df, out, e1=a.e1_parity)
    s11 = out.attrs["s11"]
    meta = {
        "input": df.attrs["input"], "reference": REFERENCE, "step": "S11", "params": p, "tf_min": tf_min,
        "symbol": symbol, "H": s11["H"], "constants": s11["state"]["constants"], "warmup": dict(WARMUP_BARS),
        "exact_columns": EXACT_COLUMNS, "tol_columns": TOL_COLUMNS,
        "codes": {"coneStatus": {str(k): v for k, v in STATUS_NAME.items()},
                  "coneStatusRaw": {str(k): v for k, v in STATUS_NAME.items()},
                  "coneStyle": {str(k): v for k, v in STYLE_NAME.items()},
                  "coneCap": {str(k): v for k, v in CAP_NAME.items()},
                  "coneText": {str(k): v for k, v in TEXT_NAME.items()}},
        "inputs_from_pinets": {"run": a.inputs_from_pinets, "terc": a.terc_title or None,
                               "hole": a.hole_title or None} if a.inputs_from_pinets else None,
    }
    rc.write_outputs(out, a.out, meta, argv=[os.path.abspath(__file__)] + args)
    spath = a.out[: -len(".csv.gz")] + ".summary.json" if a.out.endswith(".csv.gz") else a.out + ".summary.json"
    with open(spath, "w") as f:
        json.dump(rc._jsonable(summ), f, indent=2)
        f.write("\n")
    if not a.quiet:
        inp = df.attrs["input"]
        st = summ["status_timeline"]
        print(f"{REFERENCE} {inp['path']} sha256 {inp['sha256'][:16]}... bars={a.bars} skip={a.skip} rows={len(out)} "
              f"{inp['first_time_iso']} .. {inp['last_time_iso']}")
        c = summ["constants"]
        print(f"  H={c['H']} S={c['S']} W_g={c['W_g']} N_cov={c['N_cov']} anchors={c['anchors']} "
              f"template={summ['template']} HOLE bars={summ['hole']['bars']} GAP bars={summ['hole']['gap_bars']}")
        print(f"  first bar U0/PROV/NORMAL {st['first_bar']['U0']}/{st['first_bar']['PROVISIONAL']}/"
              f"{st['first_bar']['NORMAL']} (n_eff class {st['first_bar_raw']['U0']}/"
              f"{st['first_bar_raw']['PROVISIONAL']}/{st['first_bar_raw']['NORMAL']}; predicted "
              f"{st['predicted_bar']['U0']}/{st['predicted_bar']['PROVISIONAL']}/{st['predicted_bar']['NORMAL']}); "
              f"share {summ['status_share']}")
        cc = summ["cap_check"]
        print(f"  asset class {summ['asset_class']}, cap {summ['cap']['name']!r} text {summ['cap']['text']!r}: "
              f"cap check pass={cc['pass']} (NORMAL bars {cc['normal_bars']}, n_eff >= 10 bars "
              f"{cc['bars_neff_ge_10']})")
        cf = summ["coverage_full"]["all"]
        print(f"  full-history coverage (tercile band, every bar): {cf.get('coverage')} n={cf.get('n')} "
              f"(within 3 pp: {summ['coverage_full']['within_3pp_of_0.80']}); stride sample "
              f"{summ['coverage_stride'].get('coverage')} n={summ['coverage_stride'].get('n')}")
        print(f"  last bar: status {summ['last_bar_cone'].get('status')} covHat {summ['self_check_last_bar'].get('covHat')}"
              f" (n_eff {summ['self_check_last_bar'].get('covNeff')}); M_Hg median {summ['M_Hg'].get('median')}; "
              f"EM_H/A median {summ['EM_H_over_A'].get('median')}")
        if a.a19:
            print(f"  A-19 mirror vs re-sort over {summ['a19']['bars']} bars: {summ['a19']['mismatches']} mismatches "
                  f"(max |diff| {summ['a19']['max_abs_diff']})")
        if a.e1_parity:
            e = summ["e1_parity"]
            print(f"  E1 parity (Hazen, same rings): pass={e['pass']} "
                  f"{ {k: v['max_abs_diff'] for k, v in e['engine_vs_e1port_hazen'].items()} }")
            for Wv, d in e.get("e1_verbatim_vs_port_linear", {}).items():
                print(f"  port vs E1 verbatim rolling_q_group (type 7, min_periods = W = {Wv}): pass={d['pass']} "
                      f"bars with a value {d['bars_with_value']}, max |diff| "
                      f"{ {k: d[k]['max_abs_diff'] for k in ('q10', 'q50', 'q90')} }")
        print(f"  wrote {a.out} (+ .meta.json, .summary.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
