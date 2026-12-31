"""Open data run (PLAN.md section 8, step 4): every ready rule of rules_a once through edgelib.evaluate().

  python run_open.py eval t01 t02 ...    evaluate these tests (default: all 17), one file per test in results/open_parts
  python run_open.py report              results/open.csv, OPEN.md, QUALIFIED.json from the 17 parts
A test that already has a part is not run again. Seeds are fixed (edgelib.SEED), so a rerun gives the same numbers.
run_locked.py imports flatten() and get_rule() from here, so this file belongs to the freeze.
"""
import importlib
import json
import os
import pickle
import sys
import time

E = os.path.dirname(os.path.abspath(__file__))
for _p in ("lib", "rules_a"):
    if os.path.join(E, _p) not in sys.path:
        sys.path.insert(0, os.path.join(E, _p))
import numpy as np
import pandas as pd

import edgelib as el

RESULTS = os.path.join(E, "results")
PARTS = os.path.join(RESULTS, "open_parts")
IDS = list(el.TESTS)
DROPPED_NAMES = {"t05": ("3F-NQ-AM", "T"), "t06": ("3F-ES-2LEG", "T"), "t16": ("VIX-ES", "W"), "t21": ("CRY-XS", "K"),
                 "t22": ("CRY-FUND", "K"), "t23": ("CRY-CARRY", "K")}
ALL23 = sorted(IDS + el.DROPPED)


def get_rule(tid):
    if tid in ("X1", "X2"):                        # the two controls, for the dry run of run_locked.py
        import controls
        return getattr(controls, tid)()
    return importlib.import_module(tid)


def clear_cache():
    """Frees the price tables of the test before; the calendar stays."""
    for k in [k for k in el._CACHE if k != "cal"]:
        del el._CACHE[k]


def _plain(v):
    return v.item() if isinstance(v, np.generic) else v


def flatten(ev, regressors):
    """One flat row: every gate and every report number in a column of its own."""
    r = {k: ev.get(k) for k in ("id", "name", "label", "ceiling", "to_lock", "raw_p", "p_lstar_raw", "p_lstar_adj", "k", "lstar_empty",
                                "placebo_share_below", "not_testable", "n_boot", "n_placebo")}
    r["failed_gates"] = ";".join(ev["failed_gates"])
    if ev.get("placebo_quantiles"):
        r.update(zip(("placebo_alpha_q05", "placebo_alpha_q50", "placebo_alpha_q95"), ev["placebo_quantiles"]))
    r.update({f"gate_{n}": ("n/a" if v is None else bool(v)) for n, v in ev["gates"].items()})
    r.update({f"variant_alpha_day_{n}": v for n, v in ev["variant_alpha"].items()})
    for per, num in ev["numbers"].items():
        for n, v in num.items():
            if isinstance(v, dict):
                r.update({f"{per}_{n}_{a}": b for a, b in v.items()})
            elif isinstance(v, tuple):
                r.update({f"{per}_{n}_low": v[0], f"{per}_{n}_high": v[1]})
            elif isinstance(v, list):
                r.update({f"{per}_{n}_{a}": b for a, b in zip(regressors, v)})
            else:
                r[f"{per}_{n}"] = v
    return {k: _plain(v) for k, v in r.items()}


# ------------------------------------------------------------------ report only: costs at the tick size of the time
def _level(key, column="close", factor=1.0):
    return el.load(key, ["date", column], end=el.OPEN_END).set_index("date")[column] * factor


def old_tick(tid, res, M):
    """Section 3: the net result with one tick a side at the price of its own year (information only). ES level = SPY x 10,
    NQ level = QQQ x 41 or the index itself, ZN = the contract price (after June 2020 the last one). Financing and rolls stay."""
    per = {"open": el._segments(M["D"]) + el._segments(M["C"]), "D": M["D"], "C": M["C"]}
    if tid in ("t01", "t02", "t04", "t15"):
        lv, mk = None, "NQ"
    elif tid in ("t08", "t09", "t11", "t14", "t17", "t07"):
        lv, mk = _level("etf_SPY", factor=10.0), "ES"
    elif tid in ("t12", "t13"):
        lv, mk = _level("etf_QQQ", factor=41.0), "NQ"
    elif tid == "t10":
        lv, mk = _level("fut_ZN"), "ZN"
    else:
        return {"oldtick_note": "n/a: the plan's tick table covers NQ, ES and ZN only"}
    at = lambda s, d: s.reindex(d.normalize(), method="ffill").to_numpy(float)
    base = 1e4 * el.rt_cost(mk)
    if res.trades is not None:
        t = res.trades
        rt = el.old_tick_rt_bp(mk, t.entry_px if lv is None else at(lv, pd.DatetimeIndex(t.entry_time)))
        when, extra = pd.DatetimeIndex(t.entry_time), (rt - base) * t["size"].to_numpy(float)
    else:
        w = res.weights["SPY"]
        turn = w.diff().fillna(w).abs().to_numpy() / 2
        rt = el.old_tick_rt_bp("ES", at(lv, w.index))
        rz = el.old_tick_rt_bp("ZN", at(_level("fut_ZN"), w.index))
        when, extra = w.index, turn * (rt - base + rz - 1e4 * el.rt_cost("ZN"))
    out = {}
    for q, p in per.items():
        m, d = el.period_mask(when, p), res.daily[el.period_mask(res.daily.index, p)]
        tot = 1e4 * el.net(d).sum() - np.nansum(np.asarray(extra)[m])
        out[f"oldtick_{q}_mean_round_trip_bp"] = float(np.nanmean(np.asarray(rt)[m]))
        out[f"oldtick_{q}_net_return_year"] = float(tot / 1e4 / len(d) * M["ppy"])
    return out


# ------------------------------------------------------------------ one test
def run_test(tid):
    rule = get_rule(tid)
    M = rule.META
    op = el._segments(M["D"]) + el._segments(M["C"])
    base = rule.run(end=el.OPEN_END)
    ev = el.evaluate(rule, base=base)
    row = {"family": M["family"], "market": M["market"], "status": "RUN", **flatten(ev, M["regressors"])}
    # stress run and variants in the units of the report (gates 5 use only the sign)
    year = M["ppy"] if M["type"] == "A" else row["open_trades"] / (row["open_days"] / M["ppy"])
    row["open_stress_annual_return"] = row["open_stress_mean_day"] * M["ppy"]
    if M["type"] == "A":
        d = base.daily[el.period_mask(base.daily.index, op)]
        X = d[[f"x_{r}" for r in M["regressors"]]].to_numpy(float)
        row["open_stress_alpha_annual"] = el.alpha_A(el.net(d, True), X, n_boot=0)["alpha"] * year
    else:
        row["open_stress_alpha_annual"] = el.alpha_E(base.events[el.period_mask(base.events["date"], op)],
                                                     base.controls[el.period_mask(base.controls["date"], op)], 0, stress=True)["alpha"] * year
    for v, a in ev["variant_alpha"].items():
        row[f"variant_alpha_annual_{v}"] = a * year
    row.update(old_tick(tid, base, M))
    nb = el.neighbour_share(rule)
    row.update(neighbours_positive=nb["positive"], neighbours_of=nb["of"], isolated_peak=nb["isolated_peak"], neighbours_text=nb["text"])
    row["neighbours_alpha_annual"] = json.dumps({k: round(v * year, 5) for k, v in nb["alphas"].items()})
    sec = {}
    for name, P in rule.SECONDARY.items():
        r = rule.run(P=P, end=el.OPEN_END)
        per = ("1997-09-10", "2002-07-29") if name == "fut_1997_2002" else op      # test 7: reported on its own years
        n = el.numbers(r, M, per, el._alpha(r, M, per, el.N_BOOT))
        sec[name] = {k: _plain(n.get(k)) for k in ("first", "last", "trades", "net_per_trade_bp", "annual_return", "alpha_annual", "ir_alpha", "t", "p")}
    row["secondary"] = json.dumps(sec)
    return row


def evaluate_all(ids):
    if not el.is_open_dir():
        raise SystemExit("run_open.py reads the open folder only: unset EDGE_DATA")
    os.makedirs(PARTS, exist_ok=True)
    for t in ids:
        path = os.path.join(PARTS, t + ".pkl")
        if os.path.exists(path):
            print(t, "has a part already", flush=True)
            continue
        t0 = time.time()
        clear_cache()
        row = run_test(t)
        with open(path, "wb") as f:
            pickle.dump(row, f)
        print(t, f"done {time.time() - t0:.0f}s", flush=True)


# ------------------------------------------------------------------ report
def table():
    rows = []
    for t in ALL23:
        path = os.path.join(PARTS, t + ".pkl")
        if t in el.DROPPED:
            rows.append(dict(id=t, name=DROPPED_NAMES[t][0], family=DROPPED_NAMES[t][1], status="DROPPED", label="DROPPED", to_lock=False, raw_p=1.0))
        elif os.path.exists(path):
            with open(path, "rb") as f:
                rows.append(pickle.load(f))
        else:
            rows.append(dict(id=t, name=el.TESTS[t]["name"], family=el.TESTS[t]["family"], status="NOT RUN", label="NOT RUN", to_lock=False, raw_p=1.0))
    d = pd.DataFrame(rows)
    first = ["id", "name", "family", "market", "status", "label", "ceiling", "to_lock", "raw_p", "failed_gates"]
    return d[first + [c for c in d if c not in first]]


GATE_TEXT = {"1_net_mean_D": "net mean not above zero in D", "1_net_mean_C": "net mean not above zero in C", "2_alpha_D": "alpha not above zero in D",
             "2_alpha_C": "alpha not above zero in C", "2_exposure_matched_D": "exposure-matched difference not above zero in D",
             "2_exposure_matched_C": "exposure-matched difference not above zero in C", "3_p_open_below_0.00135": "p not below 0.00135",
             "4_placebo_above_95pct": "does not beat 95% of the placebo runs", "5_stress_net_mean": "net mean not above zero at stress cost",
             "5_next_open_alpha": "alpha not above zero with the fill at the next open", "5_1555_alpha": "alpha not above zero in the 15:55 check",
             "5_1555_at_least_half_of_1559": "15:55 alpha below half of the 15:59 alpha", "6_enough_trades": "too few trades"}


def reason(r):
    if r["status"] == "DROPPED":
        return "Dropped before the run (change log), p = 1."
    if r["status"] == "NOT RUN":
        return "NOT RUN. Counts as p = 1."
    bad = [g for g in str(r["failed_gates"]).split(";") if g]
    stop = [GATE_TEXT[g] for g in bad if g[0] != "3"]
    if r["raw_p"] >= el.P_RAW:
        stop.append(f"raw p {r['raw_p']:.3f}, not below 0.05")
    if stop:
        return "Stops: " + "; ".join(stop) + "."
    if bad:
        return (f"Goes to the lock, but fails gate 3 (p {r['raw_p']:.4f}, needs below 0.00135), so CANDIDATE is the most it can still earn.")
    return f"Goes to the lock with gates 1 to 6 met. Best label possible: {r['ceiling']}."


def report():
    d = table()
    d.to_csv(os.path.join(RESULTS, "open.csv"), index=False)
    q = [t for t in d.id[d.to_lock.astype(bool)]]
    k = sum(el.TESTS[t]["ceiling"] != "CANDIDATE" for t in q)
    with open(os.path.join(RESULTS, "QUALIFIED.json"), "w") as f:
        json.dump({"qualified": q, "k": k, "k_tests": [t for t in q if el.TESTS[t]["ceiling"] != "CANDIDATE"],
                   "raw_p": {t: float(d.raw_p[d.id == t].iloc[0]) for t in q},
                   "gate_3_met": [t for t in q if bool(d.loc[d.id == t, "gate_3_p_open_below_0.00135"].iloc[0])],
                   "rule": "PLAN.md section 5: gates 1, 2, 4, 5, 6 met and raw p < 0.05; k counts those that can earn more than CANDIDATE",
                   "not_run": list(d.id[d.status == "NOT RUN"]), "dropped": el.DROPPED}, f, indent=1)
    pc = lambda v, n=1: "" if pd.isna(v) else f"{100 * v:.{n}f}%"
    nu = lambda v, n=2: "" if pd.isna(v) else f"{v:.{n}f}"
    run = d[d.status == "RUN"]
    out = ["# Open data run (periods D and C, data to 2022-12-31)", "",
           f"{len(run)} of 23 tests run, {(d.status == 'DROPPED').sum()} dropped (p = 1), {(d.status == 'NOT RUN').sum()} NOT RUN. "
           f"To the lock: {', '.join(q) if q else 'none'}. k = {k}.", "",
           "Just before this run, on the final library: 38 of 38 unit tests passed, the planted edge X1 reached PROVEN (gates 1 to 7) and the pure noise X2 FAIL.", "",
           "**Not an edge yet.** Nothing here is evidence for an edge before the locked data have been checked once.", "",
           "Read next to every line: ETF and index CFD prices stand in for the ES, NQ and ZN futures. All returns are net of base cost, on a constant "
           "1.0x size (tests 18 to 20: the size in their rule), without compounding.", "",
           "| Test | Name | Trades | Net bp per trade | Net per year | Alpha per year | IR | t | p | Placebo beaten | Neighbours > 0 | To the lock |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in d.iterrows():
        if r.status != "RUN":
            out.append(f"| {r.id} | {r['name']} | {r.status} | | | | | | 1 | | | no |")
            continue
        w = "*" if r.open_trades_kind != "trades" else ""
        out.append(f"| {r.id} | {r['name']} | {int(r.open_trades)}{w} | {nu(r.open_net_per_trade_bp, 1)} | {pc(r.open_annual_return)} | {pc(r.open_alpha_annual)} | "
                   f"{nu(r.open_ir_alpha)} | {nu(r.open_t)} | {r.raw_p:.5f} | {pc(r.placebo_share_below)} | {int(r.neighbours_positive)} of {int(r.neighbours_of)}"
                   f"{', isolated peak' if r.isolated_peak else ''} | {'yes' if r.to_lock else 'no'} |")
    out += ["", "\\* days with a change of weight; these rules have no single trades. p = the larger of the two methods of section 5, one-sided. t = Newey-West "
            "(test 4: Welch).", "", "## Why each test goes on or stops", ""]
    out += [f"- **{r.id} {r['name']}:** {reason(r)}" for _, r in d.iterrows()]
    out += ["", "## More numbers", "",
            "| Test | Net/yr D | Net/yr C | Alpha/yr D | Alpha/yr C | 95% interval of alpha/yr (wider ends of both methods) | Volatility | Worst drawdown | Worst day | "
            "Best 5 trades, share | Best year, share | Break-even (x base cost) | Net/yr at stress cost |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in run.iterrows():
        lo = min(r.open_ci95_alpha_annual_nw_low, r.open_ci95_alpha_annual_boot_low)
        hi = max(r.open_ci95_alpha_annual_nw_high, r.open_ci95_alpha_annual_boot_high)
        b5 = r.open_share_best5_trades if pd.notna(r.open_share_best5_trades) else r.get("open_share_best5_days", np.nan)
        out.append(f"| {r.id} | {pc(r.D_annual_return)} | {pc(r.C_annual_return)} | {pc(r.D_alpha_annual)} | {pc(r.C_alpha_annual)} | {pc(lo)} to {pc(hi)} | "
                   f"{pc(r.open_annual_vol)} | {pc(r.open_max_drawdown)} | {pc(r.open_worst_day)} | {pc(b5, 0)}{'' if r.open_trades_kind == 'trades' else ' (days)'} | "
                   f"{pc(r.open_share_best_year, 0)} ({int(r.open_best_year)}) | {nu(r.open_breakeven_x_base, 1)} | {pc(r.open_stress_annual_return)} |")
    out += ["", "A share is empty when the total is a loss.", "", "## Checks with another fill (alpha per year)", "",
            "| Test | Next open | 15:55 signal | 15:59 signal, same files |", "|---|---|---|---|"]
    for _, r in run.iterrows():
        if pd.notna(r.get("variant_alpha_annual_next_open", np.nan)):
            out.append(f"| {r.id} | {pc(r.variant_alpha_annual_next_open, 2)} | {pc(r.get('variant_alpha_annual_c1555', np.nan), 2)} | {pc(r.get('variant_alpha_annual_c1559', np.nan), 2)} |")
    out += ["", "## Secondary markets and single parts (information only)", "", "| Test | What | Trades | Net per year | Alpha per year | t | p |", "|---|---|---|---|---|---|---|"]
    for _, r in run.iterrows():
        for n, s in json.loads(r.secondary).items():
            out.append(f"| {r.id} | {n} | {s['trades']} | {pc(s['annual_return'])} | {pc(s['alpha_annual'])} | {nu(s['t'])} | {s['p']:.4f} |")
    out += ["", "## Cost at the tick size of its own time (information only)", "", "| Test | Mean round trip, bp | Net per year |", "|---|---|---|"]
    for _, r in run.iterrows():
        if pd.notna(r.get("oldtick_open_net_return_year", np.nan)):
            out.append(f"| {r.id} | {nu(r.oldtick_open_mean_round_trip_bp, 1)} | {pc(r.oldtick_open_net_return_year)} |")
    out += ["", "Tests 3, 18, 19 and 20: not available, the tick table covers NQ, ES and ZN only.", "", "## Limits to keep in mind", "",
            "- Data rule 2 judges a day by its whole session. Days with a later hole or halt are never traded in tests 1 to 4 and 15; a live trader could not know that.",
            "- Tests 1 and 3: a trade closed by the average price can be opened again at the same check and price (506 and 3,171 times). This is the literal rule and only adds cost.",
            "- Test 17, gate 4: the placebo can only draw Mondays that did not fall, so a pass there is weak evidence.",
            "- Tests 7 to 9: October 2012 is counted without the two storm days, which nobody knew in advance.",
            "- Test 14, 15:55 check: the 15:59 version on the same index file has a negative alpha, so \"at least half of it\" is met without meaning much. On SPY daily "
            "data the alpha is positive. The edge of this rule on the index file is doubtful.",
            "- Close calls: test 8 (p 0.047 against 0.05; placebo 95.5%) and test 12 (placebo 95.4%, limit 95%). With 1,000 random runs the placebo share is uncertain "
            "by about 0.7 points.",
            "- 14 of 17 tests going on is not a surprise and no proof: the rules were chosen because they looked good in print on these years. The qualifying tests come from "
            "5 families, which are 5 ideas, not 14.",
            "- Tests 18 and 19: the placebo shift is drawn once for the futures years and once for the ETF years.",
            "- For most tests D and C lie inside the sample of the published source. Passing here is expected and is not new evidence.",
            "- Every number and every gate: open.csv.", ""]
    with open(os.path.join(RESULTS, "OPEN.md"), "w") as f:
        f.write("\n".join(out))
    print("rows", len(d), "qualified", q, "k", k)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "report"
    evaluate_all(sys.argv[2:] or IDS) if what == "eval" else report()
