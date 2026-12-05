"""R10 check 5: is the Kalman 'slope variance -> 0' an MLE result or an optimiser artefact, and where does the P3
deviation from the random walk come from?

Per dataset, with the TEST-split fit (training span = bars before the first TEST origin, as in e17run.kalman_fit):
  a. the stored maximised log-likelihood is recomputed at the stored (r, q_mu, q_beta);
  b. a profile likelihood over q_beta in {1e-4, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1}: (r, q_mu) re-maximised by
     Nelder-Mead for each fixed q_beta; reports LL(q_beta) - LL_hat (a drop > 1.92 = rejected at 5%, chi2_1);
  c. on the TEST origins, the P3 forecast is split into its level part (mu_t|t - C_t)/ATR and its slope part
     k * beta_t|t / ATR; PMAE ratios vs the zero-drift RW are reported for each part and for the full P3 (the
     full ratio must reproduce the stored per-dataset value); the sd of beta_t|t / ATR over TEST origins is
     reported (how 'frozen' the slope is in practice).
Usage: r10_kalman.py NAME [NAME ...] -> out/r10/kalman.txt"""
import os
import sys

import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e17core as K  # noqa: E402
import e17data  # noqa: E402
import e17feat  # noqa: E402

QB_GRID = (1e-4, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1)
HCHK = (20, 60, 120)


def main(name):
    df, meta = e17data.load(name)
    f = e17feat.compute(df)
    c = df.close.values.astype(float)
    bad = df.bad.values.astype(bool)
    A = f["atr14"].copy()
    A[~np.isfinite(A)] = A[np.isfinite(A)][0]
    z = np.load(os.path.join(EXP, "out", f"{name}.npz"))
    kal = {row[0]: tuple(float(x) for x in row[1:]) for row in z["kalman"]}
    r, qm, qb, ll_stored = kal["test"]
    sp, t = z["split"], z["t"]
    t0 = int(t[sp == 4].min())
    t_end = t0 - 1
    ll_hat, mu, be = K.kalman_llt(c, A, bad, r, qm, qb, t_end, 600)
    out = [f"== {name}: TEST fit r={r:.3f} q_mu={qm:.3f} q_beta={qb:.2e}; LL stored {ll_stored:.2f} recomputed "
           f"{ll_hat:.2f}"]
    prof = []
    for qf in QB_GRID:
        def nll(x):
            ll, _, _ = K.kalman_llt(c, A, bad, np.exp(x[0]), np.exp(x[1]), qf, t_end, 600)
            return -ll if np.isfinite(ll) else 1e300
        res = minimize(nll, np.log([r, qm]), method="Nelder-Mead", options=dict(maxiter=300, xatol=1e-4, fatol=1e-3))
        prof.append((qf, -res.fun - ll_hat, np.exp(res.x)))
    out.append("   profile LL(q_beta) - LL_hat: " + "; ".join(f"{qf:.0e}: {d:+.1f}" for qf, d, _ in prof))
    # decomposition on TEST origins
    m = sp == 4
    orig = t[m]
    vk = z["validk"][m]
    at = A[orig]
    lev = (mu[orig] - c[orig]) / at
    slo = be[orig] / at
    out.append(f"   TEST beta/ATR: mean {slo.mean():+.2e} sd {slo.std():.2e}; level offset (mu-C)/ATR: mean "
               f"{lev.mean():+.3f} sd {lev.std():.3f}")
    hs = list(np.array([5, 10, 20, 40, 60, 80, 100, 120]))
    for H in HCHK:
        hi = hs.index(H)
        ok = vk >= H
        oo = orig[ok]
        k = np.arange(1, H + 1)
        Z = (c[oo[:, None] + k[None, :]] - c[oo][:, None]) / at[ok][:, None]
        e_rw = np.abs(Z).mean(1)
        e_lev = np.abs(lev[ok][:, None] - Z).mean(1)
        e_slo = np.abs(k[None, :] * slo[ok][:, None] - Z).mean(1)
        e_full = np.abs(lev[ok][:, None] + k[None, :] * slo[ok][:, None] - Z).mean(1)
        stored = np.nansum(z["pmae"][m][ok, hi, 3]) / np.nansum(z["pmae"][m][ok, hi, 0])
        out.append(f"   H={H}: PMAE ratio vs RW  level-only {e_lev.sum() / e_rw.sum():.4f}  slope-only "
                   f"{e_slo.sum() / e_rw.sum():.4f}  full P3 {e_full.sum() / e_rw.sum():.4f} (stored {stored:.4f}); "
                   f"median |H*beta/ATR| {np.median(np.abs(H * slo[ok])):.3f}")
    return out


if __name__ == "__main__":
    allr = []
    for nm in sys.argv[1:]:
        r_ = main(nm)
        print("\n".join(r_), flush=True)
        allr += r_
    with open(os.path.join(EXP, "out", "r10", "kalman.txt"), "a") as fh:
        fh.write("\n".join(allr) + "\n")
