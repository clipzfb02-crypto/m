"""E11 data checks: timestamps are UTC bar-open (CME daily halt lands at 21-22 UTC in EDT and 22-23 UTC in EST),
and the evidence behind the GC / YM / RTY vendor-1h exclusions."""
import json

import numpy as np
import pandas as pd

import e11lib as E

out = {}
for rid, tf, st, en in (("ES", "1m", None, None), ("NQL", "1m", "2024-06-01", "2024-07-31"),
                        ("NQL", "1m", "2024-12-01", "2025-01-31"), ("GC", "1m", None, None), ("BTC", "1h", "2024-01-01", "2024-12-31")):
    d = E.load(rid, tf, st, en)
    ts = pd.to_datetime(d.time, unit="ms", utc=True)
    wk = ts.dt.weekday < 5
    cnt = ts[wk].dt.hour.value_counts().reindex(range(24), fill_value=0)
    out[f"{rid}_{tf}_{st}"] = dict(n=len(d), first=str(ts.iloc[0]), last=str(ts.iloc[-1]),
                                   emptiest_hours_utc=cnt.sort_values().head(3).to_dict(),
                                   weekend_share=float((ts.dt.weekday >= 5).mean()))
c = E.AD.catalog()["datasets"]
for k in ("GC", "YM", "RTY", "ES", "NQ", "CL", "SI"):
    f = c[k]["files"]
    out[f"catalog_{k}"] = {tf: dict(status=f[tf].get("status"), reason=f[tf].get("reason"),
                                    flags=f[tf].get("flag_counts"), bars=f[tf].get("bars"))
                           for tf in ("1h", "1h_vendor") if tf in f}
    out[f"catalog_{k}"]["vendor_1h_vs_1m"] = str(c[k].get("vendor_1h_vs_1m"))[:400]
json.dump(out, open(f"{E.OUT}/datacheck.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str)[:6000])
