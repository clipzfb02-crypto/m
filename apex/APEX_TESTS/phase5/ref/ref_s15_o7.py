#!/usr/bin/env python3
"""ref_s15_o7 · independent Python reference for BUILD_PLAN S15 (M23 ledgers, placebo, verdict).

What it computes (ARCH §12.7-§12.8 as corrected by RT_math M-5, M-6, M-8, M-25, M-26; MATH F-63…F-67, AI-9, AI-10;
E17 T6 / R10_E16 `r10_resim.py` fill conventions):

  * the **O7 trade engine** (`o7_trade`): entry at the open of the bar after emission (FAST O_{t+1}, BALANCED
    O_{t+2}, i.e. emission bar + 1 in both modes); an open at or beyond I or T is an invalid fill (skipped,
    counted); stop by touch (filled at I, or at the open on a gap through I); target by a one-tick trade-through
    (filled at T, or at the open on a gap through T); stop first when both trade on one bar; time exit at the
    close of emission bar + H; cost c charged once; R unit S = abs(C_decision − I); net R = (s·(exit − fill) − c)/S;
  * the three ledgers: marker (M), mirror (R: side −s, target = I, stop = T, S = abs(C − T); F-64) and the causal
    **placebo** (P) every H bars (τ mod H = 0, τ = floor(time / tf_ms)) with the MATH F-65 two-round quadratic
    hash modulo P_h = 67,108,859 and median geometry (a = 2.0, b = 1.9 ATR until 30 markers exist; those
    default-geometry records are shown but excluded from the verdict, RT_math M-6);
  * rings of 300 closed records per role, the "Here" / "Placebo" lines (F-66: deff-adjusted Wilson, mean net R
    with its block CS) and the **three-way verdict** (F-67 as amended: one anytime CS on the block-aggregated
    difference of mean R before costs, Δ̂ ± u(n_M²·V̂_Δ)/n_M; ±0.02 R materiality; MDE = 0.02 + h + 0.84·√V̂_Δ;
    no verdict words before 30 effective markers and 20 blocks);
  * a **surrogate marker stream** (S14 is not built when this is written): persistent pivot pools (default
    pivot length 21, confirmed p bars later, removed when touched or 15 ATR away), leading side, Approaching,
    structural stop, cost OK, the ARCH §12.2 persistence rules and the E16 A.6 BALANCED confirmation. It
    exercises the engine on real bars (about 16 markers per 1,000 bars on NQ 1h, inside the P6-M2 band); it says
    nothing about which markers APEX will emit.

The S15 acceptance (BUILD_PLAN S15 "behavioural") is export-driven: the Pine writes every ledger open and close to
an alert stream (`S15O|v1|…`, usage card §2.1); `check` re-simulates every exported open with this engine and
compares status, exit bar, fill, exit price and net R, the placebo slots, hash sides and geometry, the mirror
construction and the per-bar verdict plots. `startpoint` compares placebo sides across two start points;
`scan-text` applies the tooltip/alert text rules.

Independence: written from ARCH, BUILD_PLAN, MATH, VALIDATION_PLAN, the E17 report and code (`e17core.trade`,
`e17run.py`), `E16_setups/r10/r10_resim.py`, `apex_math_reference.py` (EX-19/20/27/28/30), the Pine docs mirror
and the harness code. It never reads `apex/APEX_ULTIMATE.pine`, its snapshots or `indicators/dol_engine.pine`.

Choices where the sources are silent or differ (ARCH wins over the experiment code; each is a parameter):
  D1  invalid fill when the entry open is AT or beyond I or T (`d·(O − I) ≤ 0 or d·(T − O) ≤ 0`): E17 `trade()`
      and r10_resim use ≤ 0; ARCH/E17 text say "already beyond"; ARCH says the fills are "E17 T6's exactly".
      Parameter invalid_rule = "at_or_beyond" (default) | "strict".
  D2  a gap exit at the open is tested only on bars AFTER the entry bar (E17 `k > 1`, r10_resim `b > e`); the
      target gap is `d·(O − T) ≥ 0` (open at or beyond T, no tick), as E17 codes it. Parameter
      target_gap = "at_or_beyond" (default) | "trade_through" (open beyond T by ≥ 1 tick).
  D3  time exit at the close of bar emission + H (ARCH §12.8; E17 C_{t+H} with t = emission; r10_resim
      b == e + H − 1 with e = t + k + 1). The trade covers bars emission+1 … emission+H.
  D4  c is the record's cost (M22 computes it at the decision bar from C_t, ARCH §11.1). E17 charged a percent cost
      on the entry price; ARCH wins. `compute` uses the ARCH §11.1 BASE presets with m = 1 (no THIN_WINDOW
      multiplier; the S13 reference owns c); `check` uses the exported c.
  D5  no cut at data holes: E17 dropped trades whose window crossed a hole or a segment end (validk); APEX runs
      through, so a trade still open at the end of the data is PENDING.
  D6  placebo: decision = emission = the slot bar (no confirmation in either mode); C = close of the slot bar,
      entry O_{slot+1}; T = C + s·a·A, I = C − s·b·A with A = ATR14 of the slot bar; levels are not rounded to
      the tick (round_levels=False).
  D7  "the last 30 markers" = every emitted marker (any fill status) with emission bar ≤ the slot bar (ARCH §4.2
      E14 opens markers before the placebo); a = abs(T − C)/A, b = abs(C − I)/A at the marker's decision bar;
      the median of an even count is the mean of the two middle values (docs mirror array.median is silent;
      PineTS 0.13.1 `Rh` does this).
  D8  placebo slots exist from bar_index ≥ warm_bar = 513 (ARCH §4.2 E0: `warm` gates the placebo); every slot from
      there on is opened or skipped-and-counted. Slot permission (Q, V, C horizon, C cost for the placebo's own
      side and geometry) comes from the Pine export in `check`; `compute` uses a surrogate: A valid and
      CRR = c/(b·A) < 0.05.
  D9  rings of 300 CLOSED records per role hold valid fills only (an invalid fill is skipped and counted); the
      closing order is (exit bar, open order).
  D10 verdict records: every record of the marker ring and the median-geometry records of the placebo ring;
      r = gross R = net R + c/S (RT_math M-25).
  D11 blocks: block = floor(τ_emit / W_blkτ), W_blk = max(2H, min(max(4H, B_d), W_cal/25)) floored at
      ceil(W_cal/250), W_cal = max(10,000, 1,300·S_p), W_blkτ = ceil(W_blk / ρ_tpl) (ARCH §10.4, MATH F-48 with the
      RT_pine amendment; the same constants as ref_s12_calib.horizon_constants). G = blocks holding ≥ 1 verdict
      record of either ledger.
  D12 effective markers n_M/deff_M (VALIDATION P6-M1) with deff_M = max(1, V̂_M / Σ(r_i − r̄_M)²), V̂_M the cluster
      variance of the marker sums over the marker ledger's own blocks (deff_M = 1 when they are < 2).
  D13 numbers (Δ̂, V̂_Δ, h, MDE) need n_M ≥ 2, n_P ≥ 2 and G ≥ 2, else na; verdict words need n_eff,M ≥ 30 and
      G ≥ 20; BEATS lo > +0.02, WORSE hi < −0.02, NO MATERIAL EDGE lo > −0.02 and hi < +0.02 (strict, EX-28).
  D14 "Here": "collecting" below 20 closed markers; hit share k/n with Wilson(k/deff, n/deff), deff from the hit
      residuals over the ledger's own blocks (1 when < 2 blocks); mean net R ± u(V)/n (na when < 2 blocks).
  D15 tick = syminfo.mintick of the run_pinets.mjs preset (NQ, ES 0.25; BTC 0.01).
  D16 surrogate BALANCED confirmation (E16 A.6) uses ARCH's wording: on the confirmation bar the close is beyond C
      in the marker's direction and neither level traded (BUY: high < T and low > I). r10_resim's `engine` uses
      the O7 target rule there (high < T + tick); ARCH wins. Only the surrogate is affected: `check` takes the
      markers from the export and never re-derives them.
  D17 `scan-text`: ARCH §12.7's own mock-up prints "(53% NQ 5m, 20% BTC 1h)" in the E2 C3 bullet, which the
      L-PCT rule and the S15 card ("no '%' outside R intervals") forbid. The scan reports such dataset shares in a
      separate non-blocking "(report)" category. Allowed '%': an R interval "[a–b%]" (§12.7), the ARCH §7.1 R form
      "x% [a-b]" (the bracket may carry '%', as in the §9.3 range check "77% [58-89%]"), the BAND_TXT phrases
      "80% range / of closes / band" (§7.3 L-PCT); a K4 "x% ±y" (f_fmtProb) outside a marker tooltip is reported
      (S12's scan-pct owns its k4On gate), inside one it fails; anything else fails. While [P-E2] is pending the E2
      C3 bullet must say "provisional" (BUILD_PLAN S15 Text; constant E2_PROVISIONAL).
  D18 float guard on the n_eff gate: verdict words need n_eff,M ≥ 30 − 1e-9 (NEFF_EPS). When every marker of the
      ring sits in its own block, V̂_M = G/(G − 1)·Σ(r − r̄)² exactly, so n_eff,M = n_M − 1 exactly and at n_M = 31
      the gate is a knife-edge that float order decides (the reference got 29.999999999999996, a PineTS twin 30;
      verifier, 2026-12-06). The Pine must apply the same guard.
  B2 check tolerances under PineTS storage rounding (verifier, measured on a PineTS twin): a float written with `:=`
      or pushed to an array is rounded to 10 decimals (UDT fields, declarations and ternaries are not). Fills stay
      exact; exit prices are exact or within `tol` (|d| <= 5.1e-11 measured for `px := tr.T` on off-grid placebo
      levels); the per-bar dHat/h/neffM use `tol_stats` (TOL_STATS = 1e-7; h drifted up to 1.6e-8 relative on full
      300-record rings). Counts and the verdict code stay exact.

Run with the session venv in isolated mode: `$SP/apexvenv/bin/python -I ref_s15_o7.py --help`.
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import gzip
import json
import math
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE_DIR = os.path.dirname(os.path.abspath(__file__))
if HERE_DIR not in sys.path:
    sys.path.insert(0, HERE_DIR)
import refcommon as rc  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE_DIR, "..", "..", "..", ".."))
OUT_DIR = os.path.join(HERE_DIR, "out")
NAN = float("nan")

# ---------------------------------------------------------------------------------------------------------------------
# Constants (ARCH §12.2, §12.8, §10.4, §17.3; MATH §A8, F-63…F-67; VALIDATION P6-M1)
# ---------------------------------------------------------------------------------------------------------------------
P_H = 67_108_859                 # 2^26 − 5, prime (MATH F-65)
HASH_C1, HASH_C2 = 12_345, 54_321
DEFAULT_A, DEFAULT_B = 2.0, 1.9  # E12 C2 medians, until GEO_N markers exist
GEO_N = 30
RING = 300
DELTA = 0.02                     # materiality, R
MIN_NEFF, MIN_BLOCKS = 30.0, 20
NEFF_EPS = 1e-9                  # D18: n_eff,M >= 30 - 1e-9 (n_eff = n_M - 1 exactly with singleton blocks)
E2_PROVISIONAL = True            # [P-E2] pending (ARCH §1.3, §19.1): the E2 C3 bullet must say "provisional"
TOL_STATS = 1e-7                 # check: per-bar dHat/h/neffM (PineTS store rounding; usage card §4)
HERE_MIN = 20                    # "record: collecting (n = k)" below this
RHO_CS, ALPHA_CS = 10.0, 0.05    # u(v), MATH §A8
Z_MDE = 0.84
Z_WILSON = 1.96
WARM_BAR = 513
COOLDOWN = 6
MARKED_CAP = 200
W_CAL_MIN, W_CAL_PER_SP = 10_000, 1_300
RHO_TPL = {"CRYPTO": 1.0, "CME": 0.68, "FX": 0.71, "EQUITY": 0.19}
CRR_OK = 0.05

PENDING, TARGET, STOP, TIME, INVALID = 0, 1, 2, 3, 4
STATUS_NAME = {PENDING: "PENDING", TARGET: "TARGET", STOP: "STOP", TIME: "TIME", INVALID: "INVALID"}
V_NONE, V_BEATS, V_WORSE, V_NOMAT, V_INCONC = -1, 1, 2, 3, 4
VERDICT_NAME = {V_NONE: "none", V_BEATS: "BEATS", V_WORSE: "WORSE", V_NOMAT: "NO MATERIAL EDGE",
                V_INCONC: "INCONCLUSIVE"}
ROLES = ("M", "R", "P")          # marker, mirror, placebo
MODE_FAST, MODE_BAL = 0, 1
SLOT_OPENED, SLOT_SKIPPED = 1, 2
ALERT_TAG = "S15O"

# ARCH §11.1 presets (BASE round trip in ticks; crypto 12.5 bp of C) and the run_pinets.mjs tick sizes.
SYMBOLS: Dict[str, Dict[str, Any]] = {
    "NQ": {"tick": 0.25, "template": "CME", "rt_ticks": 3.65},
    "MNQ": {"tick": 0.25, "template": "CME", "rt_ticks": 6.14},
    "ES": {"tick": 0.25, "template": "CME", "rt_ticks": 2.46},
    "MES": {"tick": 0.25, "template": "CME", "rt_ticks": 3.46},
    "YM": {"tick": 1.0, "template": "CME", "rt_ticks": 3.15},
    "RTY": {"tick": 0.1, "template": "CME", "rt_ticks": 3.40},
    "GC": {"tick": 0.1, "template": "CME", "rt_ticks": 3.13},
    "CL": {"tick": 0.01, "template": "CME", "rt_ticks": 2.60},
    "BTC": {"tick": 0.01, "template": "CRYPTO", "bp": 12.5},
    "EURUSD": {"tick": 0.00001, "template": "FX"},   # no preset: costs INCOMPLETE
}
TICKERID_TO_SYMBOL = {"CME_MINI:NQ1!": "NQ", "CME_MINI:MNQ1!": "MNQ", "CME_MINI:ES1!": "ES", "CME_MINI:MES1!": "MES",
                      "CBOT_MINI:YM1!": "YM", "CME_MINI:RTY1!": "RTY", "COMEX:GC1!": "GC", "NYMEX:CL1!": "CL",
                      "BINANCE:BTCUSDT": "BTC", "FX:EURUSD": "EURUSD"}

PARAMS: Dict[str, Any] = {
    "H": 60,
    "mode": "BALANCED",             # FAST | BALANCED (ARCH §12.4 default BALANCED)
    "invalid_rule": "at_or_beyond",  # D1
    "target_gap": "at_or_beyond",    # D2
    "warm_bar": WARM_BAR,            # D8
    "ring": RING,
    "geo_n": GEO_N,
    "default_a": DEFAULT_A,
    "default_b": DEFAULT_B,
    "round_levels": False,           # D6
    "W_cal": None,                   # D11 (None = max(10,000, 1,300·S_p))
    "rho_tpl": None,                 # D11 (None = by symbol template)
    "placebo_perm": "surrogate",     # D8: surrogate | all | export
    # surrogate marker stream (compute only)
    "sur_pivot_lens": [21],          # pivot pools p bars each side, confirmed at i + p (rate check: usage card §6)
    "sur_eject_atr": 15.0,           # pools beyond 15 ATR are dropped (ARCH §4.2 E6 ejection)
    "sur_tgt_band": [0.25, 6.0],
    "sur_stop_band": [0.5, 8.0],
    "sur_approach_k": 0.42156,       # d_app = 0.42156·sqrt(H) (ARCH §8.3 / MATH: p0 0.5-crossing at lvr 0)
    "cooldown": COOLDOWN,
    "marked_cap": MARKED_CAP,
}


# =====================================================================================================================
# Small helpers
# =====================================================================================================================
def tf_ms_of(tf: Any) -> int:
    """timeframe.in_seconds()·1000 for a run_pinets.mjs --tf value ('60', '5', '1h', '5m', '240', 'D', 'W')."""
    s = str(tf).strip()
    if re.fullmatch(r"\d+", s):
        return int(s) * 60_000
    m = re.fullmatch(r"(\d+)h", s, flags=re.I)
    if m:
        return int(m.group(1)) * 3_600_000
    m = re.fullmatch(r"(\d+)m", s)
    if m:
        return int(m.group(1)) * 60_000
    m = re.fullmatch(r"(\d*)([SDW])", s)
    if m:
        k = int(m.group(1) or 1)
        return k * {"S": 1, "D": 86_400, "W": 604_800}[m.group(2)] * 1000
    raise ValueError(f"timeframe {tf!r} not understood")


def _id_parts(data: str) -> Tuple[Optional[str], Optional[str]]:
    b = os.path.basename(str(data))
    m = re.match(r"([A-Za-z0-9]+)_(\d+[mhD]|D|W)", b)
    return (m.group(1).upper(), m.group(2)) if m else (None, None)


def symbol_spec(symbol: str) -> Dict[str, Any]:
    s = str(symbol).upper()
    if s not in SYMBOLS:
        raise ValueError(f"unknown symbol {symbol!r}; presets: {sorted(SYMBOLS)}")
    return dict(SYMBOLS[s], symbol=s)


def preset_cost(symbol: str, C: Any) -> np.ndarray:
    """ARCH §11.1 BASE round-trip cost in price units with m = 1 (D4): CME presets rt_ticks·tick; crypto C·bp/10⁴;
    no preset -> na (INCOMPLETE)."""
    sp = symbol_spec(symbol)
    Cx = np.asarray(C, dtype=np.float64)
    if "rt_ticks" in sp:
        return np.full(Cx.shape, sp["rt_ticks"] * sp["tick"])
    if "bp" in sp:
        return Cx * sp["bp"] / 1e4
    return np.full(Cx.shape, NAN)


def tau_of(time_ms: Any, tf_ms: int) -> np.ndarray:
    """τ = floor(time / tf_ms) (ARCH principle 6; MATH notation table)."""
    return np.floor_divide(np.asarray(time_ms, dtype=np.int64), int(tf_ms))


def placebo_side(tau: Any) -> Any:
    """MATH F-65 [AI-9]: x = τ mod P_h, h1 = (x² + 12,345) mod P_h, h2 = (h1² + 54,321) mod P_h, side = +1 if
    h2 > floor(P_h/2) else −1. Every intermediate < 2⁵³ (exact in int64 and in doubles). Scalar or array."""
    if np.ndim(tau) == 0:
        x = int(tau) % P_H
        h1 = (x * x + HASH_C1) % P_H
        h2 = (h1 * h1 + HASH_C2) % P_H
        return 1 if h2 > P_H // 2 else -1
    x = np.asarray(tau, dtype=np.int64) % P_H
    h1 = (x * x + HASH_C1) % P_H
    h2 = (h1 * h1 + HASH_C2) % P_H
    return np.where(h2 > P_H // 2, 1, -1).astype(np.int64)


def placebo_side_float(tau: float) -> int:
    """The same hash evaluated in IEEE doubles (what a float-typed Pine expression computes): exact because every
    intermediate is < 2⁵³. Used by the tests to show int and float forms agree."""
    x = math.fmod(float(tau), float(P_H))
    h1 = math.fmod(x * x + HASH_C1, float(P_H))
    h2 = math.fmod(h1 * h1 + HASH_C2, float(P_H))
    return 1 if h2 > math.floor(P_H / 2) else -1


def u_cs(v: float, rho: float = RHO_CS, alpha: float = ALPHA_CS) -> float:
    """MATH §A8: u(v) = sqrt((v + ρ)·ln((v + ρ)/(ρ·α²))), ρ = 10, α = 0.05; v floored at 0; na in -> na out."""
    if v is None or v != v:
        return NAN
    v = max(float(v), 0.0)
    return math.sqrt((v + rho) * math.log((v + rho) / (rho * alpha * alpha)))


def wilson(k: float, n: float, z: float = Z_WILSON) -> Tuple[float, float]:
    """MATH F-66 (v2 f_wilson): [c ± m], c = (p + z²/2n)/(1 + z²/n), m = z·sqrt(p(1−p)/n + z²/4n²)/(1 + z²/n)."""
    if not (n > 0):
        return NAN, NAN
    p = k / n
    den = 1.0 + z * z / n
    c = (p + z * z / (2.0 * n)) / den
    m = z * math.sqrt(max(p * (1.0 - p) / n + z * z / (4.0 * n * n), 0.0)) / den
    return c - m, c + m


def median_pine(x: Sequence[float], rule: str = "mean_mid") -> float:
    """array.median (docs mirror reference/array.md: na on an empty array; the even-count rule is DOCS-SILENT).
    'mean_mid' = mean of the two middle values (PineTS 0.13.1 `Rh`); 'lower' = the lower middle (alternative)."""
    v = sorted(float(t) for t in x if t == t)
    if not v:
        return NAN
    k = len(v) // 2
    if len(v) % 2:
        return v[k]
    return (v[k - 1] + v[k]) / 2.0 if rule == "mean_mid" else v[k - 1]


def pine_round(x: float) -> int:
    """math.round: half away from zero (the docs mirror; positive arguments only here)."""
    return int(math.floor(float(x) + 0.5)) if x >= 0 else -int(math.floor(-float(x) + 0.5))


def verdict_constants(H: int, tf_ms: int, template: Optional[str], *, W_cal: Optional[int] = None,
                      rho: Optional[float] = None) -> Dict[str, Any]:
    """D11: S_p = max(1, round(H/12)); W_cal = max(10,000, 1,300·S_p) (or input); B_d = round(86,400/tf_s);
    W_blk = max(2H, min(max(4H, B_d), W_cal/25)) floored at ceil(W_cal/250); W_blkτ = ceil(W_blk/ρ_tpl)."""
    tf_s = int(tf_ms) // 1000
    H = int(H)
    S_p = max(1, pine_round(H / 12.0))
    Wc = int(max(W_CAL_MIN, W_CAL_PER_SP * S_p) if W_cal is None else W_cal)
    B_d = pine_round(86_400.0 / tf_s)
    w = float(max(2 * H, min(max(4 * H, B_d), Wc / 25.0)))
    W_blk = max(w, float(math.ceil(Wc / 250.0)))
    if rho is None:
        if tf_s >= 7 * 86_400 or template in (None, "CRYPTO"):
            rho = 1.0
        elif tf_s >= 86_400:
            rho = 0.71
        else:
            rho = RHO_TPL[template]
    W_blk_tau = int(math.ceil(W_blk / float(rho)))
    return {"H": H, "S_p": S_p, "W_cal": Wc, "B_d": B_d, "W_blk": W_blk, "rho_tpl": float(rho),
            "W_blk_tau": W_blk_tau, "tf_ms": int(tf_ms), "template": template}


def _num16(x: float) -> str:
    """str.tostring(x, "#.################") as PineTS prints it; na -> NaN (str.tostring(na))."""
    if x is None or x != x:
        return "NaN"
    s_ = f"{float(x):.16f}".rstrip("0").rstrip(".")
    return "0" if s_ in ("-0", "") else s_


def _f(x: Any) -> float:
    if x is None:
        return NAN
    if isinstance(x, str):
        t = x.strip()
        if t in ("", "NaN", "nan", "na"):
            return NAN
        return float(t)
    return float(x)


# =====================================================================================================================
# The O7 engine (MATH F-63; ARCH §12.8; E17 T6)
# =====================================================================================================================
def o7_trade(o: np.ndarray, h: np.ndarray, l: np.ndarray, cl: np.ndarray, bar: int, side: int, T: float, I: float,
             cost: float, S: float, H: int, tick: float, *, invalid_rule: str = "at_or_beyond",
             target_gap: str = "at_or_beyond") -> Dict[str, Any]:
    """One O7 record emitted at `bar` (its emission bar). Pure; arrays are the run's bars (0 = first bar).

    Returns status (PENDING / TARGET / STOP / TIME / INVALID), entryBar, fill, exitBar (= the resolution bar; the
    entry bar for INVALID), exit, tie (stop and target both on the exit bar), gap (exit at the open on a gap),
    grossR = s·(exit − fill)/S, netR = (s·(exit − fill) − cost)/S. PENDING: the entry or the exit lies beyond the
    data (entryBar/fill set when the entry bar exists)."""
    n = len(cl)
    d = int(side)
    out = {"status": PENDING, "entryBar": -1, "fill": NAN, "exitBar": -1, "exit": NAN, "tie": 0, "gap": 0,
           "grossR": NAN, "netR": NAN}
    e = int(bar) + 1
    if e >= n:
        return out
    en = float(o[e])
    out["entryBar"], out["fill"] = e, en
    if invalid_rule == "at_or_beyond":
        inval = d * (en - I) <= 0 or d * (T - en) <= 0
    elif invalid_rule == "strict":
        inval = d * (en - I) < 0 or d * (T - en) < 0
    else:
        raise ValueError(invalid_rule)
    if inval:
        out["status"], out["exitBar"] = INVALID, e
        return out
    last = int(bar) + int(H)
    px, st, xb = NAN, PENDING, -1
    for b in range(e, min(last, n - 1) + 1):
        if b > e:                                              # D2: gap exits only after the entry bar
            if d * (o[b] - I) <= 0:
                px, st, xb, out["gap"] = float(o[b]), STOP, b, 1
                break
            tg = (d * (o[b] - T) >= 0) if target_gap == "at_or_beyond" else (d * (o[b] - T) >= tick)
            if tg:
                px, st, xb, out["gap"] = float(o[b]), TARGET, b, 1
                break
        if d == 1:
            sh, th = l[b] <= I, h[b] >= T + tick
        else:
            sh, th = h[b] >= I, l[b] <= T - tick
        if sh:                                                 # stop first when both on one bar
            px, st, xb, out["tie"] = float(I), STOP, b, int(bool(th))
            break
        if th:
            px, st, xb = float(T), TARGET, b
            break
        if b == last:
            px, st, xb = float(cl[b]), TIME, b
            break
    if st == PENDING:
        return out
    g = d * (px - en)
    out.update(status=st, exitBar=xb, exit=px, grossR=g / S if S > 0 else NAN,
               netR=(g - cost) / S if S > 0 else NAN)
    return out


def simulate(df: pd.DataFrame, opens: pd.DataFrame, H: int, tick: float, *, invalid_rule: str = "at_or_beyond",
             target_gap: str = "at_or_beyond") -> pd.DataFrame:
    """Run o7_trade on every open record (columns role, bar, side, C, T, I, c; S = abs(C − I)). Returns the records
    with S, CRR = c/S and the outcome columns appended, in the input order (= the open order)."""
    o, h, l, cl = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    rows = []
    for r in opens.itertuples(index=False):
        S = abs(float(r.C) - float(r.I))
        res = o7_trade(o, h, l, cl, int(r.bar), int(r.side), float(r.T), float(r.I), float(r.c), S, H, tick,
                       invalid_rule=invalid_rule, target_gap=target_gap)
        res["S"], res["CRR"] = S, (float(r.c) / S if S > 0 else NAN)
        rows.append(res)
    out = opens.reset_index(drop=True).copy()
    res = pd.DataFrame(rows, index=out.index, columns=["S", "CRR", "status", "entryBar", "fill", "exitBar", "exit",
                                                        "tie", "gap", "grossR", "netR"])
    for c_ in res.columns:
        out[c_] = res[c_]
    return out


# =====================================================================================================================
# Mirror and placebo opens (MATH F-64, F-65)
# =====================================================================================================================
def mirror_opens(markers: pd.DataFrame) -> pd.DataFrame:
    """F-64 (E17 T6 mirror): per marker, side −s, target = I, stop = T, same C, c and emission bar."""
    m = markers.copy()
    out = m.assign(role="R", side=-m["side"].astype(int), T=m["I"], I=m["T"])
    return out[list(m.columns)]


def marker_geometry(markers: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """D7: a = abs(T − C)/A and b = abs(C − I)/A at each marker's decision bar (A = the record's ATR14)."""
    A = markers["A"].to_numpy(dtype=np.float64)
    a = np.abs(markers["T"].to_numpy(dtype=np.float64) - markers["C"].to_numpy(dtype=np.float64)) / A
    b = np.abs(markers["C"].to_numpy(dtype=np.float64) - markers["I"].to_numpy(dtype=np.float64)) / A
    return a, b


def placebo_slots(time_ms: np.ndarray, tf_ms: int, H: int, warm_bar: int = WARM_BAR) -> np.ndarray:
    """Bars with τ mod H = 0 and bar_index ≥ warm_bar (D8), ascending."""
    tau = tau_of(time_ms, tf_ms)
    idx = np.flatnonzero(tau % int(H) == 0)
    return idx[idx >= int(warm_bar)]


def placebo_opens(df: pd.DataFrame, A: np.ndarray, markers: pd.DataFrame, H: int, tf_ms: int, symbol: str, *,
                  perm: Optional[Mapping[int, int]] = None, perm_mode: str = "surrogate", warm_bar: int = WARM_BAR,
                  geo_n: int = GEO_N, default_a: float = DEFAULT_A, default_b: float = DEFAULT_B,
                  round_levels: bool = False, tick: Optional[float] = None, mode: int = MODE_BAL,
                  median_rule: str = "mean_mid", cost: Optional[np.ndarray] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """F-65 placebo opens and the slot table.

    perm_mode: 'surrogate' (A valid and c/(b·A) < 0.05; compute), 'all' (every slot with A valid), 'export'
    (perm = {bar: 1 opened / 2 skipped [code]} from the Pine stream; the slot opens iff the Pine opened it).
    Returns (opens: role P, bar, time, tau, side, C, T, I, mode, c, A, geo, a, b; slots: bar, time, tau, side,
    status, code, geo, a, b)."""
    t = df["time"].to_numpy(dtype=np.int64)
    cl = df["close"].to_numpy(dtype=np.float64)
    tau = tau_of(t, tf_ms)
    c_all = preset_cost(symbol, cl) if cost is None else np.asarray(cost, dtype=np.float64)
    mk = markers.sort_values("bar", kind="mergesort") if len(markers) else markers
    ma, mb = marker_geometry(mk) if len(mk) else (np.array([]), np.array([]))
    mbar = mk["bar"].to_numpy(dtype=np.int64) if len(mk) else np.array([], dtype=np.int64)
    opens, slots = [], []
    for b in placebo_slots(t, tf_ms, H, warm_bar):
        b = int(b)
        s = placebo_side(int(tau[b]))
        k = int(np.searchsorted(mbar, b, side="right"))        # markers emitted at bars <= b (D7)
        if k >= geo_n:
            a = median_pine(ma[k - geo_n:k], median_rule)
            bb = median_pine(mb[k - geo_n:k], median_rule)
            geo = 1
        else:
            a, bb, geo = float(default_a), float(default_b), 0
        Ab, Cb, cb = float(A[b]), float(cl[b]), float(c_all[b])
        T = Cb + s * a * Ab
        I = Cb - s * bb * Ab
        if round_levels and tick:
            T, I = round(T / tick) * tick, round(I / tick) * tick
        if perm_mode == "export":
            pv = (perm or {}).get(b, (SLOT_SKIPPED, 0))
            st, code = (int(pv[0]), int(pv[1])) if isinstance(pv, tuple) else (int(pv), 0)
            ok = st == SLOT_OPENED
        elif perm_mode == "all":
            ok = Ab == Ab and Ab > 0 and cb == cb
            code = 0 if ok else 1
        else:
            Sb = bb * Ab
            ok = Ab == Ab and Ab > 0 and cb == cb and Sb > 0 and cb / Sb < CRR_OK
            code = 0 if ok else 4
        slots.append({"bar": b, "time": int(t[b]), "tau": int(tau[b]), "side": s,
                      "status": SLOT_OPENED if ok else SLOT_SKIPPED, "code": code, "geo": geo, "a": a, "b": bb})
        if ok:
            opens.append({"role": "P", "bar": b, "time": int(t[b]), "tau": int(tau[b]), "side": s, "C": Cb, "T": T,
                          "I": I, "mode": mode, "c": cb, "A": Ab, "geo": geo, "a": a, "b": bb})
    cols_o = ["role", "bar", "time", "tau", "side", "C", "T", "I", "mode", "c", "A", "geo", "a", "b"]
    cols_s = ["bar", "time", "tau", "side", "status", "code", "geo", "a", "b"]
    return pd.DataFrame(opens, columns=cols_o), pd.DataFrame(slots, columns=cols_s)


# =====================================================================================================================
# Statistics: blocks, verdict (F-67), Here line (F-66)
# =====================================================================================================================
def _block_dev(r: np.ndarray, blk: np.ndarray, mu: float) -> Dict[int, float]:
    out: Dict[int, float] = collections.defaultdict(float)
    for x, g in zip(r, blk):
        out[int(g)] += float(x) - mu
    return out


def cluster_var(r: np.ndarray, blk: np.ndarray) -> Tuple[float, int]:
    """V = G/(G − 1)·Σ_g (S_g − N_g·mean)² over the blocks of r (MATH §A8); (na, G) when G < 2."""
    if len(r) == 0:
        return NAN, 0
    mu = float(np.mean(r))
    dev = _block_dev(r, blk, mu)
    G = len(dev)
    if G < 2:
        return NAN, G
    return G / (G - 1) * sum(v * v for v in dev.values()), G


def verdict_stats(rM: np.ndarray, bM: np.ndarray, rP: np.ndarray, bP: np.ndarray, *, delta: float = DELTA,
                  min_neff: float = MIN_NEFF, min_blocks: int = MIN_BLOCKS) -> Dict[str, Any]:
    """F-67 (RT_math M-5, M-25, M-26): Δ̂ = r̄_M − r̄_P on R before costs; V̂_Δ = G/(G − 1)·Σ_g [(S_Mg − n_Mg r̄_M)/n_M
    − (S_Pg − n_Pg r̄_P)/n_P]² over the common blocks; h = u(n_M²·V̂_Δ)/n_M; CS = Δ̂ ± h; MDE = 0.02 + h + 0.84·√V̂_Δ;
    code per D13; n_eff,M per D12."""
    rM, bM, rP, bP = (np.asarray(x) for x in (rM, bM, rP, bP))
    nM, nP = len(rM), len(rP)
    out = {"nM": nM, "nP": nP, "G": 0, "muM": NAN, "muP": NAN, "dHat": NAN, "VD": NAN, "h": NAN, "lo": NAN,
           "hi": NAN, "mde": NAN, "deffM": NAN, "neffM": NAN, "code": V_NONE, "fixed_hw": NAN}
    if nM:
        out["muM"] = float(np.mean(rM))
        VM, GM = cluster_var(rM, bM)
        ss = float(np.sum((rM - out["muM"]) ** 2))
        deff = max(1.0, VM / ss) if (VM == VM and ss > 0) else 1.0
        out["deffM"], out["neffM"] = deff, nM / deff
    if nP:
        out["muP"] = float(np.mean(rP))
    blocks = set(int(x) for x in bM) | set(int(x) for x in bP)
    G = len(blocks)
    out["G"] = G
    if nM < 2 or nP < 2 or G < 2:
        return out
    dM = _block_dev(rM, bM, out["muM"])
    dP = _block_dev(rP, bP, out["muP"])
    VD = G / (G - 1) * sum((dM.get(g, 0.0) / nM - dP.get(g, 0.0) / nP) ** 2 for g in blocks)
    dHat = out["muM"] - out["muP"]
    h = u_cs(nM * nM * VD) / nM
    lo, hi = dHat - h, dHat + h
    out.update(dHat=dHat, VD=VD, h=h, lo=lo, hi=hi, mde=delta + h + Z_MDE * math.sqrt(VD),
               fixed_hw=1.96 * math.sqrt(VD))
    if out["neffM"] >= min_neff - NEFF_EPS and G >= min_blocks:          # D18 float guard
        if lo > delta:
            out["code"] = V_BEATS
        elif hi < -delta:
            out["code"] = V_WORSE
        elif lo > -delta and hi < delta:
            out["code"] = V_NOMAT
        else:
            out["code"] = V_INCONC
    return out


def here_stats(status: np.ndarray, netR: np.ndarray, blk: np.ndarray) -> Dict[str, Any]:
    """F-66 / ARCH §12.7 "Here" and "Placebo" lines over one ring: k = TARGET exits, n = closed records, Wilson on
    (k/deff, n/deff) (D14), mean net R ± u(V)/n."""
    n = len(status)
    out = {"n": n, "k": 0, "share": NAN, "wlo": NAN, "whi": NAN, "deff": NAN, "mean": NAN, "lo": NAN, "hi": NAN,
           "collecting": n < HERE_MIN}
    if n == 0:
        return out
    y = (np.asarray(status) == TARGET).astype(np.float64)
    k = int(y.sum())
    p = k / n
    dev = _block_dev(y, blk, p)
    G = len(dev)
    deff = 1.0
    if G >= 2 and 0 < p < 1:
        V = G / (G - 1) * sum(v * v for v in dev.values())
        deff = max(1.0, V / (n * p * (1 - p)))
    wlo, whi = wilson(k / deff, n / deff)
    mu = float(np.mean(netR))
    Vn, Gn = cluster_var(np.asarray(netR, dtype=np.float64), blk)
    hw = u_cs(Vn) / n if Vn == Vn else NAN
    out.update(k=k, share=p, wlo=wlo, whi=whi, deff=deff, mean=mu, lo=mu - hw, hi=mu + hw)
    return out


# =====================================================================================================================
# Ledgers over time (rings of 300, per-bar verdict series)
# =====================================================================================================================
TIMELINE_COLUMNS = ["open", "nM", "nP", "nPall", "G", "dHat", "VD", "h", "lo", "hi", "mde", "neffM", "verdict",
                    "hereN", "hereK", "hereMean", "hereLo", "hereHi", "hereWlo", "hereWhi", "plN", "plK", "plMean",
                    "mirN", "mirMean", "inv", "invM", "invP", "skip", "slot", "plSide"]


def ledger_timeline(n_bars: int, recs: pd.DataFrame, consts: Mapping[str, Any], *, slots: Optional[pd.DataFrame] = None,
                    ring: int = RING) -> pd.DataFrame:
    """Per-bar ledger state at the end of each bar (ARCH §4.2 E14 order: closes first, then opens).

    recs: simulated records (role, bar, tau, geo, status, entryBar, exitBar, grossR, netR) in open order.
    Columns: TIMELINE_COLUMNS (open = records opened and not closed, all roles; nM = marker ring size; nP = its
    median-geometry placebo records; nPall = placebo ring size; verdict = code; inv* = cumulative invalid fills;
    skip = cumulative skipped placebo slots; slot = 1 opened / 2 skipped on slot bars else 0; plSide = hashed side
    on slot bars else 0)."""
    W = int(consts["W_blk_tau"])
    r = recs.reset_index(drop=True).copy()
    r["seq"] = np.arange(len(r))
    r["block"] = np.floor_divide(r["tau"].to_numpy(dtype=np.int64), W) if len(r) else np.array([], dtype=np.int64)
    if "geo" not in r.columns:
        r["geo"] = np.nan
    st = r["status"].to_numpy(dtype=np.int64) if len(r) else np.array([], dtype=np.int64)
    closed = np.isin(st, (TARGET, STOP, TIME))
    inval = st == INVALID
    close_bar = np.where(closed, r["exitBar"].to_numpy(dtype=np.int64) if len(r) else 0,
                         np.where(inval, r["entryBar"].to_numpy(dtype=np.int64) if len(r) else 0, -1))
    out = {c_: np.full(n_bars, NAN) for c_ in TIMELINE_COLUMNS}
    opened = np.zeros(n_bars + 1, dtype=np.int64)
    gone = np.zeros(n_bars + 1, dtype=np.int64)
    for b0, cb in zip(r["bar"].to_numpy(dtype=np.int64) if len(r) else [], close_bar):
        if 0 <= b0 < n_bars:
            opened[b0] += 1
        if 0 <= cb < n_bars:
            gone[cb] += 1
    out["open"] = (np.cumsum(opened) - np.cumsum(gone))[:n_bars].astype(np.float64)
    for col, roles in (("inv", ROLES), ("invM", ("M",)), ("invP", ("P",))):
        cnt = np.zeros(n_bars + 1)
        m = inval & r["role"].isin(roles).to_numpy() if len(r) else np.array([], dtype=bool)
        for cb in close_bar[m]:
            cnt[cb] += 1
        out[col] = np.cumsum(cnt)[:n_bars]
    sk = np.zeros(n_bars + 1)
    out["slot"] = np.zeros(n_bars)
    out["plSide"] = np.zeros(n_bars)
    if slots is not None and len(slots):
        for s_ in slots.itertuples(index=False):
            if 0 <= s_.bar < n_bars:
                out["slot"][s_.bar] = s_.status
                out["plSide"][s_.bar] = s_.side
                if s_.status == SLOT_SKIPPED:
                    sk[s_.bar] += 1
    out["skip"] = np.cumsum(sk)[:n_bars]
    # closes in (close bar, open order)
    order = np.lexsort((r["seq"].to_numpy(), close_bar)) if len(r) else np.array([], dtype=np.int64)
    order = [i for i in order if closed[i]]
    rings: Dict[str, collections.deque] = {x: collections.deque(maxlen=int(ring)) for x in ROLES}
    gR = r["grossR"].to_numpy(dtype=np.float64) if len(r) else np.array([])
    nR = r["netR"].to_numpy(dtype=np.float64) if len(r) else np.array([])
    blk = r["block"].to_numpy(dtype=np.int64) if len(r) else np.array([], dtype=np.int64)
    geo = r["geo"].to_numpy(dtype=np.float64) if len(r) else np.array([])
    role = r["role"].to_numpy() if len(r) else np.array([])
    ptr = 0
    state: Dict[str, float] = {c_: NAN for c_ in TIMELINE_COLUMNS}
    state.update(nM=0, nP=0, nPall=0, G=0, verdict=V_NONE, hereN=0, hereK=0, plN=0, plK=0, mirN=0)
    for b in range(n_bars):
        changed = False
        while ptr < len(order) and close_bar[order[ptr]] == b:
            i = order[ptr]
            rings[str(role[i])].append(i)
            ptr += 1
            changed = True
        if changed:
            iM = np.array(rings["M"], dtype=np.int64)
            iP = np.array(rings["P"], dtype=np.int64)
            iR = np.array(rings["R"], dtype=np.int64)
            iPv = iP[geo[iP] == 1] if len(iP) else iP
            vs = verdict_stats(gR[iM], blk[iM], gR[iPv], blk[iPv])
            hm = here_stats(st[iM], nR[iM], blk[iM])
            hp = here_stats(st[iP], nR[iP], blk[iP])
            state.update(nM=len(iM), nP=len(iPv), nPall=len(iP), G=vs["G"], dHat=vs["dHat"], VD=vs["VD"],
                         h=vs["h"], lo=vs["lo"], hi=vs["hi"], mde=vs["mde"], neffM=vs["neffM"], verdict=vs["code"],
                         hereN=hm["n"], hereK=hm["k"], hereMean=hm["mean"], hereLo=hm["lo"], hereHi=hm["hi"],
                         hereWlo=hm["wlo"], hereWhi=hm["whi"], plN=hp["n"], plK=hp["k"], plMean=hp["mean"],
                         mirN=len(iR), mirMean=float(np.mean(nR[iR])) if len(iR) else NAN)
        for c_ in ("nM", "nP", "nPall", "G", "dHat", "VD", "h", "lo", "hi", "mde", "neffM", "verdict", "hereN",
                   "hereK", "hereMean", "hereLo", "hereHi", "hereWlo", "hereWhi", "plN", "plK", "plMean", "mirN",
                   "mirMean"):
            out[c_][b] = state[c_]
    return pd.DataFrame(out, columns=TIMELINE_COLUMNS)


# =====================================================================================================================
# Surrogate marker stream (compute only; NOT the APEX S14 logic)
# =====================================================================================================================
def surrogate_markers(df: pd.DataFrame, A: np.ndarray, H: int, symbol: str, *, mode: int = MODE_BAL,
                      p: Optional[Mapping[str, Any]] = None) -> pd.DataFrame:
    """A deterministic stand-in for S14's marker stream on real bars (D8 surrogate, documented in the usage card).

    Pools: pivot highs/lows with p in sur_pivot_lens bars on each side (strictly beyond the p previous bars, at or
    beyond the p next ones), inserted at i + p, removed when a later bar touches them or when they lie beyond 15 ATR;
    keys = round(level/tick). Targets must be untouched on the decision bar (BSL above its high, SSL below its low).
    Side s: the side whose nearest target in [0.25, 6] ATR is nearer (no tie, no
    marker). Approaching: a <= 0.42156·sqrt(H). Stop: the nearest opposite pool with b in [0.5, 8] ATR. Cost OK:
    c/S < 0.05 with the preset c (D4). Warm: bar_index >= 513. Persistence (ARCH §12.2): one marker per (side,
    round(T/tick)) in a 200-key FIFO; >= 6 bars since that side's last marker; no marker while that side's scenario
    is LIVE (display lifecycle: target by a one-tick trade-through, invalidation by touch, expiry at emission + H,
    replaced by an opposite marker). BALANCED (E16 A.6): qualify at t, emit at t + 1 iff s·(C_{t+1} − C_t) > 0 and
    the bar touched neither T nor I (and t + 1 is warm); T, I, C, A, c stay frozen at t.
    Returns role M, bar (emission), dbar (decision), time, tau(empty), side, C, T, I, mode, c, A, key."""
    q = dict(PARAMS)
    q.update(p or {})
    sp = symbol_spec(symbol)
    tick = sp["tick"]
    o, hi, lo, cl = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    t = df["time"].to_numpy(dtype=np.int64)
    n = len(cl)
    cost = preset_cost(symbol, cl)
    # pivot pools: a high strictly above the p previous highs and >= the p next ones, confirmed at i + p; it stays a
    # pool until a later bar touches it (high >= level) or it lies beyond sur_eject ATR (ARCH ejection 15·atrE)
    confirm: Dict[int, List[Tuple[int, float]]] = collections.defaultdict(list)
    for p_ in [int(x) for x in q["sur_pivot_lens"]]:
        sh, sl_ = pd.Series(hi), pd.Series(lo)
        lmax = sh.rolling(p_, min_periods=p_).max().shift(1).to_numpy()
        rmax = sh[::-1].rolling(p_, min_periods=p_).max().shift(1).to_numpy()[::-1]
        lmin = sl_.rolling(p_, min_periods=p_).min().shift(1).to_numpy()
        rmin = sl_[::-1].rolling(p_, min_periods=p_).min().shift(1).to_numpy()[::-1]
        with np.errstate(invalid="ignore"):
            ph = np.flatnonzero((hi > lmax) & (hi >= rmax))
            pl_ = np.flatnonzero((lo < lmin) & (lo <= rmin))
        for i in ph:
            confirm[int(i) + p_].append((1, float(hi[i])))
        for i in pl_:
            confirm[int(i) + p_].append((-1, float(lo[i])))
    pools: Dict[int, Dict[int, float]] = {1: {}, -1: {}}      # side -> {key: level}
    eject = float(q["sur_eject_atr"])
    t_lo, t_hi = q["sur_tgt_band"]
    s_lo, s_hi = q["sur_stop_band"]
    d_app = float(q["sur_approach_k"]) * math.sqrt(H)
    warm = int(q["warm_bar"])
    cool = int(q["cooldown"])
    marked: collections.deque = collections.deque()
    marked_set = set()
    last_mk = {1: -10 ** 9, -1: -10 ** 9}
    scen: Optional[Dict[str, Any]] = None
    pend: Dict[int, Dict[str, Any]] = {}
    recs: List[Dict[str, Any]] = []

    def nearest(levels: np.ndarray, Cb: float, Ab: float, side: int, band: Tuple[float, float], untouched: float):
        best = None
        for lv in levels:
            if lv != lv:
                continue
            if side == 1 and not lv > untouched:
                continue
            if side == -1 and not lv < untouched:
                continue
            dist = side * (lv - Cb) / Ab
            if band[0] <= dist <= band[1] and (best is None or dist < best[1]):
                best = (float(lv), dist)
        return best

    def emit(bar: int, q_: Dict[str, Any]) -> None:
        nonlocal scen
        recs.append({"role": "M", "bar": bar, "dbar": q_["dbar"], "time": int(t[bar]), "side": q_["side"],
                     "C": q_["C"], "T": q_["T"], "I": q_["I"], "mode": mode, "c": q_["c"], "A": q_["A"],
                     "key": q_["key"]})
        last_mk[q_["side"]] = bar
        k = (q_["side"], q_["key"])
        marked.append(k)
        marked_set.add(k)
        while len(marked) > int(q["marked_cap"]):
            marked_set.discard(marked.popleft())
        scen = {"side": q_["side"], "T": q_["T"], "I": q_["I"], "end": bar + H}

    for b in range(n):
        # 1. scenario display lifecycle on this bar (resolve before new markers)
        if scen is not None:
            s_ = scen["side"]
            if s_ == 1:
                hit_i, hit_t = lo[b] <= scen["I"], hi[b] >= scen["T"] + tick
            else:
                hit_i, hit_t = hi[b] >= scen["I"], lo[b] <= scen["T"] - tick
            if hit_i or hit_t or b >= scen["end"]:
                scen = None
        # 2. BALANCED confirmation of the pending qualifications from b − 1
        for s_ in (1, -1):
            pq = pend.pop(s_, None)
            if pq is None:
                continue
            if s_ == 1:
                untouched = hi[b] < pq["T"] and lo[b] > pq["I"]
            else:
                untouched = lo[b] > pq["T"] and hi[b] < pq["I"]
            if s_ * (cl[b] - pq["C"]) > 0 and untouched and b >= warm and not (scen and scen["side"] == s_):
                emit(b, pq)
        # 3. pools: drop those touched on this bar, add those confirmed on it, eject far ones
        for k_, lv in list(pools[1].items()):
            if hi[b] >= lv:
                del pools[1][k_]
        for k_, lv in list(pools[-1].items()):
            if lo[b] <= lv:
                del pools[-1][k_]
        for s_, lv in confirm.get(b, []):
            if (s_ == 1 and lv > hi[b]) or (s_ == -1 and lv < lo[b]):
                pools[s_][int(round(lv / tick))] = lv
        Ab, Cb, cb = A[b], cl[b], cost[b]
        if Ab == Ab and Ab > 0:
            for s_ in (1, -1):
                for k_, lv in list(pools[s_].items()):
                    if abs(lv - Cb) > eject * Ab:
                        del pools[s_][k_]
        # 4. qualification at b
        if b < warm or not (Ab == Ab and Ab > 0) or cb != cb:
            continue
        lv_up = np.fromiter(pools[1].values(), dtype=np.float64)
        lv_dn = np.fromiter(pools[-1].values(), dtype=np.float64)
        up = nearest(lv_up, Cb, Ab, 1, (t_lo, t_hi), hi[b])
        dn = nearest(lv_dn, Cb, Ab, -1, (t_lo, t_hi), lo[b])
        if up is None and dn is None:
            continue
        if up is not None and dn is not None:
            if up[1] == dn[1]:
                continue
            s = 1 if up[1] < dn[1] else -1
        else:
            s = 1 if up is not None else -1
        T, a = (up if s == 1 else dn)
        if a > d_app:
            continue
        stop = nearest(lv_dn if s == 1 else lv_up, Cb, Ab, -s, (s_lo, s_hi), lo[b] if s == 1 else hi[b])
        if stop is None:
            continue
        I = stop[0]
        S = abs(Cb - I)
        if not (S > 0 and cb / S < CRR_OK):
            continue
        key = int(round(T / tick))
        if (s, key) in marked_set or b - last_mk[s] < cool or (scen is not None and scen["side"] == s) or s in pend:
            continue
        qq = {"side": s, "C": float(Cb), "T": float(T), "I": float(I), "c": float(cb), "A": float(Ab), "key": key,
              "dbar": b}
        if mode == MODE_FAST:
            emit(b, qq)
        else:
            pend[s] = qq
    cols = ["role", "bar", "dbar", "time", "side", "C", "T", "I", "mode", "c", "A", "key"]
    return pd.DataFrame(recs, columns=cols)


# =====================================================================================================================
# The whole chain on one run
# =====================================================================================================================
def run_ledgers(df: pd.DataFrame, markers: pd.DataFrame, *, H: int, tf_ms: int, symbol: str,
                p: Optional[Mapping[str, Any]] = None, perm: Optional[Mapping[int, Any]] = None,
                placebo: Optional[pd.DataFrame] = None, A: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """Markers (role M rows with bar, side, C, T, I, mode, c, A) -> mirror and placebo opens, O7 outcomes for every
    record, the slot table and the per-bar timeline. `placebo` (role P opens) replaces the reference's own placebo
    opens (check replays the exported ones). Returns {records, slots, timeline, consts, A}."""
    q = dict(PARAMS)
    q.update(p or {})
    sp = symbol_spec(symbol)
    if A is None:
        A = rc.atr(df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(), 14)
    tmode = MODE_BAL if str(q["mode"]).upper().startswith("B") else MODE_FAST
    consts = verdict_constants(H, tf_ms, sp["template"], W_cal=q["W_cal"], rho=q["rho_tpl"])
    t = df["time"].to_numpy(dtype=np.int64)
    mk = markers.copy()
    if len(mk):
        mk["role"] = "M"
        mk["time"] = t[mk["bar"].to_numpy(dtype=np.int64)]
        mk["tau"] = tau_of(mk["time"].to_numpy(), tf_ms)
    pl_auto, slots = placebo_opens(df, A, mk, H, tf_ms, symbol, perm=perm, perm_mode=q["placebo_perm"],
                                   warm_bar=q["warm_bar"], geo_n=q["geo_n"], default_a=q["default_a"],
                                   default_b=q["default_b"], round_levels=q["round_levels"], tick=sp["tick"],
                                   mode=tmode)
    pl = pl_auto if placebo is None else placebo
    mi = mirror_opens(mk) if len(mk) else mk
    cols = ["role", "bar", "time", "tau", "side", "C", "T", "I", "mode", "c", "A", "geo"]
    parts = []
    for part in (mk, mi, pl):
        if len(part):
            x = part.copy()
            if "geo" not in x.columns:
                x["geo"] = np.nan
            parts.append(x[cols])
    allo = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=cols)
    # open order within a bar: markers, mirrors, placebo (ARCH §4.2 E14); across bars by bar
    rank = allo["role"].map({"M": 0, "R": 1, "P": 2})
    allo = allo.assign(_r=rank).sort_values(["bar", "_r"], kind="mergesort").drop(columns="_r").reset_index(drop=True)
    recs = simulate(df, allo, H, sp["tick"], invalid_rule=q["invalid_rule"], target_gap=q["target_gap"])
    recs["block"] = np.floor_divide(recs["tau"].to_numpy(dtype=np.int64), consts["W_blk_tau"]) if len(recs) else []
    tl = ledger_timeline(len(df), recs, consts, slots=slots, ring=q["ring"])
    return {"records": recs, "slots": slots, "timeline": tl, "consts": consts, "A": A, "placebo_ref": pl_auto}


def summarize(res: Mapping[str, Any], df: pd.DataFrame, H: int) -> Dict[str, Any]:
    """Key statistics of one run (usage card §6)."""
    r = res["records"]
    tl = res["timeline"]
    out: Dict[str, Any] = {"bars": int(len(df)), "H": int(H), "consts": dict(res["consts"])}
    for role in ROLES:
        x = r[r["role"] == role]
        st = x["status"].to_numpy(dtype=np.int64)
        cl_ = np.isin(st, (TARGET, STOP, TIME))
        d = {"opened": int(len(x)), "invalid": int((st == INVALID).sum()), "pending": int((st == PENDING).sum()),
             "target": int((st == TARGET).sum()), "stop": int((st == STOP).sum()), "time": int((st == TIME).sum()),
             "ties": int(x["tie"].sum()) if len(x) else 0, "gaps": int(x["gap"].sum()) if len(x) else 0}
        if cl_.any():
            d.update(mean_netR=float(x["netR"][cl_].mean()), mean_grossR=float(x["grossR"][cl_].mean()),
                     mean_CRR=float(x["CRR"][cl_].mean()))
        if role == "M" and len(x):
            a, b = marker_geometry(x)
            d.update(median_a=float(np.median(a)), median_b=float(np.median(b)),
                     per_1000_bars=1000.0 * len(x) / max(1, len(df) - WARM_BAR),
                     buys=int((x["side"] == 1).sum()), sells=int((x["side"] == -1).sum()))
        if role == "P" and len(x):
            d.update(geo_median=int((x["geo"] == 1).sum()), geo_default=int((x["geo"] == 0).sum()),
                     share_plus=float((x["side"] == 1).mean()))
        out[role] = d
    s = res["slots"]
    out["slots"] = {"total": int(len(s)), "opened": int((s["status"] == SLOT_OPENED).sum()) if len(s) else 0,
                    "skipped": int((s["status"] == SLOT_SKIPPED).sum()) if len(s) else 0}
    last = tl.iloc[-1] if len(tl) else None
    if last is not None:
        out["final"] = {k: (None if (isinstance(v, float) and v != v) else (float(v) if isinstance(v, float) else v))
                        for k, v in last.items()}
        out["final"]["verdict_name"] = VERDICT_NAME.get(int(last["verdict"]), "?")
        vb = tl["verdict"].to_numpy()
        out["bars_with_verdict_words"] = int((vb != V_NONE).sum())
        out["verdict_counts"] = {VERDICT_NAME[k]: int((vb == k).sum()) for k in VERDICT_NAME}
    return out


# =====================================================================================================================
# Transport: the S15O alert stream (usage card §2.1) and the canonical records CSV
# =====================================================================================================================
RECORD_COLUMNS = ["role", "bar", "time", "tau", "side", "C", "T", "I", "mode", "c", "A", "geo", "status", "entryBar",
                  "fill", "exitBar", "exit", "tie", "gap", "grossR", "netR", "S", "CRR", "block"]


def format_alert_stream(records: pd.DataFrame, slots: Optional[pd.DataFrame] = None, *,
                        with_mirror: bool = True) -> List[Dict[str, Any]]:
    """The S15O alert events the S15 writer must emit (usage card §2.1), one message per bar with events:
    Z records (closes, E14 resolution) first, then M, R (opens), then P or K (placebo slot). Tests use it to build
    synthetic harness JSON."""
    ev: Dict[int, List[str]] = collections.defaultdict(list)
    r = records.reset_index(drop=True)
    for i in range(len(r)):
        st = int(r.at[i, "status"])
        if st == PENDING:
            continue
        role = str(r.at[i, "role"])
        if role == "R" and not with_mirror:
            continue
        cb = int(r.at[i, "exitBar"])
        ev[cb].append(f"Z,{role},{int(r.at[i, 'bar'])},{st},{_num16(r.at[i, 'fill'])},{_num16(r.at[i, 'exit'])},"
                      f"{_num16(r.at[i, 'netR'])}")
    for i in range(len(r)):
        role = str(r.at[i, "role"])
        b = int(r.at[i, "bar"])
        base = f"{int(r.at[i, 'side'])},{_num16(r.at[i, 'C'])},{_num16(r.at[i, 'T'])},{_num16(r.at[i, 'I'])}," \
               f"{_num16(r.at[i, 'c'])}"
        if role == "M":
            ev[b].append(f"M,{base},{_num16(r.at[i, 'A'])},{int(r.at[i, 'mode'])}")
        elif role == "R" and with_mirror:
            ev[b].append(f"R,{base}")
        elif role == "P":
            ev[b].append(f"P,{base},{_num16(r.at[i, 'A'])},{int(r.at[i, 'geo'])}")
    if slots is not None:
        for s_ in slots.itertuples(index=False):
            if s_.status == SLOT_SKIPPED:
                ev[int(s_.bar)].append(f"K,{int(s_.code) if s_.code else 4}")
    out = []
    for bar in sorted(ev):
        out.append({"type": "alert", "id": "alert_0", "message": f"{ALERT_TAG}|v1|{bar}|" + ";".join(ev[bar]) + ";",
                    "freq": "all", "bar_index": bar})
    return out


def parse_alert_stream(alerts: Sequence[Mapping[str, Any]], times: Sequence[int], tf_ms: int
                       ) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """S15O messages -> (opens: role, bar, time, tau, side, C, T, I, c, A, mode, geo + the Pine's outcome columns
    pStatus, pExitBar, pFill, pExit, pNetR; slots: bar, time, tau, status, code; info with errors)."""
    times = list(times)
    opens: List[Dict[str, Any]] = []
    closes: Dict[Tuple[str, int], List[Tuple[int, int, float, float, float]]] = collections.defaultdict(list)
    slots: List[Dict[str, Any]] = []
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
        if "bar_index" in e and e["bar_index"] is not None and int(e["bar_index"]) != bar:
            errors.append(f"alert bar_index {e['bar_index']} != message bar {bar}")
        if not (0 <= bar < len(times)):
            errors.append(f"bar {bar} outside the run")
            continue
        tm = int(times[bar])
        for rec in [x for x in parts[3].split(";") if x]:
            f = rec.split(",")
            try:
                if f[0] in ("M", "R", "P") and len(f) >= 6:
                    d = {"role": f[0], "bar": bar, "time": tm, "tau": tm // int(tf_ms), "side": int(f[1]),
                         "C": _f(f[2]), "T": _f(f[3]), "I": _f(f[4]), "c": _f(f[5]), "A": NAN, "mode": -1,
                         "geo": NAN}
                    if f[0] == "M" and len(f) >= 8:
                        d["A"], d["mode"] = _f(f[6]), int(f[7])
                    elif f[0] == "P" and len(f) >= 8:
                        d["A"], d["geo"] = _f(f[6]), int(f[7])
                    elif f[0] != "R":
                        errors.append(f"bar {bar}: short record {rec[:40]!r}")
                    opens.append(d)
                    if f[0] == "P":
                        slots.append({"bar": bar, "time": tm, "tau": tm // int(tf_ms), "status": SLOT_OPENED,
                                      "code": 0})
                elif f[0] == "K" and len(f) >= 2:
                    slots.append({"bar": bar, "time": tm, "tau": tm // int(tf_ms), "status": SLOT_SKIPPED,
                                  "code": int(f[1])})
                elif f[0] == "Z" and len(f) >= 7:
                    closes[(f[1], int(f[2]))].append((bar, int(f[3]), _f(f[4]), _f(f[5]), _f(f[6])))
                else:
                    errors.append(f"bar {bar}: unknown record {rec[:40]!r}")
            except (ValueError, IndexError) as ex:
                errors.append(f"bar {bar}: {rec[:40]!r}: {ex}")
    op = pd.DataFrame(opens, columns=["role", "bar", "time", "tau", "side", "C", "T", "I", "c", "A", "mode", "geo"])
    op["pStatus"], op["pExitBar"], op["pFill"], op["pExit"], op["pNetR"] = PENDING, -1, NAN, NAN, NAN
    seen = set()
    for i in range(len(op)):
        key = (str(op.at[i, "role"]), int(op.at[i, "bar"]))
        if key in seen:
            errors.append(f"duplicate open {key}")
        seen.add(key)
        ev = closes.get(key, [])
        if len(ev) > 1:
            errors.append(f"record {key}: {len(ev)} close records")
        if ev:
            cb, st, fl, ex, nr = ev[0]
            op.at[i, "pStatus"], op.at[i, "pExitBar"], op.at[i, "pFill"], op.at[i, "pExit"], op.at[i, "pNetR"] = \
                st, cb, fl, ex, nr
    orphan = [k for k in closes if k not in seen]
    if orphan:
        errors.append(f"{len(orphan)} close records without an open, first {orphan[:3]}")
    sl = pd.DataFrame(slots, columns=["bar", "time", "tau", "status", "code"])
    if len(sl) and sl["bar"].duplicated().any():
        errors.append(f"{int(sl['bar'].duplicated().sum())} bars with two placebo slot records")
    return op, sl, {"messages": n_msg, "errors": errors}


def records_from_plots(run: Mapping[str, Any], tf_ms: int, titles: Mapping[str, str]) -> pd.DataFrame:
    """Fallback transport (usage card §2.2): marker opens from four per-bar plots (side ±1 on emission bars, 0 or na
    elsewhere; C, T, I on the same bars) and an optional mode plot. titles: {side, C, T, I[, mode, c, A]}."""
    plots = run.get("plots", {})

    def col(k: str) -> Optional[np.ndarray]:
        t_ = titles.get(k)
        if not t_:
            return None
        if t_ not in plots:
            raise KeyError(f"plot {t_!r} not in the run")
        return np.array([NAN if v is None else (1.0 if v is True else 0.0 if v is False else float(v))
                         for v in plots[t_]], dtype=np.float64)
    side = col("side")
    if side is None:
        raise KeyError("titles needs 'side'")
    idx = np.flatnonzero(np.nan_to_num(side) != 0)
    times = np.asarray(run["times"], dtype=np.int64)
    out = {"role": "M", "bar": idx, "time": times[idx], "tau": times[idx] // int(tf_ms),
           "side": side[idx].astype(int)}
    for k in ("C", "T", "I", "mode", "c", "A"):
        v = col(k)
        out[k] = v[idx] if v is not None else np.full(len(idx), NAN)
    return pd.DataFrame(out)


def write_table(df: pd.DataFrame, path: str, meta: Mapping[str, Any], schema: str) -> Dict[str, Any]:
    """Deterministic gzip CSV of a record table + <stem>.meta.json (provenance as refcommon.write_outputs)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    comp = {"method": "gzip", "mtime": 0, "compresslevel": 6} if path.endswith(".gz") else None
    df.to_csv(path, index=False, compression=comp, lineterminator="\n", na_rep="", float_format=None)
    side = {"schema": schema,
            "output": {"path": os.path.relpath(os.path.abspath(path), REPO), "sha256": rc.sha256_file(path),
                       "rows": int(len(df)), "columns": list(df.columns)},
            "command": {"argv": list(sys.argv), "executable": sys.executable,
                        "script_sha256": rc.sha256_file(os.path.abspath(__file__))},
            "refcommon_sha256": rc.sha256_file(os.path.join(HERE_DIR, "refcommon.py")),
            "git": rc.git_info(), "env": rc.env_info()}
    side.update({k: v for k, v in meta.items()})
    with open(rc.sidecar_path(path), "w", encoding="utf-8") as fh:
        json.dump(rc._jsonable(side), fh, indent=1, sort_keys=True)
        fh.write("\n")
    return side


# =====================================================================================================================
# check: the S15 behavioural acceptance on a PineTS run
# =====================================================================================================================
PLOT_MAP = [  # (column, titles (first found wins), mode)
    ("open", ["PARITY S15 open"], "exact"),
    ("nM", ["PARITY S15 nM"], "exact"),
    ("nP", ["PARITY S15 nP"], "exact"),
    ("G", ["PARITY S15 G"], "exact"),
    ("dHat", ["PARITY S15 dHat"], "tol"),
    ("h", ["PARITY S15 h"], "tol"),
    ("verdict", ["PARITY S15 verdict"], "exact"),
    ("neffM", ["PARITY S15 neffM"], "tol"),
    ("inv", ["PARITY S15 inv"], "exact"),
    ("skip", ["PARITY S15 skip"], "exact"),
]


def _close(a: float, b: float, tol: float) -> bool:
    if a != a or b != b:
        return (a != a) and (b != b)
    return abs(a - b) <= tol * max(1.0, abs(b))


def check(run: Mapping[str, Any], df: pd.DataFrame, *, H: int, tf_ms: int, symbol: str,
          p: Optional[Mapping[str, Any]] = None, tol: float = 1e-9, show: int = 20,
          opens: Optional[pd.DataFrame] = None, slots: Optional[pd.DataFrame] = None,
          tol_stats: float = TOL_STATS) -> Dict[str, Any]:
    """Compare a PineTS run's S15 exports with this reference (usage card §1, §4). `opens`/`slots` replace the alert
    stream (e.g. from records_from_plots or a canonical CSV). `tol` (relative, floor 1) applies to A, placebo T/I, exit
    prices and net R; `tol_stats` to the per-bar dHat/h/neffM plots (PineTS store rounding accumulates through the
    ring sums; usage card §4). Returns a report dict; report['exit'] = 0/1/2."""
    q = dict(PARAMS)
    q.update(p or {})
    sp = symbol_spec(symbol)
    tick = sp["tick"]
    rep: Dict[str, Any] = {"H": H, "symbol": symbol, "tf_ms": tf_ms, "bars": len(df), "sections": {}, "errors": []}
    times = np.asarray(run.get("times", df["time"].tolist()), dtype=np.int64)
    if len(times) != len(df) or np.any(times != df["time"].to_numpy(dtype=np.int64)):
        rep["errors"].append("run times differ from the data selection (check --data/--bars/--skip)")
        rep["exit"] = 2
        return rep
    if opens is None:
        opens, slots, info = parse_alert_stream(run.get("alerts", []), times, tf_ms)
        rep["stream"] = {"messages": info["messages"], "errors": info["errors"][:show],
                         "n_errors": len(info["errors"])}
        if info["errors"]:
            rep["errors"].append(f"{len(info['errors'])} stream errors")
    if opens is None or len(opens) == 0:
        rep["errors"].append("no S15O records in the run (is the export input on?)")
        rep["exit"] = 2
        return rep
    cl = df["close"].to_numpy(dtype=np.float64)
    A_ref = rc.atr(df["high"].to_numpy(), df["low"].to_numpy(), cl, 14)
    mk = opens[opens["role"] == "M"].reset_index(drop=True)
    mi_p = opens[opens["role"] == "R"].reset_index(drop=True)
    pl_p = opens[opens["role"] == "P"].reset_index(drop=True)
    bad: Dict[str, List[str]] = collections.defaultdict(list)

    # (1) marker records: decision close by mode, ATR, cost sanity
    sec = {"markers": int(len(mk)), "fast": int((mk["mode"] == MODE_FAST).sum()),
           "balanced": int((mk["mode"] == MODE_BAL).sum())}
    for r in mk.itertuples(index=False):
        dbar = r.bar - (1 if r.mode == MODE_BAL else 0)
        if dbar < 0 or cl[dbar] != r.C:
            bad["marker C != close[decision bar]"].append(f"bar {r.bar} mode {r.mode}: C {r.C} vs "
                                                          f"{cl[dbar] if dbar >= 0 else 'na'}")
        if r.A == r.A and not _close(r.A, A_ref[dbar], tol):
            bad["marker A != ATR14[decision bar]"].append(f"bar {r.bar}: {r.A} vs {A_ref[dbar]}")
        exp_c = preset_cost(symbol, np.array([cl[dbar]]))[0]
        if exp_c == exp_c and r.c == r.c:
            ratio = r.c / exp_c
            if not any(abs(ratio - m_) <= 1e-9 for m_ in (1.0, 1.5)):
                bad["marker c not preset x {1, 1.5} (report)"].append(f"bar {r.bar}: c {r.c} preset {exp_c}")
        if not (r.side * (r.T - r.C) > 0 and r.side * (r.C - r.I) > 0):
            bad["marker geometry (T beyond C beyond I)"].append(f"bar {r.bar}")
    rep["sections"]["markers"] = sec

    # (2) mirror construction
    if len(mi_p):
        mm = mk.merge(mi_p, on="bar", suffixes=("", "_r"), how="outer", indicator="pair")
        for r in mm.itertuples(index=False):
            if r.pair != "both":
                bad["mirror missing or orphan"].append(f"bar {r.bar}: {r.pair}")
                continue
            if not (r.side_r == -r.side and r.T_r == r.I and r.I_r == r.T and r.C_r == r.C and
                    (r.c_r == r.c or (r.c_r != r.c_r and r.c != r.c))):
                bad["mirror != (−s, T = I, I = T, same C, c)"].append(f"bar {r.bar}")
        rep["sections"]["mirror"] = {"exported": int(len(mi_p))}
    else:
        rep["sections"]["mirror"] = {"exported": 0, "note": "mirror opens not exported; derived from markers"}

    # (3) placebo slots, hash, geometry
    sl_ref = placebo_slots(times, tf_ms, H, q["warm_bar"])
    sl_p = slots if slots is not None else pd.DataFrame(columns=["bar", "status", "code"])
    got = set(int(x) for x in sl_p["bar"])
    exp = set(int(x) for x in sl_ref)
    if got - exp:
        bad["placebo slot record on a non-slot bar"].extend(f"bar {b}" for b in sorted(got - exp))
    if exp - got:
        bad["slot bar without P or K record"].extend(f"bar {b}" for b in sorted(exp - got))
    tau = tau_of(times, tf_ms)
    mk_sorted = mk.sort_values("bar", kind="mergesort")
    if len(mk_sorted):
        A_mk = np.where(np.isfinite(mk_sorted["A"].to_numpy(dtype=np.float64)), mk_sorted["A"].to_numpy(dtype=np.float64),
                        A_ref[mk_sorted["bar"].to_numpy() - (mk_sorted["mode"].to_numpy() == MODE_BAL)])
        ma, mb = marker_geometry(mk_sorted.assign(A=A_mk))
    else:
        ma = mb = np.array([])
    mbar = mk_sorted["bar"].to_numpy(dtype=np.int64)
    geo_rows = []
    for r in pl_p.itertuples(index=False):
        s_exp = placebo_side(int(tau[r.bar]))
        if r.side != s_exp:
            bad["placebo side != F-65 hash"].append(f"bar {r.bar} tau {tau[r.bar]}: {r.side} vs {s_exp}")
        if cl[r.bar] != r.C:
            bad["placebo C != close[slot bar]"].append(f"bar {r.bar}")
        k = int(np.searchsorted(mbar, r.bar, side="right"))
        if k >= q["geo_n"]:
            a, b_, geo = median_pine(ma[k - q["geo_n"]:k]), median_pine(mb[k - q["geo_n"]:k]), 1
        else:
            a, b_, geo = q["default_a"], q["default_b"], 0
        if r.geo == r.geo and int(r.geo) != geo:
            bad["placebo geo flag"].append(f"bar {r.bar}: {r.geo} vs {geo} ({k} markers so far)")
        A_b = A_ref[r.bar]
        if r.A == r.A and not _close(r.A, A_b, tol):
            bad["placebo A != ATR14[slot bar]"].append(f"bar {r.bar}: {r.A} vs {A_b}")
        T_exp, I_exp = r.C + s_exp * a * A_b, r.C - s_exp * b_ * A_b
        geo_rows.append(abs(r.T - T_exp) / max(1.0, abs(T_exp)))
        geo_rows.append(abs(r.I - I_exp) / max(1.0, abs(I_exp)))
        if not (_close(r.T, T_exp, tol) and _close(r.I, I_exp, tol)):
            bad["placebo T/I != C ± a·A, b·A"].append(f"bar {r.bar}: T {r.T} vs {T_exp}, I {r.I} vs {I_exp}")
    rep["sections"]["placebo"] = {"slots_expected": len(exp), "slot_records": len(got),
                                  "opened": int(len(pl_p)), "skipped": int((sl_p["status"] == SLOT_SKIPPED).sum())
                                  if len(sl_p) else 0, "max_rel_TI": float(max(geo_rows)) if geo_rows else 0.0}

    # (4) O7 replay of every exported open with the exported levels and cost
    allo = pd.concat([mk, mi_p if len(mi_p) else mirror_opens(mk), pl_p], ignore_index=True)
    rank = allo["role"].map({"M": 0, "R": 1, "P": 2})
    allo = allo.assign(_r=rank).sort_values(["bar", "_r"], kind="mergesort").drop(columns="_r").reset_index(drop=True)
    sim = simulate(df, allo, H, tick, invalid_rule=q["invalid_rule"], target_gap=q["target_gap"])
    o7 = {}
    maxd = 0.0
    maxpx = 0.0
    for role in ROLES:
        x = sim[sim["role"] == role]
        n_st = n_bar = n_px = n_r = n_pxtol = 0
        for r in x.itertuples(index=False):
            if role == "R" and not len(mi_p):
                continue
            if int(r.pStatus) != int(r.status):
                n_st += 1
                bad[f"{role} status"].append(f"bar {r.bar}: pine {STATUS_NAME.get(int(r.pStatus))} ref "
                                             f"{STATUS_NAME[int(r.status)]} (ref exit bar {r.exitBar})")
                continue
            if r.status == PENDING:
                continue
            if int(r.pExitBar) != int(r.exitBar):
                n_bar += 1
                bad[f"{role} exit bar"].append(f"bar {r.bar}: pine {r.pExitBar} ref {r.exitBar}")
            # fill (an open) exact; exit exact or within tol: PineTS rounds a price written with `:=` to 10 decimals
            # (usage card §2.5 item 1, verifier PineTS twin: |d| <= 5.1e-11 on off-grid placebo levels)
            exit_ok = r.status == INVALID or r.pExit == r.exit or _close(r.pExit, r.exit, tol)
            if not (r.pFill == r.fill) or not exit_ok:
                n_px += 1
                bad[f"{role} fill/exit price"].append(f"bar {r.bar}: pine {r.pFill}/{r.pExit} ref {r.fill}/{r.exit}")
            elif r.status != INVALID and r.pExit != r.exit:
                n_pxtol += 1
                maxpx = max(maxpx, abs(r.pExit - r.exit))
            if r.status != INVALID:
                if not _close(r.pNetR, r.netR, tol):
                    n_r += 1
                    bad[f"{role} net R"].append(f"bar {r.bar}: pine {r.pNetR} ref {r.netR}")
                elif r.pNetR == r.pNetR:
                    maxd = max(maxd, abs(r.pNetR - r.netR))
        o7[role] = {"records": int(len(x)), "status_mismatch": n_st, "exitbar_mismatch": n_bar,
                    "price_mismatch": n_px, "netR_mismatch": n_r, "exit_within_tol_not_equal": n_pxtol,
                    "by_status": {STATUS_NAME[k]: int((x["status"] == k).sum()) for k in STATUS_NAME}}
    o7["max_abs_netR_diff"] = maxd
    o7["max_abs_exit_diff"] = maxpx
    rep["sections"]["o7"] = o7

    # (5) per-bar plots, against the reference timeline from the replayed outcomes
    consts = verdict_constants(H, tf_ms, sp["template"], W_cal=q["W_cal"], rho=q["rho_tpl"])
    sl_tab = None
    if len(sl_p):
        sl_tab = sl_p.assign(side=[placebo_side(int(t_)) for t_ in sl_p["tau"]])
    tl = ledger_timeline(len(df), sim, consts, slots=sl_tab, ring=q["ring"])
    rep["timeline_final"] = {k: (None if v != v else float(v)) for k, v in tl.iloc[-1].items()}
    plots = run.get("plots", {})
    pl_rep = {}
    for col, titles, mode in PLOT_MAP:
        t_ = next((x for x in titles if x in plots), None)
        if t_ is None:
            continue
        pv = np.array([NAN if v is None else float(v) for v in plots[t_]], dtype=np.float64)
        rv = tl[col].to_numpy(dtype=np.float64)
        nmis = 0
        for i_ in range(len(rv)):
            ok = (pv[i_] == rv[i_] or (pv[i_] != pv[i_] and rv[i_] != rv[i_])) if mode == "exact" else \
                _close(pv[i_], rv[i_], tol_stats)
            if not ok:
                nmis += 1
                if nmis <= show:
                    bad[f"plot {t_}"].append(f"bar {i_}: pine {pv[i_]} ref {rv[i_]}")
        fin = np.isfinite(pv) & np.isfinite(rv)
        mrel = float(np.max(np.abs(pv[fin] - rv[fin]) / np.maximum(1.0, np.abs(rv[fin])))) if fin.any() else 0.0
        pl_rep[t_] = {"column": col, "mode": mode, "mismatches": nmis, "max_rel_diff": mrel}
    rep["sections"]["plots"] = pl_rep
    # verdict words gate (no words while n_eff < 30 or G < 20)
    vw = tl[(tl["verdict"] != V_NONE) & ((tl["neffM"] < MIN_NEFF - NEFF_EPS) | (tl["G"] < MIN_BLOCKS))]
    rep["sections"]["verdict_gate_violations_ref"] = int(len(vw))

    rep["mismatches"] = {k: {"count": len(v), "first": v[:show]} for k, v in bad.items()}
    blocking = [k for k in bad if "(report)" not in k]
    rep["exit"] = 1 if (blocking or rep["errors"]) else 0
    rep["sim"] = sim
    rep["timeline"] = tl
    return rep


def startpoint(runs: Sequence[Mapping[str, Any]], tf_ms: int) -> Dict[str, Any]:
    """BUILD_PLAN S15: the placebo direction sequence is identical across start points. For every pair of runs,
    the sides of placebo opens at common bar times must agree, and each must equal the F-65 hash of τ."""
    tabs = []
    for run in runs:
        op, sl, info = parse_alert_stream(run.get("alerts", []), run["times"], tf_ms)
        p = op[op["role"] == "P"][["time", "tau", "side"]].copy()
        tabs.append(p)
    rep: Dict[str, Any] = {"runs": len(runs), "pairs": [], "hash_mismatch": 0}
    for p in tabs:
        rep["hash_mismatch"] += int(sum(placebo_side(int(t_)) != int(s_) for t_, s_ in zip(p["tau"], p["side"])))
    for i in range(len(tabs)):
        for j in range(i + 1, len(tabs)):
            m = tabs[i].merge(tabs[j], on="time", suffixes=("_a", "_b"))
            rep["pairs"].append({"a": i, "b": j, "common": int(len(m)),
                                 "side_mismatch": int((m["side_a"] != m["side_b"]).sum())})
    rep["exit"] = 0 if rep["hash_mismatch"] == 0 and all(x["side_mismatch"] == 0 for x in rep["pairs"]) else 1
    return rep


# =====================================================================================================================
# scan-text: the S15 tooltip / alert / table text rules (BUILD_PLAN S15 bullets 3-5)
# =====================================================================================================================
REQUIRED_TOOLTIP = ["not a trade signal", "not an edge", "[E17 T6]", "[E2 C3", "[E16]"]
E17_REQUIRED = ["22", "H = 5, 20, 40, 120"]
FORBIDDEN_ANY = ["32 of 32", "32/32", "all 32"]
VERDICT_WORDS = ["BEATS", "WORSE", "NO MATERIAL EDGE", "INCONCLUSIVE"]
PCT_ALLOWED = [  # applied in this order (the R form first: its bracket may itself look like an R interval)
    re.compile(r"\d+(?:\.\d+)?%\s*\[\s*\d+(?:\.\d+)?%?\s*[-–]\s*\d+(?:\.\d+)?%?\s*\]"),
    # ARCH §7.1 R form "51% [40-62]" and the §9.3 range check "77% [58-89%]"
    re.compile(r"\[\s*\d+(?:\.\d+)?\s*[–-]\s*\d+(?:\.\d+)?\s*%\s*\]"),     # R interval [26–61%] (§12.7)
    re.compile(r"80% (?:range|of closes|band)")]                                # BAND_TXT (§7.3 L-PCT)
PCT_K4 = re.compile(r"\d+% ±\d+")                       # K4 f_fmtProb "64% ±6": S12 scan-pct owns its k4On gate
PCT_E2_SHARES = re.compile(r"\d+% NQ 5m, \d+% BTC 1h")   # ARCH §12.7 "(53% NQ 5m, 20% BTC 1h)": reported, not blocking
MARKER_TIP_KEYS = ("QUALIFIED BUY STATE", "QUALIFIED SELL STATE")


def _e2_bullet(t_: str) -> str:
    """The E2 C3 bullet of a marker tooltip: from the bullet mark before '[E2 C3' to the next bullet mark."""
    i2 = t_.find("[E2 C3")
    if i2 < 0:
        return ""
    a = t_.rfind("•", 0, i2)
    b = t_.find("•", i2)
    return t_[max(0, a):(b if b >= 0 else len(t_))]


def scan_text(items: Iterable[Tuple[int, str, str]], neff_by_bar: Optional[np.ndarray] = None,
              G_by_bar: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """items: (bar, kind, text) with kind 'tooltip' (marker tooltips), 'alert', 'table' or 'label'. Rules:
    every marker tooltip (text with 'QUALIFIED BUY STATE' / 'QUALIFIED SELL STATE') contains REQUIRED_TOOLTIP and,
    in its E17 T6 sentence, '22' and 'H = 5, 20, 40, 120'; while [P-E2] is pending (E2_PROVISIONAL) its E2 C3 bullet
    says 'provisional'; no text contains '32 of 32', '32/32' or 'all 32'; '%' appears only in an R interval
    '[a–b%]', an ARCH §7.1 R form 'x% [a-b]' / range check 'x% [a-b%]' or a BAND_TXT phrase '80% range / of closes /
    band'; a K4 'x% ±y' is reported outside a marker tooltip and blocking inside one; the E2 C3 dataset shares
    are reported (D17); verdict words appear only on bars where n_eff,M ≥ 30 − 1e-9 and G ≥ 20 (when the per-bar
    arrays are given; D18)."""
    viol: Dict[str, List[str]] = collections.defaultdict(list)
    n_tip = 0
    for bar, kind, text in items:
        t_ = str(text)
        is_tip = kind == "tooltip" and any(k_ in t_ for k_ in MARKER_TIP_KEYS)
        if is_tip:
            n_tip += 1
            for req in REQUIRED_TOOLTIP:
                if req not in t_:
                    viol[f"tooltip lacks {req!r}"].append(f"bar {bar}")
            i17 = t_.find("[E17 T6]")
            sent = t_[max(0, t_.rfind("•", 0, i17)):i17] if i17 >= 0 else ""
            for req in E17_REQUIRED:
                if req not in sent:
                    viol[f"E17 T6 sentence lacks {req!r}"].append(f"bar {bar}")
            if E2_PROVISIONAL and "[E2 C3" in t_ and "provisional" not in _e2_bullet(t_).lower():
                viol["E2 C3 sentence lacks 'provisional' ([P-E2] pending)"].append(f"bar {bar}")
        for fb in FORBIDDEN_ANY:
            if fb in t_:
                viol[f"forbidden {fb!r}"].append(f"bar {bar} {kind}")
        stripped = t_
        for rx in PCT_ALLOWED:
            stripped = rx.sub("", stripped)
        if PCT_E2_SHARES.search(stripped):
            viol["'%' in the E2 C3 dataset shares (ARCH §12.7 mock-up vs L-PCT) (report)"].append(f"bar {bar} {kind}")
            stripped = PCT_E2_SHARES.sub("", stripped)
        if PCT_K4.search(stripped):
            if is_tip:
                viol["K4 'x% ±y' inside a marker tooltip"].append(f"bar {bar} {kind}")
            else:
                viol["K4 'x% ±y' outside a marker tooltip (S12 scan-pct gate) (report)"].append(f"bar {bar} {kind}")
            stripped = PCT_K4.sub("", stripped)
        if "%" in stripped:
            j = stripped.find("%")
            viol["'%' outside an R interval"].append(f"bar {bar} {kind}: {stripped[max(0, j - 30):j + 5]!r}")
        if neff_by_bar is not None and G_by_bar is not None and 0 <= bar < len(neff_by_bar):
            ok_words = neff_by_bar[bar] >= MIN_NEFF - NEFF_EPS and G_by_bar[bar] >= MIN_BLOCKS
            if not ok_words and any(w in t_ for w in VERDICT_WORDS):
                viol["verdict words while n_eff < 30 or G < 20"].append(f"bar {bar} {kind}")
        elif neff_by_bar is not None and any(w in t_ for w in VERDICT_WORDS):
            viol["verdict words on a text with no bar index (report)"].append(f"bar {bar} {kind}")
    blocking = [k for k in viol if "(report)" not in k]
    return {"marker_tooltips": n_tip, "violations": {k: {"count": len(v), "first": v[:10]} for k, v in viol.items()},
            "exit": 1 if blocking else 0}


def text_items_from_run(run: Mapping[str, Any]) -> List[Tuple[int, str, str]]:
    """(bar, kind, text) from a run_pinets.mjs JSON: labels of --drawings (text and tooltip; x as bar index, or a bar
    time mapped through run['times'] for xloc.bar_time labels) and the alert messages (S15O records excluded)."""
    items: List[Tuple[int, str, str]] = []
    dr = run.get("drawings", {}) or {}
    t_idx = {int(t_): i for i, t_ in enumerate(run.get("times", []) or [])}
    for lab in dr.get("labels", []) if isinstance(dr.get("labels"), list) else []:
        x = lab.get("x", -1)
        try:
            bar = int(x)
        except (TypeError, ValueError):
            bar = -1
        if lab.get("xloc") in ("bt", "bar_time", "xloc.bar_time") or (bar not in range(len(t_idx)) and bar in t_idx):
            bar = t_idx.get(bar, -1)        # xloc.bar_time label: x is a bar time (PineTS 'bt'), map it to the index
        if lab.get("tooltip"):
            items.append((bar, "tooltip", str(lab["tooltip"])))
        if lab.get("text"):
            items.append((bar, "label", str(lab["text"])))
    for e in run.get("alerts", []):
        msg = str(e.get("message", ""))
        if not msg.startswith(ALERT_TAG + "|"):
            items.append((int(e.get("bar_index", -1)), "alert", msg))
    return items


# =====================================================================================================================
# CLI
# =====================================================================================================================
def _load_params(s: Optional[str]) -> Dict[str, Any]:
    if not s:
        return {}
    if os.path.exists(s):
        with open(s, encoding="utf-8") as fh:
            return json.load(fh)
    return json.loads(s)


def _read_run(path: str) -> Dict[str, Any]:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _jsonable(o: Any) -> Any:
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return None if f != f else f
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, pd.DataFrame):
        return None
    return o


def _resolve(a: argparse.Namespace) -> Tuple[str, str, int]:
    sym, tf = _id_parts(a.data)
    symbol = (a.symbol or sym or "NQ").upper()
    tf_s = a.tf or {"1h": "60", "5m": "5", "15m": "15", "1m": "1", "4h": "240", "D": "D"}.get(tf or "", tf or "60")
    return symbol, str(tf_s), tf_ms_of(tf_s)


def _label(symbol: str, tf_ms: int) -> str:
    m = tf_ms // 60_000
    return f"{symbol}_{m // 60}h" if m % 60 == 0 and m >= 60 else f"{symbol}_{m}m"


def cmd_compute(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s15_o7.py [compute]", description="O7 ledgers, placebo and verdict on a "
                                 "data-lab file with the surrogate marker stream (or --markers CSV)")
    ap.add_argument("--data", required=True, help="data-lab id (NQ_1h), file name or path (refcommon.load)")
    ap.add_argument("--tf", default=None, help="run_pinets.mjs --tf (60, 5, ...); default from the id")
    ap.add_argument("--symbol", default=None, help="run_pinets.mjs preset (NQ, ES, BTC, ...); default from the id")
    ap.add_argument("--bars", type=int, default=None, help="run_pinets.mjs --bars (END index, exclusive)")
    ap.add_argument("--skip", type=int, default=None, help="run_pinets.mjs --skip")
    ap.add_argument("--params", default=None, help="JSON object or file overriding PARAMS (H, mode, ...)")
    ap.add_argument("--markers", default=None, help="canonical records CSV with role M rows (replaces the surrogate)")
    ap.add_argument("--out", default=None, help="per-bar output .csv.gz (records/slots/summary written beside it)")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    p = _load_params(a.params)
    q = dict(PARAMS)
    q.update(p)
    symbol, tf_s, tf_ms = _resolve(a)
    df = rc.load(a.data, bars=a.bars, skip=a.skip)
    H = int(q["H"])
    mode = MODE_BAL if str(q["mode"]).upper().startswith("B") else MODE_FAST
    A = rc.atr(df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(), 14)
    if a.markers:
        mk = pd.read_csv(a.markers)
        if "role" in mk.columns:
            mk = mk[mk["role"] == "M"].reset_index(drop=True)
        if "mode" not in mk.columns:
            mk["mode"] = mode
        if "c" not in mk.columns or mk["c"].isna().any():
            dbar = mk["bar"] - (mk["mode"] == MODE_BAL).astype(int)
            mk["c"] = preset_cost(symbol, df["close"].to_numpy()[dbar.to_numpy()])
        if "A" not in mk.columns or mk["A"].isna().any():
            dbar = mk["bar"] - (mk["mode"] == MODE_BAL).astype(int)
            mk["A"] = A[dbar.to_numpy()]
    else:
        mk = surrogate_markers(df, A, H, symbol, mode=mode, p=q)
    res = run_ledgers(df, mk, H=H, tf_ms=tf_ms, symbol=symbol, p=q, A=A)
    summ = summarize(res, df, H)
    sel = ""
    if a.bars:
        sel += f"_b{a.bars}"
    if a.skip:
        sel += f"_s{a.skip}"
    stem = a.out or os.path.join(OUT_DIR, f"ref_s15_o7_{_label(symbol, tf_ms)}_H{H}_{'BAL' if mode else 'FAST'}{sel}.csv.gz")
    base = stem[:-len(".csv.gz")] if stem.endswith(".csv.gz") else stem
    meta = {"input": df.attrs["input"], "step": "S15", "reference": "ref_s15_o7", "params": q, "symbol": symbol,
            "tf": tf_s, "consts": res["consts"], "markers": "csv:" + a.markers if a.markers else "surrogate",
            "warmup": {c_: 0 for c_ in TIMELINE_COLUMNS}}
    tl = res["timeline"].copy()
    tl.insert(0, "time", df["time"].to_numpy(dtype=np.int64))
    rc.write_outputs(tl, stem, meta)
    rec = res["records"]
    write_table(rec[[c_ for c_ in RECORD_COLUMNS if c_ in rec.columns]], base + ".records.csv.gz",
                {"input": df.attrs["input"], "params": q, "symbol": symbol, "tf": tf_s},
                "apex-phase5-ref-s15-records/1")
    write_table(res["slots"], base + ".slots.csv.gz", {"input": df.attrs["input"], "params": q},
                "apex-phase5-ref-s15-slots/1")
    summ["input"] = {k: df.attrs["input"].get(k) for k in ("path", "sha256", "bars", "skip", "rows")}
    summ["symbol"], summ["tf"], summ["mode"] = symbol, tf_s, "BALANCED" if mode else "FAST"
    with open(base + ".summary.json", "w", encoding="utf-8") as fh:
        json.dump(_jsonable(summ), fh, indent=1, sort_keys=True)
        fh.write("\n")
    if not a.quiet:
        print(json.dumps(_jsonable(summ), indent=1, sort_keys=True))
        print(f"wrote {os.path.relpath(stem, REPO)} (+ .records/.slots/.summary)")
    return 0


def cmd_check(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s15_o7.py check", description="S15 behavioural acceptance on a "
                                 "run_pinets.mjs JSON with the S15O alert stream")
    ap.add_argument("--pinets", required=True, help="run_pinets.mjs --out JSON")
    ap.add_argument("--records", default=None, help="canonical records CSV instead of the alert stream "
                    "(columns role, bar, side, C, T, I, mode, c, A, geo + pStatus, pExitBar, pFill, pExit, pNetR)")
    ap.add_argument("--slots", default=None, help="slot CSV for --records (default: <records stem>.slots.csv.gz "
                    "when it exists, else P rows only)")
    ap.add_argument("--plots-side", default=None, help="fallback: marker side plot title (records_from_plots)")
    ap.add_argument("--plots", default=None, help="fallback: JSON {C, T, I, mode, c, A} plot titles")
    ap.add_argument("--data", default=None, help="data file (default: the JSON meta's data path)")
    ap.add_argument("--bars", type=int, default=None)
    ap.add_argument("--skip", type=int, default=None)
    ap.add_argument("--symbol", default=None)
    ap.add_argument("--tf", default=None)
    ap.add_argument("--params", default=None, help="JSON overriding PARAMS (H must equal the Pine's H)")
    ap.add_argument("--tol", type=float, default=1e-9, help="relative tol: A, placebo T/I, exit price, net R")
    ap.add_argument("--tol-stats", type=float, default=TOL_STATS, help="relative tol: dHat/h/neffM plots (card §4)")
    ap.add_argument("--show", type=int, default=20)
    ap.add_argument("--report", default=None, help="write the report JSON here")
    ap.add_argument("--out", default=None, help="write the reference records (replayed) CSV here")
    a = ap.parse_args(argv)
    run = _read_run(a.pinets)
    meta = run.get("meta", {})
    q = dict(PARAMS)
    q.update(_load_params(a.params))
    data = a.data or meta.get("data")
    skip = a.skip if a.skip is not None else int(meta.get("skip") or 0)
    bars = a.bars if a.bars is not None else (skip + int(meta["bars"]) if meta.get("bars") else None)
    symbol = (a.symbol or TICKERID_TO_SYMBOL.get(str(meta.get("symbol")), None) or _id_parts(data)[0] or "NQ").upper()
    tf_ms = tf_ms_of(a.tf or meta.get("chart_tf") or "60")
    df = rc.load(data, bars=bars, skip=skip or None)
    if meta.get("data_sha256") and meta["data_sha256"] != df.attrs["input"]["sha256"]:
        print(f"ERROR data SHA-256 differs from the run: {meta['data_sha256']} vs {df.attrs['input']['sha256']}")
        return 2
    opens = slots = None
    if a.records:
        x = pd.read_csv(a.records)
        need = ["role", "bar", "side", "C", "T", "I", "c", "pStatus", "pExitBar", "pFill", "pExit", "pNetR"]
        miss = [c_ for c_ in need if c_ not in x.columns]
        if miss:
            print(f"ERROR records CSV lacks {miss}; the O7 parity needs the Pine's outcomes (usage card §2.3). "
                  "A marker-only CSV (bar, side, C, T, I, mode) goes to `compute --markers`.")
            return 2
        for c_, v_ in (("A", NAN), ("mode", -1), ("geo", NAN)):
            if c_ not in x.columns:
                x[c_] = v_
        x["time"] = df["time"].to_numpy(dtype=np.int64)[x["bar"].to_numpy()]
        x["tau"] = x["time"] // tf_ms
        opens = x
        stem = a.records[:-len(".csv.gz")] if a.records.endswith(".csv.gz") else a.records.rsplit(".", 1)[0]
        sl_path = a.slots or (stem + ".slots.csv.gz" if os.path.exists(stem + ".slots.csv.gz") else None)
        if sl_path:
            slots = pd.read_csv(sl_path)
        else:
            slots = x[x["role"] == "P"][["bar", "time", "tau"]].assign(status=SLOT_OPENED, code=0)
    elif a.plots_side:
        titles = dict(_load_params(a.plots) or {})
        titles["side"] = a.plots_side
        mk = records_from_plots(run, tf_ms, titles)
        print("NOTE plot transport: only marker opens are available; outcomes are reported, not compared")
        res = run_ledgers(df, mk, H=int(q["H"]), tf_ms=tf_ms, symbol=symbol, p=q)
        print(json.dumps(_jsonable(summarize(res, df, int(q["H"]))), indent=1))
        return 0
    rep = check(run, df, H=int(q["H"]), tf_ms=tf_ms, symbol=symbol, p=q, tol=a.tol, show=a.show, opens=opens,
                slots=slots, tol_stats=a.tol_stats)
    if a.out and "sim" in rep:
        write_table(rep["sim"], a.out, {"input": df.attrs["input"], "params": q}, "apex-phase5-ref-s15-check/1")
    out = {k: v for k, v in rep.items() if k not in ("sim", "timeline")}
    txt = json.dumps(_jsonable(out), indent=1)
    print(txt)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(txt + "\n")
    print("PASS" if rep["exit"] == 0 else ("CANNOT COMPARE" if rep["exit"] == 2 else "FAIL"))
    return int(rep["exit"])


def cmd_extract(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s15_o7.py extract", description="S15O alert stream -> canonical CSVs")
    ap.add_argument("--pinets", required=True)
    ap.add_argument("--tf", default=None)
    ap.add_argument("--out", required=True, help="records .csv.gz (slots written beside it)")
    a = ap.parse_args(argv)
    run = _read_run(a.pinets)
    tf_ms = tf_ms_of(a.tf or run.get("meta", {}).get("chart_tf") or "60")
    op, sl, info = parse_alert_stream(run.get("alerts", []), run["times"], tf_ms)
    meta = {"pinets": os.path.relpath(os.path.abspath(a.pinets), REPO), "pinets_meta": run.get("meta", {}),
            "stream": {"messages": info["messages"], "errors": info["errors"][:50]}}
    write_table(op, a.out, meta, "apex-phase5-ref-s15-pine-records/1")
    base = a.out[:-len(".csv.gz")] if a.out.endswith(".csv.gz") else a.out
    write_table(sl, base + ".slots.csv.gz", meta, "apex-phase5-ref-s15-pine-slots/1")
    print(f"{info['messages']} messages, {len(op)} opens, {len(sl)} slot records, {len(info['errors'])} errors")
    return 1 if info["errors"] else 0


def cmd_startpoint(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s15_o7.py startpoint", description="placebo sides across start points")
    ap.add_argument("--pinets", required=True, nargs="+", help="two or more run JSONs (different --skip)")
    ap.add_argument("--tf", default=None)
    a = ap.parse_args(argv)
    runs = [_read_run(x) for x in a.pinets]
    tf_ms = tf_ms_of(a.tf or runs[0].get("meta", {}).get("chart_tf") or "60")
    rep = startpoint(runs, tf_ms)
    print(json.dumps(rep, indent=1))
    return int(rep["exit"])


def cmd_scan_text(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s15_o7.py scan-text", description="S15 text rules on --drawings labels "
                                 "and alert messages")
    ap.add_argument("--pinets", required=True, help="run_pinets.mjs JSON produced with --drawings")
    ap.add_argument("--params", default=None)
    ap.add_argument("--data", default=None)
    a = ap.parse_args(argv)
    run = _read_run(a.pinets)
    if not isinstance((run.get("drawings") or {}).get("labels"), list):
        print("ERROR the run has no label list: rerun run_pinets.mjs with --drawings (usage card §3)")
        return 2
    items = text_items_from_run(run)
    neff = G = None
    n_markers = None
    if run.get("alerts"):
        meta = run.get("meta", {})
        q = dict(PARAMS)
        q.update(_load_params(a.params))
        data = a.data or meta.get("data")
        skip = int(meta.get("skip") or 0)
        df = rc.load(data, bars=skip + int(meta["bars"]), skip=skip or None)
        symbol = (TICKERID_TO_SYMBOL.get(str(meta.get("symbol"))) or _id_parts(data)[0] or "NQ").upper()
        tf_ms = tf_ms_of(meta.get("chart_tf") or "60")
        rep = check(run, df, H=int(q["H"]), tf_ms=tf_ms, symbol=symbol, p=q)
        if "timeline" in rep:
            neff, G = rep["timeline"]["neffM"].to_numpy(), rep["timeline"]["G"].to_numpy()
            n_markers = rep["sections"].get("o7", {}).get("M", {}).get("records")
    res = scan_text(items, neff, G)
    if n_markers and res["marker_tooltips"] == 0:
        res["violations"]["no marker tooltip found although the stream has markers"] = {"count": int(n_markers),
                                                                                        "first": []}
        res["exit"] = 1
    print(json.dumps(res, indent=1))
    return int(res["exit"])


def cmd_hash(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(prog="ref_s15_o7.py hash", description="F-65 sides and EX-27 statistics")
    ap.add_argument("--tau", type=int, nargs="*", default=[])
    ap.add_argument("--ex27", action="store_true")
    a = ap.parse_args(argv)
    for t_ in a.tau:
        print(t_, placebo_side(t_))
    if a.ex27:
        for H in (20, 60, 120):
            print(json.dumps({"H": H, **hash_quality(5_600_000, H, 20_000)}))
    return 0


def hash_quality(tau0: int, H: int, n: int) -> Dict[str, Any]:
    """EX-27 statistics of the side sequence on τ = τ0 + j·H: share of +1, lag-1 autocorrelation, longest run."""
    s = placebo_side(np.arange(n, dtype=np.int64) * int(H) + int(tau0))
    share = float((s > 0).mean())
    ac = float(np.mean(s[:-1] * s[1:]))
    run_, best = 1, 1
    for i in range(1, n):
        run_ = run_ + 1 if s[i] == s[i - 1] else 1
        best = max(best, run_)
    return {"share_plus": share, "lag1": ac, "longest_run": best}


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmds = {"compute": cmd_compute, "check": cmd_check, "extract": cmd_extract, "startpoint": cmd_startpoint,
            "scan-text": cmd_scan_text, "hash": cmd_hash}
    if argv and argv[0] in cmds:
        return cmds[argv[0]](argv[1:])
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        print("subcommands: " + ", ".join(cmds) + " (default compute); <subcommand> --help for options")
        return 0
    return cmd_compute(argv)


if __name__ == "__main__":
    sys.exit(main())
