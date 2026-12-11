"""K8 red-team checks R1-R4 (R10_PREREG.md; hash in out/r10_prereg.sha256 written before this ran).

R1 hand recomputation of the documents' formulas; R2 why sd(z) is 0.62-0.75; R3 Gaussian run-length formula vs the real
STATE/EDGE ratio at standardised levels; R4 the 4-ATR GAP guard at the 2026-03 roll switch on 1m/5m/15m/1h.
Outcome-free; nothing reads bar t+1 for a decision at t.

Run:  nice -n 10 $APEXVENV/bin/python -I r10_redteam.py
Writes out/r10_redteam.json and prints a summary.
"""
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import k8lib as K  # noqa: E402
import t1_persistence as T1  # noqa: E402
import apexdata as ad  # noqa: E402

OUT = os.path.join(HERE, "out")


def r1():
    S, D, c = 10.0, 20.0, 1.0
    p = S / (S + D)
    e_net = p * (D - c) / S - (1 - p) * (S + c) / S
    pstar = (S + c) / (S + D)
    dlt = 4.0
    ph = (S + dlt) / (S + D)
    e_bal = ph * (D - dlt) / S - (1 - ph) * (S + dlt) / S
    thr = math.sqrt(2 * math.log(math.log(750)))
    p_recentre = 1 - stats.norm.cdf(-thr - (-0.10 * math.sqrt(750)))
    nstar = 2.20 * ((1.645 + 0.842) * 1.428 / 0.05) ** 2
    decay = math.ceil(math.log(0.01 / 0.303) / math.log(13 / 14))
    res = dict(e_net=e_net, e_net_expected=-c / S, pstar=pstar, p_hit_bal=ph, e_bal=e_bal,
               p_up_1=K.upcross_prob(1.0, 0.95), L1=K.mean_run_above(1.0, 0.95), L15=K.mean_run_above(1.5, 0.95),
               spa_thr_750=thr, p_poor_recentred=p_recentre, mde_5m_005=nstar, atr_decay_bars_303=decay,
               scale_5m=12 ** 0.548, scale_15m=4 ** 0.548, scale_4h=0.25 ** 0.548)
    checks = dict(
        e_net=abs(e_net + 0.1) < 1e-12, pstar=abs(pstar - 11 / 30) < 1e-12, e_bal=abs(e_bal) < 1e-12,
        p_up=abs(res["p_up_1"] - 0.030525) < 5e-6, L=abs(res["L1"] - 5.198) < 5e-3 and abs(res["L15"] - 4.110) < 5e-3,
        thr=abs(thr - 1.944) < 5e-4, recentre=abs(p_recentre - 0.21) < 0.01, mde=abs(nstar - 11088) < 30,
        decay=decay == 47, scale=abs(res["scale_5m"] - 3.90) < 0.01 and abs(res["scale_15m"] - 2.14) < 0.01
        and abs(res["scale_4h"] - 0.468) < 0.001)
    res["checks"] = checks
    res["all_pass"] = bool(all(checks.values()))
    return res


def bm_tr_ratio(m, n_bars=200_000, seed=7):
    """Gaussian random walk with m sub-steps per bar: mean true range / sd of close-to-close change."""
    rng = np.random.default_rng(seed)
    steps = rng.standard_normal((n_bars, m)) / math.sqrt(m)
    path = np.cumsum(steps.ravel()).reshape(n_bars, m)
    close = path[:, -1]
    prev = np.r_[0.0, close[:-1]]
    hi = np.maximum(path.max(1), prev)                   # open = previous close (no gaps)
    lo = np.minimum(path.min(1), prev)
    tr = hi - lo
    return float(tr.mean() / np.std(np.diff(close)))


def r2_r3():
    rows = []
    for name, kw in T1.DATASETS:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            df = ad.load(**kw)
        c = df.close.to_numpy(float)
        a = K.atr_wilder(df.high.values, df.low.values, c, 14)
        z = T1.zscore(df)
        w = T1.WARM
        zz = z[w:]
        ok = np.isfinite(zz)
        zv = zz[ok]
        mu, sd = float(zv.mean()), float(zv.std())
        rho = float(np.corrcoef(zv[:-1], zv[1:])[0, 1])
        dc = np.diff(c)                                   # dc[t-1] = C_t - C_{t-1}
        x = dc[w - 1:] / a[w - 1:-1]                       # dC_t / ATR_{t-1}  (dc[t-1] = C_t - C_{t-1})
        x = x[np.isfinite(x)]
        sdx = float(np.std(x))
        s20 = np.convolve(x, np.ones(20), "valid")
        vr = float(np.var(s20) / (20 * np.var(x)))
        roll = pd.Series(dc).rolling(100).std().to_numpy()   # sd of dC over bars ending at t (index t-1 in dc)
        loc = a[w:] / roll[w - 1:]                          # ATR_t vs sd of the 100 changes ending at C_t
        loc = loc[np.isfinite(loc)]
        glob = float(np.nanmean(a[w:]) / np.nanstd(dc))
        # R3: STATE/EDGE ratio, empirical vs Gaussian formula at standardised levels (theta = 1)
        th = 1.0
        bull = np.isfinite(z) & (z >= th)
        bear = np.isfinite(z) & (z <= -th)
        st = int(bull[w:].sum() + bear[w:].sum())
        ed = int((bull[w:] & ~bull[w - 1:-1]).sum() + (bear[w:] & ~bear[w - 1:-1]).sum())
        ub, us = (th - mu) / sd, (th + mu) / sd
        num = (1 - stats.norm.cdf(ub)) + (1 - stats.norm.cdf(us))
        den = K.upcross_prob(ub, rho) + K.upcross_prob(us, rho)
        pred_ratio = num / den
        rows.append(dict(ds=name, sd_z=sd, mean_z=mu, rho=rho, sd_x=sdx, vr20=vr, pred_sd_z=sdx * math.sqrt(vr),
                         local_atr_over_sd_median=float(np.median(loc)), global_atr_over_sd=glob,
                         inv_global=1 / glob, state_edge_emp=st / ed, state_edge_pred_std=pred_ratio,
                         state_edge_pred_raw_u1=K.mean_run_above(1.0, rho), pred_over_emp=pred_ratio / (st / ed)))
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
    bm = {f"m{m}": bm_tr_ratio(m) for m in (5, 12, 60, 400)}
    r2 = dict(rows=rows, bm_tr_over_sigma=bm, bm_theory_continuous_range=2 * math.sqrt(2 / math.pi))
    r2["checks"] = dict(
        a_pred_sd_within_007=int(sum(abs(r["pred_sd_z"] - r["sd_z"]) <= 0.07 for r in rows)),
        b_local_ratio_13_18=int(sum(1.3 <= r["local_atr_over_sd_median"] <= 1.8 for r in rows)),
        c_bm_13_165=bool(all(1.3 <= bm[k] <= 1.65 for k in ("m5", "m60"))))
    r2["checks"]["pass_a"] = r2["checks"]["a_pred_sd_within_007"] >= 6
    r2["checks"]["pass_b"] = r2["checks"]["b_local_ratio_13_18"] >= 6
    r3 = dict(n_within=int(sum(0.8 <= r["pred_over_emp"] <= 1.25 for r in rows)))
    r3["pass"] = r3["n_within"] >= 5
    return r2, r3


ROOTS = ("ES", "NQ", "YM", "RTY", "MES", "MNQ", "MYM", "M2K")


def r4():
    out = []
    for sym in ROOTS:
        m = ad.meta(sym)
        sw = [r for r in m["rolls"] if r.get("status") == "confirmed" and r["time"] >= "2026-03"]
        if not sw:
            continue
        r = sw[0]
        ts = pd.Timestamp(r["time"])
        for tf in ("1m", "5m", "15m", "1h"):
            start = (ts - pd.Timedelta(days=20)).strftime("%Y-%m-%d")
            end = (ts + pd.Timedelta(days=3)).strftime("%Y-%m-%d")
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    df = ad.load(sym, tf, start=start, end=end, clean=False)
            except Exception as e:  # noqa: BLE001
                out.append(dict(sym=sym, tf=tf, err=str(e)))
                continue
            t = df.time.to_numpy()
            i = int(np.searchsorted(t, ts.value // 10**6))
            if i <= 15 or i >= len(t):
                out.append(dict(sym=sym, tf=tf, err="switch outside window"))
                continue
            a = K.atr_wilder(df.high.values, df.low.values, df.close.values, 14)
            gap = float(df.open.values[i] - df.close.values[i - 1])
            out.append(dict(sym=sym, tf=tf, switch=r["time"], size=float(r["size_points"]), gap=gap,
                            atr_prev=float(a[i - 1]), gap_atr=gap / float(a[i - 1]),
                            fires=bool(abs(gap) > 4 * a[i - 1]), bar_time=str(df.ts.iloc[i]),
                            prev_time=str(df.ts.iloc[i - 1]), excluded_root=(sym == "M2K")))
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[-1].items()}, flush=True)
    d = pd.DataFrame([x for x in out if "err" not in x])
    cnt = d[~d.excluded_root]
    piv = cnt.pivot(index="sym", columns="tf", values="gap_atr")
    pred5 = piv["1h"] * 12 ** 0.548
    within2 = int(((piv["5m"] / pred5).between(0.5, 2.0)).sum())
    fire = cnt.groupby("tf").fires.mean().to_dict()
    res = dict(rows=out, fire_share_by_tf=fire, n_roots=int(len(piv)), within_factor2_5m=within2,
               pred5_vs_obs={s: [float(pred5[s]), float(piv.loc[s, "5m"])] for s in piv.index})
    res["checks"] = dict(fire_5m_ge_075=bool(fire.get("5m", 0) >= 0.75), fire_1h_le_025=bool(fire.get("1h", 1) <= 0.25),
                         scaling_ge5=bool(within2 >= 5))
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"R1": r1()}
    print(json.dumps(res["R1"], indent=1, default=float), flush=True)
    res["R2"], res["R3"] = r2_r3()
    print(json.dumps({"R2": res["R2"]["checks"], "bm": res["R2"]["bm_tr_over_sigma"], "R3": res["R3"]}, indent=1,
                     default=float), flush=True)
    res["R4"] = r4()
    print(json.dumps({k: v for k, v in res["R4"].items() if k != "rows"}, indent=1, default=float))
    with open(os.path.join(OUT, "r10_redteam.json"), "w") as f:
        json.dump(res, f, indent=1, default=float)


if __name__ == "__main__":
    main()
