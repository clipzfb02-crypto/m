"""Smoke run of M21 (sutr_calibration.py) through the SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs E0-E15 on the first 2,000 bars of NQ 1h and ES 5m (and any --data)
with every provider file that exists, so M21 resolves at E2 on the real M01/M12/M09 inputs and issues at E15 from the
real M17 probe candidates (sutr_ranking.py), whose p^disp reads M21's f_shift (edge E-1). Part 2 runs E0-E15 to
completion on stress scenarios that concern M21 (S05 gaps, S19 12 bars, S21 150 bars, S22 data holes, S24 ES roll,
S30 DST fall 1h). On every engine bar it checks:
  E2   every probe due was resolved (the FIFO head after E2 has bar_index - bar0 < H); each resolved probe has
       lag = t - bar0 - H >= 0, status late iff lag > 400 (late first), else HOLE iff a holeBar lies on bars
       bar0+1..bar0+H, else kept with y = the brute-force strict trade-through over those bars (max high > P /
       min low < P); an update (D5) iff >= 1 record was added; after an update the shifts are the OE50 shifts of the
       window sums with the PAV projection (non-increasing); M21State.gate = {1: k4On, 5: k4On} = f_isK4(O1/O5);
       f_shift = the exported oeShift; calN = the window n;
  E15  issueBar iff warm and tau mod S_p = 0; probes only on issue bars, <= 14, one per (side, bucket), the bucket of
       clamp(d), a live state; at most one role-1 probe per side, it is T_sigma and sits in T_sigma's bucket, and
       there is one whenever T_sigma is in [0.25, 6] and has a prior (R-64); frozen pDisp = M17's pDispByKey (same
       shifts); FIFO by bar0; pending <= 14 (ceil(H / S_p) + 1);
  ring every 25 engine bars and at the end: the running sums equal a recompute from the rows (rel 1e-9), G = closed
       rows, rows sorted by block index and <= B_max, M21State.blocks / blockIndex in step with the ring;
  record  k4On and nPending equal M21's state (PERSIST);
  prefix  (part 1) the same run on the first 1,500 bars gives the same M21 outputs on those bars (causality).
Prints operation counts and invariant counters only: no hit counts, no window sums, shifts, deff or gate states, no
pre-registered statistic (VALIDATION_PLAN §3).

Real modules: sutr_calibration.py (M21), sutr_foundation.py (M01, M02), sutr_htf.py (M13), sutr_sessions.py (M12,
M14), sutr_lifecycle.py (M06), sutr_structure.py (M03, M08, M18), sutr_liquidity.py (M04, M05, M07),
sutr_volatility.py (M09, M10, M16), sutr_ranking.py (M17). STAND-INS (fixtures of this script, never SUT-R; M21 reads
none of their outputs): M20 (sutr_forecast) step_m20 -> M20Out(), M22 (sutr_risk) step_m22 -> M22Out(), M23
(sutr_signal) step_m23 -> M23Out(), all inert, so that E12-E14 can run before E15.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_calibration.py [--bars 2000] [--no-stress]
"""
import argparse
import json
import math
import os
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import ref_s12_calib as S12  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_calibration as C  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402

TF_MAP = {"1h": "60", "5m": "5", "15m": "15", "4h": "240"}
STRESS = ("S05_gaps_synth", "S19_short_12_real", "S21_short_150_real", "S22_data_holes_real",
          "S24_roll_ES_midweek_real", "S30_dst_fall_1h_real")
LIVE = {int(s) for s in T.LIVE_TARGET_STATES}
O1, O5 = int(T.Outcome.O1), int(T.Outcome.O5)


#: --plain: every module from its SUT-R provider file (no stand-ins); set by main()
PLAIN = False


def stand_ins():
    """M20 / M22 / M23 inert (labelled STAND-INS above); everything else loads from its provider file. --plain: none."""
    if PLAIN:
        return {}
    ns = types.SimpleNamespace
    return {"sutr_forecast": ns(init_m20=lambda ctx: ns(), step_m20=lambda ctx, es, bar, bo: T.M20Out()),
            "sutr_risk": ns(init_m22=lambda ctx: ns(), step_m22=lambda ctx, es, bar, bo: T.M22Out(),
                            f_crrP=lambda ctx, es, bar, bo, side, S, D: math.nan),
            "sutr_signal": ns(init_m23=lambda ctx: T.M23State(), step_m23=lambda ctx, es, bar, bo: T.M23Out())}


class CheckedEngine(E.Engine):
    """The engine with the M21 invariants checked after every engine bar."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("drain", "lag", "late", "hole", "y", "update", "shift", "gate", "api", "calN",
                                    "issueBar", "nIssue", "dupBucket", "bucket", "state", "role1", "role1Missing",
                                    "pDisp", "fifo", "bound", "ring", "record", "prefix")}
        self.ops = {"issueBars": 0, "probes": 0, "role1Probes": 0, "resolvedKept": 0, "discLate": 0, "discHole": 0,
                    "updates": 0, "audits": 0}
        self.first_bad = []
        self.out = {}                       # bar -> repr of M21's outputs (prefix check)
        self.max_rel = 0.0
        self._last_bar0 = -1

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _audit(self, i):
        au = C.audit_window(self.es.m21)
        self.ops["audits"] += 1
        rel = max(au["accDiff"] / max(1.0, au["accScale"]), au["QDiff"] / max(1.0, au["QScale"]))
        self.max_rel = max(self.max_rel, rel)
        if rel > 1e-9 or not (au["G"] and au["sorted"] and au["size"] and au["synced"] and au["firstLast"]):
            self._bad("ring", i, str(au))

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        r, s = bo.m21r, bo.m21i
        if r is None or s is None:
            return
        ctx, es, i = self.ctx, self.es, bar.i
        st = es.m21
        H = st.H
        hi, lo, hole = ctx.high, ctx.low, ctx.series["holeBar"]
        # ---- E2
        if st.pending and not (i - st.pending[0].bar0 < H or st.pending[0].bar0 == i):
            self._bad("drain", i, f"head bar0 {st.pending[0].bar0}")
        for x in r.records:
            p = x.probe
            lag = i - p.bar0 - H
            if x.lag != lag or lag < 0:
                self._bad("lag", i, f"{x.lag} vs {lag}")
            late = lag > T.PROBE_LATE_MAX
            in_hole = bool(np.any(np.asarray(hole[p.bar0 + 1:p.bar0 + H + 1], dtype=bool)))
            want = C.STATUS_LATE if late else C.STATUS_HOLE if in_hole else C.STATUS_KEPT
            if x.status != want:
                self._bad("late" if late or x.status == C.STATUS_LATE else "hole", i, f"{x.status} vs {want}")
            if x.status == C.STATUS_KEPT:
                self.ops["resolvedKept"] += 1
                w = slice(p.bar0 + 1, p.bar0 + H + 1)
                yb = int(np.nanmax(hi[w]) > p.P) if p.side > 0 else int(np.nanmin(lo[w]) < p.P)
                if x.y != yb:
                    self._bad("y", i, f"{x.y} vs brute {yb}")
            elif x.status == C.STATUS_LATE:
                self.ops["discLate"] += 1
            else:
                self.ops["discHole"] += 1
        if r.updated != (r.nResolved > 0):
            self._bad("update", i, f"updated {r.updated} nResolved {r.nResolved}")
        if r.updated:
            self.ops["updates"] += 1
            nb = st.acc[S12.I_BUCKET:S12.I_BUCKET + 21].reshape(7, 3)
            raw, proj = S12.oe50_shifts(nb[:, 0], nb[:, 1], nb[:, 2])
            if list(proj) != r.oeShift or any(r.oeShift[j] < r.oeShift[j + 1] for j in range(6)):
                self._bad("shift", i, str(r.oeShift))
        if st.gate != {O1: int(st.k4On), O5: int(st.k4On)} or r.k4On != st.k4On:
            self._bad("gate", i, f"{st.gate} {r.k4On}")
        f_shift, f_isK4 = ctx.api("M21", "f_shift"), ctx.api("M21", "f_isK4")
        if (f_isK4(es, O1), f_isK4(es, O5)) != (st.k4On, st.k4On) or \
                [f_shift(es, O5, b) for b in range(1, 8)] != r.oeShift:
            self._bad("api", i, "read API differs from the state")
        if r.calN != int(st.acc[S12.I_N]):
            self._bad("calN", i, f"{r.calN}")
        # ---- E15
        want_issue = bool(bo.m01.warm) and bar.tau % st.S_p == 0
        if s.issueBar != want_issue or (s.nIssued and not s.issueBar):
            self._bad("issueBar", i, f"{s.issueBar} vs {want_issue}")
        if s.issueBar:
            self.ops["issueBars"] += 1
        if s.nIssued > 14 or s.nIssued != len(s.probes):
            self._bad("nIssue", i, str(s.nIssued))
        seen, r1 = set(), {1: [], -1: []}
        m17 = bo.m17
        for p in s.probes:
            self.ops["probes"] += 1
            if (p.side, p.b) in seen:
                self._bad("dupBucket", i, str((p.side, p.b)))
            seen.add((p.side, p.b))
            if T.bucket_of(min(max(p.d, T.BAND_LO), T.BAND_HI)) != p.b:
                self._bad("bucket", i, f"d {p.d} b {p.b}")
            x = m17.probeCands.get((p.side, p.b))
            if x is None or x.key() != p.key or int(x.st) not in LIVE:
                self._bad("state", i, str(p.key))
            if p.role == 1:
                self.ops["role1Probes"] += 1
                r1[p.side].append(p)
            q = m17.pDispByKey.get(p.key)
            if q is None or q != p.pDisp:
                self._bad("pDisp", i, f"{p.pDisp} vs {q}")
            if p.bar0 != i or p.bar0 < self._last_bar0:
                self._bad("fifo", i, str(p.bar0))
            self._last_bar0 = p.bar0
        if s.issueBar:
            for side, Tg in ((1, m17.bestUp), (-1, m17.bestDn)):
                if len(r1[side]) > 1:
                    self._bad("role1", i, f"{len(r1[side])} role-1 probes on side {side}")
                for p in r1[side]:
                    if Tg is None or p.key != Tg.key() or p.b != T.bucket_of(min(max(Tg.dAtr, 0.25), 6.0)):
                        self._bad("role1", i, f"role-1 probe {p.key} is not T_sigma")
                elig = Tg is not None and int(Tg.st) in LIVE and 0.25 <= Tg.dAtr <= 6.0 and Tg.pPrior == Tg.pPrior
                if elig and not r1[side]:
                    self._bad("role1Missing", i, f"T_sigma {Tg.key()} d {Tg.dAtr:.3f} not probed")
        if len(st.pending) > st.pendingMax:
            self._bad("bound", i, f"{len(st.pending)} > {st.pendingMax}")
        if self.engine_bars % 25 == 0:
            self._audit(i)
        self.out[i] = repr((r.nResolved, r.nDiscarded, r.calN, r.calS, r.calV, r.oeShift, r.k4On, r.gateBits,
                            s.issueBar, [(p.side, p.b, p.key, p.pDisp, p.role) for p in s.probes], len(st.pending)))

    def finish(self, result):
        st = self.es.m21
        if st is None:
            return
        n = self.ctx.n
        self._audit(n - 1)
        recs = result["records"]
        eng = np.flatnonzero(np.asarray(recs["engine"], dtype=float) == 1)
        if len(eng):
            last = int(eng[-1])
            if int(recs["k4On"][last]) != int(st.k4On) or int(recs["nPending"][last]) != len(st.pending):
                self._bad("record", last, "k4On / nPending record differs from the state")


def report(name, ctx, eng, dt_, extra=""):
    st = eng.es.m21
    c = st.cnt
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt_:.2f} s through E0-E15; H {st.H}, S_p {st.S_p}, "
          f"W_cal {st.W_cal}, W_blkTau {st.W_blkTau}, B_max {st.B_max}, pending bound {st.pendingMax}, (e') "
          f"{'on' if st.sessApplies else 'off'}{extra}")
    print("  operation counts " + ", ".join(f"{k} {v}" for k, v in eng.ops.items()))
    print(f"  M21 counters: issued {c['issued']}, resolved {c['resolved']}, late {c['discLate']}, HOLE "
          f"{c['discHole']}, blocks created {c['blocksCreated']}, closed {c['blocksClosed']}, evicted window "
          f"{c['evictWin']} / full {c['evictFull']}, out-of-order {c['outOfOrder']}, slope refreshes "
          f"{c['slopeRefresh']}, queue max {c['queueMax']}, queue over bound {c['queueOver']}, na prior "
          f"{c['naPrior']}, pDisp mismatches {c['pDispMismatch']} (unchecked {c['pDispUnchecked']}), candidate "
          f"checks failed {c['candBadState'] + c['candBadBucket'] + c['candRole1Extra'] + c['candRole1NotT']}")
    print(f"  ring audits {eng.ops['audits']}, max relative drift {eng.max_rel:.2e}; ring now {len(st.ring)} blocks")
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def _run(ctx):
    eng = CheckedEngine(ctx, upto="E15")
    t0 = time.time()
    res = eng.run()
    dt_ = time.time() - t0
    eng.finish(res)
    return eng, dt_


def run_real(sym, tf, bars, prefix):
    df = rc.load((sym, tf), bars=bars)
    sc = {"symbol": sym, "tf": TF_MAP[tf]}
    ctx = E.build_context(df, sc, True, None, E.Registry(overrides=stand_ins()))
    eng, dt_ = _run(ctx)
    extra = ""
    if prefix and prefix < ctx.n:
        ctx2 = E.build_context(df.iloc[:prefix].reset_index(drop=True), sc, True, None,
                               E.Registry(overrides=stand_ins()))
        eng2, _ = _run(ctx2)
        diff = [i for i in eng2.out if eng2.out[i] != eng.out.get(i)]
        eng.viol["prefix"] += len(diff)
        if diff:
            eng.first_bad.append(f"prefix run differs first at bar {diff[0]}")
        extra = f"; prefix run {prefix} bars compared on {len(eng2.out)} engine bars"
    return report(f"{sym}_{tf}", ctx, eng, dt_, extra)


def run_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    ctx = E.build_context(bars, sc, True, None, E.Registry(overrides=stand_ins()))
    eng, dt_ = _run(ctx)
    return report(sid, ctx, eng, dt_)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--prefix", type=int, default=1500, help="bars of the causality re-run (0 = off)")
    ap.add_argument("--data", nargs="+", default=["NQ_1h", "ES_5m"])
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="the same checks with every module from its SUT-R provider file (no stand-ins)")
    a = ap.parse_args(argv)
    global PLAIN
    PLAIN = bool(a.plain)
    if PLAIN:
        print("--plain: every module from its SUT-R provider file; the stand-ins named below are NOT used")
    print("real: M21 sutr_calibration.py, M01/M02 sutr_foundation.py, M13 sutr_htf.py, M12/M14 sutr_sessions.py, "
          "M06 sutr_lifecycle.py, M03/M08/M18 sutr_structure.py, M04/M05/M07 sutr_liquidity.py, M09/M10/M16 "
          "sutr_volatility.py, M17 sutr_ranking.py; STAND-INS (inert): M20, M22, M23")
    ok = True
    for name in a.data:
        sym, tf = name.split("_")
        ok &= run_real(sym, tf, a.bars, a.prefix)
    if not a.no_stress:
        for sid in STRESS:
            ok &= run_stress(sid)
    print("ALL INVARIANTS HOLD" if ok else "INVARIANT VIOLATIONS (see above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
