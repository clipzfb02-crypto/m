"""K8 T1b (POST HOC, EXPLORATORY; not in PREREG): why the Gaussian crossing formula overstated T1's up-crossing rate.

T1 evaluated p_up(theta, rho) with theta in raw z units, but z = dC20 / (ATR14 sqrt 20) does not have unit variance
(ATR > sd of one-bar changes). Here the formula is re-evaluated at the standardised level u = (theta - mean z) / sd z.
Reads out/t1_persistence.json only (no new data access beyond the means recomputed from the same loader).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import numpy as np
import k8lib as K
import t1_persistence as T1
import warnings
import apexdata as ad
rows = []
for name, kw in T1.DATASETS:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); df = ad.load(**kw)
    z = T1.zscore(df)[T1.WARM:]; z = z[np.isfinite(z)]
    rho = float(np.corrcoef(z[:-1], z[1:])[0, 1]); mu, sd = float(z.mean()), float(z.std())
    for th in (1.0, 1.5):
        emp = float(((z[:-1] < th) & (z[1:] >= th)).mean())
        raw = K.upcross_prob(th, rho); std = K.upcross_prob((th - mu) / sd, rho)
        ratio_atr = float(np.nanmean(K.atr_wilder(df.high.values, df.low.values, df.close.values)[T1.WARM:]) /
                          np.nanstd(np.diff(df.close.values)))
        kurt = float(((z - mu) ** 4).mean() / sd ** 4)
        rows.append(dict(ds=name, theta=th, mean_z=mu, sd_z=sd, kurt_z=kurt, rho=rho, emp=emp, gauss_raw=raw,
                         gauss_std=std, emp_over_std=emp / std, atr_over_sd_dC=ratio_atr))
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()})
json.dump(rows, open(os.path.join(HERE, "out", "t1b_posthoc_crossing.json"), "w"), indent=1)
