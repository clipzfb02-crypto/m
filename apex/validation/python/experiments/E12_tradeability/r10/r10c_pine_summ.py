"""R10 (2026-12-04): summary of before/after PineTS runs of the M22 sketch.
usage: r10c_pine_summ.py RUN.json ...            cost (bp of price) outside/inside 16:00-18:00 ET, na bars, thin, break flags
       r10c_pine_summ.py --events RUN.json ...   tier-A/F POOR and MARGINAL bars (ET) and "event risk unknown" at the last bar"""
import json
import sys
import numpy as np
import pandas as pd

args = sys.argv[1:]
events = bool(args) and args[0] == "--events"
for f in args[1:] if events else args:
    j = json.load(open(f))
    t = pd.to_datetime(np.array(j["times"], dtype="int64"), unit="ms", utc=True).tz_convert("America/New_York").tz_localize(None)
    P = {k: np.array([np.nan if v is None else v for v in j["plots"][k]], float) for k in j["plots"]}
    name = f.split("/")[-1]
    if events:
        print(f"{name}: bars {len(t)}; event risk unknown at the last bar {int(P['dbg_evUnknown'][-1])}")
        for k in ("dbg_evApoor", "dbg_evAmarg"):
            tt = t[P[k] == 1]
            print(f"  {k[4:]}: {len(tt)} bars" + (f", {tt[0]:%m-%d %H:%M} .. {tt[-1]:%m-%d %H:%M}" if len(tt) else ""))
        continue
    thinw = (t.hour >= 16) & (t.hour < 18)
    bp = P["dbg_cost_bp"]

    def rng(x):
        x = x[np.isfinite(x)]
        return "na" if len(x) == 0 else f"{np.min(x):.4g}-{np.max(x):.4g}"
    extra = "".join(f"; {k[4:]} {int(np.nansum(P[k]))}" for k in ("dbg_hasPre", "dbg_isCME") if k in P)
    print(f"{name}: bars {len(t)}; cost bp outside 16-18 ET {rng(bp[~thinw])}, inside {rng(bp[thinw])}; "
          f"cost na bars {int(np.isnan(P['dbg_cost']).sum())}; thin bars {int(np.nansum(P['dbg_thin']))}; "
          f"break bars {int(np.nansum(P['dbg_break']))}{extra}")
