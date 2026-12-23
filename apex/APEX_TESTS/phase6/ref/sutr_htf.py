"""sutr_htf: SUT-R M13 Higher-Timeframe Engine (ARCH §3.1 row 13, §4.2 E1, §15 rules 2-3, §16.1, §17.2).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 row 13, §3.3 E-5, §4.2 E1, §15 rules 2, 3, 7b, §16.1 R1-R8,
§17.2, §20.2 R-1, R-11, R-29, R-54), APEX_MATHEMATICS.md ("MATH": F-08, F-09, F-11, F-26), APEX_DOL_SPECIFICATION.md
("DOL": §3.1 T2, T10, §3.2 formT), APEX_FEATURE_REGISTRY.md rows HTF-01, HTF-04, LIQ-03, BUILD_PLAN S4 and the
EVIDENCE_LEDGER §3.9. Independence (VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine, its Phase 5 snapshots and
indicators/dol_engine.pine were not opened. The Phase 5 Python references, written from ARCH, are imported:
  ref_s4_htf_levels  the request model of run_pinets.mjs --agg session ([1] + lookahead_on: on every chart bar inside
                     HTF bar i the request returns HTF bar i - 1's values; HtfProvider, find_sec_context_idx,
                     new_period "docs", tf_relation in Pine seconds, M = 2,628,003 s); verified against PineTS on
                     NQ 1h, ES 5m, BTC 1h, GC 1h and the NQ D chart (ref_s4_htf_levels.md);
  ref_s5_structure   MATH F-08 pivots (leftmost wins) and the close-rule machines I(p) (E7) and S(p) (ARCH C-16),
                     with Pine's nine-digit comparison rounding ("tv9");
  refcommon          ta.atr(14) (Wilder RMA seeded as Pine) and the nine-digit comparisons. Scenario key
                     "m13_compare" = "tv9" (default, ARCH §20.2 R-72) / "raw" (PineTS diagnostic, sutr_engine
                     RAW_COMPARE) switches every M13 operator: the HTF FVG tuple and ref_s5's pivot and
                     structure machines (their `compare` argument).

WHAT M13 COMPUTES
Phase A, series_m13 (whole-run causal arrays; request.security runs at global scope on every bar, ARCH §16.1):
  * the context rows (HTF, STF, EXE) of the trading style (ARCH §17.2) after auto-fit (reading AI-H1 below);
  * R1-R3: per row, the request's own time[1] (t1), the new-period flag (t1 != t1[1], na compares false: bar 0 and the
    first HTF transition are never new, ARCH §15 rule 3, MATH F-26), the row structure state s_k, the quality q_k,
    and the [1]-shifted HTF pivots (p = 3; R1, R2) and HTF FVG (R1 only, the 5 FVG elements of f_ctxH);
  * R4-R6: D/W/M [high[1], low[1], time[1]] with the validity rule of ARCH §16.1 (RT_pine P-11): TF strictly above
    the chart -> the request; equal -> the chart's own high[1]/low[1]/time[1]; below -> off (na, flag 0);
  * R7 (LTF intrabars) belongs to the session exactness test and is read by sutr_sessions (M12); R8 (reference
    symbol) is OFF by default and NotImplemented when switched on (no second symbol's data in a SUT-R run).
E1, step_m13: reads those arrays at bar t and builds M13Out: newD/W/M, newHTF/STF/EXE, q_k, s_k, the D/W/M levels with
pdT/pwT/pmT (ARCH §20.2 R-11), and on the first chart bar of a new HTF/STF period the pivots of the completed HTF bar
(each PivotEvent carries row "HTF"/"STF", R-11) and on a new HTF period its FVG (Zone, the R-1 arrival form: the
zone reaches the chart on its arrival bar with confT = the HTF bar's close and confBar = the arrival bar, and M04 runs
the arrival-bar maxAway term once at E6).

READINGS (ARCH silent or ambiguous; also in notes/sessions_htf.md)
  AI-H1 Auto-fit ladder (§17.2 "a row <= chart TF steps up the ladder (v2 L71-96)"; the v2 lines are not readable
        here). The ladder is built from ARCH's own rows: TFs 5, 15, 60, 240, D, W, M; rung r = (L[r+2], L[r+1], L[r]):
        0 = 1H/15m/5m (Scalping), 1 = 4H/1H/15m (Custom default), 2 = D/4H/1H (Day Trading), 3 = W/D/4H (Swing),
        4 = M/W/D. With auto-fit on, when the HTF or STF row is <= the chart TF the rows become the lowest rung whose
        STF is above the chart (the top rung if none). The EXE row is not a stepping trigger: an EXE row <= chart TF
        is discarded (N/A), equality included (§16.1 R3; §20.2 R-54 S4 D5). Rung numbers are SUT-R's.
  AI-H2 Row state s_k (REG HTF-01 "close-rule structure state (p = 3) ... internal state while the swing is
        undecided"; BUILD_PLAN S4 "the swing state, or the internal one while the swing is undecided"): s_k = the
        ARCH C-16 swing machine S(3) on the HTF bars, or, while it is 0 (undecided), the internal machine I(3); the
        state of HTF bar i - 1 (the [1] read), pivot visibility "prev" (§20.2 R-54). Both machines run on p = 3
        pivots: ARCH §17.4 "HTF bias p = 3", MATH F-08 "HTF rows use p = 3 (v2 biasLen)", ledger C-16, DOL_V2
        M007 (verifier fix: the first version used S(5)). The registry pivots are p = 3 (DOL T2, REG LIQ-03, HTF-04).
  AI-H3 q_k (BUILD_PLAN S4; ledger 3.9; REG HTF-01): q_k = 1 iff the row TF is strictly above the chart TF (§15 rule
        2: equality discarded), t1 is not na, the row is warm and the value is not stale. Warm = at least one p = 3
        pivot high and one p = 3 pivot low confirmed on HTF bars <= i - 1 (REG HTF-01 warm-up "first HTF pivot pair").
        Stale = age > HTF_AGE * timeframe.in_seconds(row) * 1000 with HTF_AGE = 2.0 (§20.2 R-54), the age measured
        at the bar's open in TRADING time (§20.2 R-82): (time - t1) minus its overlap with the template's scheduled
        breaks (sutr_foundation.template_of, the HOLE rule of R-25: the same ref_s6 break calendar and trading_time
        arithmetic); no template and CRYPTO: calendar time. Holidays stay unpredicted (R-60). m13_ageCal{k} keeps
        the calendar age (a diagnostic series).
        s_k = 0 whenever q_k = 0, whatever the cause: discarded, missing, na, warming or stale (§20.2 R-161 (b)).
        That 0 is no state: readers take s_k with q_k. The held request values (m13_sw/in/warm{k}, m13_hp*{k}; R-157)
        keep the row's value.
  AI-H4 HTF FVG (MATH F-11 on the HTF bars; REG IMB-01; DOL T10): bullish at HTF bar c iff lo_c > hi_{c-2} and
        lo_c - hi_{c-2} >= 0.15 * A_c with A = ta.atr(14) of the HTF series; bearish mirrored; comparisons with
        Pine's nine-digit rounding. Zone bounds [hi_{c-2}, lo_c] (bull), formT = the middle candle's open (DOL §3.2),
        confT = the close of HTF bar c, formAtr = A_c, tfSec = timeframe.in_seconds(HTF). No void merge across HTF
        bars (F-11's merge is M07's chart rule). Delivered on the first chart bar of HTF bar c + 1 (newHTF).
  AI-H5 HTF pivots: PivotEvent(p = 3, price = the HTF pivot bar's raw high/low, formT = that HTF bar's open, confT =
        the close of the confirming HTF bar i + 3, pivotBar = -1 (an HTF bar has no chart bar index; M04 anchors by
        formT with f_barAtTime), tfSec = timeframe.in_seconds(row), row "HTF" / "STF"), delivered on the first chart
        bar of HTF bar i + 4. The EXE row (R3) feeds no registry pivots (DOL T2 names STF and HTF only).
  AI-H6 The events of a new period reach the engine only if that chart bar is an engine bar (confirmed and dataOK):
        the flag is a global series that the engine block (ARCH §4.2 E1) reads at that bar.
  AI-H7 "Last valid tuples" (ARCH §3.1 row 13): with chart-aggregated HTF data a [1] request is na only before its
        second HTF bar (ref_s4: na_after_first = 0), so the hold never changes a value; the smoke run counts it.
  AI-H8 A row or level TF the chart cannot aggregate is "missing" (q why 5; the level stays na, flag 0): the M request
        on a W chart (run_pinets.mjs builds M from "D*", which a W chart cannot provide; ref_s4 HtfProvider.missing).
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import refcommon as rc  # noqa: E402
import ref_s4_htf_levels as s4  # noqa: E402
import ref_s5_structure as s5  # noqa: E402
import ref_s6_sessions as s6  # noqa: E402
from sutr_foundation import template_of  # noqa: E402  (the HOLE template rule, R-30; R-82 reuses it)
from sutr_types import (  # noqa: E402
    KD_FVG_DN, KD_FVG_UP, BarOutputs, BarView, EngineState, M13Out, NaN, PivotEvent, RunContext, Zone, isna,
)

__all__ = ["series_m13", "init_m13", "step_m13", "resolve_rows", "M13OutX", "M13State", "HTF_AGE", "LADDER",
           "RUNGS", "STYLE_ROWS", "QWHY", "trading_age"]

HTF_AGE = 2.0                 # ARCH §20.2 R-54 (S4): a value older than HTF_AGE periods is stale
HTF_PIVOT_P = 3               # DOL T2, REG LIQ-03 / HTF-04: registry pivots of the context rows
STATE_SWING_P = 3             # AI-H2: both row state machines use p = 3 (ARCH §17.4 "HTF bias p = 3"; F-08)
STATE_INT_P = 3
FVG_MIN_ATR = 0.15            # MATH F-11 k_f (AI-15)
ATR_LEN = 14                  # MATH F-02
LADDER = ("5", "15", "60", "240", "D", "W", "M")                       # AI-H1
RUNGS: Tuple[Tuple[str, str, str], ...] = tuple((LADDER[r + 2], LADDER[r + 1], LADDER[r]) for r in range(5))
STYLE_ROWS = {"Scalping": ("60", "15", "5"), "Day Trading": ("D", "240", "60"), "Swing": ("W", "D", "240")}
ROW_KEYS = ("H", "S", "E")    # HTF, STF, EXE
ROW_NAMES = {"H": "HTF", "S": "STF", "E": "EXE"}
LEVELS = (("D", "pd"), ("W", "pw"), ("M", "pm"))
REL_CODE = {"below": 0, "equal": 1, "above": 2}
#: q_k diagnostic codes (series m13_qWhy<row>): why q_k is 0 on a bar (0 = q_k is 1)
QWHY = {0: "ok", 1: "row <= chart TF (discarded)", 2: "request na", 3: "warming (no HTF pivot pair)",
        4: "stale (older than HTF_AGE periods)", 5: "HTF data missing"}


# =====================================================================================================================
# Outputs and state
# =====================================================================================================================
@dataclass
class M13OutX(M13Out):
    """M13Out plus the resolved rows (ARCH §17.2 after auto-fit) and the q_k reasons (diagnostics only)."""
    htfTf: str = ""
    stfTf: str = ""
    exeTf: str = ""
    rung: int = -1                     # AI-H1 rung of the rows in use (-1: Custom rows off the ladder)
    qWhyH: int = 0
    qWhyS: int = 0
    qWhyE: int = 0


@dataclass
class M13State:
    """M13 has no engine state in ARCH §3.1 ("—"); this holds the resolved TF ladder and delivery counters."""
    rows: Tuple[str, str, str] = ("D", "240", "60")
    rung: int = 2
    fitted: bool = False
    counts: Dict[str, int] = field(default_factory=lambda: {
        "pivHTF": 0, "pivSTF": 0, "fvg": 0, "newD": 0, "newW": 0, "newM": 0, "newHTF": 0, "newSTF": 0, "newEXE": 0})


# =====================================================================================================================
# Rows (ARCH §17.2) and the request model
# =====================================================================================================================
def _sec(tf: str) -> int:
    return s4.tf_in_seconds(tf)


def resolve_rows(inputs: Any, chart_tf: str) -> Tuple[Tuple[str, str, str], int, bool]:
    """(HTF, STF, EXE) rows in force, their AI-H1 rung (-1 off the ladder) and whether auto-fit moved them."""
    style = getattr(inputs, "style", "Day Trading")
    if style == "Custom":
        rows = tuple(s4.norm_tf(x) for x in (inputs.htfTf, inputs.stfTf, inputs.exeTf))
    elif style in STYLE_ROWS:
        rows = STYLE_ROWS[style]
    else:
        raise ValueError(f"unknown trading style {style!r} (ARCH §17.2: Scalping / Day Trading / Swing / Custom)")
    rows = tuple(rows)  # type: ignore[assignment]
    rung = RUNGS.index(rows) if rows in RUNGS else -1
    cs = _sec(s4.norm_tf(chart_tf))
    if bool(getattr(inputs, "autoFit", True)) and min(_sec(rows[0]), _sec(rows[1])) <= cs:
        for r, rr in enumerate(RUNGS):
            if _sec(rr[1]) > cs and _sec(rr[0]) > cs:
                return rr, r, True
        return RUNGS[-1], len(RUNGS) - 1, True
    return rows, rung, False  # type: ignore[return-value]


def _info(ctx: RunContext) -> Dict[str, Any]:
    """The syminfo fields the run_pinets.mjs session clock reads (ref_s4 symbol_info shape)."""
    s = ctx.sym
    return {"type": s.type, "timezone": s.timezone, "session": s.session, "tickerid": s.tickerid}


def _chart_bars(ctx: RunContext) -> "s4.Bars":
    f = lambda a: np.ascontiguousarray(np.asarray(a, dtype=np.float64))  # noqa: E731
    return s4.Bars(np.asarray(ctx.time, dtype=np.int64).copy(), np.asarray(ctx.closeTime, dtype=np.int64).copy(),
                   f(ctx.open), f(ctx.high), f(ctx.low), f(ctx.close), f(ctx.volume))


def trading_age(t_ms: Any, t1_ms: Any, template: Optional[str]) -> np.ndarray:
    """ARCH §20.2 R-82: age = (time - t1) minus its overlap with the template's scheduled breaks, i.e.
    TT(time) - TT(t1) with ref_s6.trading_time over ref_s6.break_calendar (the arithmetic of HOLE, R-25);
    no template and CRYPTO: calendar time. na t1 gives na."""
    t = np.asarray(t_ms, dtype=np.float64)
    t1 = np.asarray(t1_ms, dtype=np.float64)
    age = t - t1
    ok = np.isfinite(t1) & np.isfinite(t)
    if template in (None, "CRYPTO") or not ok.any():
        return age
    lo, hi = int(np.min(t1[ok])), int(np.max(t[ok]))
    cal = s6.break_calendar(template, lo - s6.DAY, hi + s6.DAY)
    bs = cal.bs.to_numpy(np.int64)
    be = cal.be.to_numpy(np.int64)
    ti = np.where(ok, t, 0).astype(np.int64)
    t1i = np.where(ok, t1, 0).astype(np.int64)
    out = (s6.trading_time(ti, bs, be) - s6.trading_time(t1i, bs, be)).astype(np.float64)
    return np.where(ok, out, NaN)


def _pick(a: np.ndarray, d: np.ndarray, ok: np.ndarray, fill: float = NaN) -> np.ndarray:
    """a[d] where ok (the [1] read of HTF bar d = i - 1), else fill."""
    if len(a) == 0:
        return np.full(len(d), fill)
    return np.where(ok, np.asarray(a, dtype=np.float64)[np.where(ok, d, 0)], fill)


def _cmp_raw(a: Any, op: str, b: Any) -> np.ndarray:
    """Raw double comparison with Pine's na rule (na compares false): R-72's PineTS diagnostic."""
    x = np.asarray(a, dtype=np.float64)
    y = np.asarray(b, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        r = {">": np.greater, ">=": np.greater_equal, "<": np.less, "<=": np.less_equal}[op](x, y)
    return r & ~np.isnan(x) & ~np.isnan(y)


def m13_compare(ctx: RunContext) -> str:
    """The operand rounding of M13's HTF FVG operators (scenario "m13_compare", default tv9, ARCH §20.2 R-72)."""
    v = (ctx.scenario or {}).get("m13_compare", "tv9")
    if v not in ("tv9", "raw"):
        raise ValueError(f"scenario['m13_compare'] must be 'tv9' or 'raw', got {v!r}")
    return str(v)


def unswept(x: Any, pb: Any, has: Any, side: int) -> np.ndarray:
    """§20.2 R-159 (b), per row bar r: 1 while no row bar after the bar of the latest pivot confirmed at or before r, up
    to and including r, has traded strictly beyond its price (raw comparison, an equal print keeps it); 0 without a
    pivot. x = the row's highs (side +1) or lows (-1); pb / has = the pivot bar and the event on its confirmation bar."""
    x = np.asarray(x, dtype=np.float64)
    out, px, ok = np.zeros(len(x)), NaN, False
    for r in range(len(x)):
        if has[r]:                                                   # a new pivot restarts the test from its own bar
            j = int(pb[r])
            px = x[j]
            ok = not np.any(side * (x[j + 1:r + 1] - px) > 0)
        elif side * (x[r] - px) > 0:                                 # na price before the first pivot: False
            ok = False
        out[r] = float(ok)
    return out


def _htf_tuple(hb: "s4.Bars", with_fvg: bool, compare: str = "tv9") -> Dict[str, np.ndarray]:
    """The per-HTF-bar values of f_ctxH / f_ctxS as SUT-R needs them (AI-H2, AI-H4, AI-H5)."""
    m = len(hb)
    out: Dict[str, np.ndarray] = {}
    p3 = s5.pivots_f08(hb.high, hb.low, STATE_INT_P, compare=compare)
    ps = p3 if STATE_SWING_P == STATE_INT_P else s5.pivots_f08(hb.high, hb.low, STATE_SWING_P, compare=compare)
    si = s5.structure_internal(hb.high, hb.low, hb.close, p3, compare=compare)["st"].astype(np.float64)
    ss = s5.structure_swing(hb.high, hb.low, hb.close, ps, compare=compare)["st"].astype(np.float64)
    out["s"] = np.where(ss != 0, ss, si)
    out["sw"], out["in"] = ss, si             # R1-R3 elements "bias" and "internal bias" (§20.2 R-158 (c))
    seen_h = np.maximum.accumulate(~np.isnan(p3["ph"])) if m else np.zeros(0, bool)
    seen_l = np.maximum.accumulate(~np.isnan(p3["pl"])) if m else np.zeros(0, bool)
    out["warm"] = (seen_h & seen_l).astype(np.float64)
    pv = p3 if HTF_PIVOT_P == STATE_INT_P else s5.pivots_f08(hb.high, hb.low, HTF_PIVOT_P, compare=compare)
    ot = hb.open_time.astype(np.float64)
    ct = hb.close_time.astype(np.float64)
    for key in ("ph", "pl"):
        px = pv[key]
        pb = pv[key + "_bar"]
        has = ~np.isnan(px)
        out[key] = px.astype(np.float64)
        out[key + "T"] = np.where(has, ot[np.where(pb >= 0, pb, 0)], NaN) if m else np.zeros(0)
        out[key + "C"] = np.where(has, ct, NaN)
        # §20.2 R-97: time[len - 1] when the pivot fires = the open of row bar pb + 1; held like the price and time
        nxt = np.where(has, ot[np.clip(pb + 1, 0, m - 1)], NaN) if m else np.zeros(0)
        out[key + "N"] = nxt
        at = np.maximum.accumulate(np.where(has, np.arange(m), -1)) if m else np.zeros(0, int)
        for c, v in (("", out[key]), ("T", out[key + "T"]), ("N", nxt)):
            out["h" + key + c] = np.where(at >= 0, v[np.maximum(at, 0)], NaN) if m else np.zeros(0)
        out["h" + key + "U"] = unswept(hb.high if key == "ph" else hb.low, pb, has, 1 if key == "ph" else -1)
    if with_fvg:
        a = rc.atr(hb.high, hb.low, hb.close, ATR_LEN)
        h2 = rc.shift(hb.high, 2)
        l2 = rc.shift(hb.low, 2)
        thr = FVG_MIN_ATR * a                     # na while A is na: the comparison is false (MATH §0.3)
        cmp = rc.cmp9 if compare == "tv9" else _cmp_raw
        bull = cmp(hb.low, ">", h2) & cmp(hb.low - h2, ">=", thr)
        bear = cmp(hb.high, "<", l2) & cmp(l2 - hb.high, ">=", thr) & ~bull
        out["fvDir"] = np.where(bull, 1.0, np.where(bear, -1.0, NaN))
        out["fvTop"] = np.where(bull, hb.low, np.where(bear, l2, NaN))
        out["fvBot"] = np.where(bull, h2, np.where(bear, hb.high, NaN))
        out["fvT"] = np.where(bull | bear, rc.shift(ot, 1), NaN)
        out["fvC"] = np.where(bull | bear, ct, NaN)
        out["fvA"] = np.where(bull | bear, a, NaN)
        # §20.2 R-158 (b): the same elements as the request returns them, on every row bar;
        # the time from the first row bar with a predecessor on (R-163 (b))
        out["rfvDir"] = np.where(bull, 1.0, np.where(bear, -1.0, 0.0))
        out["rfvTop"], out["rfvBot"] = out["fvTop"], out["fvBot"]
        out["rfvT"] = np.where(np.arange(m) >= 1, rc.shift(ot, 1), NaN)
    return out


# =====================================================================================================================
# Phase A
# =====================================================================================================================
def series_m13(ctx: RunContext) -> Dict[str, np.ndarray]:
    """The requests R1-R6 of ARCH §16.1 as whole-run causal arrays (run_pinets.mjs --agg session, [1] +
    lookahead_on). Every name starts with 'm13_' (ARCH principle 9: one owner per series)."""
    if bool(getattr(ctx.inputs, "refSymbol", False)):
        raise NotImplementedError("M13 R8 reference-symbol request (ARCH §16.1, INT-03): a SUT-R run carries no "
                                  "second symbol's data; the input is OFF by default")
    n = ctx.n
    ck = s4.norm_tf(ctx.tf)
    chart = _chart_bars(ctx)
    prov = s4.HtfProvider(chart, ck, _info(ctx))
    out: Dict[str, np.ndarray] = {}
    tchart = chart.open_time.astype(np.float64)

    # R4-R6: D / W / M levels with the validity rule (ARCH §16.1 last bullet; RT_pine P-11)
    for tf, pre in LEVELS:
        rel = s4.tf_relation(tf, ck)
        if rel == "above":
            r = s4.security_shift1(chart, ck, prov, tf)
            h1, l1, t1 = r["h1"], r["l1"], r["t1"]
        elif rel == "equal":
            h1, l1, t1 = rc.shift(chart.high), rc.shift(chart.low), rc.shift(tchart)
        else:
            h1 = l1 = t1 = np.full(n, NaN)
        out[f"m13_{pre}H"] = np.asarray(h1, dtype=np.float64)
        out[f"m13_{pre}L"] = np.asarray(l1, dtype=np.float64)
        out[f"m13_{pre}T"] = np.asarray(t1, dtype=np.float64)
        out[f"m13_{pre}New"] = (s4.new_period(t1, "docs") if rel != "below" else np.zeros(n, bool)).astype(np.float64)
        out[f"m13_{pre}Rel"] = np.full(n, float(REL_CODE[rel]))

    # R1-R3: the context rows
    tpl = template_of(ctx)                               # R-82: the age is trading time under the template
    rows, rung, fitted = resolve_rows(ctx.inputs, ck)
    out["m13_rung"] = np.full(n, float(rung))
    for k, tf in zip(ROW_KEYS, rows):
        rel = s4.tf_relation(tf, ck)
        out[f"m13_rel{k}"] = np.full(n, float(REL_CODE[rel]))
        z = np.full(n, NaN)
        cols = {"t1": z.copy(), "new": np.zeros(n), "q": np.zeros(n), "s": np.zeros(n), "qWhy": np.full(n, 1.0),
                "ageCal": z.copy(), "sw": z.copy(), "in": z.copy(), "warm": np.zeros(n)}
        ev = {c: z.copy() for c in ("ph", "phT", "phC", "phN", "pl", "plT", "plC", "plN", "hph", "hphT", "hphN", "hpl",
                                    "hplT", "hplN", "hphU", "hplU")} if k in ("H", "S") else {c: z.copy() for c in ("hph", "hpl")}
        fv = {c: z.copy() for c in ("fvDir", "fvTop", "fvBot", "fvT", "fvC", "fvA", "rfvDir", "rfvTop", "rfvBot",
                                    "rfvT")} if k == "H" else {}
        if rel == "above":
            hb = prov.full(tf)
            if len(hb) == 0:
                cols["qWhy"] = np.full(n, 5.0)
            else:
                idx = s4.find_sec_context_idx(chart.open_time, chart.close_time, hb.open_time, hb.close_time)
                d = idx - 1
                ok = d >= 0
                t1 = _pick(hb.open_time.astype(np.float64), d, ok)
                tup = _htf_tuple(hb, with_fvg=(k == "H"), compare=m13_compare(ctx))
                warm = _pick(tup["warm"], d, ok, 0.0) > 0
                age = trading_age(tchart, t1, tpl)
                with np.errstate(invalid="ignore"):
                    stale = age > HTF_AGE * _sec(tf) * 1000.0
                cols["ageCal"] = tchart - t1
                why = np.where(~ok, 2.0, np.where(~warm, 3.0, np.where(stale, 4.0, 0.0)))
                cols["t1"] = t1
                cols["new"] = s4.new_period(t1, "docs").astype(np.float64)
                cols["q"] = (why == 0).astype(np.float64)
                cols["s"] = np.where(why == 0, _pick(tup["s"], d, ok, 0.0), 0.0)      # R-161 (b)
                cols["qWhy"] = why
                cols["sw"], cols["in"] = _pick(tup["sw"], d, ok), _pick(tup["in"], d, ok)
                cols["warm"] = warm.astype(np.float64)
                for c in ev:
                    ev[c] = _pick(tup[c], d, ok, 0.0 if c.endswith("U") else NaN)
                for c in fv:
                    fv[c] = _pick(tup[c], d, ok)
        for c, v in cols.items():
            out[f"m13_{c}{k}"] = np.asarray(v, dtype=np.float64)
        for c, v in ev.items():
            out[f"m13_{c}{k}"] = np.asarray(v, dtype=np.float64)
        for c, v in fv.items():
            out[f"m13_{c}"] = np.asarray(v, dtype=np.float64)
    return out


# =====================================================================================================================
# Engine
# =====================================================================================================================
def init_m13(ctx: RunContext) -> M13State:
    rows, rung, fitted = resolve_rows(ctx.inputs, s4.norm_tf(ctx.tf))
    return M13State(rows=rows, rung=rung, fitted=fitted)


def _opt_int(x: float) -> Optional[int]:
    return None if isna(x) else int(x)


def step_m13(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M13OutX:
    """E1 (ARCH §4.2): new-period flags from time[1]; q_k and s_k; D/W/M levels; HTF/STF pivots and HTF FVGs of the
    completed HTF bar on the first chart bar of the new period."""
    st = es.m13
    if not isinstance(st, M13State):
        raise TypeError("es.m13 must come from sutr_htf.init_m13")
    i = bar.i
    S = ctx.series

    def g(name: str) -> float:
        return float(S[name][i])

    rows = st.rows
    o = M13OutX(htfTf=rows[0], stfTf=rows[1], exeTf=rows[2], rung=st.rung)
    for tf, pre in LEVELS:
        h, l, t1 = g(f"m13_{pre}H"), g(f"m13_{pre}L"), g(f"m13_{pre}T")
        valid = g(f"m13_{pre}Rel") >= 1 and not isna(h) and not isna(l) and not isna(t1)
        flag = "new" + tf
        setattr(o, flag, bool(g(f"m13_{pre}New") > 0))
        setattr(o, pre + "H", h if valid else NaN)
        setattr(o, pre + "L", l if valid else NaN)
        setattr(o, pre + "Valid", bool(valid))
        setattr(o, pre + "T", _opt_int(t1) if valid else None)
        st.counts[flag] += int(getattr(o, flag))
    for k in ROW_KEYS:
        setattr(o, "new" + ROW_NAMES[k], bool(g(f"m13_new{k}") > 0))
        setattr(o, "q" + k, float(g(f"m13_q{k}")))
        setattr(o, "s" + k, int(g(f"m13_s{k}")))
        setattr(o, "qWhy" + k, int(g(f"m13_qWhy{k}")))
        st.counts["new" + ROW_NAMES[k]] += int(getattr(o, "new" + ROW_NAMES[k]))
    tf_of = {"H": rows[0], "S": rows[1]}
    for k in ("H", "S"):
        if not getattr(o, "new" + ROW_NAMES[k]):
            continue
        tfs = _sec(tf_of[k])
        for side, key in ((1, "ph"), (-1, "pl")):
            px = g(f"m13_{key}{k}")
            if isna(px):
                continue
            o.pivots.append(PivotEvent(p=HTF_PIVOT_P, side=side, price=px, formT=int(g(f"m13_{key}T{k}")),
                                       confT=int(g(f"m13_{key}C{k}")), pivotBar=-1, tfSec=tfs, row=ROW_NAMES[k]))
            st.counts["piv" + ROW_NAMES[k]] += 1
    if o.newHTF and not isna(g("m13_fvDir")):
        d = int(g("m13_fvDir"))
        top, bot = g("m13_fvTop"), g("m13_fvBot")
        o.htfFvg.append(Zone(kind=KD_FVG_UP if d > 0 else KD_FVG_DN, dir=d, top=top, bottom=bot, oTop=top, oBot=bot,
                             formT=int(g("m13_fvT")), confT=int(g("m13_fvC")), confBar=i, tfSec=_sec(rows[0]),
                             ce=(top + bot) / 2.0, formAtr=g("m13_fvA")))
        st.counts["fvg"] += 1
    return o
