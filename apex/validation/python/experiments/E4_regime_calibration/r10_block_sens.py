"""R10 red-team: block-length sensitivity of the headline R1/R2 CIs.
The registered bootstrap clusters by calendar-day blocks of length ceil(H / bars_per_day) days (1-4 days), the
minimum that covers one outcome window. Volatility clustering persists for weeks, so adjacent blocks are not
independent and the CIs may be too narrow. Here the same statistics are re-bootstrapped with blocks merged x5 and
x10 (consecutive block ids pooled), 2,000 replicates, and Holm p (normal approximation, as in summarize.py) is
recomputed within the same registered families.
  R1: Hys-A ATR14-pct OOS R^2(Y) and R^2(Ya), all four definitions for the Holm family (8 tests per family).
  R2: dLL% of P1 vs P0, P2 vs P0, P2 vs P1 (the 18 registered primary tests)."""
import json
import numpy as np
import e4lib as E
import r2_calibration as R2

MERGE = [1, 5, 10]
out = dict(R1=[], R2=[])

# ---------------- R1 (same computation as r1_vol_regime.py, real data only)
for fam in E.FAMS:
    dsets = E.datasets(fam)
    for H in (20, 60):
        for d in ("p_atr", "p_rv", "p_bbw", "p_des"):
            eS = {"Y": [], "Ya": []}; e0 = {"Y": [], "Ya": []}; bl = []
            for name, a, mins in dsets:
                f = E.features(name, a, mins); s = E.classify(f[d], **E.HYS["hysA"])
                mx, mn = E.fwd_max_min(a["H"], a["L"], H)
                Y = np.log((mx - mn) / f["A14"]); Ya = np.log((mx - mn) / f["A100"])
                isx, oos, cut = E.split_idx(len(a["C"]), H)
                valid = np.isfinite(Y) & np.isfinite(Ya) & (s >= 0) & np.isfinite(f[d])
                iv = isx[valid[isx]]; ov = oos[valid[oos]]
                bl.append(E.day_blocks(a, ov, H, E.BPD[fam]))
                for key, YY in (("Y", Y), ("Ya", Ya)):
                    mu0 = YY[iv].mean(); mus = np.array([YY[iv][s[iv] == k].mean() if np.any(s[iv] == k) else mu0 for k in range(3)])
                    eS[key].append((YY[ov] - mus[s[ov]]) ** 2); e0[key].append((YY[ov] - mu0) ** 2)
            bl = np.concatenate(bl)
            for m in MERGE:
                b2 = bl // m
                row = dict(fam=fam, H=H, defn=d, merge=m, n_blocks=int(len(np.unique(b2))))
                for key in ("Y", "Ya"):
                    r, lo, hi = E.block_boot_ratio(np.concatenate(eS[key]), np.concatenate(e0[key]), b2, reps=2000)
                    row[key] = [1 - r, 1 - hi, 1 - lo]; row["p_" + key] = E.p_from_ci(*row[key])
                out["R1"].append(row)
    for m in MERGE:
        rows = [r for r in out["R1"] if r["fam"] == fam and r["merge"] == m]
        for key in ("Y", "Ya"):
            for r, q in zip(rows, E.holm([r["p_" + key] for r in rows])):
                r["holm_" + key] = float(q)
    for r in out["R1"]:
        if r["fam"] == fam and r["defn"] == "p_atr":
            print(f"R1 {fam} H={r['H']} ATR x{r['merge']} ({r['n_blocks']} blocks): R2(Y) {r['Y'][0]:+.3f} [{r['Y'][1]:+.3f},{r['Y'][2]:+.3f}] Holm {r['holm_Y']:.3g}"
                  f" | R2(Ya) {r['Ya'][0]:+.3f} [{r['Ya'][1]:+.3f},{r['Ya'][2]:+.3f}]", flush=True)

# ---------------- R2
tests = []
for fam in E.FAMS:
    for H in (20, 60):
        R, _ = R2.build(fam, H)
        y = R["y"]; blk = R["blk"]
        for m1, m0 in (("P1", "P0"), ("P2", "P0"), ("P2", "P1")):
            l1 = E.logloss_vec(R[m1], y); l0 = E.logloss_vec(R[m0], y)
            for m in MERGE:
                b2 = blk // m
                r, lo, hi = E.block_boot_ratio(l1, l0, b2)
                v = [100 * (r - 1), 100 * (lo - 1), 100 * (hi - 1)]
                tests.append(dict(fam=fam, H=H, cmp=f"{m1}_vs_{m0}", merge=m, n_blocks=int(len(np.unique(b2))), dLL=v, p=E.p_from_ci(*v)))
        print("R2 built", fam, H, flush=True)
for m in MERGE:
    tt = [t for t in tests if t["merge"] == m]
    for t, q in zip(tt, E.holm([t["p"] for t in tt])):
        t["holm"] = float(q)
out["R2"] = tests
for t in tests:
    if t["cmp"] == "P1_vs_P0":
        print(f"R2 {t['fam']} H={t['H']} P1 vs P0 x{t['merge']} ({t['n_blocks']} blocks): dLL {t['dLL'][0]:+.2f} [{t['dLL'][1]:+.2f},{t['dLL'][2]:+.2f}] Holm {t['holm']:.3g}")
for m in MERGE:
    for k in ("P1_vs_P0", "P2_vs_P0", "P2_vs_P1"):
        ok = {H: sum(1 for t in tests if t["merge"] == m and t["cmp"] == k and t["H"] == H and t["dLL"][2] < 0 and t["holm"] < 0.05) for H in (20, 60)}
        print(f"merge x{m}: {k} families passing the log-loss leg: H20 {ok[20]}/3, H60 {ok[60]}/3")
json.dump(out, open(E.OUT + "/r10_block_sens.json", "w"), indent=1, default=float)
