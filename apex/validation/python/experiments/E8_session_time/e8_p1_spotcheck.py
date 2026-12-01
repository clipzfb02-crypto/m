"""E8 Part 1 independent spot-check (Part C.1): for randomly sampled level instances (seed 1) on NQ 15m, CL 5m,
RTY 1h and BTC 1h, recompute the level price and the decision bar of the first trade-through directly from the raw
frames and compare with e8_p1_levels. Run: python e8_p1_spotcheck.py > out/p1_spotcheck.txt
"""
import sys, glob
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import e8_p1_levels as P, e8data as D
import pandas as pd, numpy as np
rng = np.random.default_rng(1)
for ds, tf in [("NQ", 15), ("CL", 5), ("RTY_1h", 60), ("BTC_1h", 60)]:
    base, dec, info = P.load(ds, tf)
    L = P.live_ranges(P.build_instances(base, dec, info), base, dec)
    # independent: raw frame with ET times
    if ds.endswith("_1h"):
        raw = D.load_1h_native(ds.replace("_1h", ""))
    else:
        raw = D.load_1m(ds)
    raw = raw.copy(); raw["et"] = pd.to_datetime(raw.ts_et); raw["u"] = pd.to_datetime(raw.ts_utc)
    btf = 60 if ds.endswith("_1h") else 1
    bad = 0
    for typ in ["NYAM", "LON", "ASIA", "PD", "PW", "ON", "OR30", "SW"]:
        sub = L[L.type == typ]
        if len(sub) == 0: continue
        for _, r in sub.sample(min(3, len(sub)), random_state=1).iterrows():
            av = pd.Timestamp(int(r.avail) * 60_000_000_000)
            if typ in P.SESSIONS or typ in ("ON", "OR30"):
                s, e = P.SESSIONS.get(typ, (None, None))
                rth = info["rth"]
                if typ == "ON": s, e = 1080, rth
                if typ == "OR30": s, e = rth, rth + 30
                m = raw.et.dt.hour * 60 + raw.et.dt.minute
                # the session instance that became available at av: members are bars before av on the same tday
                last_member = raw[(raw.u + pd.Timedelta(minutes=btf) <= av)]
                td = last_member.tday.iloc[-1] if typ != "SW" else None
                if typ == "ON":
                    mem = raw[(raw.tday == td) & ((m >= 1080) | (m < rth))]
                elif typ == "ASIA":
                    mem = raw[(raw.tday == td) & (m >= s) & (m < e)]
                else:
                    mem = raw[(raw.tday == td) & (m >= s) & (m < e)]
                ref = mem.high.max() if r.side == 1 else mem.low.min()
            elif typ == "PD":
                prior = raw[raw.u + pd.Timedelta(minutes=btf) <= av]
                td = prior.tday.iloc[-1]
                mem = raw[raw.tday == td]
                ref = mem.high.max() if r.side == 1 else mem.low.min()
            elif typ == "PW":
                prior = raw[raw.u + pd.Timedelta(minutes=btf) <= av]
                td = pd.Timestamp(prior.tday.iloc[-1]); wk = td - pd.Timedelta(days=td.weekday())
                tdd = pd.to_datetime(raw.tday)
                mem = raw[(tdd - pd.to_timedelta(tdd.dt.weekday, unit="D")) == wk]
                ref = mem.high.max() if r.side == 1 else mem.low.min()
            else:
                ref = dec.high.values[int(r.e_lo) - 5] if r.side == 1 else dec.low.values[int(r.e_lo) - 5]
            # trade-through: first raw bar opening at/after avail beyond price
            after = raw[raw.u >= av]
            hit = after[(after.high > r.price)] if r.side == 1 else after[(after.low < r.price)]
            tt = hit.u.iloc[0] if len(hit) else None
            dti = int(np.searchsorted(dec.t.values, np.int64(tt.value // 60_000_000_000), "right") - 1) if tt is not None else len(dec)
            okp = abs(ref - r.price) < 1e-9; okt = dti == r.dt_idx
            bad += (not okp) + (not okt)
            print(f"{ds:7s} {typ:5s} side {r.side:+d} price {r.price:.4f} ref {ref:.4f} {'OK' if okp else 'MISMATCH'} "
                  f"avail {av} tt {tt} dt_idx {r.dt_idx} vs {dti} {'OK' if okt else 'MISMATCH'}")
    print(ds, "mismatches:", bad)
