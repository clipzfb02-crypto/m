"""Smoke run of M12 and M14 (sutr_sessions.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs E0-E10 on the first 2,000 bars of NQ 1h, ES 5m and BTC 1h, so that
the real M04 (sutr_liquidity.py) inserts the M12 levels and the real M17 (sutr_ranking.py) reads tdIdx (RC_FRESH);
part 2 runs E0-E1 to completion on the stress scenarios that concern sessions, breaks and events (S07 1m spike,
S13 thin holiday, S19 12 bars, S22 data holes, S24 ES roll, S28/S29 GC/CL overnight, S30/S31/S32 DST, S37 FX,
S38 BTC, S39 weekly and S40 daily BTC). On every engine bar it checks:
  levels   high >= low, startT < endT, a session level final on the FIRST engine bar with time_close >= E (ARCH §15
           rule 6), tfSec = window length, PD/PW/PM only on M13's new-period bar with startT = pdT/pwT/pmT;
  M12      bucket consistent with sessIn; slotIdx in range or None (R-28); brkK sorted, 0 <= k <= H - 1 (R-66),
           len(brkK) = min(brkN, 3); tdIdx present and non-decreasing; tdTpl = the template's TD rule;
  M14      tiers in 0..3; evPoor => a tier-A window on the decision or t + 1 interval; evPoorEntry2 => one on t + 2;
           the list state only moves OK -> STALE; aheadA30 at most once per tier-A event.
The event list is a STAND-IN input (a synthetic weekly list: Tue 10:00 B, Wed 14:00 A-FOMC, Fri 08:30 A, New York
time, inside each window); it is not a calendar. Prints operation counts and invariant counters only.

Real modules: sutr_sessions.py (M12, M14), sutr_htf.py (M13), sutr_foundation.py (M01, M02), sutr_lifecycle.py (M06),
sutr_liquidity.py (M04, M05, M07), sutr_ranking.py (M17). STAND-INS (part 1 only, from tests/smoke_ranking.py and
tests/smoke_liquidity.py; fixtures, not SUT-R): M03 from ref_s5_structure, M08/M09/M10/M16 default outputs, M21
inert with f_shift = 0. Part 2 needs no stand-in.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_sessions.py [--bars 2000] [--no-stress]
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import smoke_liquidity as SL  # noqa: E402
import smoke_ranking as SR  # noqa: E402  (its stand-ins; importing it runs nothing)
import sutr_engine as E  # noqa: E402
import sutr_sessions as SS  # noqa: E402
import sutr_types as T  # noqa: E402

REAL = ("sutr_foundation", "sutr_htf", "sutr_sessions")
STRESS = ("S07_spike_real_1m", "S13_thin_holiday_real", "S19_short_12_real", "S22_data_holes_real",
          "S24_roll_ES_midweek_real", "S28_overnight_GC_real", "S29_overnight_CL_real", "S30_dst_fall_1h_real",
          "S31_dst_us_spring_1m_real", "S32_dst_spring_5m_real", "S37_fx_synth", "S38_btc_1h_real",
          "S39_tf_weekly_btc", "S40_tf_daily_btc")
NY = ZoneInfo("America/New_York")
SESS = (T.SRC_ASIA, T.SRC_LDN, T.SRC_NYAM, T.SRC_NYPM)
PER = {T.SRC_PD: ("newD", "pdT"), T.SRC_PW: ("newW", "pwT"), T.SRC_PM: ("newM", "pmT")}
SRC_NAME = {T.SRC_ASIA: "asia", T.SRC_LDN: "london", T.SRC_NYAM: "nyam", T.SRC_NYPM: "nypm", T.SRC_PD: "pd",
            T.SRC_PW: "pw", T.SRC_PM: "pm"}


def week_events(t0, t1):
    """STAND-IN event list inside [t0, t1] (New York time): Tue 10:00 B, Wed 14:00 A-FOMC, Fri 08:30 A."""
    lines = []
    d = dt.datetime.fromtimestamp(t0 / 1000, NY).date()
    end = dt.datetime.fromtimestamp(t1 / 1000, NY).date()
    while d <= end:
        line = {1: f"{d} 10:00 B", 2: f"{d} 14:00 A-FOMC", 4: f"{d} 08:30 A"}.get(d.weekday())
        if line:
            lines.append(line)
        d += dt.timedelta(days=1)
    return "\n".join(lines)


#: --plain: every module from its SUT-R provider file (no stand-ins); set by main()
PLAIN = False


def overrides(symbol):
    if PLAIN:
        return {}
    mods = SR.stand_ins(symbol, {})
    for k in REAL:
        if os.path.isfile(os.path.join(REF, k + ".py")):
            mods.pop(k, None)
    return mods


class CheckedEngine(E.Engine):
    """The engine with the M12/M14 invariants checked after every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("lvlShape", "lvlNotFirst", "lvlLate", "perLevel", "bucket", "slot", "brk",
                                    "tdIdx", "tier", "poor", "listState", "ahead")}
        self.tot = {k: 0 for k in ("engineBars", "multiLevelBars", "brkBars", "brkK0Bars", "thinBars", "inSessBars",
                                   "evPoorBars", "evPoorE2Bars", "evMarginalBars", "evInHBars", "aheadA30",
                                   "staleBars", "m17Bars")}
        self.lv = {}
        self.prev_tc = None
        self.prev_td = None
        self.prev_ls = None
        self.first_bad = []

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        o, m14, i, ctx = bo.m12, bo.m14, bar.i, self.ctx
        if o is None:
            return
        tot = self.tot
        tot["engineBars"] += 1
        tc = bar.time + ctx.tfMs                       # ref_s6's time_close (AI-M4)
        srcs = [lv.src for lv in o.levels]
        tot["multiLevelBars"] += int(len(srcs) != len(set(srcs)))
        for lv in o.levels:
            key = (SRC_NAME.get(lv.src, str(lv.src)), "exact" if lv.exact else "approx")
            self.lv[key] = self.lv.get(key, 0) + 1
            if not (lv.high >= lv.low and lv.startT < lv.endT):
                self._bad("lvlShape", i, str(lv))
            if lv.src in SESS:
                if lv.tfSec != (lv.endT - lv.startT) // 1000:
                    self._bad("lvlShape", i, "tfSec")
                if tc < lv.endT:
                    self._bad("lvlLate", i, f"{tc} < {lv.endT}")
                if self.prev_tc is not None and self.prev_tc >= lv.endT:
                    self._bad("lvlNotFirst", i, f"prev time_close {self.prev_tc} >= {lv.endT}")
            elif lv.src in PER:
                flag, tk = PER[lv.src]
                m13 = bo.m13
                if m13 is None or not getattr(m13, flag) or getattr(m13, tk) != lv.startT or lv.endT != bar.time:
                    self._bad("perLevel", i, str(lv))
        if (o.inSessMask == 0) != (o.sessBucket == T.SB_OTHER):
            self._bad("bucket", i, f"{o.inSessMask} {o.sessBucket}")
        tot["inSessBars"] += int(o.inSessMask != 0)
        tot["thinBars"] += int(o.thinWin)
        es12 = self.es.m12
        if o.slotIdx is not None and not (0 <= o.slotIdx < (24 if ctx.tfSec == 3600 else 48)):
            self._bad("slot", i, str(o.slotIdx))
        if (o.slotIdx is None) != (es12.tpl is None or ctx.tfSec > 3600):
            self._bad("slot", i, "None mismatch")
        if o.brkN is not None:
            ok = (len(o.brkK) == min(o.brkN, SS.MAX_BREAKS) and o.brkK == sorted(o.brkK)
                  and all(0 <= k <= ctx.H - 1 for k in o.brkK) and len(o.brkType) == len(o.brkK)
                  and set(o.brkType) <= set(SS.BRK_TYPE_NAME.values()))
            if not ok:
                self._bad("brk", i, f"{o.brkN} {o.brkK} {o.brkType}")
            tot["brkBars"] += int(o.brkN > 0)
            tot["brkK0Bars"] += int(bool(o.brkK) and o.brkK[0] == 0)
        if o.tdIdx is None or o.tdTpl != es12.tdTpl or (self.prev_td is not None and o.tdIdx < self.prev_td):
            self._bad("tdIdx", i, f"{o.tdIdx} {self.prev_td}")
        self.prev_td, self.prev_tc = o.tdIdx, tc
        if m14 is not None:
            tiers = (m14.tierDecision, m14.tierEntry1, m14.tierEntry2)
            if not all(0 <= x <= 3 for x in tiers):
                self._bad("tier", i, str(tiers))
            if (m14.evPoor and max(tiers[:2]) < 2) or (m14.evPoorEntry2 and tiers[2] < 2) or (
                    m14.tierARemainder and max(tiers[:2]) < 2):
                self._bad("poor", i, str(tiers))
            if self.prev_ls == int(T.EventListState.STALE) and m14.listState != self.prev_ls:
                self._bad("listState", i, str(m14.listState))
            self.prev_ls = m14.listState
            for k, f in (("evPoorBars", "evPoor"), ("evPoorE2Bars", "evPoorEntry2"), ("evMarginalBars", "evMarginal"),
                         ("evInHBars", "evInH"), ("aheadA30", "aheadA30")):
                tot[k] += int(getattr(m14, f))
            tot["staleBars"] += int(m14.listState == int(T.EventListState.STALE))
        if bo.m17 is not None:
            tot["m17Bars"] += 1

    def finish(self):
        st = self.es.m14
        n_a = sum(1 for _, k in st.events if k in SS.TIER_A)
        if self.tot["aheadA30"] > n_a:
            self._bad("ahead", -1, f"{self.tot['aheadA30']} > {n_a}")


def report(name, ctx, eng, dt_, upto):
    eng.finish()
    st12, st14 = eng.es.m12, eng.es.m14
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt_:.2f} s through E0-{upto}; template "
          f"{st12.tpl} (rho key {st12.rhoKey}); H {ctx.H}; events read {st14.nRead}, rejected {len(st14.rejected)}")
    print("  operation counts " + ", ".join(f"{k} {v}" for k, v in eng.tot.items()))
    print("  levels delivered " + (", ".join(f"{a}/{b} {v}" for (a, b), v in sorted(eng.lv.items())) or "none"))
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def run_real(sym, tf, bars):
    df = rc.load((sym, tf), bars=bars)
    t = df["time"].to_numpy()
    inputs = {"eventList": week_events(int(t[0]), int(t[-1]))}
    ctx = E.build_context(df, {"symbol": sym, "tf": SL.TF_MAP[tf]}, True, inputs, E.Registry(overrides=overrides(sym)))
    eng = CheckedEngine(ctx, upto="E10")
    t0 = time.time()
    eng.run()
    return report(f"{sym}_{tf}", ctx, eng, time.time() - t0, "E10")


def run_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    t = [int(b["openTime"]) for b in bars]
    ctx = E.build_context(bars, sc, True, {"eventList": week_events(t[0], t[-1])}, E.Registry())
    eng = CheckedEngine(ctx, upto="E1")
    t0 = time.time()
    eng.run()
    return report(sid, ctx, eng, time.time() - t0, "E1")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="the same checks with every module from its SUT-R provider file (no stand-ins)")
    a = ap.parse_args(argv)
    global PLAIN
    PLAIN = bool(a.plain)
    if PLAIN:
        print("--plain: every module from its SUT-R provider file; the stand-ins named below are NOT used")
    print("real: M12/M14 sutr_sessions.py, M13 sutr_htf.py, M01/M02 sutr_foundation.py, M06 sutr_lifecycle.py, "
          "M04/M05/M07 sutr_liquidity.py, M17 sutr_ranking.py; stand-ins (part 1): M03 ref_s5_structure, "
          "M08/M09/M10/M16 defaults, M21 inert (f_shift = 0); event list: STAND-IN weekly list")
    ok = True
    for sym, tf in (("NQ", "1h"), ("ES", "5m"), ("BTC", "1h")):
        ok &= run_real(sym, tf, a.bars)
    if not a.no_stress:
        for sid in STRESS:
            ok &= run_stress(sid)
    print("no pre-registered statistic is computed or printed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
