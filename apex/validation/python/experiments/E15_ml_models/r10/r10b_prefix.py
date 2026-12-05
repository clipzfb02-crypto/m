"""R10 (2026-12-03) stronger prefix (no-lookahead) test.

test_causal.py cuts the series at m = 3,000-5,000 bars (just past the 600-bar warm-up) and compares the 36 feature
columns and 4 candidate arrays. This test cuts INSIDE the Test period (m = T0 + 300 and m = n - 50) and compares, for
every bar 600 <= t < m: all 36 feature columns, every aux array that enters a row (atr, sig50, ema20/50, d_up, d_dn,
cand_px, cand_av [-> log_age], cand_stack, cand_pfvg, cand_dopp, fvg_up/dn, nlev_up3/dn3, mom12), the (a) H = 20
row features of rows whose label window ends before m, and the forward-filtered HMM state probabilities (final-fit
parameters, which use bars < T0 only). Usage: python -I r10b_prefix.py DS [DS ...]
"""
import sys

import numpy as np

E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, E15)
import e15data  # noqa: E402
import e15feat as F  # noqa: E402
import e15models as M  # noqa: E402
import e15run as R  # noqa: E402

AUXK = ["atr", "sig50", "ema20", "ema50", "d_up", "d_dn", "cand_px", "cand_av", "cand_stack", "cand_pfvg",
        "cand_dopp", "fvg_up", "fvg_dn", "nlev_up3", "nlev_dn3", "mom12"]


def same(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return np.isclose(a, b, rtol=1e-9, atol=1e-9) | (np.isnan(a) & np.isnan(b))


def run(ds):
    d, meta = e15data.load(ds)
    n = len(d)
    T0 = int(np.floor(0.75 * n))
    feat, aux = F.build_features(d, meta)
    obs = M.hmm_obs(aux["c"], aux["h"], aux["l"], meta["tick"])
    Pfull, _ = M.hmm_filtered(obs, T0)
    stride = R.STRIDE.get(ds, 1)
    rows_full = F.rows_a(d, meta, feat, aux, 20, stride)
    for m in (T0 + 300, n - 50):
        dp = d.iloc[:m].reset_index(drop=True)
        fp, ap = F.build_features(dp, meta)
        bad = []
        for k in feat.columns:
            s = same(feat[k].values[:m], fp[k].values)[F.WARM:]
            if not s.all():
                bad.append((k, int((~s).sum())))
        for k in AUXK:
            s = same(aux[k][:m], ap[k])[F.WARM:]
            if not s.all():
                bad.append((k, int((~s).sum())))
        rp = F.rows_a(dp, meta, fp, ap, 20, stride)
        rf = rows_full[rows_full.t + 20 < m].reset_index(drop=True)
        rows_ok = len(rp) == len(rf) and np.array_equal(rp.t.values, rf.t.values)
        if rows_ok:
            for k in rf.columns:
                if not same(rf[k].values, rp[k].values).all():
                    bad.append(("row:" + k, int((~same(rf[k].values, rp[k].values)).sum())))
        obsp = M.hmm_obs(ap["c"], ap["h"], ap["l"], meta["tick"])
        Pp, _ = M.hmm_filtered(obsp, T0)
        hmm_ok = np.allclose(Pfull[:m], Pp, atol=1e-9)
        print(f"{ds} cut m={m} (T0={T0}, n={n}): mismatches {bad if bad else 'NONE'}; (a) rows identical {rows_ok} "
              f"({len(rf)} rows); HMM filtered probs identical {hmm_ok}", flush=True)


if __name__ == "__main__":
    for ds in sys.argv[1:]:
        run(ds)
