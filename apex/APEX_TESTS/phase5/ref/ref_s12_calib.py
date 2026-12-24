#!/usr/bin/env python3
"""ref_s12_calib: the independent Python reference for BUILD_PLAN step S12 (M21 Calibration: probes, block ring,
OE50, drift audit, the K3 -> K4 gate).

What the S12 card compares (apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md, S12 "Acceptance",
behavioural bullets) and what this module supplies:
  * "probe outcomes y equal a Python brute force (max high or min low over (t0, t0 + H]) for every probe on NQ 1h
    (0 mismatches)"                                     -> resolve_probes() on the probe stream the Pine exports;
  * "per-bar debug plots of n, k, S and V over the window equal a Python recomputation from the exported probe
    stream (relative error <= 1e-9), which also checks the running sums against a full recompute"
        -> run_engine() (the incremental block ring with running sums, as ARCH §10.4 builds it) AND
           window_bruteforce() (a second code path: per-block membership and direct sums over the records), which
           must agree with each other and with the Pine plots;
  * "memory and time stress: Custom H = 5 with W_cal = 20,000 on a 4h and a daily series ... the block ring never
    exceeds 253 blocks"                                 -> horizon_constants() and the `stress` command;
  * "a run with bars removed so that the engine skips a resolution bar resolves those probes late with the shifted
    read and matches the Python brute force"           -> the `skipdata` command writes such a data file and
                                                           resolve_probes() predicts every late resolution;
  * "an assert shows no probe contributes before t0 + H" -> checked on every exported resolution record;
  * "a runtime scan of every label text in the harness JSON shows "%" only where k4On is true or the number is R"
                                                        -> scan_percent();
  * T5 start-point (NQL_1h, H = 20, skips 250 / 1,000)  -> the `startpoint` command gives the reference's own
                                                           prediction (the harness run is the gate);
  * "gate clause states on NQ 1h and BTC 1h over time are reported"   -> evaluate_gate() per resolution bar.
  G5 (prefix) is a harness run, not a reference.

The candidate pool (S7/S8/S10) is not available to a reference written before S12, so the check is EXPORT-DRIVEN:
the Pine exports every probe it issues (the probe stream, format in EXPORT FORMAT below) and the reference
recomputes everything downstream of the issue decision from the bars and that stream: the resolution bar, the
outcome, the HOLE and late discards, the blocks, the window, the running sums, the OE50 shifts with PAV, the pDisp
frozen at issue, the gate. The default `compute` command runs the same engine on a SURROGATE candidate stream
(rolling extremes, as ref_s10_prior's surrogate) for the real-data statistics and the Pine twin; it says nothing
about which levels APEX will probe.

Sources (formulas written from these only; INDEPENDENCE: never from apex/APEX_ULTIMATE.pine, its snapshots or
indicators/dol_engine.pine):
  ARCH = apex/APEX_ARCHITECTURE.md §10 (whole), §3.3 E-1, §4.1 (hiH/loH global), §4.2 E0/E2/E15, §6.1 `Probe` and
         the calibration-block note, §6.4, §15 rule 12, §17.3, §2 principle 6; red teams RT_pine P-1 (stride 144,
         W_blk floor, B_max <= 253, eviction), P-2 (W_blk_tau, bar stamps), P-3 (running sums), P-10 (bar counts,
         late read <= 400), P-17 (PAV on the shifts), P-18 (NQL_1h for T5), P-20 (pending bound 210) and RT_math
         M-1 ((e)/(e') as equivalences), M-3 (GAP windows kept, only HOLE discarded), M-14 (deff floor), M-21,
         M-31 (E_g is the residual sum).
  MATH = apex/APEX_MATHEMATICS.md B12.1-B12.3: F-44 (stride, buckets), F-45 (issue), F-46 (resolution, AI-8),
         F-47 (W_cal), F-48 (W_blk, B_d spec-fill), F-49 (142 statistics, bar stamps, closure spec-fill), F-50
         (OE50), F-51 (drift audit), F-52 (IRLS slope on 20 logit bins), F-53 (K4 interval), F-54 (ECE readout),
         §A8 (V, deff, u(v)), F-06 (HOLE), F-23 (session templates), AI-2, AI-3, AI-11; EX-18..EX-21.
  DOL  = apex/APEX_DOL_SPECIFICATION.md §10; FORECAST = apex/APEX_FORECASTING_SPECIFICATION.md FI-1.
  Cross-checks: apex/APEX_TESTS/math/apex_math_reference.py (u_cs, pav_nonincreasing, S_p, W_cal, W_blk, B_max,
  pending_bound, EX-18..EX-21) and rt_math_gate_sim.py (V, deff, the equivalence clauses); E4 code
  apex/validation/python/experiments/E4_regime_calibration/r4_online.py (OE50 model, EDGES) and its report
  apex/research/experiments/E4_regime_calibration.md §5.4, §6.3-§6.4.
  Pine semantics (docs mirror $SP/docsrc): ta.highest/ta.lowest include the current bar and ignore na (refcommon
  highest/lowest, window "nonna"); comparison operators round float operands to nine fractional digits (refcommon
  cmp9; PineTS 0.13.1 does not); str.tostring(x, "#.################") prints 16 decimals (PineTS: exact decimal
  rounding, checked on a probe script).

Where ARCH differs from the experiment code (ARCH wins; also in the usage card):
  X1  hit rule: ARCH O5/E3 A.0 strict trade-through (high > P, low < P); E4 r4_online.make_probes used a touch
      (WH >= lvl). An exact touch is NOT a hit here.
  X2  resolution: cohort-delayed at bar0 + H bars, even after an early hit (E4 BB50c); E4's OE50 resolved at the
      touch bar.
  X3  window: bounded block ring over W_cal bars; E4's OE50 summed over the whole stream (cumulative).
  X4  display clamp [0.01, 0.99]; E4 clipped to [1e-3, 1 - 1e-3].
  X5  bucket edges {0.25, 0.75, ...}: E4 used 0.30 for the first edge (A-20).
  X6  PAV on the seven SHIFTS with weights 50 + n_b (AI-2); E4 had no projection, ARCH's first text projected
      p_disp at the bucket midpoints.
  X7  GAP windows kept, HOLE windows discarded (FORECAST FI-1, RT_math M-3); MATH AI-8 first discarded both.
  X8  B_max = ceil(W_cal / W_blk) + 3 with the floor W_blk >= ceil(W_cal / 250) (ARCH §10.4, RT_pine P-1);
      MATH F-48 and apex_math_reference.B_max used + 2 and no floor. Resolved 2026-12-06 by ARCH §20.2 R-40: both
      now carry + 3 and the floor, and the test compares B_max with apex_math_reference.B_max exactly.
  X9  rt_math_gate_sim.py keys blocks on issue bar (issue // W_blk); ARCH keys them on tau0 // W_blk_tau.

DESIGN-SILENT choices (ARCH leaves them open; each is a PARAMS entry with the default named here):
  D1  a block is CREATED when its first record is added (at resolution), not when its first probe is issued; its
      bar stamps are the min / max issue bar of its records (stats_birth "resolution").
  D2  a block is CLOSED on the first engine bar with tau_t >= (idx + 1) * W_blk_tau and no pending probe whose
      tau0 lies in the block (MATH F-49 spec-fill), checked after the bar's resolutions.
  D3  a CLOSED block leaves the window (and the ring) on the first engine bar with bar_t - lastIssueBar > W_cal
      (ARCH §10.4 "bar_index_t - lastIssueBar <= W_cal"); open blocks always belong to the window; when a block is
      created into a full ring (B_max blocks) the oldest block is evicted first (counted).
  D4  e_bar = S / n over the whole window (open blocks included); V sums over the CLOSED blocks; V is na while
      G < 2 (ebar_source "window").
  D5  OE50 shifts and the gate are re-evaluated on engine bars on which >= 1 probe was added to a block (ARCH E2
      "on resolution bars"; update_on "resolution"); "every" re-evaluates on every engine bar.
  D6  the slope b_hat is refreshed on engine bars with tau mod 50 = 0 (principle 6: periodic actions keyed on tau;
      slope_refresh "tau50"); na until the first refresh.
  D7  "resolved span" of clause (a) = max lastIssueBar - min firstIssueBar over the blocks in the window.
  D8  late discard is tested before the HOLE test (lag = j' - H > 400 -> status 1; else HOLE in (t0, t0 + H] ->
      status 2).
  D9  logit bin j = clamp(floor((logit p_hat + 4.595) / 0.4595), 0, 19); probability bin = min(9, floor(10 p_hat)).
  D10 clause (e) fails while the current tercile is na; (e') applies only on charts <= 1h (ARCH); (f) holds while
      N_sel / deff < 30 or while V_sel is na ("not proven"); the drift audit is a latched readout (fires, clears).
  D11 comparisons in the gate are raw double comparisons (the 9-digit operator rounding cannot change a clause
      except at an exact threshold); the hit rule and the buckets take `compare` ("tv9" TradingView docs /
      "raw" PineTS).

EXPORT FORMAT (what the S12 writer adds to the Pine for the parity runs; usage card §2):
  probe stream: one `alert(msg, alert.freq_all)` per engine bar that has events, behind a parity input that is
  OFF by default (PineTS records it with --alert-mode all, the default; TradingView never fires it historically):
      msg = "S12P|v1|<bar_index>|<rec>;<rec>;..."
      I,<side>,<b>,<P>,<d>,<pDisp>,<pPrior>,<g>,<s>,<role>   issued on this bar (bar0 = this bar)
      R,<bar0>,<side>,<b>,<y>                               resolved and added to a block on this bar
      X,<bar0>,<side>,<b>,<code>                            discarded on this bar: 1 late (j' - H > 400), 2 HOLE
      O,<sh1>,...,<sh7>                                     (optional) OE50 shifts after PAV, when updated
      Q,<bits>,<k4On>,<deff>,<bhat>                         (optional) gate state, when updated
  side +1 (BSL, above) / -1 (SSL, below); b 1..7; g 0..2 (-1 if na); s 0 Asia, 1 London, 2 NY, 3 other; role 1 =
  the side's best target, else 0; y 0/1; floats with str.tostring(x, "#.################").
  per-bar plots (transient): "PARITY S12 n", "PARITY S12 k", "PARITY S12 S", "PARITY S12 V"
  (required), "PARITY S12 G", "PARITY S12 nBlk", "PARITY S12 pend", "PARITY S12 disc", "PARITY S12 deff",
  "PARITY S12 gate", "K4 gate on [—]" (optional). A title matches exactly or by its text before " [", so the
  tagged S12 titles ("PARITY S12 n [L1]", "PARITY S12 k4On [L4]", ...) are read; --hole-from takes a full title.
  canonical probe CSV (written by `extract`, read by `check --probes`): PROBE_COLUMNS below, one row per issued
  probe in issue order.

Run with the venv named in the Phase 5 task: $SP/apexvenv/bin/python -I ref_s12_calib.py <command> ...
Commands: compute (default), check, extract, skipdata, stress, startpoint, consts, scan-pct. See the usage card.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import math
import os
import re
import sys
import time as _time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import refcommon as rc  # noqa: E402
import ref_s3_atr as s3  # noqa: E402  (m02_series, data_ok, tau, tf_ms_of, symbol_constants, PRESETS)
import ref_s6_sessions as s6  # noqa: E402  (symbol_info, template_for, break_calendar, trading_time)
import ref_s10_prior as s10  # noqa: E402  (f_pPrior, prior_cell_static, prior_cell, surrogate_pool, auto_horizon)

REFERENCE = "ref_s12_calib"
REPO = rc.REPO

__all__ = [
    "EDGES", "NB", "M_OE", "P_LO", "P_HI", "RHO", "ALPHA", "WARM_BARS", "LATE_MAX", "N_STATS", "STRIDE",
    "B_MAX_LIMIT", "STAT_NAMES", "GROUPS", "KEPT", "LATE", "HOLE", "PENDING", "PARAMS", "PROBE_COLUMNS",
    "PLOT_SPEC", "pine_round", "rho_tpl", "horizon_constants", "bucket_of", "session_bucket", "hole_flags",
    "u_cs", "pav_nonincreasing", "oe50_shifts", "p_disp", "irls_slope", "k4_interval", "ece_readout",
    "group_variance", "deff_of", "evaluate_gate", "record_vector", "resolve_probes", "run_engine",
    "window_bruteforce", "build_bars", "surrogate_issuer", "compute", "summarize", "parse_alert_stream",
    "read_probe_csv", "write_probe_csv", "format_alert_stream", "check", "scan_percent", "make_skip_data", "main",
]

# =====================================================================================================================
# Constants (each with its source). PARAMS holds only DESIGN-SILENT / triage choices.
# =====================================================================================================================
EDGES = (0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0)   # ATR; bucket b holds e_{b-1} <= d < e_b, b = 7 includes 6 (F-44)
NB = 7
M_OE = 50.0                                            # OE50 pseudo-outcomes (F-50; E4 §6.3)
P_LO, P_HI = 0.01, 0.99                                # display clamp (F-50; ARCH §10.3)
RHO, ALPHA = 10.0, 0.05                                # normal-mixture CS (§A8; Howard et al. 2021)
WARM_BARS = 513                                        # no probe before bar 513 (ARCH §10.2; E0)
LATE_MAX = 400                                         # j' - H <= 400 for the shifted read (ARCH §10.2, P-10)
N_STATS = 142                                          # statistics per block (ARCH §10.4; F-49)
STRIDE = 144                                           # + first / last issue bar_index (ARCH §6.1, P-1)
B_MAX_LIMIT = 253                                      # ceil(W_cal / W_blk) + 3 with W_blk >= ceil(W_cal / 250)
W_CAL_MIN, W_CAL_PER_SP = 10_000, 1_300                # W_cal = max(10,000, 1,300 S_p) (F-47; AI-3)
W_CAL_RANGE = (5_000, 20_000)                          # input range (ARCH §10.4)
LOGIT_BINS, LOGIT_LO, LOGIT_HI = 20, -4.595, 4.595     # F-52 bins on logit of the clamped p_hat
ECE_BINS = 10                                          # F-54
SLOPE_ON, SLOPE_OFF = (0.8, 1.25), (0.75, 1.33)        # clause (d) and its OFF band (ARCH §10.5; MATH table)
DELTA_ON, DELTA_OFF = 0.05, 0.06                       # (c), (e), (e') ON / OFF tolerances
A_KEFF, A_G, A_SPAN, A_ISSUE = 100.0, 20, 1000, 500    # clause (a)
SEL_MIN, NB_MIN = 30.0, 150.0                          # clause (f) applicability, clause (g)
DRIFT_CLEAR = 0.01                                     # F-51 product parameter
ECE_MIN_N, ECE_MIN_SPAN = 2000, 1000                   # F-54 readout shown only with these
IRLS_TOL, IRLS_MAX = 1e-6, 25                          # F-52
K4_HW_FLOOR, Z95 = 0.05, 1.96                          # F-53
TAU_SLOPE = 50                                         # "refreshed every 50 bars" (D6)
SESS_NAMES = ("Asia", "London", "NY", "other")         # F-45 / F-23 (NY AM + NY PM pooled)
# ARCH §10.4 (RT_pine): the share of calendar time that carries bars, per session template.
RHO_TPL = {"CRYPTO": 1.0, "CME": 0.68, "FX": 0.71, "EQUITY": 0.19}
RHO_DAILY_5DAY, RHO_WEEKLY = 0.71, 1.0

KEPT, LATE, HOLE, PENDING = 0, 1, 2, -1                # probe status
STATUS_NAME = {KEPT: "kept", LATE: "late>400", HOLE: "HOLE", PENDING: "pending"}

# ---- the 142 block statistics (ARCH §10.4 order; the offsets are this reference's layout)
I_N, I_K, I_S, I_SV = 0, 1, 2, 3
I_BUCKET = 4          # + 3 (b - 1): n_b, K_b = sum y, E_b = sum p_prior
I_TERC = 25           # + 3 g: n, S, SV
I_SESS = 34           # + 3 s: n, S, SV
I_ROLE = 46           # n, S, SV of role-1 probes
I_LOGIT = 49          # + 3 j: n, k, sum logit p_hat
I_PBIN = 109          # + 3 j: n, sum y, sum p_hat
I_DISTINCT = 139      # distinct issue bars
I_S0, I_SV0 = 140, 141  # prior-only S0 = sum (y - p_prior), SV0 = sum p_prior (1 - p_prior)
STAT_NAMES = (["n", "k", "S", "SV"]
              + [f"{x}_b{b}" for b in range(1, 8) for x in ("n", "K", "E")]
              + [f"{x}_g{g}" for g in range(3) for x in ("n", "S", "SV")]
              + [f"{x}_s{s}" for s in range(4) for x in ("n", "S", "SV")]
              + ["n_sel", "S_sel", "SV_sel"]
              + [f"{x}_L{j}" for j in range(LOGIT_BINS) for x in ("n", "k", "sumLogit")]
              + [f"{x}_P{j}" for j in range(ECE_BINS) for x in ("n", "sumY", "sumP")]
              + ["distinct", "S0", "SV0"])
assert len(STAT_NAMES) == N_STATS
# variance groups: (name, index of the group's n, index of the group's residual sum)
GROUPS = ([("all", I_N, I_S)] + [(f"g{g}", I_TERC + 3 * g, I_TERC + 3 * g + 1) for g in range(3)]
          + [(f"s{s}", I_SESS + 3 * s, I_SESS + 3 * s + 1) for s in range(4)]
          + [("sel", I_ROLE, I_ROLE + 1), ("prior0", I_N, I_S0)])
GI = {g[0]: i for i, g in enumerate(GROUPS)}

PROBE_COLUMNS = ["bar0", "time0", "tau0", "side", "b", "key", "P", "d", "pDisp", "pPrior", "g", "s", "role",
                 "resBar", "status", "y"]

PARAMS: Dict[str, Any] = {
    "H": None,                    # None = ARCH §17.3 Auto (ref_s10_prior.auto_horizon); grid 20..120, Custom 5, 10
    "style": "Day Trading",
    "W_cal": None,                # None = max(10,000, 1,300 S_p); input range 5,000-20,000
    "rho_tpl": None,              # None = from the session template (ARCH §10.4)
    "bars_per_day": None,         # None = round(86,400 / tf seconds) (MATH F-48 spec-fill B_d)
    "compare": "tv9",             # hit rule and buckets: "tv9" (docs: 9-digit operator rounding) or "raw" (PineTS)
    "window": "nonna",            # the O(1) read's ta.highest window rule (refcommon.highest)
    "late_max": LATE_MAX,
    "late_first": True,           # D8
    "hole_rule": "template",      # F-06: "template" (scheduled breaks excluded), "dt" (any gap), "none"
    "hole_minutes": 240.0,
    "update_on": "resolution",    # D5: "resolution" | "every"
    "slope_refresh": "tau50",     # D6: "tau50" | "bar50" | "every"
    "ebar_source": "window",      # D4: "window" | "closed"
    "pav": True,                  # X6
    "recompute_at_close": False,  # ARCH §10.4 optional full recompute at block close
    "queue_cap": None,            # None = unbounded (ARCH gives a bound, not a cap behaviour)
    "pinets_store_round": False,  # triage: emulate PineTS 0.13.1 rounding every stored float (var / array) to 10 dp
    "warm_bars": WARM_BARS,
    "dataok_compare": "tv9",
    "surrogate_lookbacks": (5, 10, 20, 40, 80, 160, 320, 640),
    "phi": "nr",                  # ref_s10_prior p0 erfc (NR, the Pine twin)
    "terc_source": "s9",          # "s9" (ref_s9_vol tercile) | "none"
    "session_rule": "f23",        # F-23 bar-open membership
}

# Per-bar columns of the reference output and the Pine plot each maps to (usage card §2.2).
PLOT_SPEC = [
    # name, titles accepted, kind ("float" / "exact"), required
    ("n", ["PARITY S12 n"], "exact", True),
    ("k", ["PARITY S12 k"], "exact", True),
    ("S", ["PARITY S12 S"], "float", True),
    ("V", ["PARITY S12 V"], "float", True),
    ("G", ["PARITY S12 G"], "exact", False),
    ("nBlk", ["PARITY S12 nBlk"], "exact", False),
    ("pend", ["PARITY S12 pend"], "exact", False),
    ("disc", ["PARITY S12 disc"], "exact", False),
    ("deff", ["PARITY S12 deff"], "float", False),
    ("gateBits", ["PARITY S12 gate"], "exact", False),
    ("k4On", ["K4 gate on [—]", "K4 gate on [-]", "PARITY S12 k4On"], "exact", False),
]
ALERT_TAG = "S12P"


def _params(params: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    p = dict(PARAMS)
    if params:
        unknown = set(params) - set(PARAMS)
        if unknown:
            raise ValueError(f"unknown params {sorted(unknown)}; known: {sorted(PARAMS)}")
        p.update(params)
    choices = {"compare": ("tv9", "raw"), "window": ("nonna", "bars"), "hole_rule": ("template", "dt", "none"),
               "update_on": ("resolution", "every"), "slope_refresh": ("tau50", "bar50", "every"),
               "ebar_source": ("window", "closed"), "terc_source": ("s9", "none"), "session_rule": ("f23",),
               "dataok_compare": ("tv9", "raw")}
    for k, ok in choices.items():
        if p[k] not in ok:
            raise ValueError(f"{k} must be one of {ok}, got {p[k]!r}")
    if p["W_cal"] is not None and not (W_CAL_RANGE[0] <= int(p["W_cal"]) <= W_CAL_RANGE[1]):
        raise ValueError(f"W_cal must lie in {W_CAL_RANGE} (ARCH §10.4), got {p['W_cal']}")
    p["surrogate_lookbacks"] = tuple(int(x) for x in p["surrogate_lookbacks"])
    return p


def _f(x: Any) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    return a.reshape(-1) if a.ndim == 0 else a


def _gt(a: Any, b: Any, compare: str) -> np.ndarray:
    if compare == "tv9":
        return np.atleast_1d(np.asarray(rc.cmp9(a, ">", b), dtype=bool))
    fa, fb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        return np.atleast_1d(np.asarray((fa > fb) & ~(np.isnan(fa) | np.isnan(fb)), dtype=bool))


def _lt(a: Any, b: Any, compare: str) -> np.ndarray:
    return _gt(b, a, compare)


def pine_round(x: float) -> int:
    """Pine math.round on a positive float: nearest integer, ties up (apex_math_reference.rnd)."""
    return int(math.floor(float(x) + 0.5))


# =====================================================================================================================
# Horizon and window constants (ARCH §10.2, §10.4, §17.3; MATH F-44, F-47, F-48; EX-21)
# =====================================================================================================================
def rho_tpl(template: Optional[str], tf_seconds: int) -> float:
    """ARCH §10.4 rho_tpl: crypto 1.0; CME futures 0.68; FX 0.71; RTH-only equities intraday 0.19; daily charts of
    5-day markets 0.71; weekly and above 1.0. DESIGN-SILENT: an unknown template (None) takes 1.0 and relies on the
    hard guard (a full ring evicts its oldest block)."""
    tfs = int(tf_seconds)
    if tfs >= 7 * 86_400:
        return RHO_WEEKLY
    if template is None or template == "CRYPTO":
        return 1.0
    if tfs >= 86_400:
        return RHO_DAILY_5DAY
    return RHO_TPL[template]


def horizon_constants(H: int, tf_seconds: int, template: Optional[str] = None, *, W_cal: Optional[int] = None,
                      rho: Optional[float] = None, bars_per_day: Optional[int] = None) -> Dict[str, Any]:
    """Every per-H, per-chart constant of M21.
    S_p = max(1, round(H/12)); W_cal = max(10,000, 1,300 S_p) (or the input); B_d = round(86,400 / tf_s);
    W_blk = max(2H, min(max(4H, B_d), W_cal/25)) floored at ceil(W_cal/250) bars; W_blk_tau = ceil(W_blk / rho_tpl)
    tau units; B_max = ceil(W_cal / W_blk) + 3 (<= 253); pending bound 14 (ceil(H / S_p) + 1); ring floats
    B_max * 144. Pine expression order assumed: math.ceil(wBlk / rho) with wBlk a float."""
    H = int(H)
    S_p = max(1, pine_round(H / 12.0))
    w_def = max(W_CAL_MIN, W_CAL_PER_SP * S_p)
    Wc = int(w_def if W_cal is None else W_cal)
    B_d = int(bars_per_day) if bars_per_day is not None else pine_round(86_400.0 / int(tf_seconds))
    w_formula = float(max(2 * H, min(max(4 * H, B_d), Wc / 25.0)))
    w_floor = int(math.ceil(Wc / 250.0))
    W_blk = max(w_formula, float(w_floor))
    r = rho_tpl(template, tf_seconds) if rho is None else float(rho)
    W_blk_tau = int(math.ceil(W_blk / r))
    B_max = int(math.ceil(Wc / W_blk)) + 3
    pend = 14 * (int(math.ceil(H / S_p)) + 1)
    return {"H": H, "S_p": S_p, "W_cal": Wc, "W_cal_default": w_def, "B_d": B_d, "W_blk_formula": w_formula,
            "W_blk_floor": w_floor, "W_blk": W_blk, "floor_binds": bool(w_floor > w_formula), "rho_tpl": r,
            "W_blk_tau": W_blk_tau, "B_max": B_max, "ring_floats": B_max * STRIDE, "pending_bound": pend,
            "tf_seconds": int(tf_seconds), "template": template}


# =====================================================================================================================
# Buckets, sessions, HOLE flags
# =====================================================================================================================
def bucket_of(d: Any, compare: str = "tv9") -> np.ndarray:
    """F-44: bucket 1..7 with e_{b-1} <= d < e_b and b = 7 including d = 6; 0 outside [0.25, 6] or na. Under
    'tv9' d is rounded to nine decimals first (the operator rounding; the edges have <= 2 decimals)."""
    x = _f(d)
    if compare == "tv9":
        x = rc.round9(x)
    with np.errstate(invalid="ignore"):
        b = np.searchsorted(np.asarray(EDGES), x, side="right").astype(np.int64)
        b = np.where(x == EDGES[-1], NB, b)
        ok = (x >= EDGES[0]) & (x <= EDGES[-1]) & ~np.isnan(x)
    return np.where(ok, b, 0).astype(np.int64)


def session_bucket(time_ms: Any) -> np.ndarray:
    """F-45 / F-23: the session bucket of a bar by its OPEN time: 0 Asia (09:00-13:00 Asia/Tokyo), 1 London
    (07:00-10:00 Europe/London), 2 NY (09:30-12:00 and 13:30-16:00 America/New_York, pooled), 3 other. DST-correct
    via the IANA zones (the templates do not overlap, so the order of the tests is immaterial)."""
    t = pd.to_datetime(np.asarray(time_ms, dtype=np.int64), unit="ms", utc=True)

    def mins(tz: str) -> np.ndarray:
        x = t.tz_convert(tz)
        return np.asarray(x.hour * 60 + x.minute, dtype=np.int64)

    tk, ld, ny = mins("Asia/Tokyo"), mins("Europe/London"), mins("America/New_York")
    asia = (tk >= 540) & (tk < 780)
    lon = (ld >= 420) & (ld < 600)
    nyb = ((ny >= 570) & (ny < 720)) | ((ny >= 810) & (ny < 960))
    return np.where(asia, 0, np.where(lon, 1, np.where(nyb, 2, 3))).astype(np.int64)


def hole_flags(time_ms: Any, tf_ms: int, template: Optional[str], rule: str = "template",
               minutes: float = 240.0) -> np.ndarray:
    """F-06 HOLE_t: the time from bar t-1's close (time + tf) to bar t's open, minus the scheduled break time of the
    template inside it (ref_s6_sessions.break_calendar / trading_time), exceeds 4 h (strict). Templates None and
    CRYPTO have no scheduled breaks. Bar 0 is never a HOLE. rule "dt": any gap (no calendar); "none": no HOLE."""
    t = np.asarray(time_ms, dtype=np.int64)
    n = len(t)
    out = np.zeros(n, dtype=bool)
    if rule == "none" or n < 2:
        return out
    prev_close = t[:-1] + int(tf_ms)
    cur_open = t[1:]
    if rule == "template" and template not in (None, "CRYPTO"):
        cal = s6.break_calendar(template, int(t[0]), int(t[-1]) + int(tf_ms))
        bs = cal["bs"].to_numpy(dtype=np.int64)
        be = cal["be"].to_numpy(dtype=np.int64)
        gap = s6.trading_time(cur_open, bs, be) - s6.trading_time(prev_close, bs, be)
    else:
        gap = cur_open - prev_close
    out[1:] = gap > float(minutes) * 60_000.0
    return out


# =====================================================================================================================
# Statistics: u(v), PAV, OE50, IRLS slope, K4 interval, ECE, block variance, deff
# =====================================================================================================================
def u_cs(v: float, rho: float = RHO, alpha: float = ALPHA) -> float:
    """§A8 / EX-19: u(v) = sqrt((v + rho) ln((v + rho) / (rho alpha^2))), v floored at 0; na in -> na out."""
    if v is None or v != v:
        return math.nan
    v = max(float(v), 0.0)
    return math.sqrt((v + rho) * math.log((v + rho) / (rho * alpha * alpha)))


def pav_nonincreasing(vals: Sequence[float], w: Sequence[float]) -> List[float]:
    """Weighted pool-adjacent-violators, non-increasing fit (apex_math_reference.pav_nonincreasing): a pool is
    merged with its left neighbour while the left value is SMALLER (equal values are not violators)."""
    blocks: List[List[float]] = []
    for v, ww in zip(vals, w):
        blocks.append([float(v), float(ww), 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            v2, w2, c2 = blocks.pop()
            v1, w1, c1 = blocks.pop()
            blocks.append([(v1 * w1 + v2 * w2) / (w1 + w2), w1 + w2, c1 + c2])
    out: List[float] = []
    for v, _, c in blocks:
        out += [v] * int(c)
    return out


def oe50_shifts(n_b: Sequence[float], K_b: Sequence[float], E_b: Sequence[float], m: float = M_OE,
                pav: bool = True) -> Tuple[np.ndarray, np.ndarray]:
    """F-50: shift_b = (K_b - E_b) / (m + n_b) (the Beta-Binomial posterior-mean shift, EX-18); then weighted PAV
    (weights m + n_b) so the shifts never increase with b (AI-2). Returns (raw, projected)."""
    n, K, E = _f(n_b), _f(K_b), _f(E_b)
    raw = (K - E) / (m + n)
    proj = np.asarray(pav_nonincreasing(raw.tolist(), (m + n).tolist())) if pav else raw.copy()
    return raw, proj


def p_disp(p_prior: Any, shift: Any) -> np.ndarray:
    """F-50: p_disp = clamp(p_prior + shift_b, 0.01, 0.99)."""
    return np.minimum(np.maximum(_f(p_prior) + _f(shift), P_LO), P_HI)


def logit_bin(p_hat: Any) -> np.ndarray:
    """D9: bin of x = logit(clamp(p_hat, 0.01, 0.99)) among 20 equal-width bins on [-4.595, 4.595], clamped."""
    p = np.minimum(np.maximum(_f(p_hat), P_LO), P_HI)
    x = np.log(p / (1.0 - p))
    j = np.floor((x - LOGIT_LO) / ((LOGIT_HI - LOGIT_LO) / LOGIT_BINS))
    return np.clip(j, 0, LOGIT_BINS - 1).astype(np.int64), x


def prob_bin(p_hat: Any) -> np.ndarray:
    """D9: ten fixed-width probability bins, min(9, floor(10 p_hat))."""
    return np.minimum(np.floor(_f(p_hat) * ECE_BINS), ECE_BINS - 1).astype(np.int64)


def irls_slope(n_j: Any, k_j: Any, sx_j: Any, *, a0: float = 0.0, b0: float = 1.0, tol: float = IRLS_TOL,
               max_iter: int = IRLS_MAX) -> Dict[str, Any]:
    """F-52: logistic fit logit P(y=1) = a + b x_bar_j on the binned statistics (n_j, k_j, x_bar_j = sx_j / n_j) by
    IRLS from (a, b) = (0, 1): mu = 1/(1 + e^-(a + b x)), w = n mu (1 - mu), z = a + b x + (k - n mu)/w, weighted
    least squares of z on x; stop when |db| < 1e-6 (the new b is returned) or fail after 25 iterations. Empty bins
    are skipped; < 2 non-empty bins, a degenerate weight or non-convergence -> ok False (clause (d) NOT PASSED)."""
    n, k, sx = _f(n_j), _f(k_j), _f(sx_j)
    m = n > 0
    if int(m.sum()) < 2:
        return {"a": math.nan, "b": math.nan, "iters": 0, "ok": False, "why": "fewer than 2 non-empty bins"}
    x, n, k = sx[m] / n[m], n[m], k[m]
    a, b = float(a0), float(b0)
    for it in range(1, int(max_iter) + 1):
        eta = a + b * x
        mu = 1.0 / (1.0 + np.exp(-eta))
        w = n * mu * (1.0 - mu)
        if not np.all(np.isfinite(w)) or np.any(w <= 0):
            return {"a": a, "b": math.nan, "iters": it, "ok": False, "why": "degenerate weight"}
        z = eta + (k - n * mu) / w
        W = float(w.sum())
        xb, zb = float((w * x).sum() / W), float((w * z).sum() / W)
        sxx = float((w * (x - xb) ** 2).sum())
        if not sxx > 0:
            return {"a": a, "b": math.nan, "iters": it, "ok": False, "why": "no spread in x"}
        b_new = float((w * (x - xb) * (z - zb)).sum() / sxx)
        a_new = zb - b_new * xb
        if abs(b_new - b) < tol:
            return {"a": a_new, "b": b_new, "iters": it, "ok": True, "why": ""}
        a, b = a_new, b_new
    return {"a": a, "b": math.nan, "iters": int(max_iter), "ok": False, "why": "no convergence in 25 iterations"}


def k4_interval(p: float, n_b: float, deff: float) -> float:
    """F-53: hw = max(0.05, 1.96 sqrt(deff p (1 - p) / n_b)); na when n_b <= 0 or an input is na."""
    if not (n_b > 0) or p != p or deff != deff:
        return math.nan
    return max(K4_HW_FLOOR, Z95 * math.sqrt(deff * p * (1.0 - p) / n_b))


def ece_readout(n_k: Any, sy_k: Any, sp_k: Any, deff: float) -> Tuple[float, float]:
    """F-54: ECE = sum (n_k/n) |y_bar_k - p_bar_k| over the ten probability bins, and its noise floor
    sum (n_k/n) sqrt(2/pi) sqrt(deff p_bar_k (1 - p_bar_k) / n_k). na when n = 0 (floor na when deff is na)."""
    n_k, sy_k, sp_k = _f(n_k), _f(sy_k), _f(sp_k)
    n = float(n_k.sum())
    if not n > 0:
        return math.nan, math.nan
    m = n_k > 0
    yb, pb, nk = sy_k[m] / n_k[m], sp_k[m] / n_k[m], n_k[m]
    ece = float(((nk / n) * np.abs(yb - pb)).sum())
    if deff != deff:
        return ece, math.nan
    floor = float(((nk / n) * math.sqrt(2.0 / math.pi) * np.sqrt(deff * pb * (1.0 - pb) / nk)).sum())
    return ece, floor


def group_variance(G: int, Qss: float, Qsn: float, Qnn: float, S: float, n: float) -> float:
    """§A8 / ARCH §10.4 running form: V = G/(G-1) (sum S_g^2 - 2 e sum S_g N_g + e^2 sum N_g^2), e = S/n, over the
    closed blocks; na while G < 2 or n <= 0 (D4)."""
    if G < 2 or not n > 0:
        return math.nan
    e = S / n
    return G / (G - 1.0) * (Qss - 2.0 * e * Qsn + e * e * Qnn)


def deff_of(V: float, SV: float) -> float:
    """§A8, AI-11: deff = max(1, V / sum p_hat (1 - p_hat)); na when V is na or SV <= 0."""
    if V != V or not SV > 0:
        return math.nan
    return max(1.0, V / SV)


def _equiv(n: float, S: float, V: float, thr: float) -> bool:
    """(c), (e), (e') as an equivalence: |S|/n + u(V)/n <= thr (False when n <= 0 or V na)."""
    if not n > 0 or V != V:
        return False
    return abs(S) / n + u_cs(V) / n <= thr


def evaluate_gate(acc: np.ndarray, Q: np.ndarray, G: int, *, span: float, g_t: float, s_t: int,
                  sess_applies: bool, slope: Mapping[str, Any], prev_on: bool, ebar_closed: Optional[np.ndarray]
                  = None) -> Dict[str, Any]:
    """ARCH §10.5 / MATH B12.3: the gate on the window statistics.
    acc: the 142 window sums; Q: per variance group [sum S_g^2, sum S_g N_g, sum N_g^2] over the closed blocks;
    G: closed blocks; span: D7; g_t / s_t: the current tercile (na allowed) and session bucket; slope: the last
    refresh {"b", "ok"}; prev_on: k4On before this evaluation. ebar_closed: optional per-group (n, S) over the closed
    blocks only (ebar_source 'closed').
    ON  = (a) and (c) <= 0.05 and (d) b in [0.8, 1.25] and (e) and (e') <= 0.05 and (f).
    OFF when (c), (e) or (e') exceeds 0.06, b leaves [0.75, 1.33], or (a) or (f) fails (hysteresis).
    (b) is structural (frozen display value). (g) is per displayed target: see clause_g()."""
    n, k, S, SV = float(acc[I_N]), float(acc[I_K]), float(acc[I_S]), float(acc[I_SV])

    def gv(name: str) -> Tuple[float, float, float]:
        gi = GI[name]
        _, i_n, i_s = GROUPS[gi]
        nn, ss = float(acc[i_n]), float(acc[i_s])
        if ebar_closed is not None:
            ne, se = ebar_closed[gi]
            V = group_variance(G, Q[gi, 0], Q[gi, 1], Q[gi, 2], se, ne)
        else:
            V = group_variance(G, Q[gi, 0], Q[gi, 1], Q[gi, 2], ss, nn)
        return nn, ss, V

    _, _, V = gv("all")
    deff = deff_of(V, SV)
    distinct = float(acc[I_DISTINCT])
    a = bool(n > 0 and deff == deff and k / deff >= A_KEFF and (n - k) / deff >= A_KEFF and G >= A_G
             and span >= A_SPAN and distinct >= A_ISSUE)
    c_on, c_hold = _equiv(n, S, V, DELTA_ON), _equiv(n, S, V, DELTA_OFF)
    if g_t == g_t and g_t is not None and int(g_t) in (0, 1, 2):
        ng, sg, vg = gv(f"g{int(g_t)}")
        e_on, e_hold = _equiv(ng, sg, vg, DELTA_ON), _equiv(ng, sg, vg, DELTA_OFF)
    else:
        ng = sg = vg = math.nan
        e_on = e_hold = False
    if sess_applies:
        ns, ss_, vs_ = gv(f"s{int(s_t)}")
        e2_on, e2_hold = _equiv(ns, ss_, vs_, DELTA_ON), _equiv(ns, ss_, vs_, DELTA_OFF)
    else:
        ns = ss_ = vs_ = math.nan
        e2_on = e2_hold = True
    b = slope.get("b", math.nan)
    sok = bool(slope.get("ok", False)) and b == b
    d_on = bool(sok and SLOPE_ON[0] <= b <= SLOPE_ON[1])
    d_hold = bool(sok and SLOPE_OFF[0] <= b <= SLOPE_OFF[1])
    nsel, ssel, vsel = gv("sel")
    if deff == deff and nsel / deff >= SEL_MIN and vsel == vsel:
        f = not (abs(ssel) / nsel - u_cs(vsel) / nsel > DELTA_ON)
    else:
        f = True
    on_now = a and c_on and d_on and e_on and e2_on and f
    hold = a and c_hold and d_hold and e_hold and e2_hold and f
    k4 = hold if prev_on else on_now
    bits = (1 if a else 0) | (2 if c_on else 0) | (4 if d_on else 0) | (8 if e_on else 0) | (16 if e2_on else 0) \
        | (32 if f else 0)
    return {"n": n, "k": k, "S": S, "SV": SV, "V": V, "deff": deff, "citl": S / n if n > 0 else math.nan,
            "hw": u_cs(V) / n if n > 0 and V == V else math.nan, "G": G, "span": span, "distinct": distinct,
            "a": a, "c": c_on, "c_hold": c_hold, "d": d_on, "d_hold": d_hold, "e": e_on, "e_hold": e_hold,
            "e2": e2_on, "e2_hold": e2_hold, "f": f, "b_frozen": True, "on_now": on_now, "hold": hold, "k4On": k4,
            "bits": bits, "n_g": ng, "S_g": sg, "V_g": vg, "n_s": ns, "S_s": ss_, "V_s": vs_, "n_sel": nsel,
            "S_sel": ssel, "V_sel": vsel, "slope_b": b, "slope_ok": sok}


def clause_g(n_b: float, deff: float) -> bool:
    """(g): the displayed target's bucket is supported, n_b / deff >= 150 (overall deff)."""
    return bool(deff == deff and n_b / deff >= NB_MIN)


def drift_step(fired: bool, n: float, S0: float, V0: float) -> bool:
    """F-51: fires when |S0|/n - u(V0)/n > 0; clears when |S0|/n < 0.01 (latched readout, D10)."""
    if not n > 0:
        return fired
    if not fired:
        return bool(V0 == V0 and abs(S0) / n - u_cs(V0) / n > 0)
    return not (abs(S0) / n < DRIFT_CLEAR)


# =====================================================================================================================
# One record's contribution to a block (ARCH §10.4 list)
# =====================================================================================================================
def record_vector(y: int, p_hat: float, p_prior: float, b: int, g: Any, s: int, role: int, new_issue_bar: bool
                  ) -> np.ndarray:
    """The 142 additive statistics of one resolved probe."""
    v = np.zeros(N_STATS)
    r = y - p_hat
    pq = p_hat * (1.0 - p_hat)
    v[I_N], v[I_K], v[I_S], v[I_SV] = 1.0, y, r, pq
    ib = I_BUCKET + 3 * (int(b) - 1)
    v[ib], v[ib + 1], v[ib + 2] = 1.0, y, p_prior
    if g is not None and g == g and int(g) in (0, 1, 2):
        it = I_TERC + 3 * int(g)
        v[it], v[it + 1], v[it + 2] = 1.0, r, pq
    i_s = I_SESS + 3 * int(s)
    v[i_s], v[i_s + 1], v[i_s + 2] = 1.0, r, pq
    if int(role) == 1:
        v[I_ROLE], v[I_ROLE + 1], v[I_ROLE + 2] = 1.0, r, pq
    jb, x = logit_bin([p_hat])
    il = I_LOGIT + 3 * int(jb[0])
    v[il], v[il + 1], v[il + 2] = 1.0, y, float(x[0])
    ip = I_PBIN + 3 * int(prob_bin([p_hat])[0])
    v[ip], v[ip + 1], v[ip + 2] = 1.0, y, p_hat
    v[I_DISTINCT] = 1.0 if new_issue_bar else 0.0
    v[I_S0], v[I_SV0] = y - p_prior, p_prior * (1.0 - p_prior)
    return v


def pinets_p10(x: Any) -> Any:
    """PineTS 0.13.1 Context.precision(): every float it stores (var series, array element) becomes
    Math.round(x * 1e10) / 1e10 while |x| * 1e10 < 2^53 (measured on a probe: `var` accumulation and array.set both
    round, a plain series does not). Math.round = floor(x + 0.5). Triage only (param pinets_store_round)."""
    a = np.asarray(x, dtype=np.float64)
    with np.errstate(invalid="ignore", over="ignore"):
        r = np.where(np.abs(a) * 1e10 < 2.0 ** 53, np.floor(a * 1e10 + 0.5) / 1e10, a)
    return float(r) if np.ndim(x) == 0 and not isinstance(x, np.ndarray) else r


def _block_terms(vec: np.ndarray) -> np.ndarray:
    """Per variance group [S_g^2, S_g N_g, N_g^2] of one block."""
    out = np.empty((len(GROUPS), 3))
    for gi, (_, i_n, i_s) in enumerate(GROUPS):
        N, Sg = float(vec[i_n]), float(vec[i_s])
        out[gi] = (Sg * Sg, Sg * N, N * N)
    return out


# =====================================================================================================================
# Resolution: brute force and the O(1) emulation (ARCH §10.2; F-46; AI-8)
# =====================================================================================================================
def resolve_probes(probes: pd.DataFrame, high: Any, low: Any, engine: Any, hole: Any, H: int, *,
                   late_max: int = LATE_MAX, compare: str = "tv9", window: str = "nonna",
                   late_first: bool = True) -> pd.DataFrame:
    """For every probe (bar0, side, P): the resolution bar = the first engine bar j' >= bar0 + H (FIFO queue
    checked on every engine bar, ARCH E2); lag = j' - (bar0 + H); status: PENDING when no such bar exists in the
    data; LATE when lag > late_max; HOLE when a HOLE flag lies on a bar in (bar0, bar0 + H]; else KEPT with
      y   = 1{max high over bars bar0+1..bar0+H > P} (BSL) / 1{min low over those bars < P} (SSL)  [brute force,
            na highs skipped];
      yO1 = the Pine O(1) read: 1{hiH[lag] > P} at j', i.e. ta.highest(high, H) on bar bar0 + H (refcommon
            highest, window rule `window`), loH for SSL.
    hiBF / hiO1 hold the extremes read. The two differ only when the window holds na highs/lows ('nonna' then
    reaches further back; usage card §3)."""
    hi, lo = _f(high), _f(low)
    eng = np.asarray(engine, dtype=bool)
    hl = np.asarray(hole, dtype=bool)
    N = len(hi)
    H = int(H)
    nxt = np.full(N + 1, -1, dtype=np.int64)
    for i in range(N - 1, -1, -1):
        nxt[i] = i if eng[i] else nxt[i + 1]
    hole_cum = np.concatenate([[0], np.cumsum(hl.astype(np.int64))])
    hi_bf = rc.highest(hi, H, window="bars")
    lo_bf = rc.lowest(lo, H, window="bars")
    hi_o1 = rc.highest(hi, H, window=window)
    lo_o1 = rc.lowest(lo, H, window=window)
    bar0 = probes["bar0"].to_numpy(dtype=np.int64)
    side = probes["side"].to_numpy(dtype=np.int64)
    P = probes["P"].to_numpy(dtype=np.float64)
    m = len(bar0)
    due = bar0 + H
    res = np.full(m, -1, dtype=np.int64)
    ok_due = due < N
    res[ok_due] = nxt[due[ok_due]]
    lag = np.where(res >= 0, res - due, -1)
    status = np.full(m, PENDING, dtype=np.int64)
    has = res >= 0
    late = has & (lag > int(late_max))
    in_hole = np.zeros(m, dtype=bool)
    in_hole[ok_due] = (hole_cum[due[ok_due] + 1] - hole_cum[bar0[ok_due] + 1]) > 0
    if late_first:
        status[has] = np.where(late[has], LATE, np.where(in_hole[has], HOLE, KEPT))
    else:
        status[has] = np.where(in_hole[has], HOLE, np.where(late[has], LATE, KEPT))
    ext_bf = np.full(m, np.nan)
    ext_o1 = np.full(m, np.nan)
    up = side > 0
    ext_bf[ok_due & up] = hi_bf[due[ok_due & up]]
    ext_bf[ok_due & ~up] = lo_bf[due[ok_due & ~up]]
    ext_o1[ok_due & up] = hi_o1[due[ok_due & up]]
    ext_o1[ok_due & ~up] = lo_o1[due[ok_due & ~up]]
    y = np.where(up, _gt(ext_bf, P, compare), _lt(ext_bf, P, compare)).astype(np.int64)
    y1 = np.where(up, _gt(ext_o1, P, compare), _lt(ext_o1, P, compare)).astype(np.int64)
    kept = status == KEPT
    out = pd.DataFrame({"resBar": res, "lag": lag, "status": status,
                        "y": np.where(kept, y, -1), "yO1": np.where(kept, y1, -1),
                        "extBF": np.where(ok_due, ext_bf, np.nan), "extO1": np.where(ok_due, ext_o1, np.nan),
                        "holeInWindow": in_hole.astype(np.int8)})
    return out


# =====================================================================================================================
# The incremental engine (path A): FIFO queue, block ring with running sums, OE50 + PAV, the gate
# =====================================================================================================================
class _Block:
    __slots__ = ("idx", "vec", "first", "last", "closed", "created", "closed_bar", "last_bar0", "terms", "ordinal")

    def __init__(self, idx: int, created: int, ordinal: int) -> None:
        self.idx = int(idx)
        self.vec = np.zeros(N_STATS)
        self.first = None
        self.last = None
        self.closed = False
        self.created = int(created)
        self.closed_bar = None
        self.last_bar0 = None
        self.terms = None
        self.ordinal = int(ordinal)


PERBAR_COLUMNS = ["time", "engine", "warm", "tau", "terc", "sess", "issued", "resolved", "discarded", "pend",
                  "nBlk", "G", "n", "k", "S", "SV", "V", "deff", "citl", "hw", "span", "distinct", "discLate",
                  "discHole", "disc", "evictWin", "evictFull", "evict", "upd", "gateBits", "k4On", "a", "c", "d", "e",
                  "e2", "f", "slopeB", "slopeOk", "driftFired", "S0", "V0", "ece", "eceFloor", "eceShown",
                  "n_g", "S_g", "V_g", "n_s", "S_s", "V_s", "n_sel", "S_sel", "V_sel"] + \
                 [f"shift{b}" for b in range(1, 8)] + [f"shiftRaw{b}" for b in range(1, 8)]


def run_engine(bars: Mapping[str, Any], consts: Mapping[str, Any], params: Optional[Mapping[str, Any]] = None, *,
               issuer: Optional[Callable[[int, np.ndarray], List[Dict[str, Any]]]] = None,
               issues: Optional[pd.DataFrame] = None, outcomes: Optional[pd.DataFrame] = None
               ) -> Dict[str, Any]:
    """Bar-by-bar M21 as ARCH §4.2 orders it on every engine bar (`engine` = dataOK):
      E2   resolve the FIFO queue head(s) due (bar_index - bar0 >= H): late (> 400) / HOLE discards counted; a kept
           probe is added to the block floor(tau0 / W_blk_tau) (created on its first record; a full ring evicts its
           oldest block) and to the window accumulator; then close blocks (D2) and evict closed blocks that left
           the window (D3); on a resolution bar recompute the OE50 shifts (+ PAV) and the gate (D5); refresh the
           slope on tau mod 50 = 0 (D6);
      E15  on tau mod S_p = 0 and warm: issue (issuer(t, shifts) in compute mode; the exported I records in check
           mode, whose frozen pDisp is then verified against clamp(pPrior + shift_b)).
    bars: arrays time, tau, engine, warm, hole, high, low, terc, sess (bars from build_bars()).
    outcomes: optional per-probe (resBar, status, y) taken from an export instead of resolving here (the
      "recomputation from the exported probe stream").
    Returns {"perbar": DataFrame, "probes": DataFrame, "blocks": DataFrame, "diag": dict}."""
    p = _params(params)
    H, S_p, W_cal = int(consts["H"]), int(consts["S_p"]), int(consts["W_cal"])
    Wt, B_max = int(consts["W_blk_tau"]), int(consts["B_max"])
    t_ms = np.asarray(bars["time"], dtype=np.int64)
    tau = np.asarray(bars["tau"], dtype=np.int64)
    eng = np.asarray(bars["engine"], dtype=bool)
    warm = np.asarray(bars["warm"], dtype=bool)
    hl = np.asarray(bars["hole"], dtype=bool)
    hi, lo = _f(bars["high"]), _f(bars["low"])
    terc = _f(bars["terc"])
    sess = np.asarray(bars["sess"], dtype=np.int64)
    sess_applies = int(consts["tf_seconds"]) <= 3600
    N = len(t_ms)
    hole_cum = np.concatenate([[0], np.cumsum(hl.astype(np.int64))])
    hi_o1 = rc.highest(hi, H, window=p["window"])
    lo_o1 = rc.lowest(lo, H, window=p["window"])
    hi_bf = rc.highest(hi, H, window="bars")
    lo_bf = rc.lowest(lo, H, window="bars")
    cmpm = p["compare"]

    # probe store (parallel lists; index = issue order)
    P: Dict[str, List[Any]] = {c: [] for c in PROBE_COLUMNS}
    P["yO1"], P["lagRef"], P["pDispCheck"], P["shiftAtIssue"] = [], [], [], []
    issues_by_bar: Dict[int, pd.DataFrame] = {}
    if issues is not None and len(issues):
        for b0, grp in issues.groupby("bar0", sort=True):
            issues_by_bar[int(b0)] = grp
    out_by_bar: Dict[int, List[Tuple[int, int, int]]] = collections.defaultdict(list)
    ext_idx: Dict[Tuple[int, int, int], int] = {}
    if outcomes is not None and issues is not None:
        o = outcomes.reset_index(drop=True)
        iss = issues.reset_index(drop=True)
        for i in range(len(iss)):
            ext_idx[(int(iss.at[i, "bar0"]), int(iss.at[i, "side"]), int(iss.at[i, "b"]))] = i
        for i in range(len(o)):
            if int(o.at[i, "status"]) == PENDING or o.at[i, "resBar"] != o.at[i, "resBar"]:
                continue
            out_by_bar[int(o.at[i, "resBar"])].append((i, int(o.at[i, "status"]), int(o.at[i, "y"])))
    probe_of_issue_row: Dict[int, int] = {}

    r10: Callable[[Any], Any] = pinets_p10 if p["pinets_store_round"] else (lambda x: x)
    queue: collections.deque = collections.deque()
    resolved_flag: List[bool] = []
    ring: List[_Block] = []
    blocks_log: List[Dict[str, Any]] = []
    acc = np.zeros(N_STATS)
    Q = np.zeros((len(GROUPS), 3))
    Gc = 0
    cnt = {"discLate": 0, "discHole": 0, "evictWin": 0, "evictFull": 0, "ordinal": 0, "outOfOrder": 0,
           "queueMax": 0, "queueCapDrops": 0, "earlyResolution": 0}
    shifts_raw = np.zeros(NB)
    shifts = np.zeros(NB)
    slope: Dict[str, Any] = {"b": math.nan, "ok": False, "a": math.nan, "iters": 0, "why": "not refreshed"}
    k4_on = False
    drift = False
    gate: Dict[str, Any] = {}
    cols: Dict[str, np.ndarray] = {c: np.full(N, np.nan) for c in PERBAR_COLUMNS if c != "time"}
    gate_rows: List[Dict[str, Any]] = []
    upd_count = 0

    def head_tau() -> Optional[int]:
        while queue and resolved_flag[queue[0]]:
            queue.popleft()
        return int(P["tau0"][queue[0]]) if queue else None

    def remove_block(blk: _Block) -> None:
        nonlocal acc, Q, Gc
        acc = r10(acc - blk.vec)
        if blk.closed:
            Q = r10(Q - blk.terms)
            Gc -= 1

    def add_record(i: int, t: int) -> None:
        nonlocal acc
        idx = int(P["tau0"][i]) // Wt
        blk = None
        for bb in reversed(ring):
            if bb.idx == idx:
                blk = bb
                break
            if bb.idx < idx:
                break
        if blk is None:
            if ring and idx < ring[-1].idx:
                cnt["outOfOrder"] += 1
            if len(ring) >= B_max:
                old = ring.pop(0)
                remove_block(old)
                cnt["evictFull"] += 1
                blocks_log[old.ordinal]["evicted"] = t
                blocks_log[old.ordinal]["why"] = "full"
            blk = _Block(idx, t, cnt["ordinal"])
            cnt["ordinal"] += 1
            blocks_log.append({"ordinal": blk.ordinal, "idx": idx, "created": t, "closed": None, "evicted": None,
                               "why": None})
            ring.append(blk)
            ring.sort(key=lambda z: z.idx)
        b0 = int(P["bar0"][i])
        v = record_vector(int(P["y"][i]), float(r10(P["pDisp"][i])), float(r10(P["pPrior"][i])), int(P["b"][i]),
                          P["g"][i], int(P["s"][i]), int(P["role"][i]), blk.last_bar0 != b0)
        blk.last_bar0 = b0
        blk.vec = r10(blk.vec + v)
        acc = r10(acc + v)
        blk.first = b0 if blk.first is None else min(blk.first, b0)
        blk.last = b0 if blk.last is None else max(blk.last, b0)

    def recompute_all() -> None:
        nonlocal acc, Q, Gc
        acc = np.zeros(N_STATS)
        Q = np.zeros((len(GROUPS), 3))
        Gc = 0
        for bb in ring:
            acc += bb.vec
            if bb.closed:
                Q += bb.terms
                Gc += 1

    for t in range(N):
        n_iss = n_res = n_disc = 0
        upd = False
        if eng[t]:
            # ---------------- E2: resolve
            if outcomes is None:
                while True:
                    while queue and resolved_flag[queue[0]]:
                        queue.popleft()
                    if not queue:
                        break
                    i = queue[0]
                    b0 = int(P["bar0"][i])
                    if t - b0 < H:
                        break
                    queue.popleft()
                    resolved_flag[i] = True
                    lag = t - b0 - H
                    P["resBar"][i] = t
                    P["lagRef"][i] = lag
                    in_hole = (hole_cum[b0 + H + 1] - hole_cum[b0 + 1]) > 0
                    late = lag > int(p["late_max"])
                    st = (LATE if late else HOLE if in_hole else KEPT) if p["late_first"] else \
                        (HOLE if in_hole else LATE if late else KEPT)
                    P["status"][i] = st
                    if st != KEPT:
                        cnt["discLate" if st == LATE else "discHole"] += 1
                        n_disc += 1
                        continue
                    due = b0 + H
                    if int(P["side"][i]) > 0:
                        y = int(_gt(hi_bf[due], P["P"][i], cmpm)[0])
                        y1 = int(_gt(hi_o1[due], P["P"][i], cmpm)[0])
                    else:
                        y = int(_lt(lo_bf[due], P["P"][i], cmpm)[0])
                        y1 = int(_lt(lo_o1[due], P["P"][i], cmpm)[0])
                    P["y"][i] = y
                    P["yO1"][i] = y1
                    add_record(i, t)
                    n_res += 1
            else:
                for (row, st, yv) in out_by_bar.get(t, []):
                    i = probe_of_issue_row.get(row)
                    if i is None or resolved_flag[i]:
                        continue
                    resolved_flag[i] = True
                    b0 = int(P["bar0"][i])
                    if t - b0 < H:
                        cnt["earlyResolution"] += 1
                    P["resBar"][i] = t
                    P["lagRef"][i] = t - b0 - H
                    P["status"][i] = st
                    if st != KEPT:
                        cnt["discLate" if st == LATE else "discHole"] += 1
                        n_disc += 1
                        continue
                    P["y"][i] = yv
                    P["yO1"][i] = yv
                    add_record(i, t)
                    n_res += 1
            # close (D2)
            ht = head_tau()
            for bb in ring:
                if bb.closed:
                    continue
                end = (bb.idx + 1) * Wt
                if tau[t] >= end and (ht is None or ht >= end):
                    bb.closed = True
                    bb.closed_bar = t
                    terms = _block_terms(bb.vec)
                    bb.terms = r10(terms)
                    Q = r10(Q + terms)
                    Gc += 1
                    blocks_log[bb.ordinal]["closed"] = t
                    if p["recompute_at_close"]:
                        recompute_all()
            # evict closed blocks that left the window (D3)
            while ring and ring[0].closed and t - int(ring[0].last) > W_cal:
                old = ring.pop(0)
                remove_block(old)
                cnt["evictWin"] += 1
                blocks_log[old.ordinal]["evicted"] = t
                blocks_log[old.ordinal]["why"] = "window"
            # slope refresh (D6)
            sr = p["slope_refresh"]
            if sr == "every" or (sr == "tau50" and tau[t] % TAU_SLOPE == 0) or (sr == "bar50" and t % TAU_SLOPE == 0):
                L = acc[I_LOGIT:I_LOGIT + 3 * LOGIT_BINS].reshape(LOGIT_BINS, 3)
                slope = irls_slope(L[:, 0], L[:, 1], L[:, 2])
            # OE50 + gate (D5)
            if n_res > 0 or p["update_on"] == "every":
                upd = True
                upd_count += 1
                nb = acc[I_BUCKET:I_BUCKET + 3 * NB].reshape(NB, 3)
                shifts_raw, shifts = oe50_shifts(nb[:, 0], nb[:, 1], nb[:, 2], pav=p["pav"])
                firsts = [bb.first for bb in ring if bb.first is not None]
                lasts = [bb.last for bb in ring if bb.last is not None]
                span = float(max(lasts) - min(firsts)) if firsts else 0.0
                eb = None
                if p["ebar_source"] == "closed":
                    eb = np.zeros((len(GROUPS), 2))
                    for bb in ring:
                        if bb.closed:
                            for gi, (_, i_n, i_s) in enumerate(GROUPS):
                                eb[gi, 0] += bb.vec[i_n]
                                eb[gi, 1] += bb.vec[i_s]
                gate = evaluate_gate(acc, Q, Gc, span=span, g_t=terc[t], s_t=int(sess[t]),
                                     sess_applies=sess_applies, slope=slope, prev_on=k4_on, ebar_closed=eb)
                k4_on = gate["k4On"]
                V0 = group_variance(Gc, Q[GI["prior0"], 0], Q[GI["prior0"], 1], Q[GI["prior0"], 2],
                                    float(acc[I_S0]), float(acc[I_N]))
                drift = drift_step(drift, float(acc[I_N]), float(acc[I_S0]), V0)
                pb = acc[I_PBIN:I_PBIN + 3 * ECE_BINS].reshape(ECE_BINS, 3)
                ece, ece_floor = ece_readout(pb[:, 0], pb[:, 1], pb[:, 2], gate["deff"])
                gate.update({"S0": float(acc[I_S0]), "V0": V0, "drift": drift, "ece": ece, "eceFloor": ece_floor,
                             "eceShown": bool(acc[I_N] >= ECE_MIN_N and span >= ECE_MIN_SPAN)})
                gate_rows.append({"bar": t, "time": int(t_ms[t]), **{k: gate[k] for k in (
                    "n", "k", "S", "V", "deff", "citl", "hw", "G", "span", "distinct", "a", "c", "d", "e", "e2", "f",
                    "on_now", "k4On", "bits", "slope_b", "S0", "V0", "drift", "ece", "eceFloor", "eceShown",
                    "n_g", "S_g", "V_g", "n_s", "S_s", "V_s", "n_sel", "S_sel", "V_sel")},
                    "terc": terc[t], "sess": int(sess[t]), **{f"shift{b + 1}": float(shifts[b]) for b in range(NB)}})
            # ---------------- E15: issue
            if warm[t] and tau[t] % S_p == 0:
                new: List[Dict[str, Any]] = []
                if issuer is not None:
                    new = issuer(t, shifts.copy())
                elif t in issues_by_bar:
                    g_ = issues_by_bar[t]
                    new = g_.to_dict("records")
                    for rr, row in zip(g_.index.tolist(), new):
                        row["_row"] = rr
                for rec in new:
                    if p["queue_cap"] is not None and len(queue) >= int(p["queue_cap"]):
                        cnt["queueCapDrops"] += 1
                        continue
                    i = len(P["bar0"])
                    b = int(rec["b"])
                    sh = float(shifts[b - 1]) if 1 <= b <= NB else math.nan
                    pdc = float(p_disp([rec["pPrior"]], [sh])[0]) if sh == sh else math.nan
                    P["bar0"].append(t)
                    P["time0"].append(int(t_ms[t]))
                    P["tau0"].append(int(tau[t]))
                    P["side"].append(int(rec["side"]))
                    P["b"].append(b)
                    P["key"].append(str(rec.get("key", "")))
                    P["P"].append(float(rec["P"]))
                    P["d"].append(float(rec["d"]))
                    P["pDisp"].append(float(rec["pDisp"]) if "pDisp" in rec and rec["pDisp"] == rec["pDisp"]
                                      else pdc)
                    P["pPrior"].append(float(rec["pPrior"]))
                    gg = rec.get("g", math.nan)
                    P["g"].append(int(gg) if gg == gg and gg is not None and int(gg) in (0, 1, 2) else -1)
                    P["s"].append(int(rec.get("s", sess[t])))
                    P["role"].append(int(rec.get("role", 0)))
                    P["resBar"].append(-1)
                    P["status"].append(PENDING)
                    P["y"].append(-1)
                    P["yO1"].append(-1)
                    P["lagRef"].append(-1)
                    P["pDispCheck"].append(pdc)
                    P["shiftAtIssue"].append(sh)
                    resolved_flag.append(False)
                    queue.append(i)
                    if "_row" in rec:
                        probe_of_issue_row[int(rec["_row"])] = i
                    n_iss += 1
            while queue and resolved_flag[queue[0]]:
                queue.popleft()
            cnt["queueMax"] = max(cnt["queueMax"], sum(1 for j in queue if not resolved_flag[j]))
        # ---------------- per-bar state (carried on non-engine bars)
        n, S, SV = float(acc[I_N]), float(acc[I_S]), float(acc[I_SV])
        V = group_variance(Gc, Q[0, 0], Q[0, 1], Q[0, 2], S, n)
        cols["engine"][t] = 1.0 if eng[t] else 0.0
        cols["warm"][t] = 1.0 if warm[t] else 0.0
        cols["tau"][t] = tau[t]
        cols["terc"][t] = terc[t]
        cols["sess"][t] = sess[t]
        cols["issued"][t] = n_iss
        cols["resolved"][t] = n_res
        cols["discarded"][t] = n_disc
        cols["pend"][t] = sum(1 for j in queue if not resolved_flag[j])
        cols["nBlk"][t] = len(ring)
        cols["G"][t] = Gc
        cols["n"][t] = n
        cols["k"][t] = float(acc[I_K])
        cols["S"][t] = S
        cols["SV"][t] = SV
        cols["V"][t] = V
        cols["deff"][t] = deff_of(V, SV)
        cols["citl"][t] = S / n if n > 0 else math.nan
        cols["hw"][t] = u_cs(V) / n if n > 0 and V == V else math.nan
        firsts = [bb.first for bb in ring if bb.first is not None]
        lasts = [bb.last for bb in ring if bb.last is not None]
        cols["span"][t] = float(max(lasts) - min(firsts)) if firsts else 0.0
        cols["distinct"][t] = float(acc[I_DISTINCT])
        cols["discLate"][t] = cnt["discLate"]
        cols["discHole"][t] = cnt["discHole"]
        cols["disc"][t] = cnt["discLate"] + 1000 * cnt["discHole"]
        cols["evictWin"][t] = cnt["evictWin"]
        cols["evictFull"][t] = cnt["evictFull"]
        cols["evict"][t] = cnt["evictWin"] + 100000 * cnt["evictFull"]
        cols["upd"][t] = 1.0 if upd else 0.0
        cols["k4On"][t] = 1.0 if k4_on else 0.0
        cols["driftFired"][t] = 1.0 if drift else 0.0
        cols["slopeB"][t] = slope.get("b", math.nan)
        cols["slopeOk"][t] = 1.0 if slope.get("ok") else 0.0
        for b in range(NB):
            cols[f"shift{b + 1}"][t] = shifts[b]
            cols[f"shiftRaw{b + 1}"][t] = shifts_raw[b]
        if gate:
            cols["gateBits"][t] = gate["bits"]
            for k_ in ("a", "c", "d", "e", "e2", "f"):
                cols[k_][t] = 1.0 if gate[k_] else 0.0
            for k_, src in (("S0", "S0"), ("V0", "V0"), ("ece", "ece"), ("eceFloor", "eceFloor"),
                            ("n_g", "n_g"), ("S_g", "S_g"), ("V_g", "V_g"), ("n_s", "n_s"), ("S_s", "S_s"),
                            ("V_s", "V_s"), ("n_sel", "n_sel"), ("S_sel", "S_sel"), ("V_sel", "V_sel")):
                cols[k_][t] = gate[src]
            cols["eceShown"][t] = 1.0 if gate["eceShown"] else 0.0
        else:
            cols["gateBits"][t] = 0.0
    perbar = pd.DataFrame({"time": t_ms})
    for c in PERBAR_COLUMNS:
        if c != "time":
            perbar[c] = cols[c]
    for c in ("engine", "warm", "tau", "issued", "resolved", "discarded", "pend", "nBlk", "G", "n", "k", "distinct",
              "discLate", "discHole", "disc", "evictWin", "evictFull", "evict", "upd", "gateBits", "k4On", "a", "c",
              "d", "e", "e2", "f", "slopeOk", "driftFired", "eceShown", "sess"):
        perbar[c] = perbar[c].fillna(0).astype(np.int64)
    probes = pd.DataFrame({c: P[c] for c in PROBE_COLUMNS})
    probes["yO1"] = P["yO1"]
    probes["lag"] = P["lagRef"]
    probes["pDispCheck"] = P["pDispCheck"]
    probes["shiftAtIssue"] = P["shiftAtIssue"]
    blocks = pd.DataFrame(blocks_log)
    diag = {"counters": cnt, "updates": upd_count, "gate_rows": gate_rows, "final": {
        "k4On": k4_on, "drift": drift, "shifts": shifts.tolist(), "shifts_raw": shifts_raw.tolist(),
        "slope": slope, "ring": len(ring), "G": Gc}}
    return {"perbar": perbar, "probes": probes, "blocks": blocks, "diag": diag}


# =====================================================================================================================
# Path B: the brute-force recompute from the records (independent of the running sums)
# =====================================================================================================================
def _pathb_columns() -> List[str]:
    return ["n", "k", "S", "SV", "distinct"] + [f"{x}_{g[0]}" for g in GROUPS for x in ("N", "R")]


def window_bruteforce(probes: pd.DataFrame, tau: Any, engine: Any, consts: Mapping[str, Any]) -> pd.DataFrame:
    """Per-bar window statistics recomputed from the record list, without running sums and without the ring code.
    Blocks are rebuilt from the kept records (block = tau0 // W_blk_tau); per block, in closed form:
      created  = the resolution bar of its first record (D1);
      closed   = the first engine bar >= max(created, the last leave bar of ANY probe issued in the block, kept or
                 discarded) with tau >= (idx + 1) W_blk_tau (D2, literally "none of its probes is pending");
      evictWin = the first engine bar >= closed with bar - lastIssueBar > W_cal (D3);
      evictFull= the creation bar of the block that finds B_max blocks present (oldest present one leaves; a block
                 window-evicted on that same bar is still present, ARCH E2 order: add, close, evict).
    On every bar the member blocks (created <= t < eviction) give n, k, S, SV, the distinct issue bars, the span
    (D7) and per variance group (N, R) as per-block prefix sums over the records resolved by t; V and the group V's
    are G/(G-1) sum over the closed members of (R_g - N_g e)^2 with e = R/N over the window (D4).
    Assumes a block index is never re-created after a full-ring eviction of an open block (the agreement with
    path A flags it if it happens). probes: the stream with resBar / status / y (any source)."""
    W_cal = int(consts["W_cal"])
    Wt, B_max = int(consts["W_blk_tau"]), int(consts["B_max"])
    tau = np.asarray(tau, dtype=np.int64)
    eng = np.asarray(engine, dtype=bool)
    N = len(tau)
    pr = probes.reset_index(drop=True)
    st = pr["status"].to_numpy(dtype=np.int64)
    res = pr["resBar"].to_numpy(dtype=np.float64)
    tau0 = pr["tau0"].to_numpy(dtype=np.int64)
    blk_all = tau0 // Wt
    leave = np.where(st == PENDING, np.inf, res)
    kept = np.flatnonzero(st == KEPT)
    order = kept[np.argsort(res[kept], kind="stable")]          # resolution order, ties in issue order
    rb = blk_all[order]
    y = pr["y"].to_numpy(dtype=np.float64)[order]
    ph = pr["pDisp"].to_numpy(dtype=np.float64)[order]
    pp = pr["pPrior"].to_numpy(dtype=np.float64)[order]
    gg = pr["g"].to_numpy(dtype=np.int64)[order]
    ss = pr["s"].to_numpy(dtype=np.int64)[order]
    ro = pr["role"].to_numpy(dtype=np.int64)[order]
    b0 = pr["bar0"].to_numpy(dtype=np.int64)[order]
    rr = res[order].astype(np.int64)
    r = y - ph
    one = np.ones_like(r)
    gvals: Dict[str, Tuple[np.ndarray, np.ndarray]] = {"all": (one, r), "prior0": (one, y - pp),
                                                       "sel": ((ro == 1) * 1.0, r * (ro == 1))}
    for g in range(3):
        m = (gg == g) * 1.0
        gvals[f"g{g}"] = (m, r * m)
    for s in range(4):
        m = (ss == s) * 1.0
        gvals[f"s{s}"] = (m, r * m)
    names = [g[0] for g in GROUPS]
    # ---- blocks in creation order
    ub: List[int] = []
    seen: Dict[int, int] = {}
    for bid in rb.tolist():
        if bid not in seen:
            seen[bid] = len(ub)
            ub.append(bid)
    nbk = len(ub)
    bpos = np.array([seen[x] for x in rb.tolist()], dtype=np.int64)
    # records grouped by block (stable: keeps resolution order inside a block)
    grp = np.argsort(bpos, kind="stable")
    cnt_b = np.bincount(bpos, minlength=nbk) if nbk else np.zeros(0, np.int64)
    off = np.concatenate([[0], np.cumsum(cnt_b)]).astype(np.int64)
    rr_g, b0_g = rr[grp], b0[grp]
    # distinct issue bars per block: a record whose bar0 differs from the previous record of its block
    dist = np.ones(len(grp))
    if len(grp):
        same_blk = np.concatenate([[False], bpos[grp][1:] == bpos[grp][:-1]])
        same_bar = np.concatenate([[False], b0_g[1:] == b0_g[:-1]])
        dist[same_blk & same_bar] = 0.0
    cols = [one, y, r, ph * (1.0 - ph)]
    for nm in names:
        cols += [gvals[nm][0], gvals[nm][1]]
    X = np.column_stack(cols)[grp] if len(grp) else np.zeros((0, 4 + 2 * len(names)))
    X = np.column_stack([X[:, :4], dist, X[:, 4:]]) if len(grp) else np.zeros((0, 5 + 2 * len(names)))
    C = X.shape[1]
    # per-block prefix sums with a leading zero row per block (no cross-block cancellation)
    pref = np.zeros((len(grp) + nbk, C))
    off2 = off + np.arange(nbk + 1)
    for k_ in range(nbk):
        a, b = off[k_], off[k_ + 1]
        pref[off2[k_] + 1: off2[k_] + 1 + (b - a)] = np.cumsum(X[a:b], axis=0)
    created = np.array([rr_g[off[k_]] for k_ in range(nbk)], dtype=np.int64)
    first = np.array([b0_g[off[k_]] for k_ in range(nbk)], dtype=np.int64)
    last_full = np.array([b0_g[off[k_ + 1] - 1] for k_ in range(nbk)], dtype=np.int64)
    # ---- closure (D2)
    next_eng = np.full(N + 1, N, dtype=np.int64)
    for i in range(N - 1, -1, -1):
        next_eng[i] = i if eng[i] else next_eng[i + 1]
    closed = np.full(nbk, N, dtype=np.int64)
    for k_, bid in enumerate(ub):
        lv = leave[blk_all == bid]
        ll = float(lv.max()) if len(lv) else -np.inf
        if not np.isfinite(ll):
            continue
        start = max(int(created[k_]), int(ll))
        cand = np.flatnonzero(eng[start:] & (tau[start:] >= (bid + 1) * Wt))
        if len(cand):
            closed[k_] = start + int(cand[0])
    # ---- window eviction (D3)
    ev_win = np.full(nbk, N, dtype=np.int64)
    for k_ in range(nbk):
        if closed[k_] >= N:
            continue
        t0 = max(int(closed[k_]), int(last_full[k_]) + W_cal + 1)
        if t0 < N:
            ev_win[k_] = int(next_eng[t0])
    # ---- ring-full eviction, in creation order
    ev_full = np.full(nbk, N, dtype=np.int64)
    present: List[int] = []
    for m_ in range(nbk):
        c_m = int(created[m_])
        present = [j for j in present if ev_win[j] >= c_m and ev_full[j] >= N]
        if len(present) >= B_max:
            ev_full[present[0]] = c_m
            present = present[1:]
        present.append(m_)
    evict = np.minimum(ev_win, ev_full)
    # ---- per bar
    outc = ["n", "k", "S", "SV", "G", "V", "nBlk", "distinct", "span"]
    out = {c: np.zeros(N) for c in outc}
    for nm in names[1:]:
        for x in ("n", "S", "V"):
            out[f"{x}_{nm}"] = np.zeros(N) if x != "V" else np.full(N, np.nan)
    out["V"][:] = np.nan
    gN = np.arange(len(names)) * 2 + 5
    keys = bpos[grp] * (N + 1) + rr_g if len(grp) else np.zeros(0, np.int64)
    blkTot = np.array([pref[off2[k_] + cnt_b[k_]] for k_ in range(nbk)]) if nbk else np.zeros((0, C))
    for t in range(N):
        mem = np.flatnonzero((created <= t) & (evict > t))
        if len(mem) == 0:
            continue
        c_ = np.searchsorted(keys, mem * (N + 1) + t, side="right") - off[mem]
        rows = pref[off2[mem] + c_]
        tot = rows.sum(axis=0)
        out["n"][t], out["k"][t], out["S"][t], out["SV"][t], out["distinct"][t] = tot[0], tot[1], tot[2], tot[3], \
            tot[4]
        out["nBlk"][t] = len(mem)
        has = c_ > 0
        if has.any():
            lastnow = b0_g[off[mem][has] + c_[has] - 1]
            out["span"][t] = float(lastnow.max() - first[mem][has].min())
        cl = mem[closed[mem] <= t]
        G = len(cl)
        out["G"][t] = G
        for gi, nm in enumerate(names):
            nn, sg = float(tot[gN[gi]]), float(tot[gN[gi] + 1])
            V = math.nan
            if G >= 2 and nn > 0:
                e = sg / nn
                V = G / (G - 1.0) * float(np.sum((blkTot[cl, gN[gi] + 1] - blkTot[cl, gN[gi]] * e) ** 2))
            if nm == "all":
                out["V"][t] = V
            else:
                out[f"n_{nm}"][t], out[f"S_{nm}"][t], out[f"V_{nm}"][t] = nn, sg, V
    df = pd.DataFrame(out)
    df.attrs["blocks"] = pd.DataFrame({"idx": ub, "created": created, "first": first, "last": last_full,
                                       "closed": closed, "evictWin": ev_win, "evictFull": ev_full})
    return df


# =====================================================================================================================
# Bars, the surrogate issuer, compute
# =====================================================================================================================
def _template_of(symbol: Optional[str]) -> Optional[str]:
    if not symbol or str(symbol).upper() not in s6.SYMBOL_PRESETS:
        return None
    return s6.template_for(s6.symbol_info(symbol))


def build_bars(df: pd.DataFrame, tf_ms: int, symbol: Optional[str], params: Optional[Mapping[str, Any]] = None,
               *, terc: Optional[Any] = None, hole: Optional[Any] = None) -> Dict[str, Any]:
    """Every per-bar input of M21 from the bars (refcommon.load output; row i = bar_index i): time, tau
    (ref_s3_atr.tau), engine = dataOK (ref_s3_atr.data_ok on ATR14 of m02_series), warm (bar >= 513), HOLE
    (hole_flags), tercile g (ref_s9_vol.compute 'terc'), session bucket, high/low/close, ATR14, lvr. terc / hole
    override the reference's own (e.g. the Pine's plots)."""
    p = _params(params)
    t = df["time"].to_numpy(dtype=np.int64)
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    m02 = s3.m02_series(h, l, c)
    A = m02["atr14"]
    eng = s3.data_ok(o, h, l, c, t, A, True, p["dataok_compare"])
    template = _template_of(symbol)
    hl_own = hole_flags(t, tf_ms, template, p["hole_rule"], float(p["hole_minutes"]))
    if terc is not None:
        g = _f(terc)
    elif p["terc_source"] == "s9":
        import ref_s9_vol as s9  # local: heavy (slot tables)
        g = s9.compute(df, int(tf_ms // 60_000) if tf_ms >= 60_000 else 1, symbol)["terc"].to_numpy(dtype=np.float64)
    else:
        g = np.full(len(t), np.nan)
    hl = hl_own if hole is None else np.asarray(np.nan_to_num(_f(hole), nan=0.0) != 0, dtype=bool)
    return {"time": t, "tau": s3.tau(t, tf_ms), "engine": eng, "warm": np.arange(len(t)) >= int(p["warm_bars"]),
            "hole": hl, "hole_own": hl_own, "terc": g, "sess": session_bucket(t), "open": o, "high": h, "low": l,
            "close": c, "atr14": A, "lvr": m02["lvr"], "template": template, "tf_ms": int(tf_ms)}


def surrogate_issuer(bars: Mapping[str, Any], H: int, research: np.ndarray, params: Optional[Mapping[str, Any]] = None
                     ) -> Callable[[int, np.ndarray], List[Dict[str, Any]]]:
    """F-45 on a SURROGATE pool (not APEX's candidate set): per side the rolling extremes
    up_L = ta.highest(high, L)[1], dn_L = ta.lowest(low, L)[1] (ref_s10_prior.surrogate_pool) for the lookbacks,
    deduplicated by price, Active when the issue bar has not traded through them (high <= up, low >= dn), d in
    [0.25, 6]; per side and bucket the nearest one is probed; role 1 = the side's nearest probed level (the best
    target: p_prior decreases with d). p_prior = ref_s10_prior.f_pPrior(d, lvr, research cell, H); pDisp =
    clamp(p_prior + shift_b) with the shifts as of this bar."""
    p = _params(params)
    pool = s10.surrogate_pool(bars["high"], bars["low"], bars["close"], bars["atr14"], p["surrogate_lookbacks"],
                              p["compare"])
    hi, lo = _f(bars["high"]), _f(bars["low"])
    lvr = _f(bars["lvr"])
    terc = _f(bars["terc"])
    sess = np.asarray(bars["sess"], dtype=np.int64)
    cmpm = p["compare"]

    def issue(t: int, shifts: np.ndarray) -> List[Dict[str, Any]]:
        recs: List[Dict[str, Any]] = []
        for side, lv_key, d_key, el_key in ((1, "lvlUp", "dUp", "eligUp"), (-1, "lvlDn", "dDn", "eligDn")):
            lv, dd, el = pool[lv_key][t], pool[d_key][t], pool[el_key][t]
            cand: Dict[float, float] = {}
            for k_ in range(len(lv)):
                if not el[k_] or lv[k_] != lv[k_]:
                    continue
                if side > 0 and bool(_gt(hi[t], lv[k_], cmpm)[0]):
                    continue
                if side < 0 and bool(_lt(lo[t], lv[k_], cmpm)[0]):
                    continue
                cand[float(lv[k_])] = float(dd[k_])
            if not cand:
                continue
            prices = np.array(list(cand.keys()))
            dists = np.array(list(cand.values()))
            bk = bucket_of(dists, cmpm)
            best_d = float(dists[bk > 0].min()) if (bk > 0).any() else math.nan
            for b in range(1, NB + 1):
                m = bk == b
                if not m.any():
                    continue
                j = np.flatnonzero(m)[np.argmin(dists[m])]
                d = float(dists[j])
                pr = float(s10.f_pPrior([d], [lvr[t]], [bool(research[t])], H, p["phi"])[0])
                recs.append({"side": side, "b": b, "P": float(prices[j]), "d": d, "pPrior": pr,
                             "pDisp": float(p_disp([pr], [shifts[b - 1]])[0]),
                             "g": terc[t], "s": int(sess[t]), "role": 1 if d == best_d else 0,
                             "key": f"{side:+d}@{prices[j]!r}"})
        return recs

    issue.pool = pool  # type: ignore[attr-defined]
    return issue


def compute(df: pd.DataFrame, tf_ms: int, symbol: Optional[str], params: Optional[Mapping[str, Any]] = None
            ) -> Dict[str, Any]:
    """The whole M21 chain on the surrogate stream of `df`: build_bars, horizon_constants, run_engine (path A),
    resolve_probes (brute force), window_bruteforce (path B). Returns run_engine's dict plus "bars", "consts",
    "brute", "resolution" and "agreement" (path A vs path B, brute force vs O(1) read)."""
    p = _params(params)
    tf_s = int(tf_ms // 1000)
    H = int(p["H"]) if p["H"] is not None else s10.auto_horizon(tf_s, p["style"])
    bars = build_bars(df, tf_ms, symbol, p)
    consts = horizon_constants(H, tf_s, bars["template"], W_cal=p["W_cal"], rho=p["rho_tpl"],
                               bars_per_day=p["bars_per_day"])
    const = s3.symbol_constants(symbol, tf_ms)
    cls = const.get("assetClass") or "OTHER"
    static_res = s10.prior_cell_static(cls, tf_s, H)
    research = s10.prior_cell(static_res, bars["lvr"]).astype(bool)
    issuer = surrogate_issuer(bars, H, research, p)
    t0 = _time.time()
    run = run_engine(bars, consts, p, issuer=issuer)
    t_engine = _time.time() - t0
    run["bars"] = bars
    run["consts"] = consts
    run["cell_research"] = bool(static_res)
    run["assetClass"] = cls
    res = resolve_probes(run["probes"], bars["high"], bars["low"], bars["engine"], bars["hole"], H,
                         late_max=p["late_max"], compare=p["compare"], window=p["window"], late_first=p["late_first"])
    run["resolution"] = res
    t1 = _time.time()
    brute = window_bruteforce(run["probes"], bars["tau"], bars["engine"], consts)
    run["brute"] = brute
    run["agreement"] = agreement(run["perbar"], brute, run["probes"], res)
    run["timing"] = {"engine_s": round(t_engine, 2), "bruteforce_s": round(_time.time() - t1, 2)}
    return run


def _maxrel(a: np.ndarray, b: np.ndarray) -> Tuple[int, float]:
    a, b = _f(a), _f(b)
    na = np.isnan(a) != np.isnan(b)
    both = ~np.isnan(a) & ~np.isnan(b)
    rel = np.abs(a[both] - b[both]) / np.maximum(1.0, np.abs(b[both]))
    return int(na.sum()) + int((rel > 1e-9).sum()), float(rel.max()) if len(rel) else 0.0


def agreement(perbar: pd.DataFrame, brute: pd.DataFrame, probes: pd.DataFrame, res: pd.DataFrame) -> Dict[str, Any]:
    """Path A (running sums, ring) vs path B (direct recompute) on every bar, and the engine's own resolution vs
    resolve_probes() (status, resolution bar, y) and the brute force vs the O(1) read."""
    out: Dict[str, Any] = {}
    for c in ("n", "k", "S", "SV", "V", "G", "nBlk", "distinct", "span"):
        bad, mx = _maxrel(perbar[c].to_numpy(dtype=np.float64), brute[c].to_numpy(dtype=np.float64))
        out[c] = {"mismatches": bad, "max_rel": mx}
    for gname in ("g0", "g1", "g2", "s0", "s1", "s2", "s3", "sel", "prior0"):
        pass
    pr = probes.reset_index(drop=True)
    out["status_mismatch"] = int((pr["status"].to_numpy() != res["status"].to_numpy()).sum())
    kept = res["status"].to_numpy() == KEPT
    out["resbar_mismatch"] = int((pr["resBar"].to_numpy()[kept] != res["resBar"].to_numpy()[kept]).sum())
    out["y_mismatch"] = int((pr["y"].to_numpy()[kept] != res["y"].to_numpy()[kept]).sum())
    out["y_bf_vs_o1"] = int((res["y"].to_numpy()[kept] != res["yO1"].to_numpy()[kept]).sum())
    out["ok"] = all(v["mismatches"] == 0 for k, v in out.items() if isinstance(v, dict)) and \
        out["status_mismatch"] == 0 and out["resbar_mismatch"] == 0 and out["y_mismatch"] == 0
    return out


# =====================================================================================================================
# Summary
# =====================================================================================================================
def _first_bar(mask: np.ndarray) -> Optional[int]:
    idx = np.flatnonzero(mask)
    return int(idx[0]) if len(idx) else None


def summarize(df: pd.DataFrame, run: Mapping[str, Any]) -> Dict[str, Any]:
    pb, pr, c = run["perbar"], run["probes"], run["consts"]
    inp = df.attrs.get("input", {})
    st = pr["status"].to_numpy()
    kept = st == KEPT
    gr = pd.DataFrame(run["diag"]["gate_rows"])
    s: Dict[str, Any] = {
        "input": {k: inp.get(k) for k in ("path", "sha256", "bars", "skip", "rows", "first_time_iso",
                                          "last_time_iso")},
        "consts": c, "cell_research": run.get("cell_research"), "assetClass": run.get("assetClass"),
        "bars": int(len(pb)), "engine_bars": int(pb["engine"].sum()), "hole_bars": int(np.sum(run["bars"]["hole"])),
        "probes": {"issued": int(len(pr)), "issue_bars": int(pr["bar0"].nunique()) if len(pr) else 0,
                   "kept": int(kept.sum()), "late": int((st == LATE).sum()), "hole": int((st == HOLE).sum()),
                   "pending_end": int((st == PENDING).sum()),
                   "per_issue_bar": round(float(len(pr) / max(1, pr["bar0"].nunique())), 3) if len(pr) else 0.0,
                   "hit_rate": round(float(pr.loc[kept, "y"].mean()), 4) if kept.any() else None,
                   "mean_pDisp": round(float(pr.loc[kept, "pDisp"].mean()), 4) if kept.any() else None,
                   "mean_pPrior": round(float(pr.loc[kept, "pPrior"].mean()), 4) if kept.any() else None,
                   "by_bucket": {int(b): {"n": int(len(g_)), "hit": round(float(g_["y"].mean()), 4),
                                          "pPrior": round(float(g_["pPrior"].mean()), 4)}
                                 for b, g_ in pr[kept].groupby("b")},
                   "role1": int(pr["role"].sum()), "queue_max": run["diag"]["counters"]["queueMax"]},
        "ring": {"max_blocks": int(pb["nBlk"].max()) if len(pb) else 0, "B_max": c["B_max"],
                 "max_floats": int(pb["nBlk"].max()) * STRIDE if len(pb) else 0,
                 "blocks_created": int(len(run["blocks"])), "evictWin": int(pb["evictWin"].iloc[-1]),
                 "evictFull": int(pb["evictFull"].iloc[-1]), "max_G": int(pb["G"].max())},
        "window_end": {k: (None if pb[k].iloc[-1] != pb[k].iloc[-1] else float(pb[k].iloc[-1]))
                       for k in ("n", "k", "S", "SV", "V", "deff", "citl", "hw", "G", "span", "distinct")},
        "shifts_end": run["diag"]["final"]["shifts"], "shifts_raw_end": run["diag"]["final"]["shifts_raw"],
        "slope_end": run["diag"]["final"]["slope"],
        "gate": {"updates": int(len(gr))},
        "agreement": run.get("agreement"), "timing": run.get("timing"),
    }
    if len(gr):
        s["gate"].update({
            "k4On_share": round(float(gr["k4On"].mean()), 4),
            "first_k4On_bar": _first_bar(gr["k4On"].to_numpy(dtype=bool)) and int(gr["bar"].iloc[
                _first_bar(gr["k4On"].to_numpy(dtype=bool))]),
            "clause_share": {k: round(float(gr[k].mean()), 4) for k in ("a", "c", "d", "e", "e2", "f")},
            "first_bar": {k: (None if _first_bar(gr[k].to_numpy(dtype=bool)) is None
                              else int(gr["bar"].iloc[_first_bar(gr[k].to_numpy(dtype=bool))]))
                          for k in ("a", "c", "d", "e", "e2", "f", "k4On")},
            "deff_end": None if gr["deff"].iloc[-1] != gr["deff"].iloc[-1] else round(float(gr["deff"].iloc[-1]), 3),
            "deff_q": {q: round(float(np.nanquantile(gr["deff"], q)), 3) for q in (0.1, 0.5, 0.9)}
            if gr["deff"].notna().any() else {},
            "drift_fired_share": round(float(gr["drift"].mean()), 4),
            "ece_end": None if gr["ece"].iloc[-1] != gr["ece"].iloc[-1] else round(float(gr["ece"].iloc[-1]), 4),
            "eceFloor_end": None if gr["eceFloor"].iloc[-1] != gr["eceFloor"].iloc[-1]
            else round(float(gr["eceFloor"].iloc[-1]), 4),
            "slope_q": {q: round(float(np.nanquantile(gr["slope_b"], q)), 3) for q in (0.1, 0.5, 0.9)}
            if gr["slope_b"].notna().any() else {},
            "timeline": _timeline(gr),
        })
    return s


def _timeline(gr: pd.DataFrame, parts: int = 8) -> List[Dict[str, Any]]:
    """Clause availability over time: shares per equal slice of the gate evaluations (P6-P1 preview)."""
    out = []
    n = len(gr)
    for i in range(parts):
        a, b = i * n // parts, (i + 1) * n // parts
        if b <= a:
            continue
        g_ = gr.iloc[a:b]
        out.append({"bars": [int(g_["bar"].iloc[0]), int(g_["bar"].iloc[-1])],
                    **{k: round(float(g_[k].mean()), 3) for k in ("a", "c", "d", "e", "e2", "f", "k4On")},
                    "n_end": int(g_["n"].iloc[-1]),
                    "deff_med": None if not g_["deff"].notna().any() else round(float(g_["deff"].median()), 2)})
    return out


# =====================================================================================================================
# The probe stream: alert transport, canonical CSV
# =====================================================================================================================
_FLOAT_FMT = "#.################"


def parse_alert_stream(alerts: Sequence[Mapping[str, Any]], times: Sequence[int], tf_ms: int
                       ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Parse the S12P alert messages of a run_pinets.mjs --out JSON into the canonical probe table (PROBE_COLUMNS,
    issue order) plus the optional O (shifts) and Q (gate) records. Errors are collected, not raised."""
    times = list(times)
    issues: List[Dict[str, Any]] = []
    outs: Dict[Tuple[int, int, int], List[Tuple[int, int, int]]] = collections.defaultdict(list)
    shifts: List[Dict[str, Any]] = []
    gates: List[Dict[str, Any]] = []
    errors: List[str] = []
    n_msg = 0
    for e in alerts:
        msg = str(e.get("message", ""))
        if not msg.startswith(ALERT_TAG + "|"):
            continue
        n_msg += 1
        parts = msg.split("|")
        if len(parts) < 4 or parts[1] != "v1":
            errors.append(f"bad header {msg[:60]!r}")
            continue
        try:
            bar = int(parts[2])
        except ValueError:
            errors.append(f"bad bar {msg[:60]!r}")
            continue
        if "bar_index" in e and int(e["bar_index"]) != bar:
            errors.append(f"alert bar_index {e['bar_index']} != message bar {bar}")
        for rec in [x for x in parts[3].split(";") if x]:
            f = rec.split(",")
            try:
                if f[0] == "I" and len(f) >= 10:
                    issues.append({"bar0": bar, "time0": int(times[bar]), "tau0": int(times[bar]) // int(tf_ms),
                                   "side": int(f[1]), "b": int(f[2]), "key": f[10] if len(f) > 10 else "",
                                   "P": float(f[3]), "d": float(f[4]), "pDisp": float(f[5]), "pPrior": float(f[6]),
                                   "g": int(f[7]), "s": int(f[8]), "role": int(f[9])})
                elif f[0] == "R" and len(f) >= 5:
                    outs[(int(f[1]), int(f[2]), int(f[3]))].append((bar, KEPT, int(f[4])))
                elif f[0] == "X" and len(f) >= 5:
                    outs[(int(f[1]), int(f[2]), int(f[3]))].append((bar, int(f[4]), -1))
                elif f[0] == "O" and len(f) >= 8:
                    shifts.append({"bar": bar, **{f"shift{b}": float(f[b]) for b in range(1, 8)}})
                elif f[0] == "Q" and len(f) >= 5:
                    gates.append({"bar": bar, "bits": int(float(f[1])), "k4On": int(float(f[2])),
                                  "deff": float(f[3]), "bhat": float(f[4])})
                else:
                    errors.append(f"bar {bar}: unknown record {rec[:40]!r}")
            except (ValueError, IndexError) as ex:
                errors.append(f"bar {bar}: {rec[:40]!r}: {ex}")
    pr = pd.DataFrame(issues, columns=[c for c in PROBE_COLUMNS if c not in ("resBar", "status", "y")])
    pr["resBar"], pr["status"], pr["y"] = -1, PENDING, -1
    seen = set()
    for i in range(len(pr)):
        key = (int(pr.at[i, "bar0"]), int(pr.at[i, "side"]), int(pr.at[i, "b"]))
        if key in seen:
            errors.append(f"duplicate issue {key}")
        seen.add(key)
        ev = outs.get(key, [])
        if len(ev) > 1:
            errors.append(f"probe {key}: {len(ev)} outcome records")
        if ev:
            pr.at[i, "resBar"], pr.at[i, "status"], pr.at[i, "y"] = ev[0]
    orphan = [k for k in outs if k not in seen]
    if orphan:
        errors.append(f"{len(orphan)} outcome records without an issue, first {orphan[:3]}")
    return pr, {"messages": n_msg, "shifts": pd.DataFrame(shifts), "gates": pd.DataFrame(gates), "errors": errors}


def _num16(x: float) -> str:
    """str.tostring(x, "#.################") as PineTS prints it: at most 16 fractional digits, no trailing zeros."""
    s_ = f"{float(x):.16f}".rstrip("0").rstrip(".")
    return "0" if s_ in ("-0", "") else s_


def format_alert_stream(probes: pd.DataFrame, shifts: Optional[pd.DataFrame] = None) -> List[Dict[str, Any]]:
    """The S12P alert events (run_pinets.mjs JSON "alerts" entries) for a probe table with resBar / status / y: per
    bar the O record (if `shifts` has a row for the bar: columns bar, shift1..7), the R / X records of the probes
    resolved on it (in issue order) and the I records issued on it, in the E2-then-E15 order of the Pine. This is the
    format the S12 writer must emit (usage card §2.1); tests use it to build synthetic harness JSON."""
    ev: Dict[int, List[str]] = collections.defaultdict(list)
    pr = probes.reset_index(drop=True)
    for i in range(len(pr)):
        st, rb = int(pr.at[i, "status"]), int(pr.at[i, "resBar"])
        if st == PENDING or rb < 0:
            continue
        key = f"{int(pr.at[i, 'bar0'])},{int(pr.at[i, 'side'])},{int(pr.at[i, 'b'])}"
        ev[rb].append(f"R,{key},{int(pr.at[i, 'y'])}" if st == KEPT else f"X,{key},{st}")
    if shifts is not None:
        for _, row in shifts.iterrows():
            ev[int(row["bar"])].append("O," + ",".join(_num16(row[f"shift{b}"]) for b in range(1, 8)))
    for i in range(len(pr)):
        g = pr.at[i, "g"]
        g = -1 if g is None or g != g or int(g) not in (0, 1, 2) else int(g)
        ev[int(pr.at[i, "bar0"])].append(
            f"I,{int(pr.at[i, 'side'])},{int(pr.at[i, 'b'])},{_num16(pr.at[i, 'P'])},{_num16(pr.at[i, 'd'])},"
            f"{_num16(pr.at[i, 'pDisp'])},{_num16(pr.at[i, 'pPrior'])},{g},{int(pr.at[i, 's'])},"
            f"{int(pr.at[i, 'role'])}")
    out = []
    for bar in sorted(ev):
        out.append({"type": "alert", "id": "alert_0", "message": f"{ALERT_TAG}|v1|{bar}|" + ";".join(ev[bar]) + ";",
                    "freq": "all", "bar_index": bar})
    return out


def write_probe_csv(probes: pd.DataFrame, path: str, meta: Mapping[str, Any]) -> Dict[str, Any]:
    """Write the canonical probe CSV (PROBE_COLUMNS, issue order; deterministic gzip) and <stem>.meta.json with
    the input record(s) and the output SHA-256 (refcommon.write_outputs needs one row per bar, a probe table has
    up to 14 rows per bar, so this writer mirrors its provenance fields)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    df = probes[[c for c in PROBE_COLUMNS if c in probes.columns] +
                [c for c in probes.columns if c not in PROBE_COLUMNS]]
    comp = {"method": "gzip", "mtime": 0, "compresslevel": 6} if path.endswith(".gz") else None
    df.to_csv(path, index=False, compression=comp, lineterminator="\n", na_rep="")
    side = {"schema": "apex-phase5-ref-probes/1", "output": {"path": os.path.relpath(os.path.abspath(path), REPO),
                                                              "sha256": rc.sha256_file(path), "rows": int(len(df)),
                                                              "columns": list(df.columns)},
            "command": {"argv": list(sys.argv), "executable": sys.executable},
            "git": rc.git_info(), "env": rc.env_info()}
    for k, v in meta.items():
        side[k] = v
    with open(rc.sidecar_path(path), "w") as f:
        json.dump(rc._jsonable(side), f, indent=2)
        f.write("\n")
    return side


def read_probe_csv(path: str) -> pd.DataFrame:
    """Read a canonical probe CSV (exact doubles; empty cells -> na)."""
    df = pd.read_csv(path, keep_default_na=False, na_values=[""], **rc._EXACT_CSV)
    miss = [c for c in ("bar0", "side", "b", "P", "d", "pDisp", "pPrior") if c not in df.columns]
    if miss:
        raise ValueError(f"{path}: missing columns {miss}")
    for c, dflt in (("g", -1), ("s", 3), ("role", 0), ("resBar", -1), ("status", PENDING), ("y", -1), ("key", "")):
        if c not in df.columns:
            df[c] = dflt
    for c in ("bar0", "side", "b", "g", "s", "role", "resBar", "status", "y"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(-1).astype(np.int64)
    return df


# =====================================================================================================================
# check: the S12 behavioural acceptance on a PineTS run
# =====================================================================================================================
def _read_json(path: str) -> Dict[str, Any]:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        return json.load(f)


def _tf_from_meta(tf: Any) -> int:
    return s3.tf_ms_of(tf)


def _symbol_from_tickerid(tid: Optional[str]) -> Optional[str]:
    if not tid:
        return None
    for k, v in s6.SYMBOL_PRESETS.items():
        if v.get("tickerid") == tid:
            return k
    return None


def _plot_title(plots: Mapping[str, Any], t: str, exact: bool) -> Optional[str]:
    """The run's plot title for the listed title t: t itself, else (unless exact) the one title whose text before
    " [" equals t, so a tagged title "PARITY S12 n [L1]" (ARCH §7.2 L-TAG; BUILD_PLAN S12 L435) answers to the listed
    "PARITY S12 n". Two tagged titles with the same text are an error (ambiguous)."""
    if t in plots:
        return t
    if exact:
        return None
    hits = [k for k in plots if " [" in k and k.split(" [", 1)[0] == t]
    if len(hits) > 1:
        raise ValueError(f"ambiguous plot title {t!r}: {hits}")
    return hits[0] if hits else None


def _plot(run: Mapping[str, Any], titles: Sequence[str], exact: bool = False
          ) -> Tuple[Optional[str], Optional[np.ndarray]]:
    """The first listed title found in the run (exact title first, then a tagged title whose text before " ["
    equals it; exact=True turns the tag match off, as for --hole-from / --terc-from, which take a full title)."""
    plots = run.get("plots", {})
    for t in titles:
        k = _plot_title(plots, t, exact)
        if k is not None:
            return k, np.array([np.nan if v is None else (1.0 if v is True else 0.0 if v is False else float(v))
                                for v in plots[k]], dtype=np.float64)
    return None, None


def check(pinets: str, *, data: Optional[str] = None, probes_csv: Optional[str] = None, bars: Optional[int] = None,
          skip: Optional[int] = None, symbol: Optional[str] = None, tf: Optional[str] = None,
          params: Optional[Mapping[str, Any]] = None, hole_from: Optional[str] = None,
          terc_from: Optional[str] = None, show: int = 20, tol: float = 1e-9) -> Dict[str, Any]:
    """The S12 acceptance on a run_pinets.mjs --out JSON (plots + S12P alerts) or on a canonical probe CSV.
    1 issue schedule: every I record on an engine bar >= 513 with tau mod S_p = 0; <= 1 per (side, b); b matches d;
      pDisp = clamp(pPrior + shift_b(t)) with the reference's shifts (1e-9).
    2 outcomes: resolution bar, status and y equal resolve_probes() for every probe (0 mismatches); no kept record
      before bar0 + H.
    3 per-bar plots n, k, S, V (+ optional) equal the recomputation from the EXPORTED stream: path A with the
      exported outcomes and path B (window_bruteforce); floats 1e-9 max(1, |ref|), counts exact; engine bars.
    hole_from / terc_from: a plot title whose values replace the reference's HOLE flags / tercile (e.g. the Pine
    twin's own HOLE rule); the reference's own values are compared and reported.
    tol: the float tolerance (VALIDATION_PLAN §1: 1e-9 max(1, |ref|)). With params pinets_store_round, path A
    emulates PineTS's 10-decimal store rounding and the plot verdict uses path A alone (path B stays exact and is
    reported)."""
    p = _params(params)
    run = _read_json(pinets)
    meta = run.get("meta", {})
    tf_ms = _tf_from_meta(tf if tf is not None else meta.get("chart_tf"))
    sym = symbol or _symbol_from_tickerid(meta.get("symbol"))
    data_path = data or meta.get("data")
    if data_path and not os.path.isabs(data_path) and not os.path.exists(data_path):
        data_path = os.path.join(REPO, data_path)
    sk = skip if skip is not None else int(meta.get("skip") or 0)
    times = np.asarray(run["times"], dtype=np.int64)
    end = bars if bars is not None else sk + len(times)
    df = rc.load(data_path, bars=end, skip=sk if sk else None)
    if len(df) != len(times) or not np.array_equal(df["time"].to_numpy(dtype=np.int64), times):
        raise ValueError(f"data rows ({len(df)}) do not match the PineTS bars ({len(times)}); pass --data/--skip")
    rep: Dict[str, Any] = {"pinets": os.path.abspath(pinets), "data": df.attrs["input"], "symbol": sym,
                           "tf_ms": tf_ms, "params": p}
    hole_title, hole_plot = _plot(run, [hole_from], exact=True) if hole_from else (None, None)
    terc_title, terc_plot = _plot(run, [terc_from], exact=True) if terc_from else (None, None)
    bars_ = build_bars(df, tf_ms, sym, p, hole=hole_plot, terc=terc_plot)
    tf_s = int(tf_ms // 1000)
    H = int(p["H"]) if p["H"] is not None else s10.auto_horizon(tf_s, p["style"])
    consts = horizon_constants(H, tf_s, bars_["template"], W_cal=p["W_cal"], rho=p["rho_tpl"],
                               bars_per_day=p["bars_per_day"])
    rep["consts"] = consts
    if hole_plot is not None:
        rep["hole_vs_own"] = {"title": hole_title, "differs": int(np.sum(bars_["hole"] != bars_["hole_own"])),
                              "pine": int(bars_["hole"].sum()), "own": int(bars_["hole_own"].sum())}
    # ---- the stream
    if probes_csv:
        pr = read_probe_csv(probes_csv)
        if "time0" not in pr.columns or pr["time0"].isna().any():
            pr["time0"] = times[pr["bar0"].to_numpy()]
        pr["tau0"] = pr["time0"].astype(np.int64) // tf_ms
        sinfo = {"messages": None, "shifts": pd.DataFrame(), "gates": pd.DataFrame(), "errors": []}
    else:
        pr, sinfo = parse_alert_stream(run.get("alerts", []), times, tf_ms)
    rep["stream"] = {"messages": sinfo["messages"], "issued": int(len(pr)), "errors": sinfo["errors"][:show],
                     "n_errors": len(sinfo["errors"])}
    # ---- 1 issue schedule
    b0 = pr["bar0"].to_numpy(dtype=np.int64)
    sched_bad = ~(bars_["engine"][b0] & (b0 >= int(p["warm_bars"])) & (bars_["tau"][b0] % consts["S_p"] == 0)) \
        if len(pr) else np.zeros(0, bool)
    dup = pr.duplicated(["bar0", "side", "b"]).to_numpy() if len(pr) else np.zeros(0, bool)
    bk = bucket_of(pr["d"].to_numpy(), p["compare"]) if len(pr) else np.zeros(0, np.int64)
    bk_alt = bucket_of(pr["d"].to_numpy(), "raw" if p["compare"] == "tv9" else "tv9") if len(pr) else bk
    per_bar = pr.groupby("bar0").size() if len(pr) else pd.Series(dtype=int)
    role1 = pr[pr["role"] == 1].groupby(["bar0", "side"]).size() if len(pr) else pd.Series(dtype=int)
    rep["issue"] = {"bad_schedule": int(sched_bad.sum()), "duplicates": int(dup.sum()),
                    "bucket_mismatch": int((bk != pr["b"].to_numpy()).sum()) if len(pr) else 0,
                    "bucket_mismatch_alt_compare": int((bk_alt != pr["b"].to_numpy()).sum()) if len(pr) else 0,
                    "max_per_bar": int(per_bar.max()) if len(per_bar) else 0,
                    "role1_gt1_per_side": int((role1 > 1).sum()) if len(role1) else 0,
                    "first_bad": [int(x) for x in b0[sched_bad][:show]]}
    # ---- 2 outcomes vs the reference resolution
    ref = resolve_probes(pr, bars_["high"], bars_["low"], bars_["engine"], bars_["hole"], H, late_max=p["late_max"],
                         compare=p["compare"], window=p["window"], late_first=p["late_first"])
    exp_st = pr["status"].to_numpy()
    ref_st = ref["status"].to_numpy()
    both_res = (exp_st != PENDING) & (ref_st != PENDING)
    st_bad = exp_st != ref_st
    rb_bad = both_res & (pr["resBar"].to_numpy() != ref["resBar"].to_numpy())
    kept = (exp_st == KEPT) & (ref_st == KEPT)
    y_bad = kept & (pr["y"].to_numpy() != ref["y"].to_numpy())
    early = (exp_st != PENDING) & (pr["resBar"].to_numpy() < pr["bar0"].to_numpy() + H)
    rep["outcomes"] = {"kept": int((exp_st == KEPT).sum()), "late": int((exp_st == LATE).sum()),
                       "hole": int((exp_st == HOLE).sum()), "pending": int((exp_st == PENDING).sum()),
                       "late_resolutions": int(((exp_st == KEPT) & (pr["resBar"].to_numpy() >
                                                                    pr["bar0"].to_numpy() + H)).sum()),
                       "status_mismatch": int(st_bad.sum()), "resbar_mismatch": int(rb_bad.sum()),
                       "y_mismatch": int(y_bad.sum()), "contributes_before_t0_plus_H": int(early.sum()),
                       "y_bf_vs_o1_ref": int(((ref_st == KEPT) & (ref["y"] != ref["yO1"])).sum()),
                       "first": [{"bar0": int(pr.at[i, "bar0"]), "side": int(pr.at[i, "side"]),
                                  "b": int(pr.at[i, "b"]), "P": float(pr.at[i, "P"]),
                                  "export": [int(pr.at[i, "resBar"]), int(exp_st[i]), int(pr.at[i, "y"])],
                                  "ref": [int(ref.at[i, "resBar"]), int(ref_st[i]), int(ref.at[i, "y"])],
                                  "extBF": float(ref.at[i, "extBF"])}
                                 for i in np.flatnonzero(st_bad | rb_bad | y_bad)[:show]]}
    # ---- 3 recomputation from the exported stream (path A with exported outcomes, path B) + the ref chain
    issues = pr[[c for c in PROBE_COLUMNS if c not in ("resBar", "status", "y")]].copy()
    outcomes = pr[["resBar", "status", "y"]].copy()
    A = run_engine(bars_, consts, p, issues=issues, outcomes=outcomes)
    B = window_bruteforce(A["probes"], bars_["tau"], bars_["engine"], consts)
    pdc = A["probes"]["pDispCheck"].to_numpy(dtype=np.float64)
    pde = A["probes"]["pDisp"].to_numpy(dtype=np.float64)
    pd_bad = np.abs(pde - pdc) > 1e-9 * np.maximum(1.0, np.abs(pdc))
    rep["issue"]["pDisp_mismatch"] = int(np.sum(pd_bad))
    rep["issue"]["pDisp_max_abs"] = float(np.nanmax(np.abs(pde - pdc))) if len(pde) else 0.0
    rep["issue"]["pDisp_first"] = [{"bar0": int(A["probes"].at[i, "bar0"]), "b": int(A["probes"].at[i, "b"]),
                                    "pPrior": float(A["probes"].at[i, "pPrior"]), "pDisp": float(pde[i]),
                                    "ref": float(pdc[i]), "shift": float(A["probes"].at[i, "shiftAtIssue"])}
                                   for i in np.flatnonzero(pd_bad)[:show]]
    eng = bars_["engine"]
    plots: Dict[str, Any] = {}
    all_ok = True
    for name, titles, kind, required in PLOT_SPEC:
        ttl, v = _plot(run, titles)
        if v is None:
            plots[name] = {"title": None, "required": required, "status": "MISSING" if required else "absent"}
            if required:
                all_ok = False
            continue
        res_cols = {}
        for lab, frame in (("pathA", A["perbar"]), ("pathB", B)):
            if name not in frame.columns:
                continue
            r_ = frame[name].to_numpy(dtype=np.float64)
            m = eng.copy()
            nam = m & (np.isnan(v) != np.isnan(r_))
            both = m & ~np.isnan(v) & ~np.isnan(r_)
            if kind == "exact":
                bad = both & (v != r_)
            else:
                bad = both & (np.abs(v - r_) > tol * np.maximum(1.0, np.abs(r_)))
            rel = np.abs(v[both] - r_[both]) / np.maximum(1.0, np.abs(r_[both])) if both.any() else np.zeros(0)
            res_cols[lab] = {"compared": int(both.sum()), "value_mismatch": int(bad.sum()),
                             "na_mismatch": int(nam.sum()), "max_rel": float(rel.max()) if len(rel) else 0.0,
                             "first": [{"bar": int(i), "pine": None if v[i] != v[i] else float(v[i]),
                                        "ref": None if r_[i] != r_[i] else float(r_[i])}
                                       for i in np.flatnonzero(bad | nam)[:show]]}
            if res_cols[lab]["value_mismatch"] or res_cols[lab]["na_mismatch"]:
                if lab == "pathA" or not p["pinets_store_round"]:
                    all_ok = False
        noneng = ~eng
        plots[name] = {"title": ttl, "required": required, **res_cols,
                       "non_engine_bars_differ_from_carry": int(np.sum(noneng & ~np.isnan(v) &
                                                                       (v != A["perbar"][name].to_numpy())))
                       if name in A["perbar"].columns else None}
    rep["plots"] = plots
    agr = {}
    for c_ in ("n", "k", "S", "SV", "V", "G", "nBlk"):
        bad, mx = _maxrel(A["perbar"][c_].to_numpy(dtype=np.float64), B[c_].to_numpy(dtype=np.float64))
        agr[c_] = {"mismatches": bad, "max_rel": mx}
    rep["pathA_vs_pathB"] = agr
    if len(sinfo["shifts"]):
        sh = sinfo["shifts"]
        ref_sh = A["perbar"][[f"shift{b}" for b in range(1, 8)]].to_numpy()[sh["bar"].to_numpy()]
        d_ = np.abs(sh[[f"shift{b}" for b in range(1, 8)]].to_numpy() - ref_sh)
        rep["shifts"] = {"records": int(len(sh)), "mismatch": int(np.sum(np.any(d_ > tol, axis=1))),
                         "max_abs": float(np.nanmax(d_)) if d_.size else 0.0}
    if len(sinfo["gates"]):
        gq = sinfo["gates"]
        rk = A["perbar"]["k4On"].to_numpy()[gq["bar"].to_numpy()]
        rb_ = A["perbar"]["gateBits"].to_numpy()[gq["bar"].to_numpy()]
        rep["gates"] = {"records": int(len(gq)), "k4On_mismatch": int(np.sum(gq["k4On"].to_numpy() != rk)),
                        "bits_mismatch": int(np.sum(gq["bits"].to_numpy() != rb_))}
    rep["ring"] = {"max_blocks": int(A["perbar"]["nBlk"].max()), "B_max": consts["B_max"],
                   "evictWin": int(A["perbar"]["evictWin"].iloc[-1]), "evictFull": int(A["perbar"]["evictFull"].iloc[-1]),
                   "counters": A["diag"]["counters"]}
    rep["gate_summary"] = {"updates": int(A["perbar"]["upd"].sum()), "k4On_bars": int(A["perbar"]["k4On"].sum()),
                           "clause_share_at_updates": {k: round(float(A["perbar"].loc[A["perbar"]["upd"] == 1, k].mean()), 4)
                                                       for k in ("a", "c", "d", "e", "e2", "f")}
                           if A["perbar"]["upd"].sum() else {}}
    ok = (all_ok and rep["issue"]["bad_schedule"] == 0 and rep["issue"]["duplicates"] == 0
          and rep["issue"]["bucket_mismatch"] == 0 and rep["issue"]["pDisp_mismatch"] == 0
          and rep["outcomes"]["status_mismatch"] == 0 and rep["outcomes"]["resbar_mismatch"] == 0
          and rep["outcomes"]["y_mismatch"] == 0 and rep["outcomes"]["contributes_before_t0_plus_H"] == 0
          and rep["stream"]["n_errors"] == 0 and rep.get("shifts", {}).get("mismatch", 0) == 0
          and (p["pinets_store_round"] or all(v["mismatches"] == 0 for v in agr.values())))
    rep["ok"] = bool(ok)
    rep["_frames"] = {"pathA": A, "pathB": B, "probes": pr, "ref_resolution": ref, "bars": bars_}
    return rep


def check_text(rep: Mapping[str, Any]) -> str:
    L = [f"ref_s12_calib check: {'MATCH' if rep['ok'] else 'MISMATCH'}",
         f"  pinets {rep['pinets']}", f"  data {rep['data'].get('path')} sha256 {str(rep['data'].get('sha256'))[:16]}"
         f" skip {rep['data'].get('skip')} rows {rep['data'].get('rows')}",
         f"  H {rep['consts']['H']} S_p {rep['consts']['S_p']} W_cal {rep['consts']['W_cal']} W_blk "
         f"{rep['consts']['W_blk']} W_blk_tau {rep['consts']['W_blk_tau']} B_max {rep['consts']['B_max']}",
         f"  stream: {rep['stream']['messages']} messages, {rep['stream']['issued']} probes, "
         f"{rep['stream']['n_errors']} errors {rep['stream']['errors'][:3]}",
         f"  issue: {json.dumps({k: v for k, v in rep['issue'].items() if k not in ('first_bad', 'pDisp_first')})}",
         f"  outcomes: {json.dumps({k: v for k, v in rep['outcomes'].items() if k != 'first'})}"]
    for f_ in rep["outcomes"]["first"][:5]:
        L.append(f"    probe {f_}")
    for name, v in rep["plots"].items():
        if v.get("title") is None:
            L.append(f"  plot {name}: {v['status']}")
            continue
        s_ = " | ".join(f"{lab}: {v[lab]['compared']} compared, {v[lab]['value_mismatch']} value / "
                        f"{v[lab]['na_mismatch']} na mismatches, max rel {v[lab]['max_rel']:.2e}"
                        for lab in ("pathA", "pathB") if lab in v)
        L.append(f"  plot {name} ({v['title']}): {s_}")
    L.append(f"  path A vs path B: {json.dumps(rep['pathA_vs_pathB'])}")
    if "hole_vs_own" in rep:
        L.append(f"  HOLE source {rep['hole_vs_own']}")
    for k in ("shifts", "gates", "ring", "gate_summary"):
        if k in rep:
            L.append(f"  {k}: {json.dumps(rc._jsonable(rep[k]))}")
    return "\n".join(L)


# =====================================================================================================================
# The "%" scan (S12 card: "%" only where k4On is true or the number is R)
# =====================================================================================================================
_K4_RE = re.compile(r"\d+% ±\d+")
# R grammar: ARCH §7.1 "51% [40-62] · n 80" and the §9.3 / §13.1 range check "77% [58-89%]" (FORECAST §445: the
# Wilson interval may carry its own "%").
_R_RE = re.compile(r"\d+% \[\d+%?[-–]\d+%?\]")
# BAND_TXT phrases (ARCH §7.3 L-PCT whitelist): "80% range", the cone tooltip "80% of closes", and the range-check
# readout's "inside the 80% band" (ARCH §9.3, §13.1; FORECAST §445).
_BAND_RE = re.compile(r"80% (range|of closes|band)")


def scan_percent(pinets: str, k4_titles: Sequence[str] = ("K4 gate on [—]", "K4 gate on [-]", "PARITY S12 k4On")
                 ) -> Dict[str, Any]:
    """Classify every "%" in label texts (run with --drawings: end-of-run labels) and alert messages (S12P excluded):
    K4 grammar "x% ±y" (allowed only where k4On is 1 on the label's bar or on the alert bar), R grammar
    "x% [a-b]" with n, the bracket optionally carrying "%" as in the range check "77% [58-89%]" (allowed), the
    BAND_TXT phrases "80% range" / "80% of closes" / "80% band" (allowed), anything else a violation. (Verifier fix
    2026-12-06: the ARCH §9.3 / §13.1 range-check readout was reported as an unclassified "%".)"""
    run = _read_json(pinets)
    times = run.get("times", [])
    tix = {int(t): i for i, t in enumerate(times)}
    _, k4 = _plot(run, list(k4_titles))
    items: List[Tuple[str, Optional[int], str]] = []
    for lab in (run.get("drawings", {}) or {}).get("labels", []) if isinstance((run.get("drawings") or {}).get(
            "labels"), list) else []:
        txt = str(lab.get("text", "")) + " " + str(lab.get("tooltip", ""))
        x = lab.get("x")
        bar = None
        if x is not None:
            by_time = str(lab.get("xloc", "")) in ("bt", "bar_time", "xloc.bar_time") or float(x) > 1e11
            bar = tix.get(int(x)) if by_time else int(x)
        items.append(("label", bar, txt))
    for e in run.get("alerts", []):
        msg = str(e.get("message", ""))
        if msg.startswith(ALERT_TAG + "|"):
            continue
        items.append(("alert", e.get("bar_index"), msg))
    out = {"items": len(items), "with_percent": 0, "k4": 0, "k4_without_k4On": 0, "r": 0, "band": 0, "violations": [],
           "labels_scanned": sum(1 for i in items if i[0] == "label"),
           "drawings_full": isinstance((run.get("drawings") or {}).get("labels"), list)}
    for kind, bar, txt in items:
        if "%" not in txt:
            continue
        out["with_percent"] += 1
        rest = txt
        for rx, key in ((_K4_RE, "k4"), (_R_RE, "r"), (_BAND_RE, "band")):
            hits = rx.findall(rest)
            if hits:
                out[key] += len(hits)
                if key == "k4":
                    on = k4 is not None and bar is not None and 0 <= int(bar) < len(k4) and k4[int(bar)] == 1
                    if not on:
                        out["k4_without_k4On"] += len(hits)
                        out["violations"].append({"kind": kind, "bar": bar, "text": txt[:120], "why": "K4 % off"})
                rest = rx.sub("", rest)
        if "%" in rest:
            out["violations"].append({"kind": kind, "bar": bar, "text": txt[:120], "why": "unclassified %"})
    out["ok"] = not out["violations"]
    return out


# =====================================================================================================================
# skipdata: a data file whose engine skips chosen resolution bars (dataOK false via open = NaN)
# =====================================================================================================================
def make_skip_data(src: str, out_path: str, *, H: int, tf_ms: int, n_skips: int = 12, run_len: Sequence[int] = (1, 3),
                   long_run: int = 0, first: int = 1500, every: int = 400, mode: str = "open",
                   bars: Optional[int] = None, skip: Optional[int] = None) -> Dict[str, Any]:
    """Write a copy of `src` (same rows) in which runs of bars get open = NaN (mode "open": dataOK false, ATR and
    ta.highest unaffected) or open/high/low = NaN (mode "ohlc": also exercises ta.highest's na rule), so that the
    engine skips them. Each run starts at a bar r = i0 + H with i0 an issue-eligible bar (tau mod S_p = 0, >= 513);
    run lengths cycle through run_len; long_run > 0 adds one run of that many bars (> 400 tests the late discard).
    close is kept, so refcommon.load / run_pinets.mjs keep the row. Returns the list of blanked bars."""
    df = rc.load(src, bars=bars, skip=skip)
    path = df.attrs["input"]["path"]
    t = df["time"].to_numpy(dtype=np.int64)
    taus = s3.tau(t, tf_ms)
    S_p = max(1, pine_round(H / 12.0))
    blank: List[int] = []
    runs: List[Tuple[int, int]] = []
    i0 = int(first)
    k = 0
    while len(runs) < n_skips and i0 + H < len(t):
        while i0 < len(t) and taus[i0] % S_p != 0:
            i0 += 1
        r = i0 + H
        L = int(run_len[k % len(run_len)])
        if r + L < len(t):
            runs.append((r, L))
            blank += list(range(r, r + L))
        k += 1
        i0 += int(every)
    if long_run:
        i0 = max(i0 + H + 50, first)
        while i0 < len(t) and taus[i0] % S_p != 0:
            i0 += 1
        if i0 + H + long_run < len(t):
            runs.append((i0 + H, int(long_run)))
            blank += list(range(i0 + H, i0 + H + int(long_run)))
    out = df.copy()
    cols = ["open"] if mode == "open" else ["open", "high", "low"]
    for c in cols:
        out.loc[blank, c] = np.nan
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    txt = out[["time", "open", "high", "low", "close", "volume"]].to_csv(index=False, na_rep="NaN",
                                                                         lineterminator="\n")
    if out_path.endswith(".gz"):                       # deterministic gzip (mtime 0): a stable SHA-256
        with open(out_path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
            f.write(txt.encode())
    else:
        with open(out_path, "w") as f:
            f.write(txt)
    info = {"source": path, "source_sha256": df.attrs["input"]["sha256"], "out": os.path.abspath(out_path),
            "out_sha256": rc.sha256_file(out_path), "H": H, "mode": mode, "runs": runs, "blanked": len(blank)}
    with open(out_path.replace(".csv.gz", "").replace(".csv", "") + ".skips.json", "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info


# =====================================================================================================================
# CLI
# =====================================================================================================================
_ID = re.compile(r"(?P<sym>[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*?)_(?P<tf>1m|5m|15m|1h|4h|1D)(?:_vendor)?(?:\.csv\.gz)?")
_TF_OF_ID = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "4h": "240", "1D": "D"}


def _tf_label(tf_ms: int) -> str:
    m = tf_ms // 60_000
    return {1: "1m", 5: "5m", 15: "15m", 60: "1h", 240: "4h", 1440: "1D"}.get(m, f"{m}m")


def _load_params(spec: Optional[str]) -> Optional[Dict[str, Any]]:
    if not spec:
        return None
    return json.loads(open(spec).read() if os.path.isfile(spec) else spec)


def _resolve_src(a: argparse.Namespace, ap: argparse.ArgumentParser) -> Tuple[int, Optional[str], Optional[int]]:
    m = _ID.fullmatch(os.path.basename(str(a.data)))
    parts = m.groupdict() if m else None
    tf = a.tf if a.tf is not None else (_TF_OF_ID[parts["tf"]] if parts else None)
    if tf is None:
        ap.error("--tf is required when --data is not a data-lab id")
    sym = a.symbol if a.symbol is not None else (parts["sym"].upper() if parts else None)
    if sym is not None and sym.startswith("NQL"):
        sym = "NQ"
    skip = a.skip
    if getattr(a, "last", None) is not None:
        if a.skip is not None or a.bars is not None:
            ap.error("--last cannot be combined with --skip or --bars")
        n_file = rc.load(a.data, bars=1).attrs["input"]["rows_in_file"]
        skip = max(0, n_file - int(a.last))
    return s3.tf_ms_of(tf), sym, skip


def _common(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="chart TF as run_pinets.mjs --tf (60, 5, 240, D); default from id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, BTC, ...); default from id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--last", type=int, default=None, help="the last N bars of the file (sets --skip rows-N)")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (H, W_cal, ...)")
    ap.add_argument("--quiet", action="store_true")


def _jsonable(o: Any) -> Any:
    return rc._jsonable(o)


def _main_compute(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py [compute]", description="S12 reference on a data-lab file "
                                 "(surrogate probe stream): probes, resolution, block ring, OE50 + PAV, gate.")
    _common(ap)
    ap.add_argument("--out", default=None, help="per-bar output .csv.gz (default out/ref_s12_calib_<SYM>_<TF>_H<H>..)")
    a = ap.parse_args(args)
    tf_ms, sym, skip = _resolve_src(a, ap)
    p = _params(_load_params(a.params))
    df = rc.load(a.data, bars=a.bars, skip=skip)
    run = compute(df, tf_ms, sym, p)
    H = run["consts"]["H"]
    if a.out is None:
        stem = os.path.basename(str(a.data)).split(".")[0]
        tag = (f"ref_s12_calib_{stem}_H{H}" + (f"_W{p['W_cal']}" if p["W_cal"] else "") + (f"_b{a.bars}" if a.bars
                                                                                            else "")
               + (f"_s{skip}" if skip else ""))
        a.out = os.path.join(HERE, "out", "s12", tag + ".csv.gz")
    out = run["perbar"].copy()
    meta = {"input": df.attrs["input"], "reference": REFERENCE, "step": "S12", "params": p, "tf_ms": tf_ms,
            "symbol": sym, "consts": run["consts"], "warmup": {}, "plot_spec": PLOT_SPEC,
            "surrogate": "rolling-extreme levels (surrogate_issuer); NOT the APEX candidate set",
            "agreement": run["agreement"]}
    rc.write_outputs(out, a.out, meta, argv=[os.path.abspath(__file__)] + args)
    stem = a.out[: -len(".csv.gz")]
    pr = run["probes"].copy()
    res = run["resolution"]
    pr["yBF"], pr["yO1"], pr["extBF"] = res["y"].to_numpy(), res["yO1"].to_numpy(), res["extBF"].to_numpy()
    write_probe_csv(pr, stem + ".probes.csv.gz", {"inputs": [df.attrs["input"]], "reference": REFERENCE,
                                                  "consts": run["consts"], "params": p})
    summ = summarize(df, run)
    with open(stem + ".summary.json", "w") as f:
        json.dump(_jsonable(summ), f, indent=2)
        f.write("\n")
    if not a.quiet:
        _print_summary(summ, a.out)
    return 0 if run["agreement"]["ok"] else 1


def _print_summary(s: Mapping[str, Any], out: str) -> None:
    inp, c, pr, ring = s["input"], s["consts"], s["probes"], s["ring"]
    print(f"ref_s12_calib {inp['path']} sha256 {str(inp['sha256'])[:16]}... rows={s['bars']} "
          f"{inp['first_time_iso']} .. {inp['last_time_iso']}")
    print(f"  H {c['H']} S_p {c['S_p']} W_cal {c['W_cal']} W_blk {c['W_blk']:g} (floor {c['W_blk_floor']}) "
          f"rho {c['rho_tpl']} W_blk_tau {c['W_blk_tau']} B_max {c['B_max']} pending<= {c['pending_bound']}; "
          f"prior cell {'RESEARCH' if s['cell_research'] else 'p0'}; engine bars {s['engine_bars']}, HOLE bars "
          f"{s['hole_bars']}")
    print(f"  probes issued {pr['issued']} on {pr['issue_bars']} bars ({pr['per_issue_bar']}/bar), kept {pr['kept']}, "
          f"late {pr['late']}, HOLE {pr['hole']}, pending {pr['pending_end']}; hit rate {pr['hit_rate']} vs mean "
          f"pPrior {pr['mean_pPrior']} / pDisp {pr['mean_pDisp']}; queue max {pr['queue_max']}")
    print(f"  ring max {ring['max_blocks']} of B_max {ring['B_max']} ({ring['max_floats']} floats), blocks "
          f"{ring['blocks_created']}, evicted window {ring['evictWin']} full {ring['evictFull']}, G max {ring['max_G']}")
    we = s["window_end"]
    print(f"  window at end: n {we['n']} k {we['k']} S {we['S']} V {we['V']} deff {we['deff']} citl {we['citl']} "
          f"hw {we['hw']}")
    g = s["gate"]
    if g.get("updates"):
        print(f"  gate: {g['updates']} updates; k4On share {g['k4On_share']}; clause shares {g['clause_share']}; "
              f"deff q {g['deff_q']}; slope q {g['slope_q']}; ECE end {g['ece_end']} floor {g['eceFloor_end']}")
    print(f"  shifts end {[round(x, 4) for x in s['shifts_end']]}")
    ag = s["agreement"]
    print(f"  path A vs path B / resolution: {'OK' if ag['ok'] else 'MISMATCH'} "
          f"{ {k: v['mismatches'] for k, v in ag.items() if isinstance(v, dict)} } y bf-vs-O1 {ag['y_bf_vs_o1']}; "
          f"timing {s['timing']}")
    print(f"  wrote {out} (+ .meta.json, .probes.csv.gz, .summary.json)")


def _main_check(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py check", description="S12 behavioural acceptance on a "
                                 "run_pinets.mjs --out JSON (S12P alert stream + PARITY S12 plots).")
    ap.add_argument("--pinets", required=True, help="run_pinets.mjs --out JSON")
    ap.add_argument("--probes", default=None, help="canonical probe CSV instead of the JSON's alert stream")
    ap.add_argument("--data", default=None, help="data file (default: the JSON meta's data path)")
    ap.add_argument("--bars", type=int, default=None)
    ap.add_argument("--skip", type=int, default=None)
    ap.add_argument("--symbol", default=None)
    ap.add_argument("--tf", default=None)
    ap.add_argument("--params", default=None, help="JSON overriding PARAMS (H must equal the Pine's H)")
    ap.add_argument("--hole-from", default=None, help="plot title of the Pine's HOLE flag to use as input")
    ap.add_argument("--terc-from", default=None, help="plot title of the Pine's tercile to use as input")
    ap.add_argument("--report", default=None, help="write the text report here")
    ap.add_argument("--json", default=None, help="write the report JSON here")
    ap.add_argument("--show", type=int, default=20)
    ap.add_argument("--tol", type=float, default=1e-9, help="float tolerance, relative with floor 1 (default 1e-9)")
    a = ap.parse_args(args)
    rep = check(a.pinets, data=a.data, probes_csv=a.probes, bars=a.bars, skip=a.skip, symbol=a.symbol, tf=a.tf,
                params=_load_params(a.params), hole_from=a.hole_from, terc_from=a.terc_from, show=a.show, tol=a.tol)
    txt = check_text(rep)
    print(txt)
    if a.report:
        with open(a.report, "w") as f:
            f.write(txt + "\n")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(_jsonable({k: v for k, v in rep.items() if k != "_frames"}), f, indent=2)
            f.write("\n")
    return 0 if rep["ok"] else 1


def _main_extract(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py extract", description="S12P alert stream -> canonical probe CSV")
    ap.add_argument("--pinets", required=True)
    ap.add_argument("--tf", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(args)
    run = _read_json(a.pinets)
    tf_ms = s3.tf_ms_of(a.tf if a.tf is not None else run["meta"]["chart_tf"])
    pr, info = parse_alert_stream(run.get("alerts", []), run["times"], tf_ms)
    meta = run.get("meta", {})
    write_probe_csv(pr, a.out, {"inputs": [{"path": meta.get("data"), "sha256": meta.get("data_sha256"),
                                            "skip": meta.get("skip"), "bars": meta.get("bars")}],
                                "pinets": os.path.abspath(a.pinets), "script_sha256": meta.get("script_sha256"),
                                "errors": info["errors"][:50]})
    print(f"extract: {info['messages']} messages -> {len(pr)} probes ({len(info['errors'])} errors) -> {a.out}")
    return 0 if not info["errors"] else 1


def _main_skipdata(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py skipdata", description="write a data copy whose engine "
                                 "skips chosen resolution bars (open = NaN)")
    ap.add_argument("--data", required=True)
    ap.add_argument("--tf", default=None)
    ap.add_argument("--H", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--run-len", default="1,3")
    ap.add_argument("--long-run", type=int, default=0)
    ap.add_argument("--first", type=int, default=1500)
    ap.add_argument("--every", type=int, default=400)
    ap.add_argument("--mode", default="open", choices=("open", "ohlc"))
    ap.add_argument("--bars", type=int, default=None)
    a = ap.parse_args(args)
    m = _ID.fullmatch(os.path.basename(str(a.data)))
    tf = a.tf if a.tf is not None else (_TF_OF_ID[m.group("tf")] if m else None)
    info = make_skip_data(a.data, a.out, H=a.H, tf_ms=s3.tf_ms_of(tf), n_skips=a.n,
                          run_len=[int(x) for x in a.run_len.split(",")], long_run=a.long_run, first=a.first,
                          every=a.every, mode=a.mode, bars=a.bars)
    print(json.dumps({k: v for k, v in info.items() if k != "runs"}, indent=1), "runs:", info["runs"])
    return 0


def _main_consts(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py consts", description="EX-21-style table of M21 constants")
    ap.add_argument("--W-cal", type=int, default=None)
    a = ap.parse_args(args)
    tfs = [("1m", 60, "CME"), ("5m", 300, "CME"), ("15m", 900, "CME"), ("1h", 3600, "CME"), ("4h", 14400, "CME"),
           ("1D", 86400, "CME"), ("1h", 3600, "CRYPTO"), ("4h", 14400, "CRYPTO"), ("1D", 86400, "CRYPTO")]
    for H in (5, 10, 20, 40, 60, 80, 100, 120):
        row = []
        for lab, tfs_, tpl in tfs:
            c = horizon_constants(H, tfs_, tpl, W_cal=a.W_cal)
            row.append(f"{lab}/{tpl[:3]} W_blk {c['W_blk']:g} tau {c['W_blk_tau']} B_max {c['B_max']}")
        c0 = horizon_constants(H, 3600, "CME", W_cal=a.W_cal)
        print(f"H={H:>3} S_p={c0['S_p']:>2} W_cal={c0['W_cal']:>6} pend<={c0['pending_bound']:>3} | " + " | ".join(row))
    return 0


def _main_stress(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py stress", description="memory stress: H, W_cal on a long "
                                 "series; reports the ring maximum against 253 blocks / 36,432 floats")
    _common(ap)
    ap.add_argument("--out", default=None, help="summary JSON")
    a = ap.parse_args(args)
    tf_ms, sym, skip = _resolve_src(a, ap)
    p = _params(_load_params(a.params))
    df = rc.load(a.data, bars=a.bars, skip=skip)
    run = compute(df, tf_ms, sym, p)
    s = summarize(df, run)
    ok = s["ring"]["max_blocks"] <= B_MAX_LIMIT and s["ring"]["max_floats"] <= B_MAX_LIMIT * STRIDE and \
        s["ring"]["max_floats"] < 100_000 and run["agreement"]["ok"]
    s["stress_ok"] = bool(ok)
    if a.out:
        with open(a.out, "w") as f:
            json.dump(_jsonable(s), f, indent=2)
            f.write("\n")
    if not a.quiet:
        _print_summary(s, a.out or "-")
        print(f"  STRESS {'PASS' if ok else 'FAIL'}: ring max {s['ring']['max_blocks']} blocks "
              f"({s['ring']['max_floats']} floats) <= {B_MAX_LIMIT} ({B_MAX_LIMIT * STRIDE}); collection < 100,000")
    return 0 if ok else 1


def startpoint(src: str, tf_ms: int, symbol: Optional[str], skips: Sequence[int] = (250, 1000),
               params: Optional[Mapping[str, Any]] = None, tol: float = 1e-9) -> Dict[str, Any]:
    """The reference's own T5 prediction (BUILD_PLAN S12 after ARCH §20.2 R-39: pDisp identical for skips 250 and
    1,000 once both runs hold >= W_cal + H + 513 bars, + <= one block; k4On, S, V and the logit bins history-dependent:
    reported, identity required only with >= 2 W_cal + H + 513 bars before the compared window; arch_bars_needed is
    the first figure): run the surrogate chain from two start points; per column of the later
    run, the bars that differ (floats: relative tol with floor 1; flags exact) and the first bar from which the
    two agree for good; per probe issued by both runs at the same time, side and bucket, whether P, pPrior and pDisp
    agree, and from which bar of the later run all of them do. Bars are 0-based bar_index of the later run."""
    runs = {}
    for sk in skips:
        df = rc.load(src, skip=sk if sk else None)
        runs[sk] = (df, compute(df, tf_ms, symbol, params))
    a_sk, b_sk = min(skips), max(skips)
    ra, rb = runs[a_sk][1]["perbar"], runs[b_sk][1]["perbar"]
    off = b_sk - a_sk
    ra2 = ra.iloc[off:].reset_index(drop=True)
    out: Dict[str, Any] = {"skips": list(skips), "consts": runs[a_sk][1]["consts"], "tol": tol}
    need = out["consts"]["W_cal"] + out["consts"]["H"] + 513
    out["arch_bars_needed"] = need
    out["later_run_bars"] = int(len(rb))
    flags = {"k4On", "driftFired", "a", "c", "d", "e", "e2", "f", "gateBits", "n", "k", "G", "nBlk"}
    cols: Dict[str, Any] = {}
    for col in (["n", "k", "S", "SV", "V", "G", "nBlk", "k4On", "gateBits", "a", "c", "d", "e", "e2", "f",
                 "driftFired", "terc", "slopeB"] + [f"shift{b}" for b in range(1, 8)]):
        x, y = ra2[col].to_numpy(dtype=np.float64), rb[col].to_numpy(dtype=np.float64)
        both_na = np.isnan(x) & np.isnan(y)
        if col in flags:
            same = (x == y) | both_na
        else:
            with np.errstate(invalid="ignore"):
                same = (np.abs(x - y) <= tol * np.maximum(1.0, np.abs(y))) | both_na
        bad = np.flatnonzero(~same)
        cols[col] = {"differ_bars": int(len(bad)), "agree_from_bar": int(bad[-1] + 1) if len(bad) else 0}
    out["columns"] = cols
    pa, pb = runs[a_sk][1]["probes"], runs[b_sk][1]["probes"]
    m = pb.merge(pa, on=["time0", "side", "b"], how="left", suffixes=("", "_a"))
    with np.errstate(invalid="ignore"):
        diff = {c: ~(np.abs(m[c] - m[c + "_a"]) <= tol * np.maximum(1.0, np.abs(m[c]))) for c in ("P", "pPrior", "pDisp")}
    missing = m["P_a"].isna().to_numpy()
    anybad = missing | diff["P"].to_numpy() | diff["pPrior"].to_numpy() | diff["pDisp"].to_numpy()
    bars_b = m["bar0"].to_numpy()
    out["probes"] = {"later_run": int(len(pb)), "unmatched": int(missing.sum()),
                     **{f"{c}_differ": int(diff[c].sum()) for c in diff},
                     "all_agree_from_bar": int(bars_b[np.flatnonzero(anybad)[-1]] + 1) if anybad.any() else 0,
                     "pDisp_agree_from_bar": int(bars_b[np.flatnonzero(diff["pDisp"].to_numpy() | missing)[-1]] + 1)
                     if (diff["pDisp"].to_numpy() | missing).any() else 0}
    return out


def _main_startpoint(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py startpoint", description="the reference's T5 prediction")
    _common(ap)
    ap.add_argument("--skips", default="250,1000")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(args)
    tf_ms, sym, _ = _resolve_src(a, ap)
    r = startpoint(a.data, tf_ms, sym, [int(x) for x in a.skips.split(",")], _load_params(a.params))
    print(json.dumps(_jsonable(r), indent=1))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(_jsonable(r), f, indent=2)
            f.write("\n")
    return 0


def _main_scan(args: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s12_calib.py scan-pct", description="'%' scan of labels and alerts")
    ap.add_argument("--pinets", required=True)
    a = ap.parse_args(args)
    r = scan_percent(a.pinets)
    print(json.dumps(r, indent=1))
    return 0 if r["ok"] else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    cmds = {"check": _main_check, "extract": _main_extract, "skipdata": _main_skipdata, "consts": _main_consts,
            "stress": _main_stress, "startpoint": _main_startpoint, "scan-pct": _main_scan,
            "compute": _main_compute}
    if args and args[0] in cmds:
        return cmds[args[0]](args[1:])
    return _main_compute(args)


if __name__ == "__main__":
    sys.exit(main())
