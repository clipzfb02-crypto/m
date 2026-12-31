"""Checks of coder a's modules without any return figure: result format, trade counts, placebo time, look-ahead."""
import importlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from acommon import el

IDS = ["t07", "t08", "t09", "t10", "t11", "t12", "t13", "t14", "t17"]


def main(ids, cuts):
    out = os.path.join(el.E, "match")
    for t in ids:
        m = importlib.import_module(t)
        t0 = time.time()
        r = m.run(end="2022-12-31")
        dt = time.time() - t0
        el.check_result(r, m.META)
        d = r.daily
        line = [t, f"run {dt:.1f}s", f"daily {d.index[0].date()}..{d.index[-1].date()} n={len(d)} held={int(el._held(d).sum())}"]
        if r.trades is not None:
            r.trades.to_parquet(os.path.join(out, f"a_{t}.parquet"))
            n = {q: int(el.period_mask(r.trades.entry_time, m.META[q]).sum()) for q in "DC"}
            line.append(f"trades {len(r.trades)} D/C {n} open {int(r.trades.exit_time.isna().sum())} long {int((r.trades.direction > 0).sum())}")
            # the trades and the daily path hold the same money (only the difference is shown)
            line.append(f"|sum(trades)-sum(daily)|={abs(r.trades.net.sum() - el.net(d).sum()):.1e}")
        if r.weights is not None:
            r.weights.to_parquet(os.path.join(out, f"a_{t}.parquet"))
            line.append(f"weights {r.weights.shape}")
        line.append("variants " + str({k: (str(v.index[0].date()), len(v), int((v.e_mkt != 0).sum()) if "e_mkt" in v else -1) for k, v in r.variants.items()}))
        rng = np.random.default_rng(1)
        t0 = time.time()
        held = []
        for _ in range(100):
            q = m.placebo(rng, r)
            held.append(int(el._held(q.daily).sum()))
        el.check_result(el.Result(q.daily, r.trades, r.weights), m.META)
        assert q.daily.index.equals(d.index)
        line.append(f"placebo {10 * (time.time() - t0):.1f}ms each, held {min(held)}..{max(held)}, cost sum ratio {q.daily.cost_base.sum() / d.cost_base.sum():.3f}")
        print(" | ".join(line), flush=True)
        for group in ("NEIGHBOURS", "SECONDARY"):
            c = {}
            for k, P in getattr(m, group).items():
                z = m.run(P=P, end="2022-12-31")
                el.check_result(z, m.META)
                c[k] = len(z.trades) if z.trades is not None else int(el._held(z.daily).sum())
            print("   ", group, c, flush=True)
        if cuts:
            t0 = time.time()
            print("    look-ahead failures:", el.lookahead_check(m, cuts), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[2:] or IDS, int(sys.argv[1]) if len(sys.argv) > 1 else 0)
