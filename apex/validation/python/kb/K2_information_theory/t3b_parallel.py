"""T3b: a parallel driver for t3_mi.py that produces BIT-IDENTICAL output.

Why: t3_mi.py is single-threaded; NQ_L5m at H = 5 (16,732 thinned rows) takes ~1.5 h per run and the earlier
attempt was interrupted before NQ_L1h and the H = 5 runs of NQ_L5m / NQ_L15m were finished.

How identity is kept: in t3_mi.main the shared generator `rng` is consumed only by copula(), by the D1 jitter
(rng.uniform) and by the seed draws (rng.integers) for each null. The estimators and the nulls use their own
seeded generators. This driver walks the same loop in the same order, makes exactly the same draws, computes the
point estimates in the main process, and sends every null (shift or local-permutation) to a process pool with the
seed that the sequential run would have used. Rows are assembled in the original order.

Verification: `python t3b_parallel.py ES_1h --check` recomputes ES_1h (finished by t3_mi.py) and compares every
column with out/t3_ES_1h.csv and out/t3cmi_ES_1h.csv (expects max |diff| = 0).

Options:
  --only-H 5      compute nulls only for H = 5; for the other horizon the draws are replayed (no nulls), its point
                  estimates are compared with the existing CSV rows, and the existing rows are kept.
  --workers N     pool size (default 3).
Usage: nice -n 10 python t3b_parallel.py <dataset> [--only-H 5] [--workers 3] [--check]
"""
import argparse
import io
import os
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

import itlib as L
import t3_mi as T


def _est(kind):
    return (lambda a, b: L.mi_ross(a, b, 5)) if kind == "ross" else (lambda a, b: L.mi_ksg(a, b, 5))


def job_shift(kind, xx, yy, nnull, seed):
    return L.shift_null(xx, yy, _est(kind), nnull, seed=seed)


def job_lperm(x, y, z, seed):
    return T.local_perm_null_fast(x, y, z, 5, 5, 200, seed=seed)


def run(name, only_h=None, workers=3, check=False):
    t0 = time.time()
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    d, _ = L.load(name); d = d.iloc[600:].reset_index(drop=True)
    n = len(f); cut = int(0.6 * n)
    rows, crow = [], []          # (row dict, future or None)
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    pool = ProcessPoolExecutor(max_workers=workers)
    for H in (20, 5):
        do_null = (only_h is None) or (H == only_h)
        trm = np.zeros(n, bool); trm[: cut - H] = True
        f["tod"] = L.tod_feature(d, f, trm, T.TODMIN[T.tf_of(name)])
        segs = {"IS": np.arange(0, cut - H, H), "OOS": np.arange(cut, n - H, H)}
        for seg, idx in segs.items():
            g = f.iloc[idx]
            good = np.all(np.isfinite(g[T.FEATS + [f"R{H}"]].values), axis=1)
            g = g[good]
            R = g[f"R{H}"].values
            outs = {"absR": np.abs(R), "R": R}
            nz = R != 0
            for feat in T.FEATS:
                x = g[feat].values
                cx = L.copula(x, rng)
                for oname in ("absR", "R", "D1"):
                    if oname == "D1":
                        kind = "ross"
                        xx, yy = cx[nz], (R[nz] > 0).astype(int)
                        mi = L.mi_ross(xx, yy, 5); sp = spearmanr(xx, yy)[0]; pr = pearsonr(xx, yy)[0]
                        xb, yb = xx, yy + rng.uniform(-0.25, 0.25, len(yy))
                    else:
                        kind = "ksg"
                        yy = outs[oname]; cy = L.copula(yy, rng)
                        xx = cx; mi = L.mi_ksg(cx, cy, 5); sp = spearmanr(x, yy)[0]; pr = pearsonr(x, yy)[0]
                        yy = cy; xb, yb = x, outs[oname]
                    row = dict(dataset=name, family=L.FAMILY[name], H=H, segment=seg, feature=feat, outcome=oname,
                               n=len(yy), mi=mi, spearman=sp, pearson=pr)
                    fut = None
                    if seg == "OOS":
                        nnull = 200 if feat in T.ENT else 100
                        seed = int(rng.integers(1 << 30))
                        if do_null:
                            fut = pool.submit(job_shift, kind, xx, yy, nnull, seed)
                        if oname != "D1":
                            row.update(mi_bin10=L.mi_binned(xb, yb, 10), mi_bin10_mm=L.mi_binned(xb, yb, 10, True),
                                       mi_bin30=L.mi_binned(xb, yb, 30))
                    rows.append((row, fut))
            if seg == "OOS":
                z = np.c_[L.copula(g.lrv20.values, rng), L.copula(g.lrv120.values, rng), L.copula(g.er20.values, rng)]
                y = L.copula(np.abs(R), rng)
                for feat in ("pe3", "sampen", "lz"):
                    x = L.copula(g[feat].values, rng)
                    c = L.cmi_ksg(x, y, z, 5)
                    seed = int(rng.integers(1 << 30))
                    fut = pool.submit(job_lperm, x, y, z, seed) if do_null else None
                    crow.append((dict(dataset=name, family=L.FAMILY[name], H=H, feature=feat, n=len(y), cmi=c), fut))
        print(name, H, "submitted", round(time.time() - t0), "s", flush=True)

    # ---- collect
    out_rows, out_c = [], []
    for row, fut in rows:
        if fut is not None:
            nl = fut.result(); mi = row["mi"]
            row.update(null_mean=nl.mean(), null_sd=nl.std(), null_q99=np.quantile(nl, 0.99),
                       p=(1 + (nl >= mi).sum()) / (1 + len(nl)), excess=mi - nl.mean(),
                       rho_I=float(np.sqrt(1 - np.exp(-2 * max(mi - nl.mean(), 0)))))
        out_rows.append(row)
    for row, fut in crow:
        if fut is not None:
            nl = fut.result(); c = row["cmi"]
            row.update(null_mean=nl.mean(), null_sd=nl.std(), p=(1 + (nl >= c).sum()) / 201, excess=c - nl.mean())
            print(name, row["H"], "CMI", row["feature"], f"{c:+.5f} null {nl.mean():+.5f}±{nl.std():.5f}", flush=True)
        out_c.append(row)
    pool.shutdown()
    new = pd.DataFrame(out_rows); newc = pd.DataFrame(out_c)
    print(name, "all nulls done", round(time.time() - t0), "s", flush=True)

    p_main, p_cmi = f"{L.OUT}/t3_{name}.csv", f"{L.OUT}/t3cmi_{name}.csv"
    if check:
        old = pd.read_csv(p_main); oldc = pd.read_csv(p_cmi)
        nw = pd.read_csv(io.StringIO(new.to_csv(index=False)))   # same float round trip as a CSV
        nwc = pd.read_csv(io.StringIO(newc.to_csv(index=False)))
        for a, b, lab in ((old, nw, "t3"), (oldc, nwc, "t3cmi")):
            num = [c for c in a.columns if a[c].dtype.kind == "f"]
            diff = np.nanmax(np.abs(a[num].values - b[num].values))
            nan_same = bool((np.isnan(a[num].values) == np.isnan(b[num].values)).all())
            same_txt = all((a[c].astype(str) == b[c].astype(str)).all() for c in a.columns if c not in num)
            print(f"CHECK {lab}: rows {len(a)} vs {len(b)}; max |diff| over numeric columns {diff:.3e}; "
                  f"non-numeric identical {same_txt}; NaN pattern identical {nan_same}", flush=True)
        return
    if only_h is not None:
        # keep the existing rows for the replayed horizon; verify that the replayed point estimates match them
        old = pd.read_csv(p_main); oldc = pd.read_csv(p_cmi)
        keep_h = 20 if only_h == 5 else 5
        o = old[old.H == keep_h].reset_index(drop=True); nn = new[new.H == keep_h].reset_index(drop=True)
        if len(o):
            dmi = np.nanmax(np.abs(o.mi.values - nn.mi.values))
            print(f"replay check H={keep_h}: {len(o)} rows; max |mi diff| {dmi:.3e}", flush=True)
            assert dmi < 1e-12, "replayed point estimates differ from the existing run"
            new = pd.concat([o, new[new.H == only_h]], ignore_index=True)
            newc = pd.concat([oldc[oldc.H == keep_h], newc[newc.H == only_h]], ignore_index=True)
        else:
            new = new[new.H == only_h]; newc = newc[newc.H == only_h]
    new.to_csv(p_main, index=False); newc.to_csv(p_cmi, index=False)
    print(name, "written", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset"); ap.add_argument("--only-H", type=int, default=None)
    ap.add_argument("--workers", type=int, default=3); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    run(a.dataset, a.only_H, a.workers, a.check)
