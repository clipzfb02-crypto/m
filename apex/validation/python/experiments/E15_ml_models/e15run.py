"""E15 per-dataset runner: features -> rows -> walk-forward (4 folds) + final Dev fit -> untouched Test.
Saves predictions, coefficients, permutation importances and shuffled-label nulls to out/run_<ds>.pkl and the
deployment-candidate rows to out/rows15_<ds>.pkl.  Usage: python -I e15run.py NAME [NAME ...]
"""
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e15data  # noqa: E402
import e15feat as F  # noqa: E402
import e15models as M  # noqa: E402

OUT = os.path.join(HERE, "out")
STRIDE = {"NQL_5m": 6, "NQL_15m": 2, "BTC_1h": 2}
ML_MODELS = ["LR", "TREE", "GBM", "KNN", "HMM", "LR15"]
GROUP_NAMES = ["STRUCTURE", "LIQUIDITY", "TREND", "MOMENTUM", "VOLATILITY", "VOLUME", "CONTEXT"]
RNG = np.random.default_rng(20261128)


def logloss(y, p):
    p = M.clipp(p)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def splits(n, t, Hlab):
    """Returns dict fold -> (train_mask, eval_mask) over rows with decision bar t."""
    T0 = int(np.floor(0.75 * n))
    B = [int(np.floor(k * T0 / 5)) for k in range(6)]  # B[0]=0 .. B[5]=T0
    out = {}
    for k in range(2, 6):  # WF folds: train blocks < k, validate block k (1-indexed) -> starts B[k-1]
        bs, be = B[k - 1], B[k]
        tr = (t + Hlab < bs)
        ev = (t >= bs + Hlab) & (t + Hlab < be)
        out[f"wf{k}"] = (tr, ev)
    out["test"] = ((t + Hlab < T0), (t >= T0 + Hlab))
    return out, B, T0


def feature_sets(target):
    if target == "a":
        G = F.GROUPS_A
        base = ["hz"]
    elif target == "c":
        G = F.GROUPS_C
        base = []
    else:
        G = F.GROUPS
        base = []
    allf = base + [f for g in GROUP_NAMES for f in G[g]]
    sets = {"combined": allf}
    for g in GROUP_NAMES:
        sets[f"only_{g}"] = base + list(G[g])
        sets[f"drop_{g}"] = [f for f in allf if f not in G[g]]
    return sets


def perm_importance(model_name, fitted, Xev, yev, cols, groups, max_rows=20000, reps=3):
    pr, m = fitted
    if len(Xev) > max_rows:
        sel = np.sort(RNG.choice(len(Xev), max_rows, replace=False))
        Xev = Xev[sel]
        yev = yev[sel]
    B = pr.transform(Xev)
    base = logloss(yev, m.predict_proba(B)[:, 1])
    imp_f = {}
    for j, cname in enumerate(cols):
        dl = []
        for r in range(reps):
            Bp = B.copy()
            Bp[:, j] = B[RNG.permutation(len(B)), j]
            dl.append(logloss(yev, m.predict_proba(Bp)[:, 1]) - base)
        imp_f[cname] = float(np.mean(dl))
    imp_g = {}
    for g, gcols in groups.items():
        idx = [cols.index(cn) for cn in gcols if cn in cols]
        if not idx:
            continue
        dl = []
        for r in range(reps):
            Bp = B.copy()
            perm = RNG.permutation(len(B))
            Bp[:, idx] = B[perm][:, idx]
            dl.append(logloss(yev, m.predict_proba(Bp)[:, 1]) - base)
        imp_g[g] = float(np.mean(dl))
    return imp_f, imp_g


def run_target(name, d, meta, feat, aux, target, H, hmmP, primary):
    stride = STRIDE.get(name, 1)
    if target == "a":
        rows = F.rows_a(d, meta, feat, aux, H, stride)
        Hlab = H
    elif target == "b":
        rows = F.rows_b(d, meta, feat, aux, H, stride)
        Hlab = H
    else:
        rows = F.rows_c(d, meta, feat, aux, hold=12)
        Hlab = 13
    n = len(d)
    t = rows.t.values
    y = rows.y.values.astype(int)
    sp, B, T0 = splits(n, t, Hlab)
    sets = feature_sets(target)
    groups = F.GROUPS_A if target == "a" else (F.GROUPS_C if target == "c" else F.GROUPS)
    allc = sets["combined"]
    sess = d.sess.values[t]
    res = dict(name=name, target=target, H=H, n_rows=len(rows), T0=T0, B=B, folds={}, coefs={}, perm={},
               shuffle={}, train_q={})
    for fold, (tr, ev) in sp.items():
        if tr.sum() < 200 or ev.sum() < 50:
            res["folds"][fold] = None
            continue
        ytr, yev = y[tr], y[ev]
        P = {}
        # ---- heuristic baselines
        if target == "a":
            P["HEUR0"] = M.clipp(rows.p_heur0.values[ev])
            p, _, ft = M.fit_predict("HEUR1", rows[["hz"]].values[tr], ytr, rows[["hz"]].values[ev], standardise=False)
            P["HEUR1"] = p
            ld = rows.log_d.values
            kn = np.quantile(ld[tr], [0.05, 0.275, 0.5, 0.725, 0.95])
            Xh_tr = M.heur2_design(ld[tr], rows.lvr.values[tr], rows.side.values[tr], kn)
            Xh_ev = M.heur2_design(ld[ev], rows.lvr.values[ev], rows.side.values[ev], kn)
            P["HEUR2"], _, _ = M.fit_predict("HEUR2", Xh_tr, ytr, Xh_ev, standardise=True)
        elif target == "b":
            P["ZERO"] = np.full(ev.sum(), 0.5)
            P["CLIM"] = M.clipp(np.full(ev.sum(), ytr.mean()))
            P["TREND"], _, _ = M.fit_predict("TREND", rows[["trend_sig"]].values[tr], ytr,
                                             rows[["trend_sig"]].values[ev], standardise=False)
            P["MOM"], _, ftm = M.fit_predict("TREND", rows[["mom_sig"]].values[tr], ytr,
                                             rows[["mom_sig"]].values[ev], standardise=False)
            if ftm is not None:
                res["coefs"].setdefault("MOM", {})[fold] = dict(coef=ftm[1].coef_[0].tolist(),
                                                               intercept=float(ftm[1].intercept_[0]))
        # ---- ML models
        hk = "test" if fold == "test" else fold
        pi = hmmP[hk][t]
        qtr = {}
        for mname in ML_MODELS:
            if mname == "HMM":
                if target == "a":
                    hz = rows.hz.values
                    X = np.column_stack([hz, pi[:, 0], pi[:, 1], hz * pi[:, 0], hz * pi[:, 1]])
                else:
                    X = pi[:, :2]
                cols = None
            else:
                cols = F.LR15[target] if mname == "LR15" else allc
                X = rows[cols].values
            need_train = (target == "c")
            p, ptr, fitted = M.fit_predict(mname, X[tr], ytr, X[ev], return_train=need_train)
            P[mname] = p
            if need_train and ptr is not None:
                qtr[mname] = float(np.quantile(ptr, 2.0 / 3.0))
            if mname in ("LR15", "LR", "HMM") and fitted is not None:
                pr, mdl = fitted
                res["coefs"].setdefault(mname, {})[fold] = dict(coef=mdl.coef_[0].tolist(),
                                                                intercept=float(mdl.intercept_[0]),
                                                                mu=pr.mu.tolist(), sd=pr.sd.tolist(),
                                                                med=pr.med.tolist(), cols=cols)
            if primary and mname in ("LR", "GBM") and fitted is not None:
                res["perm"].setdefault(mname, {})[fold] = perm_importance(mname, fitted, X[ev], yev, cols,
                                                                          {g: groups[g] for g in GROUP_NAMES})
        # ---- ablation (primary horizon only): LR and GBM on only-X / drop-X
        if primary:
            for sname, cols in sets.items():
                if sname == "combined":
                    continue
                for mname in ("LR", "GBM"):
                    p, ptr, _ = M.fit_predict(mname, rows[cols].values[tr], ytr, rows[cols].values[ev],
                                              return_train=(target == "c"))
                    P[f"{mname}|{sname}"] = p
                    if target == "c" and ptr is not None:
                        qtr[f"{mname}|{sname}"] = float(np.quantile(ptr, 2.0 / 3.0))
        ent = dict(idx=np.flatnonzero(ev), y=yev, t=t[ev], sess=sess[ev], P=P, n_train=int(tr.sum()))
        if target == "a":
            ent["kind"] = rows.kind.values[ev]
            ent["log_d"] = rows.log_d.values[ev]
        if target == "c":
            ent.update(net=rows.net.values[ev], gross=rows.gross.values[ev], side=rows.side.values[ev],
                       trend_agree=rows.trend_agree.values[ev], cost=rows.cost.values[ev],
                       mom_agree=rows.mom_agree.values[ev], mr_agree=rows.mr_agree.values[ev])
            res["train_q"][fold] = qtr
        res["folds"][fold] = ent
        # ---- shuffled-label null on the final fit, (a) and (b) primary
        if fold == "test" and primary and target in ("a", "b"):
            sh = {}
            ntr = int(tr.sum())
            for s in range(5):
                off = int(RNG.integers(int(0.1 * ntr), int(0.9 * ntr)))
                ysh = np.roll(ytr, off)
                for mname in ("LR", "GBM"):
                    p, _, _ = M.fit_predict(mname, rows[allc].values[tr], ysh, rows[allc].values[ev])
                    sh.setdefault(mname, []).append(p)
            res["shuffle"] = sh
    # rows for the universal LR15 fit (Dev + Test flags)
    keep = list(dict.fromkeys(F.LR15[target] + ["t", "y"] + (["p_heur0", "hz", "log_d", "lvr", "side"] if target == "a"
                                                               else (["trend_sig"] if target == "b" else
                                                                     ["net", "gross", "trend_agree"]))))
    r15 = rows[keep].copy()
    r15["dev"] = sp["test"][0]
    r15["test"] = sp["test"][1]
    r15["sess"] = sess
    return res, r15


def run_dataset(name):
    t0 = time.time()
    d, meta = e15data.load(name)
    feat, aux = F.build_features(d, meta)
    n = len(d)
    T0 = int(np.floor(0.75 * n))
    B = [int(np.floor(k * T0 / 5)) for k in range(6)]
    obs = M.hmm_obs(aux["c"], aux["h"], aux["l"], meta["tick"])
    hmmP = {}
    hmm_params = {}
    for k in range(2, 6):
        hmmP[f"wf{k}"], hmm_params[f"wf{k}"] = M.hmm_filtered(obs, B[k - 1])
    hmmP["test"], hmm_params["test"] = M.hmm_filtered(obs, T0)
    print(f"[{name}] features+HMM {time.time() - t0:.0f}s", flush=True)
    out = dict(name=name, meta=meta, n=n, hmm=hmm_params, runs={})
    r15s = {}
    for tgt, H, primary in (("a", 20, True), ("a", 60, False), ("b", 20, True), ("b", 60, False), ("c", 12, True)):
        t1 = time.time()
        res, r15 = run_target(name, d, meta, feat, aux, tgt, H, hmmP, primary)
        out["runs"][f"{tgt}{H}"] = res
        r15s[f"{tgt}{H}"] = r15
        print(f"[{name}] {tgt}{H}: rows {res['n_rows']} {time.time() - t1:.0f}s", flush=True)
    with open(os.path.join(OUT, f"run_{name}.pkl"), "wb") as f:
        pickle.dump(out, f)
    with open(os.path.join(OUT, f"rows15_{name}.pkl"), "wb") as f:
        pickle.dump(r15s, f)
    print(f"[{name}] done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    for nm in sys.argv[1:]:
        run_dataset(nm)
