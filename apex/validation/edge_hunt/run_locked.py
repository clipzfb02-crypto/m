"""The one run on the locked data (PLAN.md sections 2 and 5): L, L*, gate 7 with Holm over k, labels, results/locked.csv.

  EDGE_DATA=<unpacked folder> python run_locked.py              tests from results/QUALIFIED.json, needs split/FROZEN.txt
  python run_locked.py --print-hashes                           the lines for split/FROZEN.txt ("sha256  path under E")
  EDGE_DATA=<made-up folder> python run_locked.py --dry --tests t01,X1 --out <file>     trial on invented prices

Nothing about 2023 or later is printed or written before every test has run and the open part has given the same numbers
as results/open.csv. So a crash shows no result (section 2, point 4). An existing locked.csv is never overwritten.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time

import numpy as np
import pandas as pd

import run_open as ro
from run_open import E, RESULTS, el

FREEZE = os.path.join(E, "split", "FROZEN.txt")
QUALIFIED, OPEN_CSV = os.path.join(RESULTS, "QUALIFIED.json"), os.path.join(RESULTS, "open.csv")
NAS_TESTS = {"t01", "t02", "t04", "t12", "t13", "t15"}       # they read NAS100 (12 and 13 only for the open 15:55 check)
FAR = pd.Timestamp("2100-01-01")


def frozen_files():
    code = [os.path.join("rules_a", f) for f in sorted(os.listdir(os.path.join(E, "rules_a"))) if f.endswith(".py")]
    return ["PLAN.md", "run_open.py", "run_locked.py", "lib/edgelib.py", *code, "results/QUALIFIED.json", "results/open.csv"]


def sha(path):
    with open(os.path.join(E, path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_freeze():
    if not os.path.exists(FREEZE):
        raise SystemExit(f"stop: {FREEZE} is missing. Freeze first (python run_locked.py --print-hashes)")
    with open(FREEZE) as f:
        found = {os.path.relpath(os.path.join(E, m[2]), E): m[1] for m in (re.match(r"\s*([0-9a-f]{64})\s+\*?(\S+)", s) for s in f) if m}
    bad = [p for p in frozen_files() if found.get(p) != sha(p)]
    if bad:
        raise SystemExit(f"stop: not in FROZEN.txt or changed since the freeze: {bad}")


def prepare_data(ids):
    """Checks the folder before any result: every file is there, holds either the full history or only rows from 2023 on,
    and the Nasdaq holes can be filled. The futures end in June 2020; if the folder leaves them out, links to the open files
    are put into a temporary folder. Returns that folder or None. Shows dates only, no prices."""
    d = el.data_dir()
    if el.is_open_dir(d):
        raise SystemExit("stop: EDGE_DATA is the open folder")
    keys = sorted(f[:-8] for f in os.listdir(el.OPEN_DIR) if f.endswith(".parquet"))
    have = {f[:-8] for f in os.listdir(d) if f.endswith(".parquet")}
    missing = [k for k in keys if k not in have]
    if [k for k in missing if not k.startswith("fut_")]:
        raise SystemExit(f"stop: files missing in {d}: {missing}")
    if NAS_TESTS & set(ids) and "NQFUT" not in have:
        raise SystemExit("stop: NQFUT.parquet is missing, the Nasdaq holes of 2023 cannot be filled (data rule 1)")
    for k in keys:
        if k in missing:
            continue
        names = el._schema(k)
        t = "time_local" if "time_local" in names else "time_utc" if "time_utc" in names else "date"
        new = pd.read_parquet(os.path.join(d, k + ".parquet"), columns=[t])[t]
        old = pd.read_parquet(os.path.join(el.OPEN_DIR, k + ".parquet"), columns=[t])[t]
        if len(new) and new.min() < el.LOCK and not (new.min() == old.min() and int((new < el.LOCK).sum()) == len(old)):
            raise SystemExit(f"stop: {k} holds a part of the open rows, neither all nor none")
        print(f"  {k}: rows from 2023 on {int((new >= el.LOCK).sum())}, last {new.max() if len(new) else 'none'}")
    if not missing:
        return None
    tmp = tempfile.mkdtemp(prefix="lock_links_", dir=E)
    for f in os.listdir(d):
        os.symlink(os.path.join(os.path.abspath(d), f), os.path.join(tmp, f))
    for k in missing:
        os.symlink(os.path.join(el.OPEN_DIR, k + ".parquet"), os.path.join(tmp, k + ".parquet"))
    print("  futures files taken from the open folder:", missing)
    os.environ["EDGE_DATA"] = tmp
    return tmp


def check_path(tid, a, b):
    """The locked run must continue the same position path: a = run to 2022-12-31, b = run to the end. Only the cost of a
    change that the short run could not know yet may be new, on the last open days (closing cost is booked on the last day held)."""
    q = b.daily[b.daily.index <= el.OPEN_END]
    if not q.index.equals(a.daily.index) or np.abs(q["gross"].to_numpy() - a.daily["gross"].to_numpy()).max() > 1e-12:
        raise RuntimeError(f"{tid}: the open part of the path is not the same with the locked files")
    diff = q["cost_base"].to_numpy() - a.daily["cost_base"].to_numpy()
    if np.abs(diff[:-5]).max() > 1e-12:
        raise RuntimeError(f"{tid}: costs of the open part differ before the last week")
    across = 0
    if b.trades is not None:
        t = b.trades
        across = int(((t["entry_time"] < el.LOCK) & (t["exit_time"].fillna(FAR) >= el.LOCK)).sum())
    else:
        first = b.daily[b.daily.index >= el.LOCK]
        across = int(el._held(first)[0]) if len(first) else 0
    return {"positions_open_across_lock": across, "cost_on_last_open_days_bp": 1e4 * float(diff[-5:].sum())}


def check_open_part(row, ref):
    """The gates 1 to 6 of this run must be those of results/open.csv."""
    for c in [c for c in ref.index if c.startswith("gate_")]:
        if str(ref[c]) != "nan" and str(row.get(c, "n/a")) != str(ref[c]):
            raise RuntimeError(f"{row['id']}: {c} differs from open.csv")
    for c, tol in (("raw_p", 2e-4), ("open_alpha", 1e-9), ("D_net_mean_day", 1e-9), ("C_net_mean_day", 1e-9)):
        if abs(row[c] - ref[c]) > tol:
            raise RuntimeError(f"{row['id']}: {c} differs from open.csv")
    if not bool(ref["to_lock"]):
        print(f"  {row['id']} did not qualify on open data")


def true_vwap():
    """Test 1 with the volume-weighted average price on NQ futures, information only."""
    t = ro.get_rule("t01")
    r = t.true_vwap_report()
    if r is None:
        return {}
    out = {}
    for q, p in (("L", t.META["L"]), ("Lstar", (t.META["Lstar_from"], t.META["L"][1]))):
        n = el.numbers(r, t.META, p, el._alpha(r, t.META, p, el.N_BOOT))
        out.update({f"true_vwap_{q}_{k}": ro._plain(n.get(k)) for k in
                    ("first", "last", "trades", "net_per_trade_bp", "annual_return", "alpha_annual", "ir_alpha", "t", "p")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", help="comma list; default: results/QUALIFIED.json")
    ap.add_argument("--out", default=os.path.join(RESULTS, "locked.csv"))
    ap.add_argument("--dry", action="store_true", help="invented prices: no freeze check, --out must be another file")
    ap.add_argument("--print-hashes", action="store_true")
    a = ap.parse_args()
    if a.print_hashes:
        print("\n".join(f"{sha(p)}  {p}" for p in frozen_files()))
        return
    with open(QUALIFIED) as f:
        listed = json.load(f)
    ids = a.tests.split(",") if a.tests else listed["qualified"]
    if not ids:
        raise SystemExit("no test qualified: the lock stays closed")
    real = os.path.realpath(a.out) == os.path.realpath(os.path.join(RESULTS, "locked.csv"))
    if a.dry == real:
        raise SystemExit("stop: a dry run needs --out, the real run writes results/locked.csv")
    if not a.dry:
        if set(ids) != set(listed["qualified"]):
            raise SystemExit("stop: the tests are not those of QUALIFIED.json, which was written before the lock was opened")
        check_freeze()
    if os.path.exists(a.out):
        raise SystemExit(f"stop: {a.out} exists. The lock is opened once")
    print("data folder", el.data_dir())
    tmp = prepare_data(ids)
    try:
        run(ids, a, listed)
    finally:
        if tmp:
            shutil.rmtree(tmp)                      # holds links only


def run(ids, a, listed):
    ref = pd.read_csv(OPEN_CSV, low_memory=False).set_index("id")
    evs, rules, extra = [], {}, {}
    for t in ids:
        t0 = time.time()
        ro.clear_cache()
        rules[t] = rule = ro.get_rule(t)
        open_base, base = rule.run(end=el.OPEN_END), rule.run()
        if base.daily.index.max() < el.LOCK:
            raise RuntimeError(f"{t}: no day after 2022 in the data")
        extra[t] = check_path(t, open_base, base)
        ev = el.evaluate(rule, base=base, open_base=open_base)
        if t in ref.index:
            check_open_part({**ro.flatten(ev, rule.META["regressors"]), "id": t}, ref.loc[t])
        evs.append(ev)
        print(f"  {t} ran, {time.time() - t0:.0f}s", flush=True)
    if "t01" in ids:
        ro.clear_cache()
        extra["t01"].update(true_vwap())
    el.apply_lock(evs)
    k = evs[0]["k"]
    if not a.dry and k != listed["k"]:
        raise RuntimeError(f"k is {k} here and {listed['k']} in QUALIFIED.json")

    rows = {}
    for ev in evs:
        t, M = ev["id"], rules[ev["id"]].META
        rows[t] = {"family": M["family"], "status": "OPENED", **ro.flatten(ev, M["regressors"]), **extra[t]}
        if t in ref.index:
            rows[t].update({c: ref.loc[t, c] for c in ("neighbours_text", "isolated_peak")})
    for t in ro.ALL23:
        if t not in rows:
            rows[t] = {"id": t, "name": ref.loc[t, "name"], "family": ref.loc[t, "family"], "status": "DROPPED" if t in el.DROPPED else "NOT OPENED",
                       "label": "FAIL", "to_lock": False, "raw_p": ref.loc[t, "raw_p"], "failed_gates": ref.loc[t, "failed_gates"]}
    d = pd.DataFrame([rows[t] for t in sorted(rows)])
    first = ["id", "name", "family", "status", "label", "ceiling", "isolated_peak", "k", "raw_p", "p_lstar_raw", "p_lstar_adj", "failed_gates"]
    d = d[[c for c in first if c in d] + [c for c in d if c not in first]]
    d.to_csv(a.out, index=False)
    if a.dry:
        print("DRY RUN on invented prices: the numbers mean nothing")
    o = d[d.status == "OPENED"]
    print(f"k = {k}")
    print(o[[c for c in ("id", "name", "family", "label", "isolated_peak", "raw_p", "L_net_per_trade_bp", "L_alpha_annual", "Lstar_first", "Lstar_last",
                         "Lstar_trades", "Lstar_alpha_annual", "Lstar_t", "p_lstar_raw", "p_lstar_adj", "failed_gates") if c in o]].round(5).to_string(index=False))
    good = o[o.label.isin(["PROVEN", "REPLICATED"])]
    print(f"PROVEN or REPLICATED: {list(good.id)}; passes in one family count as one edge: {good.family.nunique()} ({sorted(set(good.family))})")
    print("written:", a.out)


if __name__ == "__main__":
    main()
