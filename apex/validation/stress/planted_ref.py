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
    out["drawings"]["lines"].append({"y1": 1e9, "y2": candles[-1]["close"]})   # C5 out of bounds
    return out
