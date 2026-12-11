"""R10 red-team verification of E11 C1, C4, C5, the completion-flag check, the CI types of section 5.2, data checks.

Independent re-implementations (own code, not E11's functions) where it matters:
  C1  lead-lag OOS: own return grid, own OLS, own Diebold-Mariano (Newey-West Bartlett, nw94 lags, HLN, one-sided)
      on 5 of the 10 pre-registered pairs, incl. the smallest-p pair (NQ <- BTC 5m).
  C4  BTC-NQ 1h full-sample Pearson / Spearman and quarterly rho.
  C5  BTC chart / NQ reference 1h: share of chart bars with no same-time reference bar, weekday / weekend.
  FLAG share of HTF bins whose clock completion flag fires on the bin's final chart bar, computed from pandas tz
      conversion alone (ES 1h D/4H, NQL 1h D/4H, CL 1h D, ES 5m 1H).
  CI  Wilson (iid) vs week/day block-bootstrap CI for the raw hit rates in report section 5.2 (overlapping 12-bar
      outcomes and persistent states make the iid interval too narrow).
  DATA timezone of the raw study vendor files used by C2/C6 (emptiest weekday UTC hour); GC 5m (1m-derived, clean)
      jump census; roll handling of NQL.
  LEAK whether the leaked A statistics would pass the full pre-registered rule (incl. Delta_IS > 0).
  SENS the report's sensitivity table (5.3) read back from mtf_L2/L3/L5.json.
Outputs r10/out/r10_inter.json.
"""
import glob
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.argv = [sys.argv[0]]
import e11lib as E  # noqa: E402
import e11_mtf as M  # noqa: E402

OUT = os.path.join(HERE, "out")
T0 = time.time()
RES = {}
W26 = ("2026-01-20", "2026-04-16")
WNB = ("2022-12-26", "2025-12-13")


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


# ---------------------------------------------------------------------------------------------------- C1
def grid_returns(rid, tf, win):
    df = E.AD.load(rid, tf, clean=True, start=win[0], end=win[1])[["time", "close"]].dropna()
    step = E.AD.TF_MIN[tf] * 60_000
    s = pd.Series(np.log(df.close.to_numpy()), index=df.time.to_numpy())
    prev = s.reindex(s.index - step).to_numpy()               # log close of the bar exactly one step earlier
    r = pd.Series(s.to_numpy() - prev, index=s.index)          # NaN when that bar is missing
    return r, pd.Series(df.close.to_numpy(), index=df.time.to_numpy()), step


def dm_less(d):
    """One-sided DM (H1: mean d < 0), Newey-West Bartlett lrv with nw94 lags, HLN for h = 1, t(T-1)."""
    T = len(d); L = int(np.floor(4 * (T / 100) ** (2 / 9)))
    x = d - d.mean()
    lrv = x @ x / T
    for j in range(1, L + 1):
        lrv += 2 * (1 - j / (L + 1)) * (x[j:] @ x[:-j]) / T
    stat = d.mean() / np.sqrt(lrv / T) * np.sqrt((T - 1) / T)
    return float(stat), float(st.t.cdf(stat, T - 1))


def leadlag(f, l, tf, win):
    rf, pf, step = grid_returns(f, tf, win)
    rl, _, _ = grid_returns(l, tf, win)
    J = pd.DataFrame({"f": rf, "l": rl.reindex(rf.index), "p": pf})
    J["f1"] = rf.reindex(J.index + step).to_numpy()            # follower return of the next bar (exactly one step)
    J = J.dropna()
    cut = J.index[0] + 0.6 * (J.index[-1] - J.index[0])
    isr = np.asarray(J.index < cut)
    X1 = np.column_stack([np.ones(len(J)), J.f, J.l]); X0 = X1[:, :2]; y = J.f1.to_numpy()
    b1 = np.linalg.solve(X1[isr].T @ X1[isr], X1[isr].T @ y[isr])
    b0 = np.linalg.solve(X0[isr].T @ X0[isr], X0[isr].T @ y[isr])
    o = ~isr
    e1 = y[o] - X1[o] @ b1; e0 = y[o] - X0[o] @ b0
    stat, p = dm_less(e1 ** 2 - e0 ** 2)
    return dict(n_is=int(isr.sum()), n_oos=int(o.sum()), gamma_is=float(b1[2]),
                R2_rel=float(1 - np.mean(e1 ** 2) / np.mean(e0 ** 2)), dm_p=p)


def c1():
    stored = {(r["follower"], r["leader"], r["tf"]): r for r in json.load(open(f"{EXP}/out/inter.json"))["C1"]}
    out = []
    for f, l, tf, win in (("ES", "NQ", "1m", W26), ("NQ", "ES", "5m", W26), ("RTY", "ES", "5m", W26),
                          ("NQL", "BTC", "5m", WNB), ("BTC", "NQL", "1h", WNB)):
        r = leadlag(f, l, tf, win)
        s = stored[(f, l, tf)]
        r.update(pair=f"{f}<-{l} {tf}", stored=dict(n_is=s["n_is"], n_oos=s["n_oos"], gamma_is=s["gamma_is"],
                                                   R2_rel=s["R2_rel_oos"], dm_p=s["dm_p_less"]))
        out.append(r)
        log("C1", r["pair"], {k: round(v, 5) if isinstance(v, float) else v for k, v in r.items() if k != "stored"},
            "stored", {k: round(v, 5) if isinstance(v, float) else v for k, v in r["stored"].items()})
    return out


# ---------------------------------------------------------------------------------------------------- C4 / C5
def c4_c5():
    ra, _, _ = grid_returns("NQL", "1h", WNB); rb, _, _ = grid_returns("BTC", "1h", WNB)
    J = pd.DataFrame({"a": ra, "b": rb}).dropna()
    q = pd.to_datetime(J.index, unit="ms", utc=True).to_period("Q").astype(str)
    quarters = {p: float(np.corrcoef(g.a, g.b)[0, 1]) for p, g in J.groupby(q.to_numpy()) if len(g) >= 200}
    c4 = dict(n=len(J), pearson=float(np.corrcoef(J.a, J.b)[0, 1]), spearman=float(st.spearmanr(J.a, J.b)[0]),
              quarterly=quarters, q_min=min(quarters.values()), q_max=max(quarters.values()))
    log("C4 BTC-NQ 1h", c4)
    tb = E.AD.load("BTC", "1h", clean=True, start=WNB[0], end=WNB[1]).time.to_numpy()
    tn = E.AD.load("NQL", "1h", clean=True, start=WNB[0], end=WNB[1]).time.to_numpy()
    miss = ~np.isin(tb, tn)
    wd = pd.to_datetime(tb, unit="ms", utc=True).weekday.to_numpy()
    c5 = dict(n=len(tb), missing=float(miss.mean()), weekday=float(miss[wd < 5].mean()),
              weekend=float(miss[wd >= 5].mean()))
    log("C5 BTC/NQ 1h", c5)
    return c4, c5


# ---------------------------------------------------------------------------------------------------- FLAG
def flag_share(rid, tf, htf, win=(None, None)):
    df = E.AD.load(rid, tf, clean=True, start=win[0], end=win[1])
    t = df.time.to_numpy()
    ts = pd.to_datetime(t, unit="ms", utc=True).as_unit("ns").tz_convert("America/New_York").tz_localize(None)
    mins = (ts.hour * 60 + ts.minute).to_numpy()
    rel = np.where(mins >= 1080, mins - 1080, mins + 360)                       # minutes since 18:00 NY
    sday = (ts.normalize() + pd.to_timedelta(np.where(mins >= 1080, 1, 0), unit="D")).asi8   # session (trading) day
    ctf = E.AD.TF_MIN[tf]
    if htf == "1D":
        b0 = np.zeros(len(t), int); bend = np.full(len(t), 1380)
    else:
        step = E.AD.TF_MIN[htf]
        b0 = (rel // step) * step; bend = np.minimum(b0 + step, 1380)
    key = pd.Series(list(zip(sday, b0)))
    binid = pd.factorize(key)[0]
    fire = (rel < 1380) & (rel + ctf >= bend)
    last = np.r_[binid[1:] != binid[:-1], True]
    nb = binid.max() + 1
    fires_per_bin = np.bincount(binid, weights=fire.astype(float), minlength=nb)
    on_last = np.bincount(binid, weights=(fire & last).astype(float), minlength=nb)
    return dict(bins=int(nb), share_fire_on_last=float((on_last > 0).mean()),
                bins_multi_fire=int((fires_per_bin > 1).sum()), fires_not_last=int((fire & ~last).sum()))


def flags():
    stored = json.load(open(f"{EXP}/out/flagcheck.json"))
    out = {}
    for rid, tf, htf in (("ES", "1h", "1D"), ("ES", "1h", "4h"), ("NQL", "1h", "1D"), ("NQL", "1h", "4h"),
                         ("CL", "1h", "1D"), ("ES", "5m", "1h")):
        out[f"{rid}_{tf}_{htf}"] = flag_share(rid, tf, htf)
        log("FLAG", rid, tf, htf, out[f"{rid}_{tf}_{htf}"])
    out["stored"] = stored
    return out


# ---------------------------------------------------------------------------------------------------- CI types
def ci_types():
    out = {}
    for hn, blk_name in (("DAY", "week"), ("SCALP", "day")):
        F = pd.read_pickle(f"{EXP}/out/frames_{hn}_L3.pkl")
        D = M.dir_rows(F, 12)
        q = D[(D.seg == "OOS") & (D.lvl == "ALIGNED")]
        k, n = int(q.hit.sum()), len(q)
        wl = M.wilson(k, n)
        bb = M.boot_diff(q.blk.to_numpy(), q.hit.to_numpy(), np.ones(n, bool))
        out[f"{hn}_DIR_OOS_ALIGNED_hit"] = dict(n=n, hit=k / n, wilson=list(wl), block=[bb["lo"], bb["hi"]],
                                                blocks=bb["blocks"], block_unit=blk_name,
                                                width_ratio=(bb["hi"] - bb["lo"]) / (wl[1] - wl[0]))
        log("CI", hn, out[f"{hn}_DIR_OOS_ALIGNED_hit"])
    return out


# ---------------------------------------------------------------------------------------------------- data checks
def data_checks():
    out = {}
    D = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/smt_data/cme"
    for sym in ("ES", "6E", "MBT"):
        f = glob.glob(f"{D}/{sym}/{sym}_5min_*.csv")[0]
        x = pd.read_csv(f, parse_dates=["datetime"])
        dt = x.datetime
        wk = dt.dt.weekday < 5
        r = {}
        for name, m in (("Jan-Feb (EST)", wk & (dt < "2026-03-08")), ("Mar15-Apr (EDT)", wk & (dt >= "2026-03-15"))):
            cnt = dt[m].dt.hour.value_counts().reindex(range(24), fill_value=0)
            r[name] = dict(emptiest_utc_hour=int(cnt.idxmin()), bars_in_it=int(cnt.min()), median_bars=int(cnt.median()))
        out[f"tz_{sym}_5min"] = r
        log("TZ", sym, r)
    g = E.AD.load("GC", "5m", clean=True)
    lr = np.abs(np.diff(np.log(g.close.to_numpy())))
    gap = np.diff(g.time.to_numpy()) == 300_000
    out["GC_5m_clean"] = dict(start=str(pd.to_datetime(g.time.iloc[0], unit="ms")),
                              end=str(pd.to_datetime(g.time.iloc[-1], unit="ms")), n=len(g),
                              n_absret_gt_1pct_consecutive=int(((lr > 0.01) & gap).sum()),
                              max_absret_consecutive=float(lr[gap].max()), p99_9=float(np.percentile(lr[gap], 99.9)))
    log("GC", out["GC_5m_clean"])
    try:
        out["NQL_meta"] = {k: str(v) for k, v in E.AD.meta("NQL").items() if k in ("desc", "source", "adjust", "kind",
                                                                                     "roll", "notes", "name")}
    except Exception as ex:  # noqa: BLE001
        out["NQL_meta"] = str(ex)
    return out


# ---------------------------------------------------------------------------------------------------- leak / sens
def leak_pass_and_sens():
    J = {L: json.load(open(f"{EXP}/out/mtf_L{L}.json")) for L in (2, 3, 5)}
    out = {"leak_A": {}, "sens": {}}
    for hn in ("DAY", "SCALP"):
        for on in ("DIR", "DOL"):
            for var in ("leak", "dev"):
                a = J[3][hn][f"A_with_{var}"][on]
                out["leak_A"][f"{hn}_{on}_{var}"] = dict(IS=[a["IS"]["est"], a["IS"]["lo"], a["IS"]["hi"]],
                                                         OOS=[a["OOS"]["est"], a["OOS"]["lo"], a["OOS"]["hi"], a["OOS"]["p"]])
            for L in (2, 3, 5):
                d = J[L][hn][on]["delta_rest"]["OOS"]
                out["sens"][f"{hn}_{on}_L{L}"] = [round(100 * d["est"], 1), round(100 * d["lo"], 1), round(100 * d["hi"], 1)]
        for H in (6, 24):
            d = J[3][hn][f"DIR_H{H}"]["OOS"]
            out["sens"][f"{hn}_DIR_H{H}"] = [round(100 * d["est"], 1), round(100 * d["lo"], 1), round(100 * d["hi"], 1)]
    # Holm over the four leaked primaries (pass rule: est > 0, CI excl 0, Holm < 0.05, IS > 0)
    ks = [("DAY", "DIR"), ("DAY", "DOL"), ("SCALP", "DIR"), ("SCALP", "DOL")]
    ps = [out["leak_A"][f"{h}_{o}_leak"]["OOS"][3] for h, o in ks]
    _, padj = E.AS.holm(ps)
    out["leak_A_holm"] = {f"{h}-{o}": dict(p=p, p_holm=float(pa),
                                            PASS=bool(out["leak_A"][f"{h}_{o}_leak"]["OOS"][0] > 0
                                                      and out["leak_A"][f"{h}_{o}_leak"]["OOS"][1] > 0 and pa < 0.05
                                                      and out["leak_A"][f"{h}_{o}_leak"]["IS"][0] > 0))
                          for (h, o), p, pa in zip(ks, ps, padj)}
    log("LEAK pass", out["leak_A_holm"])
    log("SENS", out["sens"])
    return out


def main():
    RES["C1"] = c1()
    RES["C4"], RES["C5"] = c4_c5()
    RES["FLAG"] = flags()
    RES["CI"] = ci_types()
    RES["DATA"] = data_checks()
    RES["LEAK_SENS"] = leak_pass_and_sens()
    json.dump(RES, open(os.path.join(OUT, "r10_inter.json"), "w"), indent=1, default=str)
    log("done")


if __name__ == "__main__":
    main()
