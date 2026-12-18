#!/usr/bin/env python3
"""run_python_ref.py: run a Python reference implementation over the E13 stress suite and write results in the
same schema as run_stress.mjs (PineTS), so check_stress.py applies the identical checks to both.

The reference is a module exposing

    def run(candles: list[dict], scenario: dict, confirmed: list[bool]) -> dict

  candles    [{open, high, low, close, volume (float or nan), openTime, closeTime}, ...] (the scenario JSON)
  scenario   the manifest entry (tf, symbol, symbol_info, tick, events, ...)
  confirmed  one flag per bar; False only for a partial real-time bar (C7 replay)
  returns    {"plots": {name: [float|None per bar]},
              "alerts": [{"type": "alert"|"alertcondition", "id": str, "message": str,
                          "freq": "once_per_bar"|"once_per_bar_close"|None, "bar": int}],
              "drawings": {"lines": [{"y1", "y2"}], "boxes": [{"top", "bottom"}], "labels": [{"y", "yloc"}],
                           "polylines": [{"points": [{"price"}]}]}}            (drawings optional)

Rules the reference must follow so the checks mean the same thing as in PineTS: bar i may only use candles[0..i];
logic gated on confirmation must use confirmed[i]; alerts fire at most per the stated freq.

Usage:
  python3 run_python_ref.py --module example_ref --tag pyref_example [--only S01,S47] [--no-repaint] [--no-realtime]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))


def enc(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(f):
        return None
    if math.isinf(f):
        return "Inf" if f > 0 else "-Inf"
    return f


def load(path):
    with open(path) as f:
        rows = json.load(f)
    for r in rows:
        if r.get("volume") is None:
            r["volume"] = float("nan")
    return rows


def normalise(out, n, times):
    plots = {k: [enc(x) for x in v] + [None] * (n - len(v)) for k, v in (out.get("plots") or {}).items()}
    alerts = [{"type": a.get("type", "alert"), "id": str(a.get("id")), "title": a.get("title"), "message": a.get("message", ""),
               "freq": a.get("freq"), "bar": int(a["bar"]), "time": times[int(a["bar"])]} for a in (out.get("alerts") or [])]
    dr = out.get("drawings") or {"lines": [], "boxes": [], "labels": [], "polylines": []}
    return plots, alerts, dr


def run_one(mod, candles, sc, confirmed):
    t0 = time.time()
    out = mod.run([dict(c) for c in candles], sc, confirmed)
    ms = int((time.time() - t0) * 1000)
    times = [c["openTime"] for c in candles]
    plots, alerts, dr = normalise(out, len(candles), times)
    return {"ok": True, "ms": ms, "times": times, "plots": plots, "alerts": alerts, "drawings": dr, "warnings": []}


def err(e):
    return {"message": f"{type(e).__name__}: {e}", "stack": traceback.format_exc()[-2000:]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", required=True, help="importable module with run(candles, scenario, confirmed)")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--manifest", default=os.path.join(HERE, "out", "manifest.json"))
    ap.add_argument("--results", default=os.path.join(HERE, "out", "results"))
    ap.add_argument("--only", default=None)
    ap.add_argument("--skip", default=None)
    ap.add_argument("--no-repaint", action="store_true")
    ap.add_argument("--no-realtime", action="store_true")
    a = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    mod = importlib.import_module(a.module)
    with open(a.manifest) as f:
        man = json.load(f)
    data_dir = os.path.dirname(os.path.abspath(a.manifest))
    rdir = os.path.join(a.results, a.tag)
    os.makedirs(rdir, exist_ok=True)
    only = [s for s in (a.only or "").split(",") if s]
    skip = [s for s in (a.skip or "").split(",") if s]
    src_path = getattr(mod, "__file__", "")
    src_sha = hashlib.sha256(open(src_path, "rb").read()).hexdigest() if src_path and os.path.exists(src_path) else None
    for sc in man["scenarios"]:
        if (only and not any(sc["id"].startswith(o) for o in only)) or any(sc["id"].startswith(s) for s in skip):
            continue
        candles = load(os.path.join(data_dir, sc["files"]["json"]))
        n = len(candles)
        res = {"id": sc["id"], "tag": a.tag, "script": src_path, "script_sha256": src_sha, "implementation": "python",
               "n_bars": n, "chart_tf": sc["tf"], "mintick": (sc.get("symbol_info") or {}).get("mintick") or sc.get("tick")}
        try:
            res["full"] = run_one(mod, candles, sc, [True] * n)
        except Exception as e:  # noqa: BLE001 - any exception is a C1 failure
            res["full"] = {"ok": False, "error": err(e)}
        if not a.no_repaint and sc.get("repaint_cut") and res["full"].get("ok") and n > sc["repaint_cut"] + 1:
            nb = n - sc["repaint_cut"]
            try:
                x = run_one(mod, candles[:nb], sc, [True] * nb)
                res["prefix"] = {"ok": True, "ms": x["ms"], "bars": nb, "times": x["times"], "plots": x["plots"], "alerts": x["alerts"]}
            except Exception as e:  # noqa: BLE001
                res["prefix"] = {"ok": False, "bars": nb, "error": err(e)}
        if not a.no_realtime and sc.get("ticks"):
            with open(os.path.join(data_dir, sc["ticks"]["json"])) as f:
                ticks = json.load(f)
            recs = []

            def keep(x, i):
                return {"plots": {k: v[i] for k, v in x["plots"].items()}, "alerts": [al for al in x["alerts"] if al["bar"] == i]}
            for t in ticks:
                part = {k: t[k] for k in ("open", "high", "low", "close", "volume", "openTime", "closeTime")}
                if part["volume"] is None:
                    part["volume"] = float("nan")
                bars = candles[: t["bar"]] + [part]
                try:
                    x = run_one(mod, bars, sc, [True] * (len(bars) - 1) + [False])
                    nn = len(bars)
                    recs.append({"bar": t["bar"], "seq": t["seq"], "final": t["final"], "close": t["close"], "ok": True, "ms": x["ms"], "n": nn,
                                 "last": keep(x, nn - 1), "prev": keep(x, nn - 2) if nn > 1 else None, "confirmed_last": 0})
                except Exception as e:  # noqa: BLE001
                    recs.append({"bar": t["bar"], "seq": t["seq"], "ok": False, "error": err(e)})
            lb = max(t["bar"] for t in ticks)
            try:
                x = run_one(mod, candles[: lb + 1], sc, [True] * (lb + 1))
                post = {"bar": lb, "ok": True, "last": keep(x, lb), "confirmed_last": 1}
            except Exception as e:  # noqa: BLE001
                post = {"bar": lb, "ok": False, "error": err(e)}
            res["realtime"] = {"ticks": recs, "post": post}
        with open(os.path.join(rdir, sc["id"] + ".json"), "w") as f:
            json.dump(res, f)
        print(f"{sc['id']}: {'ok' if res['full'].get('ok') else 'FAILED ' + res['full']['error']['message']}", flush=True)


if __name__ == "__main__":
    main()
