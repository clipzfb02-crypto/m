"""E16 analysis. Usage: python e16analysis.py dev   (train + validation only; writes out/dev_decisions.json)
                        python e16analysis.py test  (reads the frozen dev decisions, evaluates the untouched test split)"""
import json
import os
import sys

import numpy as np
import pandas as pd

import e16data
import e16setups
import e16stats as S

OUT = e16data.OUT
FAMS = e16data.FAMILIES
V0 = "k0_S_24"
VARS = [f"k{k}_{tg}_{H}" for k in (0, 1, 2) for tg in ("S", "R2") for H in (24, 12)]
AB = ["ab_conflict", "ab_unstable", "ab_poor_rr", "ab_history", "ab_volanom", "ab_any", "ab_track"]
SETUPS = e16setups.SETUPS
BASES = e16setups.BASELINES
VOL = {-1: "U", 0: "C", 1: "N", 2: "E"}
TRR = {-1: "U", 0: "RANGE", 1: "TRANS", 2: "TREND"}
SESS = ["ASIA", "LONDON", "NY_AM", "NY_PM", "THIN"]


def load(fam, mode):
    parts = []
    days = {}
    for ds in FAMS[fam]:
        f = os.path.join(OUT, f"events_{ds}{'_TEST' if mode == 'test' else ''}.pkl")
        e = pd.read_pickle(f)
        e["date"] = pd.to_datetime(e.sday).values.astype("datetime64[D]")
        parts.append(e)
        m = json.load(open(os.path.join(OUT, f"meta_{ds}.json")))
        sp = ["2"] if mode == "test" else ["0", "1"]
        days[ds] = sorted(set(sum((m["days"][s] for s in sp), [])))
    ev = pd.concat(parts, ignore_index=True)
    return ev, days


def stats_block(g, v=V0, cost="n"):
    """Summary of the traded events of one cell for variant v."""
    tr = g[g[f"st_{v}"] == 0]
    n = len(tr)
    r = dict(n=n)
    if n == 0:
        return r
    oc = tr[f"oc_{v}"].values
    r["hit"], r["hit_lo"], r["hit_hi"] = S.wilson(int((oc == 1).sum()), n)
    r["stop"] = float((oc == -1).mean()); r["time"] = float((oc == 0).mean())
    r["tie"] = float(tr[f"tie_{v}"].mean())
    nr = tr[f"nR_{v}"].values; gr = tr[f"gR_{v}"].values
    r["gR"] = float(np.mean(gr))
    r["nR"], r["nR_lo"], r["nR_hi"], r["nR_p"] = S.boot_mean(nr, tr.date.values)
    r["sR"] = float(np.nanmean(tr[f"sR_{v}"].values))
    r["nA"] = float(np.mean(tr[f"nA_{v}"].values))
    r["nbp"] = float(np.nanmean(tr[f"nbp_{v}"].values))
    ok = np.isfinite(tr[f"rnR_{v}"].values)
    r["n_rand"] = int(ok.sum())
    r["rnR"] = float(np.nanmean(tr[f"rnR_{v}"].values))
    r["edge"], r["edge_lo"], r["edge_hi"], r["edge_p"] = S.boot_mean((nr - tr[f"rnR_{v}"].values)[ok],
                                                                      tr.date.values[ok])
    r["gedge"], r["gedge_lo"], r["gedge_hi"], r["gedge_p"] = S.boot_mean((gr - tr[f"rgR_{v}"].values)[ok],
                                                                          tr.date.values[ok])
    hd = (oc == 1).astype(float) - tr[f"rhit_{v}"].values
    r["hitdiff"], r["hitdiff_lo"], r["hitdiff_hi"], r["hitdiff_p"] = S.boot_mean(hd[ok], tr.date.values[ok])
    r["mfe"] = float(np.median(tr[f"mfef_{v}"].values)); r["mae"] = float(np.median(tr[f"maef_{v}"].values))
    r["mfe_h"] = float(np.median(tr[f"mfe_{v}"].values)); r["mae_h"] = float(np.median(tr[f"mae_{v}"].values))
    r["bars"] = float(np.median(tr[f"bars_{v}"].values))
    r["bars_hit"] = float(np.median(tr[f"bars_{v}"].values[oc == 1])) if (oc == 1).any() else np.nan
    r["S_atr"] = float(np.median(tr.S.values / tr.A.values)); r["D_atr"] = float(np.median(tr.D.values / tr.A.values))
    r["fallback"] = float(tr.fb.mean())
    # spec 28.3 trade metrics (net R): win rate, average win / loss, profit factor (gross and net), worst losing run
    w = nr > 0
    r["win"] = float(w.mean())
    r["avg_win"] = float(nr[w].mean()) if w.any() else np.nan
    r["avg_loss"] = float(nr[~w].mean()) if (~w).any() else np.nan
    r["pf_net"] = float(nr[w].sum() / -nr[~w].sum()) if (~w).any() and nr[~w].sum() < 0 else np.nan
    gw = gr > 0
    r["pf_gross"] = float(gr[gw].sum() / -gr[~gw].sum()) if (~gw).any() and gr[~gw].sum() < 0 else np.nan
    o_ = np.argsort(tr.ts.values, kind="stable")
    run = best = 0
    for x in nr[o_]:
        run = run + 1 if x <= 0 else 0
        best = max(best, run)
    r["max_consec_loss"] = int(best)
    r["p05_R"] = float(np.percentile(nr, 5))
    return r


def daily_matrix(ev, days, names, variants):
    """Per-day net R (sum over trades with signal on that day, pooled over datasets) for each (setup, variant)."""
    cal = np.array(sorted(set(sum(days.values(), []))), dtype="datetime64[D]")
    pos = {d: i for i, d in enumerate(cal)}
    cols = []; keys = []
    di = np.array([pos.get(d, -1) for d in ev.date.values])
    for s in names:
        ms = (ev.setup_name.values == s) & (di >= 0)
        for v in variants:
            x = np.nan_to_num(ev[f"nR_{v}"].values[ms])
            col = np.bincount(di[ms], weights=x, minlength=len(cal))
            if np.count_nonzero(ev[f"st_{v}"].values[ms] == 0) == 0:
                continue
            cols.append(col); keys.append((s, v))
    return cal, (np.column_stack(cols) if cols else np.zeros((len(cal), 0))), keys


from numba import njit


@njit(cache=True)
def _take(gid, e, x, keep):
    n = len(gid)
    taken = np.zeros(n, np.bool_)
    last_g = -1; last_x = -1
    for i in range(n):
        if not keep[i]:
            continue
        if gid[i] != last_g:
            last_g = gid[i]; last_x = -1
        if e[i] > last_x:
            taken[i] = True; last_x = x[i]
    return taken


class Seq:
    """One position per setup per dataset: events in time order whose entry bar is after the previous taken exit."""
    def __init__(self, tr, v):
        g = tr.sort_values(["ds", "setup", "t"])
        key = g.ds.astype(str).values.astype(object) + "|" + g.setup.astype(str).values.astype(object)
        self.gid = pd.factorize(pd.Series(key))[0].astype(np.int64)
        self.e = (g.t.values + 1 + int(v[1])).astype(np.int64)
        self.x = g[f"x_{v}"].values.astype(np.int64)
        self.r = g[f"nR_{v}"].values
        self.ts = g.ts.values
        self.pos = pd.Series(np.arange(len(g)), index=g.index).reindex(tr.index).values

    def dd(self, keep=None):
        k = np.ones(len(self.gid), np.bool_) if keep is None else np.asarray(keep, bool)[np.argsort(self.pos)]
        tk = _take(self.gid, self.e, self.x, k)
        o = np.argsort(self.ts[tk], kind="stable")
        rr = self.r[tk][o]
        return S.max_dd(rr), int(tk.sum()), float(rr.sum())


def abstention(ev, v=V0, nrand=200, nrand_dd=50, seed=7):
    rows = []
    tr = ev[ev[f"st_{v}"] == 0]
    nr = tr[f"nR_{v}"].values
    sq = Seq(tr, v)
    dd_all, n_all, sum_all = sq.dd()
    rng = np.random.default_rng(seed)
    for f in AB:
        keep = ~tr[f].values.astype(bool)
        rate = 1 - keep.mean()
        d, lo, hi, p = S.boot_diff_kept(nr, keep, tr.date.values)
        rd = []; rdd = []
        for i in range(nrand):
            rk = rng.random(len(tr)) >= rate
            rd.append(nr[rk].mean() - nr.mean())
            if i < nrand_dd:
                rdd.append(sq.dd(rk)[0])
        rd = np.array(rd)
        dk, nk, sk = sq.dd(keep)
        rows.append(dict(filter=f, skip=rate, n_kept=int(keep.sum()), mean_all=float(nr.mean()),
                         mean_kept=float(nr[keep].mean()) if keep.any() else np.nan,
                         mean_skipped=float(nr[~keep].mean()) if (~keep).any() else np.nan,
                         delta=d, lo=lo, hi=hi, p=p, p_vs_random=float((np.sum(rd >= d) + 1) / (nrand + 1)),
                         dd_all=dd_all, dd_kept=dk, dd_rand_med=float(np.median(rdd)),
                         dd_rand_p=float((np.sum(np.array(rdd) <= dk) + 1) / (len(rdd) + 1)),
                         n_seq_kept=nk, n_seq_all=n_all, sum_kept=sk, sum_all=sum_all))
    return rows


def fast_bal(g):
    r = {}
    nsig = len(g)
    for k in (0, 1, 2):
        v = f"k{k}_S_24"
        okk = g[f"st_{v}"].values == 0
        r[f"conf{k}"] = float(okk.mean()) if nsig else np.nan
        r[f"n{k}"] = int(okk.sum())
        r[f"perTrade{k}"] = float(np.nanmean(g[f"nR_{v}"].values[okk])) if okk.any() else np.nan
        r[f"hit{k}"] = float((g[f"oc_{v}"].values[okk] == 1).mean()) if okk.any() else np.nan
        x = np.nan_to_num(g[f"nR_{v}"].values)
        r[f"perSig{k}"], r[f"perSig{k}_lo"], r[f"perSig{k}_hi"], _ = S.boot_mean(x, g.date.values)
        e = (g[f"nR_{v}"].values - g[f"rnR_{v}"].values)[okk]
        r[f"edge{k}"] = float(np.nanmean(e)) if okk.any() else np.nan
        r[f"bars{k}"] = float(np.median(g[f"bars_{v}"].values[okk])) if okk.any() else np.nan
    both = (g["st_k0_S_24"].values == 0) & (g["st_k1_S_24"].values == 0)
    if both.sum() > 5:
        dd = g["nR_k1_S_24"].values[both] - g["nR_k0_S_24"].values[both]
        r["wait"], r["wait_lo"], r["wait_hi"], r["wait_p"] = S.boot_mean(dd, g.date.values[both])
        # selection effect: FAST outcome of events that BALANCED would confirm vs would reject
        rej = (g["st_k0_S_24"].values == 0) & (g["st_k1_S_24"].values == 1)
        r["fast_on_confirmed"] = float(np.nanmean(g["nR_k0_S_24"].values[both]))
        r["fast_on_rejected"] = float(np.nanmean(g["nR_k0_S_24"].values[rej])) if rej.any() else np.nan
    d = np.nan_to_num(g["nR_k1_S_24"].values) - np.nan_to_num(g["nR_k0_S_24"].values)
    r["sigdiff"], r["sigdiff_lo"], r["sigdiff_hi"], r["sigdiff_p"] = S.boot_mean(d, g.date.values)
    return r


def walk_forward(evs):
    """Development walk-forward (A.8): selection on folds < f, applied to fold f. Returns per-fold rows and the
    pooled (folds 2..5) portfolios with day-block bootstrap CIs."""
    res = []
    pooled = {}
    for fam, ev in evs.items():
        tr = ev[(ev[f"st_{V0}"] == 0) & ev.setup_name.isin(SETUPS) & (ev.fold >= 0)]
        for f in range(1, 5):
            past = tr[tr.fold < f]; cur = tr[tr.fold == f]
            if len(cur) == 0:
                continue
            m = past.groupby("setup_name")[f"nR_{V0}"].mean()
            sel = set(m[m > 0].index)
            selF = []
            for a in AB[:5]:
                k = ~past[a].values.astype(bool)
                if k.sum() > 0 and past[f"nR_{V0}"].values[k].mean() > past[f"nR_{V0}"].values.mean():
                    selF.append(a)
            cs = cur[cur.setup_name.isin(sel)]
            skip = np.zeros(len(cs), bool)
            for a in selF:
                skip |= cs[a].values.astype(bool)
            csf = cs[~skip]
            res.append(dict(fam=fam, fold=f, n_all=len(cur), all_nR=float(cur[f"nR_{V0}"].mean()),
                            n_sel=len(cs), sel_nR=float(cs[f"nR_{V0}"].mean()) if len(cs) else np.nan,
                            n_self=len(csf), self_nR=float(csf[f"nR_{V0}"].mean()) if len(csf) else np.nan,
                            self_rand=float(np.nanmean(csf[f"rnR_{V0}"].values)) if len(csf) else np.nan,
                            n_setups=len(sel), filters=",".join(selF), setups=",".join(sorted(sel))))
            cur = cur.assign(_sel=cur.setup_name.isin(sel).values)
            fl = np.zeros(len(cur), bool)
            for a in selF:
                fl |= cur[a].values.astype(bool)
            cur = cur.assign(_self=cur._sel.values & ~fl)
            pooled.setdefault(fam, []).append(cur)
    rows = []
    for fam, parts in pooled.items():
        P = pd.concat(parts)
        for lab, m in (("ALL_SETUPS", np.ones(len(P), bool)), ("WF_SELECTED", P._sel.values),
                       ("WF_SELECTED+FILTERS", P._self.values)):
            g = P[m]
            if len(g) < 2:
                rows.append(dict(fam=fam, portfolio=lab, n=len(g)))
                continue
            mu, lo, hi, p = S.boot_mean(g[f"nR_{V0}"].values, g.date.values)
            okr = np.isfinite(g[f"rnR_{V0}"].values)
            ed, elo, ehi, ep = S.boot_mean((g[f"nR_{V0}"].values - g[f"rnR_{V0}"].values)[okr], g.date.values[okr])
            gmu = float(g[f"gR_{V0}"].mean())
            rows.append(dict(fam=fam, portfolio=lab, n=len(g), nR=mu, nR_lo=lo, nR_hi=hi, nR_p=p, gR=gmu,
                             edge=ed, edge_lo=elo, edge_hi=ehi, edge_p=ep))
    return pd.DataFrame(res), pd.DataFrame(rows)


def wf_pooled(wf_rows_events):
    return wf_rows_events


def fmt(x, d=3):
    return "nan" if x is None or not np.isfinite(x) else f"{x:+.{d}f}" if d else f"{x:.0f}"


def ci(r, k, d=3):
    return f"{fmt(r.get(k), d)} [{fmt(r.get(k + '_lo'), d)}, {fmt(r.get(k + '_hi'), d)}]"


def main(mode):
    evs, days = {}, {}
    for fam in FAMS:
        evs[fam], days[fam] = load(fam, mode)
    tag = mode
    lines = [f"# E16 {mode.upper()} summary (generated by e16analysis.py; primary variant {V0}, BASE costs)\n"]
    # ---------------- 1. per setup x family (primary)
    rows = []
    for fam, ev in evs.items():
        ndays = sum(len(v) for v in days[fam].values())
        for s in SETUPS + BASES:
            g = ev[ev.setup_name == s]
            r = stats_block(g)
            r.update(fam=fam, setup=s, n_events=len(g), per_day=r["n"] / ndays if ndays else np.nan)
            if mode == "dev":
                for sp in (0, 1):
                    rr = stats_block(g[g.split == sp])
                    r[f"nR_sp{sp}"] = rr.get("nR", np.nan); r[f"edge_sp{sp}"] = rr.get("edge", np.nan)
                    r[f"gedge_sp{sp}"] = rr.get("gedge", np.nan); r[f"n_sp{sp}"] = rr.get("n", 0)
            for d in (1, -1):
                rr = stats_block(g[g.dir == d])
                r[f"nR_{'L' if d == 1 else 'S'}"] = rr.get("nR", np.nan)
                r[f"n_{'L' if d == 1 else 'S'}"] = rr.get("n", 0)
            # stress cost and per-dataset positivity
            pos = []
            for ds in FAMS[fam]:
                gg = g[(g.ds == ds) & (g[f"st_{V0}"] == 0)]
                if len(gg) >= 10:
                    pos.append(float(gg[f"nR_{V0}"].mean() > 0))
            r["share_ds_pos"] = float(np.mean(pos)) if pos else np.nan
            rows.append(r)
    T1 = pd.DataFrame(rows)
    prim = T1[T1.setup.isin(SETUPS)].copy()
    prim["bh"] = S.bh(prim.edge_p.values, 0.10)
    prim["holm"] = S.holm(prim.edge_p.values, 0.05)
    prim["bh_gross"] = S.bh(prim.gedge_p.values, 0.10)
    T1 = T1.merge(prim[["fam", "setup", "bh", "holm", "bh_gross"]], on=["fam", "setup"], how="left")
    T1.to_csv(os.path.join(OUT, f"{tag}_setups.csv"), index=False)
    # ---------------- 2. per dataset
    rows = []
    for fam, ev in evs.items():
        for ds in FAMS[fam]:
            for s in SETUPS + BASES:
                g = ev[(ev.setup_name == s) & (ev.ds == ds)]
                r = stats_block(g); r.update(fam=fam, ds=ds, setup=s)
                rows.append(r)
    T2 = pd.DataFrame(rows); T2.to_csv(os.path.join(OUT, f"{tag}_by_dataset.csv"), index=False)
    # ---------------- 3. regime and session
    rows = []
    for fam, ev in evs.items():
        for s in SETUPS:
            g = ev[ev.setup_name == s]
            for col, lab in (("volreg", VOL), ("trreg", TRR), ("sess", dict(enumerate(SESS)))):
                for kv, nm in lab.items():
                    gg = g[g[col] == kv]
                    if len(gg) == 0:
                        continue
                    r = stats_block(gg); r.update(fam=fam, setup=s, dim=col, level=nm)
                    rows.append({k: r.get(k) for k in ("fam", "setup", "dim", "level", "n", "hit", "nR", "nR_lo",
                                                       "nR_hi", "edge", "edge_lo", "edge_hi", "gedge", "mfe", "mae")})
    T3 = pd.DataFrame(rows); T3.to_csv(os.path.join(OUT, f"{tag}_regime_session.csv"), index=False)
    # ---------------- 4. DSR / PBO over the variant family
    dsr_rows = []; pbo = {}
    for fam, ev in evs.items():
        cal, Mx, keys = daily_matrix(ev, days[fam], SETUPS, VARS)
        N = Mx.shape[1]
        sd = Mx.std(0, ddof=1)
        srs = np.where(sd > 0, Mx.mean(0) / np.where(sd > 0, sd, 1), 0.0)
        pbo[fam] = S.pbo_cscv(Mx, 16)
        for j, (s, v) in enumerate(keys):
            if v != V0:
                continue
            p, sr, sr0 = S.deflated_sharpe(Mx[:, j], srs, N)
            dsr_rows.append(dict(fam=fam, setup=s, dsr=p, sr_day=sr, sr0=sr0, N=N, T=len(cal)))
        jb = int(np.argmax(srs))
        p, sr, sr0 = S.deflated_sharpe(Mx[:, jb], srs, N)
        dsr_rows.append(dict(fam=fam, setup="BEST:" + keys[jb][0] + "|" + keys[jb][1], dsr=p, sr_day=sr, sr0=sr0,
                             N=N, T=len(cal)))
    T4 = pd.DataFrame(dsr_rows); T4.to_csv(os.path.join(OUT, f"{tag}_dsr.csv"), index=False)
    # ---------------- 5. FAST vs BALANCED vs SLOW
    rows = []
    for fam, ev in evs.items():
        for s in SETUPS:
            g = ev[ev.setup_name == s]
            if len(g) < 10:
                continue
            r = fast_bal(g); r.update(fam=fam, setup=s)
            rows.append(r)
    T5 = pd.DataFrame(rows); T5.to_csv(os.path.join(OUT, f"{tag}_fast_balanced.csv"), index=False)
    # ---------------- 6. abstention
    rows = []
    for fam, ev in evs.items():
        e = ev[ev.setup_name.isin(SETUPS)]
        for r in abstention(e):
            r.update(fam=fam, setup="ALL"); rows.append(r)
        for s in SETUPS:
            g = ev[ev.setup_name == s]
            tr = g[g[f"st_{V0}"] == 0]
            if len(tr) < 30:
                continue
            for f in AB:
                keep = ~tr[f].values.astype(bool)
                d, lo, hi, p = S.boot_diff_kept(tr[f"nR_{V0}"].values, keep, tr.date.values)
                rows.append(dict(fam=fam, setup=s, filter=f, skip=1 - keep.mean(), delta=d, lo=lo, hi=hi, p=p,
                                 mean_all=float(tr[f"nR_{V0}"].mean())))
    T6 = pd.DataFrame(rows); T6.to_csv(os.path.join(OUT, f"{tag}_abstention.csv"), index=False)
    # ---------------- 7. walk-forward (dev only)
    if mode == "dev":
        WF, WFP = walk_forward(evs)
        WF.to_csv(os.path.join(OUT, "dev_walkforward.csv"), index=False)
        WFP.to_csv(os.path.join(OUT, "dev_walkforward_pooled.csv"), index=False)
    # ---------------- 8. post-target split by close location (descriptive)
    rows = []
    for fam, ev in evs.items():
        for s in ("LQ_POST_CONT", "LQ_POST_REV"):
            for hv in (True, False):
                g = ev[(ev.setup_name == s) & (ev.held == hv)]
                r = stats_block(g); r.update(fam=fam, setup=s, held=hv); rows.append(r)
    T8 = pd.DataFrame(rows); T8.to_csv(os.path.join(OUT, f"{tag}_post_target.csv"), index=False)
    # ---------------- decisions (dev part) / evaluation (test part)
    if mode == "dev":
        dec = {}
        for fam in FAMS:
            for s in SETUPS:
                r = T1[(T1.fam == fam) & (T1.setup == s)].iloc[0].to_dict()
                dr = T4[(T4.fam == fam) & (T4.setup == s)]
                dsr = float(dr.dsr.iloc[0]) if len(dr) else np.nan
                fb = T5[(T5.fam == fam) & (T5.setup == s)]
                bh_ok = r.get("bh")
                bh_ok = bool(bh_ok) if isinstance(bh_ok, (bool, np.bool_)) else False
                E1 = bool(np.nan_to_num(r.get("nR", -1), nan=-1) > 0 and np.nan_to_num(r.get("edge", -1), nan=-1) > 0
                          and bh_ok)
                E3 = bool(np.isfinite(dsr) and dsr >= 0.95 and pbo[fam][0] < 0.5)
                ctx_g = bool(np.isfinite(r.get("gedge_lo", np.nan)) and (r["gedge_lo"] > 0 or r["gedge_hi"] < 0))
                ctx_h = bool(np.isfinite(r.get("hitdiff_lo", np.nan)) and (r["hitdiff_lo"] > 0 or r["hitdiff_hi"] < 0))
                bal_dev = bool(len(fb) and fb.perSig1.iloc[0] > fb.perSig0.iloc[0])
                dec[f"{fam}|{s}"] = dict(E1=E1, E3=E3, dsr=dsr, pbo=pbo[fam][0], ctx_gross=ctx_g,
                                         gross_sign=int(np.sign(np.nan_to_num(r.get("gedge", 0), nan=0.0))), ctx_hit=ctx_h,
                                         hit_sign=int(np.sign(np.nan_to_num(r.get("hitdiff", 0), nan=0.0))), bal_dev=bal_dev,
                                         nR=r.get("nR"), edge=r.get("edge"), gedge=r.get("gedge"), n=r.get("n"))
        abd = {}
        for fam in FAMS:
            t = T6[(T6.fam == fam) & (T6.setup == "ALL")]
            for _, rr in t.iterrows():
                abd[f"{fam}|{rr['filter']}"] = dict(delta=rr.delta, lo=rr.lo, hi=rr.hi)
        json.dump(dict(setups=dec, abstention=abd, pbo={k: list(v) for k, v in pbo.items()},
                       frozen_utc=pd.Timestamp.utcnow().isoformat()), open(os.path.join(OUT, "dev_decisions.json"), "w"),
                  indent=1, default=float)
    json.dump({k: list(v) for k, v in pbo.items()}, open(os.path.join(OUT, f"{tag}_pbo.json"), "w"))
    print("done", mode, {k: v for k, v in pbo.items()})


if __name__ == "__main__":
    main(sys.argv[1])
