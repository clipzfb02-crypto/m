"""PA-T1 (micro vs E-mini notional share by time of day) and PA-T2 (last-half-hour intraday momentum).
Design fixed in PREREG.md. Participant attribution (retail, gamma hedgers) is L5 and NOT tested here."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import A, dump, NY, SEED
from scipy.stats import norm

rng = np.random.default_rng(SEED)


def et_cols(f):
    e = pd.to_datetime(f.time.to_numpy(), unit="ms", utc=True).tz_convert(NY)
    f = f.assign(emin=(e.hour * 60 + e.minute).to_numpy(),
                 gday=(e + pd.Timedelta(hours=6)).normalize().tz_localize(None).to_numpy())
    return f


# ------------------------------------------------------------------ PA-T1
def micro_share(micro, emini, mm, me, B=2000):
    fm = et_cols(A.load(micro, "1m", clean=True)); fe = et_cols(A.load(emini, "1m", clean=True))
    t0 = max(fm.time.min(), fe.time.min()); t1 = min(fm.time.max(), fe.time.max())
    fm = fm[(fm.time >= t0) & (fm.time <= t1)]; fe = fe[(fe.time >= t0) & (fe.time <= t1)]
    for f in (fm, fe):
        f["slot"] = ((f.emin - 1080) % 1440) // 30
    vm = fm.groupby(["gday", "slot"]).volume.sum() * mm
    ve = fe.groupby(["gday", "slot"]).volume.sum() * me
    J = pd.concat([vm.rename("m"), ve.rename("e")], axis=1).fillna(0.0)
    J = J[(J.m + J.e) > 0]
    J["share"] = J.m / (J.m + J.e)
    by_slot = J.groupby(level="slot").share.median()
    # block shares per day
    J2 = J.reset_index()
    J2["block"] = np.where(J2.slot.between(31, 43), "RTH", np.where(J2.slot <= 17, "ASIA_18-03", "other"))
    blk = J2[J2.block != "other"].groupby(["gday", "block"])[["m", "e"]].sum()
    blk["share"] = blk.m / (blk.m + blk.e)
    W = blk.share.unstack().dropna()
    diff = (W["RTH"] - W["ASIA_18-03"]).to_numpy()
    bs = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(B)])
    lab = lambda s: f"{((1080 + 30 * s) % 1440) // 60:02d}:{((1080 + 30 * s) % 1440) % 60:02d}"
    return {"pair": f"{micro}/{emini}", "days": int(len(W)),
            "median_share_by_slot": {lab(s): round(float(v), 4) for s, v in by_slot.items()},
            "median_share_RTH": float(W["RTH"].median()), "median_share_ASIA": float(W["ASIA_18-03"].median()),
            "mean_diff_RTH_minus_ASIA": float(diff.mean()), "diff_ci": np.percentile(bs, [2.5, 97.5]).tolist(),
            "share_days_RTH_gt_ASIA": float(np.mean(diff > 0)),
            "contracts_ratio_micro_per_emini_median": float(
                (fm.groupby("gday").volume.sum() / fe.groupby("gday").volume.sum()).median())}


# ------------------------------------------------------------------ PA-T2
def close_at(f, emin_bar):
    """close of the bar OPENING at emin_bar (i.e. the price at emin_bar + 1 minute), indexed by Globex day"""
    x = f[f.emin == emin_bar]
    return x.set_index("gday").close


def hac(y, x, L=5):
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = y - X @ b
    Xu = X * u[:, None]
    S = Xu.T @ Xu
    for l in range(1, L + 1):
        w = 1 - l / (L + 1); G = Xu[l:].T @ Xu[:-l]; S += w * (G + G.T)
    Q = np.linalg.inv(X.T @ X)
    V = Q @ S @ Q
    return b, np.sqrt(np.diag(V))


def intraday_mom(sym, split_year=None):
    f = et_cols(A.load(sym, "1m", clean=True))
    c1529 = close_at(f, 15 * 60 + 29)    # bar opening 15:29 -> price at 15:30
    c1559 = close_at(f, 15 * 60 + 59)    # bar opening 15:59 -> price at 16:00
    D = pd.concat([c1529.rename("c1530"), c1559.rename("c1600")], axis=1).dropna().sort_index()
    D["prev1600"] = D.c1600.shift(1)
    # require the previous row to be the previous trading day with a full session (gap <= 4 calendar days)
    gap = pd.Series(D.index, index=D.index).diff().dt.days
    D = D[(gap <= 4)].dropna()
    D["r_first"] = np.log(D.c1530 / D.prev1600); D["r_last"] = np.log(D.c1600 / D.c1530)
    if split_year:   # PREREG: in-sample 2023-2024, out-of-sample 2025 (drop the few 2022 days)
        D = D[pd.to_datetime(D.index).year >= 2023]
    out = {"sym": sym, "days": int(len(D))}
    def fit(sub, tag):
        b, se = hac(sub.r_last.to_numpy(), sub.r_first.to_numpy())
        hit = float(np.mean(np.sign(sub.r_first) == np.sign(sub.r_last)))
        out[tag] = {"n": int(len(sub)), "b": float(b[1]), "se": float(se[1]), "t": float(b[1] / se[1]),
                    "p": float(2 * norm.sf(abs(b[1] / se[1]))), "sign_hit": hit,
                    "R2": float(np.corrcoef(sub.r_first, sub.r_last)[0, 1] ** 2)}
    fit(D, "full")
    if split_year:
        yr = pd.to_datetime(D.index).year
        ins, oos = D[yr < split_year], D[yr >= split_year]
        fit(ins, "IS"); fit(oos, "OOS_fit")
        # true out-of-sample: IS coefficients applied to OOS
        b, _ = hac(ins.r_last.to_numpy(), ins.r_first.to_numpy())
        fc = b[0] + b[1] * oos.r_first.to_numpy()
        y = oos.r_last.to_numpy()
        out["OOS_pred"] = {"R2_vs_zero": float(1 - ((y - fc) ** 2).sum() / (y ** 2).sum()),
                           "R2_vs_IS_mean": float(1 - ((y - fc) ** 2).sum() / ((y - ins.r_last.mean()) ** 2).sum()),
                           "sign_hit_of_forecast": float(np.mean(np.sign(fc) == np.sign(y))),
                           "sign_hit_of_r_first": float(np.mean(np.sign(oos.r_first) == np.sign(y)))}
        # yearly slopes for stability
        out["by_year"] = {}
        for y_ in sorted(set(yr)):
            s = D[yr == y_]
            if len(s) > 30:
                bb, ss = hac(s.r_last.to_numpy(), s.r_first.to_numpy())
                out["by_year"][int(y_)] = {"n": int(len(s)), "b": float(bb[1]), "t": float(bb[1] / ss[1])}
    return out


if __name__ == "__main__":
    out = {"PA_T1": {}, "PA_T2": {}}
    for m, e, mm, me in (("MES", "ES", 5, 50), ("MNQ", "NQ", 2, 20)):
        r = micro_share(m, e, mm, me); out["PA_T1"][r["pair"]] = r
        print({k: v for k, v in r.items() if k != "median_share_by_slot"})
        print("  by slot:", r["median_share_by_slot"])
    out["PA_T2"]["NQL"] = intraday_mom("NQL", split_year=2025)
    out["PA_T2"]["ES_2026"] = intraday_mom("ES"); out["PA_T2"]["NQ_2026"] = intraday_mom("NQ")
    for k, v in out["PA_T2"].items():
        print(k, v)
    dump("pa_tests.json", out)
