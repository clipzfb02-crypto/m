"""R10 (2026-12-03): size of the Panama-adjustment look-ahead (section C "known approximation").

e15data shifts every bar before a roll by that roll's reopen gap, using the FULL-SAMPLE roll list. At bar t a live chart
does not yet know the rolls after t. Since every bar <= t is shifted by the same K_t = sum of the gaps of the rolls after
t, the as-of-t feature vector equals the feature vector of the series (o, h, l, c) - K_t, evaluated at t. K_t is
piecewise constant between rolls, so one feature build per roll segment gives the exact as-of features for every bar.

Shift-invariant features (ATR distances, EMA differences, counts, labels, HEUR0) do not change. Log-price features
(rvr, atrz) do. This script rebuilds the (a) H = 20 rows with as-of features, REFITS HEUR1 / HEUR2 / LR15 / LR on
the as-of Dev rows with the frozen e15models code, scores Test, and compares the Test dLL vs HEUR1 with the stored values.
Only CME futures with identifiable rolls are covered (ES_1h, YM_1h, RTY_1h, CL_1h, *_5m); NQL is vendor back-adjusted
(gaps unknown) and BTC is spot (no rolls). Usage: python -I r10b_panama.py DS [DS ...]
"""
import pickle
import sys

import numpy as np

E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, E15)
import e15data  # noqa: E402
import e15feat as F  # noqa: E402
import e15models as M  # noqa: E402
import e15run as R  # noqa: E402

CAP = {}
_orig = e15data._panama


def _spy(d, roll_idx):
    g = {}
    for i in sorted(roll_idx):
        if i > 0:
            g[int(i)] = float(d.open.values[i] - d.close.values[i - 1])
    CAP["gaps"] = g
    return _orig(d, roll_idx)


e15data._panama = _spy


def ll(y, p):
    p = np.clip(p, M.PMIN, M.PMAX)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def main(ds):
    CAP.clear()
    d, meta = e15data.load(ds)
    gaps = CAP.get("gaps", {})
    n = len(d)
    rolls = np.array(sorted(gaps))
    G = np.array([gaps[i] for i in rolls])
    # K_t = sum of gaps of rolls strictly after t (roll bar i shifts bars [0, i))
    K = np.array([G[rolls > t].sum() for t in range(n)]) if len(rolls) else np.zeros(n)
    feat, aux = F.build_features(d, meta)
    feat_asof = feat.copy()
    for k in np.unique(K):
        if k == 0:
            continue
        dk = d.copy()
        for col in ("open", "high", "low", "close"):
            dk[col] = dk[col].values - k
        fk, _ = F.build_features(dk, meta)
        m = K == k
        feat_asof.loc[m, :] = fk.loc[m, :].values
    chg_cols = [c for c in feat.columns if not np.allclose(np.nan_to_num(feat[c].values, nan=-9e9),
                                                          np.nan_to_num(feat_asof[c].values, nan=-9e9),
                                                          rtol=1e-9, atol=1e-9)]
    stride = R.STRIDE.get(ds, 1)
    rows0 = F.rows_a(d, meta, feat, aux, 20, stride)
    rows1 = F.rows_a(d, meta, feat_asof, aux, 20, stride)
    assert np.array_equal(rows0.t.values, rows1.t.values) and np.array_equal(rows0.y.values, rows1.y.values)
    t = rows0.t.values
    y = rows0.y.values.astype(int)
    sp, B, T0 = R.splits(n, t, 20)
    tr, ev = sp["test"]
    stored = pickle.load(open(f"{E15}/out/run_{ds}.pkl", "rb"))["runs"]["a20"]["folds"]["test"]
    assert np.array_equal(stored["t"], t[ev])
    out = {}
    for tag, rows in (("full-sample adj", rows0), ("as-of adj", rows1)):
        P = {}
        P["HEUR1"], _, _ = M.fit_predict("HEUR1", rows[["hz"]].values[tr], y[tr], rows[["hz"]].values[ev],
                                         standardise=False)
        ld = rows.log_d.values
        kn = np.quantile(ld[tr], [0.05, 0.275, 0.5, 0.725, 0.95])
        P["HEUR2"], _, _ = M.fit_predict("HEUR2", M.heur2_design(ld[tr], rows.lvr.values[tr], rows.side.values[tr], kn),
                                         y[tr], M.heur2_design(ld[ev], rows.lvr.values[ev], rows.side.values[ev], kn))
        allc = R.feature_sets("a")["combined"]
        for mname, cols in (("LR15", F.LR15["a"]), ("LR", allc)):
            P[mname], _, _ = M.fit_predict(mname, rows[cols].values[tr], y[tr], rows[cols].values[ev])
        out[tag] = P
    ye = y[ev].astype(float)
    print(f"{ds}: rolls {len(rolls)}, |gap|/close median {np.median(np.abs(G) / d.close.values[rolls]):.4f}, "
          f"Test rows with K != 0: {int((K[t[ev]] != 0).sum())}/{int(ev.sum())}; features that change: {chg_cols}")
    for c in chg_cols:
        dv = np.abs(feat[c].values - feat_asof[c].values)
        print(f"   {c:6s} max |change| {np.nanmax(dv):.4f}  median over changed bars "
              f"{np.nanmedian(dv[dv > 1e-12]) if (dv > 1e-12).any() else 0:.5f}  feature sd {np.nanstd(feat[c].values):.3f}")
    for m in ("HEUR2", "LR15", "LR"):
        r0 = 100 * (ll(ye, out['full-sample adj']['HEUR1']) - ll(ye, out['full-sample adj'][m])) / ll(ye, out['full-sample adj']['HEUR1'])
        r1 = 100 * (ll(ye, out['as-of adj']['HEUR1']) - ll(ye, out['as-of adj'][m])) / ll(ye, out['as-of adj']['HEUR1'])
        st = 100 * (ll(ye, stored['P']['HEUR1']) - ll(ye, stored['P'][m])) / ll(ye, stored['P']['HEUR1'])
        dp = np.max(np.abs(out['full-sample adj'][m] - stored['P'][m]))
        print(f"   {m:5s} Test dLL vs HEUR1: stored {st:+.3f} %, refit full-sample {r0:+.3f} % (max|p - stored| {dp:.1e}), "
              f"refit as-of {r1:+.3f} %, max |p_asof - p_full| {np.max(np.abs(out['as-of adj'][m] - out['full-sample adj'][m])):.4f}")


if __name__ == "__main__":
    for ds in sys.argv[1:]:
        main(ds)
