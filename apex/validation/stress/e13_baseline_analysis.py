#!/usr/bin/env python3
"""e13_baseline_analysis.py: root-cause breakdowns for the DOL v2 "before" picture (E13). Reads the raw PineTS
results and summary of a tag; prints the tables used in apex/research/experiments/E13_stress_suite.md.
Exploratory (not a pre-registered check): it only explains failures the pre-registered checks already found.

Usage: python3 e13_baseline_analysis.py [--tag baseline_v2] [--control-tag baseline_v2_calc20k]
"""
import argparse
import json
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LEVEL_RE = re.compile(r"^(?P<kind>[^:]+):.*?@\s*(?P<px>-?[0-9][0-9.,]*)")


def same(a, b):
    if a is None and b is None:
        return True
    if a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


SPEC21 = ["very low volatility", "extremely high volatility", "sudden price gaps", "news-like spikes", "sideways markets",
          "strong trends", "reversal days", "thin sessions", "missing volume", "incomplete historical data",
          "continuous futures roll gaps", "overnight sessions", "daylight-saving changes", "different tick sizes",
          "different asset classes", "extremely small chart timeframes", "extremely large chart timeframes",
          "conflicting higher-timeframe data", "repeated pivot formation", "repeated liquidity sweeps",
          "overlapping zones", "many objects on chart", "real-time candle updates"]


INF_NAMES = {k + 1: v for k, v in enumerate([
    "low-volume market", "missing volume", "sudden volume spike", "extremely low ATR", "extremely high ATR", "large gap",
    "futures rollover", "unusual tick size", "overnight session", "daylight-saving transition", "exchange holiday",
    "different asset class", "no clear swing structure", "repeated equal highs", "repeated equal lows",
    "repeated pivot changes", "fake breakout", "genuine breakout", "wick-only penetration", "close beyond structure",
    "multiple overlapping ranges", "contradictory HTF structure", "pool formation", "repeated pool interaction", "sweep",
    "sweep and reclaim", "acceptance beyond pool", "partial mitigation", "full mitigation", "expiration",
    "multiple competing targets", "cluster duplication", "target disappearing incorrectly", "strong trend",
    "sideways market", "reversal", "trend exhaustion", "conflicting features", "missing feature", "threshold boundary",
    "duplicate signal", "signal invalidation", "delayed confirmation", "flat market", "forecast strong trend",
    "sudden reversal", "target reached early", "target never reached", "volatility shock", "long forecast horizon",
    "short forecast horizon", "conflicting target ranking", "maximum drawing objects",
    "maximum practical historical window", "insufficient warm-up data", "realtime updates", "Bar Replay",
    "symbol change", "timeframe change", "chart reload"])}


def ev_text(ev, k=6):
    out = []
    for key, v in ev.items():
        if key.endswith("_utc"):
            out.append(f"{key} {v}")
        elif isinstance(v, list):
            out.append(f"{key} {v[:k]}" + (f" (+{len(v) - k})" if len(v) > k else ""))
    return "; ".join(out)


def catalogue(man):
    """Scenario catalogue and spec-section-21 coverage, generated from the manifest (no hand-typed numbers)."""
    print("## Scenario catalogue (generated from out/manifest.json)")
    print("| ID | Title | Source | TF | Symbol (tick) | Bars | Time range (UTC) | Checks | Prefix cut | Key events (bar index) |")
    print("|---|---|---|---|---|---:|---|---|---:|---|")
    for sc in man["scenarios"]:
        src = sc["source"] + (f", seed {sc['seed']}" if sc.get("seed") else "")
        tick = (sc.get("symbol_info") or {}).get("mintick") or sc.get("tick") or ""
        chk = ",".join(c.split("_")[0] for c in sc["checks"])
        tr = " to ".join(x[:16] for x in (sc.get("time_range_utc") or []))
        print(f"| {sc['id']} | {sc['title']} | {src} | {sc['tf']} | {sc['symbol']}{' (' + str(tick) + ')' if tick else ''} | {sc['n_bars']} | {tr} | {chk} | {sc.get('repaint_cut') or '-'} | {ev_text(sc.get('events') or {})} |")
    print("\n## Spec section 21 coverage")
    print("| Section 21 item | Scenarios |")
    print("|---|---|")
    for item in SPEC21:
        keys = [item] + (["small timeframe"] if item.startswith("extremely small") else [])
        ids = [sc["id"].split("_")[0] for sc in man["scenarios"] if any(k in x for x in sc["spec"] for k in keys)]
        print(f"| {item} | {', '.join(ids) if ids else 'NONE'} |")
    print("\n## APEX ∞ Part XXI tests 1-60: offline coverage")
    print("Scenarios carrying the test tag. Tests without a tag have no offline data case: they need TradingView itself "
          "(57-60) or a script feature the checks read through the contract (e.g. signal and forecast plots).")
    print("| Test | Scenarios |")
    print("|---|---|")
    for k in range(1, 61):
        tag = f"∞#{k} "
        hit = [(sc["id"].split("_")[0], x[len(tag):]) for sc in man["scenarios"] for x in sc["spec"] if x.startswith(tag)]
        name = hit[0][1] if hit else INF_NAMES.get(k, "")
        print(f"| {k}. {name} | {', '.join(h[0] for h in hit) if hit else 'no offline scenario'} |")
    print("\n## Purposes and expected behaviour")
    for sc in man["scenarios"]:
        exp = "; ".join(sc.get("expect") or [])
        print(f"- **{sc['id']}**: {sc['purpose']}" + (f" *Expected:* {exp}." if exp else ""))


def load_res(rdir, sid):
    p = os.path.join(rdir, sid + ".json")
    if not os.path.exists(p):
        return None
    r = json.load(open(p))
    return r if r.get("full", {}).get("ok") else None


def atr14(c):
    out, trs = [], []
    for i, r in enumerate(c):
        tr = r["high"] - r["low"] if i == 0 else max(r["high"], c[i - 1]["close"]) - min(r["low"], c[i - 1]["close"])
        trs.append(tr)
        w = trs[-14:]
        out.append(sum(w) / len(w))
    return out


KIND = {0: "BSL", 1: "SSL", 2: "BULL FVG", 3: "BEAR FVG", 4: "BULL OB", 5: "BEAR OB", 6: "BULL BRK", 7: "BEAR BRK"}  # f_levelName in v2


def extra(man, rdir, summ, a):
    data = os.path.join(HERE, "out")
    scs = {s["id"]: s for s in man["scenarios"]}

    # ---- C4(d): targets beyond 50 ATR
    print("\n## C4(d) targets more than 50 x ATR14 from the close: details")
    print("| Scenario | bars | first-last bar | target price(s) | sides | kinds (_p kind) | distance / ATR14 (min-max) | distance / engine ATR (min-max) |")
    print("|---|---:|---|---|---|---|---|---|")
    for sid, chk in summ.items():
        c4 = chk.get("C4_target_side", {})
        if not c4.get("d_beyond_50atr"):
            continue
        r = load_res(rdir, sid)
        c = json.load(open(os.path.join(data, scs[sid]["files"]["json"])))
        A = [max(x, r.get("mintick") or 0) for x in atr14(c)]   # floored at one tick, as in check C4(d)
        P = r["full"]["plots"]
        bars = [i for i in range(len(c)) if P["DOL Price"][i] is not None and abs(P["DOL Price"][i] - c[i]["close"]) > 50 * A[i]]
        px = sorted({P["DOL Price"][i] for i in bars})
        d1 = [abs(P["DOL Price"][i] - c[i]["close"]) / A[i] for i in bars]
        d2 = [abs(P["DOL Price"][i] - c[i]["close"]) / P["_p atr"][i] for i in bars if P["_p atr"][i]]
        print(f"| {sid} | {len(bars)} | {bars[0]}-{bars[-1]} | {px[:4]} | {sorted({P['_p side'][i] for i in bars})} | {sorted({KIND.get(int(P['_p kind'][i]), P['_p kind'][i]) for i in bars})} | "
              f"{min(d1):.0f}-{max(d1):.0f} | {(min(d2) if d2 else float('nan')):.0f}-{(max(d2) if d2 else float('nan')):.0f} |")

    # ---- C5: drawings out of bounds
    print("\n## C5 drawings out of bounds: details")
    for sid, chk in summ.items():
        c5 = chk.get("C5_bounds", {})
        if c5.get("status") != "FAIL":
            continue
        r = load_res(rdir, sid)
        c = json.load(open(os.path.join(data, scs[sid]["files"]["json"])))
        lo, hi = c5["bounds"]
        dr = r["full"]["drawings"]
        last = c[-1]["close"]
        A = atr14(c)[-1]
        tgt = r["full"]["plots"]["DOL Price"][-1]
        print(f"- {sid}: bounds [{lo}, {hi}], last close {last}, ATR14 {A:.2f}, active target {tgt}; over cap {c5.get('over_cap')}")
        for kind, key, ys in (("line", "lines", ("y1", "y2")), ("box", "boxes", ("top", "bottom")), ("label", "labels", ("y",))):
            for o in dr.get(key, []):
                vals = [o.get(y) for y in ys]
                bad = [v for v in vals if isinstance(v, (int, float)) and not (lo <= v <= hi)]
                if bad:
                    dist = max(abs(v - last) for v in bad) / A
                    print(f"  - {kind} #{o.get('id')}: {dict(zip(ys, vals))} x {o.get('x1', o.get('left', o.get('x')))}..{o.get('x2', o.get('right', ''))} "
                          f"({dist:.0f} ATR14 from the last close){' text ' + repr(o.get('text')) if o.get('text') else ''}")

    # ---- volume sensitivity (exploratory): S15 (0), S16 (na), S17 (partial), S18 (spiked) share the same prices
    print("\n## Missing-volume sensitivity (exploratory): same 1,500 NQ 1h bars, only the volume column differs")
    vs = ["S15_vol_zero_real", "S16_vol_nan_real", "S17_vol_partial_real", "S18_vol_spike_real"]
    R = {k: load_res(rdir, k) for k in vs}
    print("| Pair | bars both have a target | same target price | same target side | same Draw Direction D | same DOL Score | alert events (a / b) | alert keys in both |")
    print("|---|---:|---:|---:|---:|---:|---|---:|")
    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            x, y = R[vs[i]], R[vs[j]]
            if not x or not y:
                continue
            X, Y = x["full"]["plots"], y["full"]["plots"]
            n = len(X["DOL Price"])
            both = [k for k in range(n) if X["DOL Price"][k] is not None and Y["DOL Price"][k] is not None]
            sp = sum(1 for k in both if same(X["DOL Price"][k], Y["DOL Price"][k]))
            ss = sum(1 for k in both if X["_p side"][k] == Y["_p side"][k])
            sd = sum(1 for k in range(n) if same(X["Draw Direction D"][k], Y["Draw Direction D"][k]))
            sc_ = sum(1 for k in both if same(X["DOL Score"][k], Y["DOL Score"][k]))
            ka = {(e["bar"], e["id"], e["message"]) for e in x["full"]["alerts"]}
            kb = {(e["bar"], e["id"], e["message"]) for e in y["full"]["alerts"]}
            print(f"| {vs[i][:3]} vs {vs[j][:3]} | {len(both)} | {sp} ({sp / max(1, len(both)):.1%}) | {ss} ({ss / max(1, len(both)):.1%}) | {sd}/{n} | {sc_} ({sc_ / max(1, len(both)):.1%}) | {len(ka)} / {len(kb)} | {len(ka & kb)} |")

    # ---- real-time replay details (C7)
    print("\n## Real-time replay (C7) details")
    for sid in ("S47_realtime_replay_real", "S48_realtime_cross_synth"):
        c7 = summ.get(sid, {}).get("C7_realtime")
        if not c7 or "emulation_valid" not in c7:
            print(f"- {sid}: {c7.get('status') if c7 else 'no result'} ({(c7 or {}).get('reason', '')})")
            continue
        print(f"- {sid}: status {c7['status']}, emulation valid {c7['emulation_valid']}, ticks ok {c7['ticks_ok']}/{c7['ticks_total']}, "
              f"parity mismatches {c7['parity_mismatches']} {c7['parity_examples'][:3]}, confirmed-only events on unconfirmed ticks "
              f"{c7['confirmed_events_on_unconfirmed_ticks']} {c7['early_examples'][:3]}")
        for b, d in c7["flicker"].items():
            parts = []
            for p, v in d.items():
                if isinstance(v, dict):
                    vals = [None if x is None else round(x, 2) for x in v["values"]]
                    parts.append(f"{p}: {v['changes']} changes {vals}" + (" RETRACTED" if v.get("retracted") else ""))
            parts.append(f"live alerts per tick {d['live_alerts_per_tick']}")
            print(f"  - bar {b}: " + "; ".join(parts))

    # ---- C8 tick-size trio
    c8 = json.load(open(os.path.join(rdir, "summary.json"))).get("C8_scale", {})
    print("\n## Tick-size trio (C8): " + str(c8.get("status")))
    for pr in c8.get("pairs", []):
        print(f"- {pr['pair']}: alert Jaccard {pr['alert_jaccard']} (alert keys {pr['n_alerts']}), target-side agreement {pr['side_agreement']} on {pr['bars_both_target']} bars")

    # ---- determinism versus the earlier (2026-11-29) run
    odir = os.path.join(HERE, "out", "results", a.old_tag)
    if os.path.isdir(odir):
        print(f"\n## Determinism: this run versus {a.old_tag} (same script, PineTS and data)")
        print("| Scenario | other run started (UTC) | other run's harness | plots identical | alert events identical | final drawings identical (ignoring PineTS object ids) | plot values differing (bars x plots) |")
        print("|---|---|---|---|---|---|---:|")
        cnt = defaultdict(lambda: [0, 0])
        for sc in man["scenarios"]:
            new, old = load_res(rdir, sc["id"]), load_res(odir, sc["id"])
            if not new or not old:
                continue
            st0 = old.get("started_utc", "")
            same_h = st0 >= a.harness_change_utc.replace("Z", "")
            P, Q = new["full"]["plots"], old["full"]["plots"]
            nd = sum(1 for k in P for i in range(len(P[k])) if k in Q and not same(P[k][i], Q[k][i]))
            ka = sorted((e["bar"], e["id"], e["message"]) for e in new["full"]["alerts"])
            kb = sorted((e["bar"], e["id"], e["message"]) for e in old["full"]["alerts"])
            def geo(r):   # PineTS numbers objects with a per-process counter, so ids differ between processes
                return {k: ([{f: v for f, v in o.items() if f != "id"} for o in x] if isinstance(x, list) else x)
                        for k, x in (r["full"].get("drawings") or {}).items()}
            dsame = geo(new) == geo(old)
            cnt["same harness" if same_h else "older harness"][0] += 1
            cnt["same harness" if same_h else "older harness"][1] += (nd == 0 and ka == kb and dsame)
            print(f"| {sc['id']} | {st0[:19]} | {'same' if same_h else 'older harness'} | {nd == 0} | {ka == kb} | {dsame} | {nd} |")
        print("Identical results: " + "; ".join(f"{k}: {v[1]}/{v[0]} scenarios" for k, v in cnt.items()))


def msg_kind(m):
    """'DOL Engine ▸ new target: BSL @ 1.0 · ...' -> 'new target'; alertcondition templates -> their title."""
    m = re.sub(r"^DOL Engine ▸ ", "", m or "")
    return re.split(r"[:·]", m)[0].strip()


def expectations(man, rdir):
    """Scenario-specific '[inspect]' expectations (manifest field 'expect') measured on the baseline. Exploratory."""
    data = os.path.join(HERE, "out")
    scs = {s["id"]: s for s in man["scenarios"]}

    def get(prefix):
        sid = next((k for k in scs if k.startswith(prefix)), None)
        r = load_res(rdir, sid) if sid else None
        c = json.load(open(os.path.join(data, scs[sid]["files"]["json"]))) if r else None
        return sid, scs.get(sid), r, c

    def alerts(r, lo=0, hi=10 ** 9, typ="alert"):
        return [a for a in r["full"]["alerts"] if a["type"] == typ and lo <= a["bar"] < hi]

    def kinds(al):
        k = defaultdict(int)
        for a in al:
            k[msg_kind(a["message"])] += 1
        return dict(k)

    print("\n## Scenario-specific expectations measured on the baseline (exploratory; manifest field 'expect')")
    sid, sc, r, c = get("S02")
    if r:
        P = r["full"]["plots"]
        al = alerts(r, 610, 1000)
        ids = [P["_p id"][i] for i in range(610, 1000)]
        print(f"- {sid} flat block (bars 610-999, O=H=L=C): alert() events {len(al)} {kinds(al)}; target-id changes "
              f"{sum(1 for x, y in zip(ids, ids[1:]) if x != y)}; bars with a target {sum(1 for x in ids if x is not None)}/390; "
              f"_p atr at bar 999 {P['_p atr'][999]}; alerts on bars 1000-1009 {kinds(alerts(r, 1000, 1010))}")
    sid, sc, r, c = get("S42")
    if r:
        P = r["full"]["plots"]
        pool = [x for x in P["_p pool"] if x is not None]
        ev = sc["events"]
        tids = {lvl: sorted({P["_p id"][i] for i in range(len(c)) if P["DOL Price"][i] is not None and abs(P["DOL Price"][i] - lvl) < 1e-9}) for lvl in (101.0, 100.0)}
        nt = [a for a in alerts(r) if "new target" in a["message"]]
        at = defaultdict(int)
        for a in nt:
            m = LEVEL_RE.match(re.sub(r"^DOL Engine ▸ ", "", a["message"]))
            if m:
                at[m.group("px")] += 1
        print(f"- {sid} ({len(ev['pivot_high_bars'])} equal highs at 101.00, {len(ev['pivot_low_bars'])} equal lows at 100.00): "
              f"pool size max {max(pool)}, final {pool[-1]}; distinct target ids whose price is exactly 101.00: {len(tids[101.0])}, "
              f"100.00: {len(tids[100.0])}; 'new target' alerts {len(nt)}, the 6 most frequent prices {sorted(at.items(), key=lambda kv: -kv[1])[:6]}")
    sid, sc, r, c = get("S43")
    if r:
        P = r["full"]["plots"]
        ev = sc["events"]
        acc = ev["acceptance_bar"][0]
        L = ev["level"][0]
        hi_sw = max(c[b]["high"] for b in ev["sweep_bars"])       # the sweep wicks print at L + 1..4 ticks
        band = lambda x: x is not None and L - 1e-9 <= x <= hi_sw + 1e-9
        sw = [a for a in alerts(r, 0, acc + 1) if "swept" in a["message"]]
        swb = sorted({a["bar"] for a in sw})
        pxs = [LEVEL_RE.match(re.sub(r"^DOL Engine ▸ ", "", a["message"])) for a in sw]
        in_band = sum(1 for m in pxs if m and band(float(m.group("px").replace(",", ""))))
        tgt = [i for i in range(len(c)) if band(P["DOL Price"][i])]
        segs = sorted({P["_p id"][i] for i in tgt})
        after = [i for i in tgt if i > acc]
        print(f"- {sid} (12 sweeps of {L:.2f}, wick highs up to {hi_sw:.2f}, on bars {ev['sweep_bars']}; acceptance bar {acc}): "
              f"'target swept' alerts before acceptance {len(sw)} on {len(swb)} bars, of which on a sweep bar {sum(1 for b in swb if b in ev['sweep_bars'])} "
              f"and naming a price in [{L:.2f}, {hi_sw:.2f}] {in_band}; bars whose active target lies in that band {len(tgt)} "
              f"({len(segs)} target objects; after acceptance {len(after)}); _p liveSweep on the sweep bars {[P['_p liveSweep'][b] for b in ev['sweep_bars']]}")
    for pre in ("S23", "S24", "S26"):
        sid, sc, r, c = get(pre)
        if not r:
            continue
        P = r["full"]["plots"]
        A = atr14(c)
        rows = []
        for rb in sc["events"]["roll_bars"]:
            k = kinds(alerts(r, rb, rb + 3))
            d = [round(abs(P["DOL Price"][i] - c[i]["close"]) / A[i], 1) if P["DOL Price"][i] is not None else None for i in range(rb, min(rb + 6, len(c)))]
            rows.append(f"roll bar {rb}: alerts on bars {rb}-{rb + 2} {k}; target distance/ATR14 on bars {rb}..{rb + 5} {d}")
        print(f"- {sid}: " + "; ".join(rows))
    sid, sc, r, c = get("S25")
    if r:
        P = r["full"]["plots"]
        bad = sc["events"]["interleaved_bars"]
        ids = P["_p id"]
        seg_first = {}
        for i, x in enumerate(ids):
            if x is not None and (i == 0 or ids[i - 1] != x):
                seg_first.setdefault((x, P["DOL Price"][i]), i)
        fake_segs = []
        for (tid, px), f in seg_first.items():
            src = [b for b in bad if f - 50 <= b <= f and px is not None and (abs(px - c[b]["high"]) < 1e-9 or abs(px - c[b]["low"]) < 1e-9)]
            if src:
                fake_segs.append((tid, px, f, src[-1]))
        fset = {(t, p) for t, p, _, _ in fake_segs}
        fbars = sum(1 for i in range(len(c)) if (ids[i], P["DOL Price"][i]) in fset)
        ntb = sum(1 for x in P["DOL Price"] if x is not None)
        sw = [a for a in alerts(r) if a["bar"] in set(bad) and "swept" in a["message"]]
        print(f"- {sid} ({len(bad)} interleaved back-month prints): target objects whose price equals the high/low of such a print made "
              f"0-50 bars before the target first appears: {len(fake_segs)} of {len(seg_first)} target objects, active on {fbars} of {ntb} target bars; "
              f"examples (id, price, first bar, print bar) {fake_segs[:3]}; 'target swept' alerts on the print bars {len(sw)}")
    for pre in ("S39", "S40", "S41", "S45", "S38"):
        sid, sc, r, c = get(pre)
        if r:
            print(f"- {sid} (chart {sc['tf']}): series requested {r['full'].get('provider_requests')}; missing timeframes {r['full'].get('missing_tfs')}")
    for pre in ("S19", "S20", "S21"):
        sid, sc, r, c = get(pre)
        if r:
            P = r["full"]["plots"]
            allna = [k for k, v in P.items() if all(x is None for x in v)]
            first = {k: next((i for i, x in enumerate(v) if x is not None), None) for k, v in P.items() if k in ("DOL Price", "_p atr", "Ledger Hit %", "Draw Direction D")}
            print(f"- {sid}: plots na on every bar {allna}; first defined bar {first}; alert() events {kinds(alerts(r))}")
    sid, sc, r, c = get("S06")
    if r:
        ev = sc["events"]
        parts = []
        for k in ("wick_up", "wick_dn", "close_through", "bad_print", "v_reversal"):
            for b in ev[k]:
                parts.append(f"{k} {b}: {kinds(alerts(r, b, b + 1))}")
        print(f"- {sid} alerts on the event bars: " + "; ".join(parts))
    sid, sc, r, c = get("S49")
    if r:
        P = r["full"]["plots"]
        ev = sc["events"]
        n = len(c)
        rows = []
        for k in range(len(ev["fvg_bars"])):
            bot, top, typ = ev["fvg_bottom"][k], ev["fvg_top"][k], ev["fvg_type"][k]
            act = [i for i in range(n) if P["_p top"][i] is not None and abs(P["_p top"][i] - top) < 1e-9 and abs(P["_p bottom"][i] - bot) < 1e-9]
            ff = ev["full_fill_bar"][k]
            ft = ev["first_touch_bar"][k]
            rows.append((typ, bool(act), len([i for i in act if ff is not None and i > ff]),
                         len([i for i in act if ft is not None and i > ft]), act[-1] if act else None))
        for typ in ("partial", "full", "never"):
            rr = [x for x in rows if x[0] == typ]
            print(f"- {sid} {typ} gaps ({len(rr)}): ever the active target {sum(x[1] for x in rr)}; active bars after the gap was fully "
                  f"mitigated {sum(x[2] for x in rr)}; active bars after the first touch {sum(x[3] for x in rr)}; last active bar per gap {[x[4] for x in rr]}")
        print(f"- {sid} final drawings: boxes {[(b.get('top'), b.get('bottom'), b.get('left')) for b in r['full']['drawings']['boxes']]}")
    sid, sc, r, c = get("S50")
    if r:
        P = r["full"]["plots"]
        ev = sc["events"]
        st_hi = ev["stall_high"][0]
        bounds = ev["phase_starts"] + [len(c)]
        for k, ph in enumerate(ev["phases"]):
            a_, b_ = bounds[k], bounds[k + 1]
            d = [P["Draw Direction D"][i] for i in range(a_, b_) if P["Draw Direction D"][i] is not None]
            sides = [P["_p side"][i] for i in range(a_, b_) if P["_p side"][i] is not None]
            above = sum(1 for i in range(a_, b_) if P["DOL Price"][i] is not None and P["DOL Price"][i] > st_hi)
            print(f"- {sid} phase {ph} (bars {a_}-{b_ - 1}): Draw Direction D mean {sum(d) / max(1, len(d)):+.3f}, share > 0 "
                  f"{sum(1 for x in d if x > 0) / max(1, len(d)):.1%}; buy-side target share {sum(1 for x in sides if x == 1) / max(1, len(sides)):.1%} "
                  f"of {len(sides)} target bars; target above the stall high ({st_hi}) on {above} bars; alert() events {kinds(alerts(r, a_, b_))}")
    for pre in ("S08", "S12"):
        sid, sc, r, c = get(pre)
        if r:
            P = r["full"]["plots"]
            d = [x for x in P["Draw Direction D"] if x is not None]
            flips = kinds([a for a in alerts(r) if "flipped" in a["message"]])
            ann = sum(1 for x in P["_p annNow"] if x == 1)
            sides = [x for x in P["_p side"] if x is not None]
            print(f"- {sid}: Draw Direction D mean {sum(d) / len(d):+.3f}, share > 0 {sum(1 for x in d if x > 0) / len(d):.1%}, share == 0 "
                  f"{sum(1 for x in d if x == 0) / len(d):.1%}; draw-flip alerts {flips}; new-target announcements {ann} on {len(c)} bars; "
                  f"buy-side target share {sum(1 for x in sides if x == 1) / max(1, len(sides)):.1%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="baseline_v2")
    ap.add_argument("--control-tag", default="baseline_v2_calc20k")
    ap.add_argument("--catalogue", action="store_true", help="print the scenario catalogue and section-21 coverage only")
    ap.add_argument("--old-tag", default="baseline_v2_rerun_20261203",
                    help="a second run of the same script on the same data, for the determinism check")
    ap.add_argument("--harness-change-utc", default="2026-12-01T09:39:06Z",
                    help="mtime of the newest harness file (run_stress.mjs) used by --tag; a run started before it used an older harness")
    a = ap.parse_args()
    if a.catalogue:
        catalogue(json.load(open(os.path.join(HERE, "out", "manifest.json"))))
        return
    rdir = os.path.join(HERE, "out", "results", a.tag)
    man = json.load(open(os.path.join(HERE, "out", "manifest.json")))
    summ = json.load(open(os.path.join(rdir, "summary.json")))["results"]

    print("## Re-announcements of the same level within 10 bars (C3b), by cause")
    print("| Scenario | new-target alerts | re-announced, same object (A->B->A) | re-announced, another object at the same price | sweep re-alerts | 'PoT 0%' announcements |")
    print("|---|---:|---:|---:|---:|---:|")
    tot = defaultdict(int)
    for sc in man["scenarios"]:
        p = os.path.join(rdir, sc["id"] + ".json")
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        if not r.get("full", {}).get("ok"):
            continue
        F = r["full"]
        ids = F["plots"].get("_p id")
        lev = defaultdict(list)
        for al in F["alerts"]:
            if al["type"] != "alert":
                continue
            m = LEVEL_RE.match(al["message"])
            if m:
                lev[(m.group("kind").strip(), m.group("px"))].append(al["bar"])
        same_o = other_o = sweep = 0
        for (k, px), bars in lev.items():
            bars = sorted(bars)
            for x, y in zip(bars, bars[1:]):
                if 1 <= y - x <= 10:
                    if "new target" in k:
                        if ids and ids[x] is not None and ids[x] == ids[y]:
                            same_o += 1
                        else:
                            other_o += 1
                    else:
                        sweep += 1
        nt = sum(1 for al in F["alerts"] if al["type"] == "alert" and "new target" in al["message"])
        p0 = sum(1 for al in F["alerts"] if al["type"] == "alert" and "new target" in al["message"] and "PoT 0%" in al["message"])
        for k, v in (("nt", nt), ("same", same_o), ("other", other_o), ("sweep", sweep), ("p0", p0)):
            tot[k] += v
        print(f"| {sc['id']} | {nt} | {same_o} | {other_o} | {sweep} | {p0} |")
    print(f"| **total** | {tot['nt']} | {tot['same']} | {tot['other']} | {tot['sweep']} | {tot['p0']} |")

    print("\n## Alert storms (C3c): (type,id) firing on >= 4 of 5 consecutive bars, alert() calls only")
    st = defaultdict(lambda: [0, 0])
    for sid, chk in summ.items():
        for s in chk.get("C3_alerts", {}).get("storm_alerts", []) or []:
            if s["alert"].startswith("alert:"):
                key = re.sub(r"[:@].*", "", s["sample"]).strip()
                st[key][0] += 1
                st[key][1] += s["windows"]
    print("| Alert | scenarios with a storm | storm windows (total) |")
    print("|---|---:|---:|")
    for k, (ns, nw) in sorted(st.items(), key=lambda kv: -kv[1][1]):
        print(f"| {k} | {ns} | {nw} |")

    print("\n## Repaint (C6) on series longer than the 5,000-bar calculation window, and the calcBars=20000 control")
    print("| Scenario | tag | bars (full/prefix) | compared from bar | differing bars | DOL Price diffs | target-id diffs in the last 1000 prefix bars | Ledger diffs |")
    print("|---|---|---|---:|---:|---:|---:|---:|")
    for tag in (a.tag, a.control_tag):
        d = os.path.join(HERE, "out", "results", tag)
        if not os.path.isdir(d):
            continue
        for sc in man["scenarios"]:
            p = os.path.join(d, sc["id"] + ".json")
            if not os.path.exists(p):
                continue
            r = json.load(open(p))
            if not (r.get("prefix") or {}).get("ok"):
                continue
            N, nb = len(r["full"]["times"]), r["prefix"]["bars"]
            W = 20000 if tag == a.control_tag else 5000
            if tag == a.tag and N <= W:
                continue
            s0 = max(0, N - 1 - W)
            F, P = r["full"]["plots"], r["prefix"]["plots"]
            def nd(p, lo=s0):
                return sum(1 for i in range(lo, nb) if not same(F[p][i], P[p][i]))
            anyd = sum(1 for i in range(s0, nb) if any(not same(F[p][i], P[p][i]) for p in ("DOL Price", "DOL Score", "Draw Direction D", "Ledger Hit %", "_p id", "_p side")))
            print(f"| {sc['id']} | {tag} | {N}/{nb} | {s0} | {anyd} | {nd('DOL Price')} | {nd('_p id', max(s0, nb - 1000))} | {nd('Ledger Hit %')} |")

    print("\n## Alert rates across scenarios (scenarios with >= 150 bars; scenario-cluster bootstrap)")
    print("The scenarios are constructions, not a random sample of markets: the interval describes the spread across this "
          "suite (10,000 resamples of scenarios, percentile 95%), not a population rate.")
    rows = []
    for sc in man["scenarios"]:
        r = load_res(rdir, sc["id"])
        c3 = summ.get(sc["id"], {}).get("C3_alerts", {})
        if not r or sc["n_bars"] < 150 or "n_alert_events" not in c3:
            continue
        al = [x for x in r["full"]["alerts"] if x["type"] == "alert"]
        nb = sc["n_bars"]
        rows.append({"new target / 100 bars": 100.0 * sum(1 for x in al if "new target" in x["message"]) / nb,
                     "new iFVG / 100 bars": 100.0 * sum(1 for x in al if "new iFVG" in x["message"]) / nb,
                     "target swept / 100 bars": 100.0 * sum(1 for x in al if "swept" in x["message"]) / nb,
                     "C3b level re-alerts / 1000 bars": 1000.0 * c3["level_realerts_within_10"] / nb,
                     "C3c storm windows (alert()) / 1000 bars": 1000.0 * sum(x["windows"] for x in c3["storm_alerts"] if x["alert"].startswith("alert:")) / nb})
    if rows:
        import random as _r
        rng = _r.Random(13)
        print(f"| Rate (n = {len(rows)} scenarios) | mean | 95% interval | min | max |")
        print("|---|---:|---|---:|---:|")
        for k in rows[0]:
            v = [x[k] for x in rows]
            bs = sorted(sum(rng.choice(v) for _ in v) / len(v) for _ in range(10000))
            print(f"| {k} | {sum(v) / len(v):.2f} | [{bs[249]:.2f}, {bs[9749]:.2f}] | {min(v):.2f} | {max(v):.2f} |")

    print("\n## Target coverage and run time")
    print("| Scenario | bars | target coverage after warm-up | ms | bars/s | final drawings |")
    print("|---|---:|---:|---:|---:|---|")
    for sid, chk in summ.items():
        c2 = chk.get("C2_defined", {})
        pf = chk.get("C9_perf", {})
        print(f"| {sid} | {next(s['n_bars'] for s in man['scenarios'] if s['id'] == sid)} | {c2.get('target_coverage_after_warmup', '')} | {pf.get('ms', '')} | {pf.get('bars_per_s', '')} | {pf.get('drawings', '')} |")
    extra(man, rdir, summ, a)
    expectations(man, rdir)


if __name__ == "__main__":
    main()
