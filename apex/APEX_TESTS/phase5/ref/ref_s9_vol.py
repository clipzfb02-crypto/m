#!/usr/bin/env python3
"""ref_s9_vol: the independent Python reference for BUILD_PLAN step S9 (M09 Volatility, M16 Regime, M10 Volume).

What the S9 card compares (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md, S9 "Acceptance", behavioural
parity) and the columns that carry it:
  * "Hys-B states equal e4lib.classify (E4 Python) with 0 mismatches after warm-up on NQ 1h and ES 5m"
        -> vState (the state the user sees), hysState (the machine), hysRaw (the machine fed from bar 513);
  * "pct_ds matches ref_s9_vol.py (error <= 1e-9 * max(1, abs(x))); agreement with E4's tod_deseason_atr is
    reported where ARCH = E4 (1h)" (ARCH §20.2 R-32 replaced "pct_ds matches E4's tod_deseason_atr")
        -> dsX (RMA14 of the ratio), pctDs; research_agreement() reports the E4 agreement;
  * "the tercile series equals E1's tercile code"                     -> psi, terc;
  * "wV per syminfo.type and syminfo.volumetype equals MATH F-22 (the E10 G1 table as corrected by E10 R10),
    including "economic"/"fundamental" -> 0 and an unlisted type -> 0.6"   -> wFeed, wV (w_feed unit table).
  The milestone gate T5 (start-point parity) is a harness run; start_point_report() predicts it for vState and pi
  (`Vol percentile`), which ARCH §20.2 R-31 declares history-dependent: gated on tail agreement only.
Everything else (shock clock, Q_reg, RVOL, THIN, the warm-up counter) is the rest of the S9 interface list (`pctDs`/
`pctRaw`, `vState`, `terc`, `shockAge`, `wV`, `rvol`, `thinFlag`), exported under ARCH names so that Phase 6 can
assemble SUT-R from it (VALIDATION_PLAN §1.1). M11 (OPTIONAL-OFF), M15 (registry plumbing) and the text of the M16
label are not references: the label's trend part is M08's ER20 state (S5), and no plot can carry text.

Sources (formulas are written from these only; INDEPENDENCE: never from apex/APEX_ULTIMATE.pine, its snapshots or
indicators/dol_engine.pine):
  ARCH = apex/APEX_ARCHITECTURE.md: §3.1 rows 09, 10, 16; §3.3 edge E-6 (slot tables written in engine step E8, read
         by global series on the NEXT bar); §4.1 (ta.percentrank x2 at global scope); §4.2 E0 (the engine runs on
         `barstate.isconfirmed and dataOK`; dataOK = OHLC/time valid and A computable, no warm-up inside) and E8/E9;
         §6.3 (Hys-B, WARMUP, "slot mean uses min(n_j, 20) previous sessions"; RT_pine P-8: warm = 5 sessions, N0
         prints the slot counter); §6.4 (48 slots x 20 sessions, flat rings per slot, 60-minute slots on 1h);
         §7.5 (the one tested imputation: ratio 1.0 below 5 sessions keeps pct_ds in WARMUP).
  MATH = apex/APEX_MATHEMATICS.md: F-01 TR, F-02 ATR, F-16 pct_raw, F-17 pct_ds (AI-5), F-18 Hys-B machine (EX-16),
         F-19 tercile, F-20 shock, F-22 volume trust/RVOL/THIN, F-43 Q_reg, §0.3 na rules, B2 warm-up table, EX-24.
  REGISTRY = apex/APEX_FEATURE_REGISTRY.md: VOL-01..VOL-07, VLM-01..VLM-04 (warm-up, INSUFFICIENT handling, RI-8).
  FORECAST = apex/APEX_FORECASTING_SPECIFICATION.md §3.1 (tercile = percentrank(A/C, 500), not deseasonalised), §4.3.
  Research code (for the agreement report only, never for the formulas): E4 e4lib.py (tod_deseason_atr, pct_rank,
  classify), E1 e1_run.py (atr_wilder + the tercile lines), E10 report G1 (the volume-trust table and sketch).
  Pine semantics: refcommon.py (tr, rma, atr, percentrank, shift, cmp9; each cites the docs mirror) and the docs
  mirror /tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/docsrc/
  mmmy_pine-script-doc-v6/pine-script-reference/Functions.md: ta.percentrank 14679, ta.rma 14893, ta.tr 15344,
  ta.stdev 15147 (the docs' pine_stdev zeroes a deviation |x - mean| <= 1e-10, so "stdev == 0" means a constant
  window), math.sum 6722 ("na values ignored ... length quantity of non-na values"; PineTS 0.13.1 sum.ts: na until
  `length` values), array.median 842 (na if empty; PineTS median.ts: mean of the two middle values for an even
  count), ta.barssince 13504 (na before the first true condition).

Formulas (bar t = Pine bar_index of the run; every series causal; "engine" = ARCH §4.2 E0 dataOK):
  tr       = ta.tr(true)                                         F-01 (bar 0: high - low)
  atr14    = A = ta.atr(14)                                      F-02 (first value bar 13)
  dataOK   = OHLC and time not na, A > 0                         ARCH §4.2 E0 (the engine mask; false on bars 0..12)
  slotIdx  = floor(local minutes / m), m = 30 below 1h, 60 on 1h, na above 1h (ref_s6_sessions.slot_index; S6 card;
             home zone America/New_York for CME/FX/equity, Etc/UTC for crypto). With no session template (a <= 1h
             chart whose ref_s6_sessions.template_for is None) slotIdx is na: pi = pctRaw, no TR or volume slot
             tables, RVOL and THIN na (ARCH §20.2 R-28; crypto keeps its UTC template)
  slot occurrence ("one session of slot j"): the run of chart bars with the same (home-zone date, slotIdx)
  TR slot table (M09, written in E8 on engine bars only):
             one running sum per occurrence; when an engine bar opens a new occurrence, the previous occurrence's
             mean TR (sum / count over its engine bars) is pushed onto its slot's ring (the last 20 per slot); the
             new bar then starts the new sum. (Eager commit: the mean is in the table from the next bar on.)
  slotN    = n_j(t) = size of the ring of slot j(t) as of t-1 (before E8 at t; ARCH E-6), capped at 20 by the ring
  slotM    = m_j(t) = array.avg of that ring (na if empty)       F-17 "mean of the stored slot means over the last
                                                                 min(n_j, 20) previous sessions"
  dsRatio  = slotN >= 5 and slotM > 0 ? tr / slotM : 1.0         F-17 (the one tested imputation; slotM <= 0 is
                                                                 DESIGN-SILENT, imputed 1.0 as E4 does for m <= 0)
  dsX      = ta.rma(dsRatio, 14)                                 F-17
  pctDs    = ta.percentrank(dsX, 500)                            F-17 (<= 1h; na above), docs na rule: from bar 513
  pctRaw   = ta.percentrank(A, 500)                              F-16 (computed on every TF; from bar 513)
  pi       = pctDs on charts <= 1h, pctRaw above                 ARCH §6.3
  volSlotMin = min over the last 500 ENGINE bars of min(slotN, 5)   the binding N0 counter "volatility slots k/5
                                                                 sessions" (ARCH §6.3, RT_pine P-8; §20.2 R-32);
             held on a non-engine bar, na before the first engine bar (params {"warm_bars": "chart"}: the
             pre-R-32 reading, min over the last 500 chart bars = ta.lowest(min(slotN, 5), 500); identical on every
             data-lab file, whose only non-engine bars after bar 12 are at the start of the BTC files)
  volWarm  = pi valid and volSlotMin == 5 (<= 1h); pi valid (> 1h)   ARCH §6.3 / §20.2 R-32: WARMUP until every
             one of the last 500 engine bars read a slot with >= 5 sessions, i.e. no imputed ratio in the
             percentile window, and pi is read only once its 500-bar window holds no na. Latched (ARCH: "stays
             WARMUP until"; states WARMUP -> {C, N, E}); the unlatched per-bar condition is column volWarmNow.
  hysState = F-18 machine (Hys-B 15/35, 85/65, dwell 10; Hys-A 20/30, 80/70, 5 as a parameter), stepped on engine
             bars, fed with pi masked to na until volWarm (F-18 "first valid pi"; REGISTRY VOL-01 "INSUFFICIENT
             until warm", VOL-03 "WARMUP until pi valid"); pi na -> state and counter hold. -1 = undefined.
  hysDwell = the machine's dwell counter after the bar's update (na while undefined)
  hysRaw   = the same machine fed with pi from its first numeric value (bar 513), i.e. e4lib.classify(pi)
  vState   = volWarm ? hysState : -1     codes: -1 WARMUP, 0 COMPRESSED, 1 NORMAL, 2 EXPANDED (e4lib's 0/1/2)
  regimeChg = vState != vState[1] and both >= 0                  REGISTRY VOL-06 "event on a change of the Hys-B state"
  psi      = ta.percentrank(A / C, 500) (A/C na when C <= 0 or A na)    F-19 / FORECAST §3.1
  terc     = psi < 33.33 ? 0 : psi < 66.67 ? 1 : 2 (na while psi na)    F-19
  shock    = A[1] > 0 ? tr >= 3 * A[1] : na                       F-20 (REGISTRY VOL-05: valid from bar 14); MATH
             §0.3 "A <= 0 or na makes every ATR-unit quantity INVALID": na while A[1] is na (bars 0..13) or <= 0
             (a flat feed, e.g. BTC 2012 bars 14-15, where TR >= 0 would otherwise flag every bar)
  shockAge = bar_index - the last engine bar with shock (na before the first shock; 0 on a shock bar)   F-20
  shockWin = shockAge < ceil(H / 4) (0 before the first shock; na where shock is na)   F-20 V check / VOL-06
             "abnormal" (RI-8); H = the horizon (60 on 5m and 1h, 20 on 15-30m; ARCH §17.3 Auto)
  gAge     = bars since terc last changed (0 on the first valid bar and on a change bar; na while terc is na)
  qReg     = gAge >= ceil(H / 6) ? 1.0 : 0.8 (0.8 while terc is na)     F-43 / VOL-07
  wFeed    = type "futures" 1.0; else volumetype "tick" or type "forex" 0.4; else type "index", "economic" or
             "fundamental" 0; else 0.6 (crypto, stock, fund, dr, spot, commodity, swap, spread, option, unknown)
             (MATH F-22 as corrected by E10 R10, 2026-12-05; no "cfd" test: the v6 syminfo.type list has none)
  wV       = bar_index < 99 or na(volume) ? 0 :                   F-22 / REGISTRY VLM-01 / ARCH §20.2 R-34 (0 =
             INSUFFICIENT until bar 99, when both windows are full, and on any bar whose volume is na)
             (math.sum(nz(volume), 50) == 0 or ta.stdev(nz(volume), 100) == 0 or 20 identical consecutive volumes)
             ? 0 : wFeed * (math.sum(nz(volume) == 0 ? 1 : 0, 100) / 100 > 0.10 ? 0.5 : 1)   F-22 / E10 G1 sketch
             (params {"wv_rule": "windows"}: the pre-R-34 reading, no bar-99 or na-volume rule; the windowed tests
             are false while their window is incomplete, bars < 49 / < 99, so wV = wFeed there)
  volume slot table (M10, E8, engine bars): as the TR table, storing each occurrence's mean volume per bar
             (ARCH §20.2 R-33; MATH F-22; REGISTRY VLM-02/04)
  volSlotN = ring size of slot j(t) as of t-1; volSlotMed = array.median of that ring (of the last 20 stored means)
  rvol     = volSlotN >= 10 and volSlotMed > 0 ? volume / volSlotMed : na        F-22 (row 108), R-33
  thinFlag = rvol <= 0.3 ? 1 : 0, na while rvol is na             F-22 (row 109), VLM-03

ARCH-vs-experiment differences (ARCH wins; numbers in the usage card ref_s9_vol.md):
  1. E4 `tod_deseason_atr` keeps one entry per BAR (the last 20 same-bucket bars, >= 5 bars, earlier bars of the
     current session included). F-17/ARCH keep one MEAN per SESSION (last 20 sessions, >= 5 sessions, current
     session excluded). On 1h (one bar per 60-minute slot per session) the two are the same; on 5m (six bars per
     30-minute slot) they differ (E4's "20 occurrences" is about 3.3 sessions there).
  2. E4 fills its table from bar 0. ARCH writes the table in engine step E8, which runs only on dataOK bars (A
     computable: bar >= 13), so the first session's entries for the slots of bars 0..12 are missing or shorter.
     params {"table_from": "all"} reproduces E4's fill; with it pctDs equals E4 on NQ 1h from bar 513.
  3. E1's tercile is pandas `rolling(500).rank(pct=True)` (current bar included, average ties) on an ATR seeded at
     bar 0 (ewm, adjust=False), cut at 1/3 and 2/3. F-19 is `ta.percentrank(A/C, 500)` (the previous 500 values,
     "<="), Pine ATR, cut at 33.33/66.67. The two codes agree except on bars at a cut.
  4. E10's RVOL baseline is the bar's exact HH:MM slot; ARCH's volume table uses the 30-minute (1h: 60-minute) slot
     of the TR table (ARCH §6.4), storing the mean volume per bar of each session's slot (adopted by ARCH §20.2
     R-33 into MATH F-22 and REGISTRY VLM-02/04: a SUM per slot would make RVOL about 1/6 on 5m and flag almost
     every bar THIN).
  5. E10 G1's original table had a "cfd" -> 0.4 test and sent "economic"/"fundamental" to 0.6; MATH F-22 (E10 R10
     correction, 2026-12-05) drops "cfd" (not a v6 syminfo.type value; a CFD with tick volume is caught by
     volumetype "tick") and sends "economic"/"fundamental" to 0. This reference implements F-22.
  6. The WARMUP rule had three readings in the documents: ARCH §6.3 (default here, fixed by ARCH §20.2 R-32: no
     imputed ratio in the last 500 engine bars, latched), MATH B2/EX-24 ("slots warm + 514", withdrawn by R-32;
     triage params {"warm_window": 514}) and current slot counts ({"warm_rule": "current"}, triage). The summary
     reports the warm bar under each.

API (pure functions; Phase 6 SUT-R imports them)
  slot_minutes, slot_keys, data_ok, slot_table, slot_table_bars (triage), ds_ratio, used_slot_min, hys_classify,
  tercile, shock_clock, tercile_age, q_reg, w_feed, volume_trust, rvol_from_table, symbol_meta, compute, summarize,
  warm_variants, research_agreement, start_point_report, classify_check, main.

CLI
  ref_s9_vol.py --data NQ_1h [--tf 60] [--symbol NQ] [--bars N] [--skip K] [--params JSON] [--out F.csv.gz]
                [--agreement] [--start-points 250,1000] [--quiet]
  ref_s9_vol.py classify-check --pinets RUN.json [--pi-title "pctDs [L2]"] [--state-title "vState [L2]"]
                [--hys B] [--report F.md]
      the S9 card's Hys-B bullet in its direct form on a PineTS run: e4lib.classify fed with the Pine's OWN pi
      (masked to na while its vState is WARMUP) must equal its vState on every bar after warm-up (exit 0 = 0
      mismatches, 1 = mismatches, 2 = cannot check).
"""
from __future__ import annotations

import argparse
import collections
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
import ref_s6_sessions as s6  # noqa: E402

__all__ = [
    "REFERENCE", "PARAMS", "HYS_SETS", "WARMUP", "COMPRESSED", "NORMAL", "EXPANDED", "STATE_NAME", "COLUMNS",
    "EXACT_COLUMNS", "TOL_COLUMNS", "WARMUP_BARS", "slot_minutes", "slot_keys", "data_ok", "slot_table",
    "slot_table_bars", "ds_ratio", "warm_variants",
    "used_slot_min", "hys_classify", "tercile", "shock_clock", "tercile_age", "q_reg", "w_feed", "volume_trust",
    "rvol_from_table", "symbol_meta", "compute", "summarize", "research_agreement", "start_point_report",
    "classify_check", "main",
]

REFERENCE = "ref_s9_vol"
REPO = rc.REPO
E4_DIR = os.path.join(REPO, "apex", "validation", "python", "experiments", "E4_regime_calibration")
E1_DIR = os.path.join(REPO, "apex", "validation", "python", "experiments", "E1_forecast_paths")

WARMUP, COMPRESSED, NORMAL, EXPANDED = -1, 0, 1, 2
STATE_NAME = {WARMUP: "WARMUP", COMPRESSED: "COMPRESSED", NORMAL: "NORMAL", EXPANDED: "EXPANDED"}

# F-18 / MATH Part C: (lo_in, lo_out, hi_in, hi_out, dwell)
HYS_SETS: Dict[str, Dict[str, float]] = {
    "B": {"lo_in": 15.0, "lo_out": 35.0, "hi_in": 85.0, "hi_out": 65.0, "dwell": 10},
    "A": {"lo_in": 20.0, "lo_out": 30.0, "hi_in": 80.0, "hi_out": 70.0, "dwell": 5},
}

PARAMS: Dict[str, Any] = {
    "atr_len": 14,               # F-02 A
    "pct_len": 500,              # F-16/F-17/F-19 window
    "rma_len": 14,               # F-17 x = RMA(ratio, 14)
    "slot_sessions": 20,         # F-17 / ARCH §6.4 ring length
    "slot_min_sessions": 5,      # F-17 / ARCH §6.3 (RT_pine P-8)
    "table_from": "dataOK",      # ARCH §4.2 E0/E8 | "all" (E4: every bar from bar 0)
    "deseason": "sessions",      # F-17 one mean per session | "bars" (triage: E4 code, last 20 same-slot bars)
    "occurrence": "period",      # (date, slot) runs | "index": a new run whenever slotIdx changes (triage)
    "warm_rule": "used",         # ARCH §6.3 reading | "current": every slot used in the window has >= 5 now
    "warm_window": 500,          # ARCH §6.3 | 514 = MATH B2 / EX-24 "+ 514"
    "warm_latch": True,          # ARCH §6.3 "stays WARMUP until"
    "warm_bars": "engine",       # ARCH §20.2 R-32: the window counts engine (dataOK) bars | "chart" (pre-R-32)
    "hys": "B",                  # F-18 default | "A" (input for 1h-like charts)
    "hys_input": "masked",       # pi masked to na until volWarm | "raw" (from bar 513, as E4/E14 P4)
    "terc_cuts": [33.33, 66.67],  # F-19
    "shock_mult": 3.0,           # F-20
    "H": None,                   # None = ARCH §17.3 Auto (s6.default_horizon): 20 on 15-30m, else 60
    "rvol_sessions": 20,         # F-22
    "rvol_min_sessions": 10,     # F-22
    "thin_cut": 0.3,             # F-22
    "wv_rule": "r34",            # ARCH §20.2 R-34: wV 0 until bar 99 and on na volume | "windows" (pre-R-34)
    "compare": "raw",            # "raw" (PineTS, research code) | "tv9" (TradingView nine-digit operator rounding)
    "pct_na_rule": "docs",       # refcommon.percentrank na rule (docs = MATH F-16 "valid from bar 513")
    "volumetype": None,          # None = harness preset (run_pinets.mjs: "base", EURUSD "tick")
    "type": None,                # None = harness preset syminfo.type
}

# run_pinets.mjs SYMBOL_PRESETS: syminfo.volumetype ("base" from BASE_INFO unless overridden; EURUSD "tick").
HARNESS_VOLUMETYPE = {"EURUSD": "tick"}

COLUMNS = ["time", "tr", "atr14", "dataOK", "slotIdx", "slotN", "slotM", "dsRatio", "dsX", "pctDs", "pctRaw", "pi",
           "volSlotMin", "volWarmNow", "volWarm", "hysState", "hysDwell", "hysRaw", "vState", "regimeChg", "psi", "terc",
           "gAge", "qReg", "shock", "shockAge", "shockWin", "volume", "wFeed", "wV", "volSlotN", "volSlotMed", "rvol",
           "thinFlag"]
EXACT_COLUMNS = ["dataOK", "slotIdx", "slotN", "volSlotMin", "volWarmNow", "volWarm", "hysState", "hysDwell", "hysRaw",
                 "vState", "regimeChg", "terc", "gAge", "qReg", "shock", "shockAge", "shockWin", "wFeed", "wV",
                 "volSlotN", "thinFlag"]
TOL_COLUMNS = ["tr", "atr14", "slotM", "dsRatio", "dsX", "pctDs", "pctRaw", "pi", "psi", "volSlotMed", "rvol"]
# First bar from which a column is compared (refcommon/compare_pinets "warmup" map). The percentiles: PineTS returns
# numbers from bar 500 where the docs (MATH F-16) give na until 513, so a Pine plot of an unguarded ta.percentrank
# differs on bars 500..512 by design (README table). volSlotMin: the reference takes the min over the bars so far
# (fewer than 500 at the start); ta.lowest(x, 500) is na before bar 499 (PineTS lowest.ts, "as on TradingView"), so
# it is compared from bar 499 (pi is na until 513, so the WARMUP decision does not depend on bars 0..498). Every
# other column is compared from bar 0.
WARMUP_BARS = {"pctDs": 513, "pctRaw": 513, "pi": 513, "psi": 513, "terc": 513, "volSlotMin": 499}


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
    if p["hys"] not in HYS_SETS:
        raise ValueError("hys must be 'A' or 'B'")
    for k, allowed in (("table_from", ("dataOK", "all")), ("occurrence", ("period", "index")),
                       ("deseason", ("sessions", "bars")),
                       ("warm_rule", ("used", "current")), ("hys_input", ("masked", "raw")),
                       ("warm_bars", ("engine", "chart")), ("wv_rule", ("r34", "windows")),
                       ("compare", ("raw", "tv9")), ("pct_na_rule", ("docs", "pinets"))):
        if p[k] not in allowed:
            raise ValueError(f"{k} must be one of {allowed}")
    return p


def _cmp(a: Any, op: str, b: Any, compare: str) -> np.ndarray:
    """Pine comparison: na -> False; 'tv9' applies the nine-digit operator rounding (refcommon.cmp9)."""
    if compare == "tv9":
        return rc.cmp9(a, op, b)
    fa, fb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    ok = ~(np.isnan(fa) | np.isnan(fb))
    with np.errstate(invalid="ignore"):
        res = {"<": np.less, "<=": np.less_equal, ">": np.greater, ">=": np.greater_equal,
               "==": np.equal}[op](fa, fb)
    return np.asarray(res & ok, dtype=bool)


def _windowed_sum(x: np.ndarray, n: int) -> np.ndarray:
    """math.sum(x, n) on a series without na: na until n values, then the sum of the last n (sequential)."""
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        c = np.concatenate([[0.0], np.cumsum(x)])
        out[n - 1:] = c[n:] - c[:-n]
    return out


# =====================================================================================================================
# Slots (M12 slot index, S6 reference) and the slot tables (M09/M10, ARCH §3.3 E-6, §6.4)
# =====================================================================================================================
def slot_minutes(tf_min: int) -> Optional[int]:
    """F-17 / S6 card: 30-minute slots below 1h, 60-minute on 1h, no slots above 1h."""
    if tf_min > 60:
        return None
    return 60 if tf_min == 60 else 30


def slot_keys(time_ms: Any, tf_min: int, template: Optional[str], occurrence: str = "period"
              ) -> Tuple[np.ndarray, np.ndarray]:
    """(slotIdx, occurrence key). slotIdx is ref_s6_sessions.slot_index (na above 1h or without a template).
    occurrence 'period': key = home-zone date * 100 + slotIdx, so one key per (session day, slot); 'index': the key
    changes whenever slotIdx differs from the previous bar's (a Pine `slotIdx != slotIdx[1]` reading; it merges two
    sessions of one slot that follow each other across a data hole). Key -1 where slotIdx is na."""
    t = np.asarray(time_ms, dtype=np.int64)
    slot = s6.slot_index(t, tf_min, template)
    occ = np.full(len(t), -1, dtype=np.int64)
    ok = ~np.isnan(slot)
    if not ok.any():
        return slot, occ
    if occurrence == "period":
        f = s6.local_fields(t, s6.TEMPLATES[template].tz)
        occ[ok] = f["datekey"][ok] * 100 + slot[ok].astype(np.int64)
    else:
        run = 0
        prev = math.nan
        for i in range(len(t)):
            if not ok[i]:
                prev = math.nan
                continue
            if slot[i] != prev:
                run += 1
            occ[i] = run
            prev = slot[i]
    return slot, occ


def data_ok(open_: Any, high: Any, low: Any, close: Any, time_ms: Any, atr14: Any, compare: str = "raw") -> np.ndarray:
    """ARCH §4.2 E0 dataOK: OHLC and time not na and A computable (A > 0; MATH F-02 A <= 0 is INVALID). It holds no
    warm-up (RT_pine P-20). False on bars 0..12 (A na)."""
    o, h, l, c, a = (_f(v) for v in (open_, high, low, close, atr14))
    t = np.asarray(time_ms, dtype=np.float64)
    fin = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(c) & np.isfinite(t)
    return fin & _cmp(a, ">", 0.0, compare)


def slot_table(x: Any, slot: Any, occ: Any, engine: Any, *, sessions: int = 20, stat: str = "mean",
               current_window: Optional[int] = None, current_cap: int = 5) -> Dict[str, Any]:
    """One slot table (TR for M09, volume for M10), ARCH §6.4 rings of `sessions` per slot, written in engine step
    E8 and read by the global series of the next bar (ARCH §3.3 E-6).

    On every bar t, BEFORE the update (the table as of t-1): n_read[t] = ring size of slot j(t); s_read[t] = the
    ring's mean (array.avg) or median (array.median); na if the ring is empty or the slot is na.
    Update (only if engine[t] and the slot is valid): if occ[t] differs from the open occurrence, the open
    occurrence's mean of x (sum / count of its non-na engine-bar values; skipped if none) is pushed onto its slot's
    ring (oldest dropped at `sessions`), and bar t opens a new occurrence; then x[t] (if not na) is added.
    current_window: also return cur_min[t] = min over the slots used in the last `current_window` bars of
    min(ring size after the update at t, current_cap) (the "current counts" WARMUP reading).
    Returns n_read, s_read (float arrays, na where the slot is na), n_after, cur_min, and diagnostics: commits,
    same_slot_new_occ (an occurrence followed directly by another occurrence of the same slot, e.g. across a data
    hole of whole days), empty_occ (occurrences without a valid value)."""
    xv = _f(x)
    sl = _f(slot)
    oc = np.asarray(occ, dtype=np.int64)
    en = np.asarray(engine, dtype=bool)
    N = len(xv)
    if stat not in ("mean", "median"):
        raise ValueError("stat must be 'mean' or 'median'")
    rings: Dict[int, collections.deque] = {}
    n_read = np.full(N, np.nan)
    s_read = np.full(N, np.nan)
    n_after = np.full(N, np.nan)
    cur_min = np.full(N, np.nan) if current_window else None
    last_used: Dict[int, int] = {}
    run_key: Optional[int] = None
    run_slot = -1
    run_sum = 0.0
    run_cnt = 0
    commits = 0
    same_slot_new_occ = 0
    empty_occ = 0
    xl = xv.tolist()
    sll = sl.tolist()
    ocl = oc.tolist()
    enl = en.tolist()
    for t in range(N):
        js = sll[t]
        valid = js == js
        if valid:
            j = int(js)
            ring = rings.get(j)
            if ring:
                n = len(ring)
                n_read[t] = n
                if stat == "mean":
                    s = 0.0
                    for v in ring:
                        s += v
                    s_read[t] = s / n
                else:
                    s_read[t] = float(np.median(np.fromiter(ring, dtype=np.float64, count=n)))
            else:
                n_read[t] = 0
            if enl[t]:
                k = ocl[t]
                if k != run_key:
                    if run_key is not None:
                        if run_cnt > 0:
                            r = rings.get(run_slot)
                            if r is None:
                                r = rings[run_slot] = collections.deque(maxlen=sessions)
                            r.append(run_sum / run_cnt)
                            commits += 1
                        else:
                            empty_occ += 1
                        if run_slot == j:
                            same_slot_new_occ += 1
                    run_key, run_slot, run_sum, run_cnt = k, j, 0.0, 0
                v = xl[t]
                if v == v:
                    run_sum += v
                    run_cnt += 1
            ring = rings.get(j)
            n_after[t] = len(ring) if ring else 0
            if cur_min is not None:
                last_used[j] = t
                m = current_cap
                for kk, lt in last_used.items():
                    if t - lt < current_window:
                        r = rings.get(kk)
                        m = min(m, len(r) if r else 0)
                cur_min[t] = m
    return {"n_read": n_read, "s_read": s_read, "n_after": n_after, "cur_min": cur_min, "commits": commits,
            "same_slot_new_occ": same_slot_new_occ, "empty_occ": empty_occ}


def slot_table_bars(x: Any, slot: Any, engine: Any, *, last: int = 20) -> Dict[str, Any]:
    """TRIAGE ONLY (params {"deseason": "bars"}): E4's `tod_deseason_atr` table form, one entry per BAR. On every bar
    t, before the update: n_read[t] = number of stored same-slot bars (capped at `last`), s_read[t] = their mean
    (the last `last` values of slot j(t), earlier bars of the current session included); then, on engine bars, x[t]
    is appended. Not ARCH: F-17 stores one mean per session (see the module docstring, difference 1)."""
    xv = _f(x)
    sl = _f(slot)
    en = np.asarray(engine, dtype=bool)
    N = len(xv)
    rings: Dict[int, collections.deque] = {}
    n_read = np.full(N, np.nan)
    s_read = np.full(N, np.nan)
    for t, (v, js, e) in enumerate(zip(xv.tolist(), sl.tolist(), en.tolist())):
        if js != js:
            continue
        j = int(js)
        ring = rings.get(j)
        if ring:
            n_read[t] = len(ring)
            s = 0.0
            for u in ring:
                s += u
            s_read[t] = s / len(ring)
        else:
            n_read[t] = 0
        if e and v == v:
            if ring is None:
                ring = rings[j] = collections.deque(maxlen=last)
            ring.append(v)
    return {"n_read": n_read, "s_read": s_read, "n_after": None, "cur_min": None, "commits": None,
            "same_slot_new_occ": None, "empty_occ": None}


def ds_ratio(tr: Any, n_read: Any, m_read: Any, min_sessions: int = 5, compare: str = "raw") -> np.ndarray:
    """F-17: ratio = TR / m if n_j >= min_sessions and m > 0, else 1.0; na where the slot is na."""
    t, n, m = _f(tr), _f(n_read), _f(m_read)
    use = (n >= min_sessions) & _cmp(m, ">", 0.0, compare)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(use, t / np.where(use, m, 1.0), 1.0)
    return np.where(np.isnan(n), np.nan, r)


def used_slot_min(n_read: Any, window: int = 500, cap: int = 5, engine: Optional[Any] = None) -> np.ndarray:
    """The N0 counter: min of min(slotN, cap) over the last `window` ENGINE bars (current included; fewer at the
    start), ARCH §6.3 / §20.2 R-32 "every one of the last 500 engine bars read a slot with >= 5 sessions". Bars
    without a slot are ignored. A non-engine bar holds the value of the last engine bar; na before the first engine
    bar. engine=None counts every chart bar instead (the pre-R-32 reading = ta.lowest(min(slotN, cap), window) with
    the minimum over the bars so far at the start; na if no slot in the window)."""
    n = np.minimum(_f(n_read), cap)
    if engine is None:
        return pd.Series(n).rolling(window, min_periods=1).min().to_numpy(dtype=np.float64)
    idx = np.flatnonzero(np.asarray(engine, dtype=bool) & ~np.isnan(n))
    out = np.full(len(n), np.nan)
    if len(idx):
        out[idx] = pd.Series(n[idx]).rolling(window, min_periods=1).min().to_numpy(dtype=np.float64)
        out = pd.Series(out).ffill().to_numpy(dtype=np.float64)
    return out


# =====================================================================================================================
# Hys-B (F-18), tercile (F-19), shock (F-20), Q_reg (F-43)
# =====================================================================================================================
def hys_classify(pi: Any, engine: Optional[Any] = None, *, lo_in: float, lo_out: float, hi_in: float, hi_out: float,
                 dwell: int) -> Tuple[np.ndarray, np.ndarray]:
    """MATH F-18 (E4 §6.1), stepped on engine bars only; pi na -> state and counter hold.
        if st undefined (first valid pi): st = C if pi <= lo_in; E if pi >= hi_in; else N; dw = 0
        elif dw < D: dw += 1 (no transition is evaluated)
        else N: pi <= lo_in -> C; pi >= hi_in -> E
             C: pi >= hi_in -> E; pi > lo_out -> N
             E: pi <= lo_in -> C; pi < hi_out -> N
             on a change dw = 0, else dw += 1
    Returns (state: int array, -1 undefined / 0 C / 1 N / 2 E; dwell: float array, na while undefined)."""
    p = _f(pi)
    N = len(p)
    en = np.ones(N, dtype=bool) if engine is None else np.asarray(engine, dtype=bool)
    st_out = np.full(N, -1, dtype=np.int64)
    dw_out = np.full(N, np.nan)
    st = -1
    dw = 0
    pl = p.tolist()
    enl = en.tolist()
    for i in range(N):
        v = pl[i]
        if enl[i] and v == v:
            if st == -1:
                st = COMPRESSED if v <= lo_in else (EXPANDED if v >= hi_in else NORMAL)
                dw = 0
            elif dw < dwell:
                dw += 1
            else:
                new = st
                if st == NORMAL:
                    if v <= lo_in:
                        new = COMPRESSED
                    elif v >= hi_in:
                        new = EXPANDED
                elif st == COMPRESSED:
                    if v >= hi_in:
                        new = EXPANDED
                    elif v > lo_out:
                        new = NORMAL
                else:
                    if v <= lo_in:
                        new = COMPRESSED
                    elif v < hi_out:
                        new = NORMAL
                if new != st:
                    st = new
                    dw = 0
                else:
                    dw += 1
        st_out[i] = st
        if st != -1:
            dw_out[i] = dw
    return st_out, dw_out


def tercile(psi: Any, cuts: Sequence[float] = (33.33, 66.67), compare: str = "raw") -> np.ndarray:
    """F-19: g = 0 if psi < 33.33, 1 if psi < 66.67, else 2; na while psi is na."""
    s = _f(psi)
    lo = _cmp(s, "<", cuts[0], compare)
    mid = _cmp(s, "<", cuts[1], compare)
    g = np.where(lo, 0.0, np.where(mid, 1.0, 2.0))
    return np.where(np.isnan(s), np.nan, g)


def shock_clock(tr: Any, atr14: Any, engine: Any, mult: float = 3.0, H: int = 60, compare: str = "raw"
                ) -> Dict[str, np.ndarray]:
    """F-20: shock = TR >= mult * A[1], na while A[1] is na or <= 0 (MATH §0.3: A <= 0 makes every ATR-unit quantity
    INVALID; without it a flat feed's A[1] = 0 flags TR >= 0 on every bar); shockAge = bar_index - last engine shock
    bar (na before the first); shockWin = shockAge < ceil(H/4) (0 before the first shock, na where shock is na)."""
    t = _f(tr)
    a1 = rc.shift(_f(atr14), 1)
    valid = _cmp(a1, ">", 0.0, compare)
    hit = _cmp(t, ">=", mult * a1, compare) & valid
    shock = np.where(valid, hit.astype(np.float64), np.nan)
    en = np.asarray(engine, dtype=bool)
    age = np.full(len(t), np.nan)
    last = -1
    for i in range(len(t)):
        if en[i] and hit[i]:
            last = i
        if last >= 0:
            age[i] = i - last
    k = math.ceil(H / 4)
    with np.errstate(invalid="ignore"):
        win = np.where(np.isnan(age), 0.0, (age < k).astype(np.float64))
    win = np.where(valid, win, np.nan)
    return {"shock": shock, "shockAge": age, "shockWin": win}


def tercile_age(g: Any) -> np.ndarray:
    """Bars since terc last changed: 0 on the first valid bar of a run (the first valid bar, a change, or the first
    bar after an na) and +1 per bar while it stays; na while terc is na (DESIGN-SILENT start rule, see the card)."""
    gv = _f(g)
    out = np.full(len(gv), np.nan)
    prev = math.nan
    age = 0
    for i, v in enumerate(gv.tolist()):
        if v != v:
            prev = math.nan
            continue
        age = age + 1 if v == prev else 0
        out[i] = age
        prev = v
    return out


def q_reg(g_age: Any, H: int = 60) -> np.ndarray:
    """F-43: Q_reg = 1 if the tercile has been unchanged for >= ceil(H/6) bars, else 0.8 (0.8 while INSUFFICIENT)."""
    a = _f(g_age)
    k = math.ceil(H / 6)
    with np.errstate(invalid="ignore"):
        return np.where(a >= k, 1.0, 0.8)


# =====================================================================================================================
# M10 volume trust (F-22, E10 G1) and RVOL
# =====================================================================================================================
def w_feed(type_: str, volumetype: str = "base") -> float:
    """MATH F-22 (E10 G1 as corrected by E10 R10): type "futures" 1.0 (tested first); else volumetype "tick" or type
    "forex" 0.4; else type "index", "economic" or "fundamental" 0; else 0.6 (crypto, stock, fund, dr, spot,
    commodity, swap, spread, option and every unknown type). No "cfd" test: the v6 syminfo.type list has none."""
    t = str(type_ or "").lower()
    if t == "futures":
        return 1.0
    if str(volumetype or "").lower() == "tick" or t == "forex":
        return 0.4
    if t in ("index", "economic", "fundamental"):
        return 0.0
    return 0.6


def volume_trust(volume: Any, type_: str, volumetype: str = "base", compare: str = "raw", rule: str = "r34"
                 ) -> Dict[str, np.ndarray]:
    """F-22 wV per bar (E10 G1 sketch). noVol = math.sum(nz(volume), 50) == 0; constV = ta.stdev(nz(volume), 100)
    == 0 (docs pine_stdev: every |x - mean| <= 1e-10) or 20 identical consecutive values (same := volume ==
    volume[1] ? same + 1 : 0; same >= 19); zeroShr = math.sum(nz(volume) == 0 ? 1 : 0, 100) / 100;
    wV = noVol or constV ? 0 : wFeed * (zeroShr > 0.10 ? 0.5 : 1).
    rule "r34" (ARCH §20.2 R-34, REGISTRY VLM-01, MATH F-22): wV = 0 (INSUFFICIENT) on bars < 99, before both the
    50- and 100-bar windows are full, and on any bar whose volume is na; the windows use nz(volume).
    rule "windows" (pre-R-34): no such rule; the windowed tests are na (false) before their window is complete, so
    wV = wFeed there, and an na-volume bar keeps the windowed value."""
    if rule not in ("r34", "windows"):
        raise ValueError("rule must be 'r34' or 'windows'")
    v = _f(volume)
    N = len(v)
    nzv = np.where(np.isnan(v), 0.0, v)
    wf = w_feed(type_, volumetype)
    s50 = _windowed_sum(nzv, 50)
    no_vol = _cmp(s50, "==", 0.0, compare)
    stdev0 = np.zeros(N, dtype=bool)
    if N >= 100:
        win = np.lib.stride_tricks.sliding_window_view(nzv, 100)
        mean = win.sum(axis=1) / 100.0
        stdev0[99:] = (np.abs(win - mean[:, None]) <= 1e-10).all(axis=1)
    same = np.zeros(N, dtype=np.int64)
    eq = _cmp(v, "==", rc.shift(v, 1), compare)
    for i in range(1, N):
        same[i] = same[i - 1] + 1 if eq[i] else 0
    const_v = stdev0 | (same >= 19)
    zs = _windowed_sum((nzv == 0).astype(np.float64), 100) / 100.0
    heavy = _cmp(zs, ">", 0.10, compare)
    wv = np.where(no_vol | const_v, 0.0, wf * np.where(heavy, 0.5, 1.0))
    if rule == "r34":
        wv = np.where((np.arange(N) < 99) | np.isnan(v), 0.0, wv)
    return {"wFeed": np.full(N, wf), "wV": wv, "noVol": no_vol, "constV": const_v, "zeroShr": zs}


def rvol_from_table(volume: Any, n_read: Any, med_read: Any, min_sessions: int = 10, thin_cut: float = 0.3,
                    compare: str = "raw") -> Tuple[np.ndarray, np.ndarray]:
    """F-22: RVOL = volume / same-slot median over the last 20 sessions (>= 10 required, median > 0), else na;
    THIN = RVOL <= 0.3 as 1/0, na while RVOL is na."""
    v, n, m = _f(volume), _f(n_read), _f(med_read)
    use = (n >= min_sessions) & _cmp(m, ">", 0.0, compare)
    with np.errstate(invalid="ignore", divide="ignore"):
        rv = np.where(use, v / np.where(use, m, 1.0), np.nan)
    thin = np.where(np.isnan(rv), np.nan, _cmp(rv, "<=", thin_cut, compare).astype(np.float64))
    return rv, thin


def symbol_meta(symbol: Optional[str], params: Mapping[str, Any]) -> Dict[str, Any]:
    """syminfo.type, syminfo.volumetype and the S6 template of a run_pinets.mjs preset (or the params overrides)."""
    info: Dict[str, Any] = {}
    if symbol:
        try:
            info = s6.symbol_info(symbol)
        except KeyError:
            info = {}
    type_ = params.get("type") or info.get("type") or "futures"
    vtype = params.get("volumetype") or HARNESS_VOLUMETYPE.get(str(symbol or "").upper(), "base")
    tinfo = dict(info)
    tinfo["type"] = type_
    template = s6.template_for(tinfo)
    return {"symbol": symbol, "type": type_, "volumetype": vtype, "template": template,
            "tz": s6.TEMPLATES[template].tz if template else None}


# =====================================================================================================================
# The whole module
# =====================================================================================================================
def compute(df: pd.DataFrame, tf_min: int, symbol: Optional[str] = None, params: Optional[Mapping[str, Any]] = None
            ) -> pd.DataFrame:
    """All S9 columns (COLUMNS) for the bars of `df` (refcommon.load output; row i = bar_index i).
    df.attrs["s9"] receives the run constants and table diagnostics."""
    p = _params(params)
    cmpm = p["compare"]
    sm = symbol_meta(symbol, p)
    H = int(p["H"]) if p["H"] else s6.default_horizon(tf_min)
    t = df["time"].to_numpy(dtype=np.int64)
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    vol = df["volume"].to_numpy(dtype=np.float64)
    N = len(t)

    tr = rc.tr(h, l, c, handle_na=True)
    a14 = rc.atr(h, l, c, int(p["atr_len"]))
    ok = data_ok(o, h, l, c, t, a14, cmpm)
    engine_tab = ok if p["table_from"] == "dataOK" else np.ones(N, dtype=bool)

    pct_raw = rc.percentrank(a14, int(p["pct_len"]), na_rule=p["pct_na_rule"], round9_compare=(cmpm == "tv9"))
    smin = slot_minutes(tf_min)
    use_ds = smin is not None and sm["template"] is not None
    W = int(p["warm_window"])
    if use_ds:
        slot, occ = slot_keys(t, tf_min, sm["template"], p["occurrence"])
        if p["deseason"] == "bars":
            if p["warm_rule"] == "current":
                raise ValueError("warm_rule 'current' needs deseason 'sessions'")
            trt = slot_table_bars(tr, slot, engine_tab, last=int(p["slot_sessions"]))
        else:
            trt = slot_table(tr, slot, occ, engine_tab, sessions=int(p["slot_sessions"]), stat="mean",
                             current_window=W if p["warm_rule"] == "current" else None,
                             current_cap=int(p["slot_min_sessions"]))
        n_read, m_read = trt["n_read"], trt["s_read"]
        ratio = ds_ratio(tr, n_read, m_read, int(p["slot_min_sessions"]), cmpm)
        ds_x = rc.rma(ratio, int(p["rma_len"]))
        pct_ds = rc.percentrank(ds_x, int(p["pct_len"]), na_rule=p["pct_na_rule"], round9_compare=(cmpm == "tv9"))
        pi = pct_ds
        smn = used_slot_min(n_read, W, int(p["slot_min_sessions"]),
                            engine=ok if p["warm_bars"] == "engine" else None)
        if p["warm_rule"] == "used":
            cond = smn >= int(p["slot_min_sessions"])
        else:
            cond = trt["cur_min"] >= int(p["slot_min_sessions"])
        warm_now = (~np.isnan(pi)) & cond
        vt = slot_table(vol, slot, occ, engine_tab, sessions=int(p["rvol_sessions"]), stat="median")
        rvol, thin = rvol_from_table(vol, vt["n_read"], vt["s_read"], int(p["rvol_min_sessions"]),
                                     float(p["thin_cut"]), cmpm)
        diag = {"tr_table": {k: trt[k] for k in ("commits", "same_slot_new_occ", "empty_occ")},
                "vol_table": {k: vt[k] for k in ("commits", "same_slot_new_occ", "empty_occ")}}
    else:
        slot = np.full(N, np.nan)
        n_read = m_read = ratio = ds_x = pct_ds = smn = np.full(N, np.nan)
        pi = pct_raw
        warm_now = ~np.isnan(pi)
        vt = {"n_read": np.full(N, np.nan), "s_read": np.full(N, np.nan)}
        rvol = thin = np.full(N, np.nan)
        diag = {}
    warm = np.maximum.accumulate(warm_now) if (p["warm_latch"] and N) else warm_now.copy()

    hp = HYS_SETS[p["hys"]]
    pi_in = np.where(warm, pi, np.nan) if p["hys_input"] == "masked" else pi
    hys, hdw = hys_classify(pi_in, ok, **hp)
    hys_raw, _ = hys_classify(pi, ok, **hp)
    vstate = np.where(warm, hys, WARMUP)
    prev = np.r_[WARMUP, vstate[:-1]] if N else vstate
    chg = ((vstate != prev) & (vstate >= 0) & (prev >= 0)).astype(np.float64)

    with np.errstate(invalid="ignore", divide="ignore"):
        ac = np.where(_cmp(c, ">", 0.0, cmpm) & _cmp(a14, ">", 0.0, cmpm), a14 / c, np.nan)
    psi = rc.percentrank(ac, int(p["pct_len"]), na_rule=p["pct_na_rule"], round9_compare=(cmpm == "tv9"))
    g = tercile(psi, p["terc_cuts"], cmpm)
    g_age = tercile_age(g)
    qr = q_reg(g_age, H)
    sh = shock_clock(tr, a14, ok, float(p["shock_mult"]), H, cmpm)
    vtst = volume_trust(vol, sm["type"], sm["volumetype"], cmpm, p["wv_rule"])

    out = pd.DataFrame({
        "time": t, "tr": tr, "atr14": a14, "dataOK": ok.astype(np.float64), "slotIdx": slot, "slotN": n_read,
        "slotM": m_read, "dsRatio": ratio, "dsX": ds_x, "pctDs": pct_ds, "pctRaw": pct_raw, "pi": pi,
        "volSlotMin": smn, "volWarmNow": warm_now.astype(np.float64), "volWarm": warm.astype(np.float64),
        "hysState": hys.astype(np.float64), "hysDwell": hdw, "hysRaw": hys_raw.astype(np.float64),
        "vState": vstate.astype(np.float64), "regimeChg": chg, "psi": psi, "terc": g, "gAge": g_age, "qReg": qr,
        "shock": sh["shock"], "shockAge": sh["shockAge"], "shockWin": sh["shockWin"], "volume": vol,
        "wFeed": vtst["wFeed"], "wV": vtst["wV"], "volSlotN": vt["n_read"], "volSlotMed": vt["s_read"],
        "rvol": rvol, "thinFlag": thin,
    }, columns=COLUMNS)
    out.attrs["s9"] = {"params": p, "symbol_meta": sm, "H": H, "tf_min": int(tf_min), "slot_minutes": smin,
                       "deseasonalised": bool(use_ds), "tables": diag}
    return out


# =====================================================================================================================
# Summary, research agreement, start-point prediction
# =====================================================================================================================
def _first(mask: np.ndarray) -> Optional[int]:
    idx = np.flatnonzero(mask)
    return int(idx[0]) if len(idx) else None


def _q(x: np.ndarray) -> Dict[str, Any]:
    v = x[np.isfinite(x)]
    if not len(v):
        return {"n": 0}
    return {"n": int(len(v)), "min": float(v.min()), "p05": float(np.quantile(v, 0.05)),
            "median": float(np.median(v)), "mean": float(v.mean()), "p95": float(np.quantile(v, 0.95)),
            "max": float(v.max())}


def run_stats(state: np.ndarray, start: int = 0) -> Dict[str, Any]:
    """Switch and run statistics of a state series from bar `start` (states >= 0 only)."""
    s = np.asarray(state)[start:]
    s = s[s >= 0]
    if not len(s):
        return {"bars": 0}
    sw = int((s[1:] != s[:-1]).sum())
    edges = np.flatnonzero(s[1:] != s[:-1]) + 1
    runs = np.diff(np.r_[0, edges, len(s)])
    completed = runs[1:-1] if len(runs) > 2 else np.array([], dtype=np.int64)
    share = {STATE_NAME[k]: round(float((s == k).mean()), 4) for k in (COMPRESSED, NORMAL, EXPANDED)}
    res = {"bars": int(len(s)), "switches": sw, "switches_per_1000": round(1000.0 * sw / len(s), 2), "share": share}
    if len(completed):
        res.update({"completed_runs": int(len(completed)), "mean_run": round(float(completed.mean()), 2),
                    "median_run": float(np.median(completed)), "min_run": int(completed.min())})
    return res


def summarize(df: pd.DataFrame, out: pd.DataFrame) -> Dict[str, Any]:
    info = out.attrs.get("s9", {})
    p = info.get("params", PARAMS)
    N = len(out)
    vs = out["vState"].to_numpy()
    warm_bar = _first(out["volWarm"].to_numpy() > 0)
    res: Dict[str, Any] = {
        "reference": REFERENCE, "rows": N, "input": df.attrs.get("input"), "symbol_meta": info.get("symbol_meta"),
        "H": info.get("H"), "tf_min": info.get("tf_min"), "slot_minutes": info.get("slot_minutes"),
        "deseasonalised": info.get("deseasonalised"), "params": p, "tables": info.get("tables"),
        "first_valid_bar": {k: _first(~np.isnan(out[k].to_numpy())) for k in
                            ("atr14", "dsX", "pctDs", "pctRaw", "psi", "terc", "shock", "rvol")},
        "first_dataOK_bar": _first(out["dataOK"].to_numpy() > 0),
        "warm_bar": warm_bar,
        "warm_bar_unlatched_first": _first(out["volWarmNow"].to_numpy() > 0),
        "warm_unlatched_false_after_warm": int(((out["volWarmNow"].to_numpy() == 0) &
                                                (out["volWarm"].to_numpy() > 0)).sum()),
    }
    if info.get("deseasonalised"):
        sn = out["slotN"].to_numpy()
        res["slots"] = {
            "distinct_slots": int(np.unique(out["slotIdx"].dropna()).size),
            "imputed_ratio_bars_cold": int((sn < p["slot_min_sessions"]).sum()),
            "imputed_ratio_bars_zero_mean": int(((sn >= p["slot_min_sessions"]) &
                                                 ~(out["slotM"].to_numpy() > 0)).sum()),
            "last_cold_bar": (int(np.flatnonzero(sn < p["slot_min_sessions"])[-1])
                              if (sn < p["slot_min_sessions"]).any() else None),
            "volSlotMin_at_bar_513": (float(out["volSlotMin"].iat[513]) if N > 513 else None),
        }
        res["dsX"] = _q(out["dsX"].to_numpy())
        res["dsRatio"] = _q(out["dsRatio"].to_numpy())
    s0 = warm_bar if warm_bar is not None else N
    res["vState"] = run_stats(vs, s0)
    res["hysRaw_from_513"] = run_stats(out["hysRaw"].to_numpy(), min(513, N))
    hs = out["hysState"].to_numpy()
    hr = out["hysRaw"].to_numpy()
    diff = np.flatnonzero((hs != hr) & (np.arange(N) >= s0))
    res["hysState_vs_hysRaw_after_warm"] = {"mismatches": int(len(diff)),
                                            "last_mismatch_bar": int(diff[-1]) if len(diff) else None}
    g = out["terc"].to_numpy()
    gv = g[np.isfinite(g)]
    res["terc"] = {"share": {str(k): round(float((gv == k).mean()), 4) for k in (0, 1, 2)} if len(gv) else {},
                   "changes": int((np.diff(gv) != 0).sum()) if len(gv) > 1 else 0,
                   "qReg_1_share_from_513": round(float((out["qReg"].to_numpy()[513:] == 1.0).mean()), 4)
                   if N > 513 else None}
    sh = out["shock"].to_numpy()
    res["shock"] = {"count": int(np.nansum(sh)), "per_1000": round(1000.0 * np.nansum(sh) / max(1, N), 2),
                    "first_shock_bar": _first(sh == 1),
                    "shockWin_share": round(float(np.nanmean(out["shockWin"].to_numpy())), 4)}
    wv = out["wV"].to_numpy()
    res["volume"] = {"wFeed": float(out["wFeed"].iat[0]) if N else None,
                     "wV_values": {str(k): int((wv == k).sum()) for k in np.unique(wv)},
                     "zero_volume_bars": int((out["volume"].to_numpy() == 0).sum()),
                     "rvol": _q(out["rvol"].to_numpy()),
                     "thin_share": (round(float(np.nanmean(out["thinFlag"].to_numpy())), 4)
                                    if np.isfinite(out["thinFlag"].to_numpy()).any() else None)}
    return res


def warm_variants(df: pd.DataFrame, tf_min: int, symbol: Optional[str] = None,
                  params: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """The warm bar (latched) under the three readings of the WARMUP rule (module docstring, difference 6), plus the
    bars an UNLATCHED rule would show WARMUP again after the first warm bar (a rarely used slot re-imputes)."""
    res: Dict[str, Any] = {}
    for name, extra in (("arch_used_500", {}), ("math_b2_used_514", {"warm_window": 514}),
                        ("current_counts_500", {"warm_rule": "current"})):
        o = compute(df, tf_min, symbol, dict(params or {}, **extra))
        wn = o["volWarmNow"].to_numpy() > 0
        w = o["volWarm"].to_numpy() > 0
        res[name] = {"warm_bar": _first(w), "unlatched_warmup_bars_after_first_warm": int((w & ~wn).sum())}
    return res


def _import_research(path: str, name: str):
    if path not in sys.path:
        sys.path.insert(0, path)
    return __import__(name)


def research_agreement(df: pd.DataFrame, out: pd.DataFrame, tf_min: int, symbol: Optional[str] = None,
                       params: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Agreement of this reference with the research code on the SAME bars (the S9 card's parity targets):
    E4 e4lib.tod_deseason_atr / pct_rank / classify and E1's tercile lines. Research code is imported here only."""
    e4 = _import_research(E4_DIR, "e4lib")
    p = _params(params)
    info = out.attrs.get("s9", {})
    sm = info.get("symbol_meta") or symbol_meta(symbol, p)
    N = len(out)
    res: Dict[str, Any] = {"e4lib": os.path.join(E4_DIR, "e4lib.py"),
                           "e4lib_sha256": rc.sha256_file(os.path.join(E4_DIR, "e4lib.py"))}
    H_, L_, C_ = (df[k].to_numpy(dtype=np.float64) for k in ("high", "low", "close"))
    hp = HYS_SETS[p["hys"]]
    e4kw = {"lo_in": hp["lo_in"], "lo_out": hp["lo_out"], "hi_in": hp["hi_in"], "hi_out": hp["hi_out"],
            "dwell": int(hp["dwell"]), "raw": False}

    def _agree(x: np.ndarray, y: np.ndarray, start: int, tol: float = 1e-9) -> Dict[str, Any]:
        x = np.asarray(x, dtype=np.float64)[start:]
        y = np.asarray(y, dtype=np.float64)[start:]
        both_na = np.isnan(x) & np.isnan(y)
        with np.errstate(invalid="ignore"):
            close = np.abs(x - y) <= tol * np.maximum(1.0, np.abs(y))
        bad = ~(both_na | close)
        idx = np.flatnonzero(bad) + start
        with np.errstate(invalid="ignore"):
            rel = np.abs(x - y) / np.maximum(1.0, np.abs(y))
        return {"from_bar": start, "compared": int(len(x)), "mismatches": int(bad.sum()),
                "first_mismatch_bar": int(idx[0]) if len(idx) else None,
                "last_mismatch_bar": int(idx[-1]) if len(idx) else None,
                "max_rel_err": float(np.nanmax(rel)) if np.isfinite(rel).any() else None}

    # --- pct_ds vs E4 tod_deseason_atr (<= 1h only)
    if info.get("deseasonalised"):
        loc = pd.to_datetime(df["time"].to_numpy(dtype=np.int64), unit="ms", utc=True).tz_convert(sm["tz"])
        a = {"H": H_, "L": L_, "C": C_, "hour": loc.hour.to_numpy(), "minute": loc.minute.to_numpy()}
        mins = info["slot_minutes"]
        x_e4 = e4.tod_deseason_atr(a, mins)
        p_e4 = e4.pct_rank(x_e4)
        res["tod_deseason"] = {"mins": mins, "tz": sm["tz"]}
        res["dsX_vs_e4"] = _agree(out["dsX"].to_numpy(), x_e4, 13)
        res["pctDs_vs_e4"] = _agree(out["pctDs"].to_numpy(), p_e4, 513)
        alt = compute(df, tf_min, symbol, dict(params or {}, table_from="all"))
        res["table_from_all"] = {"dsX_vs_e4": _agree(alt["dsX"].to_numpy(), x_e4, 13),
                                 "pctDs_vs_e4": _agree(alt["pctDs"].to_numpy(), p_e4, 513)}
        # triage check of the slot index / time zone: E4's per-bar table form, filled from bar 0, must equal E4
        e4f = compute(df, tf_min, symbol, dict(params or {}, table_from="all", deseason="bars"))
        res["e4_form_bars_from_bar0"] = {"dsX_vs_e4": _agree(e4f["dsX"].to_numpy(), x_e4, 13),
                                         "pctDs_vs_e4": _agree(e4f["pctDs"].to_numpy(), p_e4, 513)}
        # Hys-B on E4's own percentile vs this reference's vState after warm-up
        st_e4 = e4.classify(p_e4, **e4kw)
        warm = out["volWarm"].to_numpy() > 0
        vs = out["vState"].to_numpy()
        mm = np.flatnonzero(warm & (vs != st_e4))
        res["vState_vs_classify_of_e4_pct_after_warm"] = {
            "compared": int(warm.sum()), "mismatches": int(len(mm)),
            "share": round(float(len(mm) / max(1, warm.sum())), 4),
            "last_mismatch_bar": int(mm[-1]) if len(mm) else None}
    # --- the machine is e4lib.classify (same input, every bar)
    pi = out["pi"].to_numpy()
    warm = out["volWarm"].to_numpy() > 0
    pi_m = np.where(warm, pi, np.nan) if p["hys_input"] == "masked" else pi
    c_m = e4.classify(pi_m, **e4kw)
    c_r = e4.classify(pi, **e4kw)
    hs, hr, vs = (out[k].to_numpy().astype(np.int64) for k in ("hysState", "hysRaw", "vState"))
    res["hysState_vs_classify_same_input"] = {"compared": N, "mismatches": int((hs != c_m).sum())}
    res["hysRaw_vs_classify_pi"] = {"compared": N, "mismatches": int((hr != c_r).sum())}
    after = warm
    res["vState_vs_classify_same_input_after_warm"] = {"compared": int(after.sum()),
                                                       "mismatches": int(((vs != c_m) & after).sum())}
    dif = np.flatnonzero(after & (vs != c_r))
    res["vState_vs_classify_pi_from_513_after_warm"] = {"compared": int(after.sum()), "mismatches": int(len(dif)),
                                                        "last_mismatch_bar": int(dif[-1]) if len(dif) else None}
    # --- tercile vs E1's code
    try:
        e1 = _import_research(E1_DIR, "e1_run")
        atr_e1 = e1.atr_wilder(H_, L_, C_)
        r = pd.Series(atr_e1 / C_).rolling(500).rank(pct=True).values
        vt = np.where(np.isnan(r), -1, np.where(r < 1 / 3, 0, np.where(r < 2 / 3, 1, 2))).astype(np.int64)
        g = out["terc"].to_numpy()
        both = np.isfinite(g) & (vt >= 0)
        mism = np.flatnonzero(both & (g != vt))
        r2 = pd.Series(out["atr14"].to_numpy() / C_).rolling(500).rank(pct=True).values
        vt2 = np.where(np.isnan(r2), -1, np.where(r2 < 1 / 3, 0, np.where(r2 < 2 / 3, 1, 2))).astype(np.int64)
        both2 = np.isfinite(g) & (vt2 >= 0)
        res["terc_vs_e1"] = {
            "e1_run_sha256": rc.sha256_file(os.path.join(E1_DIR, "e1_run.py")),
            "compared": int(both.sum()), "mismatches": int(len(mism)),
            "agreement": round(1.0 - len(mism) / max(1, both.sum()), 5),
            "first_e1_valid_bar": _first(vt >= 0), "first_terc_valid_bar": _first(np.isfinite(g)),
            "mismatches_rank_rule_only": int((both2 & (g != vt2)).sum()),
            "atr_e1_vs_pine_max_rel_from_513": float(np.nanmax(np.abs(atr_e1[513:] - out["atr14"].to_numpy()[513:]) /
                                                                out["atr14"].to_numpy()[513:])) if N > 513 else None,
            "example_mismatch_bars": [int(i) for i in mism[:5]],
        }
    except Exception as e:  # pragma: no cover - research tree missing
        res["terc_vs_e1"] = {"error": repr(e)}
    # --- wV vs the E10 G1 table (feed class by syminfo.type)
    res["wFeed_vs_E10_G1"] = {"type": sm["type"], "volumetype": sm["volumetype"], "wFeed": w_feed(sm["type"],
                              sm["volumetype"]), "table": {"futures": 1.0, "forex or volumetype tick": 0.4,
                                                           "index/economic/fundamental": 0.0,
                                                           "every other type (crypto, stock, ...)": 0.6}}
    return res


def _start_point_stats(a: np.ndarray, b: np.ndarray, tail: int, H: int, tol: Optional[float] = None
                       ) -> Dict[str, Any]:
    """One signal of the T5 start-point test (repaint_test.mjs --mode start): a = the full run on the later run's
    bars, b = the later run. Equality as the harness's same(): na equals na; numbers within
    tol * max(1, |a|, |b|) (exact when tol is None)."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    both_na = np.isnan(a) & np.isnan(b)
    with np.errstate(invalid="ignore"):
        if tol is None:
            eq = a == b
        else:
            eq = np.abs(a - b) <= tol * np.maximum(1.0, np.maximum(np.abs(a), np.abs(b)))
    dis = np.flatnonzero(~(both_na | eq))
    lo = max(0, len(b) - tail)
    dis_tail = dis[dis >= lo]
    agree = round(1.0 - len(dis_tail) / max(1, len(b) - lo), 4)
    btc = int(dis[-1]) + 1 if len(dis) else 0
    if len(dis):
        brk = np.flatnonzero(np.diff(dis) > 1)
        starts = np.r_[dis[0], dis[brk + 1]]
        ends = np.r_[dis[brk], dis[-1]]
        ep = (ends - starts + 1).astype(np.int64)
    else:
        ep = np.array([], dtype=np.int64)
    return {"agreement_last_tail": agree,
            "disagreements_last_tail": int(len(dis_tail)),
            "disagreements_total": int(len(dis)),
            "agreement_all_pct": round(100.0 * (1.0 - len(dis) / max(1, len(b))), 4),
            "last_disagreement_run_bar": int(dis[-1]) if len(dis) else None,
            "last_disagreement_bars_before_end": int(len(b) - 1 - dis[-1]) if len(dis) else None,
            "bars_to_converge": btc,
            "episodes": int(len(ep)), "longest_episode": int(ep.max()) if len(ep) else 0,
            "pass_gate": bool(agree >= 0.98),
            "pass_strict": bool(agree >= 0.98 and btc <= 2 * H),
            "pass_episode_reading": bool(agree >= 0.98 and (ep <= 2 * H).all())}


def start_point_report(src: Any, tf_min: int, symbol: Optional[str], skips: Sequence[int] = (250, 1000),
                       tail: int = 1000, params: Optional[Mapping[str, Any]] = None,
                       full: Optional[pd.DataFrame] = None, bars: Optional[int] = None) -> Dict[str, Any]:
    """Predict the milestone T5 start-point test on vState and on pi (the `Vol percentile` plot) (OFFLINE_TOOLCHAIN
    T5: the same file loaded from a later first bar; repaint_test.mjs --mode start --skips .. --tail 1000
    --min-agree 0.98 --converge-within 2H). ARCH §20.2 R-31: both are declared history-dependent (the warm-up
    latch, the 20-session slot rings and the Hys-B memory) and are GATED on the tail agreement only (>= 98% over the
    last `tail` bars: pass_gate); bars_to_converge (last disagreeing bar + 1 - skip, full-run numbering) and the
    episodes are reported, with the strict reading's verdict against 2*H (pass_strict) and the episode reading
    (pass_episode_reading) beside it, not deciding.
    Per skip, the vState fields sit at the top level of the run (as before R-31) and the pi fields under "pi"
    (numbers equal within 1e-9 * max(1, |a|, |b|), the harness's default --tol); disagreements_in_run_warmup
    counts the vState disagreements that are the later run's own WARMUP."""
    if full is None:
        full = compute(rc.load(src, bars=bars), tf_min, symbol, params)
    N = len(full)
    H = int(full.attrs.get("s9", {}).get("H") or s6.default_horizon(tf_min))
    res: Dict[str, Any] = {"tail": tail, "H": H, "converge_within": 2 * H, "min_agree": 0.98,
                           "gate": "tail agreement >= 0.98 only (ARCH §20.2 R-31: history-dependent)",
                           "signals": {"vState": "vState [L2]", "pi": "Vol percentile [L2]"}, "runs": []}
    t_full = full["time"].to_numpy()
    for k in skips:
        if k >= N:
            continue
        o = compute(rc.load(src, bars=bars, skip=k), tf_min, symbol, params)
        # align by time
        pos = np.searchsorted(t_full, o["time"].to_numpy())
        a = full["vState"].to_numpy()[pos]
        b = o["vState"].to_numpy()
        run: Dict[str, Any] = {"skip": int(k), "bars": int(len(b)),
                               "warm_bar_in_run": _first(o["volWarm"].to_numpy() > 0)}
        run.update(_start_point_stats(a, b, tail, H))
        run["disagreements_in_run_warmup"] = int(((b == WARMUP) & (a != WARMUP)).sum())
        run["pi"] = _start_point_stats(full["pi"].to_numpy()[pos], o["pi"].to_numpy(), tail, H, tol=1e-9)
        res["runs"].append(run)
    return res


def classify_check(pinets: Any, pi_title: str = "pctDs [L2]", state_title: str = "vState [L2]",
                   hys: str = "B") -> Dict[str, Any]:
    """The S9 card's "Hys-B states equal e4lib.classify with 0 mismatches after warm-up" on a PineTS run, using
    only the run's own plots: c = e4lib.classify(pi where vState >= 0 else na) (E4 §6.1, raw=False) must equal
    vState on every bar with vState >= 0. pinets: a run_pinets.mjs --out path or its parsed dict."""
    e4 = _import_research(E4_DIR, "e4lib")
    P = pinets
    if isinstance(pinets, str):
        with open(pinets) as f:
            P = json.load(f)
    plots = P.get("plots", {})
    for t in (pi_title, state_title):
        if t not in plots:
            raise KeyError(f"plot {t!r} not in the PineTS output (plots: {sorted(plots)[:40]})")
    pi = np.array([math.nan if v is None else float(v) for v in plots[pi_title]])
    vs = np.array([math.nan if v is None else float(v) for v in plots[state_title]])
    warm = vs >= 0
    hp = HYS_SETS[hys]
    c = e4.classify(np.where(warm, pi, np.nan), hp["lo_in"], hp["lo_out"], hp["hi_in"], hp["hi_out"],
                    int(hp["dwell"]), False)
    bad = np.flatnonzero(warm & (c != vs))
    times = P.get("times") or []
    first = _first(warm)
    return {"pinets": pinets if isinstance(pinets, str) else None, "pi_title": pi_title, "state_title": state_title,
            "hys": hys, "bars": int(len(vs)), "warm_bar": first,
            "warm_time": (int(times[first]) if first is not None and first < len(times) else None),
            "compared": int(warm.sum()), "mismatches": int(len(bad)),
            "first_mismatch_bar": int(bad[0]) if len(bad) else None,
            "examples": [{"bar": int(i), "pi": float(pi[i]), "vState": float(vs[i]), "classify": int(c[i])}
                         for i in bad[:10]],
            "states_seen": sorted({int(v) for v in vs[np.isfinite(vs)]})}


def classify_check_main(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s9_vol.py classify-check",
                                 description="e4lib.classify on the Pine's own pi equals its vState after warm-up")
    ap.add_argument("--pinets", required=True, help="run_pinets.mjs --out JSON")
    ap.add_argument("--pi-title", default="pctDs [L2]", help="plot title of pi (pct_ds on <= 1h, pct_raw above)")
    ap.add_argument("--state-title", default="vState [L2]", help="plot title of vState (-1 WARMUP, 0 C, 1 N, 2 E)")
    ap.add_argument("--hys", default="B", choices=sorted(HYS_SETS))
    ap.add_argument("--report", default=None, help="also write a Markdown report")
    a = ap.parse_args(list(argv))
    try:
        r = classify_check(a.pinets, a.pi_title, a.state_title, a.hys)
    except (KeyError, OSError, ValueError) as e:
        print(f"classify-check: CANNOT CHECK: {e}", file=sys.stderr)
        return 2
    if r["compared"] == 0:
        print("classify-check: CANNOT CHECK: vState never leaves WARMUP (-1) in this run", file=sys.stderr)
        return 2
    verdict = "MATCH" if r["mismatches"] == 0 else "MISMATCH"
    txt = (f"classify-check {a.pinets}: '{a.state_title}' vs e4lib.classify('{a.pi_title}' masked to the warm bars), "
           f"Hys-{a.hys}: warm bar {r['warm_bar']}, {r['compared']} bars compared, {r['mismatches']} mismatches; "
           f"states seen {r['states_seen']}. VERDICT: {verdict}")
    print(txt)
    for ex in r["examples"]:
        print(f"  bar {ex['bar']}: pi {ex['pi']} vState {ex['vState']} classify {ex['classify']}")
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w") as f:
            f.write("# S9 Hys-B parity (classify-check)\n\n" + txt + "\n\n```json\n" +
                    json.dumps(rc._jsonable(r), indent=2) + "\n```\n")
    return 0 if r["mismatches"] == 0 else 1


# =====================================================================================================================
# CLI
# =====================================================================================================================
def _id_parts(src: str) -> Optional[Tuple[str, str]]:
    sym, tf = s6.infer_symbol_tf(src)
    return (sym, tf) if sym else None


def _tf_label(tf_min: int) -> str:
    if tf_min % 1440 == 0:
        return f"{tf_min // 1440}D"
    if tf_min % 60 == 0:
        return f"{tf_min // 60}h"
    return f"{tf_min}m"


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "classify-check":
        return classify_check_main(args[1:])
    ap = argparse.ArgumentParser(description="S9 reference: pct_ds/pct_raw, Hys-B vState, tercile, shock clock, Q_reg,"
                                             " wV, RVOL/THIN (M09/M16/M10), Pine-exact.")
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="chart TF as run_pinets.mjs --tf (60, 5, 1h, 5m); default from id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, BTC, ...); default from id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (triage only)")
    ap.add_argument("--out", default=None, help="output .csv.gz (default out/ref_s9_vol_<SYM>_<TF>[_b..][_s..])")
    ap.add_argument("--agreement", action="store_true", help="add the E4/E1/E10 research-code agreement")
    ap.add_argument("--start-points", default=None, help="comma list of skips for the T5 prediction, e.g. 250,1000")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(args)

    parts = _id_parts(a.data)
    tf_min = s6.tf_minutes(a.tf) if a.tf is not None else (parts[1] if parts else None)
    if tf_min is None:
        ap.error("--tf is required when --data is not a data-lab id")
    symbol = a.symbol.upper() if a.symbol else (parts[0].upper() if parts and parts[0].upper() in
                                                s6.SYMBOL_PRESETS else None)
    params = None
    if a.params:
        params = json.loads(open(a.params).read() if os.path.isfile(a.params) else a.params)
    p = _params(params)
    df = rc.load(a.data, bars=a.bars, skip=a.skip)
    out = compute(df, tf_min, symbol, params)
    if a.out is None:
        sym = (symbol or (parts[0] if parts else os.path.basename(a.data).split(".")[0])).replace("/", "_")
        tag = f"{REFERENCE}_{sym}_{_tf_label(tf_min)}" + (f"_b{a.bars}" if a.bars else "") + \
              (f"_s{a.skip}" if a.skip else "")
        a.out = os.path.join(HERE, "out", tag + ".csv.gz")
    summ = summarize(df, out)
    if out.attrs["s9"]["deseasonalised"]:
        summ["warm_variants"] = warm_variants(df, tf_min, symbol, params)
    if a.agreement:
        summ["agreement"] = research_agreement(df, out, tf_min, symbol, params)
    if a.start_points:
        if a.skip:
            ap.error("--start-points needs a run without --skip (it loads the later starts itself)")
        sk = [int(x) for x in a.start_points.split(",") if x.strip()]
        summ["start_points"] = start_point_report(a.data, tf_min, symbol, sk, 1000, params, full=out, bars=a.bars)
    meta = {
        "input": df.attrs["input"], "reference": REFERENCE, "step": "S9", "params": p, "tf_min": int(tf_min),
        "symbol": symbol, "symbol_meta": out.attrs["s9"]["symbol_meta"], "H": out.attrs["s9"]["H"],
        "warmup": dict(WARMUP_BARS), "exact_columns": EXACT_COLUMNS, "tol_columns": TOL_COLUMNS,
        "codes": {"vState/hysState/hysRaw": {str(k): v for k, v in STATE_NAME.items()}},
        "warm_bar": summ["warm_bar"],
    }
    rc.write_outputs(out, a.out, meta, argv=[os.path.abspath(__file__)] + args)
    spath = a.out[: -len(".csv.gz")] + ".summary.json" if a.out.endswith(".csv.gz") else a.out + ".summary.json"
    with open(spath, "w") as f:
        json.dump(rc._jsonable(summ), f, indent=2)
        f.write("\n")
    if not a.quiet:
        inp = df.attrs["input"]
        print(f"{REFERENCE} {inp['path']} sha256 {inp['sha256'][:16]}... bars={a.bars} skip={a.skip} rows={len(out)} "
              f"{inp['first_time_iso']} .. {inp['last_time_iso']}")
        print(f"  template {summ['symbol_meta']['template']} slots {summ['slot_minutes']}m H={summ['H']} "
              f"warm bar {summ['warm_bar']} (first pctDs {summ['first_valid_bar']['pctDs']}, "
              f"pctRaw {summ['first_valid_bar']['pctRaw']})")
        v = summ["vState"]
        if v.get("bars"):
            print(f"  vState after warm: {v['switches_per_1000']} switches/1000, share {v['share']}, "
                  f"min run {v.get('min_run')}")
        print(f"  terc share {summ['terc']['share']}; shocks {summ['shock']['count']}; "
              f"wV {summ['volume']['wV_values']}; rvol median {summ['volume']['rvol'].get('median')}")
        ag = summ.get("agreement")
        if ag:
            for k in ("dsX_vs_e4", "pctDs_vs_e4", "hysState_vs_classify_same_input", "hysRaw_vs_classify_pi",
                      "vState_vs_classify_same_input_after_warm",
                      "vState_vs_classify_of_e4_pct_after_warm", "terc_vs_e1"):
                if k in ag:
                    print(f"  {k}: {json.dumps({kk: ag[k][kk] for kk in ag[k] if kk in ('mismatches', 'compared', 'agreement', 'last_mismatch_bar', 'max_rel_err')})}")
            for k in ("table_from_all", "e4_form_bars_from_bar0"):
                if k in ag:
                    print(f"  {k}: {json.dumps({kk: v['mismatches'] for kk, v in ag[k].items()})}")
        if "warm_variants" in summ:
            print(f"  warm variants: {json.dumps(summ['warm_variants'])}")
        for r in summ.get("start_points", {}).get("runs", []):
            for name, x in (("vState", r), ("pi", r["pi"])):
                print(f"  start-point skip {r['skip']} {name}: agreement last 1000 {x['agreement_last_tail']} "
                      f"(R-31 gate {'PASS' if x['pass_gate'] else 'FAIL'}), last disagreement "
                      f"{x['last_disagreement_bars_before_end']} bars before the end; bars_to_converge "
                      f"{x['bars_to_converge']} vs 2H {summ['start_points']['converge_within']} (strict, reported: "
                      f"{'PASS' if x['pass_strict'] else 'FAIL'}; longest episode {x['longest_episode']}"
                      + (f", {r['disagreements_in_run_warmup']} bars of the later run's WARMUP)" if name == "vState"
                         else ")"))
        print(f"  wrote {a.out} (+ .meta.json, .summary.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
