"""sutr_sessions: SUT-R M12 Session Engine and M14 Intermarket & Events (both at E1).

Written from apex/APEX_ARCHITECTURE.md ("ARCH": §3.1 rows 12, 14; §4.2 E1; §11.2 break boundary; §11.3 event windows;
§14 alert class 13; §15 rules 6, 7; §16.1 R7; §17.2; §17.5 group 5; §20.2 R-11, R-14, R-25, R-26, R-27, R-28, R-30,
R-47, R-60, R-66), APEX_MATHEMATICS.md ("MATH": F-17, F-23, F-24, F-25, F-58), BUILD_PLAN S6 and REG SES-01..06,
INT-02. Independence (VALIDATION_PLAN §1.1): apex/APEX_ULTIMATE.pine, its Phase 5 snapshots and
indicators/dol_engine.pine were not opened. The Phase 5 reference ref_s6_sessions (written from ARCH, MATH, E8 and E12)
is imported for the session instances, the slot index, THIN_WINDOW, the break calendar with its trading-time offsets
(k_rule "trading" = R-27, ahead_rule "end" = R-26, k <= H - 1 = R-66) and the event parser.

M12 (Session Engine)
  Phase A, series_m12 (whole-run causal arrays):
    * sessIn: bit (sid - 1) per home-zone session whose window [S, E) holds the bar's OPEN (Asia 09:00-13:00
      Asia/Tokyo sid 1, London 07:00-10:00 Europe/London 2, NY AM 09:30-12:00 3 and NY PM 13:30-16:00
      America/New_York 4; per local date, zoneinfo, DST-correct; MATH F-23);
    * session H/L instances (ref_s6.session_levels on every VALID bar, reading AI-M1): a straddling bar contributes
      its R7 intrabars inside [S, E) when the run ships them (ctx.lower), else its own high/low iff its open is in
      [S, E) (APPROX); final on the first valid bar with time_close >= E (ARCH §15 rule 6); an instance with no
      value finalises nothing and two instances finalising on one bar both finalise (R-30). Per session, the arrays
      m12_fin{H,L,S,E,X}[2]_<key> carry the value on its finalisation bar (X = method: 0 APPROX, 1 R7, 2 grid;
      slot "2" holds a second instance of the session final on the same bar, the earlier window first);
    * slotIdx (MATH F-17; R-28: na above 1h and with no template), thinWin (F-24: CME only, open in 16:00-18:00 ET);
    * the scheduled breaks of (t, t + H]: brkN and the first three (k_j, type_j) in trading time (R-26, R-27, R-66).
  E1, step_m12: M12Out with the session levels final this bar (src ASIA/LDN/NYAM/NYPM), the PD/PW/PM levels of a
  new D/W/M period read from M13 (src PD/PW/PM; ARCH §3.1 row 12 output), slotIdx, the session bucket, sessIn,
  thinWin, brkK/brkType, the RHO_TPL template key and rhoTpl, and the trading-day index tdIdx / tdTpl (R-14).
M14 (Intermarket & Events)
  init_m14 parses Inputs.eventList once (ref_s6.parse_events: trimmed lines, inner spaces collapsed, tier
  case-insensitive, malformed lines and unknown tiers rejected and counted, valid lines beyond 200 rejected as
  "over the 200 cap", R-30). step_m14 gives the tier of the decision bar [time, time_close), the entry bar t + 1
  [time_close, time_close + tf) and t + 2 [time_close + tf, time_close + 2 tf) (ARCH §11.3), the POOR / MARGINAL split
  (R-47), evInH (e in (time_close, time_close + H tf]), the list state (R-30) and alert class 13's aheadA30.
  The optional reference-symbol readout q_ref (R8) is OFF and NotImplemented when switched on (see sutr_htf).

READINGS (also in notes/sessions_htf.md)
  AI-M1 Session trackers take every confirmed bar with valid OHLC and time (ARCH §20.2 R-154, which amends R-79):
        neither the ATR part of dataOK nor the start gate (R-78) applies. The finalisation bar is the first such bar
        with time_close >= E, time_close being ctx.closeTime (R-76; placed here, not by ref_s6's time + tf, and the
        moves counted in m12_finMoved). step_m12 runs on engine bars only, so a level that finalises on a bar that is
        not an engine bar is never delivered, hence not inserted (R-154, R-79's first bullet).
  AI-M2 Sessions are delivered on every intraday chart up to 7 h (ref_s6's limit: a longer bar could overlap the
        previous local date's instance); M04's source switch turns them OFF above 1h (R-11). Between 7 h and 1 day a
        session request raises NotImplementedError; on charts >= 1 day no instance exists (no level).
  AI-M3 R7 ltfTf (ARCH §16.1 R7; §20.2 R-83 = R-29): the grid is 15 while OR15 is on, 30 while a :30 boundary is in
        use (NY AM), else 60, reduced to its gcd with the chart TF; when it equals the chart TF R7 is unused. The
        intrabars come from ctx.lower(ltfTf) or from a finer shipped TF aggregated to ltfTf (ref_s6.aggregate_ltf);
        with none, a straddled instance is APPROX (E8 B.2 item 3, BUILD_PLAN S6 rollback). Only the last 100,000
        intrabars exist (R-112): a straddled chart bar without intrabars counts by its open with its own high and
        low, and its instance is APPROX, also when other bars of the instance are covered (F-23, R-30: exactness is
        per bar). A straddled bar that kept only part of its intrabars reads the ones it has, as exact (R-160).
  AI-M4 brkK / brkType hold the first three breaks of the horizon in time order (ARCH §11.2 "<= 3 terms", the
        nearest breaks carry the largest survival N(k)); brkN in M12OutX counts all. k counts trading time from the
        entry bar's open = the decision bar's time_close (R-27); the BALANCED entry t + 2 is M22's shift.
        time_close is Pine's (ARCH §20.2 R-76): ctx.closeTime, the feed's close time (time + tf, a calendar month
        on M charts, where the data carry none); break_offsets takes it as an argument. Straddle detection inside
        ref_s6.session_levels still uses time + tf: a bar whose feed close falls before time + tf ends at a CME / FX
        halt (17:00 ET) or the equity close (16:00 ET), and on charts up to 4h no session end lies between that
        close and time + tf, so straddles and instance values cannot change (offline data carry no closeTime, so
        time_close = time + tf on every SUT-R run).
  AI-M5 tdIdx = trading_day_index(time, tdTpl), the trading day of the bar's OPEN (R-14). A level's trading day is
        that of its confirming bar, trading_day_index(confT - 1 ms) (ARCH §20.2 R-84; sutr_ranking.fresh): a level
        confirmed exactly at a day roll (FX 17:00 New York, CME 18:00 ET) belongs to the day that is ending.
        tdTpl = the session template name ("CME", "FX", "EQUITY", "CRYPTO") or None.
  AI-M6 Session bucket (MATH F-45 gate clause e'): Asia / London / NY (NY AM and NY PM pooled) / other by the bar's
        open; the windows never overlap (checked), so no precedence rule is needed.
  AI-M7 sessIn and the bucket follow the bar's OPEN on every chart TF, daily and weekly included (MATH F-23 by the
        open; ref_s6 parity): a BTC D bar (00:00 UTC = 09:00 Tokyo) reads Asia. Charts >= 1 day have no instance.
  AI-E1 POOR part of a tier-A window = [e - pre, e + 15 min), half-open (ARCH §20.2 R-85; EX-26): an interval
        [a, b) is in the POOR part iff a < e + 15 min and b > e - pre.
  AI-E2 tierDecision / tierEntry1 / tierEntry2 = the highest tier (A-FOMC > A > B) whose whole window [e - pre,
        e + post) overlaps the interval; tierARemainder = the remainder [e + 15 min, e + post) of a tier-A window
        overlaps the decision or the t + 1 interval; evPoor = a POOR part overlaps the decision or the t + 1 interval;
        evPoorEntry2 = the same for t + 2; evTierB = a tier-B window on the decision or t + 1 interval (R-85;
        evTierBEntry2 / evARestEntry2 for t + 2); evMarginal = evTierB or tierARemainder or evInH (§11.3 rung 5
        event clauses, R-47).
  AI-E3 aheadA30 (ARCH §14 class 13; §20.2 R-85): an A or A-FOMC event e is "ahead" of engine bar t iff
        0 <= e - time_close_t <= max(30 min, chart TF); the flag is set on the first engine bar that sees each event
        so (once per event), so the last close before the event warns on every chart TF.
  AI-E4 Event state is computed on every engine bar whatever the list state; an EMPTY or STALE list yields no window
        by construction (R-30: STALE iff every e < the bar's open time).
  AI-E5 N4 export (R-85, R-90): the tier-A window that decides N4 is the earliest-starting tier-A window overlapping
        the decision or the t + 1 interval [time, time_close + tf) (ties: the higher tier, then list order). n4Name =
        "FOMC" for A-FOMC; the list format carries no name, so a plain tier-A event reads its New York clock time
        ("08:30 ET"); n4Min = (time_close - e) in whole minutes toward zero, positive after the release (ARCH
        §12.3's "+38 min" lies inside FOMC's [e - 5, e + 120) window only as minutes after e); the shown tier is "A".
  R-72  Comparison mode (ARCH §20.2 R-72; notes/r72_coverage.md): M12 and M14 contain no comparison operator on float
        operands, so they have no "m12_compare" / "m14_compare" key and compute the same in tv9 and raw. Their
        comparisons are on Pine ints (time, time_close, event times and window edges in epoch ms, k, H, counts,
        session ids and methods) or on bools (sessIn bits, thinWin, dataOK / afterStart masks stored as 0/1); the
        session high / low is math.max / math.min (ref_s6.session_levels, R7 aggregation), a built-in.
"""
from __future__ import annotations

import bisect
import math
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
P5 = os.path.normpath(os.path.join(HERE, "..", "..", "phase5", "ref"))
for _p in (HERE, P5):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ref_s6_sessions as s6  # noqa: E402
from sutr_types import (  # noqa: E402
    EVENT_AHEAD_MIN, EVENT_LIST_MAX, EVENT_WINDOWS_MIN, RHO_TPL, SB_ASIA, SB_LONDON, SB_NY, SB_OTHER, SRC_ASIA,
    SRC_LDN, SRC_NYAM, SRC_NYPM, SRC_PD, SRC_PM, SRC_PW, TD_RULES, BarOutputs, BarView, EngineState, EventListState,
    EventTier, M12Out, M14Out, NaN, RunContext, SessionLevel, isna, round9, rho_key, session_template, tf_seconds,
    trading_day_index,
)

__all__ = ["series_m12", "init_m12", "step_m12", "init_m14", "step_m14", "template_of", "M12OutX", "M12State",
           "M14OutX", "M14State", "BRK_TYPE_NAME", "SESS_SRC", "ltf_minutes", "break_offsets", "n4_name"]

MIN = 60_000
SESS_SRC = {"asia": SRC_ASIA, "london": SRC_LDN, "nyam": SRC_NYAM, "nypm": SRC_NYPM}
SESS_BUCKET = {"asia": SB_ASIA, "london": SB_LONDON, "nyam": SB_NY, "nypm": SB_NY}
BRK_TYPE_NAME = {s6.BRK_HALT: "daily_halt", s6.BRK_WEEKEND: "weekend_holiday", s6.BRK_OVERNIGHT: "rth_overnight"}
TEMPLATE_INPUT = {"CME": "CME", "FX": "FX", "crypto": "CRYPTO", "equity": "EQUITY"}   # ARCH §17.5 group 5
MAX_SESSION_TF_MIN = 420        # AI-M2 (ref_s6.session_levels: intraday bars above 7 h are not supported)
R7_MAX_INTRABARS = 100_000      # calc_bars_count of R7 (ARCH §16.1, §20.2 R-112)
MAX_BREAKS = 3                  # AI-M4 (ARCH §11.2 "<= 3 terms")
FIN_SLOTS = ("", "2")           # two instances of one session can finalise on one bar after a data hole (R-30)
POOR_UNTIL_MIN = s6.POOR_UNTIL_MIN   # 15 (ARCH §11.3)
TIER_OF = {"A-FOMC": EventTier.A_FOMC, "A": EventTier.A, "B": EventTier.B}
TIER_A = (int(EventTier.A), int(EventTier.A_FOMC))
_MAX_PRE = max(p for p, _ in EVENT_WINDOWS_MIN.values()) * MIN
_MAX_POST = max(q for _, q in EVENT_WINDOWS_MIN.values()) * MIN


# =====================================================================================================================
# Template and timeframe helpers
# =====================================================================================================================
def template_of(ctx: RunContext) -> Optional[str]:
    """The session template (ARCH §17.5 group 5, R-30 map): "CME", "FX", "CRYPTO", "EQUITY" or None (no template)."""
    sel = getattr(ctx.inputs, "sessTemplate", "Auto")
    if sel == "Auto":
        return session_template(ctx.sym)
    if sel not in TEMPLATE_INPUT:
        raise ValueError(f"unknown session template input {sel!r} (Auto / CME / FX / crypto / equity)")
    return TEMPLATE_INPUT[sel]


def _tf_min(ctx: RunContext) -> int:
    if ctx.tfSec < 60 or ctx.tfSec % 60:
        raise NotImplementedError("M12 on a seconds chart: the session templates, slots and break offsets are "
                                  "minute-based (ARCH §16.1 R7 uses timeframe.period there); SUT-R data are >= 1m")
    return ctx.tfSec // 60


def ltf_minutes(tf_min: int, sessions: Sequence[Any] = s6.SESSIONS, or15: bool = False) -> int:
    """AI-M3 (ARCH §20.2 R-83 = R-29 as written): ltfTf = gcd(grid, chart TF); grid = 15 while OR15 is on, 30 while a
    session boundary in use is on :30 (NY AM 09:30), else 60."""
    if or15:
        grid = 15
    elif any((x.start % 60) or (x.end % 60) for x in sessions):
        grid = 30
    else:
        grid = 60
    return math.gcd(grid, int(tf_min))


def _intrabars(ctx: RunContext, tf_min: int) -> Optional[pd.DataFrame]:
    """R7 intrabars (time = intrabar open, high, low) at ltfTf, from ctx.lower; None when unused or not shipped.
    ARCH §20.2 R-112 (AI-M3): only the last R7_MAX_INTRABARS rows at ltfTf up to the run's last chart bar (R-76: its
    time_close). Every reader of R7 takes its rows from here: session H/L, the EXACT / APPROX marks, r7From, vpdx."""
    ltf = ltf_minutes(tf_min, or15=bool((getattr(ctx.inputs, "sources", None) or {}).get("or")))
    if ltf == tf_min or ctx.lower is None:
        return None
    for cand in [ltf] + [m for m in (15, 10, 5, 3, 1) if m < ltf and ltf % m == 0]:
        rows = ctx.lower(str(cand))
        if not rows:
            continue
        df = pd.DataFrame({"time": np.array([int(r["openTime"] if "openTime" in r else r["time"]) for r in rows],
                                            dtype=np.int64),
                           "high": np.array([float(r["high"]) for r in rows]),
                           "low": np.array([float(r["low"]) for r in rows])}).sort_values("time")
        ib = s6.aggregate_ltf(df.reset_index(drop=True), ltf, cand)
        ib = ib[ib["time"].to_numpy(np.int64) < int(ctx.closeTime[-1])]
        return ib.iloc[-R7_MAX_INTRABARS:].reset_index(drop=True)
    return None


def break_offsets(t_ms: Any, tc_ms: Any, tf_min: int, H: int, template: Optional[str], *,
                  max_list: int = MAX_BREAKS) -> Dict[str, np.ndarray]:
    """ref_s6.break_offsets (R-26 ahead rule "end", R-27 trading-time k) with Pine's time_close supplied (ARCH
    §20.2 R-76): the breaks in (t, t + H] are those with B_e >= time_close, k = ceil(max(0, TT(B_s) - TT(time_close))
    / tf) kept while k <= H - 1; brkK/brkT hold the first `max_list` in time order and brkN counts all (R-83).
    No template: all na (R-42); CRYPTO: brkN = 0. Equals ref_s6.break_offsets whenever time_close = time + tf."""
    t = np.asarray(t_ms, dtype=np.int64)
    tc = np.asarray(tc_ms, dtype=np.int64)
    n = len(t)
    if tc.shape != t.shape:
        raise ValueError("time and time_close differ in length")
    dt = int(tf_min) * MIN
    res: Dict[str, np.ndarray] = {"brkN": np.full(n, NaN)}
    for m in range(1, max_list + 1):
        res[f"brkK{m}"] = np.full(n, NaN)
        res[f"brkT{m}"] = np.full(n, NaN)
    if template is None:
        return res
    res["brkN"] = np.zeros(n)
    if template == "CRYPTO" or n == 0:
        return res
    cal = s6.break_calendar(template, int(t[0]) - 7 * s6.DAY, int(tc.max()) + int(H) * dt * 4 + 21 * s6.DAY)
    bs = cal.bs.to_numpy(np.int64)
    be = cal.be.to_numpy(np.int64)
    ty = cal.type.to_numpy(np.int64)
    nb = len(bs)
    TT0 = s6.trading_time(tc, bs, be)
    TTb = s6.trading_time(bs, bs, be)
    j0 = np.searchsorted(be, tc, side="left")
    count = np.zeros(n, dtype=np.int64)
    m = 0
    active = j0 < nb
    while active.any():
        valid = active & (j0 + m < nb)
        jv = np.minimum(np.where(active, j0 + m, 0), max(nb - 1, 0))
        k = -(-np.maximum(0, TTb[jv] - TT0) // dt)
        inside = valid & (k <= int(H) - 1)
        if m < max_list:
            res[f"brkK{m + 1}"] = np.where(inside, k.astype(float), NaN)
            res[f"brkT{m + 1}"] = np.where(inside, ty[jv].astype(float), NaN)
        count += inside
        active = inside
        m += 1
    res["brkN"] = count.astype(float)
    return res


def _tracker_mask(ctx: RunContext) -> np.ndarray:
    """AI-M1, ARCH §20.2 R-154: the bars a session tracker takes: confirmed, with OHLC and time not na."""
    run = np.asarray(ctx.confirmed, dtype=bool).copy()
    for x in (ctx.open, ctx.high, ctx.low, ctx.close, ctx.time):
        run &= ~np.isnan(np.asarray(x, dtype=np.float64))
    return run


# =====================================================================================================================
# M12 outputs and state
# =====================================================================================================================
@dataclass
class M12OutX(M12Out):
    brkN: Optional[int] = None         # number of scheduled breaks in (t, t + H] (None: no template, R-42)
    sessTpl: Optional[str] = None      # the session template name in force (None: no template)


@dataclass
class M12State:
    tpl: Optional[str] = None
    tdTpl: Optional[str] = None
    rhoKey: str = "none"
    counts: Dict[str, int] = field(default_factory=lambda: {"levels": 0, "approx": 0, "pdLevels": 0})


# =====================================================================================================================
# M12 Phase A
# =====================================================================================================================
def print_bars(frame: pd.DataFrame, r: Any, tf_min: int, ib: Optional[pd.DataFrame]) -> Tuple[int, int]:
    """(row of the high, row of the low) in `frame` of the final instance r of ref_s6.session_levels: the chart bar
    whose own range, or for a bar straddling S or E whose intrabars inside [S, E), gave the price; the first bar on a
    tie (nine digits, R-72); -1 if none (ARCH §20.2 R-165 (a)). The bar may open before S. The prices each bar gives
    are ref_s6's (F-23, R-30): a straddling bar without intrabars gives its own range iff it opens inside [S, E)."""
    s_, e_, dt = int(r.S), int(r.E), int(tf_min) * MIN
    t, hi, lo = (frame[c].to_numpy() for c in ("time", "high", "low"))
    it = ib["time"].to_numpy(np.int64) if ib is not None and len(ib) else None
    want, got = (round9(float(r.high)), round9(float(r.low))), [-1, -1]
    for i in range(int(r.first_bar), int(r.last_bar) + 1):
        a, b = int(t[i]), int(t[i]) + dt
        if b <= s_ or a >= e_:
            continue
        h, l = float(hi[i]), float(lo[i])
        if a < s_ or b > e_:                                             # the bar straddles S or E
            if it is not None and np.searchsorted(it, b, "left") > np.searchsorted(it, a, "left"):
                x0, x1 = np.searchsorted(it, max(a, s_), "left"), np.searchsorted(it, min(b, e_), "left")
                if x1 <= x0:
                    continue
                h, l = float(ib["high"].to_numpy()[x0:x1].max()), float(ib["low"].to_numpy()[x0:x1].min())
            elif a < s_:
                continue
        for q, v in enumerate((h, l)):
            if got[q] < 0 and round9(v) == want[q]:
                got[q] = i
    return got[0], got[1]


def series_m12(ctx: RunContext) -> Dict[str, np.ndarray]:
    """Session membership, session H/L finalisations, slots, THIN_WINDOW and the break plan as whole-run causal
    arrays (names start with 'm12_')."""
    if bool(getattr(ctx.inputs, "customSession", False)):
        raise NotImplementedError("M12 custom session (ARCH §17.5 group 5, SRC_CUSTOM, OFF): ARCH gives no window "
                                  "definition SUT-R can implement")
    tf_min = _tf_min(ctx)
    tpl = template_of(ctx)
    n = ctx.n
    t = np.asarray(ctx.time, dtype=np.int64)
    out: Dict[str, np.ndarray] = {}

    sess_in = np.zeros(n, dtype=np.int64)
    for sd in s6.SESSIONS:
        _, S, E = s6.session_bounds_for_bars(t, sd)
        sess_in |= ((t >= S) & (t < E)).astype(np.int64) << (sd.sid - 1)
    out["m12_sessIn"] = sess_in.astype(np.float64)

    for sd in s6.SESSIONS:
        for slot_ in FIN_SLOTS:
            for c in ("H", "L", "S", "E", "X", "HB", "LB"):
                out[f"m12_fin{c}{slot_}_{sd.key}"] = np.full(n, NaN)
    fin_moved = [0]
    src_on = (getattr(ctx.inputs, "sources", None) or {}).get("sessions")
    if MAX_SESSION_TF_MIN < tf_min < 1440 and src_on:
        raise NotImplementedError(f"M12 session H/L on a {tf_min}-minute chart: an intraday bar above 7 h can overlap "
                                  "the previous local date's instance (ref_s6); sessions are OFF above 1h (R-11)")
    ib = _intrabars(ctx, tf_min) if n and tf_min <= MAX_SESSION_TF_MIN else None
    if tf_min <= MAX_SESSION_TF_MIN:
        run = _tracker_mask(ctx)
        sub = np.flatnonzero(run)
        if len(sub):
            frame = pd.DataFrame({"time": t[sub], "high": np.asarray(ctx.high, float)[sub],
                                  "low": np.asarray(ctx.low, float)[sub]})
            _, inst = s6.session_levels(frame, tf_min, intrabars=ib)
            # R-76 / R-154: the finalisation bar is the first valid bar whose time_close (the feed's close time,
            # ctx.closeTime) is >= E; ref_s6 places it with time + tf, so it is placed again here (AI-M4)
            tc_run = np.asarray(ctx.closeTime, dtype=np.int64)[sub]
            fins = []
            for r in inst.itertuples(index=False):
                if r.no_value:
                    continue
                f = int(np.searchsorted(tc_run, int(r.E), "left"))     # closeTime is sorted (bars are)
                if f >= len(tc_run):
                    continue
                if f != int(r.fin_bar):
                    fin_moved[0] += 1
                fins.append((f, int(r.E), r))
            fins.sort(key=lambda x: (x[0], x[1]))
            for f, _e, r in fins:          # R-30: two instances of one session final on one bar both finalise
                j = int(sub[f])
                slot_ = next((x for x in FIN_SLOTS if isna(out[f"m12_finH{x}_{r.session}"][j])), None)
                if slot_ is None:
                    raise AssertionError("three instances of one session final on one bar (impossible at <= 7 h)")
                hb, lb = (int(sub[x]) if x >= 0 else NaN for x in print_bars(frame, r, tf_min, ib))
                for c, v in (("H", r.high), ("L", r.low), ("S", r.S), ("E", r.E), ("X", r.method), ("HB", hb),
                             ("LB", lb)):
                    out[f"m12_fin{c}{slot_}_{r.session}"][j] = float(v)

    # the latest final instance of each session on every bar (record fields m12SessHL, m12Exact): held from the bar it
    # is final (R-154); of two instances final on one bar (R-30) the one that ends later (slot "2")
    for sd in s6.SESSIONS:
        two = ~np.isnan(out[f"m12_finH2_{sd.key}"])
        col = {c: np.where(two, out[f"m12_fin{c}2_{sd.key}"], out[f"m12_fin{c}_{sd.key}"]) for c in ("H", "L", "X")}
        at = np.maximum.accumulate(np.where(np.isnan(col["H"]), -1, np.arange(n)))
        for c, v in col.items():
            v = (v >= s6.METHOD_LTF).astype(np.float64) if c == "X" else v
            out[f"m12_last{c}_{sd.key}"] = np.where(at >= 0, v[np.maximum(at, 0)], NaN)

    # ARCH §20.2 R-112: k = chart TF / ltfTf (1 above 1h, where no session is read: ltfTf is the chart's own TF), and
    # the time of the first chart bar whose R7 array is non-empty, held from that bar on (na when no lower-TF bars came)
    k7 = tf_min // ltf_minutes(tf_min) if tf_min <= 60 else 1
    from_ = np.full(n, NaN)
    if n and k7 == 1:
        from_[:] = float(t[0])
    elif ib is not None and len(ib):
        lt = ib["time"].to_numpy(np.int64)
        has = np.searchsorted(lt, np.asarray(ctx.closeTime, np.int64), "left") > np.searchsorted(lt, t, "left")
        if has.any():
            j = int(np.argmax(has))
            from_[j:] = float(t[j])
    out["m12_r7From"], out["m12_r7k"] = from_, np.full(n, float(k7))

    slot = s6.slot_index(t, tf_min, tpl)
    out["m12_slotIdx"] = np.asarray(slot, dtype=np.float64)
    out["m12_thinWin"] = s6.thin_window(t, tpl).astype(np.float64)
    brk = break_offsets(t, ctx.closeTime, tf_min, int(ctx.H), tpl, max_list=MAX_BREAKS)    # R-76: time_close
    out["m12_finMoved"] = np.full(n, float(fin_moved[0]))     # finalisations moved by time_close != time + tf
    out["m12_brkN"] = np.asarray(brk["brkN"], dtype=np.float64)
    for m in range(1, MAX_BREAKS + 1):
        out[f"m12_brkK{m}"] = np.asarray(brk[f"brkK{m}"], dtype=np.float64)
        out[f"m12_brkT{m}"] = np.asarray(brk[f"brkT{m}"], dtype=np.float64)
    return out


# =====================================================================================================================
# M12 engine
# =====================================================================================================================
def init_m12(ctx: RunContext) -> M12State:
    tpl = template_of(ctx)
    return M12State(tpl=tpl, tdTpl=tpl if tpl in TD_RULES else None, rhoKey=rho_key(tpl, ctx.tfSec))


def step_m12(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M12OutX:
    """E1 (ARCH §4.2): session levels final this bar, PD/PW/PM of a new period (from M13), slot, bucket, sessIn,
    THIN_WINDOW, the break plan, the template and the trading-day index."""
    st = es.m12
    if not isinstance(st, M12State):
        raise TypeError("es.m12 must come from sutr_sessions.init_m12")
    if (getattr(ctx.inputs, "sources", None) or {}).get("or"):
        raise NotImplementedError("M12 opening range OR15/OR30 (DOL T5, SRC_OR): Inputs carries no OR length; the "
                                  "source is OFF in every style (ARCH §17.2)")
    i = bar.i
    S = ctx.series

    def g(name: str) -> float:
        return float(S[name][i])

    mask = int(g("m12_sessIn"))
    bucket = SB_OTHER
    for sd in s6.SESSIONS:
        if mask >> (sd.sid - 1) & 1:
            bucket = SESS_BUCKET[sd.key]
    slot = g("m12_slotIdx")
    o = M12OutX(slotIdx=None if isna(slot) else int(slot), sessBucket=bucket, inSessMask=mask,
                thinWin=bool(g("m12_thinWin") > 0), template=st.rhoKey, rhoTpl=float(RHO_TPL[st.rhoKey]),
                tdIdx=trading_day_index(bar.time, st.tdTpl), tdTpl=st.tdTpl, sessTpl=st.tpl)
    for sd in s6.SESSIONS:             # SRC order Asia, London, NY AM, NY PM; within a session, by window end
        for slot_ in FIN_SLOTS:
            h = g(f"m12_finH{slot_}_{sd.key}")
            if isna(h):
                continue
            s_, e_ = int(g(f"m12_finS{slot_}_{sd.key}")), int(g(f"m12_finE{slot_}_{sd.key}"))
            x = int(g(f"m12_finX{slot_}_{sd.key}"))
            hb, lb = (None if isna(v) else int(v) for v in (g(f"m12_fin{c}{slot_}_{sd.key}") for c in ("HB", "LB")))
            o.levels.append(SessionLevel(src=SESS_SRC[sd.key], high=h, low=g(f"m12_finL{slot_}_{sd.key}"), startT=s_,
                                         endT=e_, exact=x >= s6.METHOD_LTF, tfSec=(e_ - s_) // 1000, hiBar=hb,
                                         loBar=lb))
            st.counts["levels"] += 1
            st.counts["approx"] += int(x < s6.METHOD_LTF)
    m13 = bo.m13
    if m13 is not None:
        for src, flag, pre, tf in ((SRC_PD, "newD", "pd", "D"), (SRC_PW, "newW", "pw", "W"),
                                   (SRC_PM, "newM", "pm", "M")):
            if not (getattr(m13, flag) and getattr(m13, pre + "Valid")):
                continue
            ft = getattr(m13, pre + "T", None)
            if ft is None or isna(ft):
                continue
            o.levels.append(SessionLevel(src=src, high=float(getattr(m13, pre + "H")),
                                         low=float(getattr(m13, pre + "L")), startT=int(ft), endT=bar.time,
                                         exact=True, tfSec=tf_seconds(tf)))
            st.counts["pdLevels"] += 1
    nb = g("m12_brkN")
    o.brkN = None if isna(nb) else int(nb)
    for m in range(1, MAX_BREAKS + 1):
        k = g(f"m12_brkK{m}")
        if isna(k):
            break
        o.brkK.append(int(k))
        o.brkType.append(BRK_TYPE_NAME[int(g(f"m12_brkT{m}"))])
    return o


# =====================================================================================================================
# M14
# =====================================================================================================================
@dataclass
class M14OutX(M14Out):
    evDecision: int = 0                # worst code of the interval: 2 POOR, 1 MARGINAL, 0 none (ref_s6 event_codes)
    evEntry1: int = 0
    evEntry2: int = 0
    evParsed: int = 0                  # "events: n read, m rejected" (ARCH §11.3; BUILD_PLAN S6)
    evRejected: int = 0
    # ARCH §20.2 R-85 exports (AI-E5, AI-E6)
    evTierB: bool = False              # a tier-B window overlaps the decision or the t + 1 interval (§11.3 rung 5)
    evTierBEntry2: bool = False        # ... the t + 2 interval
    evARestEntry2: bool = False        # the remainder of a tier-A window overlaps the t + 2 interval
    n4Name: str = ""                   # the tier-A window deciding N4 (earliest-starting one on decision / t + 1):
    n4Tier: int = int(EventTier.NONE)  # "FOMC" for A-FOMC, else the event's New York clock time "HH:MM ET"
    n4Min: Optional[int] = None        # signed minutes from e to the decision bar's time_close (+ after the release)
    n4E: Optional[int] = None          # its event time (epoch ms)


@dataclass
class M14State:
    events: List[Tuple[int, int]] = field(default_factory=list)   # (epoch ms, EventTier), sorted by time
    times: List[int] = field(default_factory=list)
    rejected: List[Dict[str, str]] = field(default_factory=list)
    nRead: int = 0
    fired: set = field(default_factory=set)                       # aheadA30: events already announced (AI-E3)


def init_m14(ctx: RunContext) -> M14State:
    """Parse the event list once (ARCH §11.3; BUILD_PLAN S6; R-30) with ref_s6.parse_events."""
    if bool(getattr(ctx.inputs, "refSymbol", False)):
        raise NotImplementedError("M14 reference-symbol readout q_ref (ARCH §3.1 row 14, R8, INT-03): OFF by "
                                  "default; a SUT-R run carries no second symbol's data")
    evs, rep = s6.parse_events(getattr(ctx.inputs, "eventList", "") or "", max_events=EVENT_LIST_MAX)
    items = sorted(((int(e), int(TIER_OF[tier])) for e, tier in evs), key=lambda x: (x[0], -x[1]))
    return M14State(events=items, times=[e for e, _ in items], rejected=list(rep["rejected"]), nRead=len(evs))


def _overlap(a: int, b: int, w0: int, w1: int) -> bool:
    """[a, b) overlaps [w0, w1): a < w1 and b > w0 (MATH F-25)."""
    return a < w1 and b > w0


def _n4_window(st: M14State, a: int, b: int) -> Optional[Tuple[int, int]]:
    """AI-E5: the tier-A (A or A-FOMC) window [e - pre, e + post) overlapping [a, b) that starts earliest (ties: the
    higher tier, then the list order), as (e, tier); None when no tier-A window overlaps."""
    lo = bisect.bisect_left(st.times, a - _MAX_POST)
    hi = bisect.bisect_right(st.times, b + _MAX_PRE)
    best: Optional[Tuple[int, int, int]] = None
    for e, k in st.events[lo:hi]:
        if k not in TIER_A:
            continue
        pre, post = EVENT_WINDOWS_MIN[EventTier(k)]
        w0 = e - pre * MIN
        if _overlap(a, b, w0, e + post * MIN) and (best is None or (w0, -k) < (best[0], -best[2])):
            best = (w0, e, k)
    return None if best is None else (best[1], best[2])


def n4_name(e: int, tier: int) -> str:
    """AI-E5: the N4 event name. The list format (YYYY-MM-DD HH:MM T, R-30) carries no name: an A-FOMC line reads
    "FOMC" (ARCH §12.3's example), any other tier-A line its New York clock time "HH:MM ET"."""
    if int(tier) == int(EventTier.A_FOMC):
        return "FOMC"
    ts = pd.Timestamp(int(e), unit="ms", tz="UTC").tz_convert("America/New_York")
    return f"{ts.hour:02d}:{ts.minute:02d} ET"


def _interval_state(st: M14State, a: int, b: int) -> Tuple[int, bool, bool, bool]:
    """(highest tier of an overlapping window, POOR part overlaps, tier-A remainder overlaps, tier-B overlaps)."""
    lo = bisect.bisect_left(st.times, a - _MAX_POST)
    hi = bisect.bisect_right(st.times, b + _MAX_PRE)
    tier, poor, rem, tb = int(EventTier.NONE), False, False, False
    for e, k in st.events[lo:hi]:
        pre, post = EVENT_WINDOWS_MIN[EventTier(k)]
        w0, w1 = e - pre * MIN, e + post * MIN
        if not _overlap(a, b, w0, w1):
            continue
        tier = max(tier, k)
        if k in TIER_A:
            if _overlap(a, b, w0, e + POOR_UNTIL_MIN * MIN):
                poor = True
            if _overlap(a, b, e + POOR_UNTIL_MIN * MIN, w1):
                rem = True
        else:
            tb = True
    return tier, poor, rem, tb


def _code(poor: bool, tier: int) -> int:
    return s6.EV_POOR if poor else (s6.EV_MARGINAL if tier != int(EventTier.NONE) else s6.EV_NONE)


def step_m14(ctx: RunContext, es: EngineState, bar: BarView, bo: BarOutputs) -> M14OutX:
    """E1 (ARCH §4.2, §11.3): event state of the decision bar, the entry bars t + 1 and t + 2, and (t, t + H]."""
    st = es.m14
    if not isinstance(st, M14State):
        raise TypeError("es.m14 must come from sutr_sessions.init_m14")
    t, tc, dt = bar.time, bar.timeClose, int(ctx.tfMs)
    o = M14OutX(evParsed=st.nRead, evRejected=len(st.rejected))
    if not st.events:
        o.listState = int(EventListState.EMPTY)
        return o
    o.listState = int(EventListState.STALE if st.times[-1] < t else EventListState.OK)
    d = _interval_state(st, t, tc)
    e1 = _interval_state(st, tc, tc + dt)
    e2 = _interval_state(st, tc + dt, tc + 2 * dt)
    o.tierDecision, o.tierEntry1, o.tierEntry2 = d[0], e1[0], e2[0]
    o.evDecision, o.evEntry1, o.evEntry2 = _code(d[1], d[0]), _code(e1[1], e1[0]), _code(e2[1], e2[0])
    o.evPoor = d[1] or e1[1]
    o.evPoorEntry2 = e2[1]
    o.tierARemainder = d[2] or e1[2]
    lo = bisect.bisect_right(st.times, tc)
    o.evInH = lo < len(st.times) and st.times[lo] <= tc + int(ctx.H) * dt
    o.evTierB = d[3] or e1[3]
    o.evTierBEntry2 = e2[3]
    o.evARestEntry2 = e2[2]
    o.evMarginal = o.evTierB or o.tierARemainder or o.evInH
    w = _n4_window(st, t, tc + dt)
    if w is not None:
        o.n4E, o.n4Tier = w
        o.n4Name = n4_name(w[0], w[1])
        o.n4Min = int((tc - w[0]) / MIN)          # toward zero; whole minutes on minute data
    # alert class 13 (R-85, AI-E3): 0 <= e - time_close <= max(30 min, chart TF), once per event
    a0 = bisect.bisect_left(st.times, tc)
    a1 = bisect.bisect_right(st.times, tc + max(EVENT_AHEAD_MIN * MIN, dt))
    for e, k in st.events[a0:a1]:
        if k in TIER_A and (e, k) not in st.fired:
            st.fired.add((e, k))
            o.aheadA30 = True
    return o
