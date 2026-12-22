"""hold_proof: ARCH §20.2 R-148's proof of SUT-R's shown-target hold (VALIDATION_PLAN DEV-74 "SUT-R implements").

    $PY -I apex/APEX_TESTS/phase6/ref/tests/hold_proof.py --out DIR [--seeds 1,2,3,4] [--modes BALANCED,FAST]
        [--bars 12000] [--compare tv9|raw] [--controls] [--control-bars 4000] [--r19]

For every seed and mode it runs SUT-R on the synthetic NQ 5m walk of checks/r142_dol_hold_sim.py (tests/test_r67_export
walk, rounded to the 0.25 tick; no market data is read), writes the R-148 / R-150 export as RUN.json (sutr_hold) and
runs phase5/tools/dol_hold_eval.py on it: replay (i) (0 disagreements wanted), causes (every list empty) and the
R-149 rates. The rates are a sanity check beside R-149's published numbers; they are not a validation statistic.
--controls plants one defect at a time in a private copy of sutr_ranking's source (the file is never changed); replay (i)
must FAIL on every one of them, on at least one of the seeds' walks (R-149; the seeds are tried in order). --r19 also counts the superseded R-19 hold on the same runs (r19Side; VP RT-21's
other arm). One process, one run at a time. Exit 0 only when every verdict is as wanted.
"""
import argparse
import gc
import json
import os
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
TOOLS = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "tools"))
for p in (TOOLS, HERE, REF):
    if p not in sys.path:
        sys.path.insert(0, p)

import dol_hold_eval as DHE  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_hold as HX  # noqa: E402

TICK = 0.25
NHOLD = {"BALANCED": 2, "FAST": 1}
#: ARCH §20.2 R-142 / R-149: the SUT-R replay of R-142 (synthetic walks, seeds 1-4, 12,000 bars)
#: (checks/r142_dol_hold_sim.py runs SUT-R in BALANCED only; its FAST row is N_CH = 1 replayed on those BALANCED T+ / T-,
#: so a real FAST run, where T of each side also changes after 1 bar, does not have to equal it)
R149 = {"BALANCED": {"chg100": 14.7, "perbar": 0.699, "weak": 0.094, "abandoned": 0.175, "ping": 0.035, "reached": 0.585,
                     "best": 0.628, "short": 0.054},
        "FAST": {"chg100": 19.4, "perbar": 0.727, "weak": 0.000, "abandoned": 0.225, "ping": 0.089, "reached": 0.543}}

#: planted defects: name -> (what is wrong, [(source text, replacement)]) on sutr_ranking.py; each text occurs once
CONTROLS = {
    "nhold+1": ("N_hold = N_CH + 1", [("n_hold = CHALLENGER_BARS[Mode(ctx.mode)]  ", "n_hold = CHALLENGER_BARS[Mode(ctx.mode)] + 1  ")]),
    "delta0.15": ("Delta_hold 0.15 instead of 0.20", [("HOLD_DELTA = 0.20 ", "HOLD_DELTA = 0.15 ")]),
    "prior-of-T": ("the held target's prior read from T of its side", [
        ("if _cmp(riv.pPrior, \">=\", live.pPrior + HOLD_DELTA, mode):",
         "if _cmp(riv.pPrior, \">=\", (best[side] or live).pPrior + HOLD_DELTA, mode):")]),
    "prior-no-lvr": ("the RESEARCH prior without its lvr term", [
        ("p = S10.f_pPrior(arr, float(lvr) if res else 0.0, res, H,", "p = S10.f_pPrior(arr, 0.0, res, H,")]),
    "hch-reset": ("hCh restarts when the rival's object changes", [
        ("                h_ch = prev.hCh + 1\n",
         "                h_ch = prev.hCh + 1 if _key(prev.rival) == _key(riv) else 1\n")]),
    "no-flag": ("dolHit off", [("            st.dolHit.add(cur_key)\n", "")]),
    "last-unflagged": ("c_sigma = the last unflagged object", [
        ("return next((x for x in ranked if x.key() not in st.dolHit), None)",
         "return next((x for x in reversed(ranked) if x.key() not in st.dolHit), None)")]),
    "equality-hit": ("price equal to P counts as reached", [
        ("return _cmp(hw, \">\", pr, mode) if side > 0 else _cmp(lw, \"<\", pr, mode)",
         "return _cmp(hw, \">=\", pr, mode) if side > 0 else _cmp(lw, \"<=\", pr, mode)")]),
}


def nq_walk(n, seed):
    from test_r67_export import walk
    c = walk(n, tf_ms=300_000, seed=seed)
    for x in c:
        for k in ("open", "high", "low", "close"):
            x[k] = round(x[k] / TICK) * TICK
    return c


def planted(name):
    """A module object made from sutr_ranking.py's source with one planted defect."""
    path = os.path.join(REF, "sutr_ranking.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    for old, new in CONTROLS[name][1]:
        if src.count(old) != 1:
            raise SystemExit(f"control {name}: its anchor occurs {src.count(old)} times in sutr_ranking.py")
        src = src.replace(old, new)
    mod = types.ModuleType("sutr_ranking_" + name.replace("-", "_").replace("+", "_").replace(".", "_"))
    mod.__file__ = path
    sys.modules[mod.__name__] = mod
    exec(compile(src, f"<planted {name}>", "exec"), mod.__dict__)
    return mod


def run(rows, mode, compare="tv9", providers=None, **sc):
    s = dict(symbol="NQ", tf="5", **sc)
    if compare == "raw":
        s.update(E.RAW_COMPARE)
    return E.run(rows, s, inputs={"mode": mode}, providers=providers)


def evaluate(out, rows, mode, path):
    HX.write_run_json(path, out, [r["openTime"] for r in rows], [r["high"] for r in rows], [r["low"] for r in rows],
                      TICK)
    r = DHE.load_h(path)
    rep = DHE.replay(r, NHOLD[mode])
    cz = DHE.causes(r, NHOLD[mode])
    sc = DHE.run_scores(r)
    DHE._NENG.clear()
    return rep, cz, sc


def equal_bars(out, rows):
    """Bars whose high (buy side) or low (sell side) equals the price step 1 tests: what the equality control needs."""
    p1, sd = out["records"]["dolP1"], out["records"]["czSide"]
    return sum(1 for i in range(1, len(rows)) if sd[i - 1] and
               rows[i]["high" if sd[i - 1] > 0 else "low"] == p1[i - 1])


def r19_changes(out):
    """Changes per 100 engine bars of the superseded side hold's shown (side, key) from bar W0 on, on this run's T."""
    r = out["records"]
    prev, n, nb = None, 0, 0
    for i in range(DHE.W0, len(r["engine"])):
        if r["engine"][i] != 1:
            continue
        nb += 1
        s = r["r19Side"][i]
        t = r["r67TUp"][i] if s > 0 else r["r67TDn"][i] if s < 0 else None
        k = None if t is None else (s,) + tuple(t[:3])
        n += k is not None and k != prev
        prev = k
    return 100.0 * n / max(1, nb)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--modes", default="BALANCED,FAST")
    ap.add_argument("--bars", type=int, default=12000)
    ap.add_argument("--compare", default="tv9", choices=["tv9", "raw"])
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--control-bars", type=int, default=4000)
    ap.add_argument("--r19", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    ok = True
    seeds = [int(x) for x in a.seeds.split(",") if x]
    for mode in a.modes.split(","):
        rates, r19 = [], []
        for seed in seeds:
            t0 = time.time()
            rows = nq_walk(a.bars, seed)
            out = run(rows, mode, a.compare)
            path = os.path.join(a.out, f"sutr_{mode}_s{seed}_{a.compare}.json")
            rep, cz, sc = evaluate(out, rows, mode, path)
            good = rep["verdict"] == "PASS" and cz["verdict"] == "PASS"
            ok &= good
            rates.append(sc)
            if a.r19:
                r19.append(r19_changes(out))
            print(f"{mode} seed {seed}: replay (i) {rep['verdict']} on {rep['engine_bars']} engine bars, "
                  f"disagreements {rep['disagreements'] or 0}, changes {rep['changes']}, why {rep['why']}, flagged-T "
                  f"side-bars {rep['flagged_T_bars']}, near ties {rep['near_tie_bars']}; causes {cz['verdict']} "
                  f"{cz['n_fail'] or ''}, class 9 {cz['class9']} raised {cz['class9_fired']} fired; "
                  f"{time.time() - t0:.0f} s", flush=True)
            if rep["verdict"] != "PASS":
                print("   first rows:", rep["rows"][:5])
            del out
            gc.collect()
        print(f"{mode} mean rates over seeds {seeds} (ARCH R-149's replay value):")
        for k in ("chg100", "perbar", "weak", "abandoned", "ping", "reached", "best", "short", "zone_short_share"):
            m = sum(x[k] for x in rates) / len(rates)
            ref = R149[mode].get(k)
            print(f"   {k:<17} {m:8.3f}" + (f"   ({ref:.3f})" if ref is not None else ""))
        if r19:
            print(f"   R-19 side hold on the same T+/T-: {sum(r19) / len(r19):.1f} changes per 100 engine bars", flush=True)
    if a.controls:
        for name, (what, _) in CONTROLS.items():
            det = False
            for seed in seeds:                               # R-149: must FAIL "on at least one synthetic walk"
                rows = nq_walk(a.control_bars, seed)
                out = run(rows, "BALANCED", a.compare, providers={"sutr_ranking": planted(name)})
                path = os.path.join(a.out, f"control_{name}.json")
                rep, cz, _ = evaluate(out, rows, "BALANCED", path)
                os.remove(path)
                det = rep["verdict"] == "FAIL"
                print(f"control {name} ({what}), seed {seed}: replay (i) {rep['verdict']} {rep['disagreements'] or ''}, "
                      f"first bar {rep['first_bad']}, bars where the price equals the shown target "
                      f"{equal_bars(out, rows)}{' -> DETECTED' if det else ''}", flush=True)
                del out
                gc.collect()
                if det:
                    break
            ok &= det
            if not det:
                print(f"control {name}: MISSED on every walk", flush=True)
    print("PROOF", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
