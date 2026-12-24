"""R10 red-team extension T1 (pre-registered in the report, section R10.0, before this was run).
Question: is the OOS information of the Hys-A ATR14-pct / RV20-pct state about the ABSOLUTE next-H range
(Ya = log(range_H / ATR100_t)) a volatility regime, or time-of-day seasonality?
Models, fitted IS per symbol with the R1 splits, purge and validity mask:
  M_S   R1 state-mean model (3 state means)
  M_T   IS mean of Ya per time-of-day bucket (NY clock; 30 min on 5m, 60 min on 1h)
  M_TS  additive OLS on IS: Ya ~ TOD-bucket dummies + state dummies
Metrics: OOS R^2 vs the pooled IS mean for each model, and R2_inc = 1 - MSE(M_TS)/MSE(M_T), day-block bootstrap
(the R1 cluster ids, 2,000 replicates). Holm over the 8 R2_inc tests.
Everything at t uses bars <= t (TOD bucket of bar t, state at t); coefficients are IS only."""
import json, sys
import numpy as np
import e4lib as E

DEFS = ["p_atr", "p_rv"]
HS = [20, 60]


def fit_tod(Y, b, iv, nb):
    mu0 = Y[iv].mean()
    m = np.full(nb, mu0)
    for k in range(nb):
        sel = iv[b[iv] == k]
        if len(sel) >= 5:
            m[k] = Y[sel].mean()
    return m


def fit_additive(Y, b, s, iv, nb):
    """OLS with TOD dummies (all buckets seen IS) + state dummies (states 1, 2; state 0 is the reference)."""
    seen = np.unique(b[iv])
    col = {k: i for i, k in enumerate(seen)}
    def design(idx):
        X = np.zeros((len(idx), len(seen) + 2))
        for j, k in enumerate(b[idx]):
            if k in col:
                X[j, col[k]] = 1.0
        X[:, len(seen)] = (s[idx] == 1); X[:, len(seen) + 1] = (s[idx] == 2)
        return X
    beta = np.linalg.lstsq(design(iv), Y[iv], rcond=None)[0]
    # unseen OOS buckets: use the mean TOD intercept
    def pred(idx):
        X = design(idx)
        unseen = X[:, :len(seen)].sum(1) == 0
        p = X @ beta
        p[unseen] += beta[:len(seen)].mean()
        return p
    return pred


def run(fam):
    rows = []
    dsets = E.datasets(fam)
    for H in HS:
        for d in DEFS:
            eS, eT, eTS, e0, bl = [], [], [], [], []
            for name, a, mins in dsets:
                f = E.features(name, a, mins)
                s = E.classify(f[d], **E.HYS["hysA"])
                mx, mn = E.fwd_max_min(a["H"], a["L"], H)
                Y = np.log((mx - mn) / f["A14"]); Ya = np.log((mx - mn) / f["A100"])
                isx, oos, cut = E.split_idx(len(a["C"]), H)
                valid = np.isfinite(Y) & np.isfinite(Ya) & (s >= 0) & np.isfinite(f[d])   # the R1 mask
                iv = isx[valid[isx]]; ov = oos[valid[oos]]
                b = E.tod_bucket(a, mins); nb = int(b.max()) + 1
                mu0 = Ya[iv].mean()
                mus = np.array([Ya[iv][s[iv] == k].mean() if np.any(s[iv] == k) else mu0 for k in range(3)])
                mt = fit_tod(Ya, b, iv, nb)
                pts = fit_additive(Ya, b, s, iv, nb)
                e0.append((Ya[ov] - mu0) ** 2); eS.append((Ya[ov] - mus[s[ov]]) ** 2)
                eT.append((Ya[ov] - mt[b[ov]]) ** 2); eTS.append((Ya[ov] - pts(ov)) ** 2)
                bl.append(E.day_blocks(a, ov, H, E.BPD[fam]))
            e0, eS, eT, eTS, bl = map(np.concatenate, (e0, eS, eT, eTS, bl))
            row = dict(fam=fam, H=H, defn=d, n_oos=int(len(e0)), n_blocks=int(len(np.unique(bl))))
            for tag, ee in (("S", eS), ("T", eT), ("TS", eTS)):
                r, lo, hi = E.block_boot_ratio(ee, e0, bl, reps=2000)
                row[f"R2_{tag}"] = [1 - r, 1 - hi, 1 - lo]
            r, lo, hi = E.block_boot_ratio(eTS, eT, bl, reps=2000)
            row["R2_inc"] = [1 - r, 1 - hi, 1 - lo]
            row["p_inc"] = E.p_from_ci(*row["R2_inc"])
            rows.append(row)
            print(f"{fam} H={H} {d}: R2 state-only {row['R2_S'][0]:+.3f} [{row['R2_S'][1]:+.3f},{row['R2_S'][2]:+.3f}] | "
                  f"TOD-only {row['R2_T'][0]:+.3f} [{row['R2_T'][1]:+.3f},{row['R2_T'][2]:+.3f}] | TOD+state {row['R2_TS'][0]:+.3f} | "
                  f"incremental (state beyond TOD) {row['R2_inc'][0]:+.4f} [{row['R2_inc'][1]:+.4f},{row['R2_inc'][2]:+.4f}]", flush=True)
    return rows


if __name__ == "__main__":
    fams = sys.argv[1:] or ["1h", "5m"]
    rows = []
    for fam in fams:
        rows += run(fam)
    adj = E.holm([r["p_inc"] for r in rows])
    for r, q in zip(rows, adj):
        r["holm_inc"] = float(q)
        print(f"{r['fam']} H={r['H']} {r['defn']}: incremental R2 {r['R2_inc'][0]:+.4f} Holm p {q:.3g}")
    json.dump(rows, open(E.OUT + "/r10_tod_confound.json", "w"), indent=1, default=float)
