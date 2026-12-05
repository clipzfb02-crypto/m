"""E15 analysis (pre-registration A8-A10): metrics, day-block bootstrap skill tests, Holm, decision rules, (c) trading
evaluation with RANDOM-F / DSR / PBO, feature-group ablation, permutation-importance stability, LR15 coefficient
stability and calibration, the pooled LR15-UNI fit, and the shuffled-label null.

Reads out/run_<ds>.pkl and out/rows15_<ds>.pkl written by e15run.py. Writes out/analysis.json and out/tables.md.
Usage: python -I e15analyze.py
"""
import json
import math
import os
import pickle
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import apexstats as S  # noqa: E402
import e15data  # noqa: E402
import e15feat as F  # noqa: E402
import e15models as M  # noqa: E402

OUT = os.path.join(HERE, "out")
NB = 1000
ML = ["LR", "TREE", "GBM", "KNN", "HMM", "LR15"]
GROUPS = ["STRUCTURE", "LIQUIDITY", "TREND", "MOMENTUM", "VOLATILITY", "VOLUME", "CONTEXT"]
RUNS = ["a20", "a60", "b20", "b60", "c12"]
PRIMARY = {"a": "a20", "b": "b20", "c": "c12"}
BENCH = {"a": ["HEUR1", "HEUR2", "HEUR0"], "b": ["ZERO", "TREND", "CLIM", "MOM"], "c": ["CLIM"]}
rng_master = np.random.default_rng(20261128)


def clip(p):
    return np.clip(np.asarray(p, float), M.PMIN, M.PMAX)


def llv(y, p):
    p = clip(p)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def brv(y, p):
    return (clip(p) - y) ** 2


def citl(y, p):
    lp = np.log(clip(p) / (1 - clip(p)))
    a = 0.0
    for _ in range(50):
        mu = 1 / (1 + np.exp(-(a + lp)))
        g = np.sum(y - mu)
        h = np.sum(mu * (1 - mu))
        if h <= 0:
            break
        st = g / h
        a += st
        if abs(st) < 1e-10:
            break
    return float(a)


def metrics(y, p):
    y = np.asarray(y, float)
    p = clip(p)
    out = dict(n=int(len(y)), base=float(y.mean()), brier=float(brv(y, p).mean()), ll=float(llv(y, p).mean()))
    out["auc"] = float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) and np.ptp(p) > 0 else float("nan")
    if np.ptp(p) > 1e-9 and 0 < y.sum() < len(y):
        try:
            cs = S.calibration_slope(p, y)
            out["cal_slope"], out["cal_int"] = cs["slope"], cs["intercept"]
        except Exception:  # noqa: BLE001
            out["cal_slope"] = out["cal_int"] = float("nan")
    else:
        out["cal_slope"] = out["cal_int"] = float("nan")
    out["citl"] = citl(y, p)
    out["ece"] = float(S.expected_calibration_error(p, y, 10, "quantile")["ece"])
    return out


def day_codes(sess):
    u, inv = np.unique(np.asarray(sess), return_inverse=True)
    return inv, len(u)


def boot_idx(nd, block, seed):
    return S.moving_block_bootstrap_indices(nd, int(block), NB, np.random.default_rng(seed))


def ratio_boot(codes, nd, num, den, idx):
    sn = np.bincount(codes, weights=num, minlength=nd)
    sd = np.bincount(codes, weights=den, minlength=nd)
    est = sn.sum() / sd.sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = sn[idx].sum(1) / sd[idx].sum(1)
    bs = bs[np.isfinite(bs)]
    lo, hi = np.quantile(bs, [0.025, 0.975])
    p = 2 * min(np.mean(bs <= 0), np.mean(bs >= 0))
    return float(est), float(lo), float(hi), float(min(1.0, p))


def skill(y, p_model, p_bench, codes, nd, idx):
    d = llv(y, p_bench) - llv(y, p_model)
    est, lo, hi, pv = ratio_boot(codes, nd, d, np.ones(len(y)), idx)
    llb = float(llv(y, p_bench).mean())
    bss = 1 - brv(y, p_model).mean() / brv(y, p_bench).mean()
    return dict(dll=est, lo=lo, hi=hi, p=pv, pct=100 * est / llb, bss=float(bss))


def holm_adj(pv):
    pv = np.asarray(pv, float)
    m = len(pv)
    o = np.argsort(pv)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, (m - r) * pv[i])
        adj[i] = min(1.0, run)
    return adj


def block_days(H, bpd):
    return int(math.ceil(H / bpd)) + 1


# ------------------------------------------------------------------------------------------------ trading (c)
def trade_stats(net, gross, codes, nd, idx, t_bar=None, hold=13):
    n = len(net)
    o = dict(n=int(n))
    if n == 0:
        return o
    w = int((net > 0).sum())
    lo, hi = S.wilson_ci(w, n)
    o.update(win=w / n, win_lo=lo, win_hi=hi, gross=float(gross.mean()), net=float(net.mean()))
    if n >= 2 and len(np.unique(codes)) >= 2:
        e, l_, h_, p_ = ratio_boot(codes, nd, net, np.ones(n), idx)
        o.update(net_lo=l_, net_hi=h_, net_p=p_)
        e, l_, h_, p_ = ratio_boot(codes, nd, gross, np.ones(n), idx)
        o.update(gross_lo=l_, gross_hi=h_)
    pos = net[net > 0].sum()
    neg = -net[net < 0].sum()
    o["pf"] = float(pos / neg) if neg > 0 else float("inf")
    sd = net.std(ddof=1) if n > 1 else float("nan")
    o["sr"] = float(net.mean() / sd) if sd and sd > 0 else float("nan")
    sk, ku = S.sample_skew_kurt(net) if n > 3 else (0.0, 3.0)
    o["skew"], o["kurt"] = float(sk), float(ku)
    if t_bar is not None:
        keep = []
        last_end = -10 ** 9
        for i in np.argsort(t_bar, kind="stable"):
            if t_bar[i] + 1 >= last_end:
                keep.append(i)
                last_end = t_bar[i] + 1 + hold
        keep = np.array(keep, int)
        o["n_nov"] = int(len(keep))
        o["net_nov"] = float(net[keep].mean()) if len(keep) else float("nan")
    return o


def diff_boot(codes, nd, net, mask_a, mask_b, idx):
    """mean(net | a) - mean(net | b) with paired day-block resampling."""
    sa = np.bincount(codes, weights=net * mask_a, minlength=nd)
    ca = np.bincount(codes, weights=mask_a.astype(float), minlength=nd)
    sb = np.bincount(codes, weights=net * mask_b, minlength=nd)
    cb = np.bincount(codes, weights=mask_b.astype(float), minlength=nd)
    est = sa.sum() / ca.sum() - sb.sum() / cb.sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = sa[idx].sum(1) / ca[idx].sum(1) - sb[idx].sum(1) / cb[idx].sum(1)
    bs = bs[np.isfinite(bs)]
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return float(est), float(lo), float(hi)


def c_variants(ent, qtr, extra_p=None):
    """Boolean take-masks of every (c) trading variant on one fold."""
    n = len(ent["y"])
    V = {"TAKE-ALL": np.ones(n, bool), "HEUR-F": ent["trend_agree"] == 1, "MOM-F": ent["mom_agree"] == 1,
         "MR-F": ent["mr_agree"] == 1}
    for m in ML:
        p = ent["P"][m]
        V[f"{m}>0.5"] = p > 0.5
        V[f"{m}>=q"] = p >= qtr.get(m, np.inf)
    if extra_p is not None:
        for k, (p, q) in extra_p.items():
            V[f"{k}>0.5"] = p > 0.5
            V[f"{k}>=q"] = p >= q
    return V


# ------------------------------------------------------------------------------------------------ main
def main():
    runs = {}
    rows15 = {}
    for ds in e15data.DATASETS:
        f = os.path.join(OUT, f"run_{ds}.pkl")
        if not os.path.exists(f):
            print("missing", ds)
            continue
        with open(f, "rb") as fh:
            runs[ds] = pickle.load(fh)
        with open(os.path.join(OUT, f"rows15_{ds}.pkl"), "rb") as fh:
            rows15[ds] = pickle.load(fh)
    dss = list(runs)
    print("datasets:", dss, flush=True)
    A = dict(datasets=dss, metrics=[], skill=[], wf_skill=[], trade=[], ablation=[], perm={}, lr15={}, uni={},
             shuffle=[], pbo={}, dsr={}, counts={}, hmm={}, mom_coef={}, nrows={})
    seed = 1
    # -------------------------------------------------------------------- per dataset, per run, per fold
    for ds in dss:
        R = runs[ds]
        bpd = R["meta"]["bars_per_day"]
        A["hmm"][ds] = {k: dict(means=v["means"], transmat=v["transmat"]) for k, v in R["hmm"].items()}
        for rk in RUNS:
            if rk not in R["runs"]:
                continue
            res = R["runs"][rk]
            tgt = rk[0]
            H = res["H"] if tgt != "c" else 13
            if tgt == "c":
                add_clim_c(res, rows15[ds][rk], R["n"])
            blk = block_days(H, bpd)
            A["nrows"].setdefault(ds, {})[rk] = dict(rows=res["n_rows"], **{
                fd: (dict(train=e["n_train"], eval=int(len(e["y"])), days=int(len(np.unique(e["sess"]))))
                     if e is not None else None) for fd, e in res["folds"].items()})
            if "MOM" in res["coefs"]:
                A["mom_coef"].setdefault(ds, {})[rk] = {fd: v["coef"][0] for fd, v in res["coefs"]["MOM"].items()}
            for fd, ent in res["folds"].items():
                if ent is None:
                    continue
                y = ent["y"].astype(float)
                codes, nd = day_codes(ent["sess"])
                for mk, p in ent["P"].items():
                    if "|" in mk:
                        continue
                    A["metrics"].append(dict(ds=ds, run=rk, fold=fd, model=mk, **metrics(y, p)))
                idx = boot_idx(nd, blk, seed)
                seed += 1
                for bk in BENCH[tgt]:
                    if bk not in ent["P"]:
                        continue
                    pb = ent["P"][bk]
                    for mk, p in ent["P"].items():
                        if mk == bk:
                            continue
                        if fd != "test" and "|" in mk:
                            continue
                        if fd == "test":
                            sk = skill(y, p, pb, codes, nd, idx)
                            A["skill"].append(dict(ds=ds, run=rk, model=mk, bench=bk, **sk))
                        else:
                            d = float((llv(y, pb) - llv(y, p)).mean())
                            A["wf_skill"].append(dict(ds=ds, run=rk, fold=fd, model=mk, bench=bk, dll=d,
                                                      pct=100 * d / float(llv(y, pb).mean())))
                # ---- ablation contributions (primary only)
                if rk == PRIMARY[tgt]:
                    for mname in ("LR", "GBM"):
                        pc = ent["P"][mname]
                        for g in GROUPS:
                            kd = f"{mname}|drop_{g}"
                            ko = f"{mname}|only_{g}"
                            if kd not in ent["P"]:
                                continue
                            dcon = llv(y, ent["P"][kd]) - llv(y, pc)  # >0: group adds value
                            if fd == "test":
                                e, lo, hi, pv = ratio_boot(codes, nd, dcon, np.ones(len(y)), idx)
                            else:
                                e, lo, hi, pv = float(dcon.mean()), float("nan"), float("nan"), float("nan")
                            refk = {"a": "HEUR1", "b": "ZERO", "c": "CLIM"}[tgt]
                            pr = ent["P"][refk]
                            donly = llv(y, pr) - llv(y, ent["P"][ko])
                            A["ablation"].append(dict(ds=ds, run=rk, fold=fd, model=mname, group=g,
                                                      contrib=e, lo=lo, hi=hi, p=pv,
                                                      only_dll=float(donly.mean()),
                                                      ll_comb=float(llv(y, pc).mean()),
                                                      ll_drop=float(llv(y, ent["P"][kd]).mean()),
                                                      ll_only=float(llv(y, ent["P"][ko]).mean())))
                # ---- shuffled-label null (test, primary a/b)
                if fd == "test" and res.get("shuffle"):
                    bk = "HEUR1" if tgt == "a" else "ZERO"
                    for mname, plist in res["shuffle"].items():
                        dl = [float((llv(y, ent["P"][bk]) - llv(y, p)).mean()) for p in plist]
                        real = float((llv(y, ent["P"][bk]) - llv(y, ent["P"][mname])).mean())
                        A["shuffle"].append(dict(ds=ds, run=rk, model=mname, bench=bk, null=dl, real=real))
            # ---- (c) trading
            if tgt == "c":
                trade_eval(A, ds, res, blk, seed)
                seed += 50
            # ---- permutation importance
            if res["perm"]:
                A["perm"].setdefault(ds, {})[rk] = res["perm"]
            # ---- LR15 coefficient stability and calibration
            if "LR15" in res["coefs"]:
                A["lr15"].setdefault(ds, {})[rk] = res["coefs"]["LR15"]
    # -------------------------------------------------------------------- LR15-UNI
    uni_fit(A, runs, rows15, dss)
    with open(os.path.join(OUT, "analysis.pkl"), "wb") as fh:
        pickle.dump(A, fh)
    print("saved analysis.pkl", flush=True)


def add_clim_c(res, r15, n):
    """(c) CLIM benchmark = training base rate of y on each fold (the runner did not store it; rebuilt with the
    runner's own split function on the same rows)."""
    import e15run
    t = r15.t.values
    y = r15.y.values.astype(float)
    sp, _, _ = e15run.splits(n, t, 13)
    for fd, ent in res["folds"].items():
        if ent is None:
            continue
        tr, ev = sp[fd]
        assert np.array_equal(t[ev], ent["t"]), fd
        ent["P"]["CLIM"] = clip(np.full(int(ev.sum()), y[tr].mean()))


def trade_eval(A, ds, res, blk, seed):
    folds = res["folds"]
    perday = {}
    for fd, ent in folds.items():
        if ent is None:
            continue
        codes, nd = day_codes(ent["sess"])
        idx = boot_idx(nd, blk, seed + {"wf2": 2, "wf3": 3, "wf4": 4, "wf5": 5, "test": 9}[fd])
        V = c_variants(ent, res["train_q"].get(fd, {}))
        net, gross = ent["net"], ent["gross"]
        stats = {}
        for vk, msk in V.items():
            st = trade_stats(net[msk], gross[msk], codes[msk], nd, idx, t_bar=ent["t"][msk])
            if fd == "test" and vk not in ("TAKE-ALL",) and msk.sum() >= 2:
                st["d_all"], st["d_all_lo"], st["d_all_hi"] = diff_boot(codes, nd, net, msk, V["TAKE-ALL"], idx)
                # RANDOM-F: random subsets with the same take count
                k = int(msk.sum())
                if 0 < k < len(net):
                    rg = np.random.default_rng(seed + 7)
                    rm = np.array([net[rg.choice(len(net), k, replace=False)].mean() for _ in range(1000)])
                    st["rand_p"] = float(np.mean(rm >= net[msk].mean()))
                    st["rand_q95"] = float(np.quantile(rm, 0.95))
            stats[vk] = st
            A["trade"].append(dict(ds=ds, fold=fd, variant=vk, **st))
        if fd == "test":
            # DSR: every variant against SR0 of N = all variants
            srs = np.array([stats[v].get("sr", np.nan) for v in V])
            ok = np.isfinite(srs)
            var_sr = float(np.var(srs[ok], ddof=1)) if ok.sum() > 1 else float("nan")
            N = int(len(V))
            dd = {}
            for v in V:
                st = stats[v]
                if st.get("n", 0) >= 10 and np.isfinite(st.get("sr", np.nan)) and np.isfinite(var_sr):
                    r = S.deflated_sharpe_ratio(st["sr"], st["n"], N, var_sr, st["skew"], st["kurt"])
                    dd[v] = dict(dsr=r["dsr"], sr0=r["sr0"], sr=st["sr"], n=st["n"])
            A["dsr"][ds] = dict(N=N, var_sr=var_sr, per_variant=dd)
        else:
            # per-day net sums for PBO
            u, inv = np.unique(ent["sess"], return_inverse=True)
            for vk, msk in V.items():
                s = np.bincount(inv, weights=net * msk, minlength=len(u))
                perday.setdefault(vk, []).append(pd.Series(s, index=u))
    if perday:
        mat = pd.concat({vk: pd.concat(v).groupby(level=0).sum() for vk, v in perday.items()}, axis=1).fillna(0.0)
        mat = mat.sort_index()
        try:
            pb = S.pbo_cscv(mat.values, n_blocks=8, metric="sharpe", purge=1)
            A["pbo"][ds] = dict(pbo=pb["pbo"], prob_oos_loss=pb["prob_oos_loss"], slope=pb["slope"],
                                days=int(len(mat)), N=int(mat.shape[1]))
        except Exception as e:  # noqa: BLE001
            A["pbo"][ds] = dict(error=str(e), days=int(len(mat)))


def uni_fit(A, runs, rows15, dss):
    for rk in RUNS:
        tgt = rk[0]
        cols = F.LR15[tgt]
        parts = [rows15[ds][rk] for ds in dss if rk in rows15[ds]]
        dev = pd.concat([p[p.dev] for p in parts], ignore_index=True)
        Xd = dev[cols].values.astype(float)
        yd = dev.y.values.astype(int)
        pr = M.Prep().fit(Xd)
        mdl = LogisticRegression(C=1.0, max_iter=3000).fit(pr.transform(Xd), yd)
        ptr = clip(mdl.predict_proba(pr.transform(Xd))[:, 1])
        q = float(np.quantile(ptr, 2 / 3))
        coef_std = mdl.coef_[0]
        # raw-space coefficients: logit = b0 + sum b_j (x_j - mu_j)/sd_j  (after median imputation)
        braw = coef_std / pr.sd
        b0raw = float(mdl.intercept_[0] - np.sum(coef_std * pr.mu / pr.sd))
        U = dict(cols=cols, coef_std=coef_std.tolist(), intercept_std=float(mdl.intercept_[0]), mu=pr.mu.tolist(),
                 sd=pr.sd.tolist(), med=pr.med.tolist(), coef_raw=braw.tolist(), intercept_raw=b0raw,
                 n_dev=int(len(dev)), q23=q, per_ds={})
        for ds in dss:
            if rk not in rows15[ds]:
                continue
            r15 = rows15[ds][rk]
            te = r15[r15.test].reset_index(drop=True)
            ent = runs[ds]["runs"][rk]["folds"].get("test")
            if ent is None or len(te) == 0:
                continue
            assert len(te) == len(ent["y"]) and np.array_equal(te.y.values, ent["y"]) and \
                np.array_equal(te.t.values, ent["t"]), (ds, rk)
            p = clip(mdl.predict_proba(pr.transform(te[cols].values.astype(float)))[:, 1])
            y = te.y.values.astype(float)
            bpd = runs[ds]["meta"]["bars_per_day"]
            H = int(rk[1:]) if tgt != "c" else 13
            codes, nd = day_codes(ent["sess"])
            idx = boot_idx(nd, block_days(H, bpd), 777 + len(ds) + H)
            out = dict(metrics=metrics(y, p))
            for bk in BENCH[tgt]:
                if bk in ent["P"]:
                    out[f"vs_{bk}"] = skill(y, p, ent["P"][bk], codes, nd, idx)
            out["vs_LR15_own"] = skill(y, p, ent["P"]["LR15"], codes, nd, idx)
            if tgt == "c":
                net, gross = ent["net"], ent["gross"]
                for fk, msk in (("UNI>0.5", p > 0.5), ("UNI>=q", p >= q)):
                    st = trade_stats(net[msk], gross[msk], codes[msk], nd, idx, t_bar=ent["t"][msk])
                    if msk.sum() >= 2:
                        st["d_all"], st["d_all_lo"], st["d_all_hi"] = diff_boot(codes, nd, net, msk,
                                                                                np.ones(len(net), bool), idx)
                    out[fk] = st
            U["per_ds"][ds] = out
        A["uni"][rk] = U


if __name__ == "__main__":
    main()
