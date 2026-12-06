#!/usr/bin/env python3
"""ref_s13_risk: the independent Python reference for BUILD_PLAN step S13 (M22 Risk assessment and tradeability).

Written from the contract only (ARCH §11 + §12.3 order + §17.5 / A-42; MATH F-05, F-24, F-25, F-34, F-57, F-58, F-59,
EX-06..EX-10; BUILD_PLAN S13 card; E12 C1-C5 + R10 where it matches ARCH). It never reads the Pine under test.

What it computes per bar t (decision bar) and side sigma in {Up (long: target above C), Dn (short: target below C)}
---------------------------------------------------------------------------------------------------------------------
  cost      c (price units, round trip), MATH/ARCH §11.1:
              futures preset (syminfo.type == "futures" and syminfo.root in the 8 ARCH roots), ESTIMATED:
                c_ticks = s_RT*m + 2*eps*m + 2*F/TV,   TV = syminfo.mintick * syminfo.pointvalue,   c = c_ticks * mintick
                E12 A3 components (s_RT, eps, F per side): ES 1.0/0.5/2.88  MES 1.0/0.5/0.91  NQ 1.5/0.5/2.88
                MNQ 1.5/0.5/0.91  YM 1.0/0.5/2.88  RTY 1.25/0.5/2.88  GC 1.5/0.5/3.15  CL 1.0/0.5/3.00
                -> BASE 2.4608 / 3.456 / 3.652 / 6.14 / 3.152 / 3.402 / 3.13 / 2.60 ticks (ARCH prints them to 2 dp:
                2.46 / 3.46 / 3.65 / 6.14 / 3.15 / 3.40 / 3.13 / 2.60; params preset_form = "rounded" uses ARCH's numbers).
                Scenarios (E12 C3): LOW = 2F/TV only; BASE as above; STRESS = 2*s_RT + 2*1.5 + 2F/TV.
              crypto preset (syminfo.type == "crypto"), ESTIMATED: c = C * bp / 1e4, bp = 10 / 12.5 / 17 (LOW/BASE/STRESS),
                no thin multiplier.
              Manual (cost_source = "manual"), MANUAL: futures c = (s_RT*m + 2*eps*m + 2*F/TV) * mintick; any other
                type c = (s_RT*m + 2*eps*m) * mintick + 2 * pct/100 * C (percent fee per side; the cash fee is never
                divided by TV outside futures).
              else INCOMPLETE (c = na). pointvalue/mintick na or <= 0 -> INCOMPLETE.
              m = thin_mult (1.5) when the decision bar's OPEN is in 16:00-18:00 America/New_York on CME symbols
              (type futures with a CME/CBOT/COMEX/NYMEX prefix; ARCH §11.1, A-42, MATH F-24), else 1.
  stop      I: the nearest opposite-side pool with b = |C - I|/A >= 0.5, accepted iff b <= 8 (ARCH §11.1); a nearer
            pool inside 0.5 ATR is skipped (stopSkip = 1). None -> na (INCOMPLETE "no structural stop"). There is no
            1.5-ATR fallback. In `check` mode I and T are the script's exports; in `compute` mode they come from a
            surrogate pool stream (params pools: "pivots" or "extremes"; see below), because no liquidity-core
            reference exists yet.
  ratios    S = |C - I|, D = |T - C|, A = ta.atr(14), a = D/A, b = S/A (ARCH §11.1-11.2, MATH F-57):
              crr = c/S   rrG = D/S   rrN = (D - c)/(S + c)   be = (1 + crr)/(1 + D/S)   drag = -crr (O7 unit R = S)
              gapR = sum_j N(k_j) * g_j  (terms with N < 0.005 dropped, at most 3 terms)
              crrP = crr + gapR   crrPfix = (c + S*gapR)/(1.9*A)   lReal = 1 + crr + gapR   cmr = cmrH = c/EM_H
  survival  N(k) = 1 - Pi(a,b;k) - Pi(b,a;k) with v2 f_raceH (mu = 0, sigma1 = 0.625; MATH F-34 term rule
            n_T = 400 if L/(pi*sigma1)*sqrt(80/k) >= 400 else max(12, ceil(...)), Pi clamped to [0, b/L], a <= 0 -> 1,
            b <= 0 -> 0); k <= 0 -> N = 1 exactly (a break before the entry bar, MATH F-24/F-58).
  breaks    from ref_s6_sessions.break_offsets (template via syminfo.type, CME only with the CME prefix): a break
            [B_s, B_e) belongs iff B_e >= time_close_t (in progress at the close: k = 0, N = 1; ARCH §20.2 R-26, S6
            ahead_rule "end") and it starts inside the horizon; k_FAST = ceil((TT(B_s) - TT(time_close_t))/dt) in
            trading time (R-27, S6 k_rule "trading"), kept iff 0 <= k <= H-1. g: HALT 0.02, WEEKEND 0.225,
            OVERNIGHT 0.33 R (E12 C5). Mode BALANCED (default) / FAST, see D3.
  events    the manual list (ref_s6_sessions.parse_events); tier windows [e - pre, e + post): A-FOMC 5/120, A 5/45,
            B 2/15 min; the POOR part of a tier-A window is [e - pre, e + 15 min); checked on the decision bar
            [time, time_close) and the entry bar [time_close, time_close + dt) (MATH F-25); evInH = e in
            (time_close, time_close + H*dt].
  state     ARCH §11.3 / MATH F-59 ladder, worst reason (first rung) wins:
              rung 1 INCOMPLETE no cost model (N2) -> 11 INCOMPLETE no session template (N2 "gap risk unknown: no
              session template"; ARCH §20.2 R-42: directly after rung 1, numbered 11 so rungs 1-10 keep their codes)
              -> 2 POOR tier-A POOR part on decision/entry bar (N4) -> 3 POOR gate
              >= 0.10 (N13) -> 4 INCOMPLETE no structural stop (N12) -> 5 INCOMPLETE no target (N9; only with
              no_target = "na") -> MARGINAL: 6 0.05 <= gate < 0.10 (N14), 7 tier-B window on decision/entry bar (N14),
              8 remainder of a tier-A window on decision/entry bar (N4), 9 event inside (t, t+H] (N14), 10 CMR_H > 0.10
              (N8) -> 0 OK. gate = crrP (sizing "risk", default) or crrPfix (sizing "fixed").
            Codes: tradeState INCOMPLETE 0 / POOR 1 / MARGINAL 2 / OK 3 (SUT-R TradeState); tradeReason = the ARCH
            reason number N (0 when OK); tradeRung = the rung above; tradeBits = bitmask of every failing rung
            (bit rung-1); tradeCode = 100*tradeState + tradeReason. costState INCOMPLETE 0 / ESTIMATED 1 / MANUAL 2.
            Non-engine bars (S9 data_ok false: OHLC not finite or A <= 0/na) are na everywhere.

Deviations from E12 (ARCH wins; each is an E12 R10 / RT finding that ARCH adopted)
---------------------------------------------------------------------------------
  E1  thin multiplier: E12's sketch applied m = 1.5 to every symbol (BTC 13.75 bp); ARCH: CME futures only.
  E2  presets: E12 keyed presets on the root alone (NYSE:CL got CL futures costs); ARCH: type futures required.
  E3  Manual: E12 divided the cash fee by TV for every type (EURUSD 5.76 price units); ARCH: percent fee off futures.
  E4  stop: E12 A5 used the most recent of the last 10 swing lows/highs beyond C minus max(2 ticks, 0.10 A) (any b);
      ARCH: nearest opposite Active pool with b in [0.5, 8], no buffer, no fallback. The E12 stop is kept only as the
      `e12` replication statistic (POOR share vs E12 C2).
  E5  drag: E12's unit R = S + c (-CRR/(1+CRR)); ARCH (RT_math pass 2): -CRR in the O7 unit, gap risk separate (gapR).
  E6  breaks: E12's blanket "break in horizon -> MARGINAL" and the unweighted sum are replaced by survival weighting;
      the boundary is inclusive at the decision bar's time_close (E12's sketch used `>`-exclusive and missed 16:55).
  E7  CMR bands 0.07/0.135 (E12 C2) are not used: CMR is a readout; fixed-contract sizing gates on crrPfix with the
      CRR bands; CMR_H > 0.10 is MARGINAL (E17 A7 (c)).
  E8  events: unknown tiers / malformed lines are rejected and counted (E12's sketch read them as tier A).

Design choices (each is a param; the usage card tells the S13 writer which value matches which Pine). ARCH §20.2
(design rulings 2026-12-06): R-43 rules D1-D4 and D6-D8, R-42 rules D5. D1-D4, D6 and D8 confirm the defaults below;
D5 and D7 changed the default (the withdrawn readings stay available as no_template "crr" / surv_rule "ladder").
---------------------------------------------------------------------------------------------------------
  D1  preset_form "components" (default; E12 A3 inputs, exact BASE 2.4608 ticks on ES) | "rounded" (ARCH's 2-dp BASE
      table; LOW/STRESS = the component values rounded to 2 dp). Max difference 0.006 ticks.
  D2  manual_scenario "ignore" (default): the scenario applies to presets only; Manual costs are used as entered |
      "apply": E12 C3's scenario on the Manual spread/slippage (LOW 0, STRESS 2s + 2*1.5 ticks), as E12's R10 Pine
      sketch does; the fee term (2F/TV or the percent fee) is never changed. (Verifier 2026-12-06: this choice was
      listed as a parameter but had none.)
  D3  mode (MATH F-58 spec-fill AI-13): FAST enters at t+1 (k = S6's k, breaks with k <= H-1); BALANCED (default,
      ARCH's default mode) enters at t+2 and the plan runs to the emission bar t+1 plus H, so breaks with
      k_FAST <= H are kept and k = max(0, k_FAST - 1). Events (F-25) use the decision bar, the entry bar t+1 and
      e in (time_close, time_close + H*dt] in both modes, literally.
  D4  no_target "na" (default): a side without a target has a, rrG, rrN, be, gapR, crrP, crrPfix, lReal na and is
      INCOMPLETE N9 when cost and stop exist; "limit": one-barrier survival N = 2*Phi(b/(sigma1*sqrt k)) - 1 (the
      a -> infinity limit), rrG/rrN/be na; "crr": gap terms 0 (crrP = crr).
  D5  unknown session template, ruled by ARCH §20.2 R-42 (no_template "incomplete", default): CRR', CRR'_fix and
      gapR na (L_real = 1 + CRR' is na too: ARCH §11.2's formula, not separately ruled), gapKnown = 0, tradeState
      INCOMPLETE N2 "gap risk unknown: no session template" (rung 11); CRR stays a readout. no_template "crr" is the
      withdrawn first reading: crrP = crr, crrPfix = (c + S*0)/(1.9 A), lReal = 1 + crr, gapR na, no rung 11.
  D6  manual percent fee: `pct` is percent of price per side (c adds 2*pct/100*C); manual_pct_rule "round_trip"
      adds pct/100*C instead.
  D7  ruled by ARCH §20.2 R-43 D7 (surv_rule "every_bar", default): the survival term is computed on every engine
      bar where its inputs exist (stop, target unless no_target != "na", session template; CRR', CRR'_fix and L_real
      also need the cost); survNeed = 1 on those bars, and `check` compares CRR', gapR, CRR'_fix and L_real wherever
      the reference has a value (a script na there is a mismatch). surv_rule "ladder" is the withdrawn reading of
      ARCH §11.2's old "computed only when every earlier check passed": survNeed = 1 only where the ladder needs the
      term (cost model, no tier-A POOR part, stop, target unless no_target != "na", template), and `check` accepts a
      script na on survNeed = 0 bars.
  D8  cost INCOMPLETE: c, crr, rrN, be, crrP, crrPfix, lReal, cmr na; rrG and gapR (cost-free) are still computed.

Interfaces (columns) : time, engine, close, atr14, emH, costState, thin, cPx, cTicks, cmr, cmrH, gapKnown, brk*, ev*,
                       and per side X in {Up, Dn}: tgtX, stopX, stopSkipX, DX, SX, aX, bX, crrX, rrGX, rrNX, beX, dragX,
                       gapRX, crrPX, crrPfixX, lRealX, nTermsX, N1X..N3X, k1X..k3X, survNeedX, tradeStateX,
                       tradeReasonX, tradeRungX, tradeBitsX, tradeCodeX.
CLI: compute (default) | check EXPORT | unit; see ref_s13_risk.md.
Python: run with the APEX venv in isolated mode (-I); sys.path is set below.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import sys
import time as _time
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import refcommon as rc  # noqa: E402
import ref_s5_structure as s5  # noqa: E402  (F-08 pivots for the surrogate pool stream)
import ref_s6_sessions as s6  # noqa: E402  (templates, thin window, break offsets, event parser)
import ref_s10_prior as s10  # noqa: E402  (f_phi with the v2 NR erfc; race_pi cross-check)

REFERENCE = "ref_s13_risk"
REPO = rc.REPO
MIN = 60_000
SIGMA1 = 0.625

# ---------------------------------------------------------------------------------------------------------------
# Codes
# ---------------------------------------------------------------------------------------------------------------
ST_INCOMPLETE, ST_POOR, ST_MARGINAL, ST_OK = 0, 1, 2, 3
STATE_NAME = {ST_INCOMPLETE: "INCOMPLETE", ST_POOR: "POOR", ST_MARGINAL: "MARGINAL", ST_OK: "OK"}
COST_INCOMPLETE, COST_ESTIMATED, COST_MANUAL = 0, 1, 2
COST_NAME = {COST_INCOMPLETE: "INCOMPLETE", COST_ESTIMATED: "ESTIMATED", COST_MANUAL: "MANUAL"}
# rung -> (state, ARCH reason number N, text)
RUNGS: Dict[int, Tuple[int, int, str]] = {
    0: (ST_OK, 0, "OK"),
    1: (ST_INCOMPLETE, 2, "no cost model (n/a: enter costs)"),
    2: (ST_POOR, 4, "tier-A event window (POOR part) on the decision or entry bar"),
    3: (ST_POOR, 13, "gate (CRR' or CRR'_fix) >= 0.10"),
    4: (ST_INCOMPLETE, 12, "no structural stop in [0.5, 8] ATR"),
    5: (ST_INCOMPLETE, 9, "no target (no_target = na)"),
    6: (ST_MARGINAL, 14, "0.05 <= gate < 0.10"),
    7: (ST_MARGINAL, 14, "tier-B window on the decision or entry bar"),
    8: (ST_MARGINAL, 4, "remainder of a tier-A window on the decision or entry bar"),
    9: (ST_MARGINAL, 14, "registered event inside (t, t + H]"),
    10: (ST_MARGINAL, 8, "CMR_H > 0.10 (H too short for costs)"),
    11: (ST_INCOMPLETE, 2, "gap risk unknown: no session template"),   # ARCH §20.2 R-42 (no_template "incomplete")
}
RUNG_ORDER = (1, 11, 2, 3, 4, 5, 6, 7, 8, 9, 10)   # R-42: the template rung sits directly after "costs unknown"

# ---------------------------------------------------------------------------------------------------------------
# Symbol info: the fields of run_pinets.mjs SYMBOL_PRESETS / BASE_INFO that M22 reads (tests compare with node)
# ---------------------------------------------------------------------------------------------------------------
BASE_INFO: Dict[str, Any] = {"prefix": "", "root": "", "ticker": "", "tickerid": "", "type": "futures",
                             "currency": "USD", "timezone": "America/Chicago", "session": "1700-1600",
                             "mintick": 0.25, "pointvalue": 1}


def _fut(prefix: str, root: str, mintick: float, pointvalue: float, **extra: Any) -> Dict[str, Any]:
    d = {"prefix": prefix, "root": root, "ticker": f"{root}1!", "tickerid": f"{prefix}:{root}1!", "type": "futures",
         "currency": "USD", "timezone": "America/Chicago", "session": "1700-1600", "mintick": mintick,
         "pointvalue": pointvalue}
    d.update(extra)
    return d


SYMBOL_PRESETS: Dict[str, Dict[str, Any]] = {
    "NQ": _fut("CME_MINI", "NQ", 0.25, 20),
    "MNQ": _fut("CME_MINI", "MNQ", 0.25, 2),
    "ES": _fut("CME_MINI", "ES", 0.25, 50),
    "MES": _fut("CME_MINI", "MES", 0.25, 5),
    "YM": _fut("CBOT_MINI", "YM", 1, 5),
    "RTY": _fut("CME_MINI", "RTY", 0.1, 50),
    "GC": _fut("COMEX", "GC", 0.1, 100, timezone="America/New_York", session="1800-1700"),
    "CL": _fut("NYMEX", "CL", 0.01, 1000, timezone="America/New_York", session="1800-1700"),
    "BTC": {"prefix": "BINANCE", "root": "BTCUSDT", "ticker": "BTCUSDT", "tickerid": "BINANCE:BTCUSDT", "type": "crypto",
            "currency": "USDT", "timezone": "Etc/UTC", "session": "24x7", "mintick": 0.01, "pointvalue": 1},
    "EURUSD": {"prefix": "FX", "root": "EURUSD", "ticker": "EURUSD", "tickerid": "FX:EURUSD", "type": "forex",
               "currency": "USD", "timezone": "America/New_York", "session": "1700-1700", "mintick": 0.00001,
               "pointvalue": 1},
}


def load_symbol_info(symbol: Optional[str] = None, symbol_info: Optional[Any] = None) -> Dict[str, Any]:
    """run_pinets.mjs loadSymbolInfo: --symbol picks a preset (default NQ when no --symbol-info is given);
    --symbol-info (path of a JSON file, or a dict) overrides any field; missing fields come from BASE_INFO."""
    info: Dict[str, Any] = {}
    if symbol or not symbol_info:
        k = str(symbol or "NQ").upper()
        if k not in SYMBOL_PRESETS:
            raise KeyError(f"unknown --symbol {k}; presets: {', '.join(SYMBOL_PRESETS)}")
        info = dict(SYMBOL_PRESETS[k])
    if symbol_info:
        if isinstance(symbol_info, str):
            p = _resolve(symbol_info) or symbol_info
            with open(p, encoding="utf-8") as f:
                info.update(json.load(f))
        else:
            info.update(dict(symbol_info))
    return {**BASE_INFO, **info}


EQIDX_ROOTS = ("ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K")
ENERGY_ROOTS = ("CL", "MCL")
METALS_ROOTS = ("GC", "MGC", "SI")


def asset_class(info: Mapping[str, Any]) -> str:
    """MATH F-05 / ARCH §8.2: EQIDX / ENERGY / METALS by root only when type == "futures"; CRYPTO when type ==
    "crypto"; else OTHER (a stock with root CL is OTHER)."""
    r, t = str(info.get("root") or "").upper(), str(info.get("type") or "")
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


def is_cme_future(info: Mapping[str, Any]) -> bool:
    """ARCH §11.1 / A-42 / MATH F-24 "CME symbols": type futures and a CME, CBOT, COMEX or NYMEX prefix."""
    return str(info.get("type", "")) == "futures" and str(info.get("prefix", "")).upper().startswith(s6.CME_PREFIXES)


def template_of(info: Mapping[str, Any]) -> Optional[str]:
    """Session template (ARCH §17.5) with the CME-prefix rule of A-42; None = unknown (gap risk unknown, thin off)."""
    return s6.template_for(dict(info), cme_requires_prefix=True)


# ---------------------------------------------------------------------------------------------------------------
# Cost model (ARCH §11.1; E12 A3/C3 + R10 pass 2)
# ---------------------------------------------------------------------------------------------------------------
PRESET_COMPONENTS: Dict[str, Tuple[float, float, float]] = {   # root -> (spread RT ticks, slippage ticks/side, fee $/side)
    "ES": (1.0, 0.5, 2.88), "MES": (1.0, 0.5, 0.91), "NQ": (1.5, 0.5, 2.88), "MNQ": (1.5, 0.5, 0.91),
    "YM": (1.0, 0.5, 2.88), "RTY": (1.25, 0.5, 2.88), "GC": (1.5, 0.5, 3.15), "CL": (1.0, 0.5, 3.00),
}
ARCH_BASE_TICKS: Dict[str, float] = {"ES": 2.46, "MES": 3.46, "NQ": 3.65, "MNQ": 6.14, "YM": 3.15, "RTY": 3.40,
                                     "GC": 3.13, "CL": 2.60}
CRYPTO_BP: Dict[str, float] = {"LOW": 10.0, "BASE": 12.5, "STRESS": 17.0}
STRESS_SPREAD_MULT, STRESS_SLIP_TICKS = 2.0, 1.5
SCENARIOS = ("LOW", "BASE", "STRESS")


@dataclass
class CostModel:
    state: int                  # COST_*
    kind: str                   # "ticks" | "bp" | "manual_pct" | "none"
    fixed_ticks: float = 0.0    # not multiplied by m (2F/TV)
    var_ticks: float = 0.0      # multiplied by m (spread + 2 * slippage)
    tick: float = float("nan")  # syminfo.mintick
    bp: float = 0.0             # round-trip bp of price (crypto preset)
    pct_frac: float = 0.0       # manual percent fee as a fraction of price (round trip)
    thin_on: bool = False       # thin multiplier eligible (CME symbols)
    source: str = ""
    note: str = ""


def _scenario_ticks(sp: float, sl: float, fee_ticks: float, scenario: str) -> Tuple[float, float]:
    """(fixed, variable) ticks of E12 C3's scenario: LOW fees only; BASE s + 2e; STRESS 2s + 2*1.5."""
    if scenario == "LOW":
        return fee_ticks, 0.0
    if scenario == "STRESS":
        return fee_ticks, STRESS_SPREAD_MULT * sp + 2 * STRESS_SLIP_TICKS
    if scenario == "BASE":
        return fee_ticks, sp + 2 * sl
    raise ValueError(f"scenario must be one of {SCENARIOS}")


def _manual_var(sp: float, sl: float, scen: str, p: Mapping[str, Any]) -> float:
    """Spread + slippage ticks of a Manual cost (multiplied by m). D2: manual_scenario "ignore" (default) uses the
    entered values (s + 2e); "apply" uses E12 C3's scenario on them as the E12 R10 sketch does (LOW 0, BASE s + 2e,
    STRESS 2s + 2*1.5); the fee term is never changed."""
    if p["manual_scenario"] == "apply":
        return _scenario_ticks(sp, sl, 0.0, scen)[1]
    return sp + 2 * sl


def cost_model(info: Mapping[str, Any], params: Optional[Mapping[str, Any]] = None) -> CostModel:
    """The cost model of a symbol (ARCH §11.1). params: cost_source ("preset" | "manual"), scenario, preset_form,
    manual {spread, slip, fee, pct}, manual_pct_rule."""
    p = _params(params)
    typ = str(info.get("type", ""))
    root = str(info.get("root", "")).upper()
    tick = _num(info.get("mintick"))
    pv = _num(info.get("pointvalue"))
    tv = tick * pv
    thin_on = is_cme_future(info)
    scen = str(p["scenario"]).upper()
    if scen not in SCENARIOS:
        raise ValueError(f"scenario must be one of {SCENARIOS}")
    if p["cost_source"] == "manual":
        m = p["manual"]
        sp, sl, fee, pct = float(m["spread"]), float(m["slip"]), float(m["fee"]), float(m["pct"])
        if not (tick > 0):
            return CostModel(COST_INCOMPLETE, "none", source="manual", note="mintick na or <= 0")
        if typ == "futures":
            if not (tv > 0):
                return CostModel(COST_INCOMPLETE, "none", source="manual", note="tick value na or <= 0")
            return CostModel(COST_MANUAL, "ticks", fixed_ticks=2 * fee / tv, var_ticks=_manual_var(sp, sl, scen, p),
                             tick=tick, thin_on=thin_on, source="manual", note="futures: cash fee / TV")
        frac = (2 * pct / 100.0) if p["manual_pct_rule"] == "per_side" else (pct / 100.0)
        return CostModel(COST_MANUAL, "manual_pct", var_ticks=_manual_var(sp, sl, scen, p), tick=tick, pct_frac=frac,
                         thin_on=False, source="manual", note=f"{typ}: percent fee ({p['manual_pct_rule']})")
    if p["cost_source"] != "preset":
        raise ValueError("cost_source must be 'preset' or 'manual'")
    if typ == "futures" and root in PRESET_COMPONENTS:
        if not (tick > 0 and tv > 0):
            return CostModel(COST_INCOMPLETE, "none", source="preset", note="mintick/pointvalue na or <= 0")
        sp, sl, fee = PRESET_COMPONENTS[root]
        fixed, var = _scenario_ticks(sp, sl, 2 * fee / tv, scen)
        if p["preset_form"] == "rounded":
            low = round(2 * fee / tv, 2)
            tot = {"LOW": low, "BASE": ARCH_BASE_TICKS[root],
                   "STRESS": round(2 * fee / tv + STRESS_SPREAD_MULT * sp + 2 * STRESS_SLIP_TICKS, 2)}[scen]
            fixed, var = low, tot - low
        elif p["preset_form"] != "components":
            raise ValueError("preset_form must be 'components' or 'rounded'")
        return CostModel(COST_ESTIMATED, "ticks", fixed_ticks=fixed, var_ticks=var, tick=tick, thin_on=thin_on,
                         source="preset", note=f"futures preset {root} ({p['preset_form']}, {scen})")
    if typ == "crypto":
        return CostModel(COST_ESTIMATED, "bp", bp=CRYPTO_BP[scen], tick=tick, thin_on=False, source="preset",
                         note=f"crypto preset {CRYPTO_BP[scen]} bp ({scen})")
    why = "no preset for this symbol" if typ != "futures" else f"no preset for futures root {root or '(empty)'}"
    return CostModel(COST_INCOMPLETE, "none", source="preset", note=why)


def cost_price(model: CostModel, close: Any, thin: Any, thin_mult: float = 1.5) -> Tuple[np.ndarray, np.ndarray]:
    """Per bar (c in price units, c in ticks). thin: 0/1 per bar (THIN_WINDOW on the decision bar's open)."""
    C = _f(close)
    th = np.asarray(thin, dtype=bool) if np.ndim(thin) else np.full(len(C), bool(thin))
    n = len(C)
    if model.state == COST_INCOMPLETE:
        return np.full(n, np.nan), np.full(n, np.nan)
    m = np.where(th & model.thin_on, float(thin_mult), 1.0)
    if model.kind == "ticks":
        ticks = model.var_ticks * m + model.fixed_ticks
        return ticks * model.tick, ticks
    if model.kind == "bp":
        c = C * model.bp / 1e4
        return c, c / model.tick
    if model.kind == "manual_pct":
        c = (model.var_ticks * m) * model.tick + model.pct_frac * C
        return c, c / model.tick
    raise ValueError(model.kind)


# ---------------------------------------------------------------------------------------------------------------
# Survival (MATH F-34 / F-58)
# ---------------------------------------------------------------------------------------------------------------
def race_pi_vec(a: Any, b: Any, k: Any, s: float = SIGMA1) -> np.ndarray:
    """Pi(a, b; k) elementwise with the v2 f_raceH term rule (same operation order as ref_s10_prior.race_pi).
    na in -> na; a <= 0 -> 1; b <= 0 -> 0; k <= 0 -> 0."""
    a, b, k = np.broadcast_arrays(_f(a), _f(b), _f(k))
    a, b, k = a.astype(np.float64), b.astype(np.float64), k.astype(np.float64)
    out = np.full(a.shape, np.nan)
    na_ = np.isnan(a) | np.isnan(b) | np.isnan(k)
    out[~na_ & (a <= 0)] = 1.0
    out[~na_ & (a > 0) & (b <= 0)] = 0.0
    out[~na_ & (a > 0) & (b > 0) & (k <= 0)] = 0.0
    act = ~na_ & (a > 0) & (b > 0) & (k > 0)
    if not act.any():
        return out
    aa, bb, kk = a[act], b[act], k[act]
    L = aa + bb
    pinf = bb / L
    nX = L / (math.pi * s) * np.sqrt(80.0 / kk)
    nT = np.where(nX >= 400.0, 400, np.maximum(12, np.ceil(nX))).astype(np.int64)
    tail = np.zeros(len(aa))
    for n in range(1, int(nT.max()) + 1):
        use = n <= nT
        lam = 0.5 * (n * math.pi * s / L) ** 2
        c = 2.0 / (n * math.pi) * (1.0 if n % 2 == 1 else -1.0) * np.sin(n * math.pi * bb / L)
        tail = np.where(use, tail + c * np.exp(-lam * kk), tail)
    out[act] = np.minimum(np.maximum(pinf - tail, 0.0), pinf)
    return out


def survival_vec(a: Any, b: Any, k: Any) -> np.ndarray:
    """N(k) = 1 - Pi(a,b;k) - Pi(b,a;k), floored at 0; k <= 0 -> 1 exactly; na in -> na."""
    a, b, k = np.broadcast_arrays(_f(a), _f(b), _f(k))
    n_ = np.maximum(0.0, 1.0 - race_pi_vec(a, b, k) - race_pi_vec(b, a, k))
    kk = k.astype(np.float64)
    return np.where(~np.isnan(kk) & (kk <= 0) & ~np.isnan(a) & ~np.isnan(b), 1.0, n_)


def survival_oddn(a: float, b: float, k: float, s: float = SIGMA1, terms: int = 4001) -> float:
    """MATH F-58's second form: sum over odd n of (4/(n pi)) sin(n pi b/L) exp(-n^2 pi^2 s^2 k/(2 L^2)) (cross-check)."""
    if k <= 0:
        return 1.0
    L = a + b
    tot = 0.0
    for n in range(1, terms + 1, 2):
        tot += 4.0 / (n * math.pi) * math.sin(n * math.pi * b / L) * math.exp(-(n * math.pi * s) ** 2 * k / (2 * L * L))
    return tot


def survival_limit(b: Any, k: Any, phi: str = "nr") -> np.ndarray:
    """One-barrier survival (no target, a -> infinity): P(stop not reached by k) = 2*Phi(b/(sigma1*sqrt k)) - 1."""
    b, k = np.broadcast_arrays(_f(b), _f(k))
    with np.errstate(divide="ignore", invalid="ignore"):
        z = b / (SIGMA1 * np.sqrt(np.where(k > 0, k, np.nan)))
    v = 2.0 * s10.f_phi(z, phi) - 1.0
    v = np.where(b <= 0, 0.0, v)
    return np.where(~np.isnan(k) & (k <= 0) & ~np.isnan(b), 1.0, v)


# ---------------------------------------------------------------------------------------------------------------
# Breaks and events
# ---------------------------------------------------------------------------------------------------------------
def breaks_for_plan(t_ms: Any, tf_min: int, H: int, template: Optional[str], mode: str = "BALANCED"
                    ) -> Dict[str, np.ndarray]:
    """The plan's breaks (<= 3, in time order): brkK1..3 (bars from the entry bar; 0 = before the entry bar),
    brkT1..3 (1 HALT, 2 WEEKEND, 3 OVERNIGHT), brkN (count in the plan horizon). FAST = S6's FAST list for H;
    BALANCED = S6's list for H + 1 with k = max(0, k - 1) (module docstring D3). Unknown template -> all na."""
    t = np.asarray(t_ms, dtype=np.int64)
    md = str(mode).upper()
    if md == "FAST":
        r = s6.break_offsets(t, int(tf_min), int(H), template)
        shift_ = 0
    elif md == "BALANCED":
        r = s6.break_offsets(t, int(tf_min), int(H) + 1, template)
        shift_ = 1
    else:
        raise ValueError("mode must be FAST or BALANCED")
    out = {"brkN": r["brkN"].astype(np.float64)}
    for j in (1, 2, 3):
        k = r[f"brkK{j}"].astype(np.float64)
        out[f"brkK{j}"] = np.where(np.isnan(k), np.nan, np.maximum(0.0, k - shift_))
        out[f"brkT{j}"] = r[f"brkT{j}"].astype(np.float64)
    return out


def event_flags(t_ms: Any, tf_min: int, H: int, events: Sequence[Tuple[int, str]]) -> Dict[str, np.ndarray]:
    """Per bar: aPoor (POOR part of a tier-A window overlaps the decision bar or the entry bar), aRest (a tier-A
    window overlaps them outside its POOR part), bWin (a tier-B window overlaps them), inH (an event in
    (time_close, time_close + H*dt]); plus evDecision / evEntry1 / evInH as S6 codes (cross-check)."""
    t = np.asarray(t_ms, dtype=np.int64)
    dt = int(tf_min) * MIN
    tc = t + dt
    n = len(t)
    a_poor = np.zeros(n, dtype=bool)
    a_any = np.zeros(n, dtype=bool)
    b_win = np.zeros(n, dtype=bool)
    in_h = np.zeros(n, dtype=bool)
    for lo, hi in ((t, tc), (tc, tc + dt)):
        for e, tier in events:
            pre, post, has_poor = s6.TIERS[tier]
            w0 = e - pre * MIN
            win = (lo < e + post * MIN) & (hi > w0)
            if has_poor:
                a_any |= win
                a_poor |= (lo < e + s6.POOR_UNTIL_MIN * MIN) & (hi > w0)
            else:
                b_win |= win
    for e, _ in events:
        in_h |= (e > tc) & (e <= tc + int(H) * dt)
    st = s6.event_state(t, int(tf_min), int(H), list(events))
    return {"aPoor": a_poor, "aRest": a_any & ~a_poor, "bWin": b_win, "inH": in_h,
            "evDecision": st["evDecision"], "evEntry1": st["evEntry1"], "evInH": st["evInH"], "evList": st["evList"]}


# ---------------------------------------------------------------------------------------------------------------
# Structural stop and targets from a pool stream (compute mode)
# ---------------------------------------------------------------------------------------------------------------
def pick_nearest(C: float, A: float, levels: np.ndarray, side: int, lo: float, hi: float, skip_below: bool
                 ) -> Tuple[float, int]:
    """Nearest level on `side` (+1 above C, -1 below C). skip_below (stop rule): levels with distance/A < lo are
    skipped (flag 1) and the first with distance/A >= lo is accepted iff <= hi; else (target rule) the nearest
    level with lo <= distance/A <= hi. Returns (level or nan, skip flag)."""
    if levels.size == 0 or not (A > 0):
        return float("nan"), 0
    d = (levels - C) * side / A
    ok = d > 0
    if not ok.any():
        return float("nan"), 0
    lv, dd = levels[ok], d[ok]
    order = np.argsort(dd, kind="stable")
    lv, dd = lv[order], dd[order]
    if skip_below:
        skipped = int(np.any(dd < lo))
        j = np.flatnonzero(dd >= lo)
        if j.size == 0 or not (dd[j[0]] <= hi):
            return float("nan"), skipped
        return float(lv[j[0]]), skipped
    j = np.flatnonzero((dd >= lo) & (dd <= hi))
    return (float(lv[j[0]]), 0) if j.size else (float("nan"), 0)


def pools_pivots(high: Any, low: Any, close: Any, atr14: Any, p: Mapping[str, Any]) -> Dict[str, np.ndarray]:
    """Surrogate pool stream "pivots": untaken confirmed F-08 pivots of order pivot_p (leftmost wins; ref_s5_structure
    pivots_f08), usable from the confirmation bar; a high pool is taken when a later bar's high > level (low: low <
    level); at most pivot_cap per side (oldest dropped). At each bar (after the take test and the new pivots): target
    Up = nearest Active high with a in [tgt_amin, tgt_amax]; stop Up = nearest Active low with b >= 0.5 (nearer
    ones skipped), accepted iff b <= 8; Dn mirrors."""
    h, l, c, A = _f(high), _f(low), _f(close), _f(atr14)
    n = len(c)
    piv = s5.pivots_f08(h, l, int(p["pivot_p"]), compare="raw")
    ph, pl = piv["ph"], piv["pl"]
    cap = int(p["pivot_cap"])
    out = {k: np.full(n, np.nan) for k in ("tgtUp", "tgtDn", "stopUp", "stopDn")}
    out["stopSkipUp"] = np.zeros(n, dtype=np.int64)
    out["stopSkipDn"] = np.zeros(n, dtype=np.int64)
    out["poolsHi"] = np.zeros(n, dtype=np.int64)
    out["poolsLo"] = np.zeros(n, dtype=np.int64)
    his = np.zeros(0)
    los = np.zeros(0)
    bmin, bmax, amin, amax = float(p["stop_bmin"]), float(p["stop_bmax"]), float(p["tgt_amin"]), float(p["tgt_amax"])
    for t in range(n):
        if his.size and h[t] == h[t]:
            his = his[~(h[t] > his)]
        if los.size and l[t] == l[t]:
            los = los[~(l[t] < los)]
        if ph[t] == ph[t]:
            his = np.append(his, ph[t])[-cap:]
        if pl[t] == pl[t]:
            los = np.append(los, pl[t])[-cap:]
        out["poolsHi"][t], out["poolsLo"][t] = his.size, los.size
        C, a_ = c[t], A[t]
        if not (a_ > 0) or C != C:
            continue
        out["tgtUp"][t], _ = pick_nearest(C, a_, his, +1, amin, amax, False)
        out["tgtDn"][t], _ = pick_nearest(C, a_, los, -1, amin, amax, False)
        out["stopUp"][t], out["stopSkipUp"][t] = pick_nearest(C, a_, los, -1, bmin, bmax, True)
        out["stopDn"][t], out["stopSkipDn"][t] = pick_nearest(C, a_, his, +1, bmin, bmax, True)
    return out


def pools_extremes(high: Any, low: Any, close: Any, atr14: Any, p: Mapping[str, Any]) -> Dict[str, np.ndarray]:
    """Surrogate pool stream "extremes" (the S10 surrogate, easy to twin in Pine): pools ta.highest(high, L)[1]
    and ta.lowest(low, L)[1] for L in ext_lens; same target and stop rules as pools_pivots."""
    h, l, c, A = _f(high), _f(low), _f(close), _f(atr14)
    n = len(c)
    U = np.column_stack([rc.shift(rc.highest(h, int(L)), 1) for L in p["ext_lens"]])
    D = np.column_stack([rc.shift(rc.lowest(l, int(L)), 1) for L in p["ext_lens"]])
    out = {k: np.full(n, np.nan) for k in ("tgtUp", "tgtDn", "stopUp", "stopDn")}
    out["stopSkipUp"] = np.zeros(n, dtype=np.int64)
    out["stopSkipDn"] = np.zeros(n, dtype=np.int64)
    bmin, bmax, amin, amax = float(p["stop_bmin"]), float(p["stop_bmax"]), float(p["tgt_amin"]), float(p["tgt_amax"])
    for t in range(n):
        C, a_ = c[t], A[t]
        if not (a_ > 0) or C != C:
            continue
        lv = np.concatenate([U[t][~np.isnan(U[t])], D[t][~np.isnan(D[t])]])
        out["tgtUp"][t], _ = pick_nearest(C, a_, lv, +1, amin, amax, False)
        out["tgtDn"][t], _ = pick_nearest(C, a_, lv, -1, amin, amax, False)
        out["stopUp"][t], out["stopSkipUp"][t] = pick_nearest(C, a_, lv, -1, bmin, bmax, True)
        out["stopDn"][t], out["stopSkipDn"][t] = pick_nearest(C, a_, lv, +1, bmin, bmax, True)
    return out


def e12_stops(high: Any, low: Any, close: Any, atr14: Any, tick: float, p: int = 3, keep: int = 10,
              buf_atr: float = 0.10, buf_ticks: float = 2.0) -> Tuple[np.ndarray, np.ndarray]:
    """E12 A5 replication (port of e12lib.swing_stops): long stop = the most recent of the last `keep` confirmed
    order-p swing lows below C minus max(buf_ticks*tick, buf_atr*A); short mirrors. Not ARCH's stop (E4)."""
    h, l, c, A = _f(high), _f(low), _f(close), _f(atr14)
    piv = s5.pivots_f08(h, l, p, compare="raw")
    n = len(c)
    sl, ss = np.full(n, np.nan), np.full(n, np.nan)
    lows: List[float] = []
    highs: List[float] = []
    for t in range(n):
        if piv["pl"][t] == piv["pl"][t]:
            lows.append(piv["pl"][t])
            lows = lows[-keep:]
        if piv["ph"][t] == piv["ph"][t]:
            highs.append(piv["ph"][t])
            highs = highs[-keep:]
        if A[t] != A[t]:
            continue
        buf = max(buf_ticks * tick, buf_atr * A[t])
        for v in reversed(lows):
            if v < c[t]:
                sl[t] = v - buf
                break
        for v in reversed(highs):
            if v > c[t]:
                ss[t] = v + buf
                break
    return sl, ss


# ---------------------------------------------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------------------------------------------
PARAMS: Dict[str, Any] = {
    "H": None,                 # None = ARCH §17.3 Auto (ref_s6_sessions.default_horizon: 20 on 15-30m, else 60)
    "mode": "BALANCED",        # D3: BALANCED (ARCH default) | FAST
    "sizing": "risk",          # "risk": gate = CRR' | "fixed": gate = CRR'_fix (ARCH §11.2, A-21)
    "cost_source": "preset",   # "preset" (Auto) | "manual"
    "scenario": "BASE",        # LOW | BASE | STRESS (presets only; D2)
    "preset_form": "components",  # D1: "components" (E12 A3) | "rounded" (ARCH 2-dp table)
    "thin_mult": 1.5,          # ARCH §11.1 thin multiplier
    "manual": {"spread": 1.0, "slip": 0.5, "fee": 2.88, "pct": 0.0},  # ticks RT, ticks/side, cash/side, % per side
    "manual_pct_rule": "per_side",  # D6: "per_side" | "round_trip"
    "manual_scenario": "ignore",    # D2: "ignore" (Manual costs as entered) | "apply" (E12 C3 scenario, E12 R10 sketch)
    "g": {"1": 0.02, "2": 0.225, "3": 0.33},  # E12 C5: HALT, WEEKEND, OVERNIGHT (R)
    "n_cut": 0.005,            # terms with N < n_cut dropped
    "max_terms": 3,
    "fix_div": 1.9,            # CRR'_fix denominator 1.9 A
    "band_ok": 0.05, "band_poor": 0.10, "cmr_limit": 0.10,
    "stop_bmin": 0.5, "stop_bmax": 8.0,
    "no_target": "na",         # D4: "na" | "limit" | "crr"
    "no_template": "incomplete",  # D5, ARCH §20.2 R-42: "incomplete" | "crr" (withdrawn: crrP = crr, no rung 11)
    "surv_rule": "every_bar",  # D7, ARCH §20.2 R-43 D7: "every_bar" | "ladder" (withdrawn: na accepted on survNeed 0)
    "em_source": "s11",        # EM_H: "s11" (ref_s11_cone) | "fallback" (A*0.42156*sqrt(H)) | "export" (check)
    "em_fallback_c": 0.42156,
    "compare": "raw",          # band / cut comparisons: "raw" (PineTS) | "tv9" (TradingView 9-digit operators)
    "phi": "nr",               # Phi for no_target = "limit"
    "pools": "pivots",         # compute-mode surrogate: "pivots" | "extremes"
    "pivot_p": 3, "pivot_cap": 100,
    "tgt_amin": 0.25, "tgt_amax": 6.0,
    "ext_lens": [10, 30, 90, 270],
    "events": None,            # path of an event list (one "YYYY-MM-DD HH:MM T" per line), or None (empty list)
    "e12": True,               # compute the E12 A5 replication statistic
    "edge_tol": 1e-9,          # check: band-edge tie tolerance (codes not compared within it; reported)
}


def _params(params: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    p = json.loads(json.dumps(PARAMS))
    for k, v in (params or {}).items():
        if k not in PARAMS:
            raise KeyError(f"unknown param {k}")
        if isinstance(PARAMS[k], dict) and isinstance(v, Mapping):
            p[k].update({str(kk): vv for kk, vv in v.items()})
        else:
            p[k] = v
    p["mode"] = str(p["mode"]).upper()
    p["scenario"] = str(p["scenario"]).upper()
    if p["sizing"] not in ("risk", "fixed"):
        raise ValueError("sizing must be 'risk' or 'fixed'")
    if p["no_target"] not in ("na", "limit", "crr"):
        raise ValueError("no_target must be 'na', 'limit' or 'crr'")
    if p["compare"] not in ("raw", "tv9"):
        raise ValueError("compare must be 'raw' or 'tv9'")
    # verifier 2026-12-06: a misspelt value used to fall through silently (e.g. manual_pct_rule -> round trip)
    for k_, ok_ in (("manual_pct_rule", ("per_side", "round_trip")), ("manual_scenario", ("ignore", "apply")),
                    ("preset_form", ("components", "rounded")), ("pools", ("pivots", "extremes")),
                    ("em_source", ("s11", "fallback", "export")), ("cost_source", ("preset", "manual")),
                    ("no_template", ("incomplete", "crr")), ("surv_rule", ("every_bar", "ladder"))):
        if p[k_] not in ok_:
            raise ValueError(f"{k_} must be one of {ok_}")
    return p


def _cmp(a: Any, op: str, b: Any, compare: str) -> np.ndarray:
    if compare == "tv9":
        return np.asarray(rc.cmp9(a, op, b), dtype=bool)
    with np.errstate(invalid="ignore"):
        return np.asarray(rc._OPS[op](_f(a), _f(b)), dtype=bool)


def _f(x: Any) -> np.ndarray:
    return np.asarray(x, dtype=np.float64).reshape(-1) if np.ndim(x) else np.asarray([x], dtype=np.float64)


def _num(x: Any) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


# ---------------------------------------------------------------------------------------------------------------
# The M22 core (shared by compute and check)
# ---------------------------------------------------------------------------------------------------------------
def risk_core(time_ms: Any, close: Any, atr14: Any, engine: Any, info: Mapping[str, Any], tf_min: int,
              params: Optional[Mapping[str, Any]], tgt: Mapping[str, Any], stop: Mapping[str, Any], em_h: Any,
              events: Sequence[Tuple[int, str]]) -> Dict[str, np.ndarray]:
    """All M22 columns from the decision-bar inputs. tgt / stop: {"Up": prices, "Dn": prices} (na = none)."""
    p = _params(params)
    t = np.asarray(time_ms, dtype=np.int64)
    n = len(t)
    C, A = _f(close), _f(atr14)
    eng = np.asarray(engine, dtype=bool)
    H = int(p["H"]) if p["H"] else s6.default_horizon(int(tf_min))
    cmpm = p["compare"]
    tpl = template_of(info)
    model = cost_model(info, p)
    thin = s6.thin_window(t, "CME") if (model.thin_on and tpl == "CME") else np.zeros(n, dtype=np.int64)
    c, cticks = cost_price(model, C, thin, float(p["thin_mult"]))
    emh = _f(em_h) if np.ndim(em_h) else np.full(n, float(em_h))
    with np.errstate(divide="ignore", invalid="ignore"):
        cmr = c / emh
    brk = breaks_for_plan(t, tf_min, H, tpl, p["mode"])
    ev = event_flags(t, tf_min, H, events)
    gap_known = tpl is not None
    out: Dict[str, np.ndarray] = {"time": t, "engine": eng.astype(np.int64), "close": C, "atr14": A, "emH": emh,
                                  "costState": np.full(n, model.state, dtype=np.int64), "thin": thin.astype(np.int64),
                                  "cPx": c, "cTicks": cticks, "cmr": cmr, "cmrH": cmr,
                                  "gapKnown": np.full(n, int(gap_known), dtype=np.int64)}
    out.update(brk)
    out.update({k: np.asarray(ev[k]).astype(np.int64) for k in ("evDecision", "evEntry1", "evInH", "evList")})
    out.update({"evAPoor": ev["aPoor"].astype(np.int64), "evARest": ev["aRest"].astype(np.int64),
                "evBWin": ev["bWin"].astype(np.int64)})
    gmap = {int(k): float(v) for k, v in p["g"].items()}
    for side, sgn in (("Up", +1), ("Dn", -1)):
        T = _f(tgt[side]) if np.ndim(tgt[side]) else np.full(n, float(tgt[side]))
        I = _f(stop[side]) if np.ndim(stop[side]) else np.full(n, float(stop[side]))
        with np.errstate(divide="ignore", invalid="ignore"):
            S = np.abs(C - I)
            D = np.abs(T - C)
            a = D / A
            b = S / A
            crr = c / S
            rrG = D / S
            rrN = (D - c) / (S + c)
            be = (1.0 + crr) / (1.0 + D / S)
        has_t = ~np.isnan(T)
        has_i = ~np.isnan(I)
        # survival terms
        Ns, Ks = [], []
        gap = np.zeros(n)
        nterms = np.zeros(n, dtype=np.int64)
        for j in (1, 2, 3)[: int(p["max_terms"])]:
            k = brk[f"brkK{j}"]
            ty = brk[f"brkT{j}"]
            if p["no_target"] == "limit":
                Nj = np.where(has_t, survival_vec(a, b, k), survival_limit(b, k, p["phi"]))
            else:
                Nj = survival_vec(a, b, k)
            Nj = np.where(np.isnan(k), np.nan, Nj)
            keep = ~np.isnan(Nj) & ~_cmp(Nj, "<", float(p["n_cut"]), cmpm)
            gj = np.array([gmap.get(int(x), np.nan) if x == x else np.nan for x in ty])
            gap = np.where(keep, gap + Nj * gj, gap)
            nterms += keep
            Ns.append(Nj)
            Ks.append(k)
        if p["no_target"] == "na":
            gap = np.where(has_t & has_i, gap, np.nan)
        elif p["no_target"] == "crr":
            gap = np.where(has_t, gap, 0.0)
            gap = np.where(has_i, gap, np.nan)
        else:  # limit
            gap = np.where(has_i, gap, np.nan)
        no_tpl = (not gap_known) and p["no_template"] == "incomplete"
        if gap_known:
            crrP = crr + gap
            with np.errstate(divide="ignore", invalid="ignore"):
                crrPfix = (c + S * gap) / (float(p["fix_div"]) * A)
            lReal = 1.0 + crr + gap
        elif no_tpl:
            # ARCH §20.2 R-42 (D5): gap risk unknown -> CRR', CRR'_fix and gap_R na (L_real = 1 + CRR' too); CRR stays
            gap = np.full(n, np.nan)
            crrP = np.full(n, np.nan)
            crrPfix = np.full(n, np.nan)
            lReal = np.full(n, np.nan)
        else:
            # no_template "crr": the withdrawn first D5 reading (gap terms taken as 0 in CRR', CRR'_fix and L_real)
            gap = np.full(n, np.nan)
            crrP = crr.copy()
            with np.errstate(divide="ignore", invalid="ignore"):
                crrPfix = (c + S * 0.0) / (float(p["fix_div"]) * A)        # na without a stop, as before R-42
            lReal = 1.0 + crr
        gate = crrP if p["sizing"] == "risk" else crrPfix
        # ladder (every rung condition, then the first that fires)
        cond = {
            1: np.full(n, model.state == COST_INCOMPLETE),
            11: np.full(n, no_tpl),
            2: ev["aPoor"].astype(bool),
            3: _cmp(gate, ">=", float(p["band_poor"]), cmpm),
            4: ~has_i,
            5: (~has_t) & (p["no_target"] == "na"),
            6: _cmp(gate, ">=", float(p["band_ok"]), cmpm) & _cmp(gate, "<", float(p["band_poor"]), cmpm),
            7: ev["bWin"].astype(bool),
            8: ev["aRest"].astype(bool),
            9: ev["inH"].astype(bool),
            10: _cmp(cmr, ">", float(p["cmr_limit"]), cmpm),
        }
        rung = np.zeros(n, dtype=np.int64)
        bits = np.zeros(n, dtype=np.int64)
        for r in RUNG_ORDER:
            bits |= cond[r].astype(np.int64) << (r - 1)
            rung = np.where((rung == 0) & cond[r], r, rung)
        state = np.array([RUNGS[int(r)][0] for r in rung], dtype=np.int64) if n else np.zeros(0, np.int64)
        reason = np.array([RUNGS[int(r)][1] for r in rung], dtype=np.int64) if n else np.zeros(0, np.int64)
        surv_need = has_i & (has_t | (p["no_target"] != "na")) & gap_known      # R-43 D7: inputs exist
        if p["surv_rule"] == "ladder":                                         # withdrawn: only where the ladder needs it
            surv_need = surv_need & (model.state != COST_INCOMPLETE) & ~ev["aPoor"].astype(bool)
        for arr in (a, rrG, rrN, be):
            arr[~has_t] = np.nan
        cols = {"tgt": T, "stop": I, "D": D, "S": S, "a": a, "b": b, "crr": crr, "rrG": rrG, "rrN": rrN, "be": be,
                "drag": -crr, "gapR": gap, "crrP": crrP, "crrPfix": crrPfix, "lReal": lReal,
                "nTerms": nterms.astype(np.int64), "survNeed": surv_need.astype(np.int64),
                "tradeState": state, "tradeReason": reason, "tradeRung": rung, "tradeBits": bits,
                "tradeCode": 100 * state + reason}
        for j, (Nj, kj) in enumerate(zip(Ns, Ks), start=1):
            cols[f"N{j}"] = Nj
            cols[f"k{j}"] = kj
        for k_, v in cols.items():
            out[k_ + side] = v
    # non-engine bars: every M22 value na
    bad = ~eng
    for k_, v in list(out.items()):
        if k_ in ("time", "engine", "close", "atr14", "emH") or k_.startswith(("brk", "ev")) or k_ in (
                "thin", "costState", "gapKnown"):
            continue
        if k_.startswith(("tgt", "stop")) and not k_.startswith("stopSkip"):
            continue
        vv = v.astype(np.float64)
        vv[bad] = np.nan
        out[k_] = vv
    out["unitN24"] = np.where(eng, float(survival_vec(2.0, 2.0, 24.0)[0]), np.nan)   # BUILD_PLAN S13 unit assert
    out["_meta"] = {"H": H, "template": tpl, "cost_model": model.__dict__, "asset_class": asset_class(info),
                    "cme_symbol": is_cme_future(info), "mode": p["mode"], "sizing": p["sizing"],
                    "no_template": p["no_template"], "surv_rule": p["surv_rule"]}  # type: ignore
    return out


# ---------------------------------------------------------------------------------------------------------------
# compute (surrogate pools; real-data statistics)
# ---------------------------------------------------------------------------------------------------------------
def engine_of(df: pd.DataFrame, atr14: np.ndarray) -> np.ndarray:
    """S9 data_ok: OHLC and time finite and A > 0 (false on bars 0..12)."""
    o, h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    t = df["time"].to_numpy(dtype=np.float64)
    fin = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(c) & np.isfinite(t)
    with np.errstate(invalid="ignore"):
        return fin & (atr14 > 0)


def em_h_series(df: pd.DataFrame, tf_min: int, H: int, info: Mapping[str, Any], p: Mapping[str, Any],
                atr14: np.ndarray, symbol: Optional[str]) -> Tuple[np.ndarray, str]:
    if p["em_source"] == "fallback":
        return atr14 * float(p["em_fallback_c"]) * math.sqrt(H), "fallback A*0.42156*sqrt(H)"
    import ref_s11_cone as s11  # noqa: E402  (lazy: only when EM_H is needed)
    sym = symbol if (symbol and symbol.upper() in s11.s3.PRESETS) else None
    o = s11.compute(df, int(tf_min), sym, {"H": int(H)})
    return o["EM_H"].to_numpy(dtype=np.float64), f"ref_s11_cone (symbol {sym})"


def read_events(path: Optional[str]) -> Tuple[List[Tuple[int, str]], Dict[str, Any]]:
    if not path:
        return [], {"lines": 0, "valid": 0, "kept": 0, "rejected": [], "dropped_over_cap": 0, "path": None}
    q = _resolve(path) or path
    with open(q, encoding="utf-8") as f:
        ev, rep = s6.parse_events(f.read())
    rep["path"] = os.path.relpath(os.path.abspath(q), REPO)
    rep["sha256"] = rc.sha256_file(q)
    return ev, rep


def compute(df: pd.DataFrame, tf_min: int, info: Mapping[str, Any], params: Optional[Mapping[str, Any]] = None,
            *, symbol: Optional[str] = None, em_h: Optional[np.ndarray] = None,
            pools: Optional[Mapping[str, np.ndarray]] = None) -> pd.DataFrame:
    """M22 per bar on `df` with targets/stops from the surrogate pool stream (params pools) or from `pools`
    ({tgtUp, tgtDn, stopUp, stopDn} arrays). out.attrs["s13"] = meta + summary."""
    p = _params(params)
    H = int(p["H"]) if p["H"] else s6.default_horizon(int(tf_min))
    h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("high", "low", "close"))
    A = rc.atr(h, l, c, 14)
    eng = engine_of(df, A)
    if pools is None:
        pools = pools_pivots(h, l, c, A, p) if p["pools"] == "pivots" else pools_extremes(h, l, c, A, p)
    em_src = "given"
    if em_h is None:
        em_h, em_src = em_h_series(df, tf_min, H, info, p, A, symbol)
    events, ev_rep = read_events(p["events"])
    core = risk_core(df["time"].to_numpy(), c, A, eng, info, tf_min, p, {"Up": pools["tgtUp"], "Dn": pools["tgtDn"]},
                     {"Up": pools["stopUp"], "Dn": pools["stopDn"]}, em_h, events)
    meta = core.pop("_meta")
    out = pd.DataFrame(core)
    for k in ("stopSkipUp", "stopSkipDn", "poolsHi", "poolsLo"):
        if k in pools:
            out[k] = np.asarray(pools[k])
    e12 = None
    if p["e12"]:
        e12 = e12_statistic(df, A, eng, info, p)
    out.attrs["s13"] = {"meta": meta, "H": H, "em_source": em_src, "events": ev_rep, "params": p, "e12": e12}
    return out


def e12_statistic(df: pd.DataFrame, A: np.ndarray, eng: np.ndarray, info: Mapping[str, Any], p: Mapping[str, Any]
                  ) -> Optional[Dict[str, Any]]:
    """E12 C2 replication: P(CRR >= 0.10) at E12 A5's swing stop with BASE preset cost and no thin multiplier
    (E12 C2's setting), per side and pooled over engine bars with a stop."""
    model = cost_model(info, {"cost_source": "preset", "scenario": "BASE", "preset_form": p["preset_form"]})
    if model.state == COST_INCOMPLETE:
        return None
    h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("high", "low", "close"))
    sl, ss = e12_stops(h, l, c, A, float(info["mintick"]))
    cc, _ = cost_price(model, c, np.zeros(len(c)), 1.0)
    res: Dict[str, Any] = {"stop": "E12 A5 (p=3, last 10 swings, buffer max(2 ticks, 0.10 A)); BASE, no thin"}
    tot_n = tot_poor = 0
    for nm, st in (("long", sl), ("short", ss)):
        with np.errstate(divide="ignore", invalid="ignore"):
            crr = cc / np.abs(c - st)
        ok = eng & ~np.isnan(crr)
        k = int(ok.sum())
        poor = int(np.sum(ok & (crr >= 0.10)))
        tot_n += k
        tot_poor += poor
        res[nm] = {"n": k, "P_crr_ge_0.10": round(poor / k, 4) if k else None,
                   "P_crr_ge_0.05": round(float(np.sum(ok & (crr >= 0.05))) / k, 4) if k else None,
                   "crr_median": round(float(np.median(crr[ok])), 5) if k else None}
    res["pooled_P_crr_ge_0.10"] = round(tot_poor / tot_n, 4) if tot_n else None
    return res


def _q(x: np.ndarray, qs: Sequence[float] = (0.1, 0.25, 0.5, 0.75, 0.9)) -> Dict[str, Optional[float]]:
    v = x[~np.isnan(x)]
    if v.size == 0:
        return {"n": 0}
    d: Dict[str, Any] = {"n": int(v.size)}
    for q in qs:
        d[f"p{int(q * 100)}"] = round(float(np.quantile(v, q)), 6)
    d["mean"] = round(float(v.mean()), 6)
    return d


def summarize(df: pd.DataFrame, out: pd.DataFrame, info: Mapping[str, Any], tf_min: int) -> Dict[str, Any]:
    a = out.attrs["s13"]
    meta = a["meta"]
    eng = out["engine"].to_numpy() == 1
    ne = int(eng.sum())
    s: Dict[str, Any] = {
        "reference": REFERENCE, "rows": int(len(out)), "engine_bars": ne, "first_engine_bar": int(np.argmax(eng)) if ne else None,
        "input": {k: df.attrs["input"].get(k) for k in ("path", "sha256", "rows_selected", "bars", "skip", "first_time",
                                                        "last_time") if k in df.attrs.get("input", {})},
        "symbol": {k: info.get(k) for k in ("tickerid", "type", "prefix", "root", "mintick", "pointvalue")},
        "asset_class": meta["asset_class"], "template": meta["template"], "cme_symbol": meta["cme_symbol"],
        "tf_min": int(tf_min), "H": a["H"], "mode": meta["mode"], "sizing": meta["sizing"],
        "cost": {"state": COST_NAME[int(meta["cost_model"]["state"])], "note": meta["cost_model"]["note"]},
        "em_source": a["em_source"], "events": {k: v for k, v in a["events"].items() if k != "rejected"},
        "pools": a["params"]["pools"],
    }
    cp_ = out["cPx"].to_numpy(dtype=np.float64)
    ct = out["cTicks"].to_numpy(dtype=np.float64)
    C = out["close"].to_numpy(dtype=np.float64)
    th = out["thin"].to_numpy() == 1
    if ne and not np.all(np.isnan(cp_[eng])):
        with np.errstate(invalid="ignore", divide="ignore"):
            bp = cp_ / C * 1e4
        s["cost"].update({"ticks_nonthin": _uniq(ct[eng & ~th]), "ticks_thin": _uniq(ct[eng & th]),
                          "thin_share": round(float(th[eng].mean()), 6), "bp_of_price": _q(bp[eng]),
                          "cPx": _q(cp_[eng])})
    s["emH_over_A"] = _q((out["emH"] / out["atr14"]).to_numpy(dtype=np.float64)[eng])
    s["cmrH"] = _q(out["cmrH"].to_numpy(dtype=np.float64)[eng])
    s["cmrH_gt_limit_share"] = _share(out["cmrH"].to_numpy(dtype=np.float64)[eng] > 0.10, ne)
    s["breaks"] = {"brkN_share": {str(int(k)): round(float(np.mean(out["brkN"].to_numpy()[eng] == k)), 6)
                                  for k in np.unique(out["brkN"].to_numpy()[eng]) if k == k} if ne else {}}
    for side in ("Up", "Dn"):
        st = out["tradeState" + side].to_numpy(dtype=np.float64)[eng]
        rr = out["tradeRung" + side].to_numpy(dtype=np.float64)[eng]
        crr = out["crr" + side].to_numpy(dtype=np.float64)[eng]
        gap = out["gapR" + side].to_numpy(dtype=np.float64)[eng]
        stp = ~np.isnan(out["stop" + side].to_numpy(dtype=np.float64)[eng])
        tg = ~np.isnan(out["tgt" + side].to_numpy(dtype=np.float64)[eng])
        s[side] = {
            "stop_share": _share(stp, ne), "target_share": _share(tg, ne),
            "stopSkip_share": _share(out["stopSkip" + side].to_numpy()[eng] == 1, ne) if "stopSkip" + side in out else None,
            "b": _q(out["b" + side].to_numpy(dtype=np.float64)[eng]),
            "crr": _q(crr), "P_crr_ge_0.10_at_stop": _share(crr[stp] >= 0.10, int(stp.sum())),
            "P_crr_ge_0.05_at_stop": _share(crr[stp] >= 0.05, int(stp.sum())),
            "gapR": _q(gap), "P_gapR_gt_0.05": _share(gap[~np.isnan(gap)] > 0.05, int(np.sum(~np.isnan(gap)))),
            "crrP": _q(out["crrP" + side].to_numpy(dtype=np.float64)[eng]),
            "state_share": {STATE_NAME[k]: _share(st == k, ne) for k in STATE_NAME},
            "rung_share": {str(k): _share(rr == k, ne) for k in RUNGS if np.any(rr == k)},
        }
    # the 16:55 ET (5m) / 16:00 ET (1h) halt-boundary bars, Mon-Thu
    if meta["template"] == "CME":
        f = s6.local_fields(out["time"].to_numpy(np.int64), "America/New_York")
        close_min = (f["hour"] * 60 + f["minute"] + int(tf_min))
        wd = pd.to_datetime(out["time"].to_numpy(np.int64), unit="ms", utc=True).tz_convert("America/New_York").day_of_week
        bnd = eng & (close_min == 17 * 60) & (np.asarray(wd) <= 3)
        k1 = out["brkK1"].to_numpy(dtype=np.float64)
        t1 = out["brkT1"].to_numpy(dtype=np.float64)
        rec = {"bars": int(bnd.sum()), "k1_eq_0_halt": int(np.sum(bnd & (k1 == 0) & (t1 == s6.BRK_HALT)))}
        for side in ("Up", "Dn"):
            N1 = out["N1" + side].to_numpy(dtype=np.float64)
            rec[f"N1_eq_1_{side}"] = int(np.sum(bnd & (N1 == 1.0)))
            rec[f"N1_computed_{side}"] = int(np.sum(bnd & ~np.isnan(N1)))
        s["halt_boundary_bars"] = rec
        # ARCH §20.2 R-26: a bar whose close falls inside a break or at its end (B_s < time_close <= B_e: the CME 4h
        # 14:00 ET bar closing at the 18:00 reopen) carries that break with k = 0, N = 1 (Mon-Thu halt, Fri weekend)
        inprog = eng & (close_min > 17 * 60) & (close_min <= 18 * 60) & (np.asarray(wd) <= 4)
        rec2 = {"bars": int(inprog.sum()),
                "k1_eq_0_break": int(np.sum(inprog & (k1 == 0) & (((t1 == s6.BRK_HALT) & (np.asarray(wd) <= 3)) | (
                    (t1 == s6.BRK_WEEKEND) & (np.asarray(wd) == 4)))))}
        for side in ("Up", "Dn"):
            N1 = out["N1" + side].to_numpy(dtype=np.float64)
            rec2[f"N1_eq_1_{side}"] = int(np.sum(inprog & (N1 == 1.0)))
            rec2[f"N1_computed_{side}"] = int(np.sum(inprog & ~np.isnan(N1)))
        s["break_in_progress_bars"] = rec2
    s["e12_replication"] = a["e12"]
    return s


def _uniq(x: np.ndarray) -> Any:
    v = x[~np.isnan(x)]
    if v.size == 0:
        return None
    u = np.unique(np.round(v, 9))
    return [float(z) for z in u[:6]] if u.size <= 6 else {"min": float(u.min()), "max": float(u.max()), "distinct": int(u.size)}


def _share(mask: Any, n: int) -> Optional[float]:
    return round(float(np.sum(mask)) / n, 6) if n else None


# ---------------------------------------------------------------------------------------------------------------
# Unit asserts (MATH EX-06..EX-10; BUILD_PLAN S13 unit assert)
# ---------------------------------------------------------------------------------------------------------------
def unit_asserts() -> List[Dict[str, Any]]:
    R: List[Dict[str, Any]] = []

    def chk(name: str, got: float, want: float, tol: float, src: str) -> None:
        R.append({"name": name, "got": got, "want": want, "tol": tol, "ok": bool(abs(got - want) <= tol), "src": src})

    N24 = float(survival_vec(2.0, 2.0, 24.0)[0])
    chk("N(24; a=b=2) card assert 0.07 +- 0.02", N24, 0.07, 0.02, "BUILD_PLAN S13; ARCH §11.2")
    chk("N(24; a=b=2) = 0.0707", N24, 0.0707, 5e-5, "MATH EX-07")
    chk("N(6; a=b=2) = 0.617", float(survival_vec(2.0, 2.0, 6.0)[0]), 0.617, 5e-4, "MATH EX-07")
    chk("N(15; 1.8, 2.1) = 0.1889", float(survival_vec(1.8, 2.1, 15.0)[0]), 0.1889, 5e-5, "MATH EX-09")
    chk("N(0) = 1 (break before the entry bar)", float(survival_vec(2.0, 2.0, 0.0)[0]), 1.0, 0.0, "MATH F-24/F-58")
    chk("Pi(1, 2; 20) = 0.6591", float(race_pi_vec(1.0, 2.0, 20.0)[0]), 0.6591, 5e-5, "MATH EX-06")
    chk("race_pi_vec == ref_s10_prior.race_pi (1.8, 2.1, 60)", float(race_pi_vec(1.8, 2.1, 60.0)[0]),
        s10.race_pi(1.8, 2.1, 60.0), 1e-15, "shared F-34")
    worst = 0.0
    for a_ in (0.6, 1.0, 2.0, 3.3, 5.0):
        for b_ in (0.5, 1.5, 2.0, 4.0, 8.0):
            for k_ in (1, 3, 6, 15, 24, 60, 121):
                worst = max(worst, abs(float(survival_vec(a_, b_, k_)[0]) - survival_oddn(a_, b_, k_)))
    chk("race form == odd-n form (grid, max abs diff)", worst, 0.0, 1e-4, "MATH F-58 (EX-07: 4 decimals)")
    chk("weekend 6 bars after entry: N(6)*0.225 = 0.139", float(survival_vec(2.0, 2.0, 6.0)[0]) * 0.225, 0.139, 5e-4,
        "ARCH §11.2 / EX-07")
    halt = float(np.mean([survival_vec(2.0, 2.0, k)[0] * 0.02 for k in range(1, 24)]))
    chk("halt uniform 1..23 bars after entry: 0.0079 R", halt, 0.0079, 5e-5, "MATH EX-07")
    # EX-08 costs
    es = load_symbol_info("ES")
    mnq = load_symbol_info("MNQ")
    for sym, info, want in (("ES", es, (0.46, 2.46, 5.46, 3.46)), ("MNQ", mnq, (3.64, 6.14, 9.64, 7.39))):
        for i, scen in enumerate(SCENARIOS):
            m = cost_model(info, {"scenario": scen})
            _, tk = cost_price(m, [1.0], [0])
            chk(f"{sym} {scen} ticks", round(float(tk[0]), 2), want[i], 1e-9, "MATH EX-08")
        m = cost_model(info, {"scenario": "BASE"})
        _, tk = cost_price(m, [1.0], [1], 1.5)
        chk(f"{sym} BASE thin ticks", round(float(tk[0]), 2), want[3], 1e-9, "MATH EX-08")
    for root, v in ARCH_BASE_TICKS.items():
        m = cost_model(load_symbol_info(root), {"scenario": "BASE"})
        _, tk = cost_price(m, [1.0], [0])
        chk(f"{root} BASE components round to ARCH {v}", round(float(tk[0]), 2), v, 1e-9, "ARCH §11.1")
        m2 = cost_model(load_symbol_info(root), {"scenario": "BASE", "preset_form": "rounded"})
        _, tk2 = cost_price(m2, [1.0], [0])
        chk(f"{root} BASE rounded == ARCH {v}", float(tk2[0]), v, 1e-12, "ARCH §11.1")
    btc = load_symbol_info("BTC")
    cpx, _ = cost_price(cost_model(btc, {}), [40000.0], [1])
    chk("BTC BASE 12.5 bp in the thin window", float(cpx[0]) / 40000.0 * 1e4, 12.5, 1e-9, "ARCH §11.1 / E12 R10")
    chk("EURUSD preset INCOMPLETE", float(cost_model(load_symbol_info("EURUSD"), {}).state), COST_INCOMPLETE, 0,
        "BUILD_PLAN S13")
    stock = load_symbol_info(None, {"type": "stock", "prefix": "NYSE", "root": "CL", "ticker": "CL",
                                    "tickerid": "NYSE:CL", "mintick": 0.01, "pointvalue": 1})
    chk("stock root CL preset INCOMPLETE", float(cost_model(stock, {}).state), COST_INCOMPLETE, 0, "ARCH §11.1")
    chk("stock root CL asset class OTHER", float(asset_class(stock) == "OTHER"), 1.0, 0, "MATH F-05")
    eur_m = cost_model(load_symbol_info("EURUSD"), {"cost_source": "manual",
                                                    "manual": {"spread": 1.0, "slip": 0.5, "fee": 2.88, "pct": 0.002}})
    cpx, _ = cost_price(eur_m, [1.08], [0])
    chk("EURUSD Manual: 2 ticks + 2*0.002% of 1.08", float(cpx[0]), 2 * 0.00001 + 2 * 0.002 / 100 * 1.08, 1e-15,
        "ARCH §11.1 (percent fee)")
    # EX-09 / EX-10 ratios
    C, T, I, A = 21402.25, 21450.25, 21346.25, 48 / 1.8
    c = float(cost_price(cost_model(mnq, {}), [C], [0])[0][0])
    S, D = C - I, T - C
    N15 = float(survival_vec(D / A, S / A, 15.0)[0])
    crr = c / S
    gap = N15 * 0.02
    chk("EX-09 c = 1.535", c, 1.535, 1e-12, "MATH EX-09")
    chk("EX-09 CRR 0.0274", crr, 0.0274, 5e-5, "MATH EX-09")
    chk("EX-09 CRR' 0.0312", crr + gap, 0.0312, 5e-5, "MATH EX-09")
    chk("EX-09 RR gross 0.857", D / S, 0.857, 5e-4, "MATH EX-09")
    chk("EX-09 RR net 0.808", (D - c) / (S + c), 0.808, 5e-4, "MATH EX-09")
    chk("EX-09 BE 0.553", (1 + crr) / (1 + D / S), 0.553, 5e-4, "MATH EX-09")
    chk("EX-09 L_real 1.031", 1 + crr + gap, 1.031, 5e-4, "MATH EX-09")
    chk("EX-10 BE = (1+CRR)/(1+D/S) = 1/(1+RR_net)", (1.03) / (1 + 0.81 * 1.03 + 0.03), 1 / 1.81, 1e-12, "MATH EX-10")
    chk("EX-10 BE 0.5525", 1 / 1.81, 0.5525, 5e-5, "MATH EX-10")
    return R


# ---------------------------------------------------------------------------------------------------------------
# check: the S13 behavioural acceptance on a Pine export (PineTS JSON or a TradingView CSV)
# ---------------------------------------------------------------------------------------------------------------
def _sides(name: str) -> List[str]:
    return [name + "Up", name + "Dn"]


# (canonical name, accepted titles, required, compare kind: "in" input | "f" float | "x" exact | "aux")
EXPORT_SPEC: List[Tuple[str, List[str], bool, str]] = []
for _nm, _extra in (("tgtUp", ["Target ▲ price [L1]"]), ("tgtDn", ["Target ▼ price [L1]"]),
                    ("stopUp", []), ("stopDn", [])):
    EXPORT_SPEC.append((_nm, [f"PARITY S13 {_nm}"] + _extra, True, "in"))
EXPORT_SPEC += [("atr14", ["PARITY S13 atr14", "PARITY S3 atr14"], False, "aux"),
                ("EM_H", ["PARITY S13 EM_H", "PARITY S11 EM_H [L2]"], False, "aux"),
                ("cPx", ["PARITY S13 cPx"], True, "f"),
                ("costState", ["PARITY S13 costState"], False, "x"),
                ("cmrH", ["PARITY S13 cmrH"], True, "f"),
                ("cmr", ["PARITY S13 cmr"], False, "f"),
                ("unitN24", ["PARITY S13 unitN24"], False, "f")]
for _nm in ("crr", "crrP", "gapR", "rrG", "rrN", "be"):
    for _s in _sides(_nm):
        EXPORT_SPEC.append((_s, [f"PARITY S13 {_s}"], True, "f"))
for _nm in ("crrPfix", "drag", "lReal", "cmr"):
    for _s in _sides(_nm):
        EXPORT_SPEC.append((_s, [f"PARITY S13 {_s}"], False, "f"))
for _nm in ("tradeCode", "tradeState", "tradeReason", "tradeRung", "tradeBits"):
    for _s in _sides(_nm):
        EXPORT_SPEC.append((_s, [f"PARITY S13 {_s}"], False, "x"))
_SPEC = {e[0]: e for e in EXPORT_SPEC}
SURV_COLS = ("crrP", "gapR", "crrPfix", "lReal")


def _read_json(path: str) -> Dict[str, Any]:
    with (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")) as f:
        return json.load(f)


def load_export(path: str) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """A run_pinets.mjs --out JSON, or a CSV (time column + one column per plot, headed by a title or the canonical
    name). Returns ({meta, times, plots}, canonical name -> title found)."""
    if path.endswith(".json") or path.endswith(".json.gz"):
        d = _read_json(path)
        plots, times, meta = d.get("plots", {}), d.get("times", []), dict(d.get("meta", {}))
        meta["_format"] = "pinets-json"
    else:
        frame = pd.read_csv(path)
        tcol = next((c for c in frame.columns if str(c).strip().lower() in ("time", "timestamp", "datetime")), None)
        if tcol is None:
            raise ValueError(f"{path}: no time column")
        num = pd.to_numeric(frame[tcol], errors="coerce")
        if num.notna().all():
            v = num.to_numpy(dtype=np.float64)
            times = (v * 1000.0 if np.nanmax(np.abs(v)) < 1e11 else v).astype(np.int64).tolist()
        else:
            times = (pd.to_datetime(frame[tcol], utc=True).astype("int64") // 1_000_000).tolist()
        plots = {str(c): [None if x != x else float(x) for x in pd.to_numeric(frame[c], errors="coerce")]
                 for c in frame.columns if c != tcol}
        meta = {"_format": "csv", "source": os.path.abspath(path), "bars": len(times)}
    found: Dict[str, str] = {}
    for name, titles, _, _ in EXPORT_SPEC:
        for title in [name] + titles:
            if title in plots:
                found[name] = title
                break
        if name in found:
            continue
        # a layer tag after the contract title ("PARITY S13 crrUp [L2]", the APEX layer convention) is accepted
        for title in titles:
            pat = re.compile(re.escape(title) + r" \[[A-Za-z0-9]+\]$")
            hit = sorted(t for t in plots if pat.match(t))
            if hit:
                found[name] = hit[0]
                break
    return {"meta": meta, "times": list(times), "plots": plots}, found


def _col(run: Dict[str, Any], title: Optional[str]) -> np.ndarray:
    if title is None:
        return np.full(len(run["times"]), np.nan)
    return np.array([np.nan if v is None or isinstance(v, str) else float(v) for v in run["plots"][title]],
                    dtype=np.float64)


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
    for k, v in SYMBOL_PRESETS.items():
        if v["tickerid"] == tickerid:
            return k
    return None


@dataclass
class CheckResult:
    code: int
    lines: List[str]
    summary: Dict[str, Any]


def check(export_path: str, *, data: Optional[str] = None, bars: Optional[int] = None, skip: Optional[int] = None,
          symbol: Optional[str] = None, symbol_info: Optional[str] = None, tf: Optional[str] = None,
          params: Optional[Mapping[str, Any]] = None, ref_out: Optional[str] = None, show: int = 20) -> CheckResult:
    """S13 behavioural acceptance on an export (usage card §3). Exit 0 = all gates pass, 1 = a gate fails,
    2 = cannot check."""
    import compare_pinets as cp  # noqa: E402  (shared layer)
    p = _params(params)
    run, found = load_export(export_path)
    meta = run["meta"]
    L: List[str] = [f"{REFERENCE} check: {export_path} ({meta.get('_format')}, {len(run['times'])} bars)"]
    missing = [nm for nm, _, req, _ in EXPORT_SPEC if req and nm not in found]
    has_code = all(s in found for s in _sides("tradeCode"))
    has_pair = all(s in found for s in _sides("tradeState") + _sides("tradeReason"))
    if not (has_code or has_pair):
        missing.append("tradeCodeUp/Dn (or tradeStateUp/Dn + tradeReasonUp/Dn)")
    if p["em_source"] == "export" and "EM_H" not in found:
        missing.append("EM_H (em_source = export)")
    if missing:
        L.append("CANNOT CHECK: missing required plots " + ", ".join(
            f"{m} ({_SPEC[m][1]})" if m in _SPEC else m for m in missing))
        return CheckResult(2, L, {"missing": missing})
    data_p = _resolve(data or meta.get("data"))
    if data_p is None:
        L.append("CANNOT CHECK: data file not found (pass --data)")
        return CheckResult(2, L, {})
    skip_v = int(skip if skip is not None else (meta.get("skip") or 0))
    nb = len(run["times"])
    end = int(bars) if bars is not None else skip_v + nb
    df = rc.load(data_p, bars=end, skip=skip_v)
    tf_v = tf or meta.get("chart_tf")
    if tf_v is None:
        L.append("CANNOT CHECK: chart TF unknown (pass --tf)")
        return CheckResult(2, L, {})
    tf_min = s6.tf_minutes(str(tf_v))
    sym = symbol or _symbol_from_tickerid(meta.get("symbol"))
    if symbol_info is None and sym is None and meta.get("_format") == "pinets-json":
        L.append(f"CANNOT CHECK: symbol {meta.get('symbol')} is not a harness preset (pass --symbol-info)")
        return CheckResult(2, L, {})
    info = load_symbol_info(sym, symbol_info)
    times = np.asarray(run["times"], dtype=np.int64)
    pos = pd.Index(df["time"].to_numpy()).get_indexer(times)
    if (pos < 0).any():
        L.append(f"CANNOT CHECK: {int((pos < 0).sum())} export bars are not in the data selection")
        return CheckResult(2, L, {})
    if meta.get("_format") == "pinets-json" and not (len(df) == nb and np.array_equal(pos, np.arange(nb))):
        L.append("CANNOT CHECK: the PineTS run and the data selection differ (bars/skip)")
        return CheckResult(2, L, {})
    H = int(p["H"]) if p["H"] else s6.default_horizon(tf_min)
    h, l, c = (df[k].to_numpy(dtype=np.float64) for k in ("high", "low", "close"))
    A_full = rc.atr(h, l, c, 14)
    eng_full = engine_of(df, A_full)
    A = _col(run, found["atr14"]) if "atr14" in found else A_full[pos]
    eng = eng_full[pos]
    if "EM_H" in found and p["em_source"] in ("export", "s11"):
        emh, em_src = _col(run, found["EM_H"]), f"export ({found['EM_H']})"
    else:
        emh_full, em_src = em_h_series(df, tf_min, H, info, p, A_full, sym)
        emh = emh_full[pos]
    events, ev_rep = read_events(p["events"])
    tg = {"Up": _col(run, found["tgtUp"]), "Dn": _col(run, found["tgtDn"])}
    stp = {"Up": _col(run, found["stopUp"]), "Dn": _col(run, found["stopDn"])}
    core = risk_core(times, c[pos], A, eng, info, tf_min, p, tg, stp, emh, events)
    cmeta = core.pop("_meta")
    ref = pd.DataFrame(core)
    ref["cmrUp"] = ref["cmr"]          # CMR = c/EM_H is side-free (ARCH §11.2); per-side plots compare to it
    ref["cmrDn"] = ref["cmr"]
    L.append(f"  data {data_p} sha256 {df.attrs['input']['sha256'][:16]}... bars={end} skip={skip_v}; symbol "
             f"{info.get('tickerid')} ({cmeta['asset_class']}, template {cmeta['template']}, cost "
             f"{COST_NAME[int(cmeta['cost_model']['state'])]}: {cmeta['cost_model']['note']}); tf {tf_min} min, "
             f"H {H}, mode {p['mode']}, sizing {p['sizing']}, no_target {p['no_target']}, no_template "
             f"{p['no_template']}, surv_rule {p['surv_rule']}; EM_H {em_src}; events "
             f"{ev_rep.get('kept')} kept / {len(ev_rep.get('rejected', []))} rejected")
    gates: Dict[str, bool] = {}
    summ: Dict[str, Any] = {"H": H, "symbol": info.get("tickerid"), "template": cmeta["template"]}
    # --- gate: stop geometry (ARCH §11.1) on the exported stops
    geo: Dict[str, Any] = {}
    for side, sgn in (("Up", -1), ("Dn", +1)):
        I = stp[side]
        C = c[pos]
        with np.errstate(invalid="ignore", divide="ignore"):
            b = (I - C) * sgn / A
        has = eng & ~np.isnan(I)
        bad_side = has & ~(b > 0)
        et = float(p["edge_tol"])
        with np.errstate(invalid="ignore"):
            bad_rng = has & ~((b >= float(p["stop_bmin"]) - et) & (b <= float(p["stop_bmax"]) + et * 8.0))
        geo[side] = {"stops": int(has.sum()), "wrong_side": int(bad_side.sum()), "b_outside_0.5_8": int(bad_rng.sum()),
                     "first_bad": [int(i) for i in np.flatnonzero(bad_side | bad_rng)[:5]]}
        tgt_bad = eng & ~np.isnan(tg[side]) & ~((tg[side] - C) * (-sgn) > 0)
        geo[side]["target_wrong_side"] = int(tgt_bad.sum())
    gates["stop_geometry"] = all(geo[s]["wrong_side"] == 0 and geo[s]["b_outside_0.5_8"] == 0 and
                                 geo[s]["target_wrong_side"] == 0 for s in geo)
    L.append(f"  [gate] stop geometry (I beyond C, 0.5 <= b <= 8; T beyond C on its side): "
             f"{'PASS' if gates['stop_geometry'] else 'FAIL'} {json.dumps(geo)}")
    summ["stop_geometry"] = geo
    # --- per-bar parity via compare_pinets (non-engine bars masked on both sides)
    mask = ~eng
    ref_m = ref.copy()
    for col in ref_m.columns:
        if col != "time":
            ref_m[col] = ref_m[col].astype(np.float64)
            ref_m.loc[mask, col] = np.nan
    skipped_surv: Dict[str, int] = {}
    # ARCH §20.2 R-43 D7 (surv_rule "every_bar"): the survival term is required wherever its inputs exist, so a script
    # na is accepted nowhere the reference has a value; surv_rule "ladder" keeps the withdrawn survNeed = 0 allowance.
    for side in (("Up", "Dn") if p["surv_rule"] == "ladder" else ()):
        need = ref[f"survNeed{side}"].to_numpy() == 1
        for nm in SURV_COLS:
            key = nm + side
            if key in found:
                pine_na = np.isnan(_col(run, found[key]))
                drop = (~need) & pine_na & ~np.isnan(ref_m[key].to_numpy(dtype=np.float64))
                skipped_surv[key] = int(np.sum(drop & ~mask))
                ref_m.loc[drop, key] = np.nan
    # band-edge ties: a quantity within edge_tol of a band edge may land on either side in a correct script
    # (PineTS stores every series value rounded to 10 decimals; TradingView compares at 9 digits): the codes of that
    # side (and, for an N_j at the 0.005 cut, the survival columns) are not compared on such bars, and are counted.
    edge_info: Dict[str, Any] = {}
    side_mask: Dict[str, np.ndarray] = {}
    tol_e = float(p["edge_tol"])
    for side in ("Up", "Dn"):
        gate = ref[("crrP" if p["sizing"] == "risk" else "crrPfix") + side].to_numpy(dtype=np.float64)
        near = lambda x, e: np.abs(x - e) <= tol_e * max(1.0, abs(e))  # noqa: E731
        with np.errstate(invalid="ignore"):
            e_gate = near(gate, float(p["band_ok"])) | near(gate, float(p["band_poor"]))
            e_cmr = near(ref["cmrH"].to_numpy(dtype=np.float64), float(p["cmr_limit"]))
            e_n = np.zeros(len(ref), dtype=bool)
            for j in (1, 2, 3):
                if f"N{j}{side}" in ref:
                    e_n |= near(ref[f"N{j}{side}"].to_numpy(dtype=np.float64), float(p["n_cut"]))
        codes = (e_gate | e_cmr | e_n) & ~mask
        side_mask[side] = codes
        edge_info[side] = {"code_bars": int(codes.sum()), "n_cut_bars": int((e_n & ~mask).sum()),
                           "bars": [int(i) for i in np.flatnonzero(codes)[:10]]}
        for nm in ("tradeCode", "tradeState", "tradeReason", "tradeRung", "tradeBits"):
            ref_m.loc[codes, nm + side] = np.nan
        for nm in SURV_COLS:
            ref_m.loc[e_n & ~mask, nm + side] = np.nan
    name_of = {title: nm for nm, title in found.items()}
    code_names = ("tradeCode", "tradeState", "tradeReason", "tradeRung", "tradeBits")
    run_m = {"meta": dict(meta), "times": run["times"], "plots": {}}
    for title, vals in run["plots"].items():
        nm = name_of.get(title)
        sm = mask.copy()
        if nm and nm[-2:] in ("Up", "Dn") and nm[:-2] in code_names:
            sm |= side_mask[nm[-2:]]
        elif nm and nm[-2:] in ("Up", "Dn") and nm[:-2] in SURV_COLS:
            # pine values on bars where the reference column was blanked above (survNeed = 0 or an N_j edge tie)
            sm |= np.isnan(ref_m[nm].to_numpy(dtype=np.float64)) & ~np.isnan(ref[nm].to_numpy(dtype=np.float64))
        run_m["plots"][title] = [None if sm[i] else v for i, v in enumerate(vals)]
    if ref_out is None:
        stem = os.path.splitext(os.path.basename(export_path.replace(".gz", "")))[0]
        ref_out = os.path.join(HERE, "out", f"ref_s13_check_{stem}.csv.gz")
    os.makedirs(os.path.dirname(os.path.abspath(ref_out)), exist_ok=True)
    rmeta = {"input": df.attrs["input"], "reference": REFERENCE, "step": "S13", "mode": "check",
             "export": os.path.abspath(export_path), "found_titles": dict(found), "params": p, "H": H,
             "symbol_info": info, "masked_non_engine_bars": int(mask.sum()), "survival_na_accepted": skipped_surv}
    rc.write_outputs(ref_m, ref_out, rmeta, argv=[os.path.abspath(__file__), "check", export_path])
    names = [nm for nm, _, _, kind in EXPORT_SPEC if kind in ("f", "x") and nm in found and nm in ref_m.columns]
    mapping = [(found[nm], nm) for nm in names]
    exact = [nm for nm in names if _SPEC[nm][3] == "x"]
    is_json = meta.get("_format") == "pinets-json"
    res = cp.compare(run_m if not is_json else dict(run_m, meta=meta), ref_out, mapping, exact=exact, warmup=0,
                     meta_check=is_json)
    gates["parity"] = res.ok
    surv_txt = (f"survival na accepted on survNeed=0 bars (surv_rule ladder): {skipped_surv}"
                if p["surv_rule"] == "ladder" else "survival term required wherever its inputs exist (R-43 D7)")
    L.append(f"  [gate] per-bar parity (compare_pinets; floats 1e-9*max(1,|ref|), codes exact; non-engine bars masked "
             f"{int(mask.sum())}; {surv_txt}; band-edge ties not compared: {json.dumps(edge_info)}):")
    summ["edge_ties"] = edge_info
    L += ["    " + s_ for s_ in res.text(show=show).splitlines()[1:]]
    summ["parity"] = {"ok": res.ok, "columns": names}
    summ["columns"] = {c.column: {"value_mismatch": c.value_mismatch, "na_mismatch": c.na_pine_only + c.na_ref_only,
                                  "max_rel": c.max_rel, "first_bad_bar": c.first_bad_bar} for c in res.columns}
    # --- report: state shares, break-term share, events on the run
    for side in ("Up", "Dn"):
        st = ref_m[f"tradeState{side}"].to_numpy(dtype=np.float64)
        gap = ref_m[f"gapR{side}"].to_numpy(dtype=np.float64)
        summ[f"state_share_{side}"] = {STATE_NAME[k]: _share(st == k, int(eng.sum())) for k in STATE_NAME}
        summ[f"P_gapR_gt_0.05_{side}"] = _share(gap[~np.isnan(gap)] > 0.05, int(np.sum(~np.isnan(gap))))
    L.append(f"  [report] state shares Up {summ['state_share_Up']} Dn {summ['state_share_Dn']}; P(gapR > 0.05) Up "
             f"{summ['P_gapR_gt_0.05_Up']} Dn {summ['P_gapR_gt_0.05_Dn']}")
    # --- report (BUILD_PLAN S13 "POOR share at the structural stop ... beside E12 C2's ranges"): from the script's
    # own exports, over engine bars where it exported a stop. E12 C2's number is P(CRR >= 0.10); POOR also counts the
    # gap term and the tier-A rung (usage card section 6.3). Verifier addition 2026-12-06.
    for side in ("Up", "Dn"):
        at = eng & ~np.isnan(stp[side])
        crr_p = _col(run, found["crr" + side])
        if has_code:
            st_p = np.floor(_col(run, found["tradeCode" + side]) / 100.0)
        else:
            st_p = _col(run, found["tradeState" + side])
        n_at = int(at.sum())
        summ[f"stop_share_{side}"] = _share(at, int(eng.sum()))
        with np.errstate(invalid="ignore"):
            summ[f"P_crr_ge_0.10_at_stop_{side}"] = _share(at & (crr_p >= 0.10), n_at)
        summ[f"POOR_share_at_stop_{side}"] = _share(at & (st_p == ST_POOR), n_at)
    L.append(f"  [report] at the exported stop (E12 C2 compares P(CRR >= 0.10)): stop share Up "
             f"{summ['stop_share_Up']} Dn {summ['stop_share_Dn']}; P(CRR >= 0.10 | stop) Up "
             f"{summ['P_crr_ge_0.10_at_stop_Up']} Dn {summ['P_crr_ge_0.10_at_stop_Dn']}; POOR share at stop Up "
             f"{summ['POOR_share_at_stop_Up']} Dn {summ['POOR_share_at_stop_Dn']}")
    ok = all(gates.values())
    L.append(f"RESULT: {'PASS' if ok else 'FAIL'} ({', '.join(f'{k}={v}' for k, v in gates.items())})")
    summ["gates"] = gates
    return CheckResult(0 if ok else 1, L, summ)


# ---------------------------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------------------------
def _load_params(arg: Optional[str]) -> Dict[str, Any]:
    if not arg:
        return {}
    q = _resolve(arg)
    if q:
        with open(q, encoding="utf-8") as f:
            return json.load(f)
    return json.loads(arg)


def _default_out(data: str, tf_min: int, sym: str, bars: Optional[int], skip: Optional[int], tag: str = "") -> str:
    stem = os.path.basename(data).replace(".csv.gz", "").replace(".csv", "").replace(".json", "")
    parts = [f"ref_s13_{stem}", sym.lower() if sym else "info"]
    if bars:
        parts.append(f"b{bars}")
    if skip:
        parts.append(f"s{skip}")
    if tag:
        parts.append(tag)
    return os.path.join(HERE, "out", "_".join(parts) + ".csv.gz")


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    cmd = "compute"
    if args and args[0] in ("compute", "check", "unit"):
        cmd = args.pop(0)
    ap = argparse.ArgumentParser(prog="ref_s13_risk.py", description="S13 M22 risk reference (compute | check | unit)")
    if cmd == "check":
        ap.add_argument("export", help="run_pinets.mjs --out JSON or a CSV export")
    ap.add_argument("--data", help="data file (default: the export's meta.data in check mode)")
    ap.add_argument("--tf", help="chart TF (1, 5, 15, 60, 1h, ...); default inferred from the file name / export")
    ap.add_argument("--symbol", help="run_pinets.mjs preset (NQ, MNQ, ES, MES, YM, RTY, GC, CL, BTC, EURUSD)")
    ap.add_argument("--symbol-info", help="symbol-info JSON overriding preset fields (as run_pinets.mjs)")
    ap.add_argument("--bars", type=int, help="END index, as run_pinets.mjs --bars")
    ap.add_argument("--skip", type=int, help="drop the first rows, as run_pinets.mjs --skip")
    ap.add_argument("--params", help="JSON string or file with PARAMS overrides")
    ap.add_argument("--events", help="event list file (overrides params.events)")
    ap.add_argument("--out", help="output .csv.gz (compute) or reference .csv.gz (check)")
    ap.add_argument("--summary", help="also write the summary JSON here")
    ap.add_argument("--show", type=int, default=20)
    a = ap.parse_args(args)
    params = _load_params(a.params)
    if a.events:
        params["events"] = a.events
    if cmd == "unit":
        R = unit_asserts()
        for r in R:
            print(f"{'ok  ' if r['ok'] else 'FAIL'} {r['name']}: got {r['got']:.6g} want {r['want']} tol {r['tol']} "
                  f"[{r['src']}]")
        bad = [r for r in R if not r["ok"]]
        print(f"unit: {len(R) - len(bad)}/{len(R)} pass")
        return 1 if bad else 0
    if cmd == "check":
        res = check(a.export, data=a.data, bars=a.bars, skip=a.skip, symbol=a.symbol, symbol_info=a.symbol_info,
                    tf=a.tf, params=params, ref_out=a.out, show=a.show)
        print("\n".join(res.lines))
        if a.summary:
            with open(a.summary, "w", encoding="utf-8") as f:
                json.dump(res.summary, f, indent=1, default=str)
        return res.code
    if not a.data:
        ap.error("--data is required")
    data_p = rc.data_path(a.data)
    sym_guess, tf_guess = s6.infer_symbol_tf(data_p)
    tf_min = s6.tf_minutes(a.tf) if a.tf else tf_guess
    if tf_min is None:
        ap.error("--tf is required (cannot infer it from the file name)")
    sym = a.symbol or (None if a.symbol_info else (sym_guess.upper() if sym_guess and sym_guess.upper() in
                                                     SYMBOL_PRESETS else None))
    if sym is None and not a.symbol_info:
        ap.error("--symbol or --symbol-info is required (no preset for this file)")
    info = load_symbol_info(sym, a.symbol_info)
    t0 = _time.time()
    df = rc.load(data_p, bars=a.bars, skip=a.skip)
    out = compute(df, int(tf_min), info, params, symbol=sym)
    summ = summarize(df, out, info, int(tf_min))
    summ["seconds"] = round(_time.time() - t0, 2)
    dst = a.out or _default_out(data_p, int(tf_min), sym or "", a.bars, a.skip)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    meta = {"input": df.attrs["input"], "reference": REFERENCE, "step": "S13", "mode": "compute",
            "params": out.attrs["s13"]["params"], "symbol_info": info, "summary": summ,
            "warmup": {c: int(summ["first_engine_bar"] or 0) for c in out.columns if c != "time"}}
    side = rc.write_outputs(out, dst, meta, argv=[os.path.abspath(__file__)] + args)
    summ["output"] = {"path": os.path.relpath(dst, REPO), "sha256": side["output"]["sha256"]}
    if a.summary:
        with open(a.summary, "w", encoding="utf-8") as f:
            json.dump(summ, f, indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
