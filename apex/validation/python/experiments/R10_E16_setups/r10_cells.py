"""R10 red-team check 2: recompute selected cells and claims directly from the E16 event pickles (not from the CSVs),
with an independently written day-block bootstrap. Also: CME-only vs BTC split of the TC_RETEST 1h finding, the
multiplicity of the CONTEXT route, the net-vs-gross edge (cost-per-R mismatch of the random baseline), and population
shares. Writes out/cells.json."""
import json
import os
import sys

import numpy as np
import pandas as pd

E16 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "E16_setups")
OUT16 = os.path.join(E16, "out")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
sys.path.insert(0, E16)
import e16data  # noqa: E402
import e16setups  # noqa: E402
from r10_lib import boot  # noqa: E402

V = "k0_S_24"
SET = e16setups.SETUPS
COLS = ["setup_name", "ds", "t", "dir", "sday", "split", "S", "A", "D", "I", "T", f"st_{V}", f"nR_{V}", f"gR_{V}",
        f"rnR_{V}", f"rgR_{V}", f"rhit_{V}", f"oc_{V}", f"bars_{V}", f"x_{V}", "ts"]


def load(fam, mode):
    parts = []
    for ds in e16data.FAMILIES[fam]:
        e = pd.read_pickle(os.path.join(OUT16, f"events_{ds}{'_TEST' if mode == 'test' else ''}.pkl"))
        parts.append(e[[c for c in COLS if c in e.columns]])
    return pd.concat(parts, ignore_index=True)


res = {}
allshare = {}
exit6 = {}
for mode in ("dev", "test"):
    for fam in ("5m", "15m", "1h"):
        ev = load(fam, mode)
        tr = ev[ev[f"st_{V}"] == 0]
        trs = tr[tr.setup_name.isin(SET)]
        allshare[f"{mode}|{fam}"] = (trs.groupby("ds").size() / len(trs)).round(3).to_dict()
        exit6[f"{mode}|{fam}"] = [int((trs[f"bars_{V}"] <= 6).sum()), int(len(trs))]
        # per-cell net edge - gross edge = random cost-per-R minus event cost-per-R
        ok = np.isfinite(trs[f"rnR_{V}"])
        dd = ((trs[f"nR_{V}"] - trs[f"rnR_{V}"]) - (trs[f"gR_{V}"] - trs[f"rgR_{V}"]))[ok]
        g = dd.groupby(trs.setup_name[ok]).mean()
        res[f"{mode}|{fam}|edge_minus_gedge"] = dict(min=float(g.min()), max=float(g.max()), mean=float(g.mean()),
                                                     argmax=str(g.abs().idxmax()))
        # recompute three anchor cells from the pickles
        for s in ("TC_RETEST", "RG_FAILEXT", "RV_EXHAUST", "RG_REJECT", "TC_MOMENTUM", "LQ_APPROACH"):
            g2 = trs[trs.setup_name == s]
            if len(g2) == 0:
                continue
            ok2 = np.isfinite(g2[f"rnR_{V}"])
            day = pd.to_datetime(g2.sday).values
            r = dict(n=len(g2), gR=float(g2[f"gR_{V}"].mean()),
                     nR=boot(g2[f"nR_{V}"].values, day),
                     edge=boot((g2[f"nR_{V}"] - g2[f"rnR_{V}"]).values[ok2], day[ok2]),
                     gedge=boot((g2[f"gR_{V}"] - g2[f"rgR_{V}"]).values[ok2], day[ok2]),
                     hit=float((g2[f"oc_{V}"] == 1).mean()))
            res[f"{mode}|{fam}|{s}"] = r
            if s == "TC_RETEST" and fam == "1h":
                for lab, mk in (("BTC_only", g2.ds == "BTC_1h"), ("CME_only", g2.ds != "BTC_1h"),
                                ("NQL_only", g2.ds == "NQL_1h"), ("CME_excl_NQL", ~g2.ds.isin(["BTC_1h", "NQL_1h"]))):
                    h = g2[mk]; okh = np.isfinite(h[f"rgR_{V}"])
                    dh = pd.to_datetime(h.sday).values
                    res[f"{mode}|1h|TC_RETEST|{lab}"] = dict(
                        n=int(len(h)), gedge=boot((h[f"gR_{V}"] - h[f"rgR_{V}"]).values[okh], dh[okh]),
                        nR=float(h[f"nR_{V}"].mean()), S_atr=float(np.median(h.S / h.A)))
                # direction split
                for d_ in (1, -1):
                    h = g2[g2.dir == d_]; okh = np.isfinite(h[f"rgR_{V}"])
                    dh = pd.to_datetime(h.sday).values
                    res[f"{mode}|1h|TC_RETEST|dir{d_}"] = boot((h[f"gR_{V}"] - h[f"rgR_{V}"]).values[okh], dh[okh])
res["population_share"] = allshare
res["exit_within_6"] = exit6
tot = np.array([v for v in exit6.values()]).sum(0)
res["exit_within_6_total"] = float(tot[0] / tot[1])

# CONTEXT-route multiplicity: candidates carried from dev (gross route) and their test one-sided p
T = pd.read_csv(os.path.join(OUT16, "test_setups.csv"))
dv = json.load(open(os.path.join(OUT16, "dev_decisions.json")))["setups"]
TD = pd.read_csv(os.path.join(OUT16, "dev_setups.csv"))
cand = []
for k, v in dv.items():
    fam, s = k.split("|")
    t = T[(T.fam == fam) & (T.setup == s)].iloc[0]
    td = TD[(TD.fam == fam) & (TD.setup == s)].iloc[0]
    if v["ctx_gross"]:
        sg = np.sign(td.gedge)
        p = t.gedge_p if sg > 0 else 1 - t.gedge_p
        cand.append(dict(cell=k, route="gross", dev=float(td.gedge), test=float(t.gedge), p_test=float(p)))
    if v["ctx_hit"]:
        sg = np.sign(td.hitdiff)
        p = t.hitdiff_p if sg > 0 else 1 - t.hitdiff_p
        cand.append(dict(cell=k, route="hit", dev=float(td.hitdiff), test=float(t.hitdiff), p_test=float(p)))
C = pd.DataFrame(cand).sort_values("p_test")
m = len(C)
C["holm_thr"] = [0.05 / (m - i) for i in range(m)]
C["bh_thr"] = [0.05 * (i + 1) / m for i in range(m)]
res["context_candidates"] = C.round(4).to_dict("records")
res["context_m"] = m
json.dump(res, open(os.path.join(OUT, "cells.json"), "w"), indent=1, default=str)
for k, v in res.items():
    print(k, v)
