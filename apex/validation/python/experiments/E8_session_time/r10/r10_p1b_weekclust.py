"""R10: re-check the P1b PW - PD contrasts with a WEEK-cluster bootstrap. PW levels live for a whole week, so all of a
PW level's events share one outcome path; the pre-registered 2-4 day moving blocks cut weeks apart (E8 B.1 caveat).
Also reproduces the original day-block numbers from the parquet files with E8's own bootstrap."""
import os as _os
OUTR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "out", "r10")
_os.makedirs(OUTR, exist_ok=True)
import os, sys, numpy as np, pandas as pd
E8 = "/home/user/m/apex/validation/python/experiments/E8_session_time"
sys.path.insert(0, E8)
import e8_p1_levels as P
OUT = E8 + "/out"
def load(dss, tf):
    return pd.concat([pd.read_parquet(f"{OUT}/p1_events_{ds}_{tf}.parquet") for ds in dss], ignore_index=True)
rng = np.random.default_rng(0)
lines = []
cases = [("NQL", ["NQL"], tf) for tf in (5, 15, 60)] + [("CME1h", ["ES_1h", "NQ_1h", "YM_1h", "RTY_1h", "CL_1h"], 60),
                                                       ("BTC1h", ["BTC_1h"], 60)]
for g, dss, tf in cases:
    E = load(dss, tf)
    for split in ("IS", "OOS"):
        e = E[(E.H == 60) & (E.split == split)].dropna(subset=["edge"])
        e = e[e.type.isin(["PW", "PD"])]
        # E8's own day-block bootstrap (reproduction)
        blk = int(np.ceil(60 * tf / 1440)) + 1
        st, bm, cats = P.boot_cells(e, "edge", keys=("type",), block=blk)
        ix = {c_: k for k, c_ in enumerate(cats)}
        est = st.set_index("key").est
        dd = bm[:, ix["PW"]] - bm[:, ix["PD"]]
        # week clusters (Monday of the trading day)
        day = pd.DatetimeIndex(e.day.values)
        wk = (day - pd.to_timedelta(day.dayofweek, unit="D")).values
        uw = np.unique(wk); wi = np.searchsorted(uw, wk)
        ti = (e.type.values == "PW").astype(int)
        S = np.zeros((len(uw), 2)); C = np.zeros((len(uw), 2))
        np.add.at(S, (wi, ti), e.edge.values); np.add.at(C, (wi, ti), 1)
        idx = rng.integers(0, len(uw), (4000, len(uw)))
        Bs, Bc = S[idx].sum(1), C[idx].sum(1)
        dw = Bs[:, 1] / np.maximum(Bc[:, 1], 1) - Bs[:, 0] / np.maximum(Bc[:, 0], 1)
        npw = int((e.type == "PW").sum()); wks_pw = int((C[:, 1] > 0).sum())
        lines.append(f"{g} {tf}m {split} PW-PD {100*(est['PW']-est['PD']):+.1f}: day-block({blk}d) "
                     f"[{100*np.percentile(dd,2.5):+.1f}, {100*np.percentile(dd,97.5):+.1f}] | week-cluster "
                     f"[{100*np.percentile(dw,2.5):+.1f}, {100*np.percentile(dw,97.5):+.1f}] (weeks with PW events {wks_pw}, PW events {npw})")
print("\n".join(lines))
open(OUTR + "/p1b_weekclust.txt", "w").write("\n".join(lines) + "\n")
