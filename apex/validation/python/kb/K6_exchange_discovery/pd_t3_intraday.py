"""PD-T3: where in the Globex day is price discovered? WPC, variance share and unbiasedness regressions by 30-min slot.
NQL 1m by year (2023, 2024, 2025) plus ES and NQ 1m 2026. Design fixed in PREREG.md."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import ret_frame, dump, SEED

NS = 46
CHK = {"09:30": 30, "10:00": 31, "12:00": 35, "15:00": 41, "16:00": 43}


def slot_label(s):
    m = (1080 + 30 * s) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def slot_matrix(f):
    f = f[np.isfinite(f.r)].copy()
    f["slot"] = ((f.et_min - 1080) % 1440) // 30
    f = f[f.slot < NS]
    cnt = f.groupby("gday").r.size()
    good = cnt[cnt >= 600].index
    f = f[f.gday.isin(good)]
    M = f.pivot_table(index="gday", columns="slot", values="r", aggfunc="sum").reindex(columns=range(NS)).fillna(0.0)
    return M


def measures(R):
    Rd = R.sum(1)
    wpc = (np.sign(Rd)[:, None] * R).sum(0) / np.abs(Rd).sum()
    vs = (R ** 2).sum(0) / (R ** 2).sum()
    C = np.cumsum(R, 1)
    r2, beta = np.empty(NS), np.empty(NS)
    for s in range(NS):
        x = C[:, s]; xc = x - x.mean(); yc = Rd - Rd.mean()
        beta[s] = (xc @ yc) / (xc @ xc)
        r2[s] = (xc @ yc) ** 2 / ((xc @ xc) * (yc @ yc))
    return wpc, vs, beta, r2


def analyse(name, f, B):
    M = slot_matrix(f)
    R = M.to_numpy()
    D = len(R)
    wpc, vs, beta, r2 = measures(R)
    rng = np.random.default_rng(SEED)
    bw, bv, bb, br = [], [], [], []
    for _ in range(B):
        i = rng.integers(0, D, D)
        a, b_, c, d = measures(R[i]); bw.append(a); bv.append(b_); bb.append(c); br.append(d)
    bw, bv, bb, br = map(np.array, (bw, bv, bb, br))
    ci = lambda X: np.percentile(X, [2.5, 97.5], axis=0)
    on = slice(0, 31); rth = slice(31, 44); post = slice(44, 46)
    blocks = {}
    for nm, sl in (("overnight_18:00-09:30", on), ("RTH_09:30-16:00", rth), ("post_16:00-17:00", post)):
        blocks[nm] = {"WPC": float(wpc[sl].sum()), "WPC_ci": ci(bw[:, sl].sum(1)).tolist(),
                      "VS": float(vs[sl].sum()), "VS_ci": ci(bv[:, sl].sum(1)).tolist()}
    order = np.argsort(-vs)
    res = {"name": name, "days": int(D), "first": str(M.index[0])[:10], "last": str(M.index[-1])[:10],
           "slots": [{"slot": s, "start_ET": slot_label(s), "WPC": float(wpc[s]), "WPC_ci": ci(bw[:, s]).tolist(),
                      "VS": float(vs[s]), "VS_ci": ci(bv[:, s]).tolist(), "beta_cum": float(beta[s]),
                      "R2_cum": float(r2[s]), "R2_ci": ci(br[:, s]).tolist()} for s in range(NS)],
           "blocks": blocks,
           "top5_VS": [(slot_label(s), round(float(vs[s]), 4)) for s in order[:5]],
           "largest_VS_slot": slot_label(order[0]),
           "share_of_bootstrap_where_0930_is_largest_VS": float(np.mean(np.argmax(bv, 1) == 31)),
           "checkpoints": {k: {"R2": float(r2[s]), "R2_ci": ci(br[:, s]).tolist(), "beta": float(beta[s]),
                               "beta_ci": ci(bb[:, s]).tolist()} for k, s in CHK.items()}}
    return res


if __name__ == "__main__":
    out = {}
    nql = ret_frame("NQL")
    yr = pd.to_datetime(nql.gday).dt.year.to_numpy()
    out["guard"] = {"NQL": nql.attrs["n_guard"]}
    for y in (2023, 2024, 2025):
        out[f"NQL_{y}"] = analyse(f"NQL_{y}", nql[yr == y], 1000)
    out["NQL_all"] = analyse("NQL_all", nql[(yr >= 2023) & (yr <= 2025)], 1000)
    for s in ("ES", "NQ"):
        f = ret_frame(s); out["guard"][s] = f.attrs["n_guard"]
        out[f"{s}_2026"] = analyse(f"{s}_2026", f, 2000)
    dump("pd_t3_intraday.json", out)
    for k, v in out.items():
        if k == "guard":
            print("guard", v); continue
        print(f"\n== {k} days={v['days']} {v['first']}..{v['last']}  largest VS slot={v['largest_VS_slot']} "
              f"(boot share 09:30 largest={v['share_of_bootstrap_where_0930_is_largest_VS']:.3f})")
        print("  top5 VS:", v["top5_VS"])
        for nm, b in v["blocks"].items():
            print(f"  {nm}: WPC={b['WPC']:.3f} {np.round(b['WPC_ci'], 3)}  VS={b['VS']:.3f} {np.round(b['VS_ci'], 3)}")
        print("  checkpoints:", {c: (round(x['R2'], 3), [round(z, 3) for z in x['R2_ci']], round(x['beta'], 3))
                                 for c, x in v["checkpoints"].items()})
        s830 = v["slots"][29]; s930 = v["slots"][31]
        print(f"  08:30 slot WPC={s830['WPC']:.3f} VS={s830['VS']:.3f} | 09:30 slot WPC={s930['WPC']:.3f} VS={s930['VS']:.3f}")
