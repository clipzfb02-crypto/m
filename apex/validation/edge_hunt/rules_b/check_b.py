"""Form checks, look-ahead check, trade counts, saved trades. Prints no returns."""
import importlib
import sys
import time

import pandas as pd
from common_b import el

for tid in sys.argv[2:]:
    m = importlib.import_module(tid)
    t0 = time.time()
    r = m.run(end="2022-12-31")
    el.check_result(r, m.META)
    miss = [v for v in m.META["needs"] if v not in r.variants] + [v for v in ("c1559",) if "c1555" in r.variants and v not in r.variants]
    print(tid, "daily", len(r.daily), r.daily.index[0].date(), r.daily.index[-1].date(), "missing variants", miss, f"{time.time()-t0:.1f}s")
    for k, v in r.variants.items():
        e = v[[c for c in v if c.startswith("e_")]].iloc[:, 0]
        print("   ", k, len(v), v.index[0].date(), "days with a position", int((e != 0).sum()), "entries", int(((e != 0) & (e.shift(fill_value=0) == 0)).sum()))
    out = r.trades if r.trades is not None else r.weights.reset_index()
    if r.trades is not None:
        t = r.trades
        D, C = m.META["D"], m.META["C"]
        for nm, ps in (("D", [D]), ("C", C if isinstance(C, list) else [C])):
            k = sum(((t.entry_time >= a) & (t.entry_time < pd.Timestamp(b) + pd.Timedelta(days=1))).sum() for a, b in ps)
            h = sum((r.daily.loc[a:b].filter(like="e_").iloc[:, 0] != 0).sum() for a, b in ps)
            print("   ", nm, "trades", k, "days held", h)
        print("    all", len(t), "long", int((t.direction > 0).sum()), "short", int((t.direction < 0).sum()), "open at the end", int(t.exit_time.isna().sum()))
        out = t.drop(columns="net")
    else:
        w = r.weights
        print("    weight days", len(w), "nonzero", int((w.stock != 0).sum()))
    out.to_parquet(f"../match/b_{tid}.parquet")
    if int(sys.argv[1]):
        t0 = time.time()
        print("    look-ahead failures", el.lookahead_check(m, int(sys.argv[1])), f"{time.time()-t0:.0f}s", flush=True)
