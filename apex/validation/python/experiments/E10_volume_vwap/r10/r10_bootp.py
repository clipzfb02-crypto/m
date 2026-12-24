"""R10 check 3: Monte Carlo precision of the bootstrap p-values behind F1 ("Holm over 9") using E10's OWN code path
(q1_volume_events.events / analyse cuts, common.strat_boot, e10lib.block_boot_mean, q2/q3 frames).
The stored p-values come from 2,000 resamples at one seed (7 or 11); Holm multiplies the smallest by 9, so its Monte
Carlo error matters. Here every primary p is recomputed with 50,000 resamples (H1.x, H2.1, H3.x) at the same
estimates; H2.2 uses 20,000 (it re-solves a regression per resample).
Run: python3 -I r10_bootp.py -> ../out/r10_bootp.txt
"""
import sys
import numpy as np
import pandas as pd

E10 = "/home/user/m/apex/validation/python/experiments/E10_volume_vwap"
sys.path.insert(0, E10)
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import q1_volume_events as Q1  # noqa: E402
import q2_vwap_deviation as Q2  # noqa: E402
import q3_profiles as Q3  # noqa: E402

lines = []


def say(s=""):
    print(s, flush=True); lines.append(s)


NB = 50000
name, d, _ = C.datasets("primary")[0]
d = Q1.add_vol_feats(d, False)
E = Q1.events(d, 24)
res = E[E.res.isin(["U", "D"])]
cuts = {cls: tuple(np.nanpercentile(res[(res.split == "IS") & (res.cls == cls)].rng.values, [100 / 3, 200 / 3]))
        for cls in ["HOLD", "REJECT"]}
P = {}
for tag, cls, feat, hi, lo in [("H1.1", "HOLD", "rvol", 1.5, 0.8), ("H1.2", "REJECT", "rvol", 1.5, 0.8),
                               ("H1.3", "HOLD", "vpct", 0.8, 0.4), ("H1.4", "REJECT", "vpct", 0.8, 0.4)]:
    X = res[(res.cls == cls) & (res.split == "OOS")]
    x = X[feat].values
    grp = np.where(x >= hi, 1, np.where((x < lo) if feat == "rvol" else (x <= lo), 0, -1))
    m = (grp >= 0) & ~np.isnan(x)
    st = np.digitize(X.rng.values[m], cuts[cls])
    args = (X.e.values[m], grp[m], st, X.blk.values[m])
    r7 = C.strat_boot(*args)                      # as stored (2,000, seed 7)
    rb = C.strat_boot(*args, n_boot=NB, seed=2026)
    P[tag] = rb[3]
    extra = ""
    if tag == "H1.4":
        seeds = [C.strat_boot(*args, n_boot=2000, seed=s)[3] for s in range(100)]
        extra = (f"; 100 seeds x 2,000: p median {np.median(seeds):.4f} [min {min(seeds):.4f}, max {max(seeds):.4f}], "
                 f"9p < 0.05 in {np.mean(np.array(seeds) * 9 < 0.05) * 100:.0f}% of seeds")
    say(f"{tag}: est {rb[0]*100:+.2f} pp (n {rb[4]}/{rb[5]}); p stored-style (2,000, seed 7) {r7[3]:.4f}; "
        f"p ({NB:,}) {rb[3]:.4f} +/- {np.sqrt(rb[3]*(1-rb[3])/NB):.4f}{extra}")

# ---- Q2 primaries (H = 12, OOS)
F = Q2.feats(d.drop(columns=["slot", "rvol", "vpct"]), 12)
F["vr"] = F.A / F.A100
cv = tuple(np.nanpercentile(F[F.split == "IS"].vr.values, [100 / 3, 200 / 3]))
X = F[F.split == "OOS"]; ext = X[X.z.abs() >= 2]
r = L.block_boot_mean(ext.y.values, ext.blk.values, NB, seed=2026); P["H2.1"] = r[4]
say(f"H2.1: est {r[0]:+.4f} ATR; p ({NB:,}) {r[4]:.4f}")
Xm = np.c_[np.ones(len(X)), X.a_vwap.values, X.a_twap.values, X.a_ema.values]
b, lo, hi, p = Q2.ols_boot(Xm, X.r.values, X.blk.values, n_boot=20000, seed=2026); P["H2.2"] = p[1]
say(f"H2.2: b_vwap {b[1]:+.4f}; p (20,000) {p[1]:.4f}")
lowv = (ext.vr <= cv[0]).values; highv = (ext.vr > cv[1]).values; mm = lowv | highv
r = L.block_boot_diff(ext.y.values[mm], highv[mm], ext.blk.values[mm], NB, seed=2026); P["H2.3"] = r[4]
say(f"H2.3: est {r[0]:+.4f} ATR; p ({NB:,}) {r[4]:.4f}")

# ---- Q3 primaries: re-run the frames silently, then bootstrap the OOS statistic with more resamples
Q3.say = lambda *a: None
dq = L.load_nq1m()[["ts", "open", "high", "low", "close", "volume", "sess"]]
dq["seg"] = 0
dq["split"] = np.where(dq.sess < C.N1_SPLIT, "IS", "OOS")
dq, S = Q3.sessions_frame(dq)
R1 = Q3.h31("N1 NQ", dq, S, Q3.ROW["NQ"], "split")
Xp = R1[(R1.lab == "POC") & (R1.split == "OOS")]
r = L.block_boot_mean(Xp.ex.values, Xp.blk.values, NB, seed=2026); P["H3.1"] = r[4]
say(f"H3.1: est {r[0]*100:+.2f} pp (n {len(Xp)}); p ({NB:,}) {r[4]:.4f}")
R2 = Q3.h32("N1 NQ", dq, S, Q3.ROW["NQ"])
src = R2[R2.split == "IS"]
c3 = np.nanpercentile(src.w, [100 / 3, 200 / 3])
R2["st"] = np.digitize(R2.w, c3) * 6 + R2.hb; R2["g"] = (R2.typ == "LVN").astype(int)
R2["blk"] = R2.sess.values.astype("datetime64[D]").astype(np.int64)
Xl = R2[R2.split == "OOS"]
r = C.strat_boot(Xl.cr.values, Xl.g.values, Xl.st.values, Xl.blk.values, n_boot=NB, seed=2026); P["H3.2"] = r[3]
say(f"H3.2: est {r[0]*100:+.2f} pp (n {r[4]}/{r[5]}); p ({NB:,}) {r[3]:.4f}")

tags = ["H1.1", "H1.2", "H1.3", "H1.4", "H2.1", "H2.2", "H2.3", "H3.1", "H3.2"]
a9 = L.holm([P[t] for t in tags])
a4 = L.holm([P[t] for t in tags[:4]])
say("\nHolm with high-precision p:")
for t, a in zip(tags, a9):
    say(f"  {t}: p {P[t]:.4f}  Holm(9) {a:.3f}" + (f"  Holm(4, Q1) {a4[tags.index(t)]:.3f}" if t in tags[:4] else ""))
say(f"  any Holm(9) < 0.05: {bool((a9 < 0.05).any())}; H1.4 Holm(4) < 0.05 (the pre-registered Q1 rule): {a4[3] < 0.05}")
open(E10 + "/out/r10_bootp.txt", "w").write("\n".join(lines) + "\n")
