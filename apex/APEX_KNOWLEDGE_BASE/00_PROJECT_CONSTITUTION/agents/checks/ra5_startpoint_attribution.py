#!/usr/bin/env python3
"""RA5 (agent 10, independent audit): R-67 / R-68 / R-94 start-point attribution of the S11 pine on two files no gate
uses (CL 1h and EURUSD 1h), summarised, with three follow-up readings.

Why: RA2/RA2b (ra23_repaint_cl1h.py) measured start-point differences but did not type their causes. RA5 runs the
project's own attribution (apex/APEX_TESTS/phase5/t5/t5_eval.py, the S9-S11 milestone evaluator) on the same kind of
pair. Under ARCH R-103 a pair on a file no gate names is NOT APPLICABLE for R-67's tail and cap, so every verdict here
is descriptive, never a pass or a fail of the build.

The runs (PineTS 0.13.1, node v22.23.5, on byte-identical COPIES in a scratch directory: the build
apex/APEX_ULTIMATE.pine SHA-256 3f8d214d..., the probe apex/APEX_TESTS/phase5/probes/S10_t5_probe.pine SHA-256
ed1edddf...; from apex/validation/pine/), for K in 0 1000 2000 (no --skip when K = 0):

  node run_pinets.mjs --script <copy> --data ../data/CL_1h.csv.gz        --tf 60 --symbol CL     [--skip K] \
       --append <probe copy> --out ra5_CL1h_sK.json
  node run_pinets.mjs --script <copy> --data ../data/EURUSD_1H_1h.csv.gz --tf 60 --symbol EURUSD [--skip K] \
       --append <probe copy> --out ra5_EU1h_sK.json

then, from the repository root, with TGT, SEED and TAIL = fields 7, 10 and 8 of the S11 line of
apex/APEX_TESTS/phase5/gate_steps.conf and RING = the B6 ring string of apex/APEX_TESTS/phase5/behavioural/S10.sh:

  python3 -I apex/APEX_TESTS/phase5/t5/t5_eval.py pair ra5_<F>_s0.json ra5_<F>_sK.json --data <data file> \
       --targets "$TGT" --seed "$SEED" --tail-only "$TAIL" --within 120 --ring "$RING" --ring-from 1013 \
       --json ra5_t5_<F>_sK.json

RA5L (added after the ra5 run logs were found to report "MISSING timeframes ... 30": no lower-timeframe file had been
given, so R7's intrabar request was served empty, a configuration the gates' G4 fails) repeats the pairs with --lower,
as the S6-S11 gates do: on CL 1h with --lower ../data/CL_5m.csv.gz@5, and on ../data/EURUSD_15M_1h.csv.gz with
--lower ../data/EURUSD_15M_15m.csv.gz@15, the runs named ra5L_<F>_sK.json and the evaluator outputs ra5L_t5_<F>_sK.json;
summarise them with --set ra5L.

The evaluator JSONs of both sets are committed next to this script. The six run JSONs (7.5-15.4 MB each) stayed in scratch;
pass their directory with --runs to recompute the follow-up readings:
  (a) DOL bars on opposite sides of the close in the two charts, and DOL differences after the later chart's 513-bar
      warm-up, each with its R-67 cause;
  (b) levels formed after the later start whose price differs between the charts for the same (src, kind, formT);
  (c) the size of PineTS's 10-decimal rounding (PineTS Context.precision, absolute 1e-10) relative to the 1e-9
      relative tolerance of R-68, on the unit ATR14, at the bars R-68 leaves unattributed;
  (d) the alert events of the full runs, split into alert() calls and alertcondition() mirrors, per class.

Run from the repository root:
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ra5_startpoint_attribution.py \
       [--set ra5|ra5L] [--runs DIR]
"""
import csv
import gzip
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
D = ROOT / "apex/validation/data"
# ra5: the runs as first made, without a lower-timeframe file (R7's 30-minute request served empty: the harness log
# says "MISSING timeframes ... 30"); ra5L: the same pairs with R7's intrabars supplied as the gates supply them
# (--lower), on CL 1h (CL_5m@5, which covers 2026-01-20 onward only) and on EURUSD 1h built from 15-minute data
# (EURUSD_15M_1h with EURUSD_15M_15m@15; the EURUSD 1h file of ra5 has no lower-timeframe file in the data lab)
SETS = {"ra5": {"CL1h": D / "CL_1h.csv.gz", "EU1h": D / "EURUSD_1H_1h.csv.gz"},
        "ra5L": {"CL1h": D / "CL_1h.csv.gz", "EU15h": D / "EURUSD_15M_1h.csv.gz"}}
SET = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "ra5"
FILES = SETS[SET]
SKIPS = (1000, 2000)
WARM = 513
TOL = 1e-9
Q = 1e-10  # PineTS 0.13.1 rounds stored numbers to 10 decimals (absolute)


def same(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= TOL * max(1.0, abs(a), abs(b))


def load_ohlc(path):
    with gzip.open(path, "rt") as f:
        rows = list(csv.reader(f))
    idx = {k: i for i, k in enumerate(rows[0])}
    return [(int(r[idx["time"]]), float(r[idx["high"]]), float(r[idx["low"]]), float(r[idx["close"]])) for r in rows[1:]]


def wilder_atr14(bars, start):
    """ta.atr(14) from bar `start` (the chart's first bar): tr(true), SMA seed over 14 bars, then RMA. Unrounded."""
    out, a, trs = {}, None, []
    for i in range(start, len(bars)):
        _, h, l, _ = bars[i]
        tr = h - l if i == start else max(h, bars[i - 1][3]) - min(l, bars[i - 1][3])
        if a is None:
            trs.append(tr)
            if len(trs) == 14:
                a = sum(trs) / 14
                out[i] = a
        else:
            a = (a * 13 + tr) / 14
            out[i] = a
    return out


def section_verdicts():
    print("1. Evaluator verdicts (t5_eval.py pair; descriptive: R-103 NOT APPLICABLE on a file no gate names)")
    for f in FILES:
        for k in SKIPS:
            p = HERE / f"{SET}_t5_{f}_s{k}.json"
            d = json.loads(p.read_text())
            print(f"\n  {f} skip {k}: chart {d['chart']}, later bars {d['n_later']}, within {d['within']}, "
                  f"pair {'PASS' if d['pass'] else 'FAIL'}")
            for name, r in d["plots"].items():
                if r["class"] == "tail-only":
                    continue
                extra = ""
                if r["class"] == "target":
                    extra = f", cap {r['cap_share_pct']}%"
                else:
                    extra = f", n* {r['nstar']}, reasons {r['unattributed_reasons']}"
                print(f"    {name!r} [{r['class']}]: {'PASS' if r['pass'] else 'FAIL'} | n_dis {r['n_dis']}, "
                      f"by_cause {r['by_cause']}, unattributed {r['unattributed']} at {r['unatt_bars'][:12]}"
                      f"{' ...' if len(r['unatt_bars']) > 12 else ''}, unatt_btc {r['unatt_btc']}{extra}")
            tail = [n for n, r in d["plots"].items() if r["class"] == "tail-only"]
            print(f"    tail-only: " + "; ".join(f"{n} {'PASS' if d['plots'][n]['pass'] else 'FAIL'} "
                                                f"(tail {d['plots'][n]['tail_agree_pct']}%)" for n in tail))
            rg = d["ring"]
            print(f"    ring (R-94, b {rg['b']}): {'PASS' if rg['pass'] else 'FAIL'}, failed clauses {rg['failed']}")
            print(f"    hooks: record unit mismatches {d['record_unit_mismatch']}, unit recompute max rel "
                  f"{ {r: round(v['atr14'], 13) for r, v in d['unit_recompute_max_rel'].items()} } (atr14), "
                  f"max nsN {d['max_nsN']}, max rN {d['max_rN']}")


def section_runs(rdir):
    print("\n2. Follow-up readings from the run JSONs in", rdir)
    for f, data in FILES.items():
        bars = load_ohlc(data)
        F = json.loads((rdir / f"{SET}_{f}_s0.json").read_text())
        atr_full = wilder_atr14(bars, 0)
        # (d) the interim (v2) alert layer of the S11 file on the full run: the harness records every alert() call and
        # every alertcondition() event, so the two are split here
        n, cnt = len(F["times"]), {}
        for a in F["alerts"]:
            key = (a["type"], a["message"].split(" ▸")[0].split(" on {{")[0])
            cnt[key] = cnt.get(key, 0) + 1
        calls = sum(v for (t, _), v in cnt.items() if t == "alert")
        print(f"\n  {f} full run: (d) harness alert events {len(F['alerts'])} over {n} bars = {calls} alert() calls "
              f"({100 * calls / n:.1f} per 100 bars) + {len(F['alerts']) - calls} alertcondition() mirrors")
        for (t, m), v in sorted(cnt.items(), key=lambda x: -x[1]):
            if t == "alert":
                print(f"        alert() {m!r}: {v} ({100 * v / n:.1f} per 100 bars)")
        for k in SKIPS:
            L = json.loads((rdir / f"{SET}_{f}_s{k}.json").read_text())
            t5 = json.loads((HERE / f"{SET}_t5_{f}_s{k}.json").read_text())
            s = F["times"].index(L["times"][0])
            assert s == k
            causes = t5["plots"]["DOL Price"]["causes"]
            fp, lp = F["plots"]["DOL Price"], L["plots"]["DOL Price"]
            opp, late, ndiff, lastj = [], [], 0, None
            for j in range(len(L["times"])):
                a, b = fp[s + j], lp[j]
                if same(a, b):
                    continue
                ndiff, lastj = ndiff + 1, j
                c = bars[s + j][3]
                cz = causes.get(str(j), "unattributed").split(":")[0]
                if a is not None and b is not None and (a - c) * (b - c) < 0:
                    opp.append((j, cz))
                if j >= WARM:
                    late.append((j, cz))

            def tally(xs):
                t = {}
                for _, z in xs:
                    t[z] = t.get(z, 0) + 1
                return t
            print(f"\n  {f} skip {k}:")
            print(f"    DOL Price differs on {ndiff} of {len(L['times'])} bars; the last at j = {lastj}")
            print(f"    (a) DOL on opposite sides of the close: {len(opp)} bars {tally(opp)}"
                  + (f", j {opp[0][0]}..{opp[-1][0]}" if opp else ""))
            print(f"        DOL differences at j >= {WARM} (after the later chart's warm-up): {len(late)} bars "
                  f"{tally(late)}" + (f", j {late[0][0]}..{late[-1][0]}" if late else ""))
            for j, z in late[:: max(1, len(late) // 4)][:4] + late[-1:]:
                a, b, c, u = fp[s + j], lp[j], bars[s + j][3], atr_full[s + j]
                print(f"        j {j}: close {c}, full DOL {a} ({(a - c) / u:+.2f} ATR), later DOL {b} "
                      f"({(b - c) / u:+.2f} ATR), cause {z}")

            # (b) the same (src, kind, formT) with different prices, formT at or after the later start
            def triples(R, off):
                P, out = R["plots"], {}
                for tag in ("T", "Tu", "Td", "Cu", "Cd", "Ku", "Kd"):
                    src, ft, px, kd = (P[f"t5 {tag} {x}"] for x in ("src", "formT", "price", "kind"))
                    for i in range(off, len(R["times"])):
                        if src[i] is not None:
                            out.setdefault((int(src[i]), int(kd[i]), int(ft[i])), set()).add(px[i])
                return out
            tf, tl = triples(F, s), triples(L, 0)
            common = [x for x in tl if x in tf and x[2] >= L["times"][0]]
            diff = [(x, sorted(tf[x]), sorted(tl[x])) for x in common if tf[x] != tl[x]]
            print(f"    (b) levels formed after the later start, compared by (src, kind, formT): {len(common)}; "
                  f"price sets differ: {len(diff)} {diff[:3]}")

            # (c) rounding quantum vs tolerance on the unit, at R-68's unattributed bars
            ex_f, ex_l = F["plots"]["t5 atr14"], L["plots"]["t5 atr14"]
            atr_later = wilder_atr14(bars, s)
            units = [ex_l[j] for j in range(len(L["times"])) if ex_l[j]]
            print(f"    (c) ATR14 median {statistics.median(units):.6g}; one 1e-10 quantum = "
                  f"{Q / statistics.median(units):.3g} of it (R-68 tolerance 1e-9 relative)")
            # only the seed-law bars whose target agrees (the target's own disagreements are R-67's, not R-68's)
            pairs = (("DOL Dist ATR [L2]", "DOL Price"), ("Dist ▲ ATR [L2]", "Target ▲ price [L1]"),
                     ("Dist ▼ ATR [L2]", "Target ▼ price [L1]"))
            js = sorted({j for n, tg in pairs for j in t5["plots"][n]["unatt_bars"]
                         if same(F["plots"][tg][s + j], L["plots"][tg][j])})
            rel_ex = [abs(ex_f[s + j] - atr_full[s + j]) / atr_full[s + j] for j in js
                      if ex_f[s + j] is not None and (s + j) in atr_full]
            print(f"        seed-law bars left unattributed while their target agrees: {len(js)}"
                  + (f"; exported-vs-recomputed rel at them: max {max(rel_ex):.3g}, "
                     f"{sum(r > TOL for r in rel_ex)} above 1e-9" if rel_ex else ""))
            for j in js[:3] + js[-1:] if len(js) > 4 else js:
                a, b = ex_f[s + j], ex_l[j]
                if a is None or b is None:
                    continue
                uf, ul = atr_full[s + j], atr_later[s + j]
                print(f"        j {j}: exported atr14 full {a!r} later {b!r}: differ by {round((b - a) / Q)} quanta, "
                      f"rel {abs(b - a) / a:.3g}; unrounded recompute rel {abs(ul - uf) / uf:.3g}; "
                      f"exported vs recomputed rel (full) {abs(a - uf) / uf:.3g}")


def main():
    print(f"set {SET}: " + ", ".join(f"{f} = {p.name}" for f, p in FILES.items()))
    section_verdicts()
    if "--runs" in sys.argv:
        section_runs(Path(sys.argv[sys.argv.index("--runs") + 1]))
    else:
        print("\n2. Follow-up readings: skipped (pass --runs DIR with the six run JSONs)")


if __name__ == "__main__":
    main()
