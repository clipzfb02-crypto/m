"""R10 red-team check 1: recompute every headline aggregate of the E16 report from the E16 output CSVs / meta files.
Read-only on E16 outputs. Writes out/headline.json."""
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

SET = e16setups.SETUPS
BAS = e16setups.BASELINES
res = {}


def agg(df, tag):
    p = df[df.setup.isin(SET) & (df.n > 0)]
    r = dict(cells=len(p),
             mean_gR=p.gR.mean(), mean_nR=p.nR.mean(), mean_edge=p.edge.mean(), mean_gedge=p.gedge.mean(),
             ci_below0=int((p.nR_hi < 0).sum()), ci_above0=int((p.nR_lo > 0).sum()),
             nR_pos=int((p.nR > 0).sum()), gR_pos=int((p.gR > 0).sum()),
             edge_p05_pos=int(((p.edge_p < 0.05) & (p.edge > 0)).sum()), edge_ci_below0=int((p.edge_hi < 0).sum()),
             edge_ci_above0=int((p.edge_lo > 0).sum()),
             hitdiff_within_003=int((p.hitdiff.abs() <= 0.03).sum()),
             cost_R_min=float((p.gR - p.nR).min()), cost_R_max=float((p.gR - p.nR).max()),
             sR_pos=int((p.sR > 0).sum()), n_trades=int(p.n.sum()),
             n_base=int(df[df.setup.isin(BAS)].n.sum()),
             min_edge_p=float(p.edge_p.min()),
             gedge_ci_below0=int((p.gedge_hi < 0).sum()), gedge_ci_above0=int((p.gedge_lo > 0).sum()))
    if "bh" in p:
        r["bh"] = int(p.bh.astype(str).eq("True").sum()); r["holm"] = int(p.holm.astype(str).eq("True").sum())
        r["bh_gross"] = int(p.bh_gross.astype(str).eq("True").sum())
    res[tag] = r


dev = pd.read_csv(os.path.join(OUT16, "dev_setups.csv"))
test = pd.read_csv(os.path.join(OUT16, "test_setups.csv"))
agg(dev, "dev"); agg(test, "test")

# independent BH / Holm on the dev edge p-values (59 finite)
p = dev[dev.setup.isin(SET)].edge_p.values
pf = np.sort(p[np.isfinite(p)])
m = len(pf)
bh_k = max([i + 1 for i in range(m) if pf[i] <= 0.10 * (i + 1) / m], default=0)
holm_k = 0
for i in range(m):
    if pf[i] <= 0.05 / (m - i):
        holm_k += 1
    else:
        break
res["bh_indep"] = dict(m=m, bh_pass=bh_k, holm_pass=holm_k, smallest=pf[:5].tolist(),
                       bh_thresholds=[0.10 * (i + 1) / m for i in range(5)])

# decisions
D = pd.read_csv(os.path.join(OUT16, "final_decisions.csv"))
res["decisions"] = D.groupby(["fam", "decision"]).size().to_dict()
res["decisions"] = {f"{k[0]}|{k[1]}": int(v) for k, v in res["decisions"].items()}
res["E_counts"] = {c: int(D[c].astype(str).eq("True").sum()) for c in ("E1", "E2", "E3", "E4", "E5", "ctx_gross",
                                                                         "ctx_hit", "balanced_preferred")}
res["bal_pref_by_fam"] = D[D.balanced_preferred.astype(str) == "True"].groupby("fam").size().to_dict()
dv = json.load(open(os.path.join(OUT16, "dev_decisions.json")))
res["dev_ctx_gross_cells"] = [k for k, v in dv["setups"].items() if v["ctx_gross"]]
res["dev_ctx_hit_cells"] = [k for k, v in dv["setups"].items() if v["ctx_hit"]]
res["max_dev_dsr_primary"] = max((v["dsr"] for v in dv["setups"].values() if v["dsr"] == v["dsr"]), default=None)
res["argmax_dev_dsr"] = max(((v["dsr"], k) for k, v in dv["setups"].items() if v["dsr"] == v["dsr"]))[1]

# DSR files
for sp in ("dev", "test"):
    d = pd.read_csv(os.path.join(OUT16, f"{sp}_dsr.csv"))
    prim = d[~d.setup.str.startswith("BEST")]
    res[f"{sp}_dsr_primary_max"] = float(prim.dsr.max())
    res[f"{sp}_dsr_best"] = d[d.setup.str.startswith("BEST")][["fam", "setup", "dsr", "sr_day", "N", "T"]].to_dict("records")
    res[f"{sp}_pbo"] = json.load(open(os.path.join(OUT16, f"{sp}_pbo.json")))

# raw trigger counts / kept events
raw = kept = 0
per = {}
for fam, dss in e16data.FAMILIES.items():
    for ds in dss:
        mt = json.load(open(os.path.join(OUT16, f"meta_{ds}.json")))
        for s, sk in mt["skips"].items():
            if s in SET:
                raw += sk["raw"]; kept += sk["kept"]
                per.setdefault(s, [0, 0]); per[s][0] += sk["raw"]; per[s][1] += sk["cooldown"]
res["raw_triggers"] = raw; res["kept_after_rules"] = kept
res["cooldown_share"] = {s: round(v[1] / v[0], 4) if v[0] else None for s, v in per.items()}

# FAST / BALANCED averages
for sp in ("dev", "test"):
    fb = pd.read_csv(os.path.join(OUT16, f"{sp}_fast_balanced.csv"))
    g = fb.groupby("fam")[["conf0", "conf1", "conf2", "hit0", "hit1", "perTrade0", "perTrade1", "perTrade2", "perSig0",
                           "perSig1", "perSig2", "edge0", "edge1", "edge2", "wait", "fast_on_confirmed",
                           "fast_on_rejected"]].mean().round(3)
    res[f"{sp}_fastbal"] = g.to_dict("index")
    res[f"{sp}_wait_ci_below0"] = int((fb.wait_hi < 0).sum()); res[f"{sp}_wait_cells"] = int(fb.wait.notna().sum())

# abstention (pooled)
for sp in ("dev", "test"):
    a = pd.read_csv(os.path.join(OUT16, f"{sp}_abstention.csv"))
    a = a[a.setup == "ALL"]
    res[f"{sp}_abst"] = {f"{r['filter']}|{r['fam']}": [round(r.delta, 3), round(r.lo, 3), round(r.hi, 3),
                                                        round(r.skip, 2)] for _, r in a.iterrows()}

# baselines (test)
b = test[test.setup.isin(BAS)][["fam", "setup", "n", "nR", "edge", "edge_lo", "edge_hi"]]
res["test_baselines"] = b.round(3).to_dict("records")

# regime / session replication
rd = pd.read_csv(os.path.join(OUT16, "dev_regime_session.csv"))
rt = pd.read_csv(os.path.join(OUT16, "test_regime_session.csv"))
k = ["fam", "setup", "dim", "level"]
mm = rd.merge(rt, on=k, suffixes=("_d", "_t"))
mm = mm[(mm.n_d >= 30) & (mm.n_t >= 30)]
sd = (mm.edge_lo_d > 0) | (mm.edge_hi_d < 0)
st = (mm.edge_lo_t > 0) | (mm.edge_hi_t < 0)
same = np.sign(mm.edge_d) == np.sign(mm.edge_t)
rep = mm[sd & st & same]
res["regime"] = dict(cells=len(mm), dev_sig_share=float(sd.mean()), test_sig_share=float(st.mean()),
                     both=len(rep), both_rows=rep[k + ["edge_d", "edge_t", "n_d", "n_t"]].round(3).to_dict("records"),
                     dev_sig_neg=int((sd & (mm.edge_d < 0)).sum()),
                     dev_sig_neg_keep=int((sd & (mm.edge_d < 0) & (mm.edge_t < 0)).sum()),
                     dev_sig_pos=int((sd & (mm.edge_d > 0)).sum()),
                     dev_sig_pos_keep=int((sd & (mm.edge_d > 0) & (mm.edge_t > 0)).sum()),
                     chance_expect_nominal=len(mm) * 0.05 * 0.025,
                     chance_expect_observed_rates=float(len(mm) * sd.mean() * st.mean() / 2))
# by instrument
bd = pd.read_csv(os.path.join(OUT16, "dev_by_dataset.csv"))
bt = pd.read_csv(os.path.join(OUT16, "test_by_dataset.csv"))
k2 = ["fam", "ds", "setup"]
mi = bd.merge(bt, on=k2, suffixes=("_d", "_t"))
mi = mi[mi.setup.isin(SET) & (mi.n_d >= 30) & (mi.n_t >= 30)]
sdi = (mi.edge_lo_d > 0) | (mi.edge_hi_d < 0)
sti = (mi.edge_lo_t > 0) | (mi.edge_hi_t < 0)
repi = mi[sdi & sti & (np.sign(mi.edge_d) == np.sign(mi.edge_t))]
res["instrument"] = dict(cells=len(mi), both=repi[k2 + ["edge_d", "edge_t"]].round(3).to_dict("records"),
                         dev_nR_ci_above0=mi[mi.nR_lo_d > 0][k2 + ["nR_d", "n_d", "nR_t", "nR_lo_t", "nR_hi_t", "n_t"]].round(3).to_dict("records"),
                         test_nR_ci_above0=int((mi.nR_lo_t > 0).sum()))
# share of 1h TC_RETEST trades by dataset
res["tc_retest_1h_by_ds"] = bt[(bt.fam == "1h") & (bt.setup == "TC_RETEST")][["ds", "n", "nR", "edge", "edge_lo", "edge_hi", "gedge"]].round(3).to_dict("records")
res["tc_retest_1h_by_ds_dev"] = bd[(bd.fam == "1h") & (bd.setup == "TC_RETEST")][["ds", "n", "nR", "edge", "edge_lo", "edge_hi", "gedge"]].round(3).to_dict("records")

# post-target
for sp in ("dev", "test"):
    pt = pd.read_csv(os.path.join(OUT16, f"{sp}_post_target.csv"))
    res[f"{sp}_post"] = pt[["fam", "setup", "held", "n", "hit", "edge", "edge_lo", "edge_hi"]].round(3).to_dict("records")

json.dump(res, open(os.path.join(OUT, "headline.json"), "w"), indent=1, default=str)
for kk in ("dev", "test", "bh_indep", "decisions", "E_counts", "bal_pref_by_fam", "dev_ctx_gross_cells",
           "dev_ctx_hit_cells", "max_dev_dsr_primary", "argmax_dev_dsr", "dev_dsr_primary_max", "test_dsr_primary_max",
           "raw_triggers", "kept_after_rules", "dev_wait_ci_below0", "test_wait_ci_below0", "dev_wait_cells"):
    print(kk, res[kk])
print("regime", {k: v for k, v in res["regime"].items() if k != "both_rows"})
for r in res["regime"]["both_rows"]:
    print("  ", r)
print("instrument", res["instrument"])
print("fastbal test", res["test_fastbal"]); print("fastbal dev", res["dev_fastbal"])
print("abst test", res["test_abst"]); print("abst dev", res["dev_abst"])
print("tc_retest 1h test by ds", res["tc_retest_1h_by_ds"]); print("dev", res["tc_retest_1h_by_ds_dev"])
print("cooldown", res["cooldown_share"])
