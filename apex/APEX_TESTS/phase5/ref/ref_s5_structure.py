#!/usr/bin/env python3
"""ref_s5_structure: the independent Python reference for BUILD_PLAN step S5 (M03 Market Structure, M08 Trend).

What the S5 card compares (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md, S5 "Acceptance"):
  * "pivot events (bar, price) equal the E7 Python reference ... on NQ 1h and ES 5m (0 mismatches; tie cases
    counted)"                                     -> columns pvH3, pvL3, pvH5, pvL5 (+ tie diagnostics)
  * "BOS/CHoCH events by close equal the reference" -> brkI3/lvlI3 (internal, E7 §E S5/S6) and brkS5/lvlS5/sStr/
                                                       protH/protL (swing, ARCH C-16 corrected machine)
  * "G5 IDENTICAL on pivot and structure-state plots" -> harness prefix test; this module is causal (tests prove it)
Everything else here (failed-break and MSS reason codes, EQH/EQL marks, the NR7 range box, the ER20 trend state)
is the rest of M03/M08 that S5 adds, so that Phase 6 can assemble SUT-R (VALIDATION_PLAN §1.1). M18 (A_c, n_eff)
needs the M13 request tuples and is not computed here.

Sources (INDEPENDENCE: never apex/APEX_ULTIMATE.pine, its snapshots or indicators/dol_engine.pine):
  ARCH = apex/APEX_ARCHITECTURE.md: §2 principle 3 (one confirmed engine block), §3.1 rows 03/08/18, §4.1 (pivots
         and ER20 inputs at global scope, unconditional), §4.2 E0 (dataOK) and E4/E8 (engine steps), §6.2 (pivot
         confirmation at i + p), §7.5, §15 rule 5 (pivots at confirmation, no negative offsets), §17.4.
  MATH = apex/APEX_MATHEMATICS.md: F-02 (A = ATR14), F-08 (fractal pivot, leftmost wins, Pine form AI-14), F-09
         (close-rule break, failed break, MSS, EQH/EQL, s_str), F-21 (ER20 hysteresis), §0.3 (na rules).
  REG  = apex/APEX_FEATURE_REGISTRY.md rows STR-01..STR-07, TRD-01.
  LEDG = apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md C-16 (adopt atlas 04's defect fixes: FIX
         protected rule, leg-extreme BOS reference) and C-23 (hand-coded leftmost wins).
  KB04 = apex/MARKET_KNOWLEDGE_BASE/04_market_structure.md ("atlas 04"): "Break rules and the BOS reference level",
         "BOS", "CHoCH", "Protected and weak extremes", "MSS", "Failed breakouts" (the definitions C-16 adopts).
  E7   = apex/research/experiments/E7_structure_rules.md §A3-A6, §E (S2, S4-S10, S15) and its code
         apex/validation/python/experiments/E7_structure_rules/e7lib.py (fractal_pivots, structure, swing_structure,
         nr7, range_detector, false_ext); E4 = e4lib.classify / er / pct_rank (the ER20 machine of F-21).
  Pine semantics: refcommon.py (atr, highest, lowest, percentrank, round9; each cites the docs mirror) and the
  docs mirror /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/:
    TYPE = jabez4jc_pinescriptv6/language/type_system.md line 414 (comparison operators round float operands to
           nine fractional digits); REF = mmmy_pine-script-doc-v6/pine-script-reference/Functions.md: math.sum 6722
           ("na values in the source series are ignored"), ta.highest 14087, ta.percentrank 14679 ("na values ...
           will produce an na result").

Engine model (ARCH §2 principle 3, §4.2): pivots are global series (every bar); everything else is engine state,
updated only on bars where the engine runs, `barstate.isconfirmed and dataOK` (dataOK as ref_s3_atr.data_ok: OHLC
and time not na, A = ATR14 not na and > 0; first true on bar 13 of chart data). A pivot is registered in the engine
on its confirmation bar t = i + p (if the engine runs there) AFTER the bar's close-rule breaks are evaluated, so a
pivot confirmed at t becomes a break reference from t + 1 (E7 §A4 / §E S5 "conf <= t - 1"; param
pivot_visibility). Every window ("within 5 / 8 bars") is a bar_index difference, checked on engine bars.

Formulas (bar t = Pine bar_index of the run; p in {3, 5}; ARCH §17.4):
  pivots   swing high at i (F-08, E7 S2): hi_i > max(hi_{i-p..i-1}) and hi_i >= max(hi_{i+1..i+p}); lows mirrored;
           KA t = i + p; na anywhere in the 2p + 1 window -> no pivot. Plotted at t (value = high[p]); Pine form
           high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p) (checked equal on every bar).
  internal machine I(p) (E7 §E S5/S6, e7lib.structure rule 0; the BUILD_PLAN "E7 reference"):
           reference refH = the latest swing high registered before bar t and not yet broken (a newer pivot
           replaces it; a break consumes it); up break: C_t > refH (strict, close rule); mirrored down. Both on one
           bar -> skipped. Label: first break 1, with the state BOS 2, against it CHoCH 3; brk = dir * label.
           State sI = direction of the last break (0 before the first).
  swing machine S(p) (ARCH C-16 = KB04 corrected machine: close rule, leg-extreme BOS reference, FIX protected
           extreme; KB04 [R10] W_H rule): state b in {-1, 0, +1}.
           b = 0: R^H = latest registered swing high, R^L = latest registered swing low.
           b = +1: R^H = the highest registered swing high whose PIVOT BAR is >= tb (the last bullish break bar;
                   earliest on equal prices); no R^L.  b = -1 mirrored (R^L, ts).
           W_H <- max(W_H, hi_t) while b = +1 (before the break test); W_L mirrored.
           up = (C_t > R^H) or (b = -1 and C_t > P_H); dn = (C_t < R^L) or (b = +1 and C_t < P_L); both -> skip.
           up via R^H (INIT from b = 0, BOS from b = +1): P_L <- min lo over [bar(R^H), t], W_H <- max hi over
           [bar(R^H), t]; up via P_H (CHoCH from b = -1): P_L <- W_L, W_H <- hi_t. Then b = +1, tb = t, and every
           swing high with pivot bar < t leaves the R^H set. Mirrored for dn. Label INIT 1 / BOS 2 / CHoCH 3.
           sStr = b of S(5); protL = P_L while b = +1 (else na); protH = P_H while b = -1 (else na).
  failed break (F-09, REG STR-04, KB04): a break of machine I(3) (or S(5)) at t_b with level R fails at the first
           engine bar t in (t_b, t_b + 5] with C_t < R (up break; > R for down); a close exactly at R is not a
           failure ("through", KB04; E7 false_ext counts it: param fb_tie). fb = bitmask, 1 = an up break failed
           (failed breakout), 2 = a down break failed (failed breakdown), at the re-close bar.
  MSS (F-09, REG STR-05, KB04 "MSS" with ARCH's pivots): bearish: a raid at bar s = hi_s > X for a registered,
           unswept swing high X of order mss_raid_p (5); arm with lvl = the latest registered swing low of order
           mss_level_p (3) (the pre-run swing); fire at the first t in [s, s + 8] with C_t < lvl; once; a new raid
           re-arms. Bullish mirrored. mss = bitmask, 1 = bullish, 2 = bearish, at the firing bar.
  EQH/EQL  (F-09, E7 S4, REG STR-06): at the confirmation bar t of a swing high of order 5, |x - x_prev| <=
           0.10 * A_t against the previously confirmed swing high of order 5 -> EQH (else HH if x > x_prev, LH if
           x < x_prev); lows mirrored (EQL, HL, LL). eq = bitmask 1 = EQH, 2 = EQL. A = ta.atr(14) (F-02).
  ER20     (F-21, REG TRD-01, E4 R5): ER_t = |C_t - C_{t-20}| / sum_{i=0..19} |C_{t-i} - C_{t-i-1}| (0 if the sum is
           0; na while C_{t-20} is na); erPct = ta.percentrank(ER, 500) (docs: na until bar 520).
  trState  F-21 hysteresis on erPct, dwell 5 (E4 classify; F-18 dwell semantics): first valid erPct ->
           RANGE (-1) if < 30, TREND (+1) if > 70, else TRANSITION (0), dwell 0; while dwell < 5: dwell += 1, no
           transition; else TRANSITION: > 70 -> TREND, < 30 -> RANGE; TREND: < 30 -> RANGE, < 60 -> TRANSITION;
           RANGE: > 70 -> TREND, > 40 -> TRANSITION; a change sets dwell 0, else dwell += 1. erPct na -> hold.
  NR7 box  (E7 S15, REG STR-07, e7lib.nr7 + range_detector): NR7_t = (hi - lo)_t <= min of the previous 6 ranges;
           start (no box active, t >= 10) on an NR7 bar: [min lo, max hi] of bars t-9..t; while within 7 bars of
           the latest NR7 the box extends with each non-breaking bar, then freezes; break C_t > top_{t-1} or
           C_t < bot_{t-1}; expires at t0 + 100.

ARCH-vs-experiment differences (ARCH wins; each one is a parameter so the experiment rule can be reproduced):
  swing machine   E7 ports the LIVE v2 f_structure (e7lib.swing_structure: latest-pivot BOS reference = KB04
                  defect B; protected low = lowest low since the latest highest swing-high pivot bar, loPH; pivots
                  visible on their confirmation bar). ARCH C-16 adopts KB04's FIX rule + leg-extreme reference.
                  The E7 port is kept as columns sE3/sE5/protHE5/protLE5 (triage) and checked against e7lib.
  failed break    E7 false_ext counts a re-close exactly AT the level (d * (C - R) <= 0); KB04 ("a close exactly at R
                  counts as neither") and F-09's "back through" are strict. Default strict; fb_tie="e7" for E7.
  ER20 ties       E4 classify enters at p >= 70 / p <= 30; F-21 says enter > 70 / < 30 (percentrank values are
                  multiples of 0.2, so p = 70.0 and 30.0 occur). Default strict (F-21); tr_ties="e4" for E4.
  engine bars     E7 runs every bar from bar 0; the ARCH engine runs on dataOK bars only (from bar 13): pivots
                  confirmed before bar 13 are never registered. engine="all" reproduces E7 (tests: 0 differences).
Equal to E7 (no ARCH difference): pivots (e7lib.fractal_pivots), machine I (e7lib.structure rule 0), NR7 box.

DOCS-SILENT / ARCH-silent choices (parameters, default first; see PARAMS):
  compare          "tv9": operands rounded to nine fractional digits (TYPE 414) | "raw" (PineTS, E7). Summary counts
                   the decisions that differ (tick-grid data: none).
  pivot_visibility "prev" (E7 S5; KB04 "confirmed at or before t - 1") | "same" (registered before the break test).
  mss_raid_p / mss_level_p  5 / 3: ARCH has only p = 3 / 5 pivots (KB04's p = 1 "short-term low" is not an ARCH
                   pivot); the raided swing is a swing (5) pool, the pre-run swing the internal (3) one.
  er_pct_mask      "docs": erPct na while any of the 500 previous ER values is na (bars < 520). PineTS 0.13.1's
                   percentrank gives values from bar 500 (refcommon README); the Pine form in the usage card masks
                   bars < 520 explicitly so both runtimes agree.

Pine twin and PineTS findings (tests/fixtures/s5_probe.pine, an ARCH-written twin; PineTS 0.13.1 via run_pinets.mjs;
recorded in ref_s5_structure.md §4-§6):
  parity           the twin matches this module EXACTLY on all 27 plots (12 gated + 10 optional + 5 extras) on NQ 1h
                   (all bars), ES 5m (all, --bars 8000, --skip 8000) and BTC 1h (--bars 8000, all 130,206 bars).
  ta.pivothigh     PineTS's ta.pivothigh/pivotlow resolve a right-side tie NEWEST-wins (C-23), F-08 is leftmost-wins:
                   ES 5m 362/362 (p = 3) and 253/215 (p = 5) high/low events differ; NQ 1h 0/2 and 2/0. S5 must use
                   the AI-14 ta.highest/ta.lowest form above; columns pvH*_nw/pvL*_nw hold the newest-wins events so a
                   G4 failure of that kind is recognisable (the probe variant reproduces it exactly).
  FIX lookback     t - bar(R^H) at INIT/BOS reaches 232 bars (NQ 1h), 401 (ES 5m) and 4,239 (BTC 1h, 7 events > 500):
                   Pine must not read low[k] back to bar(R^H) (500-offset rule, BUILD_PLAN "Pine reality"). The twin
                   keeps a running min low / max high per R^H/R^L candidate, seeded at registration with
                   ta.lowest(low, p + 1) / ta.highest(high, p + 1) (pivot bar .. confirmation bar) and updated on
                   every engine bar BEFORE the break test; diag fix_lookback_bars records the depth.
  engine gaps      the running extremes and W_H/W_L see engine bars only; on the S5 datasets every bar from 13 (BTC
                   15) is an engine bar, so "min over [bar(R^H), t]" and "min over engine bars" coincide.
Tie cases (summary.json, reported, never hidden): pivots right_ties_* (equal highs right of the pivot; F-08 keeps
the left one), internal/swing close_equals_reference_ties (C_t == level: no break under the strict close rule),
swing bos_reference_ties (equal-price R^H candidates: earliest wins), failed_break ties_at_level (re-close exactly at
the level: no failure), trend pct_exactly_at_thresholds (erPct == 30/40/60/70), eq near_ties (| |dx| - 0.10 * A | below
1e-9 relative), nr7_box tie_sensitive_tv9_vs_raw (NR7 compares high - low differences, which are off the binary grid
on decimal-tick data: BTC 1h 2012 changes 5 NR7 decisions in the first 8,000 bars; NQ/ES 0), and the *_differ_if_*
counts for each alternative rule.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402
import ref_s3_atr as s3  # noqa: E402  (data_ok, tf_ms_of, PRESETS, pinets_p10: the S3 reference's ARCH definitions)

__all__ = [
    "PARAMS", "WARMUP", "GATED", "EXACT", "PLOT_MAP", "OPTIONAL_PLOT_MAP",
    "pivots_f08", "pivots_pine_form", "engine_mask", "structure_internal", "structure_swing",
    "structure_e7_engine", "failed_breaks", "mss_events", "eq_marks", "er20", "trend_state", "nr7_box",
    "compute", "summarize", "e7check", "import_research", "main",
]

PARAMS: Dict[str, Any] = {
    "compare": "tv9",            # "tv9" | "raw"
    "engine": "dataok",          # "dataok" (ARCH §4.2) | "all" (E7: every bar from bar 0)
    "pivot_visibility": "prev",  # "prev" | "same"
    "internal_p": 3,             # ARCH §17.4
    "swing_p": 5,
    "swing_wh_rule": "max",      # KB04 [R10]: W_H <- max hi over [bar(R^H), t] at a BOS | "bar": W_H <- hi_t
    "fb_window": 5,              # F-09
    "fb_tie": "strict",          # "strict" (KB04, F-09 "through") | "e7" (e7lib.false_ext: <=)
    "mss_window": 8,             # F-09
    "mss_raid_p": 5,
    "mss_level_p": 3,
    "eq_tol_atr": 0.10,          # F-09, E7 S4
    "eq_p": 5,                   # E7 S4: S2 swings, p = 5
    "atr_len": 14,               # F-02
    "er_len": 20,                # F-21
    "er_pct_len": 500,
    "tr_enter": 70.0, "tr_exit": 60.0, "rg_enter": 30.0, "rg_exit": 40.0, "tr_dwell": 5,
    "tr_ties": "arch",           # "arch" (F-21: > 70 / < 30) | "e4" (e4lib.classify: >= 70 / <= 30)
    "nr7_len": 7, "box_lb": 10, "box_hyst": 7, "box_life": 100,   # E7 S15
    "dataok_require_positive": True,                               # as ref_s3_atr
}

# first bar (0-based bar_index of the run) from which a column is compared; 0 = every bar.
WARMUP: Dict[str, int] = {"erPct": 520, "trState": 520, "trDwell": 520, "er20": 20}
# the S5 card's gated columns: pivots, BOS/CHoCH (internal and swing), the structure state and protected extremes
GATED = ["pvH3", "pvL3", "pvH5", "pvL5", "brkI3", "lvlI3", "brkS5", "lvlS5", "sStr", "protH", "protL"]
EXACT = ["pvH3", "pvL3", "pvH5", "pvL5", "brkI3", "lvlI3", "sI3", "brkI5", "lvlI5", "sI5", "brkS5", "lvlS5", "sStr",
         "protH", "protL", "weakH", "weakL", "brkS3", "lvlS3", "sS3", "fb", "fbS5", "mss", "eq", "labH5", "labL5",
         "trState", "trDwell", "nr7", "boxTop", "boxBot", "boxEv", "dataOK"]
# recommended Pine titles (ref_s5_structure.md §2). The PARITY prefix is the STEP_LOG convention for transient plots.
PLOT_MAP: List[Tuple[str, str]] = [
    ("PARITY S5 pvH3", "pvH3"), ("PARITY S5 pvL3", "pvL3"), ("PARITY S5 pvH5", "pvH5"), ("PARITY S5 pvL5", "pvL5"),
    ("PARITY S5 brkI3", "brkI3"), ("PARITY S5 lvlI3", "lvlI3"),
    ("PARITY S5 brkS5", "brkS5"), ("PARITY S5 lvlS5", "lvlS5"), ("PARITY S5 sStr", "sStr"),
    ("PARITY S5 protH", "protH"), ("PARITY S5 protL", "protL"), ("PARITY S5 trState", "trState"),
]
OPTIONAL_PLOT_MAP: List[Tuple[str, str]] = [
    ("PARITY S5 sI3", "sI3"), ("PARITY S5 fb", "fb"), ("PARITY S5 mss", "mss"), ("PARITY S5 eq", "eq"),
    ("PARITY S5 erPct", "erPct"), ("PARITY S5 boxTop", "boxTop"), ("PARITY S5 boxBot", "boxBot"),
    ("PARITY S5 weakH", "weakH"), ("PARITY S5 weakL", "weakL"), ("PARITY S5 trDwell", "trDwell"),
]

LABELS = {1: "first", 2: "BOS", 3: "CHoCH"}


# =====================================================================================================
# helpers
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
    checks = {"compare": ("tv9", "raw"), "engine": ("dataok", "all"), "pivot_visibility": ("prev", "same"),
              "swing_wh_rule": ("max", "bar"), "fb_tie": ("strict", "e7"), "tr_ties": ("arch", "e4")}
    for k, ok in checks.items():
        if p[k] not in ok:
            raise ValueError(f"{k} must be one of {ok}, got {p[k]!r}")
    for k in ("internal_p", "swing_p", "mss_raid_p", "mss_level_p", "eq_p"):
        if int(p[k]) not in (3, 5):
            raise ValueError(f"{k} must be 3 or 5 (ARCH §17.4 pivot orders)")
    return p


def cmp_array(x: Any, compare: str) -> np.ndarray:
    """The operand Pine's comparison operators see: round9(x) under 'tv9' (TYPE 414), x itself under 'raw'."""
    a = _f(x)
    return rc.round9(a) if compare == "tv9" else a


def _r9(v: float, compare: str) -> float:
    """Scalar form of cmp_array (for operands computed inside the loops, e.g. the EQ tolerance)."""
    if compare != "tv9" or v != v:
        return v
    return float(rc.round9(np.array([v]))[0])


def engine_mask(df: pd.DataFrame, compare: str = "tv9", engine: str = "dataok",
                require_positive: bool = True, atr_len: int = 14) -> np.ndarray:
    """Bars on which ARCH's confirmed engine block runs: `barstate.isconfirmed and dataOK` (ARCH §2 principle 3,
    §4.2 E0). Every offline bar is confirmed; dataOK is ref_s3_atr.data_ok (A = ta.atr(14) not na and > 0)."""
    n = len(df)
    if engine == "all":
        return np.ones(n, dtype=bool)
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    A = rc.atr(h, l, c, atr_len)
    return s3.data_ok(o, h, l, c, df["time"].to_numpy(), A, require_positive, compare)


# =====================================================================================================
# M03 pivots (global series)
# =====================================================================================================
def pivots_f08(high: Any, low: Any, p: int, compare: str = "tv9") -> Dict[str, np.ndarray]:
    """MATH F-08 fractal pivots of order p, leftmost wins, stamped at the confirmation bar t = i + p.

    Returns per-bar arrays (length n):
      ph, pl        pivot price (raw high/low of bar i = t - p) on its confirmation bar t, else na
      ph_bar, pl_bar the pivot bar i at t, else -1
      ph_nw, pl_nw  the newest-wins variant (hi_i >= max(left) and hi_i > max(right): the rule PineTS/PyneCore
                    implement for ta.pivothigh per KB04; C-23) - triage only
      ph_tieR, pl_tieR  at an accepted pivot: number of right-window bars EQUAL to it (a newest-wins rule would
                    reject this bar), else 0
      ph_naw, pl_naw    windows rejected only because they contain na (F-08 edge rule)
    Comparisons use cmp_array(compare); prices are returned raw."""
    h, l = _f(high), _f(low)
    n = len(h)
    p = int(p)
    if len(l) != n:
        raise ValueError("high and low differ in length")
    hc, lc = cmp_array(h, compare), cmp_array(l, compare)
    out: Dict[str, np.ndarray] = {
        "ph": np.full(n, np.nan), "pl": np.full(n, np.nan),
        "ph_bar": np.full(n, -1, dtype=np.int64), "pl_bar": np.full(n, -1, dtype=np.int64),
        "ph_nw": np.full(n, np.nan), "pl_nw": np.full(n, np.nan),
        "ph_tieR": np.zeros(n, dtype=np.int64), "pl_tieR": np.zeros(n, dtype=np.int64),
        "ph_naw": np.zeros(n, dtype=bool), "pl_naw": np.zeros(n, dtype=bool),
    }
    w = 2 * p + 1
    if n < w:
        return out
    for side, xc, x in (("h", hc, h), ("l", lc, l)):
        W = np.lib.stride_tricks.sliding_window_view(xc, w)          # row r: bars r .. r + 2p, centre i = r + p
        ctr = W[:, p]
        left, right = W[:, :p], W[:, p + 1:]
        anyna = np.isnan(W).any(axis=1)
        with np.errstate(invalid="ignore"):
            if side == "h":
                lm, rm = left.max(axis=1), right.max(axis=1)
                lw = (ctr > lm) & (ctr >= rm)
                nw = (ctr >= lm) & (ctr > rm)
            else:
                lm, rm = left.min(axis=1), right.min(axis=1)
                lw = (ctr < lm) & (ctr <= rm)
                nw = (ctr <= lm) & (ctr < rm)
            ties = (right == ctr[:, None]).sum(axis=1)
        lw &= ~anyna
        nw &= ~anyna
        i = np.arange(p, n - p)
        t = i + p
        key = "p" + side
        out[key][t[lw]] = x[i[lw]]
        out[key + "_bar"][t[lw]] = i[lw]
        out[key + "_nw"][t[nw]] = x[i[nw]]
        out[key + "_tieR"][t[lw]] = ties[lw]
        # rejected only by na: the same test on the window with na treated as -inf/+inf would pass
        if anyna.any():
            fill = -np.inf if side == "h" else np.inf
            Wf = np.where(np.isnan(W), fill, W)
            c2 = Wf[:, p]
            with np.errstate(invalid="ignore"):
                if side == "h":
                    lw2 = (c2 > Wf[:, :p].max(axis=1)) & (c2 >= Wf[:, p + 1:].max(axis=1)) & ~np.isnan(ctr)
                else:
                    lw2 = (c2 < Wf[:, :p].min(axis=1)) & (c2 <= Wf[:, p + 1:].min(axis=1)) & ~np.isnan(ctr)
            out[key + "_naw"][t[lw2 & anyna]] = True
    return out


def pivots_pine_form(high: Any, low: Any, p: int, compare: str = "tv9") -> Tuple[np.ndarray, np.ndarray]:
    """F-08's Pine form (AI-14) evaluated literally with refcommon's ta.highest/ta.lowest:
        pvH = high[p] > ta.highest(high, p)[p + 1] and high[p] >= ta.highest(high, p)
        pvL = low[p]  < ta.lowest(low, p)[p + 1]   and low[p]  <= ta.lowest(low, p)
    (comparisons with na are false, TYPE '`na` values'). Returns the two boolean series. On data without na it equals
    pivots_f08 on every bar (tests); with na in a window ta.highest ignores the na (REF 14087), F-08 rejects."""
    h, l = _f(high), _f(low)
    p = int(p)
    hh, ll = rc.highest(h, p), rc.lowest(l, p)
    op = rc.cmp9 if compare == "tv9" else _cmp_raw
    hp, lp = rc.shift(h, p), rc.shift(l, p)
    pvH = op(hp, ">", rc.shift(hh, p + 1)) & op(hp, ">=", hh)
    pvL = op(lp, "<", rc.shift(ll, p + 1)) & op(lp, "<=", ll)
    return np.asarray(pvH, bool), np.asarray(pvL, bool)


def _cmp_raw(a: Any, op: str, b: Any) -> np.ndarray:
    fa, fb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    ok = ~(np.isnan(fa) | np.isnan(fb))
    with np.errstate(invalid="ignore"):
        res = rc._OPS[op](fa, fb)
    return np.asarray(res & ok, dtype=bool)


# =====================================================================================================
# M03 close-rule machines (engine state)
# =====================================================================================================
def _run(run: Optional[np.ndarray], n: int) -> np.ndarray:
    return np.ones(n, dtype=bool) if run is None else np.asarray(run, dtype=bool)


def structure_internal(high: Any, low: Any, close: Any, piv: Mapping[str, np.ndarray], *,
                       run: Optional[np.ndarray] = None, visibility: str = "prev",
                       compare: str = "tv9") -> Dict[str, np.ndarray]:
    """Machine I (E7 §E S5/S6; e7lib.structure with rule 0): close-rule BOS/CHoCH against the latest unbroken swing.

    piv: pivots_f08 output (ph/ph_bar/pl/pl_bar at confirmation bars). run: engine bars (engine_mask).
    Per bar t (only when run[t]):
      1. visibility 'same': register the pivots confirmed at t first;
      2. legH = max(legH, hi_t), legL = min(legL, lo_t) (E7's leg, for its ENG-rule protected levels);
      3. up = C_t > refH, dn = C_t < refL (refH/refL na -> false); both -> skipped (counted in 'amb');
      4. up: brk = +label (1 first, 2 BOS = with the state, 3 CHoCH = against it), lvl = refH, protL_e7 = legL,
         state = +1, refH consumed (na), legH = hi_t, legL = lo_t. dn mirrored;
      5. visibility 'prev': register the pivots confirmed at t (a newer pivot replaces the reference).
    Returns brk (int8), lvl, st (int8, after bar t), refH/refL (the references bar t was tested against),
    legH, legL, protH_e7, protL_e7 (E7's ENG-rule protected levels: informational), amb (bool), closeTie (bool: the
    close equals a tested reference, a tie the strict close rule does not break and a >= rule would)."""
    h, l, c = _f(high), _f(low), _f(close)
    n = len(c)
    run = _run(run, n)
    hc, lc, cc = cmp_array(h, compare), cmp_array(l, compare), cmp_array(c, compare)
    phb, plb = piv["ph_bar"], piv["pl_bar"]
    brk = np.zeros(n, dtype=np.int8)
    lvl = np.full(n, np.nan)
    st = np.zeros(n, dtype=np.int8)
    oRH, oRL = np.full(n, np.nan), np.full(n, np.nan)
    oLH, oLL = np.full(n, np.nan), np.full(n, np.nan)
    oPH, oPL = np.full(n, np.nan), np.full(n, np.nan)
    amb = np.zeros(n, dtype=bool)
    ctie = np.zeros(n, dtype=bool)
    state = 0
    rH = rL = -1                       # bar index of the reference pivot, -1 = none
    legH, legL = -np.inf, np.inf
    protH = protL = np.nan

    def register(t: int) -> Tuple[int, int]:
        a = int(phb[t]) if phb[t] >= 0 else rH
        b = int(plb[t]) if plb[t] >= 0 else rL
        return a, b

    for t in range(n):
        if run[t]:
            if visibility == "same":
                rH, rL = register(t)
            if h[t] > legH:
                legH = h[t]
            if l[t] < legL:
                legL = l[t]
            up = rH >= 0 and cc[t] > hc[rH]
            dn = rL >= 0 and cc[t] < lc[rL]
            ctie[t] = (rH >= 0 and cc[t] == hc[rH]) or (rL >= 0 and cc[t] == lc[rL])
            oRH[t] = h[rH] if rH >= 0 else np.nan
            oRL[t] = l[rL] if rL >= 0 else np.nan
            if up and dn:
                amb[t] = True
            elif up:
                brk[t] = 1 if state == 0 else (2 if state == 1 else 3)
                lvl[t] = h[rH]
                protL = legL
                state = 1
                rH = -1
                legH, legL = h[t], l[t]
            elif dn:
                brk[t] = -(1 if state == 0 else (2 if state == -1 else 3))
                lvl[t] = l[rL]
                protH = legH
                state = -1
                rL = -1
                legH, legL = h[t], l[t]
            if visibility == "prev":
                rH, rL = register(t)
        st[t] = state
        oLH[t], oLL[t] = (legH if np.isfinite(legH) else np.nan), (legL if np.isfinite(legL) else np.nan)
        oPH[t], oPL[t] = protH, protL
    return {"brk": brk, "lvl": lvl, "st": st, "refH": oRH, "refL": oRL, "legH": oLH, "legL": oLL,
            "protH_e7": oPH, "protL_e7": oPL, "amb": amb, "closeTie": ctie}


def structure_swing(high: Any, low: Any, close: Any, piv: Mapping[str, np.ndarray], *,
                    run: Optional[np.ndarray] = None, visibility: str = "prev", compare: str = "tv9",
                    wh_rule: str = "max") -> Dict[str, np.ndarray]:
    """Machine S: the ARCH C-16 swing (external) machine = KB04's corrected machine (close rule, leg-extreme BOS
    reference, FIX protected extreme, [R10] W_H rule). See the module docstring for the rule.

    Returns per bar: brk (int8: +-1 INIT, +-2 BOS, +-3 CHoCH), lvl (the reference or protected extreme broken),
    st (b after bar t), protH / protL (P_H while b = -1 / P_L while b = +1, else na), protH_raw / protL_raw (the
    stored values in every state), weakH / weakL (W_H while b = +1 / W_L while b = -1), refH / refL (R^H / R^L that
    bar t was tested against), amb (both directions on one bar: skipped), refTie (the BOS reference had an
    equal-priced later competitor whose span would give a different protected extreme: a tie case), lookback (at an
    INIT/BOS bar: t - bar(R), the history depth the FIX min/max reads; -1 elsewhere), closeTie (the close equals
    R^H, R^L or the protected extreme it was tested against: a tie the strict close rule does not break)."""
    h, l, c = _f(high), _f(low), _f(close)
    n = len(c)
    run = _run(run, n)
    hc, lc, cc = cmp_array(h, compare), cmp_array(l, compare), cmp_array(c, compare)
    phb, plb = piv["ph_bar"], piv["pl_bar"]
    out = {k: np.full(n, np.nan) for k in ("lvl", "protH", "protL", "protH_raw", "protL_raw", "weakH", "weakL",
                                           "refH", "refL")}
    brk = np.zeros(n, dtype=np.int8)
    st = np.zeros(n, dtype=np.int8)
    amb = np.zeros(n, dtype=bool)
    reftie = np.zeros(n, dtype=bool)
    lookback = np.full(n, -1, dtype=np.int64)
    ctie = np.zeros(n, dtype=bool)
    b = 0
    PH = PL = WH = WL = np.nan
    tb = ts = -1
    lastSH = lastSL = -1                # latest registered swing high / low (pivot bar)
    candH: List[int] = []               # registered swing highs with pivot bar >= tb (R^H candidates)
    candL: List[int] = []

    def best(cands: List[int], arr: np.ndarray, hi: bool) -> int:
        k = -1
        for j in cands:                 # earliest wins on equal prices (strict replacement)
            if k < 0 or (arr[j] > arr[k] if hi else arr[j] < arr[k]):
                k = j
        return k

    def register(t: int) -> None:
        nonlocal lastSH, lastSL
        if phb[t] >= 0:
            lastSH = int(phb[t])
            if lastSH >= tb:
                candH.append(lastSH)
        if plb[t] >= 0:
            lastSL = int(plb[t])
            if lastSL >= ts:
                candL.append(lastSL)

    for t in range(n):
        if run[t]:
            if visibility == "same":
                register(t)
            if b == 1:
                WH = max(WH, h[t])
            elif b == -1:
                WL = min(WL, l[t])
            if b == 0:
                rH, rL = lastSH, lastSL
            elif b == 1:
                rH, rL = best(candH, hc, True), -1
            else:
                rH, rL = -1, best(candL, lc, False)
            out["refH"][t] = h[rH] if rH >= 0 else np.nan
            out["refL"][t] = l[rL] if rL >= 0 else np.nan
            upB = rH >= 0 and cc[t] > hc[rH]
            dnB = rL >= 0 and cc[t] < lc[rL]
            chU = b == -1 and PH == PH and cc[t] > _r9(PH, compare)
            chD = b == 1 and PL == PL and cc[t] < _r9(PL, compare)
            ctie[t] = ((rH >= 0 and cc[t] == hc[rH]) or (rL >= 0 and cc[t] == lc[rL])
                       or (b == -1 and cc[t] == _r9(PH, compare)) or (b == 1 and cc[t] == _r9(PL, compare)))
            up, dn = (upB or chU), (dnB or chD)
            if up and dn:
                amb[t] = True
            elif up:
                if upB:
                    brk[t] = 1 if b == 0 else 2
                    out["lvl"][t] = h[rH]
                    PL = float(np.min(l[rH:t + 1]))            # math.min / ta.lowest: raw values, no rounding
                    WH = float(np.max(h[rH:t + 1])) if wh_rule == "max" else float(h[t])
                    lookback[t] = t - rH
                    if b == 1:
                        reftie[t] = _ref_tie(candH, rH, hc, lc, t, True)
                else:
                    brk[t] = 3
                    out["lvl"][t] = PH
                    PL = WL
                    WH = float(h[t])
                b, tb = 1, t
                candH = []
            elif dn:
                if dnB:
                    brk[t] = -1 if b == 0 else -2
                    out["lvl"][t] = l[rL]
                    PH = float(np.max(h[rL:t + 1]))
                    WL = float(np.min(l[rL:t + 1])) if wh_rule == "max" else float(l[t])
                    lookback[t] = t - rL
                    if b == -1:
                        reftie[t] = _ref_tie(candL, rL, lc, hc, t, False)
                else:
                    brk[t] = -3
                    out["lvl"][t] = PL
                    PH = WH
                    WL = float(l[t])
                b, ts = -1, t
                candL = []
            if visibility == "prev":
                register(t)
        st[t] = b
        out["protH_raw"][t], out["protL_raw"][t] = PH, PL
        if b == 1:
            out["protL"][t], out["weakH"][t] = PL, WH
        elif b == -1:
            out["protH"][t], out["weakL"][t] = PH, WL
    out.update({"brk": brk, "st": st, "amb": amb, "refTie": reftie, "lookback": lookback, "closeTie": ctie})
    return out


def _ref_tie(cands: List[int], ref: int, xc: np.ndarray, oc: np.ndarray, t: int, hi: bool) -> bool:
    """A BOS whose reference price is shared by a later candidate whose span [bar, t] gives a different protected
    extreme (the 'earliest wins' choice mattered)."""
    for j in cands:
        if j != ref and xc[j] == xc[ref]:
            a = oc[ref:t + 1].min() if hi else oc[ref:t + 1].max()
            b = oc[j:t + 1].min() if hi else oc[j:t + 1].max()
            if a != b:
                return True
    return False


def structure_e7_engine(high: Any, low: Any, close: Any, piv: Mapping[str, np.ndarray], *,
                        run: Optional[np.ndarray] = None) -> Dict[str, np.ndarray]:
    """Triage only: a pure-Python port of e7lib.swing_structure (E7's port of the LIVE v2 f_structure swing machine;
    pivots visible on their confirmation bar; latest-pivot BOS reference; protL = loPH, the lowest low since the
    latest highest swing-high pivot bar). ARCH C-16 replaces it with structure_swing. Raw comparisons, as E7.
    Returns sev (+-1), slab (0 first, 1 BOS, 2 CHoCH, -1 none), slev, st (bias), protH, protL."""
    h, l, c = _f(high), _f(low), _f(close)
    n = len(c)
    run = _run(run, n)
    phb, plb = piv["ph_bar"], piv["pl_bar"]
    sev = np.zeros(n, dtype=np.int8)
    slab = np.full(n, -1, dtype=np.int8)
    slev = np.full(n, np.nan)
    sb = np.zeros(n, dtype=np.int8)
    oPH, oPL = np.full(n, np.nan), np.full(n, np.nan)
    swH = swL = protH = protL = legH = legL = loPH = hiPL = np.nan
    bias = 0
    for t in range(n):
        if run[t]:
            legH = h[t] if legH != legH else max(legH, h[t])
            legL = l[t] if legL != legL else min(legL, l[t])
            newh = False
            if phb[t] >= 0:
                i0 = int(phb[t])
                pv = h[i0]
                mn = l[i0:t + 1].min()
                if swH != swH or loPH != loPH or pv >= swH:
                    loPH = mn
                else:
                    loPH = min(loPH, l[t])
                swH = pv
                newh = True
            if not newh:
                loPH = l[t] if loPH != loPH else min(loPH, l[t])
            newl = False
            if plb[t] >= 0:
                i0 = int(plb[t])
                pv = l[i0]
                mx = h[i0:t + 1].max()
                if swL != swL or hiPL != hiPL or pv <= swL:
                    hiPL = mx
                else:
                    hiPL = max(hiPL, h[t])
                swL = pv
                newl = True
            if not newl:
                hiPL = h[t] if hiPL != hiPL else max(hiPL, h[t])
            upB = swH == swH and c[t] > swH
            dnB = swL == swL and c[t] < swL
            lvU, lvD = swH, swL
            if upB:
                swH = np.nan
            if dnB:
                swL = np.nan
            if bias >= 0 and upB:
                sev[t], slab[t], slev[t] = 1, (0 if bias == 0 else 1), lvU
                protL = loPH if loPH == loPH else legL
                legL, legH, bias = l[t], h[t], 1
            elif bias == -1 and protH == protH and c[t] > protH:
                sev[t], slab[t], slev[t] = 1, 2, protH
                protL = legL
                legL, legH, bias = l[t], h[t], 1
            elif bias <= 0 and dnB:
                sev[t], slab[t], slev[t] = -1, (0 if bias == 0 else 1), lvD
                protH = hiPL if hiPL == hiPL else legH
                legH, legL, bias = h[t], l[t], -1
            elif bias == 1 and protL == protL and c[t] < protL:
                sev[t], slab[t], slev[t] = -1, 2, protL
                protH = legH
                legH, legL, bias = h[t], l[t], -1
        sb[t] = bias
        oPH[t], oPL[t] = protH, protL
    return {"sev": sev, "slab": slab, "slev": slev, "st": sb, "protH": oPH, "protL": oPL}


# =====================================================================================================
# M03 reason codes and marks
# =====================================================================================================
def failed_breaks(close: Any, brk: Any, lvl: Any, *, run: Optional[np.ndarray] = None, window: int = 5,
                  tie: str = "strict", compare: str = "tv9") -> Dict[str, Any]:
    """Failed-break reason code (F-09, REG STR-04, KB04): a break at t_b (brk != 0) with level R fails at the first
    engine bar t in (t_b, t_b + window] with C_t < R (up break) / C_t > R (down break); tie 'e7' also counts
    C_t == R (e7lib.false_ext). One event per break; breaks are independent (several can be pending).
    Returns fb (int8 bitmask per bar: 1 = an up break failed here, 2 = a down break failed here), events (int64
    array of rows [t_b, dir, t_fail or -1]) and counters:
    breaks, failed, ties_at_level (re-closes exactly at R inside the window, which only tie 'e7' counts),
    accepted_then_failed (failures after 3 consecutive closes beyond R: KB04's ACCEPTED precedence, not applied)."""
    c = _f(close)
    n = len(c)
    run = _run(run, n)
    cc = cmp_array(c, compare)
    br = np.asarray(brk)
    lv = cmp_array(lvl, compare)
    fb = np.zeros(n, dtype=np.int8)
    pend: List[Tuple[int, int, float, int, int]] = []    # (t_b, dir, level, consecutive closes beyond, event no.)
    events: List[List[int]] = []                          # [t_b, dir, t_fail or -1]
    nb = nf = ties = acc_fail = 0
    for t in range(n):
        if not run[t]:
            continue
        keep: List[Tuple[int, int, float, int, int]] = []
        for tb_, d, R, k, e in pend:
            if t - tb_ > window:
                continue
            x = d * (cc[t] - R)
            if x == 0:
                ties += 1
            fail = x < 0 or (tie == "e7" and x == 0)
            if fail:
                fb[t] |= 1 if d > 0 else 2
                nf += 1
                acc_fail += k >= 3
                events[e][2] = t
            else:
                keep.append((tb_, d, R, k + 1 if x > 0 else 0, e))
        pend = keep
        if br[t] != 0:
            nb += 1
            d0 = 1 if br[t] > 0 else -1
            events.append([t, d0, -1])
            pend.append((t, d0, float(lv[t]), 0, len(events) - 1))
    return {"fb": fb, "breaks": nb, "failed": nf, "ties_at_level": ties, "accepted_then_failed": acc_fail,
            "events": np.asarray(events, dtype=np.int64).reshape(-1, 3)}


def mss_events(high: Any, low: Any, close: Any, piv_raid: Mapping[str, np.ndarray],
               piv_level: Mapping[str, np.ndarray], *, run: Optional[np.ndarray] = None, window: int = 8,
               visibility: str = "prev", compare: str = "tv9") -> Dict[str, Any]:
    """MSS reason code (F-09 "a raid of a swing then a close through the pre-run swing within 8 bars"; REG STR-05;
    KB04 "MSS" steps 1-4 with ARCH's p = 3 / 5 pivots instead of KB04's p = 1 short-term swing).
    Bearish: at engine bar s, hi_s > X for at least one registered, still-unswept swing high X of piv_raid (every
    such X becomes swept); arm with lvl = the latest registered swing low of piv_level (none -> no arm); fire at
    the first engine bar t in [s, s + window] with C_t < lvl (strict); once; a new raid re-arms (new s, new lvl).
    Bullish mirrored. Per bar: raids are processed first, then the fire test. Pivots register as in the machines.
    Returns mss (int8 bitmask: 1 = bullish MSS fired, 2 = bearish), raidUp / raidDn (bool: a swing high / low was
    swept on this bar), and counters (max_unswept_pool = the largest unswept list on one side: the Pine array size
    the writer must allow, or the cap whose effect must be reported)."""
    h, l, c = _f(high), _f(low), _f(close)
    n = len(c)
    run = _run(run, n)
    hc, lc, cc = cmp_array(h, compare), cmp_array(l, compare), cmp_array(c, compare)
    mss = np.zeros(n, dtype=np.int8)
    rU = np.zeros(n, dtype=bool)
    rD = np.zeros(n, dtype=bool)
    unH: List[float] = []
    unL: List[float] = []
    lastLvlH = lastLvlL = -1
    armBear: Optional[Tuple[int, float]] = None      # (s, lvl) after a raid of a swing high
    armBull: Optional[Tuple[int, float]] = None
    n_raid_up = n_raid_dn = n_arm = n_fire = n_noarm = 0
    max_pool = 0

    def register(t: int) -> None:
        nonlocal lastLvlH, lastLvlL
        if piv_raid["ph_bar"][t] >= 0:
            unH.append(hc[int(piv_raid["ph_bar"][t])])
        if piv_raid["pl_bar"][t] >= 0:
            unL.append(lc[int(piv_raid["pl_bar"][t])])
        if piv_level["ph_bar"][t] >= 0:
            lastLvlH = int(piv_level["ph_bar"][t])
        if piv_level["pl_bar"][t] >= 0:
            lastLvlL = int(piv_level["pl_bar"][t])

    for t in range(n):
        if not run[t]:
            continue
        if visibility == "same":
            register(t)
        swept_h = [x for x in unH if hc[t] > x]
        if swept_h:
            unH[:] = [x for x in unH if not hc[t] > x]
            rU[t] = True
            n_raid_up += 1
            if lastLvlL >= 0:
                armBear = (t, float(lc[lastLvlL]))
                n_arm += 1
            else:
                n_noarm += 1
        swept_l = [x for x in unL if lc[t] < x]
        if swept_l:
            unL[:] = [x for x in unL if not lc[t] < x]
            rD[t] = True
            n_raid_dn += 1
            if lastLvlH >= 0:
                armBull = (t, float(hc[lastLvlH]))
                n_arm += 1
            else:
                n_noarm += 1
        if armBear is not None:
            if t - armBear[0] > window:
                armBear = None
            elif cc[t] < armBear[1]:
                mss[t] |= 2
                n_fire += 1
                armBear = None
        if armBull is not None:
            if t - armBull[0] > window:
                armBull = None
            elif cc[t] > armBull[1]:
                mss[t] |= 1
                n_fire += 1
                armBull = None
        if visibility == "prev":
            register(t)
        max_pool = max(max_pool, len(unH), len(unL))
    return {"mss": mss, "raidUp": rU, "raidDn": rD, "raids_up": n_raid_up, "raids_dn": n_raid_dn, "arms": n_arm,
            "raids_without_level": n_noarm, "fires": n_fire, "max_unswept_pool": max_pool}


def eq_marks(piv: Mapping[str, np.ndarray], high: Any, low: Any, atr14: Any, *, run: Optional[np.ndarray] = None,
             tol_atr: float = 0.10, compare: str = "tv9") -> Dict[str, Any]:
    """EQH/EQL marks and HH/LH/HL/LL labels (F-09, E7 S4, REG STR-06). At the confirmation bar t of a swing high
    (engine bar), against the previously REGISTERED swing high of the same order: EQH if |x - x_prev| <= tol * A_t
    (A_t not na; operands rounded under 'tv9'), else HH (x > x_prev) or LH (x < x_prev). Lows mirrored (EQL, HL, LL).
    Returns eq (int8 bitmask 1 = EQH, 2 = EQL), labH (+1 HH, 0 EQH, -1 LH, na), labL (+1 HL, 0 EQL, -1 LL, na),
    near_ties (|diff - tol * A| < 1e-9 * max(1, tol * A): decisions within rounding of the tolerance)."""
    h, l, A = _f(high), _f(low), _f(atr14)
    n = len(h)
    run = _run(run, n)
    eq = np.zeros(n, dtype=np.int8)
    labH, labL = np.full(n, np.nan), np.full(n, np.nan)
    near = 0
    prev = {"h": np.nan, "l": np.nan}
    for t in range(n):
        if not run[t]:
            continue
        for side, arr, lab, bit in (("h", h, labH, 1), ("l", l, labL, 2)):
            j = piv["p" + side + "_bar"][t]
            if j < 0:
                continue
            x = float(arr[int(j)])
            xp = prev[side]
            prev[side] = x
            if xp != xp or A[t] != A[t]:
                continue
            d, tol = abs(x - xp), tol_atr * A[t]
            if abs(d - tol) < 1e-9 * max(1.0, tol):
                near += 1
            if _r9(d, compare) <= _r9(tol, compare):
                eq[t] |= bit
                lab[t] = 0
            else:
                up = _r9(x, compare) > _r9(xp, compare)
                lab[t] = 1 if up else -1
    return {"eq": eq, "labH": labH, "labL": labL, "near_ties": near}


# =====================================================================================================
# M08 ER20 trend state
# =====================================================================================================
def er20(close: Any, n: int = 20) -> np.ndarray:
    """F-21: ER_t = |C_t - C_{t-n}| / sum_{i=0}^{n-1} |C_{t-i} - C_{t-i-1}|, 0 when the sum is 0, na for t < n.
    Pine form: math.sum(math.abs(close - close[1]), 20) (REF math.sum 6722: "na values in the source series are
    ignored", so on bar 20 it holds the 20 values of bars 1..20). DOCS-SILENT: the summation order; here each
    window is summed oldest to newest (no running-sum drift; on tick-grid prices every order gives the same
    double)."""
    c = _f(close)
    N = len(c)
    out = np.full(N, np.nan)
    if N <= n:
        return out
    d = np.abs(np.diff(c))                          # d[j] = |C_{j+1} - C_j|
    W = np.lib.stride_tricks.sliding_window_view(d, n)       # row r: d[r .. r+n-1] = the window of bar t = r + n
    den = W[:, 0].copy()
    for k in range(1, n):
        den = den + W[:, k]
    t = np.arange(n, N)
    num = np.abs(c[t] - c[t - n])
    with np.errstate(invalid="ignore", divide="ignore"):
        out[t] = np.where(den > 0, num / den, 0.0)
    out[t[np.isnan(num) | np.isnan(den)]] = np.nan
    return out


def trend_state(pct: Any, *, run: Optional[np.ndarray] = None, enter: float = 70.0, exit_: float = 60.0,
                rg_enter: float = 30.0, rg_exit: float = 40.0, dwell: int = 5, ties: str = "arch"
                ) -> Tuple[np.ndarray, np.ndarray]:
    """F-21 three-state hysteresis (E4 classify structure, F-18 dwell semantics) on the ER percentile.
    Codes: +1 TREND, 0 TRANSITION, -1 RANGE, na before the first valid percentile. ties 'arch': enter TREND at
    > enter, RANGE at < rg_enter (F-21); 'e4': >= / <= (e4lib.classify). Exits are strict in both (< exit_,
    > rg_exit). Returns (state, dwell counter) per bar; na percentile -> both hold."""
    x = _f(pct)
    n = len(x)
    run = _run(run, n)
    st = np.full(n, np.nan)
    dw_out = np.full(n, np.nan)
    if ties == "arch":
        hi_in = lambda v: v > enter          # noqa: E731
        lo_in = lambda v: v < rg_enter       # noqa: E731
    else:
        hi_in = lambda v: v >= enter         # noqa: E731
        lo_in = lambda v: v <= rg_enter      # noqa: E731
    s: Optional[int] = None
    dw = 0
    for t in range(n):
        v = x[t]
        if run[t] and v == v:
            if s is None:
                s = -1 if lo_in(v) else (1 if hi_in(v) else 0)
                dw = 0
            elif dw < dwell:
                dw += 1
            else:
                new = s
                if s == 0:
                    if lo_in(v):
                        new = -1
                    elif hi_in(v):
                        new = 1
                elif s == -1:
                    if hi_in(v):
                        new = 1
                    elif v > rg_exit:
                        new = 0
                else:
                    if lo_in(v):
                        new = -1
                    elif v < exit_:
                        new = 0
                if new != s:
                    s, dw = new, 0
                else:
                    dw += 1
        if s is not None:
            st[t], dw_out[t] = s, dw
    return st, dw_out


# =====================================================================================================
# M03 NR7 range box (E7 S15)
# =====================================================================================================
def nr7_box(high: Any, low: Any, close: Any, *, run: Optional[np.ndarray] = None, nr_len: int = 7,
            box_lb: int = 10, hyst: int = 7, life: int = 100, compare: str = "tv9") -> Dict[str, np.ndarray]:
    """E7 S15 / e7lib.nr7 + range_detector, per bar. nr7_t = (hi - lo)_t <= min of the previous nr_len - 1 ranges
    (false while that window is incomplete); onNR_t = t - (latest NR7 bar <= t) <= hyst.
    Box (engine state): while active, a close beyond the box as of t - 1 ends it (boxEv +-2; no new start on that
    bar); else it extends with hi/lo while it has not frozen and onNR holds (the first bar without onNR freezes it
    for good); t - t0 >= life expires it (boxEv 3; no new start on that bar). Inactive and nr7 and t >= box_lb:
    start (boxEv 1) with [min lo, max hi] of bars t - box_lb + 1 .. t. boxTop/boxBot = the box after bar t (na when
    none)."""
    h, l, c = _f(high), _f(low), _f(close)
    n = len(c)
    run = _run(run, n)
    hc, lc, cc = cmp_array(h, compare), cmp_array(l, compare), cmp_array(c, compare)
    rng = cmp_array(h - l, compare)
    k = nr_len - 1
    nr = np.zeros(n, dtype=bool)
    if n > k:
        prevmin = pd.Series(rng).shift(1).rolling(k).min().to_numpy()
        with np.errstate(invalid="ignore"):
            nr = np.asarray(rng <= prevmin, dtype=bool) & ~np.isnan(prevmin)
    last = -10 ** 12
    onNR = np.zeros(n, dtype=bool)
    for t in range(n):
        if nr[t]:
            last = t
        onNR[t] = t - last <= hyst
    top_o, bot_o = np.full(n, np.nan), np.full(n, np.nan)
    ev = np.zeros(n, dtype=np.int8)
    active = ext = False
    t0 = 0
    top = bot = np.nan
    for t in range(n):
        if run[t]:
            if active:
                if cc[t] > _r9(top, compare):
                    ev[t], active = 2, False
                elif cc[t] < _r9(bot, compare):
                    ev[t], active = -2, False
                else:
                    if ext and onNR[t]:
                        top = max(top, h[t])                    # math.max / math.min: raw values
                        bot = min(bot, l[t])
                    else:
                        ext = False
                    if t - t0 >= life:
                        ev[t], active = 3, False
            elif nr[t] and t >= box_lb:
                a = t - box_lb + 1
                top, bot = float(np.max(h[a:t + 1])), float(np.min(l[a:t + 1]))   # ta.highest(high, 10) etc.
                t0, active, ext = t, True, True
                ev[t] = 1
        if active:
            top_o[t], bot_o[t] = top, bot
    return {"nr7": nr, "onNR": onNR, "boxTop": top_o, "boxBot": bot_o, "boxEv": ev}


# =====================================================================================================
# all columns
# =====================================================================================================
def compute(df: pd.DataFrame, tf_ms: Optional[int] = None, params: Optional[Mapping[str, Any]] = None
            ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Every S5 column for the bars of `df` (refcommon.load output: row i = Pine bar_index i).
    Returns (out, diag): out has `time` + the columns listed in ref_s5_structure.md §4; diag holds the counters
    the summary reports (ties, variants, machine counters)."""
    p = _params(params)
    cmpm = p["compare"]
    h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("high", "low", "close"))
    t = df["time"].to_numpy().astype(np.int64)
    n = len(df)
    A = rc.atr(h, l, c, p["atr_len"])
    run = engine_mask(df, cmpm, p["engine"], p["dataok_require_positive"], p["atr_len"])
    vis = p["pivot_visibility"]
    out = pd.DataFrame({"time": t})
    diag: Dict[str, Any] = {"engine_first_bar": int(np.argmax(run)) if run.any() else None,
                            "engine_bars": int(run.sum())}
    piv = {q: pivots_f08(h, l, q, cmpm) for q in (3, 5)}
    for q in (3, 5):
        pv = piv[q]
        out[f"pvH{q}"] = pv["ph"]
        out[f"pvL{q}"] = pv["pl"]
        tm = t.astype(np.float64)
        out[f"pvH{q}_formT"] = np.where(pv["ph_bar"] >= 0, tm[np.maximum(pv["ph_bar"], 0)], np.nan)
        out[f"pvL{q}_formT"] = np.where(pv["pl_bar"] >= 0, tm[np.maximum(pv["pl_bar"], 0)], np.nan)
        out[f"pvH{q}_nw"] = pv["ph_nw"]
        out[f"pvL{q}_nw"] = pv["pl_nw"]
        pfH, pfL = pivots_pine_form(h, l, q, cmpm)
        diag[f"pivots{q}"] = {"pine_form_mismatch_bars": int((pfH != (pv["ph_bar"] >= 0)).sum()
                                                             + (pfL != (pv["pl_bar"] >= 0)).sum())}
    # machine I (internal: p = internal_p; also p = 5 for triage)
    mI = {q: structure_internal(h, l, c, piv[q], run=run, visibility=vis, compare=cmpm) for q in (3, 5)}
    for q in (3, 5):
        out[f"brkI{q}"] = mI[q]["brk"]
        out[f"lvlI{q}"] = mI[q]["lvl"]
        out[f"sI{q}"] = mI[q]["st"]
        out[f"refHI{q}"] = mI[q]["refH"]
        out[f"refLI{q}"] = mI[q]["refL"]
    # machine S (swing: p = swing_p; also p = 3)
    mS = {q: structure_swing(h, l, c, piv[q], run=run, visibility=vis, compare=cmpm, wh_rule=p["swing_wh_rule"])
          for q in (3, 5)}
    sp, ip = int(p["swing_p"]), int(p["internal_p"])
    S = mS[sp]
    out["brkS5"], out["lvlS5"], out["sStr"] = S["brk"], S["lvl"], S["st"]
    out["protH"], out["protL"], out["weakH"], out["weakL"] = S["protH"], S["protL"], S["weakH"], S["weakL"]
    out["protH_raw"], out["protL_raw"] = S["protH_raw"], S["protL_raw"]
    out["refHS5"], out["refLS5"] = S["refH"], S["refL"]
    S3m = mS[3 if sp == 5 else 5]
    out["brkS3"], out["lvlS3"], out["sS3"] = S3m["brk"], S3m["lvl"], S3m["st"]
    out["protH3"], out["protL3"] = S3m["protH"], S3m["protL"]
    if sp != 5 or ip != 3:
        diag["note_orders"] = f"internal_p={ip}, swing_p={sp}: brkI3/brkS5 hold orders {ip}/{sp}"
        out["brkI3"], out["lvlI3"], out["sI3"] = mI[ip]["brk"], mI[ip]["lvl"], mI[ip]["st"]
    # E7 engine port (triage)
    for q in (3, 5):
        E = structure_e7_engine(h, l, c, piv[q], run=run)
        out[f"sE{q}"] = E["st"]
        if q == 5:
            out["protHE5"], out["protLE5"] = E["protH"], E["protL"]
    # reason codes
    fbI = failed_breaks(c, out["brkI3"].to_numpy(), out["lvlI3"].to_numpy(), run=run, window=p["fb_window"],
                        tie=p["fb_tie"], compare=cmpm)
    fbS = failed_breaks(c, S["brk"], S["lvl"], run=run, window=p["fb_window"], tie=p["fb_tie"], compare=cmpm)
    out["fb"], out["fbS5"] = fbI["fb"], fbS["fb"]
    ms = mss_events(h, l, c, piv[int(p["mss_raid_p"])], piv[int(p["mss_level_p"])], run=run,
                    window=p["mss_window"], visibility=vis, compare=cmpm)
    out["mss"] = ms["mss"]
    eqm = eq_marks(piv[int(p["eq_p"])], h, l, A, run=run, tol_atr=p["eq_tol_atr"], compare=cmpm)
    out["eq"], out["labH5"], out["labL5"] = eqm["eq"], eqm["labH"], eqm["labL"]
    eq3 = eq_marks(piv[3], h, l, A, run=run, tol_atr=p["eq_tol_atr"], compare=cmpm)
    out["eq3"] = eq3["eq"]
    # M08
    er = er20(c, p["er_len"])
    pct = rc.percentrank(er, p["er_pct_len"])
    kw = dict(enter=p["tr_enter"], exit_=p["tr_exit"], rg_enter=p["rg_enter"], rg_exit=p["rg_exit"],
              dwell=p["tr_dwell"])
    trs, trd = trend_state(pct, run=run, ties=p["tr_ties"], **kw)
    out["er20"], out["erPct"], out["trState"], out["trDwell"] = er, pct, trs, trd
    out["atr14"] = A
    # NR7 box
    bx = nr7_box(h, l, c, run=run, nr_len=p["nr7_len"], box_lb=p["box_lb"], hyst=p["box_hyst"],
                 life=p["box_life"], compare=cmpm)
    out["nr7"], out["boxTop"], out["boxBot"], out["boxEv"] = bx["nr7"], bx["boxTop"], bx["boxBot"], bx["boxEv"]
    out["dataOK"] = run if p["engine"] == "dataok" else engine_mask(df, cmpm, "dataok", p["dataok_require_positive"])

    # ---- diagnostics: variants (each a named tie / ordering / runtime case)
    alt_cmp = "raw" if cmpm == "tv9" else "tv9"
    piv_alt = {q: pivots_f08(h, l, q, alt_cmp) for q in (3, 5)}
    for q in (3, 5):
        pv = piv[q]
        d = diag[f"pivots{q}"]
        d.update({
            "highs": int((pv["ph_bar"] >= 0).sum()), "lows": int((pv["pl_bar"] >= 0).sum()),
            "right_ties_high": int((pv["ph_tieR"] > 0).sum()), "right_ties_low": int((pv["pl_tieR"] > 0).sum()),
            "newest_wins_differs_high": int((np.isnan(pv["ph_nw"]) != np.isnan(pv["ph"])).sum()),
            "newest_wins_differs_low": int((np.isnan(pv["pl_nw"]) != np.isnan(pv["pl"])).sum()),
            "na_window_rejections": int(pv["ph_naw"].sum() + pv["pl_naw"].sum()),
            "tie_sensitive_tv9_vs_raw": int(((pv["ph_bar"] >= 0) != (piv_alt[q]["ph_bar"] >= 0)).sum()
                                            + ((pv["pl_bar"] >= 0) != (piv_alt[q]["pl_bar"] >= 0)).sum()),
            "first_conf_bar": int(min([x for x in (np.flatnonzero(pv["ph_bar"] >= 0)[:1].tolist()
                                                   + np.flatnonzero(pv["pl_bar"] >= 0)[:1].tolist())] or [-1])),
            "confirmed_before_engine": int(((pv["ph_bar"] >= 0) & ~run).sum() + ((pv["pl_bar"] >= 0) & ~run).sum()),
        })
    vis_alt = "same" if vis == "prev" else "prev"
    for q in (3, 5):
        a = structure_internal(h, l, c, piv[q], run=run, visibility=vis_alt, compare=cmpm)
        b = structure_internal(h, l, c, piv_alt[q], run=run, visibility=vis, compare=alt_cmp)
        e = structure_internal(h, l, c, piv[q], run=np.ones(n, bool), visibility=vis, compare=cmpm)
        diag[f"internal{q}"] = _machine_counts(mI[q]["brk"], mI[q]["st"], n) | {
            "ambiguous_skipped": int(mI[q]["amb"].sum()),
            "close_equals_reference_ties": int(mI[q]["closeTie"].sum()),
            "events_differ_if_visibility_" + vis_alt: int((a["brk"] != mI[q]["brk"]).sum()),
            "tie_sensitive_tv9_vs_raw": int((b["brk"] != mI[q]["brk"]).sum()),
            "events_differ_if_engine_all": int((e["brk"] != mI[q]["brk"]).sum()),
        }
        a = structure_swing(h, l, c, piv[q], run=run, visibility=vis_alt, compare=cmpm, wh_rule=p["swing_wh_rule"])
        b = structure_swing(h, l, c, piv_alt[q], run=run, visibility=vis, compare=alt_cmp,
                            wh_rule=p["swing_wh_rule"])
        wr = structure_swing(h, l, c, piv[q], run=run, visibility=vis, compare=cmpm,
                             wh_rule="bar" if p["swing_wh_rule"] == "max" else "max")
        E = structure_e7_engine(h, l, c, piv[q], run=run)
        Sq = mS[q]
        bull = Sq["st"] == 1
        bear = Sq["st"] == -1
        e_bull = E["st"] == 1
        lb = Sq["lookback"][Sq["lookback"] >= 0]
        diag[f"swing{q}"] = _machine_counts(Sq["brk"], Sq["st"], n) | {
            "ambiguous_skipped": int(Sq["amb"].sum()),
            "bos_reference_ties": int(Sq["refTie"].sum()),
            "close_equals_reference_ties": int(Sq["closeTie"].sum()),
            "fix_lookback_bars": {"max": int(lb.max()) if lb.size else None,
                                  "p99": float(np.percentile(lb, 99)) if lb.size else None,
                                  "over_500": int((lb > 500).sum())},
            "events_differ_if_visibility_" + vis_alt: int((a["brk"] != Sq["brk"]).sum()),
            "tie_sensitive_tv9_vs_raw": int((b["brk"] != Sq["brk"]).sum()),
            "events_differ_if_wh_rule_alt": int((wr["brk"] != Sq["brk"]).sum()),
            "vs_e7_engine_port": {
                "state_agree_share": float(np.mean(E["st"] == Sq["st"])),
                "state_flips_per_1000": float(1000.0 * np.sum(np.diff(E["st"].astype(int)) != 0) / max(n, 1)),
                "protL_differs_share_of_common_bull_bars":
                    float(np.mean(E["protL"][bull & e_bull] != Sq["protL"][bull & e_bull]))
                    if (bull & e_bull).any() else None,
                "protH_differs_share_of_common_bear_bars":
                    float(np.mean(E["protH"][bear & (E["st"] == -1)] != Sq["protH"][bear & (E["st"] == -1)]))
                    if (bear & (E["st"] == -1)).any() else None,
            },
        }
    fb_alt = failed_breaks(c, out["brkI3"].to_numpy(), out["lvlI3"].to_numpy(), run=run, window=p["fb_window"],
                           tie="e7" if p["fb_tie"] == "strict" else "strict", compare=cmpm)
    diag["failed_break"] = {
        "internal3": {k: fbI[k] for k in ("breaks", "failed", "ties_at_level", "accepted_then_failed")}
        | {"bars_differ_if_tie_alt": int((fb_alt["fb"] != fbI["fb"]).sum())},
        "swing5": {k: fbS[k] for k in ("breaks", "failed", "ties_at_level", "accepted_then_failed")},
    }
    ms_alt = mss_events(h, l, c, piv[int(p["mss_raid_p"])], piv[int(p["mss_level_p"])], run=run,
                        window=p["mss_window"], visibility=vis_alt, compare=cmpm)
    diag["mss"] = {k: ms[k] for k in ("raids_up", "raids_dn", "arms", "raids_without_level", "fires",
                                      "max_unswept_pool")} | {
        "bullish": int(((ms["mss"] & 1) > 0).sum()), "bearish": int(((ms["mss"] & 2) > 0).sum()),
        "bars_differ_if_visibility_" + vis_alt: int((ms_alt["mss"] != ms["mss"]).sum())}
    diag["eq"] = {"eqh": int(((eqm["eq"] & 1) > 0).sum()), "eql": int(((eqm["eq"] & 2) > 0).sum()),
                  "hh": int(np.sum(eqm["labH"] == 1)), "lh": int(np.sum(eqm["labH"] == -1)),
                  "hl": int(np.sum(eqm["labL"] == 1)), "ll": int(np.sum(eqm["labL"] == -1)),
                  "near_ties": eqm["near_ties"], "eqh3": int(((eq3["eq"] & 1) > 0).sum()),
                  "eql3": int(((eq3["eq"] & 2) > 0).sum())}
    # ER variants: E4 ties, PineTS percentrank na rule, PineTS 10-decimal storage, nine-digit compare in percentrank
    trs_e4, _ = trend_state(pct, run=run, ties="e4" if p["tr_ties"] == "arch" else "arch", **kw)
    pct_pts = rc.percentrank(er, p["er_pct_len"], na_rule="pinets")
    pct_p10 = rc.percentrank(s3.pinets_p10(er), p["er_pct_len"])
    pct_r9 = rc.percentrank(er, p["er_pct_len"], round9_compare=True)
    trs_pts, _ = trend_state(pct_pts, run=run, ties=p["tr_ties"], **kw)
    trs_p10, _ = trend_state(pct_p10, run=run, ties=p["tr_ties"], **kw)
    trs_r9, _ = trend_state(pct_r9, run=run, ties=p["tr_ties"], **kw)

    def ndiff(a: np.ndarray, b: np.ndarray) -> int:
        return int(np.sum(~((a == b) | (np.isnan(a) & np.isnan(b)))))

    v = np.isfinite(trs)
    diag["trend"] = {
        "er_first_valid_bar": int(np.argmax(np.isfinite(er))) if np.isfinite(er).any() else None,
        "pct_first_valid_bar": int(np.argmax(np.isfinite(pct))) if np.isfinite(pct).any() else None,
        "state_share": {nm: float(np.mean(trs[v] == k)) if v.any() else None
                        for nm, k in (("TREND", 1), ("TRANSITION", 0), ("RANGE", -1))},
        "switches_per_1000": float(1000.0 * np.sum(np.diff(trs[v]) != 0) / max(int(v.sum()), 1)),
        "pct_exactly_at_thresholds": int(np.sum(np.isin(pct[np.isfinite(pct)],
                                                        [p["tr_enter"], p["rg_enter"]]))),
        "state_bars_differ_if_ties_alt": ndiff(trs_e4, trs),
        "state_bars_differ_pinets_percentrank_unmasked": ndiff(trs_pts, trs),
        "pct_bars_differ_pinets_storage_round10": ndiff(pct_p10, pct),
        "state_bars_differ_pinets_storage_round10": ndiff(trs_p10, trs),
        "pct_bars_differ_round9_compare": ndiff(pct_r9, pct),
        "state_bars_differ_round9_compare": ndiff(trs_r9, trs),
    }
    out["trState_e4ties"] = trs_e4
    out["erPct_p10"] = pct_p10
    ev = bx["boxEv"]
    # the NR7 test compares DIFFERENCES (high - low), which are off the binary grid on decimal-tick data (BTC 2012:
    # 0.03000000000000025 vs 0.02999999999999936), so unlike the pivots and machines it is tie-sensitive to the
    # nine-digit compare (TYPE 414); count the decisions and box values the other compare mode changes (verification
    # 2026-12-06)
    bx_alt = nr7_box(h, l, c, run=run, nr_len=p["nr7_len"], box_lb=p["box_lb"], hyst=p["box_hyst"],
                     life=p["box_life"], compare=alt_cmp)
    diag["nr7_box"] = {"nr7_bars": int(bx["nr7"].sum()), "boxes": int((ev == 1).sum()),
                       "breaks_up": int((ev == 2).sum()), "breaks_down": int((ev == -2).sum()),
                       "expired": int((ev == 3).sum()),
                       "tie_sensitive_tv9_vs_raw": {
                           "nr7_bars": int((bx_alt["nr7"] != bx["nr7"]).sum()),
                           "boxEv_bars": int((bx_alt["boxEv"] != ev).sum()),
                           "boxTop_bars": ndiff(bx_alt["boxTop"], bx["boxTop"]),
                           "boxBot_bars": ndiff(bx_alt["boxBot"], bx["boxBot"])}}
    diag["na_ohlc_bars"] = int(np.isnan(h).sum() + np.isnan(l).sum() + np.isnan(c).sum())
    return out, diag


def _machine_counts(brk: np.ndarray, st: np.ndarray, n: int) -> Dict[str, Any]:
    b = np.asarray(brk).astype(int)
    d: Dict[str, Any] = {"events": int((b != 0).sum()),
                         "events_per_1000_bars": float(1000.0 * (b != 0).sum() / max(n, 1))}
    for code, nm in LABELS.items():
        d[f"up_{nm}"] = int((b == code).sum())
        d[f"down_{nm}"] = int((b == -code).sum())
    s = np.asarray(st).astype(int)
    d["state_share"] = {"+1": float(np.mean(s == 1)), "0": float(np.mean(s == 0)), "-1": float(np.mean(s == -1))}
    d["flips_per_1000_bars"] = float(1000.0 * np.sum((np.diff(s) != 0) & (s[1:] != 0)) / max(n, 1))
    d["first_event_bar"] = int(np.argmax(b != 0)) if (b != 0).any() else None
    return d


# =====================================================================================================
# summary, CLI
# =====================================================================================================
def _iso(ms: int) -> str:
    return pd.Timestamp(int(ms), unit="ms", tz="UTC").strftime("%Y-%m-%d %H:%M")


def summarize(df: pd.DataFrame, out: pd.DataFrame, diag: Mapping[str, Any], *, symbol: Optional[str],
              tf_ms: Optional[int], params: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Run summary: input record, parameters, engine bars, per-component counters and the tie / variant counts."""
    p = _params(params)
    pv_dens = {f"p{q}_per_100_bars": float(100.0 * (out[f"pvH{q}"].notna().sum() + out[f"pvL{q}"].notna().sum())
                                           / max(len(out), 1)) for q in (3, 5)}
    return {
        "reference": "ref_s5_structure", "step": "S5", "input": df.attrs.get("input"), "symbol": symbol,
        "tf_ms": None if tf_ms is None else int(tf_ms), "params": p, "rows": int(len(out)),
        "first_time": _iso(int(out["time"].iloc[0])) if len(out) else None,
        "last_time": _iso(int(out["time"].iloc[-1])) if len(out) else None,
        "pivot_density": pv_dens, **{k: v for k, v in diag.items()},
    }


# =====================================================================================================
# agreement with the research code (E7 e7lib, E4 e4lib): the BUILD_PLAN S5 "E7 Python reference"
# =====================================================================================================
E7_DIR = os.path.join(rc.REPO, "apex", "validation", "python", "experiments", "E7_structure_rules")
E4_DIR = os.path.join(rc.REPO, "apex", "validation", "python", "experiments", "E4_regime_calibration")


def import_research() -> Tuple[Any, Any]:
    """Import e7lib and e4lib unchanged. numba is not in the reference venv: a stub whose njit is the identity
    decorator stands in while e7lib is imported (pure-Python execution of the same functions), then is removed.
    E7_OUT defaults to the system temp dir so the import creates no directory in the repo."""
    import importlib
    import tempfile
    import types
    stub = None
    try:
        import numba  # noqa: F401
    except ImportError:
        stub = types.ModuleType("numba")
        stub.njit = lambda *a, **k: a[0] if (a and callable(a[0])) else (lambda f: f)   # type: ignore[attr-defined]
        sys.modules["numba"] = stub
    os.environ.setdefault("E7_OUT", tempfile.gettempdir())
    try:
        for d in (E7_DIR, E4_DIR):
            if d not in sys.path:
                sys.path.insert(0, d)
        e7 = importlib.import_module("e7lib")
        e4 = importlib.import_module("e4lib")
    finally:
        if stub is not None and sys.modules.get("numba") is stub:
            del sys.modules["numba"]
    return e7, e4


def e7check(df: pd.DataFrame, compare: str = "raw") -> Dict[str, Any]:
    """Compare this module, run as the research code runs (engine 'all': every bar from bar 0; pivot visibility
    'prev'; tie rules of the experiments), with e7lib / e4lib on the same bars. Returns mismatch counts (all 0
    expected) and event counts. compare 'raw' = the research code's raw double comparisons; 'tv9' shows how many
    decisions the nine-digit rounding would change (0 on tick-grid data)."""
    e7, e4 = import_research()
    h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("high", "low", "close"))
    n = len(df)
    allbars = np.ones(n, dtype=bool)
    res: Dict[str, Any] = {"rows": n, "compare": compare}
    for p in (3, 5):
        bars, confs, prices, typs = e7.fractal_pivots(h, l, p)
        e7set = {(int(cf), int(ty), int(b), float(pr)) for b, cf, pr, ty in zip(bars, confs, prices, typs)}
        pv = pivots_f08(h, l, p, compare)
        mine = {(int(t), 1, int(pv["ph_bar"][t]), float(pv["ph"][t])) for t in np.flatnonzero(pv["ph_bar"] >= 0)}
        mine |= {(int(t), -1, int(pv["pl_bar"][t]), float(pv["pl"][t])) for t in np.flatnonzero(pv["pl_bar"] >= 0)}
        res[f"pivots{p}"] = {"e7_events": len(e7set), "ref_events": len(mine), "only_e7": len(e7set - mine),
                             "only_ref": len(mine - e7set)}
        o = np.argsort(confs, kind="stable")
        bars, confs, prices, typs = bars[o], confs[o], prices[o], typs[o]
        mh, ml = typs == 1, typs == -1
        evdir, evlev, evlab, st, pL, pH, lgH, lgL = e7.structure(h, l, c, confs[mh], prices[mh], confs[ml],
                                                                 prices[ml], 0)
        mI = structure_internal(h, l, c, pv, run=allbars, visibility="prev", compare=compare)
        e7brk = (evdir * np.where(evlab >= 0, evlab + 1, 0)).astype(np.int64)

        def neq(a: np.ndarray, b: np.ndarray) -> int:
            a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
            return int(np.sum(~((a == b) | (np.isnan(a) & np.isnan(b)))))

        res[f"internal{p}"] = {
            "e7_events": int((evdir != 0).sum()), "brk_mismatch_bars": int((e7brk != mI["brk"]).sum()),
            "lvl_mismatch_bars": neq(np.where(evdir != 0, evlev, np.nan), mI["lvl"]),
            "state_mismatch_bars": int((st != mI["st"]).sum()),
            "e7_protL_mismatch_bars": neq(pL, mI["protL_e7"]), "e7_protH_mismatch_bars": neq(pH, mI["protH_e7"]),
        }
        fa, _ex = e7.false_ext(c, np.flatnonzero(evdir != 0).astype(np.int64), evdir[evdir != 0].astype(np.int64),
                               evlev[evdir != 0], 5, False)
        fbr = failed_breaks(c, mI["brk"], mI["lvl"], run=allbars, window=5, tie="e7", compare=compare)
        fbs = failed_breaks(c, mI["brk"], mI["lvl"], run=allbars, window=5, tie="strict", compare=compare)
        ref_fa = (fbr["events"][:, 2] >= 0).astype(np.int8) if len(fbr["events"]) else np.zeros(0, np.int8)
        res[f"failed_break{p}"] = {
            "e7_false5": int(fa.sum()), "ref_e7tie_failed": int(ref_fa.sum()),
            "event_mismatch": int((ref_fa != fa).sum()) if len(ref_fa) == len(fa) else -1,
            "ref_strict_failed": int((fbs["events"][:, 2] >= 0).sum()) if len(fbs["events"]) else 0}
        hb = np.flatnonzero(pv["ph_bar"] >= 0)
        lb = np.flatnonzero(pv["pl_bar"] >= 0)
        sev, slab, slev, sb = e7.swing_structure(h, l, c, hb.astype(np.int64), pv["ph_bar"][hb], pv["ph"][hb],
                                                 lb.astype(np.int64), pv["pl_bar"][lb], pv["pl"][lb])
        E = structure_e7_engine(h, l, c, pv, run=allbars)
        sw = structure_swing(h, l, c, pv, run=allbars, visibility="prev", compare=compare)
        res[f"e7_engine_swing{p}"] = {
            "e7_events": int((sev != 0).sum()), "port_event_mismatch": int((sev != E["sev"]).sum()
                                                                            + (slab != E["slab"]).sum()),
            "port_state_mismatch": int((sb != E["st"]).sum()),
            "arch_machine_events": int((sw["brk"] != 0).sum()),
            "arch_vs_e7_engine_state_differs_bars": int((sb != sw["st"]).sum()),
        }
    nr = e7.nr7(h, l)
    last = pd.Series(np.where(nr, np.arange(n), np.nan)).ffill().values
    onNR = np.nan_to_num(np.arange(n) - last, nan=1e9) <= 7
    T0, TB, DR, TOP0, BOT0, TOPB, BOTB = e7.range_detector(h, l, c, nr, onNR, 10, 100)
    bx = nr7_box(h, l, c, run=allbars, compare=compare)
    ev = bx["boxEv"]
    starts = np.flatnonzero(ev == 1)
    brk_bars = np.flatnonzero(np.abs(ev) == 2)
    k = TB >= 0
    res["nr7_box"] = {
        "e7_boxes_closed": int(len(T0)), "nr7_mismatch_bars": int((np.asarray(nr, bool) != bx["nr7"]).sum()),
        "start_mismatch": int(not np.array_equal(starts[:len(T0)], T0)),
        "break_mismatch": int(not (np.array_equal(brk_bars, TB[k]) and np.array_equal(np.sign(ev[brk_bars]), DR[k]))),
        "top0_mismatch": int(np.sum(bx["boxTop"][T0] != TOP0)) if len(T0) else 0,
        "topb_mismatch": int(np.sum(bx["boxTop"][TB[k] - 1] != TOPB[k])) if k.any() else 0,
        "botb_mismatch": int(np.sum(bx["boxBot"][TB[k] - 1] != BOTB[k])) if k.any() else 0,
        "expired_e7": int((~k).sum()), "expired_ref": int((ev == 3).sum()),
    }
    er_ref = er20(c, 20)
    er_e4 = e4.er(c, 20)
    pct_ref = rc.percentrank(er_ref, 500)
    pct_e7 = e7.percentrank(er_ref, 500)
    s_e4 = e4.classify(pct_ref, 30, 40, 70, 60, 5, False)
    s_e4m = np.where(s_e4 < 0, np.nan, s_e4 - 1.0)
    s_ref, _ = trend_state(pct_ref, run=allbars, ties="e4")
    s_arch, _ = trend_state(pct_ref, run=allbars, ties="arch")

    def neqf(a: np.ndarray, b: np.ndarray) -> int:
        return int(np.sum(~((a == b) | (np.isnan(a) & np.isnan(b)))))

    res["trend"] = {"er_mismatch_bars": neqf(er_e4, er_ref), "pct_vs_e7_percentrank_mismatch_bars":
                    neqf(pct_e7, pct_ref), "state_e4ties_vs_e4_classify_mismatch_bars": neqf(s_e4m, s_ref),
                    "arch_ties_vs_e4_classify_differs_bars": neqf(s_e4m, s_arch)}
    return res


_ID = re.compile(r"(?P<sym>[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(?P<tf>1m|5m|15m|1h|4h|1D)(?:_vendor)?(?:\.csv\.gz)?")


def _id_parts(src: str) -> Optional[Dict[str, str]]:
    m = _ID.fullmatch(os.path.basename(str(src)))
    return m.groupdict() if m else None


def _tf_label(tf_ms: int) -> str:
    m = tf_ms // 60_000
    if tf_ms % 86_400_000 == 0:
        return f"{tf_ms // 86_400_000}D"
    return f"{m // 60}h" if m % 60 == 0 else f"{m}m"


FORMULAS = {
    "pvH{p}/pvL{p}": "F-08 pivot price at the confirmation bar t = i + p (else na); leftmost wins",
    "pvH{p}_formT": "time of the pivot bar i (formT; ARCH §6.2) at t", "pvH{p}_nw": "newest-wins variant (triage)",
    "brkI{p}/lvlI{p}/sI{p}": "machine I (E7 S5/S6): dir * (1 first, 2 BOS, 3 CHoCH), level broken, state",
    "refHI{p}/refLI{p}": "machine I references tested on bar t",
    "brkS5/lvlS5/sStr": "machine S (ARCH C-16 = KB04 corrected) on p = 5: dir * (1 INIT, 2 BOS, 3 CHoCH), level, b",
    "protH/protL": "P_H while sStr = -1 / P_L while sStr = +1 (FIX rule), else na",
    "weakH/weakL": "W_H while sStr = +1 / W_L while sStr = -1", "protH_raw/protL_raw": "stored P_H/P_L, any state",
    "brkS3/lvlS3/sS3/protH3/protL3": "machine S on p = 3", "sE3/sE5/protHE5/protLE5": "E7 engine port (triage)",
    "fb": "failed-break bitmask of machine I(3) at the re-close bar (1 up break failed, 2 down break failed)",
    "fbS5": "the same for machine S(5)", "mss": "MSS bitmask at the firing bar (1 bullish, 2 bearish)",
    "eq/labH5/labL5": "EQH/EQL bitmask (1/2) and HH/EQH/LH, HL/EQL/LL labels at p = 5 confirmations; eq3 for p = 3",
    "er20/erPct": "F-21 ER20 and ta.percentrank(ER, 500) (docs na rule)",
    "trState/trDwell": "F-21 hysteresis: +1 TREND, 0 TRANSITION, -1 RANGE; dwell counter",
    "trState_e4ties": "E4 >= / <= entry ties (triage)", "erPct_p10": "percentrank of PineTS-rounded ER (triage)",
    "nr7/boxTop/boxBot/boxEv": "E7 S15 NR7 box: boxEv 1 start, +-2 break, 3 expiry",
    "atr14": "ta.atr(14)", "dataOK": "engine bars (ref_s3_atr.data_ok)",
}


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description="S5 reference: F-08 pivots, close-rule BOS/CHoCH, protH/protL, reason "
                                             "codes, EQ marks, NR7 box, ER20 trend state (Pine-exact).")
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="chart TF as run_pinets.mjs --tf (60, 5, 1h, 5m); default from id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, ...); default from id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--last", type=int, default=None, help="the last N bars of the file (sets --skip rows-N)")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (triage only)")
    ap.add_argument("--out", default=None, help="output .csv.gz (default out/ref_s5_structure_<SYM>_<TF>[_b..][_s..])")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(args)
    parts = _id_parts(a.data)
    tf = a.tf if a.tf is not None else ({"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240",
                                         "1D": "D"}[parts["tf"]] if parts else None)
    tf_ms = s3.tf_ms_of(tf) if tf is not None else None
    symbol = a.symbol if a.symbol is not None else (parts["sym"].upper() if parts else None)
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
    out, diag = compute(df, tf_ms, p)
    if a.out is None:
        sym = (symbol or os.path.basename(a.data).split(".")[0]).replace("/", "_")
        tag = (f"ref_s5_structure_{sym}" + (f"_{_tf_label(tf_ms)}" if tf_ms else "")
               + (f"_b{a.bars}" if a.bars else "") + (f"_s{skip}" if skip else ""))
        a.out = os.path.join(HERE, "out", tag + ".csv.gz")
    summ = summarize(df, out, diag, symbol=symbol, tf_ms=tf_ms, params=p)
    meta = {"input": df.attrs["input"], "reference": "ref_s5_structure", "step": "S5", "params": p,
            "tf_ms": tf_ms, "symbol": symbol, "warmup": dict(WARMUP), "gated_columns": GATED,
            "exact_columns": EXACT, "plot_map": PLOT_MAP, "optional_plot_map": OPTIONAL_PLOT_MAP,
            "formulas": FORMULAS}
    rc.write_outputs(out, a.out, meta, argv=[os.path.abspath(__file__)] + args)
    spath = a.out[: -len(".csv.gz")] + ".summary.json" if a.out.endswith(".csv.gz") else a.out + ".summary.json"
    with open(spath, "w") as f:
        json.dump(rc._jsonable(summ), f, indent=2)
        f.write("\n")
    if not a.quiet:
        inp = df.attrs["input"]
        print(f"ref_s5_structure {inp['path']} sha256 {inp['sha256'][:16]}... bars={a.bars} skip={skip} "
              f"rows={len(out)} {inp['first_time_iso']} .. {inp['last_time_iso']}; engine from bar "
              f"{diag['engine_first_bar']}")
        for q in (3, 5):
            d = diag[f"pivots{q}"]
            print(f"  pivots p={q}: {d['highs']} highs, {d['lows']} lows; right ties {d['right_ties_high']}/"
                  f"{d['right_ties_low']}; newest-wins differs {d['newest_wins_differs_high']}/"
                  f"{d['newest_wins_differs_low']}; Pine-form mismatches {d['pine_form_mismatch_bars']}")
        for nm in ("internal3", "swing5"):
            d = diag[nm]
            print(f"  {nm}: {d['events']} events ({d['events_per_1000_bars']:.1f}/1000 bars), "
                  f"BOS {d['up_BOS'] + d['down_BOS']}, CHoCH {d['up_CHoCH'] + d['down_CHoCH']}, "
                  f"ambiguous skipped {d['ambiguous_skipped']}")
        tr = diag["trend"]
        print(f"  trState from bar {tr['pct_first_valid_bar']}: shares {tr['state_share']}, "
              f"{tr['switches_per_1000']:.1f} switches/1000")
        print(f"  wrote {a.out} (+ .meta.json, .summary.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
