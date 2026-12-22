#!/usr/bin/env python3
"""rt.py: the Phase 6 research-test runner (readiness gap G10; VALIDATION_PLAN §3.6 RT rows, DEV-11, DEV-67,
DEV-68, DEV-70, DEV-73, DEV-74).

    python -I rt.py --series PATH,SYMBOL,TF[,DS] [--series ...] [--manifest FILE.json] [--data-lab]
                    [--dumps SUTR_RUN[,DS] ...]
                    [--fresh SYMBOL/TF=DATE[:reason]] [--only RT-1,RT-13,...] [--step N] [--out FILE.json]
                    [--dry-run]

Every row of §3.6 is in the report: the rows rt builds (RT-1..RT-7, RT-12..RT-15) run on the series given; RT-21 and
RT-22 run on the SUT-R runs given with --dumps (run_plain.py --dump files or --stream-dir directories); the others
carry their plan status (DEFERRED, NOT RUN offline, covered by §4, or NOT BUILT here with the reason).

Data touch (VP §2.2, DATA_TOUCH.md): a path inside apex/validation/data/ is refused (exit 4) unless --data-lab is
given, and --dry-run never reads a file at all (it runs the plumbing on synthetic random walks). A SUT-R run inside that
folder is always refused (vpd.load_run). Research rows are non-blocking: rt never reports FAIL to the runner.

Exit codes (runner plug-in contract, runner/suite.json): 0 = every RT-1..RT-7 row ran (family "RT-1..7" PASS in
the sense "complete"); 3 = NOT RUN (no input, a dry run, or some RT-1..7 row could not run); 2 = usage error;
4 = data-lab path refused; 5 = an RT-1..7 row raised (family "ERROR"; the runner reads any other code as ERROR).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import platform
import re
import sys
import time
import traceback
from typing import Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import rtcore as R  # noqa: E402
import rt_cal  # noqa: E402
import rt_clock  # noqa: E402
import rt_dol  # noqa: E402
import rt_liq  # noqa: E402
import rt_struct  # noqa: E402
import rt_sweep  # noqa: E402
import rt_vol  # noqa: E402

RT_VERSION = "1.1.1"
VP_PATH = os.path.join(R.ROOT, "apex", "APEX_KNOWLEDGE_BASE", "33_VALIDATION", "VALIDATION_PLAN.md")
PREREG = os.path.join(R.P6, "prereg.sha256")
FAMILY = "RT-1..7"
EXIT_PASS, EXIT_USAGE, EXIT_NOT_RUN, EXIT_REFUSED, EXIT_ERROR = 0, 2, 3, 4, 5
DRY_LABEL = "DRY RUN, not a Phase 6 result"

# id -> (callable or None, plan text, status when not built here)
BUILT = {
    "RT-1": (lambda ss, a: rt_vol.rt1(ss)),
    "RT-2": (lambda ss, a: rt_liq.rt2(ss, step=a.step)),
    "RT-3": (lambda ss, a: rt_liq.rt3(ss, step=a.step)),
    "RT-4": (lambda ss, a: rt_liq.rt4(ss, step=a.step)),
    "RT-5": (lambda ss, a: rt_cal.rt5(ss)),
    "RT-6": (lambda ss, a: rt_struct.rt6(ss)),
    "RT-7": (lambda ss, a: rt_clock.rt7(ss, step=a.step)),
    "RT-12": (lambda ss, a: rt_liq.rt12(ss)),
    "RT-13": (lambda ss, a: rt_liq.rt13(ss, step=a.step)),
    "RT-14": (lambda ss, a: rt_liq.rt14(ss, step=a.step)),
    "RT-15": (lambda ss, a: rt_sweep.rt15(ss, step=a.step)),
}
# rows that read SUT-R runs (--dumps) instead of OHLC series; report only, never part of the family
BUILT_DUMPS = {
    "RT-21": (lambda ds, a: rt_dol.rt21(ds)),
    "RT-22": (lambda ds, a: rt_dol.rt22(ds)),
}
NOT_HERE = {
    "RT-8": ("E3 R10.2 #2 CME 1h lvr weight", "DEFERRED",
             "VP §3.6: needs CME 1h after 2026-04-15 (no data offline). Outside G10 (RT-1..7)."),
    "RT-9": ("V-F11b fresh HTF read on the closing bar", "NOT RUN",
             "VP §3.6 (DEV-39): NOT RUN offline; user Bar Replay."),
    "RT-10": ("E13 the 60 red-team tests", "COVERED BY §4",
              "VP §3.6: §4 (blocking); not an rt row."),
    "RT-11": ("atlas 11 R10 CME descriptive statistics on repaired files (DEV-12)", "NOT BUILT",
              "report only, no hypothesis test; produced by experiments/E1_forecast_paths/e1_r10_clean.py on D1 "
              "and D2, not by rt (outside G10)."),
    "RT-16": ("FM-X01 bars vs clock on thin roots (DEV-68, V-13)", "NOT BUILT",
              "outside G10 (its gap note names V-3, V-11, V-14 only)."),
    "RT-17": ("FM-X02 first-bar FVG share on cash-index charts (DEV-68)", "NOT RUN",
              "VP §3.6: no cash-index data offline."),
    "RT-18": ("FM-X03 pool at a limit price (DEV-68)", "NOT RUN",
              "VP §3.6: no limit day offline; a TradingView replay by the user."),
    "RT-19": ("VX-08-5 breakout volume on a time hold-out (DEV-68, CR-1)", "NOT BUILT",
              "volume row of CR-1, outside G10."),
    "RT-20": ("VX-08-4b VWAP band coverage on ES (DEV-68, CR-1)", "NOT BUILT",
              "volume row of CR-1, outside G10."),
}
ORDER = ["RT-%d" % i for i in range(1, 23)]


# ---------------------------------------------------------------------------------------------------------------------
def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def vp_head_sha() -> dict:
    try:
        with open(VP_PATH, "rb") as f:
            head = b"".join(f.readlines()[:482])
        h = hashlib.sha256(head).hexdigest()
        pre = open(PREREG).read().split()[0] if os.path.isfile(PREREG) else None
        return {"vp_head482_sha256": h, "prereg": pre, "frozen_head_matches": (h == pre) if pre else None}
    except OSError as e:
        return {"vp_head482_sha256": None, "error": str(e)}


def header(argv: List[str], series: List[R.Series], dry: bool, dumps: Optional[list] = None) -> dict:
    import scipy
    scripts = sorted(f for f in os.listdir(HERE) if f.endswith(".py"))
    return {"utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "command": " ".join(["rt.py"] + argv), "mode": DRY_LABEL if dry else "full",
            "versions": {"rt": RT_VERSION, "rtcore": R.RTCORE_VERSION, "python": platform.python_version(),
                         "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__},
            "scripts_sha256": {f: _sha256(os.path.join(HERE, f)) for f in scripts},
            "vp": vp_head_sha(), "series": [s.describe() for s in series],
            "sutr_runs": [{**d.id(), "ds": d.ds, "path": d.run.path,
                           "first": R._iso(int(d.run.time[0])) if d.run.n else None,
                           "last": R._iso(int(d.run.time[-1])) if d.run.n else None} for d in (dumps or [])]}


# ---------------------------------------------------------------------------------------------------------------------
def parse_series_arg(v: str) -> dict:
    parts = [p.strip() for p in v.split(",")]
    if len(parts) < 3:
        raise ValueError(f"--series wants PATH,SYMBOL,TF[,DS]: {v!r}")
    return {"path": parts[0], "symbol": parts[1], "tf": parts[2], "ds": parts[3] if len(parts) > 3 else ""}


def parse_fresh_arg(v: str) -> tuple:
    """SYMBOL/TF=DATE[:reason] -> (symbol, tf label, ms, reason)."""
    if "=" not in v or "/" not in v.split("=", 1)[0]:
        raise ValueError(f"--fresh wants SYMBOL/TF=DATE[:reason]: {v!r}")
    key, rest = v.split("=", 1)
    sym, tf = key.split("/", 1)
    m = re.match(r"^(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?Z?)?|\d+)(?::(.*))?$", rest.strip())
    if not m:
        raise ValueError(f"--fresh: cannot read the date in {v!r}")
    date, reason = m.group(1), m.group(2) or ""
    return sym, R.tf_label(tf), R.parse_time_ms(date), reason or "marked FRESH by the caller (DATA_TOUCH class)"


def synthetic_series() -> List[R.Series]:
    """Three seeded random walks for the dry run (no file is read). The ES series carries a synthetic fresh
    window so the fresh-only rows exercise their code."""
    out = []
    for sym, tf, n, seed, fresh in (("ES", "5m", 6000, 1, 4000), ("YM", "1h", 4000, 2, None),
                                    ("CL", "15m", 5000, 3, None)):
        rng = np.random.default_rng(seed)
        t = R.parse_time_ms("2026-06-01") + np.arange(n, dtype=np.int64) * R.tf_minutes(tf) * 60_000
        vol = np.exp(0.3 * np.sin(np.arange(n) / 50))
        c = 100 + np.cumsum(rng.normal(0, 0.1, n) * vol)
        o = np.r_[c[0], c[:-1]]
        h = np.maximum(o, c) + np.abs(rng.normal(0, 0.05, n)) * vol
        l = np.minimum(o, c) - np.abs(rng.normal(0, 0.05, n)) * vol
        s = R.Series(sym, tf, t, o, h, l, c, ds="SYNTHETIC")
        if fresh is not None:
            s.fresh_from, s.fresh_reason = int(t[fresh]), "synthetic fresh window (dry run)"
        out.append(s)
    return out


def mark_fresh(s: R.Series, ms: int, reason: str) -> None:
    """A caller-marked FRESH window (DATA_TOUCH class). D11 bars (DEV-70: open time >= 2026-12-17 00:00 UTC) are
    FRESH by declaration, so a mark that starts later never un-freshens them: the window starts at the earlier of
    the two."""
    if s.n and s.time[-1] >= R.D11_CUT_MS and R.D11_CUT_MS < ms:
        s.fresh_from = R.D11_CUT_MS
        s.fresh_reason = f"D11 (DEV-70) from 2026-12-17 00:00 UTC; caller's later mark {R._iso(ms)}: {reason}"
        return
    s.fresh_from, s.fresh_reason = ms, reason


def load_dump_specs(args) -> List[tuple]:
    """(path, DS) of every SUT-R run: --dumps, $APEX_RT_DUMPS (os.pathsep between entries) and the manifest's
    "dumps": [{"path", "ds"}]."""
    out = []
    env = os.environ.get("APEX_RT_DUMPS") or ""
    for v in list(args.dumps or []) + [x for x in env.split(os.pathsep) if x]:
        path, _, ds = v.rpartition(",") if re.search(r",[A-Za-z0-9_-]*$", v) else (v, "", "")
        out.append((path.strip(), ds.strip()))
    man = args.manifest or os.environ.get("APEX_RT_MANIFEST")
    if man:
        with open(man) as f:
            m = json.load(f)
        base = os.path.dirname(os.path.abspath(man))
        for e in m.get("dumps", []):
            out.append((e["path"] if os.path.isabs(e["path"]) else os.path.join(base, e["path"]), e.get("ds", "")))
    return out


def load_specs(args) -> List[dict]:
    specs = [parse_series_arg(v) for v in (args.series or [])]
    man = args.manifest or os.environ.get("APEX_RT_MANIFEST")
    if man:
        with open(man) as f:
            m = json.load(f)
        base = os.path.dirname(os.path.abspath(man))
        for e in m.get("series", []):
            e = dict(e)
            if not os.path.isabs(e["path"]):
                e["path"] = os.path.join(base, e["path"])
            specs.append(e)
    return specs


def run(args, argv: List[str]) -> int:
    only = [x.strip() for x in args.only.split(",")] if args.only else None
    if only:
        bad = [x for x in only if x not in ORDER]
        if bad:
            print(f"rt: unknown row(s) {bad}", file=sys.stderr)
            return EXIT_USAGE
    try:
        specs = [] if args.dry_run else load_specs(args)
        dspecs = [] if args.dry_run else load_dump_specs(args)
        fresh = [parse_fresh_arg(v) for v in (args.fresh or [])]
    except (ValueError, OSError, KeyError) as e:
        print(f"rt: {e}", file=sys.stderr)
        return EXIT_USAGE
    series: List[R.Series] = []
    if args.dry_run:
        series = synthetic_series()
        dumps = [rt_dol.DolRun(rt_dol.toy_run(seed=k), "SYNTHETIC") for k in (1, 2)]
        rt_dol.VPDM._unique_names([d.run for d in dumps])
    else:
        for sp in specs:
            try:
                s = R.read_ohlc(sp["path"], sp["symbol"], sp["tf"], sp.get("ds", ""), allow_data_lab=args.data_lab)
            except R.DataTouchError as e:
                print(f"rt: {e}", file=sys.stderr)
                return EXIT_REFUSED
            if sp.get("fresh_from"):
                mark_fresh(s, R.parse_time_ms(sp["fresh_from"]),
                           sp.get("fresh_reason", "marked FRESH in the manifest (DATA_TOUCH class)"))
            series.append(s)
        for sym, tf, ms, reason in fresh:
            hit = [s for s in series if s.symbol == sym and R.tf_label(s.tf) == tf]
            if not hit:
                print(f"rt: --fresh names {sym}/{tf}, which is not among the series", file=sys.stderr)
                return EXIT_USAGE
            for s in hit:
                mark_fresh(s, ms, reason)
        try:
            for p, _ in dspecs:
                R.guard_path(p, False)                               # dumps never live in the data lab
            dumps = [rt_dol.DolRun(rt_dol.VPDM.load_run(p), ds).slim() for p, ds in dspecs]
        except R.DataTouchError as e:
            print(f"rt: {e}", file=sys.stderr)
            return EXIT_REFUSED
        except (rt_dol.VPDM.InputError, OSError, ValueError, KeyError) as e:
            print(f"rt: --dumps: {e}", file=sys.stderr)
            return EXIT_USAGE
        rt_dol.VPDM._unique_names([d.run for d in dumps])
    rep = {"header": header(argv, series, args.dry_run, dumps), "rows": {}}
    for rid in ORDER:
        if only and rid not in only:
            rep["rows"][rid] = {"id": rid, "status": "SKIPPED (--only)"}
            continue
        if rid in BUILT or rid in BUILT_DUMPS:
            fn, given = (BUILT[rid], series) if rid in BUILT else (BUILT_DUMPS[rid], dumps)
            if not given:
                rep["rows"][rid] = {"id": rid, "status": "NOT RUN", "reason": "no series given" if rid in BUILT else
                                    "no SUT-R run given (--dumps, $APEX_RT_DUMPS or the manifest's \"dumps\")"}
                continue
            t0 = time.time()
            try:
                res = fn(given, args)
            except Exception as e:                                   # a row error never hides the others
                res = {"id": rid, "status": "ERROR", "reason": f"{type(e).__name__}: {e}",
                       "traceback": traceback.format_exc()}
            res["seconds"] = round(time.time() - t0, 2)
            rep["rows"][rid] = res
        else:
            title, st, why = NOT_HERE[rid]
            rep["rows"][rid] = {"id": rid, "title": title, "status": st, "reason": why}
    req = ["RT-%d" % i for i in range(1, 8)]
    complete = all(rep["rows"][r].get("status") == "RUN" for r in req)
    errored = [r for r in req if rep["rows"][r].get("status") == "ERROR"]
    fam = "PASS" if (complete and not args.dry_run and series) else "NOT RUN"
    if errored:                      # a crash is an ERROR for the runner, never a silent NOT RUN
        fam = "ERROR"
    rep["families"] = {FAMILY: fam}
    rep["family_note"] = ("research rows are non-blocking (VP §3.6); 'PASS' means every RT-1..RT-7 row ran, not that "
                          "any hypothesis passed; the per-row decisions are in rows.*.decision")
    if errored:
        rep["family_note"] += "; ERROR in " + ", ".join(errored)
    if args.dry_run:
        rep["families"] = {FAMILY: "ERROR" if errored else "NOT RUN"}
        rep["family_note"] = DRY_LABEL + ("; ERROR in " + ", ".join(errored) if errored else "")
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(R.clean(rep), f, indent=1, default=str)
        with open(os.path.splitext(args.out)[0] + ".md", "w") as f:
            f.write(markdown(rep))
    print(summary(rep))
    if errored:
        return EXIT_ERROR
    return EXIT_PASS if fam == "PASS" else EXIT_NOT_RUN


def _short(x, n: int = 220) -> str:
    s = json.dumps(R.clean(x), default=str)
    return s if len(s) <= n else s[: n - 3] + "..."


def summary(rep: dict) -> str:
    L = [f"rt {RT_VERSION} [{rep['header']['mode']}] series={len(rep['header']['series'])} "
         f"VP head matches prereg: {rep['header']['vp'].get('frozen_head_matches')}"]
    for rid in ORDER:
        r = rep["rows"][rid]
        L.append(f"  {rid:6s} {r.get('status', '?'):16s} {r.get('reason', '')}")
    L.append(f"  families: {rep['families']}")
    return "\n".join(L)


def markdown(rep: dict) -> str:
    h = rep["header"]
    L = [f"# rt report ({h['mode']})", "", f"- UTC: {h['utc']}", f"- command: `{h['command']}`",
         f"- versions: {_short(h['versions'], 400)}",
         f"- VP head 482 lines SHA-256 `{h['vp'].get('vp_head482_sha256')}` "
         f"(matches prereg: {h['vp'].get('frozen_head_matches')})", "", "## Series", "",
         "| series | bars | first | last | fresh from | sha256 |", "|---|---|---|---|---|---|"]
    for s in h["series"]:
        L.append(f"| {s['symbol']} {s['tf']} {s['ds']} | {s['bars']} | {s['first']} | {s['last']} | "
                 f"{s['fresh_from'] or '—'} | `{(s['sha256'] or '—')[:12]}` |")
    if h["sutr_runs"]:
        L += ["", "## SUT-R runs (RT-21, RT-22)", "", "| run | ds | tf | H | mode | bars | first | last | sha256 |",
              "|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {s['run']} | {s['ds'] or '—'} | {s['tf']} | {s['H']} | {s['mode']} | {s['bars']} | {s['first']} | "
              f"{s['last']} | `{(s['sha256'] or '—')[:12]}` |" for s in h["sutr_runs"]]
    L += ["", "## Rows (VP §3.6)", "", "| row | status | reason | decision |", "|---|---|---|---|"]
    for rid in ORDER:
        r = rep["rows"][rid]
        L.append(f"| {rid} | {r.get('status')} | {r.get('reason', '')} | {_short(r.get('decision', ''))} |"
                 .replace("\n", " "))
    L += rt_dol.markdown(rep["rows"])
    L += ["", f"Families: `{json.dumps(rep['families'])}`. {rep['family_note']}", "",
          "Script SHA-256:", ""]
    L += [f"- `{k}` `{v}`" for k, v in h["scripts_sha256"].items()]
    return "\n".join(L) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(prog="rt.py", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--series", action="append", help="PATH,SYMBOL,TF[,DS] (repeatable)")
    ap.add_argument("--manifest", help='JSON {"series": [{"path","symbol","tf","ds","fresh_from","fresh_reason"}]}; '
                                       "also read from $APEX_RT_MANIFEST")
    ap.add_argument("--dumps", action="append", help="SUT-R run for RT-21/RT-22: PATH[,DS], a run_plain.py --dump file "
                                                     "or --stream-dir directory (repeatable); also $APEX_RT_DUMPS")
    ap.add_argument("--data-lab", action="store_true", help="allow paths inside apex/validation/data (Phase 6 run)")
    ap.add_argument("--fresh", action="append", help="SYMBOL/TF=DATE[:reason] marks a FRESH window (repeatable)")
    ap.add_argument("--only", help="comma list of rows, e.g. RT-1,RT-13")
    ap.add_argument("--step", type=int, default=5, help="sample stride in bars for pool samples (default 5)")
    ap.add_argument("--out", help="report JSON (a .md twin is written next to it)")
    ap.add_argument("--dry-run", action="store_true", help="synthetic plumbing only; reads no file")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return EXIT_USAGE if e.code else EXIT_PASS
    if args.step < 1:
        print("rt: --step must be >= 1", file=sys.stderr)
        return EXIT_USAGE
    return run(args, argv)


if __name__ == "__main__":
    sys.exit(main())
