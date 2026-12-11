# R10 red-team (E6): detect GC-style contract-month interleaving ("island" bars) in every dataset x TF used by E6.
# An island is a run of 1-3 bars that opens with a gap of > G ATR and is followed by a gap of > G/2 ATR in the
# opposite direction that returns to within 0.5 ATR of the pre-island close (the price "teleports" to another contract
# month and back). Output: out/r10/islands.txt and out/r10/islands.pkl {(SYM, TF): bool mask of island bars}.
import pickle, sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle")
import e6lib as L
G = 2.0
res, lines = {}, []
for tf in L.TFS:
    for nm in L.DATASETS[tf]:
        o = pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb")); b = o["bars"]
        O, C, A, seg = b["open"], b["close"], b["atr"], b["seg"]
        n = len(C); isl = np.zeros(n, bool); runs = []
        for t in range(1, n - 1):
            if not (A[t - 1] > 0) or seg[t] != seg[t - 1]:
                continue
            g_in = (O[t] - C[t - 1]) / A[t - 1]
            if abs(g_in) <= G:
                continue
            for w in (1, 2, 3):
                e = t + w
                if e >= n or seg[e] != seg[t]:
                    break
                g_out = (O[e] - C[e - 1]) / A[t - 1]
                if np.sign(g_out) == -np.sign(g_in) and abs(g_out) > G / 2 and abs(O[e] - C[t - 1]) <= 0.5 * A[t - 1]:
                    isl[t:e] = True; runs.append((t, w, round(float(g_in), 1))); break
        ev = o["ev"]
        # events touched by islands: the sweep bar, any bar between level creation and the decision window, or the
        # level's own origin bar is an island bar
        ib = np.flatnonzero(isl)
        cum = np.r_[0, np.cumsum(isl)]
        ts = ev.ts.values; av = ev.avail.values; org = ev.origin.values
        hit_ts = isl[ts]
        span = (cum[np.minimum(ts + 20, n)] - cum[np.minimum(org, n)]) > 0   # island anywhere from origin to ts+19
        res[(nm, tf)] = {"mask": isl, "ev_ts_island": hit_ts, "ev_span_island": span}
        dates = sorted(set(pd.to_datetime(b["dates"][ib]).strftime("%Y-%m").tolist()))
        lines.append(f"{tf:3s} {nm:4s}: island bars {int(isl.sum())} in {len(runs)} runs; months {dates[:8]}; "
                     f"events {len(ev)}: sweep bar is an island {int(hit_ts.sum())} ({100 * hit_ts.mean():.2f}%), "
                     f"island between origin and ts+19 {int(span.sum())} ({100 * span.mean():.2f}%)")
txt = "\n".join(lines); print(txt)
open(L.OUT + "r10/islands.txt", "w").write(txt + "\n")
pickle.dump(res, open(L.OUT + "r10/islands.pkl", "wb"))
