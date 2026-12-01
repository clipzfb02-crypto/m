#!/usr/bin/env python3
"""selftest.py: positive and negative controls for the stress checks.
Runs example_ref (clean control) and planted_ref (planted defects) through run_python_ref.py and check_stress.py on
S01, S47 and the tick-size trio S33-S35, then asserts that every planted defect is detected and that the clean control
passes the same checks (C3 excepted: the toy clean model re-announces targets, which C3 correctly flags)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
def sh(*a):
    subprocess.run([PY, "-I", *a], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
ONLY = "S01,S47,S33,S34,S35"


def summ(tag):
    with open(os.path.join(HERE, "out", "results", tag, "summary.json")) as f:
        return json.load(f)
for tag, mod in (("selftest_clean", "example_ref"), ("selftest_planted", "planted_ref")):
    sh("run_python_ref.py", "--module", mod, "--tag", tag, "--only", ONLY)
    sh("check_stress.py", "--tag", tag, "--contract", "contracts/example_ref.json", "--only", ONLY)
C, Pl = summ("selftest_clean"), summ("selftest_planted")
c, p = C["results"], Pl["results"]
exp = [  # (scenario, check, predicate on the planted result, description)
    ("S01_lowvol_synth", "C2_defined", lambda r: any(k.startswith("a:Draw") for k in r["violations"]), "na in always-defined plot"),
    ("S01_lowvol_synth", "C2_defined", lambda r: any(k.startswith("b:_p atr") for k in r["violations"]), "Inf value"),
    ("S01_lowvol_synth", "C2_defined", lambda r: any(k.startswith("c:Draw") for k in r["violations"]), "out-of-range value"),
    ("S01_lowvol_synth", "C3_alerts", lambda r: r["same_bar_duplicates"] >= 1, "duplicate alert on one bar"),
    ("S01_lowvol_synth", "C3_alerts", lambda r: any(s["alert"] == "alert:storm" for s in r["storm_alerts"]), "alert storm (5 consecutive bars)"),
    ("S01_lowvol_synth", "C4_target_side", lambda r: r["c_touched_still_active"] >= 1, "touched target still active"),
    ("S01_lowvol_synth", "C4_target_side", lambda r: r["d_beyond_50atr"] >= 1, "target 100 ATR from price"),
    ("S01_lowvol_synth", "C4_target_side", lambda r: r["b_wrong_side"] >= 1, "target on the wrong side"),
    ("S01_lowvol_synth", "C5_bounds", lambda r: r["out_of_bounds"] >= 1, "drawing out of bounds"),
    ("S01_lowvol_synth", "C6_repaint", lambda r: r["bars_differing"] >= 1, "lookahead repaint"),
    ("S47_realtime_replay_real", "C7_realtime", lambda r: r["confirmed_events_on_unconfirmed_ticks"] >= 1, "confirmed event on unconfirmed tick"),
    ("S47_realtime_replay_real", "C7_realtime", lambda r: r["parity_mismatches"] >= 1, "live/historical parity break"),
]
ok = True
for sid, chk, pred, desc in exp:
    hit = p[sid][chk]["status"] == "FAIL" and pred(p[sid][chk])
    clean = c[sid][chk]["status"]
    print(f"{'DETECTED' if hit else 'MISSED  '}  {desc:40s} [{sid} {chk}]   clean control: {clean}")
    ok &= hit
hit = Pl["C8_scale"]["status"] == "FAIL"
print(f"{'DETECTED' if hit else 'MISSED  '}  {'scale-dependent alert rule':40s} [trio C8]   clean control: {C['C8_scale']['status']} "
      f"{[(x['pair'][:3] + '/' + x['pair'].split(' vs ')[1][:3], x['alert_jaccard'], x['side_agreement']) for x in C['C8_scale'].get('pairs', [])]}")
ok &= hit and C["C8_scale"]["status"] == "PASS"
for sid, chk in [("S01_lowvol_synth", "C1_run"), ("S01_lowvol_synth", "C2_defined"), ("S01_lowvol_synth", "C4_target_side"), ("S01_lowvol_synth", "C5_bounds"), ("S01_lowvol_synth", "C6_repaint"), ("S47_realtime_replay_real", "C7_realtime")]:
    st = c[sid][chk]["status"]
    print(f"clean control {sid} {chk}: {st}")
    ok &= st == "PASS"
print("SELFTEST", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
