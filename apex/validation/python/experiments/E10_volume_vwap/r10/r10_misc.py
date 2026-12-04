"""R10 check 6: two small leakage/geometry checks on the PRIMARY data (N1 NQ), using E10's own code.
 (1) Tick grid. Are N1 prices on the 0.25 grid? Does the tick-consistent geometry g' (barriers rounded outward to
     the grid; see r10_e5_checks.py (a)) move the base rates or H1.1-H1.4? (NQ 5m ATR is tens of ticks, so the
     expected effect is small; this confirms it.)
 (2) Purge for E3. E3 fits on IS rows whose target window (t+1..t+H) can reach into the OOS block. Re-fit with those
     rows dropped (H bars before the first OOS bar) and compare Delta R^2 for B1 + V.
Run: python3 -I r10_misc.py -> ../out/r10_misc.txt
"""
import sys

import numpy as np

E10 = "/home/user/m/apex/validation/python/experiments/E10_volume_vwap"
sys.path.insert(0, E10)
import e10lib as L  # noqa: E402
import common as C  # noqa: E402
import q1_volume_events as Q1  # noqa: E402
import e3_range_volume as E3  # noqa: E402

lines = []


def say(s=""):
    print(s, flush=True); lines.append(s)


TICK = 0.25
# ---------------------------------------------------------------------------------------------- (1)
name, d, _ = C.datasets("primary")[0]
px = np.r_[d.open.values, d.high.values, d.low.values, d.close.values]
say(f"(1) N1 NQ 5m: share of OHLC prices on the 0.25 grid {np.mean(np.isclose(px / TICK, np.round(px / TICK), atol=1e-6))*100:.3f}%")
d = Q1.add_vol_feats(d, False)
E = Q1.events(d, 24)
A = L.atr(d)
R = E[E.res.isin(["U", "D"])].copy()
t = R.t.values; side = R.side.values; a = A[t - 1]; ct = d.close.values[t]
lvl = ct + side * (a - 2 * a * R.g.values)
U = lvl + side * a; D = lvl - side * a
q = lambda x: np.round(x / TICK, 6)  # noqa: E731
up_c = np.where(side > 0, np.ceil(q(U)), np.floor(q(U))) * TICK
dn_c = np.where(side > 0, np.floor(q(D)), np.ceil(q(D))) * TICK
R["g2"] = (ct - dn_c) / (up_c - dn_c)
R["e2"] = (R.res == "U").astype(float) - R.g2
say(f"    5m ATR(14) at events in ticks: median {np.median(a / TICK):.1f}, 10th pct {np.percentile(a / TICK, 10):.1f}")
for sp in ["IS", "OOS"]:
    for cls in ["HOLD", "REJECT"]:
        Y = R[(R.split == sp) & (R.cls == cls)]
        r1 = L.block_boot_mean(Y.e.values, Y.blk.values, 1000); r2 = L.block_boot_mean(Y.e2.values, Y.blk.values, 1000)
        say(f"    base {sp:3s} {cls:6s} n {len(Y)}: e(g) {r1[0]*100:+.2f} pp, e(g') {r2[0]*100:+.2f} pp [{r2[1]*100:+.2f}, {r2[2]*100:+.2f}]")
cuts = {cls: tuple(np.nanpercentile(R[(R.split == "IS") & (R.cls == cls)].rng.values, [100 / 3, 200 / 3]))
        for cls in ["HOLD", "REJECT"]}
for tag, cls, feat, hi, lo in [("H1.1", "HOLD", "rvol", 1.5, 0.8), ("H1.2", "REJECT", "rvol", 1.5, 0.8),
                               ("H1.3", "HOLD", "vpct", 0.8, 0.4), ("H1.4", "REJECT", "vpct", 0.8, 0.4)]:
    X = R[(R.cls == cls) & (R.split == "OOS")]
    x = X[feat].values
    grp = np.where(x >= hi, 1, np.where((x < lo) if feat == "rvol" else (x <= lo), 0, -1))
    m = (grp >= 0) & ~np.isnan(x)
    st = np.digitize(X.rng.values[m], cuts[cls])
    r_g = C.strat_boot(X.e.values[m], grp[m], st, X.blk.values[m])
    r_t = C.strat_boot(X.e2.values[m], grp[m], st, X.blk.values[m])
    say(f"    {tag} OOS: e(g) {r_g[0]*100:+.2f} pp (p {r_g[3]:.3f})   e(g') {r_t[0]*100:+.2f} pp "
        f"[{r_t[1]*100:+.2f}, {r_t[2]*100:+.2f}] (p {r_t[3]:.3f})")

# ---------------------------------------------------------------------------------------------- (2)
say("\n(2) E3 primary, B1 + V: as run vs purged (IS rows whose target window reaches the OOS block dropped)")
for tf, fmt in [("5min", "%H:%M"), ("1h", "%H")]:
    dd = C.n1(tf)
    for H in (12, 60):
        F = E3.design(dd, H, fmt, ["volume"])
        ism = F.split == "IS"; oom = F.split == "OOS"
        first_oos = int(np.argmax(oom.values))
        pm = ism.copy(); pm.iloc[max(0, first_oos - H):first_oos] = False
        r0 = E3.fit_eval(F, ism, oom, E3.B1, E3.vcols("volume"))
        r1 = E3.fit_eval(F, pm, oom, E3.B1, E3.vcols("volume"))
        say(f"    N1 {tf:4s} H={H:2d}: as run dR2 {r0['d']:+.5f} [{r0['lo']:+.5f}, {r0['hi']:+.5f}] (n IS {r0['n_is']}); "
            f"purged dR2 {r1['d']:+.5f} [{r1['lo']:+.5f}, {r1['hi']:+.5f}] (n IS {r1['n_is']})")
open(E10 + "/out/r10_misc.txt", "w").write("\n".join(lines) + "\n")
