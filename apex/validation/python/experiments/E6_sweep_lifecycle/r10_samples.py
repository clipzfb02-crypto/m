# R10 red-team (E6): independent re-derivation of the sampled live levels that feed the approach band (B.5) and expiry
# (B.6): every 5th bar, every live level within 6 ATR (d = distance at the close / ATR[t]), with its AS-OF price, age,
# split (IS purged when t + 20 reaches OOS) and reach within H = 3, 5, 10, 20 (strict trade-through in t+1..t+H, same
# segment). Uses the from-scratch loader / levels / lifecycle of r10_independent.py (no e6lib), then compares sample by
# sample with the pipeline's obj['sm'] and recomputes the IS reach curve at H = 10 and the d50 crossing.
# Usage: python r10_samples.py SYM TF       -> out/r10/samples_<SYM>_<TF>.txt
import pickle, sys
import numpy as np, pandas as pd
import r10_independent as RI


def main(sym, tf):
    d = RI.load(sym, tf)
    c = RI.candidates(d)
    lv, hist = RI.lifecycle(d, c)
    h, l, cl, atr, seg = d.high.values, d.low.values, d.close.values, d.atr.values, d.seg.values
    n = len(d)
    lab, oos_first, day = RI.split(d)
    av, en, sd = lv.avail.values, lv.end.values, lv.side.values
    keep = ~lv.reason.isin([5, 7]).values
    rows = []
    idx = np.flatnonzero(keep)
    for t in range(0, n, 5):
        if not (atr[t] > 0):
            continue
        live = idx[(av[idx] <= t) & ((en[idx] < 0) | (en[idx] > t))]
        for j in live:
            px = RI.price_asof(hist, j, t, lv.price.values[j])
            dd = sd[j] * (px - cl[t]) / atr[t]
            if dd <= 6.0:
                rows.append((j, t, px, dd))
    S = pd.DataFrame(rows, columns=["lv", "t", "px", "d"])
    S["side"] = sd[S.lv.values]
    for H in (3, 5, 10, 20):
        r = np.full(len(S), -1, np.int8)
        for k, (t, px, s) in enumerate(zip(S.t.values, S.px.values, S.side.values)):
            if t + H < n and seg[t + H] == seg[t]:
                w = slice(t + 1, t + H + 1)
                r[k] = int(h[w].max() > px) if s == 1 else int(l[w].min() < px)
        S[f"r{H}"] = r
    sp = lab[S.t.values].copy(); sp[(sp == 0) & (S.t.values + 20 >= oos_first)] = -2
    S["split"] = sp
    S["age_days"] = day[S.t.values] - day[av[S.lv.values]]
    o = pickle.load(open(RI.HERE + f"/out/obj_{sym}_{tf}.pkl", "rb"))
    sm = o["sm"]
    lines = [f"== {sym} {tf}: samples mine {len(S)} pipeline {len(sm)}"]
    a = S.set_index(["lv", "t"]).sort_index(); b = sm.set_index(["lv", "t"]).sort_index()
    common = a.index.intersection(b.index)
    lines.append(f"   identical (level, bar) keys {len(common)}; only mine {len(a.index.difference(b.index))}; "
                 f"only pipeline {len(b.index.difference(a.index))}")
    a, b = a.loc[common], b.loc[common]
    lines.append(f"   max |d diff| {np.max(np.abs(a.d.values - b.d.values.astype(float))):.2e} (pipeline stores float32); "
                 f"price diffs {int((np.abs(a.px.values - b.px.values) > 1e-9).sum())}; "
                 + "; ".join(f"r{H} mismatches {int((a[f'r{H}'].values != b[f'r{H}'].values).sum())}" for H in (3, 5, 10, 20))
                 + f"; split mismatches {int((a.split.values != b.split.values).sum())}; age_days mismatches "
                 f"{int((a.age_days.values != b.age_days.values).sum())}")
    x = S[(S.split == 0) & (S.r10 >= 0)]
    bins = np.clip((x.d.values / 0.1).astype(int), 0, 59)
    cur = pd.Series(x.r10.values.astype(float)).groupby(bins).mean()
    lines.append("   IS reach within 10 bars by distance (ATR): " +
                 ", ".join(f"{(k + 0.5) * 0.1:.2f}:{v:.3f}" for k, v in cur.items() if k in (0, 2, 4, 6, 10, 14, 20)))
    txt = "\n".join(lines); print(txt)
    open(RI.OUT + f"samples_{sym}_{tf}.txt", "w").write(txt + "\n")


if __name__ == "__main__":
    import json  # noqa: F401  (r10_independent expects json at module level only in its own __main__)
    main(sys.argv[1], sys.argv[2])
