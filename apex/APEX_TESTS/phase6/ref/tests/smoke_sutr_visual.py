"""Smoke run of M25 (sutr_visual.py) through the whole SUT-R engine, bar by bar (preparation only).

Not a unittest and not a statistic. Part 1 runs the full engine (E0-E17 and Phase C) on the first 2,000 bars of NQ 1h
and ES 5m (and any --data) with EVERY provider file (no stand-ins: every module of the assembly exists), then NQ 1h
again under Detailed, the Classic DOL look, and Debug with Blue / Red markers and an unconfirmed last bar. Part 2
runs the full engine to completion on stress scenarios that concern the drawing layer (S05 gaps, S19 12 bars, S22
data holes, S24 ES roll, S30 DST fall 1h). Checks:
  E16 (every engine bar)  pools <= 50 / 50 (ARCH §6.4); every tag owned by an alive marker (AI-V1); markers in
       emission order; a marker exactly on the bar whose plot 2 is nonzero, with the §12.5 text, yloc and side colour
       (VP-R6); a new tag at x = f_x(endBar) with y = T / I / close[endBar] / close of the replacing bar (AI-V2);
       anchor = this bar (AI-V4); target and invalidation lines span x0 .. x0 + H at one price (§13.1); a target line
       at M17's T_sigma whenever the side shows neither a swept level nor a live plan; "no target" iff T_sigma is
       None; right-edge labels at x0 + 15 or x0 + 25 (§13.3); finite y on price-located labels; no "%" outside the
       L-PCT rule and no "Est(" or "PoT" before K4 (VP-H2); live objects within min(400, §16.3 worst case);
  Phase C  V1: path = H + 1 points (x0 + k, C_x0) (§9.1); cone = 2 (H + 1) points, upper >= lower, both at C_x0 for
       k = 0 (§9.2); a repeated V1 call does not rebuild (signature, AI-V6). V2-V3: the installed objects equal the
       display model; the table count equals §13.4's;
  end  the alive marker labels are exactly the last <= 50 bars where plot 2 is nonzero, at x = that bar (VP-R6);
       every exported object carries a known role;
  prefix  (part 1, default inputs) the same run on the first 1,500 bars gives the same M25 state on those bars
       (causality).
Prints operation counts, code-path-reached flags and invariant counters only: no marker or tag count, no hit or
outcome count, no pre-registered statistic (VALIDATION_PLAN §3).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/smoke_sutr_visual.py [--bars 2000] [--no-stress]
"""
import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
STRESS_OUT = os.path.normpath(os.path.join(REF, "..", "..", "..", "validation", "stress", "out"))
for p in (REF, P5, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_visual as V  # noqa: E402

TF_MAP = {"1h": "60", "5m": "5", "15m": "15", "4h": "240"}
STRESS = ("S05_gaps_synth", "S19_short_12_real", "S22_data_holes_real", "S24_roll_ES_midweek_real",
          "S30_dst_fall_1h_real")
VARIANTS = (("Detailed", {"display": "Detailed"}, True), ("Classic", {"look": "Classic DOL look"}, True),
            ("Debug+Blue/Red, unconfirmed last bar", {"display": "Debug", "markerColours": "Blue / Red"}, False))
PLOT_MARK = "APEX marker event −1/0/+1 [L4]"
ROLES = {"labels": {"marker", "tag", "targetLabel", "targetExtraLabel", "invalidationLabel", "status", "pathEnd",
                    "classicLabel"},
         "lines": {"target", "targetExtra", "invalidation", "classicGlow", "classicTether"},
         "boxes": {"classicZone"}, "polylines": {"path", "cone"}}
HIDDEN_OPS = ("markersCreated", "markersDeleted", "tagsCreated", "tagsDeleted", "orphanTags", "sweptSet")
TAG_Y = {int(T.ScenState.TARGET): "T", int(T.ScenState.INVALIDATED): "I", int(T.ScenState.EXPIRED): "endClose",
         int(T.ScenState.REPLACED): "barClose"}


class CheckedEngine(E.Engine):
    """The engine with the M25 invariants checked after E16 of every engine bar and after Phase C."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.viol = {k: 0 for k in ("pool", "tagOwner", "order", "markerBar", "tagGeom", "anchor", "lineGeom",
                                    "targetMatch", "noTarget", "labelX", "labelY", "pct", "k4", "caps", "path",
                                    "cone", "v1Idem", "v2", "tables", "endMarkers", "roles", "prefix")}
        self.reached = {k: False for k in ("marker", "tag", "fifoEviction", "swept", "k4Readout", "collision",
                                           "liveScenario", "invalidatedDisplay", "noTarget", "coneDrawn",
                                           "v1Rebuild", "v23")}
        self.first_bad = []
        self.snap = {}                      # bar -> repr of M25's state (prefix check)
        self._tc = 0

    def _bad(self, k, i, msg):
        self.viol[k] += 1
        if len(self.first_bad) < 8:
            self.first_bad.append(f"bar {i} {k}: {msg}")

    def _engine_bar(self, bar, bo):
        super()._engine_bar(bar, bo)
        ctx, st, i, H = self.ctx, self.es.m25, bar.i, int(self.ctx.H)
        # ---- pools (ARCH §6.4; AI-V1)
        if len(st.markers) > T.CAP["markers"] or len(st.tags) > T.CAP["tags"]:
            self._bad("pool", i, "over cap")
        owned = [m.tag for m in st.markers if m.tag is not None]
        if len(owned) != len(st.tags) or any(not any(t is o for o in owned) for t in st.tags):
            self._bad("tagOwner", i, "a tag without an alive owner")
        eb = [m.emitBar for m in st.markers]
        if any(eb[j] >= eb[j + 1] for j in range(len(eb) - 1)):
            self._bad("order", i, str(eb[-3:]))
        if st.ops["markersDeleted"]:
            self.reached["fifoEviction"] = True
        # ---- the marker of this bar (VP-R6, §12.5)
        me = int(bo.m23.markEvt) if bo.m23 is not None else 0
        if me:
            self.reached["marker"] = True
            m = st.markers[-1] if st.markers else None
            col = V.marker_colour(ctx, me)
            if m is None or m.emitBar != i or m.side != me or m.text != ("▲ BUY" if me > 0 else "▼ SELL") or \
                    m.yloc != ("belowbar" if me > 0 else "abovebar") or m.colour != col:
                self._bad("markerBar", i, "marker record differs from plot 2")
        elif st.markers and st.markers[-1].emitBar == i:
            self._bad("markerBar", i, "marker without plot 2")
        # ---- the tag of a scenario that ended this bar (AI-V2)
        tc = st.ops["tagsCreated"]
        if tc != self._tc:
            self.reached["tag"] = True
            t, sc = st.tags[-1], bo.m23.ended
            want = {"T": sc.T, "I": sc.I, "endClose": float(ctx.close[sc.endBar]),
                    "barClose": float(ctx.close[i])}[TAG_Y[int(sc.state)]]
            if t["x"] != V.f_x(sc.endBar, i) or t["x"] > i or t["y"] != want or t["text"] != V.TAG_TEXT[int(sc.state)]:
                self._bad("tagGeom", i, f"{t['x']} {t['y']} {t['text']}")
        self._tc = tc
        # ---- the display model anchored here
        if st.anchorBar != i:
            self._bad("anchor", i, str(st.anchorBar))
        d, x0 = st.disp, i
        m17 = bo.m17
        k4 = bool(bo.m21r.k4On) if bo.m21r is not None else False
        classic = str(ctx.inputs.look).startswith("Classic")
        live = V._live_scen(self.es)
        if live is not None:
            self.reached["liveScenario"] = True
        if V.path_style(ctx, self.es, st, x0)[3] == "invalidated":
            self.reached["invalidatedDisplay"] = True
        for ln in d["lines"]:
            if ln["role"] in ("target", "targetExtra", "invalidation") and \
                    (ln["x1"] != x0 or ln["x2"] != x0 + H or ln["y1"] != ln["y2"] or not math.isfinite(ln["y1"])):
                self._bad("lineGeom", i, ln["role"])
        if not classic:
            for s, b in ((1, m17.bestUp), (-1, m17.bestDn)):
                tl = [ln for ln in d["lines"] if ln["role"] == "target" and ln["side"] == s]
                lb = [o for o in d["labels"] if o["role"] == "targetLabel" and o["side"] == s]
                if len(lb) != 1 or len(tl) > 1:
                    self._bad("targetMatch", i, f"side {s}: {len(tl)} lines {len(lb)} labels")
                    continue
                state = lb[0]["state"]
                if state == "swept":
                    self.reached["swept"] = True
                elif state == "target" and (b is None or tl[0]["y1"] != float(b.price)):
                    self._bad("targetMatch", i, f"side {s} line {tl[0]['y1'] if tl else None}")
                elif state == "none":
                    self.reached["noTarget"] = True
                    if b is not None or tl:
                        self._bad("noTarget", i, f"side {s}")
                elif state == "live" and (live is None or live.side != s or tl[0]["y1"] != float(live.T)):
                    self._bad("targetMatch", i, f"side {s} live")
        texts = [o["text"] for o in d["labels"]]
        for o in d["labels"]:
            if o["role"] in ("targetLabel", "targetExtraLabel", "invalidationLabel", "status") and \
                    o["x"] not in (x0 + V.LABEL_DX, x0 + V.LABEL_DX + V.COLLIDE_DX):
                self._bad("labelX", i, o["role"])
            if o["x"] == x0 + V.LABEL_DX + V.COLLIDE_DX:
                self.reached["collision"] = True
            if o["yloc"] == "price" and not math.isfinite(o["y"]):
                self._bad("labelY", i, o["role"])
        bad = [s for s in texts if not V.pct_ok(s)]
        if bad:
            self._bad("pct", i, bad[0][:50])
        if any("Est(" in s or "PoT" in s for s in texts):
            self.reached["k4Readout"] = True
            if not k4:
                self._bad("k4", i, "Est( or PoT before K4")
        cnt = {"labels": len(st.markers) + len(st.tags) + len(d["labels"]), "lines": len(d["lines"]),
               "boxes": len(d["boxes"])}
        if any(v > min(V.OBJ_CAP, V.WORST_CASE[k]) for k, v in cnt.items()):
            self._bad("caps", i, str(cnt))
        self.snap[i] = repr((d, [(m.emitBar, m.side, m.key, m.tag and (m.tag["x"], m.tag["y"], m.tag["text"]))
                                 for m in st.markers]))

    def _phase_c(self, bar, bo):
        st = self.es.m25
        r0 = st.ops["v1Rebuilds"]
        super()._phase_c(bar, bo)
        ctx, i, H = self.ctx, bar.i, int(self.ctx.H)
        if bar.isLastConfirmedHistory or (bar.isLast and bar.confirmed):
            if st.ops["v1Rebuilds"] > r0:
                self.reached["v1Rebuild"] = True
            x0 = st.anchorBar
            if x0 is None:
                if st.path is not None:
                    self._bad("path", i, "a path before the first engine bar")
            else:
                C = float(ctx.close[x0])
                if [(p["index"], p["price"]) for p in st.path["points"]] != [(x0 + k, C) for k in range(H + 1)]:
                    self._bad("path", i, "points")
                if st.cone is not None:
                    self.reached["coneDrawn"] = True
                    pts = st.cone["points"]
                    up, dn = pts[:H + 1], pts[H + 1:][::-1]
                    if len(pts) != 2 * (H + 1) or any(u["price"] < q["price"] for u, q in zip(up, dn)) or \
                            up[0]["price"] != C or dn[0]["price"] != C or \
                            [p["index"] for p in up] != list(range(x0, x0 + H + 1)):
                        self._bad("cone", i, "shape")
                r1 = st.ops["v1Rebuilds"]
                V.v1_m25(ctx, self.es, bar, bo)
                if st.ops["v1Rebuilds"] != r1:
                    self._bad("v1Idem", i, "rebuilt with an unchanged signature")
        if bar.isLast:
            self.reached["v23"] = True
            if st.fixed != st.disp:
                self._bad("v2", i, "installed objects differ from the display model")
            if st.tables != V.count_tables(ctx, st):
                self._bad("tables", i, str(st.tables))

    def finish(self, res):
        me = np.asarray(res["plots"][PLOT_MARK], dtype=float)
        bars = [int(j) for j in np.flatnonzero(me != 0)][-T.CAP["markers"]:]
        got = [(o["x"], o["yloc"]) for o in res["drawings"]["labels"] if o["role"] == "marker"]
        want = [(j, "belowbar" if me[j] > 0 else "abovebar") for j in bars]
        if got != want:
            self._bad("endMarkers", self.ctx.n - 1, "alive marker labels differ from plot 2")
        for typ, roles in ROLES.items():
            for o in res["drawings"][typ]:
                if o.get("role") not in roles:
                    self._bad("roles", self.ctx.n - 1, f"{typ} {o.get('role')}")


def report(name, ctx, eng, res, dt_, extra=""):
    st = eng.es.m25
    print(f"{name}: {ctx.n} bars, {eng.engine_bars} engine bars, {dt_:.2f} s, H {ctx.H}, display "
          f"{ctx.inputs.display}, look {ctx.inputs.look}{extra}")
    print("  operation counts " + ", ".join(f"{k} {v}" for k, v in st.ops.items() if k not in HIDDEN_OPS))
    print("  code paths reached " + ", ".join(f"{k} {'yes' if v else 'no'}" for k, v in eng.reached.items()))
    dr = res["drawings"]
    roles = {typ: sorted({o["role"] for o in dr[typ]} - {"marker", "tag"}) for typ in ROLES}
    print(f"  end-of-run objects (markers and tags not counted): lines {len(dr['lines'])}, boxes {len(dr['boxes'])}, "
          f"polylines {len(dr['polylines'])} {roles['polylines']}, other labels "
          f"{sum(1 for o in dr['labels'] if o['role'] not in ('marker', 'tag'))} {roles['labels']}; tables {st.tables}"
          + (f"; cone {st.cone['status']}" if st.cone else "; no cone"))
    print(f"  invariant violations {eng.viol}")
    for s in eng.first_bad:
        print("    " + s)
    return all(v == 0 for v in eng.viol.values())


def _run(ctx):
    eng = CheckedEngine(ctx)
    t0 = time.time()
    res = eng.run()
    dt_ = time.time() - t0
    eng.finish(res)
    return eng, res, dt_


def run_real(sym, tf, bars, prefix, inputs=None, confirmed=True, label=""):
    df = rc.load((sym, tf), bars=bars)
    sc = {"symbol": sym, "tf": TF_MAP[tf]}
    ctx = E.build_context(df, sc, confirmed, inputs, E.Registry())
    eng, res, dt_ = _run(ctx)
    extra = f" [{label}]" if label else ""
    if prefix and prefix < ctx.n:
        ctx2 = E.build_context(df.iloc[:prefix].reset_index(drop=True), sc, True, inputs, E.Registry())
        eng2, _, _ = _run(ctx2)
        diff = [i for i in eng2.snap if eng2.snap[i] != eng.snap.get(i)]
        eng.viol["prefix"] += len(diff)
        if diff:
            eng.first_bad.append(f"prefix run differs first at bar {diff[0]}")
        extra += f"; prefix run {prefix} bars compared on {len(eng2.snap)} engine bars"
    return report(f"{sym}_{tf}", ctx, eng, res, dt_, extra)


def run_stress(sid):
    man = json.load(open(os.path.join(STRESS_OUT, "manifest.json")))
    meta = next(x for x in man["scenarios"] if x["id"] == sid)
    bars = json.load(open(os.path.join(STRESS_OUT, sid + ".json")))
    sc = {"symbol": meta["symbol"], "tf": meta["tf"]}
    for k in ("symbol_info", "lower"):
        if meta.get(k):
            sc[k] = meta[k]
    ctx = E.build_context(bars, sc, True, None, E.Registry())
    eng, res, dt_ = _run(ctx)
    return report(sid, ctx, eng, res, dt_)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bars", type=int, default=2000)
    ap.add_argument("--prefix", type=int, default=1500, help="bars of the causality re-run (0 = off)")
    ap.add_argument("--data", nargs="+", default=["NQ_1h", "ES_5m"])
    ap.add_argument("--no-variants", action="store_true")
    ap.add_argument("--no-stress", action="store_true")
    ap.add_argument("--plain", action="store_true",
                    help="accepted for uniformity with the other smokes: this smoke always runs every provider file")
    a = ap.parse_args(argv)
    print("real: every SUT-R provider file (M01-M26; M11, M15, M19 excluded by the engine); no stand-ins")
    ok = True
    for name in a.data:
        sym, tf = name.split("_")
        ok &= run_real(sym, tf, a.bars, a.prefix)
    if not a.no_variants:
        sym, tf = a.data[0].split("_")
        for label, inp, conf in VARIANTS:
            ok &= run_real(sym, tf, a.bars, 0, inputs=inp, confirmed=conf, label=label)
    if not a.no_stress:
        for sid in STRESS:
            ok &= run_stress(sid)
    print("ALL INVARIANTS HOLD" if ok else "INVARIANT VIOLATIONS (see above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
