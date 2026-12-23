#!/usr/bin/env python3
"""both_controls.py: the planted faults of DEV-98 on one synthetic scenario whose ATR decays below 1e-7. Each must give FAIL.

  both_controls.py --results DIR --manifest FILE --id S02_flatline_synth [--unguarded DIR] --out FILE
DIR holds apex/<id>.json and p2_apex/<id>.json, or both as .json.gz as the runner packs them (run_stress.mjs with the hooked copy, and with the second probe). --unguarded: the same
two runs of build c48b7274, which divides by an ATR of 0 (ARCH §20.2 R-162 a). Synthetic input only. Exit 0: the unmodified pair has no
FAIL and every control has one.
"""
import argparse
import contextlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parity as M  # noqa: E402


def side_p(d, sid):
    f = [next((p for p in (os.path.join(d, t, sid + x) for x in (".json", ".json.gz")) if os.path.isfile(p)), None) for t in ("apex", "p2_apex")]
    if None in f:
        raise SystemExit(f"no result of {sid} in {d}")
    P = M.load_side(f[0], "SUT-P")
    M.add_probe2(P, M.load_side(f[1], "SUT-P probe 2"))
    return P


def main():
    ap = argparse.ArgumentParser()
    for k in ("--results", "--manifest", "--id", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--unguarded", default=None)
    a = ap.parse_args()
    sc = next(s for s in M.read_json(a.manifest)["scenarios"] if s["id"] == a.id)
    if sc["source"] != "synthetic":
        raise SystemExit("refused: a synthetic scenario only")
    candles = M.load_candles(os.path.join(os.path.dirname(os.path.abspath(a.manifest)), sc["files"]["json"]))
    tmap = M.load_map()
    M._sutr()
    M.r15_setup(M.Side("P", 1, plots={}), M.Side("R", 1, plots={}), None)            # puts tools/ on the path
    import pinets_store as ps
    import sutr_foundation as fnd
    P, R = side_p(a.results, a.id), M.sutr_side(candles, sc)
    raw = M.sutr_side(candles, sc, raw=True)

    @contextlib.contextmanager
    def stored():
        with ps.stored_run(), ps.m09_run():
            yield

    def cmp(P=P, R=R, raw=raw, both=None):
        r = M.compare_runs(P, R, tmap, raw=raw, warmup=513, candles=candles, scenario=sc, both=both, title_check=False, dry=True)
        rows = r["series"] + (r["vp_r7"].get("rows") or [])
        return r, [x["id"] for x in rows if x["verdict"] == M.FAIL]
    base, bad = cmp()
    with ps.engine_run():
        both = M.sutr_side(candles, sc, raw=True)
    out = {"id": a.id, "script_sha256": P.meta.get("script_sha256"), "flat_from": base["both_rerun"]["flat_from"], "tally": base["tally"], "fail": bad,
           "alerts": base["alerts"]["verdict"], "drawings": base["drawings"]["verdict"], "explained_lines": len(M.explained([base])), "controls": {}}

    def edited(rid, change):
        """SUT-P with one value changed on the first bar of row rid that only DEV-98 explains."""
        e = next(e for e in tmap["series"] if e["id"] == rid)
        col, q = P.plots[e["p"]], P.plots.copy()
        rv, bv = R.rec(e["r"]), both.rec(e["r"])
        j = next(j for j in range(max(513, base["both_rerun"]["flat_from"]), R.n) if not M.same(e["kind"], col[j], rv[j]) and M.same(e["kind"], col[j], bv[j]) and M.nv(col[j]) is not None)
        q[e["p"]] = col[:j] + [change(col[j], rv[j])] + col[j + 1:]
        return M.Side(P.label, P.n, plots=q, alerts=P.alerts, drawings=P.drawings, times=P.times, kind=P.kind, meta=P.meta)

    def ran(name, res, only=None):
        r, f = res
        ok = bool(f) if only is None else f == [only]
        out["controls"][name] = {"fails": ok, "rows": len(f), "first": f[:6]}
        print(f"{'FAIL, as it must' if ok else 'NOT CAUGHT':<17} {name}: {len(f)} row(s), {', '.join(f[:6])}", flush=True)
    print(f"unmodified: {M.tally_text(base['tally'])}; FAIL {bad}; {out['explained_lines']} lines listed", flush=True)
    if a.unguarded:
        ran("the script without the test for an ATR of 0 (build c48b7274)", cmp(P=side_p(a.unguarded, a.id)))
    ran("the comparison half alone", cmp(both=raw))
    with stored():
        ran("the storage half alone", cmp(both=M.sutr_side(candles, sc)))
    keep = fnd.S3_PARAMS["atr_len"]
    try:
        fnd.S3_PARAMS["atr_len"] = 13
        ran("ATR 13 for 14 in SUT-R", cmp(R=M.sutr_side(candles, sc), raw=M.sutr_side(candles, sc, raw=True)))
    finally:
        fnd.S3_PARAMS["atr_len"] = keep
    ran("one integer off by 1", cmp(P=edited("nFvg", lambda p, r: p + (1 if p >= r else -1)), both=both), "nFvg")
    ran("one value off by 1.5 times the tolerance", cmp(P=edited("emH", lambda p, r: p + (1 if p >= r else -1) * 1.5e-9 * max(1.0, abs(p))), both=both), "emH")
    v = M.Side(P.label, P.n, plots=P.plots, alerts=P.alerts, drawings=P.drawings, times=P.times, kind=P.kind, meta=dict(P.meta, pinets="0.13.2"))
    ran("another PineTS version", cmp(P=v))
    on, M.Both.on = M.Both.on, lambda self, j: False
    try:
        r = cmp(both=both)
        ran("a limited row before the ATR is below 1e-7", r)
        out["controls"]["a limited row before the ATR is below 1e-7"]["named"] = sum(1 for x in r[0]["series"] if x.get("storage_half_needed"))
    finally:
        M.Both.on = on
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    good = not bad and base["alerts"]["verdict"] != M.FAIL and base["drawings"]["verdict"] != M.FAIL and all(c["fails"] for c in out["controls"].values())
    print("CONTROLS", "OK" if good else "NOT OK")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
