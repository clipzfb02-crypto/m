"""POST-HOC (NOT pre-registered; written after PA-T2 came out null): the Gao-Han-Li-Zhou (2018) form of intraday momentum.
r_first = ln C(10:00) - ln C(prev 16:00)   (previous close to the end of the first cash half hour)
r_last  = ln C(16:00) - ln C(15:30)
Same data, HAC(5) regression, IS 2023-2024 / OOS 2025 split and sign-hit as PA-T2. Reported as exploratory only."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from scipy.stats import norm
from pa_tests import et_cols, close_at, hac, A
from k6common import dump


def gao(sym, split_year=None):
    f = et_cols(A.load(sym, "1m", clean=True))
    D = pd.concat([close_at(f, 9 * 60 + 59).rename("c1000"), close_at(f, 15 * 60 + 29).rename("c1530"),
                   close_at(f, 15 * 60 + 59).rename("c1600")], axis=1).dropna().sort_index()
    D["prev1600"] = D.c1600.shift(1)
    gap = pd.Series(D.index, index=D.index).diff().dt.days
    D = D[(gap <= 4)].dropna()
    D["r_first"] = np.log(D.c1000 / D.prev1600); D["r_last"] = np.log(D.c1600 / D.c1530)
    if split_year:
        D = D[pd.to_datetime(D.index).year >= 2023]
    out = {"sym": sym, "days": int(len(D))}

    def fit(sub, tag):
        b, se = hac(sub.r_last.to_numpy(), sub.r_first.to_numpy())
        out[tag] = {"n": int(len(sub)), "b": float(b[1]), "t": float(b[1] / se[1]),
                    "p": float(2 * norm.sf(abs(b[1] / se[1]))),
                    "sign_hit": float(np.mean(np.sign(sub.r_first) == np.sign(sub.r_last)))}
    fit(D, "full")
    if split_year:
        yr = pd.to_datetime(D.index).year
        ins, oos = D[yr < split_year], D[yr >= split_year]
        fit(ins, "IS"); fit(oos, "OOS_fit")
        b, _ = hac(ins.r_last.to_numpy(), ins.r_first.to_numpy())
        fc = b[0] + b[1] * oos.r_first.to_numpy(); y = oos.r_last.to_numpy()
        out["OOS_pred"] = {"R2_vs_zero": float(1 - ((y - fc) ** 2).sum() / (y ** 2).sum()),
                           "sign_hit_of_r_first": float(np.mean(np.sign(oos.r_first) == np.sign(y)))}
    return out


if __name__ == "__main__":
    out = {"NQL": gao("NQL", 2025), "ES_2026": gao("ES"), "NQ_2026": gao("NQ")}
    dump("pa_t2_posthoc_gao.json", out)
    for k, v in out.items():
        print(k, v)
