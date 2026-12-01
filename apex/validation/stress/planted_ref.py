"""planted_ref.py: example_ref with deliberately planted defects (positive controls for the stress checks).
Each defect must be caught by the named check; selftest.py asserts it. NOT an indicator."""
import example_ref


def run(candles, scenario, confirmed):
    out = example_ref.run(candles, scenario, confirmed)
    P, A = out["plots"], out["alerts"]
    n = len(candles)
    D = P["Draw Direction D"]
    # C6 repaint: the direction at bar i peeks 3 bars ahead (like an unconfirmed pivot backdated 3 bars).
    # NB: a lookahead that only flips a +-1 value at one bar is caught by a single prefix cut with about 50%
    # probability (the values can coincide); a continuous value or several affected bars is caught almost surely.
    for i in range(n):
        j = min(i + 3, n - 1)
        a = P["_p atr"][i] or 1.0
        D[i] = max(-1.0, min(1.0, (candles[j]["close"] - candles[i]["close"]) / (10.0 * a)))
    if n > 300:
        D[100] = None                          # C2(a) na in an always-defined plot
        P["_p atr"][200] = float("inf")        # C2(b) infinity
        D[300] = 2.0                           # C2(c) out of declared range
    if n > 400 and P["DOL Price"][400] is not None:
        c = candles[400]["close"]
        P["DOL Price"][400] = P["_p top"][400] = P["_p bottom"][400] = c - 5.0 * max(P["_p atr"][400] or 1.0, 1e-9)
        P["_p side"][400] = 1                  # C4(b) buy-side target below the close
    if n > 500:
        A.append({"type": "alert", "id": "dup", "message": "PLANTED duplicate", "freq": "once_per_bar_close", "bar": 500})
        A.append({"type": "alert", "id": "dup", "message": "PLANTED duplicate", "freq": "once_per_bar_close", "bar": 500})  # C3(a)
    if not confirmed[-1]:
        P["_p annNow"][-1] = 1                 # C7(b) confirmed-only event on an unconfirmed tick
        if n > 1 and P["DOL Price"][n - 2] is not None:
            P["DOL Price"][n - 2] += 1.0       # C7(a) the confirmed bar's value depends on the live tick
    tick = (scenario.get("symbol_info") or {}).get("mintick") or scenario.get("tick") or 0.0
    if n > 520:
        # C4(c): a buy-side target whose zone the bar trades into (high > bottom) is still the same target next bar
        i = next((k for k in range(450, 470) if candles[k]["high"] > candles[k]["close"]), None)
        if i is not None:
            c, h = candles[i]["close"], candles[i]["high"]
            lvl = c + (h - c) / 2.0
            lvl2 = max(candles[i + 1]["close"], lvl)
            for k, v in ((i, lvl), (i + 1, lvl2)):
                P["DOL Price"][k] = P["_p top"][k] = P["_p bottom"][k] = v
                P["_p side"][k], P["_p id"][k] = 1, 999999
        # C4(d): a target 100 ATR above the close
        j = 500
        P["DOL Price"][j] = P["_p top"][j] = P["_p bottom"][j] = candles[j]["close"] + 100.0 * max(P["_p atr"][j] or 0.0, tick, 1e-9)
        P["_p side"][j], P["_p id"][j] = 1, 888888
    if n > 710:
        for k in range(700, 705):                  # C3(c): the same alert on 5 consecutive bars (storm)
            A.append({"type": "alert", "id": "storm", "message": "PLANTED storm", "freq": "once_per_bar_close", "bar": k})
    # C8: a scale-dependent rule: new-target alerts are dropped when the target is closer than 25 price units
    # (an absolute threshold; at FX prices every target is closer, at BTC prices almost none is)
    A[:] = [a for a in A if not (a.get("id") == "newtarget" and P["DOL Price"][a["bar"]] is not None
                                 and abs(P["DOL Price"][a["bar"]] - candles[a["bar"]]["close"]) < 25.0)]
    out["drawings"]["lines"].append({"y1": 1e9, "y2": candles[-1]["close"]})   # C5 out of bounds
    return out
