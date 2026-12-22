#!/usr/bin/env python3
"""check_stress.py: apply the pre-registered E13 stress checks (C1-C9, defined in make_stress.CHECKS and written
to out/manifest.json) to the results of one implementation run.

The same code judges both implementations:
  * PineTS runs written by run_stress.mjs (out/results/<tag>/<ID>.json), and
  * the Python reference, which must write the same result schema (see README.md, "Result schema").

Usage:
  python3 check_stress.py --tag baseline_v2 --contract contracts/dol_v2.json
         [--manifest out/manifest.json] [--results out/results] [--only S01,S02]
Writes out/results/<tag>/summary.json and summary.md, and prints the table.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
EPS = 1e-9
PASS, FAIL, NA, NOTRUN = "PASS", "FAIL", "n/a", "NOT RUN"


# ------------------------------------------------------------------------------------------------
# small helpers
# ------------------------------------------------------------------------------------------------

def num(v):
    """Finite float or None (na). 'Inf' strings and non-finite numbers count as not finite."""
    if v is None or isinstance(v, str):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def is_inf(v):
    return v in ("Inf", "-Inf") or (isinstance(v, (int, float)) and not isinstance(v, bool) and (math.isinf(v) or abs(v) > 1e12))


def same(a, b):
    if a is None and b is None:
        return True
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    if a is None or b is None:
        return False
    return abs(a - b) <= EPS * max(1.0, abs(a), abs(b))


def load_candles(path):
    with open(path) as f:
        rows = json.load(f)
    return rows


def atr14_series(c, tick):
    """14-bar simple mean of true range, floored at one tick (None before 14 bars)."""
    out, trs = [], []
    for i, r in enumerate(c):
        tr = r["high"] - r["low"] if i == 0 else max(r["high"], c[i - 1]["close"]) - min(r["low"], c[i - 1]["close"])
        trs.append(tr)
        if len(trs) >= 14:
            out.append(max(sum(trs[-14:]) / 14.0, tick or 0.0))
        else:
            out.append(max(sum(trs) / len(trs), tick or 0.0))
    return out


def runs_text(idx, k=12):
    idx = list(idx)
    return (str(idx[:k]) + (f" ... (+{len(idx) - k})" if len(idx) > k else "")) if idx else "[]"


# ------------------------------------------------------------------------------------------------
# checks
# ------------------------------------------------------------------------------------------------

def c1_run(res):
    errs = []
    if not res.get("full", {}).get("ok"):
        errs.append("full: " + str(res.get("full", {}).get("error", {}).get("message", "?")).split("\n")[0][:300])
    if res.get("prefix") and not res["prefix"].get("ok"):
        errs.append("prefix: " + str(res["prefix"].get("error", {}).get("message", "?")).split("\n")[0][:300])
    rt = res.get("realtime")
    if rt:
        bad = [t for t in rt.get("ticks", []) if not t.get("ok")]
        if bad:
            errs.append(f"realtime: {len(bad)} tick runs failed: " + str(bad[0].get("error", {}).get("message", "?")).split("\n")[0][:200])
        if rt.get("post") and not rt["post"].get("ok"):
            errs.append("realtime post run failed")
    warns = sum(w.get("count", 0) for w in res.get("full", {}).get("warnings", []) or [])
    return {"status": FAIL if errs else PASS, "errors": errs, "runtime_warnings": warns,
            "warning_kinds": [w.get("message") for w in (res.get("full", {}).get("warnings") or [])][:8]}


def c2_defined(res, sc, con):
    f = res["full"]
    plots, n = f["plots"], len(f["times"])
    warm = max(int(con.get("warmup", 0)), int(sc.get("warmup") or 0))
    out = {"warmup": warm, "violations": {}}
    bad = 0
    # (a) always defined
    after = con.get("always_defined_after", {})
    a_na = True
    for p in con.get("always_defined", []):
        if p not in plots:
            out["violations"][f"a:{p}"] = "plot missing"
            bad += 1
            continue
        w = max(warm, int(after.get(p, 0)))
        if n <= w:
            continue
        a_na = False
        miss = [i for i in range(w, n) if num(plots[p][i]) is None]
        if miss:
            out["violations"][f"a:{p}"] = f"{len(miss)} bars na/non-finite after bar {w}: {runs_text(miss)}"
            bad += 1
    out["a_applicable"] = not a_na
    # (b) no Inf / absurd magnitude anywhere
    for p, arr in plots.items():
        infs = [i for i, v in enumerate(arr) if is_inf(v)]
        if infs:
            out["violations"][f"b:{p}"] = f"{len(infs)} bars Inf or |v|>1e12: {runs_text(infs)}"
            bad += 1
    # (c) ranges
    for p, (lo, hi) in con.get("ranges", {}).items():
        if p not in plots:
            continue
        oor = [i for i, v in enumerate(plots[p]) if num(v) is not None and not (lo - EPS <= num(v) <= hi + EPS)]
        if oor:
            out["violations"][f"c:{p}"] = f"{len(oor)} bars outside [{lo}, {hi}]: {runs_text(oor)}"
            bad += 1
    # (d) joint definition
    for grp in con.get("joint_defined", []):
        g = [p for p in grp if p in plots]
        mixed = [i for i in range(n) if len({num(plots[p][i]) is None for p in g}) > 1]
        if mixed:
            out["violations"][f"d:{'+'.join(g)}"] = f"{len(mixed)} bars partly defined: {runs_text(mixed)}"
            bad += 1
    # informative: target coverage after warm-up
    t = con.get("target", {})
    if t.get("price") in plots and n > warm:
        cov = sum(1 for i in range(warm, n) if num(plots[t["price"]][i]) is not None) / (n - warm)
        out["target_coverage_after_warmup"] = round(cov, 4)
    out["status"] = FAIL if bad else PASS
    return out


LEVEL_RE = re.compile(r"^(?P<kind>[^:]+):.*?@\s*(?P<px>-?[0-9][0-9.,]*)")


# APEX sends every class through one alert() call, one line per class event (ARCH §14, §20.2 R-122, R-138, R-153). C3's
# subject is one alert, so such a message is split into its lines and each class is held to the same limits as a call site.
APEX_LINE = re.compile(r"^(PROVISIONAL )?APEX\b")
APEX_CLASSES = [(c, re.compile("^" + rx + r" · .+ · not a trade signal(?: · .+)?$")) for c, rx in (
    ("8 new target", "APEX DOL (?P<g>[▲▼]) new target"),
    ("9 target reached", "APEX DOL (?P<g>[▲▼]) target reached"),
    ("10 liquidity sweep", "APEX (?P<g>[▲▼]) liquidity sweep"),
    ("11 reclaim", "APEX (?P<g>[▲▼]) reclaim"),
    ("12 accepted beyond", "APEX (?P<g>[▲▼]) accepted beyond"),
    ("13 tier-A event ahead", "APEX tier-A event ahead"),
    ("14 data quality warning", "APEX data quality warning"),
    ("15 new iFVG", "APEX (?P<g>[▲▼]) new iFVG"),
    ("16 provisional", "PROVISIONAL APEX DOL (?P<g>[▲▼]) target (?:traded through|zone entered)"))]


def apex_line_class(line):
    """(class, what may appear once a bar) of one line of an APEX message: the side for the classes with one event per
    side and bar (R-122, R-124), the whole line for classes 13 and 14 (several events or subsystems). None: unknown."""
    for c, rx in APEX_CLASSES:
        m = rx.match(line)
        if m:
            return c, m.groupdict().get("g") or line
    return None


def c3_alerts(res, con=None):
    al = res["full"]["alerts"]
    lines = {k: (a.get("message") or "").split("\n") for k, a in enumerate(al) if a["type"] == "alert"}
    apex = str((con or {}).get("name") or "").startswith("APEX") or any(APEX_LINE.match(x) for v in lines.values() for x in v)
    by, once, unparsed = defaultdict(list), defaultdict(int), []
    calls = defaultdict(list)
    for k, a in enumerate(al):
        calls[(a["type"], a["id"])].append(a)
        if not (apex and k in lines):
            by[(a["type"], a["id"])].append(a)
            continue
        for x in lines[k]:
            c = apex_line_class(x)
            if c is None:                                          # never skipped: the class limits cannot be applied to it
                unparsed.append({"bar": a["bar"], "text": x[:80]})
                continue
            by[("alert", "class " + c[0])].append({"bar": a["bar"], "message": x})
            once[(c[0], c[1], a["bar"])] += 1
    # (a) same (type, id) twice on one bar
    dup_bar = []
    for k, lst in calls.items():
        seen = defaultdict(int)
        for a in lst:
            seen[a["bar"]] += 1
        dup_bar += [(k, b, c) for b, c in seen.items() if c > 1]
    dup_bar += [(("alert", f"class {c}"), b, m) for (c, _, b), m in once.items() if m > 1]
    # (b) same level re-alerted within 10 bars (alert() only, messages naming '@ price')
    rep = []
    lev = defaultdict(list)
    for a in al:
        if a["type"] != "alert":
            continue
        m = LEVEL_RE.match(a.get("message") or "")
        if m:
            lev[(m.group("kind").strip(), m.group("px").rstrip(".,"))].append(a["bar"])
    for k, bars in lev.items():
        bars = sorted(bars)
        for x, y in zip(bars, bars[1:]):
            if 1 <= y - x <= 10:
                rep.append({"kind": k[0], "price": k[1], "bars": [x, y]})
    # (c) storms: >= 4 of any 5 consecutive bars
    storms = []
    for k, lst in by.items():
        bs = sorted({a["bar"] for a in lst})
        s = set(bs)
        hit = [b for b in bs if sum(1 for j in range(b, b + 5) if j in s) >= 4]
        if hit:
            storms.append({"alert": f"{k[0]}:{k[1]}", "windows": len(hit), "first_bars": hit[:6],
                           "sample": (lst[0].get("title") or lst[0].get("message") or "")[:70]})
    counts = defaultdict(int)
    for a in al:
        counts[(a["type"] + ":" + (a.get("title") or (a.get("message") or "")[:28]))] += 1
    rep_kinds = defaultdict(int)
    for r in rep:
        rep_kinds[r["kind"]] += 1
    bad = bool(dup_bar or rep or storms or unparsed)
    return {"status": FAIL if bad else PASS, "n_alert_events": len(al), "same_bar_duplicates": len(dup_bar),
            "same_bar_examples": [f"{k[0]}:{k[1]} bar {b} x{c}" for k, b, c in dup_bar[:5]],
            "level_realerts_within_10": len(rep), "level_realerts_by_kind": dict(rep_kinds), "realert_examples": rep[:5],
            "storm_alerts": storms, "n_level_alert_keys": len(lev),
            "alert_class_events": {k[1]: len(v) for k, v in sorted(by.items(), key=str) if str(k[1]).startswith("class ")} if apex else None,
            "unparsed_lines": len(unparsed), "unparsed_examples": unparsed[:5]}


def c4_target(res, sc, con, candles, tick):
    t = con.get("target") or {}
    plots = res["full"]["plots"]
    if not t.get("price") or t["price"] not in plots:
        return {"status": NA, "reason": "contract declares no target plot"}
    P = plots[t["price"]]
    S_, T_, B_, I_ = (plots.get(t.get(k)) for k in ("side", "top", "bottom", "id"))
    n = len(P)
    atr = atr14_series(candles, tick)
    integ, wrong, stale, born, far, inside, nt = [], [], [], [], [], [], 0
    for i in range(n):
        p = num(P[i])
        if p is None:
            continue
        nt += 1
        c, h, l = candles[i]["close"], candles[i]["high"], candles[i]["low"]
        side = num(S_[i]) if S_ else None
        top = num(T_[i]) if T_ else None
        bot = num(B_[i]) if B_ else None
        if top is not None and bot is not None:
            e = EPS * max(1.0, abs(top))
            if not (bot <= top + e and bot - e <= p <= top + e):
                integ.append(i)
            if side == 1:
                if c > top + e:
                    wrong.append(i)
                elif bot <= c <= top:
                    inside.append(i)
            elif side == -1:
                if c < bot - e:
                    wrong.append(i)
                elif bot <= c <= top:
                    inside.append(i)
            touched = (side == 1 and h > bot) or (side == -1 and l < top)
            if touched and I_ and i + 1 < n and num(I_[i]) is not None and num(I_[i + 1]) == num(I_[i]):
                stale.append(i)
            if touched and I_ and (i == 0 or num(I_[i - 1]) != num(I_[i])):
                born.append(i)
        if abs(p - c) > 50 * atr[i]:
            far.append(i)
    bad = bool(integ or wrong or stale or far)
    return {"status": FAIL if bad else PASS, "bars_with_target": nt,
            "a_integrity": len(integ), "a_bars": runs_text(integ),
            "b_wrong_side": len(wrong), "b_bars": runs_text(wrong),
            "c_touched_still_active": len(stale), "c_bars": runs_text(stale),
            "d_beyond_50atr": len(far), "d_bars": runs_text(far),
            "info_inside_zone": len(inside), "info_born_touched": len(born)}


def c5_bounds(res, sc, con, candles, tick):
    f = res["full"]
    dr = f.get("drawings") or {}
    n = len(candles)
    atr = atr14_series(candles, tick)[-1] if n else 0.0
    w = candles[-500:]
    lo, hi = (min(r["low"] for r in w), max(r["high"] for r in w)) if w else (0, 0)
    blo, bhi = lo - 10 * atr, hi + 10 * atr
    ys = []
    for o in dr.get("lines", []):
        ys += [("line", o.get("id"), o.get("y1")), ("line", o.get("id"), o.get("y2"))]
    for o in dr.get("boxes", []):
        ys += [("box", o.get("id"), o.get("top")), ("box", o.get("id"), o.get("bottom"))]
    for o in dr.get("labels", []):
        if o.get("yloc") in (None, "pr", "price"):
            ys.append(("label", o.get("id"), o.get("y")))
    for o in dr.get("polylines", []):
        ys += [("polyline", o.get("id"), p.get("price")) for p in o.get("points", [])]
    nonfin = [(k, i) for k, i, y in ys if num(y) is None]
    out = [(k, i, y) for k, i, y in ys if num(y) is not None and not (blo <= num(y) <= bhi)]
    proj_bad = []
    atr_all = atr14_series(candles, tick) if con.get("projection_plots") else []
    for p in con.get("projection_plots", []):
        arr = f["plots"].get(p)
        if arr is None:
            continue
        for i, v in enumerate(arr):
            if num(v) is None:
                continue
            a = atr_all[i]
            ww = candles[max(0, i - 499): i + 1]
            l2, h2 = min(r["low"] for r in ww), max(r["high"] for r in ww)
            if not (l2 - 10 * a <= num(v) <= h2 + 10 * a):
                proj_bad.append((p, i))
    cnt = {k: (len(v) if isinstance(v, list) else v) for k, v in dr.items()}
    over = {k: (cnt.get(k, 0), m) for k, m in (con.get("max_drawings") or {}).items() if cnt.get(k, 0) > m}
    bad = bool(nonfin or out or proj_bad or over)
    return {"status": FAIL if bad else PASS, "drawing_counts": cnt, "n_y_values": len(ys), "bounds": [round(blo, 6), round(bhi, 6)],
            "nonfinite": len(nonfin), "out_of_bounds": len(out),
            "oob_examples": [f"{k}#{i} y={y}" for k, i, y in out[:5]], "projection_out_of_bounds": len(proj_bad), "over_cap": over}


def c6_repaint(res, sc, con):
    pre = res.get("prefix")
    if not sc.get("repaint_cut"):
        return {"status": NA, "reason": "no repaint cut for this scenario (cost or replay scenario)"}
    if not pre:
        return {"status": NOTRUN, "reason": "prefix run not performed"}
    if not pre.get("ok"):
        return {"status": FAIL, "reason": "prefix run failed"}
    full = res["full"]
    nb, N = pre["bars"], len(full["times"])
    W = con.get("calc_window_bars")
    start = max(0, N - 1 - W) if W else 0
    diffs_in, diffs_out, per = [], [], defaultdict(int)
    for i in range(nb):
        d = [p for p in con.get("signal_plots", []) if p in full["plots"] and not same(num_or_str(full["plots"][p][i]), num_or_str(pre["plots"].get(p, [None] * nb)[i]))]
        if d:
            (diffs_in if i >= start else diffs_out).append(i)
            if i >= start:
                for p in d:
                    per[p] += 1
    fa = {(a["type"], a["id"], a["message"], a["bar"]) for a in full["alerts"] if a["bar"] < nb and a["bar"] >= start}
    pa = {(a["type"], a["id"], a["message"], a["bar"]) for a in pre["alerts"] if a["bar"] >= start}
    only_full, only_pre = sorted(fa - pa, key=lambda x: x[3]), sorted(pa - fa, key=lambda x: x[3])
    bad = bool(diffs_in or only_full or only_pre)
    # informational (not part of the pre-registered rule): a signal plot drawn with offset != 0 is displayed at
    # bar + offset on TradingView; a negative offset back-dates the display, which this value comparison cannot see.
    offs = {p: o for p, o in (full.get("offsets") or {}).items() if p in con.get("signal_plots", []) and o}
    return {"status": FAIL if bad else PASS, "prefix_bars": nb, "full_bars": N, "compared_from_bar": start,
            "signal_plot_display_offsets": offs if "offsets" in full else "not recorded (runner without offsets)",
            "bars_differing": len(diffs_in), "first_diff_bar": diffs_in[0] if diffs_in else None,
            "diff_bars": runs_text(diffs_in), "per_plot": dict(per),
            "alerts_only_in_full": len(only_full), "alerts_only_in_prefix": len(only_pre),
            "alert_diff_examples": [f"{x[3]} {x[1]} {x[2][:60]}" for x in (only_full + only_pre)[:4]],
            "outside_window_diff_bars": len(diffs_out)}


def num_or_str(v):
    return v if isinstance(v, str) else num(v)


def c7_realtime(res, sc, con):
    rt = res.get("realtime")
    if not sc.get("ticks"):
        return {"status": NA, "reason": "not a replay scenario"}
    if not rt:
        return {"status": NOTRUN, "reason": "realtime replay not performed"}
    full = res["full"]
    ticks = [t for t in rt["ticks"] if t.get("ok")]
    sig = [p for p in con.get("signal_plots", []) if p in full["plots"]]
    # emulation validity: the replayed bar must be unconfirmed in every tick run. The flag is the contract's
    # confirmed_plot (barstate.isconfirmed as 0/1) on the partial bar; run_stress.mjs also stores '_p confirmed'.
    cp = con.get("confirmed_plot", "_p confirmed")
    conf_flags = [num(t["last"]["plots"].get(cp)) if cp in t["last"]["plots"] else t.get("confirmed_last") for t in ticks]
    emul_ok = all(v == 0 for v in conf_flags if v is not None) and any(v is not None for v in conf_flags)
    # (a) parity once confirmed
    bars = sorted({t["bar"] for t in ticks})
    parity_bad = []
    for b in bars:
        rec = next((t for t in ticks if t["bar"] == b + 1 and t["seq"] == 0), None)
        vals = rec["prev"]["plots"] if rec and rec.get("prev") else (rt["post"]["last"]["plots"] if rt.get("post", {}).get("bar") == b and rt["post"].get("ok") else None)
        if vals is None:
            parity_bad.append((b, "no confirming run"))
            continue
        for p in sig:
            if not same(num_or_str(full["plots"][p][b]), num_or_str(vals.get(p))):
                parity_bad.append((b, f"{p}: hist {full['plots'][p][b]} vs live-confirmed {vals.get(p)}"))
    # (b) confirmed-only events / once_per_bar_close alerts on unconfirmed ticks
    early = []
    for t in ticks:
        for p in con.get("confirmed_events", []):
            if num(t["last"]["plots"].get(p)) == 1:
                early.append((t["bar"], t["seq"], p))
        for a in t["last"]["alerts"]:
            if a.get("freq") == "once_per_bar_close":
                early.append((t["bar"], t["seq"], "alert " + (a.get("message") or "")[:50]))
    # (c) flicker of live events / live plots and live alerts per bar
    flick = {}
    for b in bars:
        seq = sorted([t for t in ticks if t["bar"] == b], key=lambda t: t["seq"])
        d = {}
        for p in con.get("live_events", []) + con.get("live_plots", []):
            vs = [num(t["last"]["plots"].get(p)) for t in seq]
            d[p] = {"changes": sum(1 for x, y in zip(vs, vs[1:]) if not same(x, y)), "values": vs}
        d["live_alerts_per_tick"] = [len([a for a in t["last"]["alerts"] if a.get("freq") != "once_per_bar_close" and a["type"] == "alert"]) for t in seq]
        for p in con.get("live_events", []):
            vs = d[p]["values"]
            d[p]["retracted"] = any(v == 1 for v in vs[:-1]) and vs[-1] != 1
        flick[str(b)] = d
    bad = bool(parity_bad or early or not emul_ok)
    return {"status": FAIL if bad else PASS, "emulation_valid": emul_ok, "ticks_ok": len(ticks), "ticks_total": len(rt["ticks"]),
            "parity_mismatches": len(parity_bad), "parity_examples": [f"bar {b}: {m}" for b, m in parity_bad[:6]],
            "confirmed_events_on_unconfirmed_ticks": len(early), "early_examples": [f"bar {b} seq {s}: {p}" for b, s, p in early[:6]],
            "flicker": flick}


def c8_scale(results, man, con=None):
    side_plot = ((con or {}).get("target") or {}).get("side") or "_p side"
    trio = [s for s in man["scenarios"] if s.get("group") == "trio"]
    rs = {s["id"]: results.get(s["id"]) for s in trio}
    if len(trio) < 2 or any(r is None or not r.get("full", {}).get("ok") for r in rs.values()):
        return {"status": NOTRUN, "reason": "trio results missing or failed"}
    ids = sorted(rs)
    pairs = []
    ok = True
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            A, B = rs[ids[i]]["full"], rs[ids[j]]["full"]
            sa = {(a["bar"], a["type"], a["id"]) for a in A["alerts"]}
            sb = {(a["bar"], a["type"], a["id"]) for a in B["alerts"]}
            jac = len(sa & sb) / len(sa | sb) if (sa | sb) else 1.0
            side_a, side_b = A["plots"].get(side_plot), B["plots"].get(side_plot)
            agree = both = 0
            if side_a and side_b:
                for x, y in zip(side_a, side_b):
                    if num(x) is not None and num(y) is not None:
                        both += 1
                        agree += num(x) == num(y)
            sa_ = agree / both if both else None
            pairs.append({"pair": f"{ids[i]} vs {ids[j]}", "alert_jaccard": round(jac, 4), "n_alerts": [len(sa), len(sb)],
                          "side_agreement": None if sa_ is None else round(sa_, 4), "bars_both_target": both})
            if jac < 0.80 or (sa_ is not None and sa_ < 0.90):
                ok = False
    return {"status": PASS if ok else FAIL, "pairs": pairs}


def c9_perf(res):
    f = res.get("full", {})
    if not f.get("ok"):
        return {"status": NA}
    n = len(f["times"])
    ms_ = f.get("ms") or 0
    return {"status": "info", "ms": ms_, "bars_per_s": round(n / (ms_ / 1000.0), 1) if ms_ else None,
            "drawings": {k: (len(v) if isinstance(v, list) else v) for k, v in (f.get("drawings") or {}).items()},
            "missing_tfs": f.get("missing_tfs"), "provider_requests": f.get("provider_requests")}


# ------------------------------------------------------------------------------------------------
# driver
# ------------------------------------------------------------------------------------------------

def check_scenario(res, sc, con, data_dir):
    out = {"C1_run": c1_run(res)}
    if not res.get("full", {}).get("ok"):
        for k in sc["checks"]:
            if k != "C1_run":
                out[k] = {"status": NOTRUN, "reason": "full run failed"}
        return out
    candles = load_candles(os.path.join(data_dir, sc["files"]["json"]))
    if len(candles) != len(res["full"]["times"]):
        out["alignment"] = {"status": FAIL, "reason": f"{len(candles)} candles vs {len(res['full']['times'])} result bars"}
    tick = res.get("mintick") or sc.get("tick") or 0.0
    out["C2_defined"] = c2_defined(res, sc, con)
    out["C3_alerts"] = c3_alerts(res, con)
    out["C4_target_side"] = c4_target(res, sc, con, candles, tick)
    out["C5_bounds"] = c5_bounds(res, sc, con, candles, tick)
    if "C6_repaint" in sc["checks"]:
        out["C6_repaint"] = c6_repaint(res, sc, con)
    if "C7_realtime" in sc["checks"]:
        out["C7_realtime"] = c7_realtime(res, sc, con)
    out["C9_perf"] = c9_perf(res)
    return out


COLS = ["C1_run", "C2_defined", "C3_alerts", "C4_target_side", "C5_bounds", "C6_repaint", "C7_realtime"]


def reason(c, r):
    if c == "C1_run":
        return "; ".join(r.get("errors", []))
    if c == "C2_defined":
        return "; ".join(f"{k}: {v}" for k, v in r.get("violations", {}).items())
    if c == "C3_alerts":
        st_ = ", ".join(f"{s['sample'][:40]!r} x{s['windows']} windows" for s in r.get("storm_alerts", []) if s["alert"].startswith("alert:"))
        return (f"same-bar duplicates {r['same_bar_duplicates']}; level re-alerts within 10 bars {r['level_realerts_within_10']} "
                f"{r.get('level_realerts_by_kind')}; storms: {st_ or 'none (alert())'}"
                + (f"; lines of no known class: {r['unparsed_lines']} {r['unparsed_examples'][:2]}" if r.get("unparsed_lines") else ""))
    if c == "C4_target_side":
        return (f"integrity {r['a_integrity']} {r['a_bars']}; wrong side {r['b_wrong_side']} {r['b_bars']}; touched-still-active "
                f"{r['c_touched_still_active']} {r['c_bars']}; beyond 50 ATR {r['d_beyond_50atr']} {r['d_bars']} (of {r['bars_with_target']} target bars)")
    if c == "C5_bounds":
        return f"non-finite {r['nonfinite']}; out of bounds {r['out_of_bounds']} {r['oob_examples']}; over cap {r['over_cap']}"
    if c == "C6_repaint":
        return (f"{r.get('bars_differing')} bars differ from bar {r.get('compared_from_bar')} (first {r.get('first_diff_bar')}; {r.get('per_plot')}); "
                f"alerts only-full {r.get('alerts_only_in_full')} only-prefix {r.get('alerts_only_in_prefix')} {r.get('alert_diff_examples')}"
                if "bars_differing" in r else r.get("reason", ""))
    if c == "C7_realtime":
        return (f"emulation valid {r['emulation_valid']}; parity mismatches {r['parity_mismatches']} {r['parity_examples'][:3]}; "
                f"confirmed events on unconfirmed ticks {r['confirmed_events_on_unconfirmed_ticks']} {r['early_examples'][:3]}")
    return ""


def short(st_):
    return {"PASS": "PASS", "FAIL": "FAIL", "n/a": "–", "NOT RUN": "NOT RUN", "info": "info"}.get(st_, st_)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--manifest", default=os.path.join(HERE, "out", "manifest.json"))
    ap.add_argument("--results", default=os.path.join(HERE, "out", "results"))
    ap.add_argument("--only", default=None)
    a = ap.parse_args(argv)
    with open(a.manifest) as f:
        man = json.load(f)
    with open(a.contract) as f:
        con = json.load(f)
    rdir = os.path.join(a.results, a.tag)
    data_dir = os.path.dirname(os.path.abspath(a.manifest))
    only = [s.strip() for s in a.only.split(",")] if a.only else None
    results, summary = {}, {}
    for sc in man["scenarios"]:
        if only and not any(sc["id"].startswith(o) for o in only):
            continue
        p = os.path.join(rdir, sc["id"] + ".json")
        if not os.path.exists(p):
            summary[sc["id"]] = {k: {"status": NOTRUN, "reason": "no result file"} for k in sc["checks"]}
            continue
        with open(p) as f:
            res = json.load(f)
        results[sc["id"]] = res
        summary[sc["id"]] = check_scenario(res, sc, con, data_dir)
    c8 = c8_scale(results, man, con)
    for sc in man["scenarios"]:
        if sc["id"] in summary and "C8_scale" in sc["checks"]:
            summary[sc["id"]]["C8_scale"] = c8
    # table
    lines = ["| Scenario | bars | " + " | ".join(c.split("_", 1)[0] + " " + c.split("_", 1)[1] for c in COLS) + " | ms |",
             "|---|---:|" + "---|" * len(COLS) + "---:|"]
    tally = defaultdict(lambda: defaultdict(int))
    for sid, chk in summary.items():
        sc = next(s for s in man["scenarios"] if s["id"] == sid)
        cells = []
        for c in COLS:
            s_ = chk.get(c, {}).get("status", NA)
            tally[c][s_] += 1
            cells.append(short(s_))
        msv = chk.get("C9_perf", {}).get("ms", "")
        lines.append(f"| {sid} | {sc['n_bars']} | " + " | ".join(cells) + f" | {msv} |")
    lines.append("")
    lines.append("Totals: " + "; ".join(f"{c}: " + ", ".join(f"{k} {v}" for k, v in sorted(t.items())) for c, t in tally.items()))
    lines.append(f"C8_scale (tick-size trio): {c8.get('status')} {json.dumps(c8.get('pairs', c8.get('reason')))}")
    lines.append("")
    lines.append("Failure details:")
    for sid, chk in summary.items():
        for c in COLS:
            r = chk.get(c, {})
            if r.get("status") != FAIL:
                continue
            lines.append(f"- {sid} {c}: {reason(c, r)}")
    md = "\n".join(lines)
    os.makedirs(rdir, exist_ok=True)
    with open(os.path.join(rdir, "summary.json"), "w") as f:
        json.dump({"tag": a.tag, "contract": os.path.abspath(a.contract), "manifest": os.path.abspath(a.manifest),
                   "checks": man.get("checks"), "results": summary, "C8_scale": c8}, f, indent=1)
    with open(os.path.join(rdir, "summary.md"), "w") as f:
        f.write(md + "\n")
    print(md)


if __name__ == "__main__":
    main()
