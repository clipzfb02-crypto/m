"""example_ref.py: a deliberately small Python reference used only to prove the Python side of the stress pipeline
(run_python_ref.py -> check_stress.py). It is NOT APEX and NOT DOL v2.

Model (causal; bar i uses bars 0..i only):
  * ATR = Wilder RMA of true range, length 14 (as ta.atr).
  * Swing pivots of length 5, known 5 bars after the pivot bar (no backdating of the signal bar).
  * Bias = sign(close - SMA50) (0 until 50 bars).
  * Target = nearest untouched pivot high above the close when bias >= 0, else the nearest untouched pivot low
    below the close. Pivots are deleted when price trades through them (on confirmed bars only).
  * Alerts: "REF > new target: <PH|PL> @ <price>" (once per bar close) when the target changes; "REF > target
    swept: ... @ <price>" (once per bar) when the current bar trades through the active target.
"""
import math


def run(candles, scenario, confirmed):
    n = len(candles)
    P = {k: [None] * n for k in ("DOL Price", "_p side", "_p top", "_p bottom", "_p id", "Draw Direction D",
                                 "_p atr", "_p annNow", "_p liveSweep", "_p confirmed")}
    alerts = []
    tick = (scenario.get("symbol_info") or {}).get("mintick") or scenario.get("tick") or 0.0
    atr = None
    pivots = []              # [id, price, side]
    nid = 0
    active = None            # (id, price, side)
    closes = []
    for i, c in enumerate(candles):
        h, l, cl = c["high"], c["low"], c["close"]
        tr = h - l if i == 0 else max(h, candles[i - 1]["close"]) - min(l, candles[i - 1]["close"])
        atr = tr if atr is None else atr + (tr - atr) / 14.0
        P["_p atr"][i] = atr if i >= 13 else None
        closes.append(cl)
        bias = 0.0
        if i >= 49:
            sma = sum(closes[-50:]) / 50.0
            bias = 1.0 if cl > sma else -1.0 if cl < sma else 0.0
        P["Draw Direction D"][i] = bias
        P["_p confirmed"][i] = 1 if confirmed[i] else 0
        # live sweep against the committed target (every tick)
        live = active is not None and ((active[2] == 1 and h > active[1]) or (active[2] == -1 and l < active[1]))
        P["_p liveSweep"][i] = 1 if live else 0
        if live:
            alerts.append({"type": "alert", "id": "sweep", "message": f"REF > target swept: {'PH' if active[2] == 1 else 'PL'} @ {active[1]}",
                           "freq": "once_per_bar", "bar": i})
        ann = 0
        if confirmed[i]:
            # pivots confirmed now (pivot bar i-5)
            k = i - 5
            if k >= 5:
                win = candles[k - 5: k + 6]
                if candles[k]["high"] == max(x["high"] for x in win) and all(x["high"] < candles[k]["high"] for j, x in enumerate(win) if j > 5):
                    nid += 1
                    pivots.append([nid, candles[k]["high"], 1])
                if candles[k]["low"] == min(x["low"] for x in win) and all(x["low"] > candles[k]["low"] for j, x in enumerate(win) if j > 5):
                    nid += 1
                    pivots.append([nid, candles[k]["low"], -1])
            # delete pivots traded through on this bar
            pivots = [p for p in pivots if not ((p[2] == 1 and h > p[1]) or (p[2] == -1 and l < p[1]))]
            cand = [p for p in pivots if (p[2] == 1 and p[1] > cl and bias >= 0) or (p[2] == -1 and p[1] < cl and bias < 0)]
            new = min(cand, key=lambda p: abs(p[1] - cl)) if cand else None
            new_t = (new[0], new[1], new[2]) if new else None
            if new_t and (active is None or new_t[0] != active[0]):
                ann = 1
                alerts.append({"type": "alert", "id": "newtarget", "message": f"REF > new target: {'PH' if new_t[2] == 1 else 'PL'} @ {new_t[1]}",
                               "freq": "once_per_bar_close", "bar": i})
            active = new_t
        P["_p annNow"][i] = ann
        if active is not None:
            P["DOL Price"][i] = P["_p top"][i] = P["_p bottom"][i] = active[1]
            P["_p side"][i] = active[2]
            P["_p id"][i] = active[0]
    return {"plots": P, "alerts": alerts, "drawings": {"lines": [], "boxes": [], "labels": [], "polylines": []}}
