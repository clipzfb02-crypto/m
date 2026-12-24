"""E14: compare the session-3 prefix re-run (out/rerun_prefix/) with the original prefix outputs (out/prefix/).

For every test it compares the overall pass flag, the cuts, the compared signals, and for every cut and signal the
(compared, mismatches, first_mismatch) triple, plus the alert-difference count where present. Writes
out/rerun_prefix/compare.json and prints one line per test. Pure stdlib; run with `python -I compare_rerun.py`.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(HERE, "out", "prefix")
NEW = os.path.join(HERE, "out", "rerun_prefix")
TESTS = ["selftest_nq60", "P2_residual_quantiles", "P3_online_calibration", "P4_regime_hysteresis",
         "P5_signal_alerts", "P5_signal_alerts_fast", "P6_safe_htf", "P6_safe_htf_240_sec", "control_P6_leak"]


def digest_block(r):
    """One prefix or start block: cuts/skips, signals and, per run and signal, the mismatch content."""
    rr = {"mode": r.get("mode"), "cuts": r.get("cuts"), "skips": r.get("skips"), "signals": r.get("signals"),
          "runs": []}
    for run in r.get("runs", []):
        key = {k: run.get(k) for k in ("prefix", "skip", "last_bar_time", "start_time") if k in run}
        key["signals"] = {name: (s.get("compared"), s.get("mismatches"), s.get("first_mismatch"), s.get("agree_pct"),
                                 s.get("converged_after_bar"))
                          for name, s in (run.get("signals") or {}).items()}
        for k in ("alerts_differ", "alert_diff", "alerts"):
            if k in run:
                key[k] = run[k]
        rr["runs"].append(key)
    return rr


def digest(d):
    """Reduce a repaint_test result to the comparable content (no timings, no paths)."""
    out = {"pass": d.get("pass"), "results": []}
    for r in d.get("results", []):
        if r.get("mode") == "self-test":       # self-test: control verdicts plus its own prefix and start blocks
            out["results"].append({"mode": "self-test", "checks": r.get("checks"),
                                   "prefix": digest_block(r.get("prefix") or {}),
                                   "start": digest_block(r.get("start") or {})})
        else:
            out["results"].append(digest_block(r))
    return out


def main():
    report, all_same = {}, True
    for t in TESTS:
        a_path, b_path = os.path.join(ORIG, t + ".json"), os.path.join(NEW, t + ".json")
        if not os.path.exists(b_path):
            report[t] = {"status": "MISSING rerun"}
            all_same = False
            print(f"{t}: MISSING rerun")
            continue
        a, b = json.load(open(a_path)), json.load(open(b_path))
        da, db = digest(a), digest(b)
        extra = {}
        if t == "selftest_nq60":
            # The current harness may ADD self-test controls. Compare on the controls and signals present in the
            # original run, and list what was added (all added controls must be ok for the run to pass anyway).
            sa, sb = da["results"][0], db["results"][0]
            orig_checks = {c["name"] for c in sa["checks"]}
            extra["added_checks"] = [c for c in sb["checks"] if c["name"] not in orig_checks]
            sb["checks"] = [c for c in sb["checks"] if c["name"] in orig_checks]
            for blk in ("prefix", "start"):
                keep = sa[blk]["signals"]
                extra.setdefault("added_signals", sorted(set(sb[blk]["signals"]) - set(keep)))
                sb[blk]["signals"] = [s for s in sb[blk]["signals"] if s in keep]
                for run in sb[blk]["runs"]:
                    run["signals"] = {k: v for k, v in run["signals"].items() if k in keep}
        else:
            # An original run may have been restricted with --signals; compare on its signals and report the rest.
            for ra, rb in zip(da["results"], db["results"]):
                keep = ra["signals"] or []
                added = [s for s in (rb["signals"] or []) if s not in keep]
                if added:
                    extra["added_signals"] = added
                    extra["added_signals_total_mismatches"] = sum(
                        run["signals"][s][1] or 0 for run in rb["runs"] for s in added if s in run["signals"])
                    rb["signals"] = [s for s in rb["signals"] if s in keep]
                    for run in rb["runs"]:
                        run["signals"] = {k: v for k, v in run["signals"].items() if k in keep}
        same = da == db
        all_same &= same
        report[t] = {"identical_content": same, "pass_original": a.get("pass"), "pass_rerun": b.get("pass"),
                     "script_sha256_original": a["meta"].get("script_sha256"),
                     "script_sha256_rerun": b["meta"].get("script_sha256"),
                     "data_sha256_same": a["meta"].get("data_sha256") == b["meta"].get("data_sha256"), **extra}
        note = f" | compared in the re-run only (new harness controls, or signals the original restricted with --signals): {extra}" if extra else ""
        print(f"{t}: pass {a.get('pass')} -> {b.get('pass')} | per-cut/per-signal content identical: {same}{note}")
    report["_all_identical"] = all_same
    json.dump(report, open(os.path.join(NEW, "compare.json"), "w"), indent=1)
    print("ALL IDENTICAL" if all_same else "DIFFERENCES FOUND (see compare.json)")
    return 0 if all_same else 1


if __name__ == "__main__":
    sys.exit(main())
