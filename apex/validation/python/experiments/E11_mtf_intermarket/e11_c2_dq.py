"""E11 C2 data-quality sensitivity (added after the C2 primary run; disclosed as a deviation in the report).

Researcher B's panels were built from the raw vendor 5m / 15m / 1h files in study/smt_data. The data lab (apexdata)
later flagged bars in some of those series:
  * GC has a declared excluded window from 2026-03-26 22:00 UTC (a thin expiring-contract segment), which falls inside
    C2's OOS period;
  * YM / RTY vendor 1h exceed the 1% off-contract rule (already covered by the noYMRTY1h sensitivity);
  * SI, 6E, 6B, MBT and especially MET (19% of 1m bars) carry off-contract / stale flags.
The panels have no bar timestamps, only the UTC day, so the filters work at the (symbol, timeframe, UTC day) level.

  GCwin  : drop GC/SI and SI/GC rows from UTC day 2026-03-26 on (GC's excluded window).
  strict : drop every row on a UTC day where the chart OR the sister symbol has at least one bar the data lab drops
           under clean=True (off-contract, excluded, stale) at that timeframe (5m/15m: the 1m base file's flags; 1h:
           the 1h file the panel used, i.e. the vendor file).
The IS/OOS split is the one fixed in e11_smt.prep (filters are applied after it).
"""
import json

import numpy as np

import e11lib as E
import e11_smt as S

AD = E.AD
DROP = AD.F_OFF_CONTRACT | AD.F_EXCLUDED | AD.F_STALE
SYMS = ("ES", "NQ", "YM", "RTY", "GC", "SI", "6E", "6B", "MBT", "MET")
SRC_1H = {"YM": ("1h_vendor", True), "RTY": ("1h_vendor", True), "GC": ("1h_vendor", True)}
GC_WIN_DAY = int(np.datetime64("2026-03-26", "D").astype(np.int64))


def bad_days():
    bad, info = {}, {}
    for s in SYMS:
        for ptf, (src, allow) in (("5min", ("1m", False)), ("15min", ("1m", False)),
                                  ("1h", SRC_1H.get(s, ("1h", False)))):
            d = AD.load(s, src, flags=True, allow_excluded=allow)
            f = d["flags"].to_numpy()
            drop = (f & DROP) != 0
            day = d["time"].to_numpy() // E.MS_D
            bad[(s, ptf)] = set(np.unique(day[drop]).tolist())
            info[f"{s}_{ptf}"] = dict(src=src, bars=int(len(d)), dropped=int(drop.sum()),
                                      bad_days=len(bad[(s, ptf)]), days=int(len(np.unique(day))))
    return bad, info


def make_filters(bad):
    def gcwin(P):
        return ~(P.pair.str.contains("GC") & (P.day >= GC_WIN_DAY))

    def strict(P):
        a = P.pair.str.split("/").str[0].to_numpy()
        b = P.pair.str.split("/").str[1].to_numpy()
        tf = P.tf.to_numpy()
        day = P.day.to_numpy()
        ok = np.array([(int(dd) not in bad.get((x, t), ())) and (int(dd) not in bad.get((y, t), ()))
                       for x, y, t, dd in zip(a, b, tf, day)])
        return ok
    return {"GCwin": gcwin, "strict": strict}


def kept_shares(path, filt):
    P = S.prep(path)
    k = filt(P)
    out = {}
    for (seg, ac), g in P.groupby(["seg", "ac"]):
        kk = k[g.index] if hasattr(k, "loc") else k[P.index.get_indexer(g.index)]
        out[f"{seg}_{ac}"] = dict(n=int(len(g)), kept=int(np.sum(kk)), n_sP=int(g.sP.sum()),
                                  kept_sP=int(np.sum(np.asarray(kk) & (g.sP.to_numpy() == 1))))
    return out


if __name__ == "__main__":
    import os
    bad, info = bad_days()
    F = make_filters(bad)
    path = f"{E.OUT}/smt_dq.json"
    # Resume: keep runs already completed (an earlier attempt was interrupted after the GCwin runs).
    prev = json.load(open(path)) if os.path.exists(path) else {}
    done = {r["name"]: r for r in prev.get("runs", [])}
    res = {"bad_day_info": info, "gc_window_from_day": GC_WIN_DAY, "kept": prev.get("kept", {}),
           "runs": list(done.values())}
    for fname, filt in F.items():
        if fname not in res["kept"]:
            res["kept"][fname] = {pn: kept_shares(S.PANELS[pn], filt) for pn in ("L3H12", "L3H12_placebo")}
        print(fname, "kept", json.dumps(res["kept"][fname]["L3H12"]), flush=True)
    for fname, filt in F.items():
        for pn in ("L3H12", "L3H12_placebo", "L5H30"):
            if f"{pn}_{fname}" in done:
                print("skip (done)", f"{pn}_{fname}", flush=True)
                continue
            r = S.run(f"{pn}_{fname}", S.PANELS[pn], False, filt)
            res["runs"].append(r)
            json.dump(res, open(f"{E.OUT}/smt_dq.json", "w"), indent=1, default=str)
    print("done")
